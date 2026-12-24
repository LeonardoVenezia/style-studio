"""Imprime la matriz de cortabilidad en markdown, para `docs/matriz-cortabilidad.md`.

  python scripts/matriz_cortabilidad.py            # la tabla entera
  python scripts/matriz_cortabilidad.py --fallas   # solo lo que no cierra

Los numeros salen de `engine/corte/matriz.py`, que es el mismo que corre el test.
"""

from __future__ import annotations

import argparse
import sys

from api.corte import CorteRequest, armar_corte
from engine.corte.matriz import Fila, casos, medir, revisar


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Matriz de cortabilidad de los moldes.")
    parser.add_argument("--fallas", action="store_true", help="solo los casos con problemas")
    args = parser.parse_args(argv)

    filas: list[Fila] = []
    fallas: list[tuple[str, list[str]]] = []
    for caso in casos():
        patron, params = armar_corte(CorteRequest(**caso.pedido))
        filas.append(medir(caso, patron, params))
        problemas = revisar(caso, patron, params)
        if problemas:
            fallas.append((caso.etiqueta, problemas))

    if not args.fallas:
        print(
            "| caso | piezas | hojas A4 | plotter | entra | paneles .ffbrc | cadera "
            "| largo | desvio |"
        )
        print("|---|---|---|---|---|---|---|---|---|")
        for f in filas:
            entra = "si" if f.plotter_entra else "no"
            cadera = "-" if f.cadera_cm is None else f"{f.cadera_cm:.1f}"
            largo = "-" if f.largo_cm is None else f"{f.largo_cm:.1f}"
            print(
                f"| {f.etiqueta} | {f.piezas} | {f.paginas_a4} | "
                f"{f.plotter_ancho_cm:.1f} x {f.plotter_alto_cm:.1f} cm | {entra} | "
                f"{f.paneles_ffbrc} | {cadera} | {largo} | {f.desvio_max_cm:.2f} cm |"
            )
        print()

    print(f"Casos: {len(filas)}. Con problemas: {len(fallas)}.")
    for etiqueta, problemas in fallas:
        print(f"- {etiqueta}")
        for p in problemas:
            print(f"    - {p}")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
