"""Exporta un molde a `.ffbrc`, el archivo que lee el motor de 3D (FormFabric).

El contenedor es un ZIP con `manifest.json` (`format: formfabric`, `schema: 1`) y
`garment.json`. El molde va en milimetros, una pieza por panel, con el contorno
punto a punto y los manejadores de las curvas: `h_out` es el manejador que sale
del punto hacia el siguiente y `h_in` el que entra desde el anterior.

Los `segment` de las costuras y de los piques van **1-based** sobre los tramos entre
nodos consecutivos del contorno del panel, y el archivo lo declara en
`garment.json` con `segment_base: 1`. Un lector no puede adivinarlo: un archivo que no
trae el campo se rechaza en vez de leerse corrido una arista (`leer`). Los `.ffbrc` del
generador viejo son 0-based y no traen el campo: hay que regenerarlos con este motor.

Las costuras salen del mismo motor que verifica el molde: los costados de
`orden_de_costura_con_sentido` (que ademas dice si hay que invertir un lado), las
pinzas como el par de tramos que se cosen entre si, los centros contra el espejo
de la pieza y la cinturilla contra todos los tramos de cintura.

Uso:
  python scripts/ffbrc.py pollera --talle S --cintura 63.97 --cadera 92.87 --out molde.ffbrc
"""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from typing import Any

from engine.corte.armado import NOMBRE_PIEZA
from engine.corte.buzo import draft_buzo
from engine.corte.geometry import Cubic, Line, Outline, P, p_dist, seg_length, split_segment
from engine.corte.medidas import MedidasCuerpo
from engine.corte.pantalon import draft_pantalon
from engine.corte.patron import CortePattern, Piece
from engine.corte.piques import piques_con_id
from engine.corte.pollera import draft_pollera
from engine.corte.remera import draft_remera
from engine.corte.verificar import orden_de_costura_con_sentido
from engine.corte.vestido import draft_vestido

MANIFEST = {"app_version": "0.32.0", "format": "formfabric", "schema": 1}

# Base de los `segment` de costuras y piques: 1-based sobre los tramos entre nodos
# consecutivos. Va escrito en el archivo para que el lector no tenga que adivinar.
SEGMENT_BASE = 1

# Costuras que se exportan tramo contra tramo, como las resuelve el motor.
COSTURAS_PAR: tuple[str, ...] = ("costado", "entrepierna")

# Valores por defecto que trae la aplicacion; viajan tal cual para que el archivo
# abra sin que el motor tenga que completar nada.
FABRIC = {
    "id": 1,
    "name": "Cotton poplin",
    "preset": "cotton_poplin_shirting",
    "physical": {
        "stretch_weft": 7400.0,
        "stretch_warp": 7400.0,
        "shear": 29.0,
        "bending_weft": 5.5,
        "bending_warp": 6.7,
        "bending_bias": 6.1,
        "buckling_ratio": 0.5,
        "buckling_stiffness": 0.5,
        "density": 125.0,
        "friction": 0.3,
        "thickness": 0.61,
        "damping": 0.1,
    },
    "look": {
        "kind": "matte",
        "front": {
            "color": [0.86, 0.89, 0.94, 1.0],
            "roughness": 0.9,
            "metalness": 0.0,
            "sheen": 0.05,
            "opacity": 1.0,
            "maps": {
                "base_color": None,
                "normal": None,
                "roughness": None,
                "metalness": None,
                "opacity": None,
                "displacement": None,
            },
            "map_scale": [100.0, 100.0],
            "map_rotation": 0.0,
            "map_offset": [0.0, 0.0],
        },
        "back": None,
        "side": None,
    },
}
ANIM = {
    "fps": 30.0,
    "start": 0,
    "end": 120,
    "current": 0,
    "motions": [],
    "tracks": [],
    "caches": [],
    "active_cache": None,
    "auto_key": False,
}
WIND = {
    "enabled": False,
    "kind": "",
    "origin": [0.0, 0.0, 0.0],
    "direction": [0.0, 0.0, 0.0],
    "strength": 0.0,
    "decay": 0.0,
    "turbulence": 0.0,
}
OUTPUT = {
    "mesh": "triangle",
    "quad_density": 0.0,
    "retopo": None,
    "thickness": {"enabled": False, "amount": 1.0, "sides": True},
    "islands": [],
    "uv_padding": 0.0,
    "presets": None,
}
VIZ = {
    "stage": {
        "lights": [],
        "hdri": None,
        "hdri_rotation": 0.0,
        "exposure": 0.0,
        "ground": False,
        "background": None,
    },
    "views": [],
    "fur": [],
    "map": None,
    "compare": None,
}


def _mm(p: P) -> list[float]:
    return [round(p[0] * 10.0, 3), round(p[1] * 10.0, 3)]


def _contorno(pieza: Piece) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Puntos con sus manejadores y los segmentos, en el orden del molde."""
    return _outline_puntos(pieza.outline)


def _outline_puntos(outline: Outline) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Puntos con sus manejadores y los segmentos, en el orden del contorno."""
    segmentos = outline.closed().segments
    n = len(segmentos)
    puntos: list[dict[str, Any]] = []
    for i in range(n):
        a = segmentos[i]
        b = segmentos[(i - 1) % n]
        h_out = [0.0, 0.0]
        if isinstance(a, Cubic):
            h_out = [round((a.c1[0] - a.a[0]) * 10.0, 3), round((a.c1[1] - a.a[1]) * 10.0, 3)]
        h_in = [0.0, 0.0]
        if isinstance(b, Cubic):
            h_in = [round((b.c2[0] - b.b[0]) * 10.0, 3), round((b.c2[1] - b.b[1]) * 10.0, 3)]
        puntos.append(
            {"p": _mm(a.a), "kind": "corner", "h_in": h_in, "h_out": h_out}
        )
    return puntos, [{"tipo": type(s).__name__} for s in segmentos]


def _ancho_mm(pieza: Piece) -> float:
    xs = [pt[0] for s in pieza.outline.closed().segments for pt in (s.a, s.b)]
    for s in pieza.outline.closed().segments:
        if isinstance(s, Cubic):
            xs.extend([s.c1[0], s.c2[0]])
    return round((max(xs) - min(xs)) * 10.0, 3)


def _espejo(puntos: list[dict[str, Any]], ancho_mm: float) -> list[dict[str, Any]]:
    """La pieza espejada: se invierte el orden y se da vuelta la x."""
    n = len(puntos)
    out: list[dict[str, Any]] = []
    for k in range(n):
        base = puntos[n - 1 - k]
        out.append(
            {
                "p": [round(ancho_mm - base["p"][0], 3), base["p"][1]],
                "kind": base["kind"],
                "h_in": [round(-base["h_out"][0], 3), base["h_out"][1]],
                "h_out": [round(-base["h_in"][0], 3), base["h_in"][1]],
            }
        )
    return out


def _punto_en_panel(puntos: list[dict[str, Any]], indice: int, t: float) -> list[float]:
    """Punto del contorno del panel en el tramo `indice`, fraccion `t`, en mm."""
    n = len(puntos)
    a = puntos[indice % n]
    b = puntos[(indice + 1) % n]
    p0 = a["p"]
    c1 = [p0[0] + a["h_out"][0], p0[1] + a["h_out"][1]]
    c2 = [b["p"][0] + b["h_in"][0], b["p"][1] + b["h_in"][1]]
    p3 = b["p"]
    mt = 1.0 - t
    x = mt**3 * p0[0] + 3 * mt * mt * t * c1[0] + 3 * mt * t * t * c2[0] + t**3 * p3[0]
    y = mt**3 * p0[1] + 3 * mt * mt * t * c1[1] + 3 * mt * t * t * c2[1] + t**3 * p3[1]
    return [round(x, 3), round(y, 3)]


def _notch_en_el_molde(pieza: Piece, notch: P) -> tuple[int, float]:
    """Tramo y fraccion del contorno de la pieza donde cae el pique."""
    segmentos = pieza.outline.closed().segments
    mejor = (0, 0.0)
    menor = float("inf")
    for i, seg in enumerate(segmentos):
        for k in range(101):
            t = k / 100.0
            punto = seg.point_at(t)
            d = (punto[0] - notch[0]) ** 2 + (punto[1] - notch[1]) ** 2
            if d < menor:
                menor, mejor = d, (i, t)
    return mejor


def _ids_de_piques(pieza: Piece, patron: CortePattern) -> list[tuple[P, int]]:
    """Los piques de la pieza con su id, del mismo tamano que `pieza.notches`."""
    con_id = piques_con_id(patron).get(pieza.key, [])
    salida: list[tuple[P, int]] = []
    for notch in pieza.notches:
        mejor = min(con_id, key=lambda par: p_dist(par[0], notch), default=None)
        ident = mejor[1] if mejor is not None and p_dist(mejor[0], notch) < 0.5 else 0
        salida.append((notch, ident))
    return salida


def _ancla_en_panel(puntos: list[dict[str, Any]], punto: P) -> tuple[int, float]:
    """Tramo y fraccion del contorno del panel donde cae un punto, en mm."""
    n = len(puntos)
    mejor = (0, 0.0)
    menor = float("inf")
    for i in range(n):
        for k in range(201):
            t = k / 200.0
            q = _punto_en_panel(puntos, i, t)
            d = (q[0] - punto[0]) ** 2 + (q[1] - punto[1]) ** 2
            if d < menor:
                menor, mejor = d, (i, t)
    return mejor


def _piques_mm(
    puntos: list[dict[str, Any]],
    ids: list[tuple[P, int]],
    espejo_mm: float | None = None,
) -> list[dict[str, Any]]:
    """Los piques de la pieza anclados al panel, como los pide el motor de 3D.

    Cada pique va con su punto en mm, su id (el mismo en los dos lados de la costura),
    el tramo del panel y la fraccion. El tramo va 1-based sobre los tramos entre nodos
    consecutivos del contorno del panel, el mismo espacio que usan las costuras de este
    archivo. El ancla se calcula sobre el contorno ya exportado (espejado incluido), asi
    que `p` cae sobre la arista que declara `segment`. `kind`, `depth`, `width` y `angle`
    describen la marca: 3 mm de ancho y 5 mm de profundidad, que es lo que se corta.
    """
    out: list[dict[str, Any]] = []
    for notch, ident in ids:
        x = notch[0] * 10.0 if espejo_mm is None else espejo_mm - notch[0] * 10.0
        punto = (x, notch[1] * 10.0)
        indice, t = _ancla_en_panel(puntos, punto)
        out.append(
            {
                "p": _punto_en_panel(puntos, indice, t),
                "id": ident,
                "segment": indice + 1,
                "t": round(t, 4),
                "kind": "notch",
                "depth": 5.0,
                "width": 3.0,
                "angle": 0.0,
            }
        )
    return out


def _panel(
    pid: int,
    nombre: str,
    puntos: list[dict[str, Any]],
    pos: list[float],
    notches: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "id": pid,
        "name": nombre,
        "outline": puntos,
        "inner": [],
        "position": pos,
        "rotation": 0.0,
        "mirror": False,
        "grain": 0.0,
        "particle_distance": 22.0,
        "layer": 0,
        "seam_allowance": None,
        "notches": notches or [],
        "grain_line": None,
        "link": None,
        "fabric": None,
        "place3d": None,
        "pressure": 0.0,
        "state": {
            "frozen": False,
            "disabled": False,
            "stiffen": 1.0,
            "hold_shape": False,
            "shrink_weft": 1.0,
            "shrink_warp": 1.0,
        },
        "prints": [],
        "tags": [],
    }


def _costura(
    sid: int,
    a: list[tuple[int, int, float, float]] | list[tuple[int, int]],
    b: list[tuple[int, int, float, float]] | list[tuple[int, int]],
    invertido: bool,
    largo_a_mm: float | None = None,
    largo_b_mm: float | None = None,
) -> dict[str, Any]:
    def lado(
        tramos: list[tuple[int, int, float, float]] | list[tuple[int, int]],
    ) -> list[dict[str, Any]]:
        salida: list[dict[str, Any]] = []
        for tramo in tramos:
            if len(tramo) == 2:
                panel, seg = tramo[0], tramo[1]
                t0, t1 = 0.0, 1.0
            else:
                panel, seg, t0, t1 = tramo[0], tramo[1], tramo[2], tramo[3]
            salida.append(
                {"panel": panel, "inner": None, "segment": seg + 1, "t0": t0, "t1": t1}
            )
        return salida

    costura: dict[str, Any] = {
        "id": sid,
        "a": lado(a),
        "b": lado(b),
        "reversed": invertido,
        "fold": "turned",
        "fold_angle": 180.0,
        "fold_strength": 0.0,
        "ratio": 1.0,
        "tension": 1.0,
        "side": "auto",
    }
    if largo_a_mm is not None and largo_b_mm is not None:
        costura["largo_a_mm"] = round(largo_a_mm, 1)
        costura["largo_b_mm"] = round(largo_b_mm, 1)
        costura["ratio"] = round(largo_a_mm / largo_b_mm, 6) if largo_b_mm else 1.0
    return costura


def _segmentos_por_borde(pieza: Piece, borde: str) -> list[int]:
    return [i for i, e in enumerate(pieza.edges) if e == borde]


def _pinzas(pieza: Piece) -> list[tuple[int, int]]:
    """Cada pinza son dos tramos consecutivos del contorno que se cosen."""
    return [
        (i, i + 1)
        for i, e in enumerate(pieza.edges)
        if e == "pinza" and pieza.edges[(i + 1) % len(pieza.edges)] == "pinza"
    ]


def _espejar(seg: Any, eje: float) -> Any:
    """El segmento espejado sobre la vertical `x = eje`."""

    def m(p: P) -> P:
        return (2.0 * eje - p[0], p[1])

    if isinstance(seg, Cubic):
        return Cubic(m(seg.a), m(seg.c1), m(seg.c2), m(seg.b))
    return Line(m(seg.a), m(seg.b))


def _largo(seg: Any, t0: float, t1: float) -> float:
    """Largo de un tramo del segmento, en cm."""
    if t1 <= t0:
        return 0.0
    if t0 <= 0.0 and t1 >= 1.0:
        return seg_length(seg)
    _, resto = split_segment(seg, t0)
    medio, _ = split_segment(resto, (t1 - t0) / (1.0 - t0))
    return seg_length(medio)


def _construir_generico(patron: CortePattern) -> dict[str, Any]:
    """El `garment.json` de una prenda con piezas al doblez, mangas o bandas.

    Una pieza al doblez se exporta entera: media pieza mas su espejo sobre el
    borde del doblez, que es lo que sale al cortar la tela doblada. Las piezas de
    a dos van como dos paneles, el derecho y su espejo. Las costuras salen de la
    declaracion del molde, cada una con el largo de sus dos lados y el ratio
    entre ellos, asi el motor de 3D sabe que lados no miden lo mismo (la copa
    contra la sisa, el rib contra el escote) sin recalcular nada.
    """
    paneles: list[dict[str, Any]] = []
    # por pieza: que panel del archivo le toca y que tramo del molde es cada uno
    paneles_de: dict[str, list[tuple[int, dict[int, int]]]] = {}
    segs_panel: dict[int, list[Any]] = {}
    pid = 1
    for pieza in patron.pieces:
        segmentos = pieza.outline.closed().segments
        n = len(segmentos)
        nombre = pieza.key.replace("_", " ").capitalize()
        if getattr(pieza, "fold", False) and "centro_doblado" in pieza.edges:
            f = pieza.edges.index("centro_doblado")
            seq = [(f + 1 + i) % n for i in range(n - 1)]
            m = len(seq)
            medio = Outline([segmentos[k] for k in seq])
            contorno = [*medio.segments, *medio.mirrored_x(0.0).segments]
            puntos, _ = _outline_puntos(Outline(contorno))
            paneles.append(
                _panel(pid, nombre, puntos, [0.0, -600.0], _piques_mm(puntos, _ids_de_piques(pieza, patron)))
            )
            segs_panel[pid] = contorno
            paneles_de[pieza.key] = [
                (pid, {k: pos for pos, k in enumerate(seq)}),
                (pid, {k: m + (m - 1 - pos) for pos, k in enumerate(seq)}),
            ]
            pid += 1
        elif pieza.cut == 2:
            ancho_cm = _ancho_mm(pieza) / 10.0
            puntos, _ = _outline_puntos(pieza.outline)
            paneles.append(
                _panel(pid, f"{nombre} L", puntos, [0.0, -600.0], _piques_mm(puntos, _ids_de_piques(pieza, patron)))
            )
            segs_panel[pid] = list(segmentos)
            paneles_de[pieza.key] = [(pid, {k: k for k in range(n)})]
            pid += 1
            espejo = Outline(segmentos).mirrored_x(ancho_cm)
            puntos_r, _ = _outline_puntos(espejo)
            paneles.append(
                _panel(
                    pid,
                    f"{nombre} R",
                    puntos_r,
                    [-ancho_cm * 10.0, -600.0],
                    _piques_mm(puntos_r, _ids_de_piques(pieza, patron), ancho_cm * 10.0),
                )
            )
            segs_panel[pid] = list(espejo.segments)
            paneles_de[pieza.key].append((pid, {k: (n - 1 - k) % n for k in range(n)}))
            pid += 1
        else:
            puntos, _ = _outline_puntos(pieza.outline)
            paneles.append(
                _panel(pid, nombre, puntos, [0.0, -80.0], _piques_mm(puntos, _ids_de_piques(pieza, patron)))
            )
            segs_panel[pid] = list(segmentos)
            paneles_de[pieza.key] = [(pid, {k: k for k in range(n)})]
            pid += 1

    costuras: list[dict[str, Any]] = []
    sid = 1

    def ocurrencias(pieza: str) -> int:
        return len(paneles_de[pieza])

    def tramos(
        pieza: str, rango: tuple[int, int], ocurrencia: int, n_occ: int, repartir: bool
    ) -> list[tuple[int, int, float, float]]:
        i, j = rango
        propias = paneles_de[pieza]
        repartir = repartir and len(propias) == 1 and (j - i) == 1
        panel, mapa = propias[min(ocurrencia, len(propias) - 1)]
        salida: list[tuple[int, int, float, float]] = []
        for k in range(i, j):
            if k not in mapa:
                continue
            if repartir:
                salida.append((panel, mapa[k], ocurrencia / n_occ, (ocurrencia + 1) / n_occ))
            else:
                salida.append((panel, mapa[k], 0.0, 1.0))
        return salida

    def largo_lado(lado: list[tuple[int, int, float, float]]) -> float:
        return sum(_largo(segs_panel[panel][seg], t0, t1) for panel, seg, t0, t1 in lado) * 10.0

    for seam in patron.seams:
        con_sentido = orden_de_costura_con_sentido(patron, seam)
        if con_sentido is not None:
            pares, invertido = con_sentido
            grupos = [([a], list(bs)) for a, bs in pares]
        else:
            invertido = False
            grupos = [(list(seam.lado_a), list(seam.lado_b))]
        for lado_a, lado_b in grupos:
            piezas_a = [p for p, _ in lado_a]
            piezas_b = [p for p, _ in lado_b]
            n_occ = max(ocurrencias(p) for p in piezas_a + piezas_b)

            def vuelta(piezas: list[str], otras: list[str]) -> bool:
                """Una banda que da la vuelta al cuerpo se reparte entre las mitades.

                El rib y la cinturilla se cortan una vez y dan la vuelta entera: van
                contra piezas al doblez, que son medias. El puno es una banda por
                pieza: va contra piezas de a dos, una manga cada una.
                """
                return (
                    len(piezas) == 1
                    and ocurrencias(piezas[0]) == 1
                    and bool(otras)
                    and all(getattr(patron.piece(p), "fold", False) for p in set(otras))
                )

            reparte_a = vuelta(piezas_a, piezas_b)
            reparte_b = vuelta(piezas_b, piezas_a)
            parejas = [(0, 1)] if seam.espejo else [(s, s) for s in range(n_occ)]
            for sa, sb in parejas:
                a = [
                    t for pieza, rango in lado_a for t in tramos(pieza, rango, sa, n_occ, reparte_a)
                ]
                b = [
                    t for pieza, rango in lado_b for t in tramos(pieza, rango, sb, n_occ, reparte_b)
                ]
                if not a or not b:
                    continue
                costuras.append(_costura(sid, a, b, invertido, largo_lado(a), largo_lado(b)))
                sid += 1

    # pinzas: los dos tramos de la pinza se cosen entre si
    for pieza in patron.pieces:
        for i, j in _pinzas(pieza):
            for panel, mapa in paneles_de[pieza.key]:
                if i not in mapa or j not in mapa:
                    continue
                a = [(panel, mapa[i], 0.0, 1.0)]
                b = [(panel, mapa[j], 0.0, 1.0)]
                costuras.append(_costura(sid, a, b, True, largo_lado(a), largo_lado(b)))
                sid += 1

    return {
        "units": "mm",
        "segment_base": SEGMENT_BASE,
        "panels": paneles,
        "selection": {},
        "fabrics": [FABRIC],
        "default_fabric": 1,
        "colorways": [],
        "active_colorway": None,
        "seams": costuras,
        "tacks": [],
        "pins": [],
        "styles": [],
        "hardware": [],
        "zippers": [],
        "stitches": [],
        "finishes": [],
        "wind": WIND,
        "ripped": [],
        "anim": ANIM,
        "output": OUTPUT,
        "viz": VIZ,
        "style_lines": [],
        "components": [],
        "joins": [],
    }


def _construir_pollera_pantalon(patron: CortePattern) -> dict[str, Any]:
    """El `garment.json` de pollera, pantalon y short: piezas de a dos y cinturilla.

    Las piezas salen del patron, no de una lista fija: el pantalon tiene delantera y
    espalda (la pollera, trasera y delantera) y los bolsillos son piezas mas.
    """
    orden = [(p.key, NOMBRE_PIEZA.get(p.key, p.key.capitalize())) for p in patron.pieces]
    paneles: list[dict[str, Any]] = []
    indices: dict[tuple[str, str], int] = {}
    mapa_espejo: dict[tuple[str, str], dict[int, int]] = {}
    pid = 1
    for key, nombre in orden:
        pieza = patron.piece(key)
        puntos, _ = _contorno(pieza)
        ancho = _ancho_mm(pieza)
        if pieza.cut == 1:
            paneles.append(_panel(pid, nombre, puntos, [0.0, -80.0], _piques_mm(puntos, _ids_de_piques(pieza, patron))))
            indices[(key, "L")] = pid
            pid += 1
            continue
        # La pieza se corta `cut` veces: un panel por copia, en pares espejados.
        # El volado de abajo de la pollera va cuatro veces; si se escribe una sola,
        # el motor de 3D simula un cuarto de la prenda.
        n = len(puntos)
        for copia in range((pieza.cut + 1) // 2):
            sufijo = "" if copia == 0 else f" ({copia + 1})"
            paneles.append(
                _panel(pid, f"{nombre} L{sufijo}", puntos, [0.0, -600.0], _piques_mm(puntos, _ids_de_piques(pieza, patron)))
            )
            indices[(key, f"L{sufijo}")] = pid
            pid += 1
            if copia * 2 + 2 > pieza.cut:
                break
            paneles.append(
                _panel(
                    pid,
                    f"{nombre} R{sufijo}",
                    _espejo(puntos, ancho),
                    [-ancho, -600.0],
                    _piques_mm(_espejo(puntos, ancho), _ids_de_piques(pieza, patron), ancho),
                )
            )
            indices[(key, f"R{sufijo}")] = pid
            pid += 1
            # el tramo k del espejo es el tramo (n-2-k) del original
            mapa_espejo[(key, f"R{sufijo}")] = {i: (n - 2 - i) % n for i in range(n)}

    costuras: list[dict[str, Any]] = []
    garment_extra: dict[str, float] = {}
    sid = 1

    def agregar(
        a: list[tuple[int, int]], b: list[tuple[int, int]], invertido: bool, a_hasta: float = 1.0
    ) -> None:
        nonlocal sid
        costuras.append(_costura(sid, a, b, invertido, a_hasta))
        sid += 1

    def exportar_pares(seam: object) -> None:
        """Exporta una costura declarada tramo contra tramo, con su espejo."""
        con_sentido = orden_de_costura_con_sentido(patron, seam)  # type: ignore[arg-type]
        if con_sentido is None:
            return
        pares, invertido = con_sentido
        for a, bs in pares:
            pieza_a, (i, j) = a
            tramos_a = [(pieza_a, t) for t in range(i, j)]
            tramos_b: list[tuple[str, int]] = []
            for pieza_b, (k, m) in bs:
                tramos_b.extend([(pieza_b, t) for t in range(k, m)])
            for (pa, sa), (pb, sb) in zip(tramos_a, tramos_b, strict=False):
                if (pa, "L") not in indices or (pb, "L") not in indices:
                    continue
                for lado in ("L", "R"):
                    if lado == "R" and ((pa, "R") not in mapa_espejo or (pb, "R") not in mapa_espejo):
                        continue
                    seg_a = sa if lado == "L" else mapa_espejo[(pa, "R")][sa]
                    seg_b = sb if lado == "L" else mapa_espejo[(pb, "R")][sb]
                    agregar([(indices[(pa, lado)], seg_a)], [(indices[(pb, lado)], seg_b)], invertido)

    # costados y entrepiernas: los pares que resuelve el motor, tramo contra tramo
    for seam in patron.seams:
        if seam.name in COSTURAS_PAR:
            exportar_pares(seam)

    # pinzas: los dos tramos de la pinza se cosen entre si
    for key, _ in orden:
        pieza = patron.piece(key)
        for pares_pinza in _pinzas(pieza):
            i, j = pares_pinza
            for lado in ("L", "R") if pieza.cut == 2 else ("L",):
                if lado == "L":
                    si, sj = i, j
                else:
                    si, sj = mapa_espejo[(key, "R")][i], mapa_espejo[(key, "R")][j]
                agregar([(indices[(key, lado)], si)], [(indices[(key, lado)], sj)], True)

    # centros: la pieza contra su espejo
    for key, _ in orden:
        pieza = patron.piece(key)
        if pieza.cut != 2:
            continue
        for s in _segmentos_por_borde(pieza, "centro"):
            agregar(
                [(indices[(key, "L")], s)],
                [(indices[(key, "R")], mapa_espejo[(key, "R")][s])],
                True,
            )

    # El resto de las costuras declaradas: los volados de la pollera se cosen entre
    # si y contra el costado, y nada de eso viajaba al archivo.
    for seam in patron.seams:
        if seam.name in COSTURAS_PAR or seam.espejo or seam.name.startswith("centro"):
            continue
        if seam.name == "cintura_cinturilla":
            continue
        exportar_pares(seam)

    # cinturilla contra todos los tramos de cintura de los paneles
    b: list[tuple[int, int]] = []
    for key, _ in orden:
        pieza = patron.piece(key)
        if pieza.cut != 2:
            continue
        for s in _segmentos_por_borde(pieza, "cintura"):
            b.append((indices[(key, "L")], s))
            b.append((indices[(key, "R")], mapa_espejo[(key, "R")][s]))
    # La cinturilla se corta igual a la cintura del molde mas el cruce del cierre
    # (3 cm). La costura va 1 a 1, como en el archivo de la M: el motor mide el
    # lado entero de la banda, y los 3 cm del cruce quedan como desbalance
    # declarado, no como un defecto.
    cinturilla_cm = patron.piece("cinturilla").outline.sub_outline(0, 1).length()
    cintura_cm = sum(patron.piece(k).outline.sub_outline(i, i + 1).length()
                     for k, _ in orden if patron.piece(k).cut == 2
                     for i, e in enumerate(patron.piece(k).edges) if e == "cintura") * 2.0
    agregar([(indices[("cinturilla", "L")], 0)], b, True)
    garment_extra["cinturilla_mm"] = round(cinturilla_cm * 10.0, 1)
    garment_extra["cintura_paneles_mm"] = round(cintura_cm * 10.0, 1)
    garment_extra["cruce_cierre_mm"] = round((cinturilla_cm - cintura_cm) * 10.0, 1)

    return {
        "units": "mm",
        "segment_base": SEGMENT_BASE,
        "panels": paneles,
        "selection": {},
        "fabrics": [FABRIC],
        "default_fabric": 1,
        "colorways": [],
        "active_colorway": None,
        "seams": costuras,
        "tacks": [],
        "pins": [],
        "styles": [],
        "hardware": [],
        "zippers": [],
        "stitches": [],
        "finishes": [],
        "wind": WIND,
        "ripped": [],
        "anim": ANIM,
        "output": OUTPUT,
        "viz": VIZ,
        "style_lines": [],
        "components": [],
        "joins": [],
        # Cuentas de la cinturilla, para que el desajuste se lea sin abrir el ZIP.
        **garment_extra,
    }


def construir(patron: CortePattern) -> dict[str, Any]:
    """Arma el `garment.json` del molde, sea la prenda que sea."""
    if any(getattr(p, "fold", False) for p in patron.pieces):
        return _construir_generico(patron)
    return _construir_pollera_pantalon(patron)


def escribir(garment: dict[str, Any], ruta: str) -> int:
    datos = json.dumps(garment, ensure_ascii=False).encode()
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(MANIFEST))
        z.writestr("garment.json", datos)
    return len(datos)


TRAZADORES = {
    "pollera": draft_pollera,
    "pantalon": draft_pantalon,
    "remera": draft_remera,
    "buzo": draft_buzo,
    "vestido": draft_vestido,
}


class FormatoDesconocido(ValueError):
    """El archivo declara una base de segmentos que este motor no sabe leer."""


def leer(ruta: str) -> dict[str, Any]:
    """Lee un `.ffbrc` y devuelve el `garment` con los segmentos en base 1.

    La base viene declarada en `segment_base`. Si el campo falta, el archivo es de la
    generacion vieja y sus tramos cuentan desde 0 (asi estan la muestra del formato y los
    `vestido_v1..v8` del carril 3D): se leen y se convierten al entrar, sin tocarlos. Si
    el campo dice otra cosa que 0 o 1, no se adivina: se rechaza.
    """
    with zipfile.ZipFile(ruta) as z:
        garment: dict[str, Any] = json.loads(z.read("garment.json"))
    base = garment.get("segment_base", 0)
    if base not in (0, SEGMENT_BASE):
        raise FormatoDesconocido(
            f"{ruta}: `segment_base` es {base!r} y este motor solo entiende 0 (archivos "
            f"viejos, sin el campo) o {SEGMENT_BASE}. No se convierte a ciegas."
        )
    if base == SEGMENT_BASE:
        return garment
    # Base 0: cada tramo declarado sube uno, tanto en las costuras como en los piques.
    salida = dict(garment)
    salida["segment_base"] = SEGMENT_BASE
    salida["seams"] = [
        {
            **costura,
            "a": [{**tramo, "segment": tramo["segment"] + 1} for tramo in costura["a"]],
            "b": [{**tramo, "segment": tramo["segment"] + 1} for tramo in costura["b"]],
        }
        for costura in garment.get("seams", [])
    ]
    salida["panels"] = [
        {
            **panel,
            "notches": [{**pique, "segment": pique["segment"] + 1} for pique in panel.get("notches", [])],
        }
        for panel in garment.get("panels", [])
    ]
    return salida


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("familia", choices=("pollera", "pantalon", "remera", "buzo", "vestido"))
    ap.add_argument("--talle", default="S")
    ap.add_argument("--busto", type=float, default=None)
    ap.add_argument("--cintura", type=float, default=None)
    ap.add_argument("--cadera", type=float, default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    medidas = MedidasCuerpo.desde_talle(args.talle)
    cambios = {
        k: v
        for k, v in (("busto", args.busto), ("cintura", args.cintura), ("cadera", args.cadera))
        if v is not None
    }
    if cambios:
        medidas = medidas.con_medidas(cambios)
    patron = TRAZADORES[args.familia](medidas, args.talle)
    garment = construir(patron)
    n = escribir(garment, args.out)
    print(
        f"{args.out}: {len(garment['panels'])} paneles, {len(garment['seams'])} costuras, "
        f"{n} B de garment.json"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
