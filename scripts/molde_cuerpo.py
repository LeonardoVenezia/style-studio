"""Molde de una prenda sobre un cuerpo medido (linea de comandos).

El motor traza siempre a partir de `MedidasCuerpo`: las tres circunferencias
que se miden en una persona (busto, cintura, cadera) y las medidas de arriba
que salen de formulas sobre el busto (ver `engine/corte/medidas.py`). Este
script arma ese cuerpo, traza la prenda, la verifica e imprime las medidas de
cada pieza; con `--json` devuelve ademas el contorno exacto de las piezas
(segmentos y pinzas, en cm) para que otro programa pueda usar el molde.

Uso:
  python scripts/molde_cuerpo.py remera --busto 87.5 --cintura 61.2 --cadera 93.2
  python scripts/molde_cuerpo.py pollera --busto 87.5 --cintura 61.2 --cadera 93.2 --json
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from engine.corte.geometry import Cubic, Line, p_dist
from engine.corte.medidas import MedidasCuerpo
from engine.corte.pantalon import draft_pantalon
from engine.corte.patron import CortePattern, Piece
from engine.corte.pollera import draft_pollera
from engine.corte.remera import draft_remera
from engine.corte.verificar import verificar

CAMPOS_CUERPO = (
    "busto",
    "cintura",
    "cadera",
    "cuello",
    "hombro",
    "espalda",
    "sisa",
    "nuca_a_cintura",
    "tiro",
    "cintura_a_cadera",
    "cintura_al_suelo",
)


def _bbox(piece: Piece) -> tuple[float, float]:
    pts = piece.outline.closed().points(n=48)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return max(xs) - min(xs), max(ys) - min(ys)


def _segmento(seg: Line | Cubic) -> dict[str, Any]:
    if isinstance(seg, Line):
        return {"tipo": "linea", "a": list(seg.a), "b": list(seg.b)}
    return {
        "tipo": "cubica",
        "a": list(seg.a),
        "c1": list(seg.c1),
        "c2": list(seg.c2),
        "b": list(seg.b),
    }


def _pieza(piece: Piece) -> dict[str, Any]:
    ancho, alto = _bbox(piece)
    return {
        "key": piece.key,
        "cut": piece.cut,
        "fold": piece.fold,
        "ancho_cm": round(ancho, 2),
        "alto_cm": round(alto, 2),
        "perimetro_cm": round(piece.outline.closed().length(), 2),
        "edges": list(piece.edges),
        "segmentos": [_segmento(s) for s in piece.outline.closed().segments],
        "pinzas": [
            {
                "p1": list(d.p1),
                "p2": list(d.p2),
                "apex": list(d.apex),
                "ancho_cm": round(p_dist(d.p1, d.p2), 2),
                "largo_cm": round(p_dist(d.p1, d.apex), 2),
            }
            for d in piece.darts
        ],
    }


def _patron(familia: str, medidas: MedidasCuerpo, talle: str, largo: float | None) -> CortePattern:
    if familia == "remera":
        return draft_remera(medidas, talle, **({} if largo is None else {"largo": largo}))
    if familia == "pollera":
        return draft_pollera(medidas, talle, **({} if largo is None else {"largo": largo}))
    return draft_pantalon(medidas, talle)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("familia", choices=("remera", "pollera", "pantalon"))
    ap.add_argument("--talle", default="M")
    ap.add_argument("--busto", type=float, required=True)
    ap.add_argument("--cintura", type=float, required=True)
    ap.add_argument("--cadera", type=float, required=True)
    ap.add_argument("--largo", type=float, default=None)
    ap.add_argument("--json", action="store_true", help="devuelve el molde completo en JSON")
    args = ap.parse_args(argv)

    cuerpo = MedidasCuerpo.desde_talle(args.talle).con_medidas(
        {"busto": args.busto, "cintura": args.cintura, "cadera": args.cadera}
    )
    patron = _patron(args.familia, cuerpo, args.talle, args.largo)
    report = verificar(patron)
    salida: dict[str, Any] = {
        "familia": patron.familia,
        "talle": patron.talle,
        "cuerpo": {k: round(getattr(cuerpo, k), 2) for k in CAMPOS_CUERPO},
        "piezas": [_pieza(p) for p in patron.pieces],
        "meta": {k: round(v, 2) for k, v in patron.meta.items()},
        "objetivos": [
            {"name": o.name, "objetivo_cm": round(o.objetivo_cm, 2), "tolerancia_cm": o.tolerancia_cm}
            for o in patron.objetivos
        ],
        "avisos": list(patron.warnings),
        "verifica": report.ok,
        "problemas": [f"{i.code}: {i.detail}" for i in report.issues],
    }
    if args.json:
        print(json.dumps(salida, ensure_ascii=False, indent=1))
        return 0 if report.ok else 1
    print(f"{patron.familia} talle {patron.talle}")
    print("cuerpo: " + ", ".join(f"{k} {salida['cuerpo'][k]}" for k in CAMPOS_CUERPO))
    for pieza in salida["piezas"]:
        pinzas = len(pieza["pinzas"])
        print(
            f"  {pieza['key']}: {pieza['ancho_cm']} x {pieza['alto_cm']} cm, "
            f"perimetro {pieza['perimetro_cm']} cm, cortar {pieza['cut']}"
            + (", al hilo doblado" if pieza["fold"] else "")
            + (f", {pinzas} pinza(s)" if pinzas else "")
        )
    for objetivo in salida["objetivos"]:
        print(f"  objetivo {objetivo['name']}: {objetivo['objetivo_cm']} cm")
    for aviso in salida["avisos"]:
        print(f"  aviso: {aviso}")
    print("verifica: " + ("si" if report.ok else "NO"))
    for problema in salida["problemas"]:
        print(f"  problema: {problema}")
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
