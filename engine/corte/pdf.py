"""PDF imprimible a escala 1:1 del patron de corte (A4 apilable).

Genera el patron con margenes de corte (ver `margenes.py`) paginado en
hojas A4 para imprimir al 100 % ("tamaño real") y armar como un patron
PDF casero convencional:

- cada pagina es un "tile" de la hoja completa, con borde de armado;
- se recorta el margen superior e izquierdo y se solapan los otros dos,
  como indica la guia de Jalie (ver docs/fuentes.md);
- la primera pagina lleva un cuadrado de control de 5 x 5 cm para
  verificar la escala antes de cortar.

El writer es stdlib puro: PDF 1.4 con contenido vectorial sin comprimir,
fuente Helvetica (base 14, WinAnsi) y sin fechas ni IDs aleatorios, asi
la salida es determinista byte a byte. 1 cm = 28,3465 pt; el eje y del
PDF crece hacia arriba (el del patron, hacia abajo).
"""

from __future__ import annotations

import math
import textwrap
from dataclasses import dataclass

from engine.corte.geometry import Cubic, Line, Outline, P
from engine.corte.margenes import outline_corte, piques_corte
from engine.corte.medidas import ParametrosCorte
from engine.corte.patron import CortePattern, Dart, Piece
from engine.corte.svg import NOMBRES, titulo_patron

CM_PT = 28.346456692913385
A4_W_CM = 21.0
A4_H_CM = 29.7
MARGEN_HOJA_CM = 1.0  # margen fisico de impresion por lado
TILE_W_CM = A4_W_CM - 2 * MARGEN_HOJA_CM  # 19,0
TILE_H_CM = A4_H_CM - 2 * MARGEN_HOJA_CM  # 27,7
HEADER_H_CM = 7.0  # banda de titulo, control de escala e instrucciones
GAP_CM = 3.0  # separacion entre piezas en el plano


@dataclass(frozen=True)
class PiezaPlano:
    """Pieza posicionada en el plano: offset que la lleva a su lugar."""

    piece: Piece
    off: P
    bbox: tuple[float, float, float, float]  # del contorno de corte, ya en el plano


@dataclass(frozen=True)
class Plano:
    """Disposicion de piezas en el lienzo paginado."""

    piezas: tuple[PiezaPlano, ...]
    cols: int
    filas: int
    canvas_w: float
    canvas_h: float

    @property
    def paginas(self) -> int:
        return self.cols * self.filas


def _bbox_outline(o: Outline) -> tuple[float, float, float, float]:
    pts = o.points(n=24)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _rot90(p: P) -> P:
    return (-p[1], p[0])


def _rotacionar(piece: Piece) -> Piece:
    """Pieza girada 90 grados (bandas largas entran mejor verticales)."""
    segs: list[Line | Cubic] = []
    for s in piece.outline.segments:
        if isinstance(s, Cubic):
            segs.append(Cubic(_rot90(s.a), _rot90(s.c1), _rot90(s.c2), _rot90(s.b)))
        else:
            segs.append(Line(_rot90(s.a), _rot90(s.b)))
    grain = None
    if piece.grainline:
        grain = (_rot90(piece.grainline[0]), _rot90(piece.grainline[1]))
    return Piece(
        key=piece.key,
        outline=Outline(segs),
        cut=piece.cut,
        fold=piece.fold,
        darts=tuple(Dart(_rot90(d.p1), _rot90(d.p2), _rot90(d.apex)) for d in piece.darts),
        notches=tuple(_rot90(n) for n in piece.notches),
        grainline=grain,
        edges=piece.edges,
    )


def _empaquetar(
    medidas: list[tuple[Piece, float, float, tuple[float, float, float, float]]],
    cols: int,
) -> tuple[list[PiezaPlano], float]:
    """Empaquetado shelf dentro de `cols` tiles; devuelve piezas y alto."""
    canvas_w = cols * TILE_W_CM
    colocados: list[PiezaPlano] = []
    x_cursor = 0.0
    y_cursor = HEADER_H_CM
    alto_fila = 0.0
    for piece, w, h, (x0, y0, _x1, _y1) in medidas:
        if x_cursor > 0.0 and x_cursor + w > canvas_w:
            x_cursor = 0.0
            y_cursor += alto_fila + GAP_CM
            alto_fila = 0.0
        off = (x_cursor - x0, y_cursor - y0)
        colocados.append(
            PiezaPlano(piece=piece, off=off, bbox=(x_cursor, y_cursor, x_cursor + w, y_cursor + h))
        )
        x_cursor += w + GAP_CM
        alto_fila = max(alto_fila, h)
    return colocados, y_cursor + alto_fila


def armar_plano(pattern: CortePattern, params: ParametrosCorte) -> Plano:
    """Acomoda las piezas (con su contorno de corte) eligiendo las columnas
    que menos paginas gastan.

    El minimo de columnas lo fija la pieza mas ancha; a partir de ahi se
    prueban anchos mayores y se elige el que da menos hojas A4 (a igual
    paginas, el mas angosto, que deja menos papel vacio). Las piezas mas
    anchas que un tile pero bajas (una cinturilla, un cuello) se giran 90
    grados para no inflar las columnas.
    """
    medidas: list[tuple[Piece, float, float, tuple[float, float, float, float]]] = []
    max_w = 0.0
    total_w = 0.0
    for piece0 in pattern.pieces:
        x0, y0, x1, y1 = _bbox_outline(outline_corte(piece0, params))
        piece = piece0
        bbox = (x0, y0, x1, y1)
        if x1 - x0 > TILE_W_CM and y1 - y0 <= TILE_W_CM:
            piece = _rotacionar(piece0)
            x0, y0, x1, y1 = _bbox_outline(outline_corte(piece, params))
            bbox = (x0, y0, x1, y1)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        medidas.append((piece, w, h, bbox))
        max_w = max(max_w, w)
        total_w += w + GAP_CM
    cols_min = max(1, math.ceil(max_w / TILE_W_CM))
    cols_max = min(8, max(cols_min, math.ceil(total_w / TILE_W_CM)))
    mejor: Plano | None = None
    for cols in range(cols_min, cols_max + 1):
        colocados, canvas_h = _empaquetar(medidas, cols)
        filas = max(1, math.ceil(canvas_h / TILE_H_CM))
        plano = Plano(
            piezas=tuple(colocados),
            cols=cols,
            filas=filas,
            canvas_w=cols * TILE_W_CM,
            canvas_h=canvas_h,
        )
        if mejor is None or plano.paginas < mejor.paginas:
            mejor = plano
    assert mejor is not None
    return mejor


def pdf_xy(x: float, y: float, col: int, fila: int) -> P:
    """Punto del lienzo (cm, y hacia abajo) a punto PDF (pt, y hacia arriba)."""
    return (
        (MARGEN_HOJA_CM + x - col * TILE_W_CM) * CM_PT,
        (A4_H_CM - MARGEN_HOJA_CM - (y - fila * TILE_H_CM)) * CM_PT,
    )


def _f(v: float) -> str:
    return f"{v:.2f}"


def _texto_pdf(s: str) -> str:
    """String literal PDF: cp1252 (WinAnsi) con escapes de ( ) y \\."""
    b = s.encode("cp1252", errors="replace")
    out: list[str] = []
    for ch in b:
        c = chr(ch)
        if c in "()\\":
            out.append("\\" + c)
        elif 32 <= ch < 127:
            out.append(c)
        else:
            out.append(f"\\{ch:03o}")
    return "".join(out)


def _ancho_texto(s: str, size: float) -> float:
    """Ancho aproximado en cm de `s` en Helvetica (0,5 em por caracter)."""
    return len(s) * size * 0.5 / CM_PT


def _texto(x: float, y: float, size: float, s: str, col: int, fila: int) -> str:
    px, py = pdf_xy(x, y, col, fila)
    return f"BT /F1 {_f(size)} Tf {_f(px)} {_f(py)} Td ({_texto_pdf(s)}) Tj ET"


def _path_outline(o: Outline, off: P, col: int, fila: int) -> str:
    parts: list[str] = []
    for i, seg in enumerate(o.segments):
        a = pdf_xy(seg.a[0] + off[0], seg.a[1] + off[1], col, fila)
        if i == 0:
            parts.append(f"{_f(a[0])} {_f(a[1])} m")
        if isinstance(seg, Cubic):
            c1 = pdf_xy(seg.c1[0] + off[0], seg.c1[1] + off[1], col, fila)
            c2 = pdf_xy(seg.c2[0] + off[0], seg.c2[1] + off[1], col, fila)
            b = pdf_xy(seg.b[0] + off[0], seg.b[1] + off[1], col, fila)
            parts.append(f"{_f(c1[0])} {_f(c1[1])} {_f(c2[0])} {_f(c2[1])} {_f(b[0])} {_f(b[1])} c")
        else:
            b = pdf_xy(seg.b[0] + off[0], seg.b[1] + off[1], col, fila)
            parts.append(f"{_f(b[0])} {_f(b[1])} l")
    parts.append("h")
    return " ".join(parts)


def _linea(a: P, b: P, col: int, fila: int, off: P = (0.0, 0.0)) -> str:
    pa = pdf_xy(a[0] + off[0], a[1] + off[1], col, fila)
    pb = pdf_xy(b[0] + off[0], b[1] + off[1], col, fila)
    return f"{_f(pa[0])} {_f(pa[1])} m {_f(pb[0])} {_f(pb[1])} l"


def _intersecta(b: tuple[float, float, float, float], col: int, fila: int) -> bool:
    x0 = col * TILE_W_CM
    y0 = fila * TILE_H_CM
    return b[0] < x0 + TILE_W_CM and b[2] > x0 and b[1] < y0 + TILE_H_CM and b[3] > y0


def _coma(x: float) -> str:
    """Numero con coma decimal, como se escribe en castellano (1,5 y no 1.5)."""
    return f"{x:g}".replace(".", ",")


def _header(
    plano: Plano, pattern: CortePattern, params: ParametrosCorte, col: int, lang: str
) -> str:
    """Banda de encabezado: titulo, margenes, instrucciones y control de escala."""
    t = NOMBRES[lang]
    titulo = titulo_patron(pattern, lang)
    out: list[str] = []
    out.append(_texto(1.0, 1.9, 11.0, f"{titulo} - {pattern.nombre_talle}", col, 0))
    # Una instruccion por renglon: antes iban todas corridas en un parrafo y en la
    # mesa de corte no se veia donde terminaba una y empezaba la otra.
    instrucciones = [
        f"Márgenes incluidos: costura {_coma(params.margen_costura)} cm, curvas "
        f"{_coma(params.margen_curva)} cm, dobladillo {_coma(params.margen_dobladillo)} cm.",
        "Línea continua: corte. Línea de trazos: costura.",
        "Imprimí al 100 % (tamaño real), sin «ajustar a la página».",
        f"Son {plano.paginas} hojas ({plano.cols} columnas × {plano.filas} filas).",  # noqa: RUF001
        "Recortá el margen de arriba y el de la izquierda de cada hoja, y pegala encima de "
        "la anterior haciendo coincidir los bordes.",
    ]
    # Columna izquierda (hasta x = 11 cm): el texto no puede pasar bajo el cuadrado de control.
    y = 3.2
    for instruccion in instrucciones:
        for renglon in textwrap.wrap(instruccion, 70):
            out.append(_texto(1.0, y, 7.0, renglon, col, 0))
            y += 0.72
    # Cuadrado de control de 5 x 5 cm (convencion de patrones PDF, ver fuentes).
    cx0, cy0, cx1, cy1 = 12.0, 1.2, 17.0, 6.2
    p0 = pdf_xy(cx0, cy0, col, 0)
    p1 = pdf_xy(cx1, cy1, col, 0)
    out.append(f"{_f(p0[0])} {_f(p0[1])} {_f(p1[0] - p0[0])} {_f(p1[1] - p0[1])} re S")
    etiqueta = t.get("control", "control: 5 x 5 cm")
    out.append(_texto(cx0, cy1 + 0.8, 7.0, etiqueta, col, 0))
    return "\n".join(out)


def _flecha(tip: P, u: P, col: int, fila: int, off: P) -> str:
    """Triangulo relleno de 0,22 cm en la punta de una linea de hilo."""
    px, py = tip
    ux, uy = u
    vx, vy = -uy, ux
    b = (px - ux * 0.55, py - uy * 0.55)
    p1 = pdf_xy(px, py, col, fila)
    p2 = pdf_xy(b[0] + vx * 0.22 + off[0] * 0, b[1] + vy * 0.22, col, fila)
    p3 = pdf_xy(b[0] - vx * 0.22, b[1] - vy * 0.22, col, fila)
    return f"{_f(p1[0])} {_f(p1[1])} m {_f(p2[0])} {_f(p2[1])} l {_f(p3[0])} {_f(p3[1])} l h f"


def _pieza_cmds(pp: PiezaPlano, params: ParametrosCorte, col: int, fila: int, lang: str) -> str:
    t = NOMBRES[lang]
    piece = pp.piece
    off = pp.off
    out: list[str] = []
    corte = outline_corte(piece, params)
    # Contorno de corte: continuo; contorno de costura: trazos.
    out.append("0.9 w 0 0 0 RG [] 0 d")
    out.append(_path_outline(corte, off, col, fila) + " S")
    out.append("0.45 w 0 0 0 RG [3 2] 0 d")
    out.append(_path_outline(piece.outline.closed(), off, col, fila) + " S")
    out.append("0.5 w 0.12 0.44 0.29 RG [2 1] 0 d")
    for marca in piece.marks:
        out.append(_path_outline(marca, off, col, fila) + " S")
    out.append("0.35 w 0.25 0.1 0.05 RG [2 2] 0 d")
    for dart in piece.darts:
        out.append(_linea(dart.p1, dart.apex, col, fila, off) + " S")
        out.append(_linea(dart.apex, dart.p2, col, fila, off) + " S")
    out.append("0.6 w 0 0 0 RG [] 0 d")
    for afuera, adentro in piques_corte(piece, params):
        out.append(_linea(afuera, adentro, col, fila, off) + " S")
    if piece.grainline:
        (g0, g1) = piece.grainline
        dx = g1[0] - g0[0]
        dy = g1[1] - g0[1]
        norm = math.hypot(dx, dy)
        if norm > 0:
            u = (dx / norm, dy / norm)
            out.append("0.3 w")
            out.append(_linea(g0, g1, col, fila, off) + " S")
            a0 = (g0[0] + off[0], g0[1] + off[1])
            a1 = (g1[0] + off[0], g1[1] + off[1])
            out.append(_flecha(a1, u, col, fila, (0.0, 0.0)))
            out.append(_flecha(a0, (-u[0], -u[1]), col, fila, (0.0, 0.0)))
    # Etiqueta solo en la pagina que contiene el centro de la pieza.
    x0, y0, x1, y1 = _bbox_outline(piece.outline)
    cx = (x0 + x1) / 2.0 + off[0]
    cy = (y0 + y1) / 2.0 + off[1]
    if y1 - y0 < 8.0:  # pieza angosta (cuello de rib): rotulo debajo del contorno
        cy = y1 + off[1] + 2.0
    if _intersecta((cx, cy, cx + 0.01, cy + 0.01), col, fila):
        nombre = t.get(piece.key, piece.key)
        detalle = t["al_hilo"] if piece.fold else t["cortar"].format(n=piece.cut)
        out.append("0 0 0 rg")
        out.append(_texto(cx - _ancho_texto(nombre, 8.0) / 2.0, cy, 8.0, nombre, col, fila))
        out.append(
            "0.35 0.35 0.35 rg "
            + _texto(cx - _ancho_texto(detalle, 6.5) / 2.0, cy + 0.9, 6.5, detalle, col, fila)
        )
    return "\n".join(out)


def paginas_contenido(
    pattern: CortePattern, params: ParametrosCorte | None = None, lang: str = "es"
) -> list[str]:
    """Content stream de cada pagina A4, en orden de armado (fila, columna)."""
    params = params or ParametrosCorte()
    plano = armar_plano(pattern, params)
    paginas: list[str] = []
    total = plano.paginas
    for fila in range(plano.filas):
        for col in range(plano.cols):
            n = fila * plano.cols + col + 1
            out: list[str] = []
            # Borde de armado del tile y recorte: en coordenadas de PAGINA
            # (el area util es siempre el mismo rectangulo de la hoja).
            bx = MARGEN_HOJA_CM * CM_PT
            by = (A4_H_CM - MARGEN_HOJA_CM) * CM_PT
            out.append("q 0.7 w 0 0 0 RG [] 0 d")
            out.append(f"{_f(bx)} {_f(by)} {_f(TILE_W_CM * CM_PT)} {_f(-TILE_H_CM * CM_PT)} re S")
            # Etiqueta de pagina arriba a la izquierda, dentro del borde.
            out.append("0.35 0.35 0.35 rg")
            out.append(
                _texto(
                    col * TILE_W_CM + 0.35,
                    fila * TILE_H_CM + 0.85,
                    6.0,
                    f"Hoja {n} de {total} · fila {fila + 1}, columna {col + 1}",
                    col,
                    fila,
                )
            )
            out.append("0 0 0 rg")
            # Recorte al area util para dibujar el contenido.
            out.append(
                f"q {_f(bx)} {_f(by)} {_f(TILE_W_CM * CM_PT)} {_f(-TILE_H_CM * CM_PT)} re W n"
            )
            if fila == 0 and col == 0:
                out.append(_header(plano, pattern, params, col, lang))
            for pp in plano.piezas:
                if _intersecta(pp.bbox, col, fila):
                    out.append(_pieza_cmds(pp, params, col, fila, lang))
            out.append("Q")
            out.append("Q")
            paginas.append("\n".join(out))
    return paginas


def pagina_texto(lineas: list[str]) -> str:
    """Pagina A4 de texto (hoja de instrucciones), Helvetica 9,5 pt."""
    out = ["0 0 0 rg"]
    y = (A4_H_CM - 2.0) * CM_PT
    for i, linea in enumerate(lineas):
        titulo = i == 0
        size = 13.0 if titulo else 9.5
        out.append(f"BT /F1 {_f(size)} Tf {_f(2.0 * CM_PT)} {_f(y)} Td ({_texto_pdf(linea)}) Tj ET")
        y -= (0.75 if titulo else 0.5) * CM_PT
        if y < 1.5 * CM_PT:
            break
    return "\n".join(out)


def pattern_pdf(
    pattern: CortePattern,
    params: ParametrosCorte | None = None,
    lang: str = "es",
    hoja_texto: list[str] | None = None,
) -> bytes:
    """PDF A4 completo del patron, determinista (sin fechas ni IDs al azar).

    `hoja_texto`: renglones de una hoja final (instrucciones de armado)."""
    contenidos = paginas_contenido(pattern, params, lang)
    if hoja_texto:
        contenidos = [*contenidos, pagina_texto(hoja_texto)]
    n_pag = len(contenidos)
    page_ids = [4 + 2 * i for i in range(n_pag)]
    cuerpo: dict[int, bytes] = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: (
            "<< /Type /Pages /Count "
            + str(n_pag)
            + " /Kids ["
            + " ".join(f"{i} 0 R" for i in page_ids)
            + "] >>"
        ).encode("ascii"),
        3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    }
    w_pt = A4_W_CM * CM_PT
    h_pt = A4_H_CM * CM_PT
    for pid, contenido in zip(page_ids, contenidos, strict=True):
        cuerpo[pid] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {_f(w_pt)} {_f(h_pt)}] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {pid + 1} 0 R >>"
        ).encode("ascii")
        data = contenido.encode("ascii")
        cuerpo[pid + 1] = (
            f"<< /Length {len(data)} >>\nstream\n".encode("ascii") + data + b"\nendstream"
        )
    salida = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = [0]
    for oid in range(1, 4 + 2 * n_pag):
        offsets.append(len(salida))
        salida += f"{oid} 0 obj\n".encode("ascii") + cuerpo[oid] + b"\nendobj\n"
    xref_pos = len(salida)
    n_obj = 4 + 2 * n_pag
    salida += f"xref\n0 {n_obj}\n".encode("ascii")
    salida += b"0000000000 65535 f \n"
    for off in offsets[1:]:
        salida += f"{off:010d} 00000 n \n".encode("ascii")
    salida += (
        f"trailer\n<< /Size {n_obj} /Root 1 0 R "
        "/ID [<5354594c452d53545544494f2d434f525445> <5354594c452d53545544494f2d434f525445>] >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    ).encode("ascii")
    return bytes(salida)
