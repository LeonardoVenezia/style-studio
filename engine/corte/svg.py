"""Render SVG de patrones de corte.

Dibuja cada pieza con su contorno de costura, pinzas, piques, hilo de tela
y etiqueta. Las piezas se disponen en estantes (filas), separadas por un margen fijo.
Determinista: el dibujo sale solo de la geometria verificada.
"""

from __future__ import annotations

import html
import math

from engine.corte.geometry import Cubic, Outline, P
from engine.corte.margenes import outline_corte, piques_corte
from engine.corte.medidas import ParametrosCorte
from engine.corte.patron import CortePattern, Piece

_MARGEN = 3.0
_PAD = 4.0

NOMBRES = {
    "es": {
        "trasera": "Trasera",
        "delantera": "Delantera",
        "espalda": "Espalda",
        "manga": "Manga",
        "cuello": "Cuello (rib)",
        "puno": "Puño",
        "bolsillo_delantero": "Bolsillo del.",
        "bolsillo_trasero": "Bolsillo tras.",
        "bolsillo": "Bolsillo",
        "vivo": "Vivo",
        "bolsa": "Bolsa",
        "cinturilla": "Cinturilla",
        "cuerpo_espalda": "Cuerpo espalda",
        "cuerpo_delantera": "Cuerpo delantera",
        "falda_trasera": "Falda trasera",
        "falda_delantera": "Falda delantera",
        "volado_1": "Volado 1 (arriba)",
        "volado_2": "Volado 2",
        "volado_3": "Volado 3",
        "volado_4": "Volado 4",
        "al_hilo": "cortar al hilo doblado",
        "cortar": "cortar {n}",
        "hilo_tela": "hilo de tela",
        "control": "control: 5 x 5 cm",
    },
    "en": {
        "trasera": "Back",
        "delantera": "Front",
        "espalda": "Back",
        "manga": "Sleeve",
        "cuello": "Neckband (rib)",
        "puno": "Cuff",
        "bolsillo_delantero": "Pocket (front)",
        "bolsillo_trasero": "Pocket (back)",
        "bolsillo": "Pocket",
        "vivo": "Welt",
        "bolsa": "Pocket bag",
        "cinturilla": "Waistband",
        "volado_1": "Tier 1 (top)",
        "volado_2": "Tier 2",
        "volado_3": "Tier 3",
        "volado_4": "Tier 4",
        "al_hilo": "cut on fold",
        "cortar": "cut {n}",
        "hilo_tela": "grainline",
        "control": "test square: 5 x 5 cm",
    },
}

FAMILIAS = {
    "es": {
        "pollera": "Pollera recta",
        "pantalon": "Pantalon",
        "remera": "Remera",
        "vestido": "Vestido",
    },
    "en": {
        "pollera": "Straight skirt",
        "pantalon": "Trousers",
        "remera": "T-shirt",
        "vestido": "Dress",
    },
}


def titulo_patron(pattern: CortePattern, lang: str) -> str:
    """Nombre de la prenda para el titulo: la pollera de volados no es la recta."""
    if pattern.familia == "pollera" and "niveles" in pattern.meta:
        n = int(pattern.meta["niveles"])
        return f"Pollera de {n} volados" if lang == "es" else f"Tiered skirt ({n} tiers)"
    return FAMILIAS[lang].get(pattern.familia, pattern.familia)


def _path_d(outline: Outline, off: P) -> str:
    parts: list[str] = []
    for i, seg in enumerate(outline.segments):
        if i == 0:
            parts.append(f"M {seg.a[0] + off[0]:.2f} {seg.a[1] + off[1]:.2f}")
        if isinstance(seg, Cubic):
            parts.append(
                f"C {seg.c1[0] + off[0]:.2f} {seg.c1[1] + off[1]:.2f} "
                f"{seg.c2[0] + off[0]:.2f} {seg.c2[1] + off[1]:.2f} "
                f"{seg.b[0] + off[0]:.2f} {seg.b[1] + off[1]:.2f}"
            )
        else:
            parts.append(f"L {seg.b[0] + off[0]:.2f} {seg.b[1] + off[1]:.2f}")
    parts.append("Z")
    return " ".join(parts)


def _bbox(outline: Outline) -> tuple[float, float, float, float]:
    pts = outline.points(n=24)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _fmt(v: float) -> str:
    return f"{v:.2f}"


def _piece_svg(piece: Piece, off: P, lang: str, params: ParametrosCorte) -> str:
    t = NOMBRES[lang]
    out: list[str] = []
    # Contorno de corte (con margenes): continuo fino gris, detras.
    corte = outline_corte(piece, params)
    d_corte = _path_d(corte, off)
    out.append(f'<path d="{d_corte}" fill="#fdf6ec" stroke="#8a8a8a" stroke-width="0.1"/>')
    # Contorno de costura: trazo principal.
    d = _path_d(piece.outline, off)
    out.append(f'<path d="{d}" fill="none" stroke="#2b2b2b" stroke-width="0.15"/>')
    for marca in piece.marks:
        out.append(
            f'<path d="{_path_d(marca, off)}" fill="none" stroke="#1f6f4a" '
            f'stroke-width="0.12" stroke-dasharray="0.8 0.4"/>'
        )
    for dart in piece.darts:
        p1 = (dart.p1[0] + off[0], dart.p1[1] + off[1])
        p2 = (dart.p2[0] + off[0], dart.p2[1] + off[1])
        ap = (dart.apex[0] + off[0], dart.apex[1] + off[1])
        out.append(
            f'<path d="M {_fmt(p1[0])} {_fmt(p1[1])} L {_fmt(ap[0])} {_fmt(ap[1])} '
            f'L {_fmt(p2[0])} {_fmt(p2[1])}" fill="none" stroke="#b3541e" '
            f'stroke-width="0.1" stroke-dasharray="0.6 0.3"/>'
        )
    for afuera, adentro in piques_corte(piece, params):
        nx0, ny0 = afuera[0] + off[0], afuera[1] + off[1]
        nx1, ny1 = adentro[0] + off[0], adentro[1] + off[1]
        out.append(
            f'<path d="M {_fmt(nx0)} {_fmt(ny0)} L {_fmt(nx1)} {_fmt(ny1)}" '
            f'stroke="#2b2b2b" stroke-width="0.2"/>'
        )
    if piece.grainline:
        (gx0, gy0), (gx1, gy1) = piece.grainline
        out.append(
            f'<path d="M {_fmt(gx0 + off[0])} {_fmt(gy0 + off[1])} '
            f'L {_fmt(gx1 + off[0])} {_fmt(gy1 + off[1])}" stroke="#4a6fa5" '
            f'stroke-width="0.08" marker-end="url(#flecha)" marker-start="url(#flecha)"/>'
        )
    nombre = t.get(piece.key, piece.key)
    detalle = t["al_hilo"] if piece.fold else t["cortar"].format(n=piece.cut)
    x0, y0, x1, y1 = _bbox(piece.outline)
    cx = (x0 + x1) / 2.0 + off[0]
    cy = (y0 + y1) / 2.0 + off[1]
    if y1 - y0 < 8.0:  # pieza angosta (cuello de rib): rotulo debajo, sin pisar el contorno
        cy = y1 + off[1] + 4.0
    out.append(
        f'<text x="{_fmt(cx)}" y="{_fmt(cy)}" text-anchor="middle" '
        f'font-size="2.6" font-family="sans-serif">{html.escape(nombre)}</text>'
    )
    out.append(
        f'<text x="{_fmt(cx)}" y="{_fmt(cy + 3.0)}" text-anchor="middle" '
        f'font-size="2.0" font-family="sans-serif" fill="#555">{html.escape(detalle)}</text>'
    )
    return "\n".join(out)


def pattern_svg(
    pattern: CortePattern, lang: str = "es", params: ParametrosCorte | None = None
) -> str:
    """Devuelve el SVG completo del patron, piezas en fila (cm = 10 px)."""
    params = params or ParametrosCorte()
    scale = 10.0
    # Las piezas van en estantes: se llena una fila hasta un ancho razonable y se
    # sigue abajo. Antes iban todas en una sola fila y una cinturilla de 83 cm al
    # lado de dos polleras dejaba media imagen en blanco y las piezas chiquitas.
    medidas = []
    area = 0.0
    for piece in pattern.pieces:
        x0, y0, x1, y1 = _bbox(outline_corte(piece, params))
        w, h = x1 - x0, y1 - y0
        medidas.append((piece, x0, y0, w, h))
        area += w * h
    objetivo = max([w for _, _, _, w, _ in medidas] + [math.sqrt(area * 1.6)])

    layouts: list[tuple[Piece, P, float, float]] = []
    x_cursor = _PAD
    y_fila = _PAD
    alto_fila = 0.0
    ancho_usado = _PAD
    for piece, x0, y0, w, h in medidas:
        if x_cursor > _PAD and x_cursor + w > objetivo:
            y_fila += alto_fila + _MARGEN
            x_cursor = _PAD
            alto_fila = 0.0
        off = (x_cursor - x0, y_fila - y0)
        layouts.append((piece, off, w, h))
        x_cursor += w + _MARGEN
        ancho_usado = max(ancho_usado, x_cursor - _MARGEN)
        alto_fila = max(alto_fila, h)
    ancho_total = ancho_usado + _PAD
    alto_total = y_fila + alto_fila + _PAD + 6.0

    titulo = titulo_patron(pattern, lang)
    body = "\n".join(_piece_svg(piece, off, lang, params) for piece, off, _, _ in layouts)
    return f"""<svg xmlns="http://www.w3.org/2000/svg"
  width="{_fmt(ancho_total * scale)}mm" height="{_fmt(alto_total * scale)}mm"
  viewBox="0 0 {_fmt(ancho_total)} {_fmt(alto_total)}">
<defs>
  <marker id="flecha" markerWidth="6" markerHeight="6" refX="3" refY="3" orient="auto">
    <path d="M 0 0 L 6 3 L 0 6 z" fill="#4a6fa5"/>
  </marker>
</defs>
<text x="{_fmt(_PAD)}" y="{_fmt(alto_total - 2.0)}" font-size="3" font-family="sans-serif">
{html.escape(titulo)} - {html.escape(pattern.nombre_talle)}</text>
{body}
</svg>
"""
