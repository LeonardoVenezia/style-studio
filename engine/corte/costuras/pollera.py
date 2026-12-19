"""Costuras de la pollera recta."""

from __future__ import annotations

from engine.corte.costuras import Borde, DeclaracionCostura

DECLARACION = (
    DeclaracionCostura("costado", (Borde("trasera", "costado"),), (Borde("delantera", "costado"),)),
)
