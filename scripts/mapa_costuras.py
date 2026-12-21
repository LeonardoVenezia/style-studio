"""Mapa de costuras de una prenda: que tramo se cose con que tramo.

Para armar la prenda en un simulador o a mano hace falta saber, tramo por tramo,
que borde de que pieza se une con cual. Eso ya vive en el motor: cada pieza
declara sus tramos (`Piece.edges`, mismo orden que los segmentos del contorno) y
el patron declara las costuras (`CortePattern.seams`). Este script lo devuelve
tal cual, resuelto a nombres de pieza, nombre de tramo y largo en cm, y agrega
las uniones que la prenda necesita y el motor no verifica (centros, cinturilla)
y el orden de armado de `armado.instrucciones`.

Uso:
  python scripts/mapa_costuras.py remera --busto 87.5 --cintura 61.2 --cadera 93.2
  python scripts/mapa_costuras.py pollera --busto 87.5 --cintura 61.2 --cadera 93.2 --json
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from engine.corte.armado import CIERRE_POLLERA_CM, instrucciones
from engine.corte.buzo import draft_buzo
from engine.corte.geometry import Cubic
from engine.corte.medidas import MedidasCuerpo
from engine.corte.pantalon import draft_pantalon
from engine.corte.patron import CortePattern
from engine.corte.pollera import CINTURILLA_TERMINADA_CM, draft_pollera
from engine.corte.remera import draft_remera
from engine.corte.short import draft_short
from engine.corte.verificar import orden_de_costura_con_sentido, verificar
from engine.corte.vestido import draft_vestido


def _tramos(pat: CortePattern, lados: tuple[tuple[str, tuple[int, int]], ...]) -> list[dict[str, Any]]:
    """Resuelve (pieza, rango de segmentos) a tramos con nombre y largo."""
    out: list[dict[str, Any]] = []
    for clave, (i, j) in lados:
        pieza = pat.piece(clave)
        for k in range(i, j):
            seg = pieza.outline.closed().segments[k]
            out.append(
                {
                    "pieza": clave,
                    "segmento": k,
                    "borde": pieza.edges[k] if pieza.edges else "costura",
                    "tipo": "curva" if isinstance(seg, Cubic) else "recta",
                    "largo_cm": round(pieza.outline.sub_outline(k, k + 1).length(), 2),
                }
            )
    return out


def _largo(lados: list[dict[str, Any]]) -> float:
    return round(sum(t["largo_cm"] for t in lados), 2)


def _piezas(pat: CortePattern) -> list[dict[str, Any]]:
    out = []
    for pieza in pat.pieces:
        como = "una pieza"
        if pieza.fold:
            como = "media pieza cortada al doblez (da el panel entero)"
        elif pieza.cut == 2:
            como = "dos piezas en espejo"
        out.append(
            {
                "key": pieza.key,
                "cut": pieza.cut,
                "fold": pieza.fold,
                "se_corta": como,
                "segmentos": [
                    {
                        "segmento": k,
                        "borde": pieza.edges[k] if pieza.edges else "costura",
                        "tipo": "curva" if isinstance(seg, Cubic) else "recta",
                        "largo_cm": round(pieza.outline.sub_outline(k, k + 1).length(), 2),
                    }
                    for k, seg in enumerate(pieza.outline.closed().segments)
                ],
                "pinzas": [
                    {
                        "ancho_cm": round(
                            ((d.p2[0] - d.p1[0]) ** 2 + (d.p2[1] - d.p1[1]) ** 2) ** 0.5, 2
                        ),
                        "largo_cm": round(
                            ((d.apex[0] - d.p1[0]) ** 2 + (d.apex[1] - d.p1[1]) ** 2) ** 0.5, 2
                        ),
                        "p1": list(d.p1),
                        "p2": list(d.p2),
                        "apex": list(d.apex),
                    }
                    for d in pieza.darts
                ],
            }
        )
    return out


def _orden(pat: CortePattern, seam: Any) -> list[Any] | None:
    con_sentido = orden_de_costura_con_sentido(pat, seam)
    if con_sentido is None:
        return None
    orden, _ = con_sentido
    return [
        {"tramo": list(a), "con": [list(b) for b in bs]}
        for a, bs in orden
    ]


def _invertido(pat: CortePattern, seam: Any) -> bool | None:
    """Si el lado B se recorre al reves que el A para emparejar los tramos."""
    con_sentido = orden_de_costura_con_sentido(pat, seam)
    return None if con_sentido is None else con_sentido[1]


def _costuras(pat: CortePattern) -> list[dict[str, Any]]:
    out = []
    for seam in pat.seams:
        a, b = _tramos(pat, seam.lado_a), _tramos(pat, seam.lado_b)
        out.append(
            {
                "nombre": seam.name,
                "lado_a": a,
                "lado_b": b,
                "largo_a_cm": _largo(a),
                "largo_b_cm": _largo(b),
                "ease_cm": round(seam.ease_cm, 2),
                "verificada": abs(_largo(a) - _largo(b) - seam.ease_cm) <= 0.5,
                # Que tramo se cose contra que tramo, resuelto por la misma funcion que
                # usa el verificador. None cuando hay embebido declarado.
                "orden": _orden(pat, seam),
                # Emparejar por largo, no por altura: si es True, el lado B se
                # cose desde su final hacia su principio.
                "invertido": _invertido(pat, seam),
            }
        )
    return out


def _uniones_no_verificadas(pat: CortePattern) -> list[dict[str, Any]]:
    """Uniones reales de la prenda que el motor no declara como costura."""
    if pat.familia == "remera":
        return [
            {
                "nombre": "centro_doblado",
                "detalle": (
                    "espalda y delantera son medias piezas: el borde centro_doblado va sobre "
                    "la tela doblada, no se cose (el doblez es el centro del panel)"
                ),
                "tramos": [
                    {"pieza": "espalda", "segmento": 5},
                    {"pieza": "delantera", "segmento": 5},
                ],
            },
            {
                "nombre": "dobladillos",
                "detalle": "se doblan 3 cm al reves y se cosen; no unen dos piezas",
                "tramos": [
                    {"pieza": "espalda", "segmento": 4},
                    {"pieza": "delantera", "segmento": 4},
                    {"pieza": "manga", "segmento": 3},
                ],
            },
        ]
    if pat.familia == "vestido":
        falda_t, falda_d = pat.piece("falda_trasera"), pat.piece("falda_delantera")
        return [
            {
                "nombre": "centro_doblado",
                "detalle": (
                    "el cuerpo (espalda y delantera) son medias piezas: el borde centro_doblado "
                    "va sobre la tela doblada, no se cose"
                ),
                "tramos": [
                    {"pieza": "cuerpo_espalda", "segmento": len(pat.piece("cuerpo_espalda").edges) - 1},
                    {"pieza": "cuerpo_delantera", "segmento": len(pat.piece("cuerpo_delantera").edges) - 1},
                ],
            },
            {
                "nombre": "centro_trasero_falda",
                "detalle": (
                    f"la falda trasera se corta 2 veces: su borde centro se une con el espejo, "
                    f"dejando abiertos {CIERRE_POLLERA_CM} cm desde la cintura para el cierre"
                ),
                "tramos": [{"pieza": "falda_trasera", "segmento": 10}],
                "largo_cm": round(falda_t.outline.sub_outline(10, 11).length(), 2),
            },
            {
                "nombre": "centro_delantero_falda",
                "detalle": "la falda delantera se corta 2 veces: su borde centro se une con el espejo",
                "tramos": [{"pieza": "falda_delantera", "segmento": 7}],
                "largo_cm": round(falda_d.outline.sub_outline(7, 8).length(), 2),
            },
            {
                "nombre": "dobladillos",
                "detalle": "se doblan 3 cm al reves y se cosen",
                "tramos": [
                    {"pieza": "falda_trasera", "segmento": 9},
                    {"pieza": "falda_delantera", "segmento": 6},
                    {"pieza": "manga", "segmento": 3},
                ],
            },
        ]
    if pat.familia == "pollera":
        trasera, delantera = pat.piece("trasera"), pat.piece("delantera")
        cinturilla = pat.piece("cinturilla")
        cintura = next((o.objetivo_cm for o in pat.objetivos if o.name == "cintura"), 0.0)
        return [
            {
                "nombre": "centro_trasero",
                "detalle": (
                    f"la pieza trasera se corta 2 veces: su borde centro se une con el espejo, "
                    f"dejando abiertos {CIERRE_POLLERA_CM} cm desde la cintura para el cierre"
                ),
                "tramos": [{"pieza": "trasera", "segmento": 10}],
                "largo_cm": round(trasera.outline.sub_outline(10, 11).length(), 2),
            },
            {
                "nombre": "centro_delantero",
                "detalle": "la pieza delantera se corta 2 veces: su borde centro se une con el espejo",
                "tramos": [{"pieza": "delantera", "segmento": 7}],
                "largo_cm": round(delantera.outline.sub_outline(7, 8).length(), 2),
            },
            {
                "nombre": "cinturilla_cintura",
                "detalle": (
                    "el borde largo de la cinturilla se cose al borde de cintura de la prenda "
                    f"(objetivo {cintura:.2f} cm) con la extension del cierre; la cinturilla "
                    "mide 3 cm mas y se dobla al medio a lo largo"
                ),
                "tramos": [
                    {"pieza": "cinturilla", "segmento": 0, "largo_cm": round(cinturilla.outline.sub_outline(0, 1).length(), 2)},
                    {"pieza": "trasera", "segmento": 0},
                    {"pieza": "trasera", "segmento": 3},
                    {"pieza": "trasera", "segmento": 6},
                    {"pieza": "delantera", "segmento": 0},
                    {"pieza": "delantera", "segmento": 3},
                ],
                "largo_cm": round(cintura, 2),
            },
            {
                "nombre": "dobladillo",
                "detalle": "se dobla 3 cm al reves y se cose",
                "tramos": [
                    {"pieza": "trasera", "segmento": 9},
                    {"pieza": "delantera", "segmento": 6},
                ],
            },
        ]
    return []


def _alto_armado(patron: CortePattern) -> dict[str, float] | None:
    """Alto de la prenda ya armada, medido sobre el molde.

    Es la expectativa geometrica: del borde de arriba de la cinturilla (que va
    doblada al medio, asi que su alto terminado es la mitad del alto de la pieza)
    al dobladillo. Se mide en el centro y en el costado porque la cintura sube
    hacia el costado: en el centro la prenda es mas corta.
    """
    banda = next((p for p in patron.pieces if p.key == "cinturilla"), None)
    if banda is None:
        return None
    cuerpo = next(
        (p for p in patron.pieces if "dobladillo" in (p.edges or ()) and p.cut == 2), None
    )
    if cuerpo is None:
        return None
    segs = cuerpo.outline.closed().segments
    etiquetas = cuerpo.edges
    n = len(segs)
    hem_y: float | None = None
    y_centro: float | None = None
    y_costado: float | None = None
    for i, etiqueta in enumerate(etiquetas):
        if etiqueta == "dobladillo":
            hem_y = max(segs[i].a[1], segs[i].b[1])
        if etiqueta != "cintura":
            continue
        vecinos = {etiquetas[(i - 1) % n], etiquetas[(i + 1) % n]}
        # el extremo de la cintura que toca el centro y el que toca el costado
        if "centro" in vecinos:
            y_centro = segs[i].a[1] if etiquetas[(i - 1) % n] == "centro" else segs[i].b[1]
        if "costado" in vecinos:
            y_costado = segs[i].a[1] if etiquetas[(i - 1) % n] == "costado" else segs[i].b[1]
    if hem_y is None or y_centro is None or y_costado is None:
        return None
    # alto de la banda: el lado corto del rectangulo
    lados = [
        banda.outline.sub_outline(k, k + 1).length()
        for k in range(len(banda.outline.closed().segments))
    ]
    alto_banda = min(lados) if lados else 0.0
    terminado = alto_banda / 2.0  # va doblada al medio
    return {
        "alto_centro_mm": round((hem_y - y_centro + terminado) * 10.0, 1),
        "alto_costado_mm": round((hem_y - y_costado + terminado) * 10.0, 1),
        "alto_panel_mm": round(
            (hem_y - min(y_centro, y_costado)) * 10.0, 1
        ),
        "cinturilla_terminada_mm": round(terminado * 10.0, 1),
        "cinturilla_cortada_mm": round(alto_banda * 10.0, 1),
    }


def mapa(
    familia: str,
    medidas: MedidasCuerpo,
    talle: str,
    largo_manga: float | None = None,
    vuelo: float = 0.0,
    cinturilla_cm: float = CINTURILLA_TERMINADA_CM,
) -> dict[str, Any]:
    if familia == "remera":
        patron = draft_remera(medidas, talle)
    elif familia == "buzo":
        patron = draft_buzo(medidas, talle)
    elif familia == "pollera":
        patron = draft_pollera(medidas, talle, cinturilla_cm=cinturilla_cm)
    elif familia == "vestido":
        # Sin `largo_manga` el vestido sale como lo traza el motor (manga corta).
        # Con manga larga aparecen la curva de codo y la pinza, y sus costuras.
        patron = (
            draft_vestido(
                medidas,
                talle,
                largo_manga=medidas.largo_manga if largo_manga is None else largo_manga,
                vuelo=vuelo,
            )
            if largo_manga is not None or vuelo
            else draft_vestido(medidas, talle)
        )
    elif familia == "short":
        patron = draft_short(medidas, talle)
    else:
        patron = draft_pantalon(medidas, talle, cinturilla_cm=cinturilla_cm)
    # Cuentas de la cinturilla: la banda se corta igual a la cintura del molde mas
    # el cruce del cierre. Va escrito para que el desajuste se vea sin abrir nada.
    banda = next((p for p in patron.pieces if p.key == "cinturilla"), None)
    cinturilla_mm = round(banda.outline.sub_outline(0, 1).length() * 10.0, 1) if banda else None
    cintura_mm = round(
        sum(
            p.outline.sub_outline(i, i + 1).length()
            for p in patron.pieces
            if p.cut == 2
            for i, e in enumerate(p.edges)
            if e == "cintura"
        )
        * 2.0
        * 10.0,
        1,
    )
    report = verificar(patron)
    # El molde se dibuja sobre el cuerpo mas la holgura. Va escrito en el archivo
    # para que nadie lea la medida del molde como si fuera la del cuerpo.
    objetivos = {o.name: round(o.objetivo_cm, 2) for o in patron.objetivos}
    if "objetivo_cadera" in patron.meta:
        objetivos["cadera"] = round(float(patron.meta["objetivo_cadera"]), 2)
    # Solo las medidas del cuerpo sobre las que se apoya este molde: las demas
    # (busto en una pollera, por ejemplo) no entran y confunden.
    cuerpo = {
        k: round(float(getattr(medidas, k)), 2)
        for k in objetivos
        if getattr(medidas, k, None) is not None
    }
    holguras = {
        k: round(objetivos[k] - cuerpo[k], 2) for k in ("cintura", "cadera") if k in objetivos
    }
    return {
        "familia": patron.familia,
        "talle": patron.talle,
        "medidas_cuerpo_cm": cuerpo,
        "objetivos_molde_cm": objetivos,
        "holguras_cm": holguras,
        "piezas": _piezas(patron),
        "cinturilla_mm": cinturilla_mm,
        # Alto de la prenda ya armada, medido sobre el molde y no sobre una malla.
        "alto_armado_mm": _alto_armado(patron),
        "cintura_paneles_mm": cintura_mm if banda else None,
        "cruce_cierre_mm": (
            round(cinturilla_mm - cintura_mm, 1) if banda and cinturilla_mm is not None else None
        ),
        # La costura de la cinturilla va 1 a 1, como en el archivo de la M: el
        # motor mide el lado entero de la banda y el cruce aparece como
        # desbalance. Se escribe para que nadie lo lea como un defecto.
        "costura_cinturilla": (
            "1 a 1: la banda incluye el cruce del cierre, asi que el motor marca "
            f"{round(cinturilla_mm - cintura_mm, 1)} mm de desbalance y es el cruce, no un defecto"
            if banda and cinturilla_mm is not None
            else None
        ),
        "costuras": _costuras(patron),
        "uniones_no_verificadas": _uniones_no_verificadas(patron),
        "orden_de_armado": list(instrucciones(patron).pasos),
        "verifica": report.ok,
        "problemas": [f"{i.code}: {i.detail}" for i in report.issues],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "familia", choices=("remera", "buzo", "pollera", "pantalon", "short", "vestido")
    )
    ap.add_argument("--talle", default="M")
    ap.add_argument("--busto", type=float, required=True)
    ap.add_argument("--cintura", type=float, required=True)
    ap.add_argument("--cadera", type=float, required=True)
    ap.add_argument(
        "--largo-manga",
        type=float,
        default=None,
        help="vestido: largo de manga en cm (40 o mas = manga larga con codo y pinza)",
    )
    ap.add_argument("--vuelo", type=float, default=0.0, help="vestido: cm de vuelo por costado")
    ap.add_argument(
        "--cinturilla",
        type=float,
        default=CINTURILLA_TERMINADA_CM,
        help="ancho de cinturilla terminada en cm (2 a 8; la pieza se corta del doble)",
    )
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    medidas = MedidasCuerpo.desde_talle(args.talle).con_medidas(
        {"busto": args.busto, "cintura": args.cintura, "cadera": args.cadera}
    )
    salida = mapa(
        args.familia, medidas, args.talle, args.largo_manga, args.vuelo, args.cinturilla
    )
    if args.json:
        print(json.dumps(salida, ensure_ascii=False, indent=1))
        return 0 if salida["verifica"] else 1
    print(f"{salida['familia']} talle {salida['talle']}")
    for pieza in salida["piezas"]:
        print(f"  {pieza['key']} ({pieza['se_corta']}, cortar {pieza['cut']})")
        for seg in pieza["segmentos"]:
            print(f"    [{seg['segmento']}] {seg['borde']:14s} {seg['tipo']:6s} {seg['largo_cm']:6.2f} cm")
        for pinza in pieza["pinzas"]:
            print(f"    pinza {pinza['ancho_cm']} x {pinza['largo_cm']} cm")
    print("  costuras verificadas:")
    for cos in salida["costuras"]:
        a = " + ".join(f"{t['pieza']}[{t['segmento']}]{t['borde']} {t['largo_cm']}" for t in cos["lado_a"])
        b = " + ".join(f"{t['pieza']}[{t['segmento']}]{t['borde']} {t['largo_cm']}" for t in cos["lado_b"])
        print(f"    {cos['nombre']}: {a}  <>  {b}   (ease {cos['ease_cm']}, ok {cos['verificada']})")
    print("  uniones no verificadas:")
    for union in salida["uniones_no_verificadas"]:
        print(f"    {union['nombre']}: {union['detalle']}")
    print("  orden de armado:")
    for i, paso in enumerate(salida["orden_de_armado"], 1):
        print(f"    {i}. {paso}")
    return 0 if salida["verifica"] else 1


if __name__ == "__main__":
    sys.exit(main())
