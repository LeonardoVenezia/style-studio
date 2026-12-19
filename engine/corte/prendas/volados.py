"""Controles de la pollera de volados (fruncido entre niveles).

Se reconoce por `niveles` en el meta del molde: la familia es "pollera".
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engine.corte.patron import CortePattern
    from engine.corte.verificar import CorteReport


def aplica(patron: CortePattern) -> bool:
    return "niveles" in patron.meta


def controlar(pattern: CortePattern, report: CorteReport) -> None:
    """Pollera de volados: fruncido razonable (ni plano ni amontonado)."""
    f = pattern.meta["fruncido"]
    if not 1.3 <= f <= 2.0:
        report.add("forma_volados", f"fruncido entre niveles {f:.2f} fuera de 1,3 a 2,0")
    fc = pattern.meta["fruncido_cintura"]
    if not 1.0 <= fc <= 2.0:
        report.add("forma_volados", f"fruncido en la cintura {fc:.2f} fuera de 1,0 a 2,0")
