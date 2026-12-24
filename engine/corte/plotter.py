"""PDF de plotter: el molde entero en una sola hoja grande, a escala 1:1.

El A4 de `pdf.py` no se toca: son dos salidas del mismo molde. Esta usa las piezas
con su margen de costura, las acomoda en filas dentro del ancho del rollo y arma
una hoja del tamano que ocupan, sin escalar nada.

Regla del ancho: se prueba primero el rollo de 610 mm (24 pulgadas), que es el mas
comun y barato en un taller chico; si no entra, el de 914 mm (36 pulgadas); si no
entra en ninguno, la hoja se calcula igual pero se informa el ancho que haria
falta, sin encoger el molde. Una pieza se gira solo cuando girarla la deja mas
angosta: el ancho es lo que decide si entra en el rollo.
"""

from __future__ import annotations

from dataclasses import dataclass

from engine.corte.geometry import Cubic, Outline, P
from engine.corte.margenes import outline_corte, piques_corte
from engine.corte.medidas import ParametrosCorte
from engine.corte.patron import CortePattern, Piece
from engine.corte.pdf import (
    CM_PT,
    GAP_CM,
    PiezaPlano,
    _bbox_outline,
    _f,
    _rotacionar,
    _texto_pdf,
)

ROLLOS_CM = (61.0, 91.4)  # 24 y 36 pulgadas
MARGEN_CM = 1.0
CUADRO_CM = 5.0  # cuadro de control de escala
ALTO_ENCABEZADO_CM = 6.5  # franja de arriba: cuadro de control y titulo
NOMBRE_PT = 16.0  # 5,6 mm de alto impresos: se lee sin adivinar


@dataclass(frozen=True)
class Hoja:
    """Una hoja de plotter: piezas ubicadas, tamano y si entra en un rollo comun."""

    piezas: tuple[PiezaPlano, ...]
    ancho_cm: float
    alto_cm: float
    rollo_cm: float | None
    ancho_necesario_cm: float
    giradas: tuple[str, ...]

    @property
    def entra(self) -> bool:
        return self.rollo_cm is not None

    def resumen(self) -> dict[str, object]:
        return {
            "ancho_cm": round(self.ancho_cm, 1),
            "alto_cm": round(self.alto_cm, 1),
            "rollo_cm": self.rollo_cm,
            "entra": self.entra,
            "ancho_necesario_cm": round(self.ancho_necesario_cm, 1),
            "giradas": list(self.giradas),
        }


def _medidas(
    patron: CortePattern, params: ParametrosCorte
) -> list[tuple[Piece, float, float, bool]]:
    """Cada pieza con su ancho y alto de corte, girada si asi queda mas angosta."""
    salida: list[tuple[Piece, float, float, bool]] = []
    for pieza in patron.pieces:
        x0, y0, x1, y1 = _bbox_outline(outline_corte(pieza, params))
        w, h = x1 - x0, y1 - y0
        girada = False
        if w > h:  # girarla la deja mas angosta: el ancho manda para el rollo
            otra = _rotacionar(pieza)
            gx0, gy0, gx1, gy1 = _bbox_outline(outline_corte(otra, params))
            pieza, w, h, girada = otra, gx1 - gx0, gy1 - gy0, True
        salida.append((pieza, w, h, girada))
    return salida


def _acomodar(
    medidas: list[tuple[Piece, float, float, bool]],
    ancho_util: float,
    params: ParametrosCorte,
) -> tuple[list[PiezaPlano], float, float]:
    """Columnas balanceadas: cada pieza va a la columna que esta mas baja.

    Se prueban de una a cuatro columnas y se elige el acomodo mas bajo; a igual
    alto, el mas angosto. El ancho decide si entra en el rollo, pero el alto es lo
    que se paga de rollo, asi que conviene apilar en columnas y no en filas largas.
    """
    ordenadas = sorted(medidas, key=lambda m: (-m[2], -m[1]))  # las mas altas primero
    mejor: tuple[float, float, list[PiezaPlano]] | None = None
    for cols in (1, 2, 3, 4):
        col_w = ancho_util / cols
        if any(w > col_w for _, w, _, _ in ordenadas):
            continue
        grupos: list[list[tuple[Piece, float, float, bool]]] = [[] for _ in range(cols)]
        alturas = [ALTO_ENCABEZADO_CM] * cols
        for pieza in ordenadas:
            k = min(range(cols), key=lambda i: alturas[i])
            grupos[k].append(pieza)
            alturas[k] += pieza[2] + GAP_CM
        anchos = [max((w for _, w, _, _ in g), default=0.0) for g in grupos]
        ancho = sum(anchos) + GAP_CM * (cols - 1)
        if ancho > ancho_util:
            continue
        colocadas: list[PiezaPlano] = []
        x = 0.0
        for grupo, ancho_col in zip(grupos, anchos, strict=True):
            y = ALTO_ENCABEZADO_CM
            for pieza, w, h, _ in grupo:
                x0, y0, _, _ = _bbox_outline(outline_corte(pieza, params))
                colocadas.append(
                    PiezaPlano(piece=pieza, off=(x - x0, y - y0), bbox=(x, y, x + w, y + h))
                )
                y += h + GAP_CM
            x += ancho_col + GAP_CM
        alto = max(alturas) - GAP_CM
        if mejor is None or (alto, ancho) < (mejor[0], mejor[1]):
            mejor = (alto, ancho, colocadas)
    assert mejor is not None
    return mejor[2], mejor[1], mejor[0]


def armar_hoja(patron: CortePattern, params: ParametrosCorte) -> Hoja:
    """Acomoda el molde en una hoja, eligiendo el rollo mas chico en el que entra."""
    medidas = _medidas(patron, params)
    giradas = tuple(sorted(pieza.key for pieza, _, _, girada in medidas if girada))
    ancho_pieza = max(w for _, w, _, _ in medidas)
    for rollo in ROLLOS_CM:
        util = rollo - 2 * MARGEN_CM
        if ancho_pieza > util:
            continue
        piezas, ancho, alto = _acomodar(medidas, util, params)
        return Hoja(
            piezas=tuple(piezas),
            ancho_cm=min(rollo, ancho + 2 * MARGEN_CM),
            alto_cm=alto + 2 * MARGEN_CM,
            rollo_cm=rollo,
            ancho_necesario_cm=ancho + 2 * MARGEN_CM,
            giradas=giradas,
        )
    piezas, ancho, alto = _acomodar(medidas, ancho_pieza + GAP_CM, params)
    return Hoja(
        piezas=tuple(piezas),
        ancho_cm=ancho + 2 * MARGEN_CM,
        alto_cm=alto + 2 * MARGEN_CM,
        rollo_cm=None,
        ancho_necesario_cm=ancho + 2 * MARGEN_CM,
        giradas=giradas,
    )


def _xy(x: float, y: float, alto: float) -> P:
    return ((MARGEN_CM + x) * CM_PT, (alto - MARGEN_CM - y) * CM_PT)


def _texto(x: float, y: float, alto: float, size: float, s: str) -> str:
    px, py = _xy(x, y, alto)
    return f"BT /F1 {_f(size)} Tf {_f(px)} {_f(py)} Td ({_texto_pdf(s)}) Tj ET"


def _contorno(o: Outline, off: P, alto: float) -> str:
    partes: list[str] = []
    for i, seg in enumerate(o.segments):
        a = _xy(seg.a[0] + off[0], seg.a[1] + off[1], alto)
        if i == 0:
            partes.append(f"{_f(a[0])} {_f(a[1])} m")
        if isinstance(seg, Cubic):
            c1 = _xy(seg.c1[0] + off[0], seg.c1[1] + off[1], alto)
            c2 = _xy(seg.c2[0] + off[0], seg.c2[1] + off[1], alto)
            b = _xy(seg.b[0] + off[0], seg.b[1] + off[1], alto)
            partes.append(f"{_f(c1[0])} {_f(c1[1])} {_f(c2[0])} {_f(c2[1])} {_f(b[0])} {_f(b[1])} c")
        else:
            b = _xy(seg.b[0] + off[0], seg.b[1] + off[1], alto)
            partes.append(f"{_f(b[0])} {_f(b[1])} l")
    partes.append("h")
    return " ".join(partes)


def _linea(a: P, b: P, off: P, alto: float) -> str:
    pa = _xy(a[0] + off[0], a[1] + off[1], alto)
    pb = _xy(b[0] + off[0], b[1] + off[1], alto)
    return f"{_f(pa[0])} {_f(pa[1])} m {_f(pb[0])} {_f(pb[1])} l"


def _flecha(tip: P, u: P, off: P, alto: float) -> str:
    """Dos lineas cortas en la punta de la flecha del hilo."""
    largo = 0.35
    ang = 0.4
    from math import cos, sin

    partes = []
    for signo in (1.0, -1.0):
        vx = -u[0] * cos(ang) - signo * u[1] * sin(ang)
        vy = -u[1] * cos(ang) + signo * u[0] * sin(ang)
        partes.append(_linea(tip, (tip[0] + vx * largo, tip[1] + vy * largo), off, alto))
    return " ".join(partes)


def contenido_hoja(hoja: Hoja, patron: CortePattern, params: ParametrosCorte) -> str:
    """Comandos PDF de la hoja: contornos de corte, piques, hilo, nombres y control."""
    alto = hoja.alto_cm
    cmds: list[str] = ["0.6 w", "0 J", "0 0 0 RG"]
    for pp in hoja.piezas:
        cmds.append(_contorno(outline_corte(pp.piece, params), pp.off, alto) + " S")
        for a, b in piques_corte(pp.piece, params):
            cmds.append(_linea(a, b, pp.off, alto) + " S")
        if pp.piece.grainline:
            a, b = pp.piece.grainline
            cmds.append(_linea(a, b, pp.off, alto) + " S")
            dx, dy = b[0] - a[0], b[1] - a[1]
            norma = (dx * dx + dy * dy) ** 0.5 or 1.0
            cmds.append(_flecha(b, (dx / norma, dy / norma), pp.off, alto) + " S")
        x0, y0, _, _ = pp.bbox
        cmds.append(_texto(x0 + 0.3, y0 + 0.6, alto, NOMBRE_PT, pp.piece.key.replace("_", " ")))
    # cuadro de control de 5 x 5 y encabezado
    origen = (0.0, 0.0)
    cmds.append(
        _linea(origen, (CUADRO_CM, 0.0), origen, alto)
        + " "
        + _linea((CUADRO_CM, 0.0), (CUADRO_CM, CUADRO_CM), origen, alto)
        + " "
        + _linea((CUADRO_CM, CUADRO_CM), (0.0, CUADRO_CM), origen, alto)
        + " "
        + _linea((0.0, CUADRO_CM), origen, origen, alto)
        + " S"
    )
    cmds.append(
        _texto(
            0.0,
            CUADRO_CM + 0.7,
            alto,
            8.0,
            f"{patron.familia} {patron.talle} - escala 1:1 - hoja {hoja.ancho_cm:.0f} x "
            f"{hoja.alto_cm:.0f} cm - cuadro de control 5 x 5 cm",
        )
    )
    return "\n".join(cmds)


def plotter_pdf(patron: CortePattern, params: ParametrosCorte) -> bytes:
    """PDF de una sola pagina con el tamano de la hoja del plotter."""
    hoja = armar_hoja(patron, params)
    contenido = contenido_hoja(hoja, patron, params).encode("ascii")
    w_pt = hoja.ancho_cm * CM_PT
    h_pt = hoja.alto_cm * CM_PT
    objetos: list[bytes] = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Count 1 /Kids [4 0 R] >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {_f(w_pt)} {_f(h_pt)}] "
            "/Resources << /Font << /F1 3 0 R >> >> /Contents 5 0 R >>"
        ).encode("ascii"),
        f"<< /Length {len(contenido)} >>\nstream\n".encode("ascii") + contenido + b"\nendstream",
    ]
    salida = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for i, cuerpo in enumerate(objetos, start=1):
        offsets.append(len(salida))
        salida += f"{i} 0 obj\n".encode("ascii") + cuerpo + b"\nendobj\n"
    xref = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n".encode("ascii")
    salida += b"0000000000 65535 f \n"
    for off in offsets[1:]:
        salida += f"{off:010d} 00000 n \n".encode("ascii")
    salida += (
        f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R "
        "/ID [<5354594c452d53545544494f2d434f525445> <5354594c452d53545544494f2d434f525445>] >>\n"
        f"startxref\n{xref}\n%%EOF\n"
    ).encode("ascii")
    return bytes(salida)
