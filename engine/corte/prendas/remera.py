"""Controles de forma de la remera de punto.

Las proporciones son ASUNCION documentada en docs/fuentes.md ("Controles de
forma"), tomadas de bloques de remera estandar (Aldrich; BurdaStyle). Vive
fuera del nucleo: es conocimiento de esta prenda, no una invariante general.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from engine.corte.geometry import Cubic, P, p_dist, seg_points

if TYPE_CHECKING:
    from engine.corte.patron import CortePattern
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


def metricas_remera(pattern: CortePattern) -> dict[str, float]:
    """Medidas de forma de la remera, para controlar y para mostrar."""
    esp = pattern.piece("espalda").outline.closed().segments
    del_ = pattern.piece("delantera").outline.closed().segments
    manga = pattern.piece("manga").outline.closed().segments
    m: dict[str, float] = {}
    # Escote: profundidad y ancho (a = centro, g = hombro).
    m["escote_caida_espalda"] = esp[0].a[1] - esp[0].b[1]
    m["escote_caida_delantera"] = del_[0].a[1] - del_[0].b[1]
    m["escote_ancho"] = del_[0].b[0]
    m["escote_ancho_dif"] = abs(del_[0].b[0] - esp[0].b[0])
    # Hombro: pendiente en grados.
    h = del_[1]
    m["hombro_pendiente"] = math.degrees(math.atan2(h.b[1] - h.a[1], h.b[0] - h.a[0]))
    m["hombro_largo"] = p_dist(h.a, h.b)
    # Angulo del escote con el hombro (180 = continuo, 90 = esquina limpia).
    neck = del_[0]
    assert isinstance(neck, Cubic)
    tan_n = (neck.b[0] - neck.c2[0], neck.b[1] - neck.c2[1])
    tan_h = (h.b[0] - h.a[0], h.b[1] - h.a[1])
    m["escote_hombro_angulo"] = _angulo(tan_n, tan_h)
    # Escote horizontal al salir del doblez.
    t0 = (neck.c1[0] - neck.a[0], neck.c1[1] - neck.a[1])
    m["escote_angulo_doblez"] = _angulo(t0, (1.0, 0.0))
    # Sisa: profundidad (hombro a axila), curvatura (flecha) y monotonia.
    ar = del_[2]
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
    m["sisa_dif_espalda_delantera"] = abs(esp[2].b[1] - del_[2].b[1])
    # Simetria espalda/delantera: mismo ancho, largo y axila.
    m["ancho_dif"] = abs(esp[3].a[0] - del_[3].a[0])
    m["largo_dif"] = abs(esp[4].a[1] - del_[4].a[1])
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


def controlar(pattern: CortePattern, report: CorteReport) -> None:
    """Proporciones de una remera estandar (ASUNCION en docs/fuentes.md)."""
    m = metricas_remera(pattern)
    for nombre, (lo, hi) in RANGOS_REMERA.items():
        v = m[nombre]
        if not lo <= v <= hi:
            report.add("forma_remera", f"{nombre} = {v:.2f} fuera de {lo:g} a {hi:g}")
    if not m["sisa_monotona"]:
        report.add("forma_remera", "la sisa vuelve hacia arriba (curva con lazo)")
    if not m["copa_sube_y_baja"]:
        report.add("forma_remera", "la copa de la manga se hunde por debajo de su punta")
    if m["escote_caida_delantera"] <= m["escote_caida_espalda"] + 2.0:
        report.add("forma_remera", "el escote delantero no es mas profundo que el trasero")
    # La sisa de la remera debe tener profundidad cercana al dato "sisa" de medidas
    # (se controla con la altura de copa relativa arriba).
