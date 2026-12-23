"""Largos de costura por talle, medidos con el mismo motor que verifica el molde.

Sirve de referencia: es la tabla contra la que se compara cualquier molde nuevo
(el del PDF, el del `.ffbrc`, el que mida otro carril). No fija nada: los tests
fijan la forma; esto imprime los numeros para mirarlos.

Uso:
  python scripts/tabla_costuras.py remera
  python scripts/tabla_costuras.py buzo --talles XS,M,3XL
"""

from __future__ import annotations

import argparse
from collections.abc import Callable

from engine.corte.buzo import draft_buzo
from engine.corte.costuras import resolver
from engine.corte.costuras.buzo import DECLARACION as DECLARACION_BUZO
from engine.corte.costuras.remera import DECLARACION as DECLARACION_REMERA
from engine.corte.medidas import MedidasCuerpo
from engine.corte.patron import CortePattern
from engine.corte.remera import draft_remera
from engine.corte.verificar import _lados_length

TALLES = ("XS", "S", "M", "L", "XL", "3XL")

FAMILIAS: dict[str, tuple[Callable[..., CortePattern], tuple[object, ...]]] = {
    "remera": (draft_remera, DECLARACION_REMERA),
    "buzo": (draft_buzo, DECLARACION_BUZO),
}


def tabla(familia: str, talles: tuple[str, ...]) -> list[str]:
    trazar, declaracion = FAMILIAS[familia]
    filas = ["| talle | costura | lado A (mm) | lado B (mm) | dif (mm) | dif % |"]
    filas.append("|---|---|---|---|---|---|")
    for talle in talles:
        patron = trazar(MedidasCuerpo.desde_talle(talle), talle)
        for seam in resolver(declaracion, patron):  # type: ignore[arg-type]
            a = _lados_length(patron, seam.lado_a) * seam.factor * 10.0
            b = _lados_length(patron, seam.lado_b) * 10.0
            dif = a - b - seam.ease_cm * 10.0
            pct = 100.0 * (a - b) / b if b else 0.0
            # Evitar el "-0.0" que se lee como error de cuentas.
            dif = 0.0 if abs(dif) < 0.05 else dif
            pct = 0.0 if abs(pct) < 0.05 else pct
            filas.append(f"| {talle} | {seam.name} | {a:.1f} | {b:.1f} | {dif:+.1f} | {pct:+.1f}% |")
    return filas


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("familia", choices=tuple(FAMILIAS))
    ap.add_argument("--talles", default=",".join(TALLES))
    args = ap.parse_args(argv)
    talles = tuple(t.strip() for t in args.talles.split(",") if t.strip())
    print(f"# {args.familia}: largos de costura en mm\n")
    print("\n".join(tabla(args.familia, talles)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
