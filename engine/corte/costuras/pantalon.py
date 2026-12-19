"""Costuras del pantalon clasico."""

from __future__ import annotations

from engine.corte.costuras import Borde, DeclaracionCostura

DECLARACION = (
    # Entrepierna: la espalda queda ~1 cm mas larga (se embebe al coser).
    DeclaracionCostura(
        "entrepierna", (Borde("delantera", "entrepierna"),), (Borde("espalda", "entrepierna"),)
    ),
    # Costado: la espalda queda mas larga por la cadera trasera.
    DeclaracionCostura("costado", (Borde("delantera", "costado"),), (Borde("espalda", "costado"),)),
)
