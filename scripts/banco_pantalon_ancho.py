"""Banco antes/despues del pantalon ancho: que cambia al abrir la rodilla de la espalda.

Imprime el largo de las dos costuras de cada lado (entrepierna y costado) con la
rodilla vieja (1 cm, la de la boca de la formula) y con la rodilla que el motor elige
para que el molde cierre. Milimetros, linea de costura.

  python scripts/banco_pantalon_ancho.py
"""

from __future__ import annotations

import sys

from api.corte import CorteRequest, _armar_exacto

TALLES = ("XS", "S", "M", "L", "XL", "2XL", "3XL")
BOCAS = (40.0, 50.0, 60.0)


def _lados(patron) -> dict[str, tuple[float, float]]:  # type: ignore[no-untyped-def]
    salida: dict[str, tuple[float, float]] = {}
    for seam in patron.seams:
        if seam.name not in ("entrepierna", "costado"):
            continue
        a = sum(patron.piece(p).outline.sub_outline(i, j).length() for p, (i, j) in seam.lado_a)
        b = sum(patron.piece(p).outline.sub_outline(i, j).length() for p, (i, j) in seam.lado_b)
        salida[seam.name] = (a * 10.0, b * 10.0)
    return salida


def _intento(familia: str, talle: str, boca: float, rodilla: float) -> tuple[str, float, dict]:
    req = CorteRequest(familia=familia, talle=talle, boca_cm=boca)  # type: ignore[arg-type]
    try:
        patron, _ = _armar_exacto(req, rodilla_espalda_cm=rodilla)
    except ValueError as exc:
        return ("no cierra", 0.0, {"error": str(exc).split(";")[0]})
    lados = _lados(patron)
    desvio = max(
        abs(a - b) for a, b in lados.values()
    )
    return ("cierra", desvio, lados)


def main(argv: list[str] | None = None) -> int:
    for familia in ("pantalon", "short"):
        print(f"\n## {familia.capitalize()}\n")
        print("| talle | boca | rodilla | costura | delantera | espalda | dif |")
        print("|---|---|---|---|---|---|---|")
        for talle in TALLES:
            for boca in BOCAS:
                viejo_estado, _, viejo = _intento(familia, talle, boca, 1.0)
                nuevo = None
                # Paso fino: la rodilla mas chica que cierra, igual que el motor.
                for paso in range(10, 41):
                    rodilla = round(paso * 0.1, 2)
                    estado, _, lados = _intento(familia, talle, boca, rodilla)
                    if estado == "cierra":
                        nuevo = (rodilla, lados)
                        break
                if nuevo is None:
                    print(f"| {talle} | {boca:g} | - | ninguna rodilla cierra | | | |")
                    continue
                rodilla, lados = nuevo
                for costura in ("entrepierna", "costado"):
                    d = lados[costura][0] - lados[costura][1]
                    print(
                        f"| {talle} | {boca:g} | {rodilla:g} | {costura} | "
                        f"{lados[costura][0]:.1f} | {lados[costura][1]:.1f} | {d:+.1f} |"
                    )
                if viejo_estado != "cierra":
                    print(f"| {talle} | {boca:g} | 1 (antes) | {viejo['error'][-46:]} | | | |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
