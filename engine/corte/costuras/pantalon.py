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

# No se cosen: cintura con sus pinzas, bajos, y el tiro (con bragueta delantera
# y centro trasero).
LIBRES = (
    Borde("delantera", "cintura"),
    Borde("delantera", "pinza"),
    Borde("delantera", "dobladillo"),
    Borde("delantera", "tiro"),
    Borde("delantera", "bragueta"),
    Borde("espalda", "cintura"),
    Borde("espalda", "pinza"),
    Borde("espalda", "dobladillo"),
    Borde("espalda", "tiro"),
    Borde("espalda", "centro"),
)
