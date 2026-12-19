"""Costuras de la pollera de volados (parametrica: depende de cuantos niveles)."""

from __future__ import annotations

from collections.abc import Sequence

from engine.corte.costuras import Borde, DeclaracionCostura


def declaraciones(
    niveles: int, anchos: Sequence[float], cortes: Sequence[int]
) -> tuple[DeclaracionCostura, ...]:
    """Costuras de una pollera de `niveles` volados.

    Cada volado cierra su costado y se frunce contra el de abajo: la diferencia de
    largo entre los dos es el fruncido declarado (por pieza; se compara el total
    porque los niveles tienen distinta cantidad de piezas).
    """
    out: list[DeclaracionCostura] = []
    for i in range(niveles):
        volado = f"volado_{i + 1}"
        out.append(
            DeclaracionCostura(
                f"costado_volado_{i + 1}",
                (Borde(volado, "costado", 0),),
                (Borde(volado, "costado", 1),),
            )
        )
    for i in range(1, niveles):
        arriba = f"volado_{i + 1}"
        abajo = f"volado_{i}"
        out.append(
            DeclaracionCostura(
                f"fruncido_{i}_{i + 1}",
                tuple(Borde(arriba, "costura", 0) for _ in range(cortes[i])),
                tuple(Borde(abajo, "costura", 1) for _ in range(cortes[i - 1])),
                ease_cm=anchos[i] - anchos[i - 1],
            )
        )
    return tuple(out)


def libres(niveles: int) -> tuple[Borde, ...]:
    """Bordes que no se cosen: el de arriba del primer volado (va a la cinturilla),
    el bajo del ultimo y la cinturilla entera."""
    return (
        Borde("volado_1", "costura", 0),
        Borde(f"volado_{niveles}", "dobladillo"),
        Borde("cinturilla", "costura"),
    )
