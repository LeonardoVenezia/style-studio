"""Controles de forma por prenda, fuera del nucleo del verificador.

El nucleo (`engine/corte/controles.py`) controla lo que vale para cualquier
molde: contornos cerrados, lineas que no se cruzan ni se salen, margenes,
piezas que no se pisan en la hoja. Lo que depende de la prenda (las
proporciones de una remera estandar, el fruncido de una pollera de volados)
vive aca, un modulo por prenda, y el nucleo no sabe cuales existen: recorre el
registro.

Agregar una prenda nueva con controles propios = agregar un modulo con
`aplica(patron)` y `controlar(patron, report)` y sumarlo a `MODULOS`. El nucleo
no se toca.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from engine.corte.prendas import remera, volados

if TYPE_CHECKING:
    from engine.corte.patron import CortePattern
    from engine.corte.verificar import CorteReport


class ControlesDePrenda(Protocol):
    """Lo que expone un modulo de prenda."""

    def aplica(self, patron: CortePattern) -> bool: ...

    def controlar(self, patron: CortePattern, report: CorteReport) -> None: ...


MODULOS: tuple[ControlesDePrenda, ...] = (remera, volados)


def controles_de_prenda(patron: CortePattern, report: CorteReport) -> None:
    """Corre los controles de todas las prendas que apliquen a este molde."""
    for modulo in MODULOS:
        if modulo.aplica(patron):
            modulo.controlar(patron, report)


__all__ = ["MODULOS", "ControlesDePrenda", "controles_de_prenda"]
