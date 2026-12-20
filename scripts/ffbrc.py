"""Exporta un molde a `.ffbrc`, el archivo que lee el motor de 3D (FormFabric).

El contenedor es un ZIP con `manifest.json` (`format: formfabric`, `schema: 1`) y
`garment.json`. El molde va en milimetros, una pieza por panel, con el contorno
punto a punto y los manejadores de las curvas: `h_out` es el manejador que sale
del punto hacia el siguiente y `h_in` el que entra desde el anterior.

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

from engine.corte.geometry import Cubic, P
from engine.corte.medidas import MedidasCuerpo
from engine.corte.pantalon import draft_pantalon
from engine.corte.patron import CortePattern, Piece
from engine.corte.pollera import draft_pollera
from engine.corte.verificar import orden_de_costura_con_sentido

MANIFEST = {"app_version": "0.32.0", "format": "formfabric", "schema": 1}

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
    segmentos = pieza.outline.closed().segments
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


def _panel(pid: int, nombre: str, puntos: list[dict[str, Any]], pos: list[float]) -> dict[str, Any]:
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
        "notches": [],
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
    a: list[tuple[int, int]],
    b: list[tuple[int, int]],
    invertido: bool,
    a_hasta: float = 1.0,
) -> dict[str, Any]:
    def lado(tramos: list[tuple[int, int]], hasta: float) -> list[dict[str, Any]]:
        return [
            {"panel": panel, "inner": None, "segment": seg, "t0": 0.0, "t1": hasta}
            for panel, seg in tramos
        ]

    return {
        "id": sid,
        "a": lado(a, a_hasta),
        "b": lado(b, 1.0),
        "reversed": invertido,
        "fold": "turned",
        "fold_angle": 180.0,
        "fold_strength": 0.0,
        "ratio": 1.0,
        "tension": 1.0,
        "side": "auto",
    }


def _segmentos_por_borde(pieza: Piece, borde: str) -> list[int]:
    return [i for i, e in enumerate(pieza.edges) if e == borde]


def _pinzas(pieza: Piece) -> list[tuple[int, int]]:
    """Cada pinza son dos tramos consecutivos del contorno que se cosen."""
    return [
        (i, i + 1)
        for i, e in enumerate(pieza.edges)
        if e == "pinza" and pieza.edges[(i + 1) % len(pieza.edges)] == "pinza"
    ]


def construir(patron: CortePattern) -> dict[str, Any]:
    """Arma el `garment.json` del molde."""
    orden = [("trasera", "Trasera"), ("delantera", "Delantera"), ("cinturilla", "Cinturilla")]
    paneles: list[dict[str, Any]] = []
    indices: dict[tuple[str, str], int] = {}
    mapa_espejo: dict[tuple[str, str], dict[int, int]] = {}
    pid = 1
    for key, nombre in orden:
        pieza = patron.piece(key)
        puntos, _ = _contorno(pieza)
        ancho = _ancho_mm(pieza)
        if pieza.cut == 2:
            paneles.append(_panel(pid, f"{nombre} L", puntos, [0.0, -600.0]))
            indices[(key, "L")] = pid
            pid += 1
            paneles.append(_panel(pid, f"{nombre} R", _espejo(puntos, ancho), [-ancho, -600.0]))
            indices[(key, "R")] = pid
            pid += 1
            n = len(puntos)
            # el tramo k del espejo es el tramo (n-2-k) del original
            mapa_espejo[(key, "R")] = {i: (n - 2 - i) % n for i in range(n)}
        else:
            paneles.append(_panel(pid, nombre, puntos, [0.0, -80.0]))
            indices[(key, "L")] = pid
            pid += 1

    costuras: list[dict[str, Any]] = []
    garment_extra: dict[str, float] = {}
    sid = 1

    def agregar(
        a: list[tuple[int, int]], b: list[tuple[int, int]], invertido: bool, a_hasta: float = 1.0
    ) -> None:
        nonlocal sid
        costuras.append(_costura(sid, a, b, invertido, a_hasta))
        sid += 1

    # costados: los pares que resuelve el motor, tramo contra tramo
    for seam in patron.seams:
        if seam.name != "costado":
            continue
        con_sentido = orden_de_costura_con_sentido(patron, seam)
        if con_sentido is None:
            continue
        pares, invertido = con_sentido
        for a, bs in pares:
            pieza_a, (i, j) = a
            tramos_a = [(pieza_a, t) for t in range(i, j)]
            tramos_b: list[tuple[str, int]] = []
            for pieza_b, (k, m) in bs:
                tramos_b.extend([(pieza_b, t) for t in range(k, m)])
            for (pa, sa), (pb, sb) in zip(tramos_a, tramos_b, strict=False):
                if pa not in ("trasera", "delantera") or pb not in ("trasera", "delantera"):
                    continue
                for lado in ("L", "R"):
                    seg_a = sa if lado == "L" else mapa_espejo[(pa, "R")][sa]
                    seg_b = sb if lado == "L" else mapa_espejo[(pb, "R")][sb]
                    agregar([(indices[(pa, lado)], seg_a)], [(indices[(pb, lado)], seg_b)], invertido)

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

    # cinturilla contra todos los tramos de cintura de los cuatro paneles
    b: list[tuple[int, int]] = []
    for key, _ in orden:
        pieza = patron.piece(key)
        if pieza.cut != 2:
            continue
        for s in _segmentos_por_borde(pieza, "cintura"):
            b.append((indices[(key, "L")], s))
            b.append((indices[(key, "R")], mapa_espejo[(key, "R")][s]))
    # La cinturilla se corta igual a la cintura del molde mas el cruce del cierre
    # (3 cm). Se cose solo lo que llega a la cintura: el resto queda debajo del
    # boton, asi que la costura termina antes en el lado de la cinturilla.
    cinturilla_cm = patron.piece("cinturilla").outline.sub_outline(0, 1).length()
    cintura_cm = sum(patron.piece(k).outline.sub_outline(i, i + 1).length()
                     for k, _ in orden if patron.piece(k).cut == 2
                     for i, e in enumerate(patron.piece(k).edges) if e == "cintura") * 2.0
    hasta = min(1.0, round(cintura_cm / cinturilla_cm, 4))
    agregar([(indices[("cinturilla", "L")], 0)], b, True, a_hasta=hasta)
    garment_extra["cinturilla_mm"] = round(cinturilla_cm * 10.0, 1)
    garment_extra["cintura_paneles_mm"] = round(cintura_cm * 10.0, 1)
    garment_extra["cruce_cierre_mm"] = round((cinturilla_cm - cintura_cm) * 10.0, 1)

    return {
        "units": "mm",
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


def escribir(garment: dict[str, Any], ruta: str) -> int:
    datos = json.dumps(garment, ensure_ascii=False).encode()
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(MANIFEST))
        z.writestr("garment.json", datos)
    return len(datos)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("familia", choices=("pollera", "pantalon"))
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
    patron = (
        draft_pollera(medidas, args.talle)
        if args.familia == "pollera"
        else draft_pantalon(medidas, args.talle)
    )
    garment = construir(patron)
    n = escribir(garment, args.out)
    print(
        f"{args.out}: {len(garment['panels'])} paneles, {len(garment['seams'])} costuras, "
        f"{n} B de garment.json"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
