"""Controles de forma de la remera de punto.

Las proporciones son ASUNCION documentada en docs/fuentes.md ("Controles de
forma"), tomadas de bloques de remera estandar (Aldrich; BurdaStyle). Vive
fuera del nucleo: es conocimiento de esta prenda, no una invariante general.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from engine.corte.costuras import rangos_borde
from engine.corte.geometry import Cubic, P, Segment, p_dist, seg_length, seg_points

if TYPE_CHECKING:
    from engine.corte.patron import CortePattern, Piece
    from engine.corte.verificar import CorteReport


def aplica(patron: CortePattern) -> bool:
    return patron.familia == "remera"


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

    Sin mapa de costuras (piezas sin etiquetas de borde) esas medidas no existen y no
    se devuelven: quedan las de la manga, que salen de la geometria sola. El control
    lo declara como limite conocido, no como molde cubierto.
    """
    pieza_esp = pattern.piece("espalda")
    pieza_del = pattern.piece("delantera")
    esp = pieza_esp.outline.closed().segments
    del_ = pieza_del.outline.closed().segments
    manga = pattern.piece("manga").outline.closed().segments
    m: dict[str, float] = {}
    # Escote, hombro, sisa y simetria se leen por nombre de borde: si el molde no
    # trae el mapa (piezas sin etiquetas) no hay forma de saber cual tramo es cual,
    # y esas medidas no se devuelven. Queda solo la manga, que sale de la geometria.
    if _tiene_mapa(pieza_esp, pieza_del):
        _metricas_del_mapa(m, pieza_esp, pieza_del, esp, del_)
    # Manga: altura de copa, relacion con la sisa, simetria.
    cap = manga[0:2]
    top = manga[0].b
    m["copa_altura"] = manga[0].a[1] - top[1]
    if "sisa_profundidad" in m:
        m["copa_sobre_sisa"] = m["copa_altura"] / max(m["sisa_profundidad"], 1e-9)
    m["manga_biceps"] = manga[1].b[0] - manga[0].a[0]
    ys = [p[1] for p in _pts(cap)]
    m["copa_sube_y_baja"] = float(min(ys) >= top[1] - 1e-9)
    # Delantera mas profunda que espalda en la copa: largos de cada mitad.
    esp_largo = seg_length(manga[0])
    del_largo = seg_length(manga[1])
    m["copa_mitad_espalda"] = esp_largo
    m["copa_mitad_delantera"] = del_largo
    # Copa contra sisa: la copa tiene que ir MAS larga, y esa diferencia es la
    # holgura que se reparte al coser (D115). Si la sisa es mas larga, la manga no
    # cubre la sisa sin estirar la tela.
    sisa = sum(
        pieza.outline.sub_outline(i, j).length()
        for pieza in (pieza_esp, pieza_del)
        for _, (i, j) in rangos_borde(pieza, "sisa")
    )
    m["copa_menos_sisa"] = esp_largo + del_largo - sisa
    return m


BORDES_DEL_MAPA = ("cuello", "hombro", "sisa", "costado", "dobladillo")


def _tiene_mapa(pieza_esp: Piece, pieza_del: Piece) -> bool:
    """Si el molde declara los bordes que el control de forma necesita leer."""
    etiquetas = {e for p in (pieza_esp, pieza_del) for e in p.edges}
    return set(BORDES_DEL_MAPA) <= etiquetas


def _metricas_del_mapa(
    m: dict[str, float],
    pieza_esp: Piece,
    pieza_del: Piece,
    esp: tuple[Segment, ...],
    del_: tuple[Segment, ...],
) -> None:
    """Medidas que se leen por nombre de borde (escote, hombro, sisa, simetria)."""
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
    "copa_menos_sisa": (1.5, 3.0),
    "sisa_profundidad": (16.0, 26.0),
}


def controlar(pattern: CortePattern, report: CorteReport) -> None:
    """Proporciones de una remera estandar (ASUNCION en docs/fuentes.md)."""
    m = metricas_remera(pattern)
    if "escote_caida_delantera" not in m:
        # Sin mapa de costuras no se sabe cual tramo es el escote, el hombro ni la sisa:
        # el control de proporciones no aplica. Se declara como limite conocido (no como
        # ok ni como fallo) y se controla solo la manga, que sale de la geometria.
        report.no_aplica(
            "forma_remera",
            "sin mapa de costuras: escote, hombro, sisa y simetria sin controlar (limite conocido)",
        )
        if not m["copa_sube_y_baja"]:
            report.add("forma_remera", "la copa de la manga se hunde por debajo de su punta")
        return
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
