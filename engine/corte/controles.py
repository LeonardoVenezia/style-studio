"""Controles geometricos objetivos de un patron de corte (el nucleo).

Ademas de que las costuras midan lo mismo (verificar.py), un molde tiene que
estar bien dibujado: ninguna linea se sale de su pieza ni se cruza consigo
misma, las pinzas, el hilo y los rotulos caen dentro, y las piezas no se pisan
en la hoja. Todo es calculo determinista (nada sale de un LLM).

Lo que depende de la prenda (proporciones de una remera estandar, fruncido de
una pollera de volados) NO vive aca: esta en `engine/corte/prendas/`, un modulo
por prenda, y se corre por registro (`controles_de_prenda`). El nucleo no sabe
que prendas existen.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from engine.corte.geometry import P
from engine.corte.margenes import distancia_minima, outline_corte
from engine.corte.medidas import ParametrosCorte
from engine.corte.patron import CortePattern, Piece
from engine.corte.prendas import controles_de_prenda

if TYPE_CHECKING:
    from engine.corte.verificar import CorteReport

EPS = 0.02


def _dentro(p: P, poly: list[P]) -> bool:
    """Punto en poligono (regla par-impar)."""
    x, y = p
    dentro = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            dentro = not dentro
    return dentro


def _cruza(a: P, b: P, c: P, d: P) -> bool:
    def o(p: P, q: P, r: P) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    return o(a, b, c) * o(a, b, d) < -1e-12 and o(c, d, a) * o(c, d, b) < -1e-12


def autointersecciones(poly: list[P]) -> int:
    """Cuantos pares de aristas no contiguas se cruzan en la polilinea cerrada."""
    n = len(poly)
    aristas = [(poly[i], poly[(i + 1) % n]) for i in range(n)]
    cajas = [
        (min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])) for a, b in aristas
    ]
    cuenta = 0
    for i in range(n):
        ci = cajas[i]
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            cj = cajas[j]
            if ci[1] < cj[0] or cj[1] < ci[0] or ci[3] < cj[2] or cj[3] < ci[2]:
                continue
            if _cruza(aristas[i][0], aristas[i][1], aristas[j][0], aristas[j][1]):
                cuenta += 1
    return cuenta


def _dist_borde(p: P, poly: list[P]) -> float:
    return min(distancia_minima([p], poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))


def _controles_pieza(piece: Piece, params: ParametrosCorte, report: CorteReport) -> None:
    costura = piece.outline.closed().points(n=16)
    if autointersecciones(costura):
        report.add("linea_cruzada", f"{piece.key}: la linea de costura se cruza consigo misma")
    # El contorno de corte sale de las etiquetas de borde: sin ellas no hay forma de
    # saber que tramo lleva margen y cual no. Ese control se declara no aplicable en
    # vez de inventar un contorno de corte que se cruza solo. Lo que sigue (pinzas,
    # hilo) se mide contra la linea de costura y se controla igual.
    if not piece.edges:
        report.no_aplica(
            "linea_cruzada",
            f"{piece.key}: sin mapa de costuras no se controla el contorno de corte (limite conocido)",
        )
    else:
        corte = outline_corte(piece, params).points(n=1)[:-1] or []
        if autointersecciones(corte):
            report.add("linea_cruzada", f"{piece.key}: el contorno de corte se cruza consigo mismo")
        # La linea de costura debe quedar adentro de la de corte (margen >= 0).
        afuera = [p for p in costura if not _dentro(p, corte) and _dist_borde(p, corte) > EPS]
        if afuera:
            report.add(
                "costura_fuera_del_corte", f"{piece.key}: {len(afuera)} puntos de costura afuera"
            )
    # Pinzas, hilo y piques dentro de la pieza (en la linea de costura).
    for k, d in enumerate(piece.darts):
        for nombre, pt in (("punta", d.apex), ("borde 1", d.p1), ("borde 2", d.p2)):
            if not _dentro(pt, costura) and _dist_borde(pt, costura) > EPS:
                report.add(
                    "pinza_fuera", f"{piece.key}: pinza {k + 1} ({nombre}) fuera de la pieza"
                )
    if piece.grainline:
        for pt in piece.grainline:
            if not _dentro(pt, costura) and _dist_borde(pt, costura) > EPS:
                report.add("hilo_fuera", f"{piece.key}: la flecha del hilo se sale de la pieza")


def _controles_plano(pattern: CortePattern, params: ParametrosCorte, report: CorteReport) -> None:
    from engine.corte.pdf import armar_plano  # evita import circular

    plano = armar_plano(pattern, params)
    pz = plano.piezas
    for i, a in enumerate(pz):
        ax0, ay0, ax1, ay1 = a.bbox
        if ax0 < -EPS or ax1 > plano.canvas_w + EPS:
            report.add("pieza_fuera_de_hoja", f"{a.piece.key}: se sale del ancho del molde")
        for b in pz[i + 1 :]:
            bx0, by0, bx1, by1 = b.bbox
            if ax0 < bx1 - EPS and bx0 < ax1 - EPS and ay0 < by1 - EPS and by0 < ay1 - EPS:
                report.add("piezas_superpuestas", f"{a.piece.key} y {b.piece.key} se pisan")
        # Rotulo: grande dentro de la pieza; chico, debajo sin pisar a otra.
        nombre = len(a.piece.key) + 8  # "cortar N" ~ 8 caracteres
        w_rot = nombre * 0.55
        cx, cy = (ax0 + ax1) / 2.0, (ay0 + ay1) / 2.0
        if ay1 - ay0 >= 8.0:
            continue
        rect = (cx - w_rot / 2.0, ay1, cx + w_rot / 2.0, ay1 + 4.5)
        for b in pz:
            if b is a:
                continue
            bx0, by0, bx1, by1 = b.bbox
            if rect[0] < bx1 and bx0 < rect[2] and rect[1] < by1 and by0 < rect[3]:
                report.add("rotulo_pisa_pieza", f"rotulo de {a.piece.key} pisa a {b.piece.key}")
        _ = cy


def controles_geometricos(
    pattern: CortePattern, report: CorteReport, params: ParametrosCorte | None = None
) -> None:
    params = params or ParametrosCorte()
    for piece in pattern.pieces:
        _controles_pieza(piece, params, report)
    _controles_plano(pattern, params, report)
    controles_de_prenda(pattern, report)
