"""Controles geometricos objetivos de un patron de corte.

Ademas de que las costuras midan lo mismo (verificar.py), un molde tiene que
estar bien dibujado: ninguna linea se sale de su pieza ni se cruza consigo
misma, las pinzas, el hilo y los rotulos caen dentro, las piezas no se
pisan en la hoja y, en la remera, las formas siguen las proporciones de un
molde estandar. Todo es calculo determinista (nada sale de un LLM).

Rangos de la remera: ASUNCION documentada en docs/fuentes.md ("Controles de
forma"), tomados de bloques de remera estandar (Aldrich; BurdaStyle).
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from engine.corte.geometry import Cubic, P, Segment, p_dist, seg_points
from engine.corte.margenes import distancia_minima, outline_corte
from engine.corte.medidas import ParametrosCorte
from engine.corte.patron import CortePattern, Piece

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
    corte = outline_corte(piece, params).points(n=1)[:-1] or []
    if autointersecciones(costura):
        report.add("linea_cruzada", f"{piece.key}: la linea de costura se cruza consigo misma")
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


def _pts(seg_list: object) -> list[P]:
    return [p for s in seg_list for p in seg_points(s, 32)]  # type: ignore[attr-defined]


def _angulo(u: P, v: P) -> float:
    n = math.hypot(*u) * math.hypot(*v)
    if n == 0.0:
        return 0.0
    c = (u[0] * v[0] + u[1] * v[1]) / n
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def _tramos_de(pieza: Piece, borde: str) -> list[int]:
    """Indices de los segmentos de un borde, por nombre (no por posicion)."""
    return [i for i, etiqueta in enumerate(pieza.edges) if etiqueta == borde]


def _tangente_final(seg: Segment) -> tuple[float, float]:
    if isinstance(seg, Cubic):
        return (seg.b[0] - seg.c2[0], seg.b[1] - seg.c2[1])
    return (seg.b[0] - seg.a[0], seg.b[1] - seg.a[1])


def _tangente_inicial(seg: Segment) -> tuple[float, float]:
    if isinstance(seg, Cubic):
        return (seg.c1[0] - seg.a[0], seg.c1[1] - seg.a[1])
    return (seg.b[0] - seg.a[0], seg.b[1] - seg.a[1])


def metricas_remera(pattern: CortePattern) -> dict[str, float]:
    """Medidas de forma de la remera, para controlar y para mostrar.

    Los bordes se buscan por nombre: el escote puede tener uno o dos tramos (redondo,
    en V, barco o cuadrado) y los indices fijos dejaban de apuntar a lo mismo.
    """
    pieza_esp = pattern.piece("espalda")
    pieza_del = pattern.piece("delantera")
    esp = pieza_esp.outline.closed().segments
    del_ = pieza_del.outline.closed().segments
    manga = pattern.piece("manga").outline.closed().segments
    m: dict[str, float] = {}
    # Escote: profundidad y ancho (arranca en el centro y termina en el hombro).
    cuello_esp = _tramos_de(pieza_esp, "cuello")
    cuello_del = _tramos_de(pieza_del, "cuello")
    m["escote_caida_espalda"] = esp[cuello_esp[0]].a[1] - esp[cuello_esp[-1]].b[1]
    m["escote_caida_delantera"] = del_[cuello_del[0]].a[1] - del_[cuello_del[-1]].b[1]
    m["escote_ancho"] = del_[cuello_del[-1]].b[0]
    m["escote_ancho_dif"] = abs(del_[cuello_del[-1]].b[0] - esp[cuello_esp[-1]].b[0])
    m["escote_tramos"] = float(len(cuello_del))
    m["escote_curvo"] = 1.0 if isinstance(del_[cuello_del[-1]], Cubic) else 0.0
    # Hombro: pendiente en grados.
    h = del_[_tramos_de(pieza_del, "hombro")[0]]
    m["hombro_pendiente"] = math.degrees(math.atan2(h.b[1] - h.a[1], h.b[0] - h.a[0]))
    m["hombro_largo"] = p_dist(h.a, h.b)
    # Angulo del escote con el hombro (180 = continuo, 90 = esquina limpia).
    neck = del_[cuello_del[-1]]
    tan_n = _tangente_final(neck)
    tan_h = (h.b[0] - h.a[0], h.b[1] - h.a[1])
    m["escote_hombro_angulo"] = _angulo(tan_n, tan_h)
    # Escote horizontal al salir del doblez.
    t0 = _tangente_inicial(del_[cuello_del[0]])
    m["escote_angulo_doblez"] = _angulo(t0, (1.0, 0.0))
    # Sisa: profundidad (hombro a axila), curvatura (flecha) y monotonia.
    ar = del_[_tramos_de(pieza_del, "sisa")[0]]
    m["sisa_profundidad"] = ar.b[1] - ar.a[1]
    puntos = seg_points(ar, 64)
    chord_len = p_dist(ar.a, ar.b)
    dev = max(
        abs((ar.b[0] - ar.a[0]) * (ar.a[1] - p[1]) - (ar.a[0] - p[0]) * (ar.b[1] - ar.a[1]))
        / chord_len
        for p in puntos
    )
    m["sisa_flecha"] = dev
    m["sisa_monotona"] = float(all(puntos[i + 1][1] >= puntos[i][1] - 1e-9 for i in range(63)))
    m["sisa_dif_espalda_delantera"] = abs(
        esp[_tramos_de(pieza_esp, "sisa")[0]].b[1] - del_[_tramos_de(pieza_del, "sisa")[0]].b[1]
    )
    # Simetria espalda/delantera: mismo ancho, largo y axila.
    m["ancho_dif"] = abs(
        esp[_tramos_de(pieza_esp, "costado")[0]].a[0]
        - del_[_tramos_de(pieza_del, "costado")[0]].a[0]
    )
    m["largo_dif"] = abs(
        esp[_tramos_de(pieza_esp, "dobladillo")[0]].a[1]
        - del_[_tramos_de(pieza_del, "dobladillo")[0]].a[1]
    )
    # Manga: altura de copa, relacion con la sisa, simetria.
    cap = manga[0:2]
    top = manga[0].b
    m["copa_altura"] = manga[0].a[1] - top[1]
    m["copa_sobre_sisa"] = m["copa_altura"] / max(m["sisa_profundidad"], 1e-9)
    m["manga_biceps"] = manga[1].b[0] - manga[0].a[0]
    ys = [p[1] for p in _pts(cap)]
    m["copa_sube_y_baja"] = float(min(ys) >= top[1] - 1e-9)
    # Delantera mas profunda que espalda en la copa: largos de cada mitad.
    from engine.corte.geometry import seg_length

    esp_largo = seg_length(manga[0])
    del_largo = seg_length(manga[1])
    m["copa_mitad_espalda"] = esp_largo
    m["copa_mitad_delantera"] = del_largo
    return m


RANGOS_REMERA: dict[str, tuple[float, float]] = {
    "escote_caida_espalda": (1.0, 3.0),
    "escote_caida_delantera": (6.0, 14.0),
    "escote_ancho": (5.5, 11.0),
    "escote_ancho_dif": (0.0, 1.0),
    "hombro_pendiente": (8.0, 25.0),
    "escote_hombro_angulo": (70.0, 120.0),
    "escote_angulo_doblez": (0.0, 20.0),
    "sisa_flecha": (1.5, 4.5),
    "sisa_dif_espalda_delantera": (0.0, 0.01),
    "ancho_dif": (0.0, 0.01),
    "largo_dif": (0.0, 0.01),
    "copa_sobre_sisa": (0.45, 0.70),
    "sisa_profundidad": (16.0, 26.0),
}


def _controles_remera(pattern: CortePattern, report: CorteReport) -> None:
    m = metricas_remera(pattern)
    rangos = dict(RANGOS_REMERA)
    # La forma del escote sale de la geometria: recto de un tramo es V, recto de dos es
    # cuadrado, curvo y poco profundo es barco, y el resto es el redondo de la fuente.
    tipo = "redondo"
    if not m["escote_curvo"]:
        tipo = "cuadrado" if m["escote_tramos"] >= 2 else "en_v"
    elif m["escote_caida_delantera"] <= 4.0:
        tipo = "barco"
    if tipo in ("en_v", "cuadrado", "barco"):
        # La esquina del hombro es mas aguda que en el redondo y la caida del delantero
        # puede ser chica (barco) o muy grande (V).
        rangos["escote_hombro_angulo"] = (40.0, 135.0)
    if tipo == "en_v":
        rangos["escote_caida_delantera"] = (1.5, 26.0)
        # La V sale en diagonal desde el centro: el angulo con la horizontal es grande.
        rangos["escote_angulo_doblez"] = (20.0, 85.0)
    elif tipo == "cuadrado":
        rangos["escote_caida_delantera"] = (1.5, 26.0)
    elif tipo == "barco":
        rangos["escote_caida_delantera"] = (1.0, 5.0)
        # En el barco el escote cruza casi paralelo al hombro: el angulo es chico a proposito.
        rangos["escote_hombro_angulo"] = (15.0, 135.0)
    for nombre, (lo, hi) in rangos.items():
        v = m[nombre]
        if not lo <= v <= hi:
            report.add("forma_remera", f"{nombre} = {v:.2f} fuera de {lo:g} a {hi:g}")
    if not m["sisa_monotona"]:
        report.add("forma_remera", "la sisa vuelve hacia arriba (curva con lazo)")
    if not m["copa_sube_y_baja"]:
        report.add("forma_remera", "la copa de la manga se hunde por debajo de su punta")
    if tipo == "redondo" and m["escote_caida_delantera"] <= m["escote_caida_espalda"] + 2.0:
        # En el barco el delantero y la espalda quedan casi iguales a proposito.
        report.add("forma_remera", "el escote delantero no es mas profundo que el trasero")
    # La sisa de la remera debe tener profundidad cercana al dato "sisa" de medidas
    # (se controla con la altura de copa relativa arriba).


def _controles_volados(pattern: CortePattern, report: CorteReport) -> None:
    """Pollera de volados: fruncido razonable (ni plano ni amontonado)."""
    f = pattern.meta["fruncido"]
    if not 1.3 <= f <= 2.0:
        report.add("forma_volados", f"fruncido entre niveles {f:.2f} fuera de 1,3 a 2,0")
    fc = pattern.meta["fruncido_cintura"]
    if not 1.0 <= fc <= 2.0:
        report.add("forma_volados", f"fruncido en la cintura {fc:.2f} fuera de 1,0 a 2,0")


def controles_geometricos(
    pattern: CortePattern, report: CorteReport, params: ParametrosCorte | None = None
) -> None:
    params = params or ParametrosCorte()
    for piece in pattern.pieces:
        _controles_pieza(piece, params, report)
    _controles_plano(pattern, params, report)
    if pattern.familia == "remera":
        _controles_remera(pattern, report)
    if "niveles" in pattern.meta:
        _controles_volados(pattern, report)
