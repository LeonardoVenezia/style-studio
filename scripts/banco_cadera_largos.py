"""Banco antes/despues de la cadera y los largos declarados (D109).

  python scripts/banco_cadera_largos.py            # la tabla en markdown
  python scripts/banco_cadera_largos.py --antes    # solo lo que se pedia

"Antes" no hay objetivo que medir: la cadera vivia en `meta` y el largo no se
declaraba, asi que el molde podia entregar cualquier cosa sin que nada lo viera.
Para que la comparacion sea contra algo, el "antes" imprime lo que el molde
dibuja medido con la misma regla, y el "despues" agrega el objetivo declarado y
el desvio. Un desvio distinto de cero en la columna `desvio` es un molde que se
entrega fuera de lo que promete.
"""

from __future__ import annotations

import argparse
import sys
from typing import Any

from api.corte import CorteRequest, armar_corte
from engine.corte.objetivos import medir_objetivo
from engine.sizes import BODY_SIZES

TALLES = ("XS", "S", "M", "L", "XL", "2XL", "3XL")


def casos() -> list[tuple[str, dict[str, Any]]]:
    """Los casos del banco: los siete talles por familia y las variantes que mueven el largo."""
    out: list[tuple[str, dict[str, Any]]] = []
    for familia in ("pollera", "pantalon", "short", "vestido"):
        for talle in TALLES:
            out.append((f"{familia} {talle}", {"familia": familia, "talle": talle}))
    variantes: list[dict[str, Any]] = [
        {"familia": "pollera", "talle": "M", "largo": 35.0},
        {"familia": "pollera", "talle": "M", "largo": 100.0},
        {"familia": "pollera", "talle": "M", "vuelo": 20.0},
        {"familia": "pollera", "talle": "M", "cintura": "elastica"},
        {"familia": "pollera", "talle": "M", "pinzas": "ninguna"},
        {"familia": "pollera", "talle": "M", "volados": 2},
        {"familia": "pollera", "talle": "M", "volados": 4, "largo": 95.0},
        {"familia": "pantalon", "talle": "M", "largo": 95.0},
        {"familia": "pantalon", "talle": "M", "boca_cm": 56.0},
        {"familia": "pantalon", "talle": "M", "cintura": "elastica"},
        {"familia": "pantalon", "talle": "3XL", "boca_cm": 60.0},
        {"familia": "short", "talle": "M", "largo": 32.0},
        {"familia": "short", "talle": "M", "largo": 58.0},
        {"familia": "vestido", "talle": "M", "largo": 40.0},
        {"familia": "vestido", "talle": "M", "largo": 110.0},
        {"familia": "vestido", "talle": "M", "vuelo": 10.0},
        {
            "familia": "pollera",
            "talle": "M",
            "medidas": {"cintura": 104.0, "cadera": 128.0},
            "largo": 100.0,
        },
        {"familia": "pantalon", "talle": "M", "medidas": {"tiro": 33.0, "cadera": 106.0}},
    ]
    for pedido in variantes:
        etiqueta = pedido["familia"] + " " + " ".join(
            f"{k}={v}" for k, v in pedido.items() if k not in ("familia", "talle")
        )
        out.append((etiqueta, pedido))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Banco de cadera y largos.")
    parser.add_argument("--antes", action="store_true", help="solo lo que el molde dibuja")
    args = parser.parse_args(argv)

    print(
        "| caso | cadera pedida | cadera medida | desvio | largo pedido | largo declarado "
        "| largo medido | desvio |"
    )
    print("|---|---|---|---|---|---|---|---|")
    for etiqueta, pedido in casos():
        patron, _params = armar_corte(CorteRequest(**pedido))
        objetivos = {o.name: o for o in patron.objetivos}
        cadera = objetivos.get("cadera")
        largo = objetivos.get("largo")
        c_med = medir_objetivo(patron, cadera) if cadera else None
        l_med = medir_objetivo(patron, largo) if largo else None
        c_obj = cadera.objetivo_cm if cadera else None
        l_obj = largo.objetivo_cm if largo else None
        print(
            f"| {etiqueta} | {_f(c_obj)} | {_f(c_med)} | {_d(c_obj, c_med)} | "
            f"{_f(pedido.get('largo'))} | {_f(l_obj)} | {_f(l_med)} | {_d(l_obj, l_med)} |"
        )
    if args.antes:
        return 0
    print()
    print("Cadera pedida: la del talle o la medida propia, mas la holgura de la prenda.")
    print("Largo pedido: el del molde. En el short es el del pedido mas el tiro, que el")
    print("trazado suma para poder cerrar la pierna (deuda declarada en D109).")
    print("Medidas del talle M: " + ", ".join(f"{k} {v:g}" for k, v in [
        ("busto", BODY_SIZES["M"].bust_cm),
        ("cintura", BODY_SIZES["M"].waist_cm),
        ("cadera", BODY_SIZES["M"].hip_cm),
    ]))
    return 0


def _f(valor: float | None) -> str:
    return "-" if valor is None else f"{valor:.1f}"


def _d(objetivo: float | None, medido: float | None) -> str:
    if objetivo is None or medido is None:
        return "-"
    return f"{medido - objetivo:+.2f}"


if __name__ == "__main__":
    sys.exit(main())
