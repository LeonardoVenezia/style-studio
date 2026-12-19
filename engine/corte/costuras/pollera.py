"""Costuras de la pollera recta."""

from __future__ import annotations

from engine.corte.costuras import Borde, DeclaracionCostura

DECLARACION = (
    DeclaracionCostura("costado", (Borde("trasera", "costado"),), (Borde("delantera", "costado"),)),
)

# No se cosen: cintura con sus pinzas, bajos y centros de cada panel, y la
# cinturilla entera (hoy su union al cuerpo no se verifica).
LIBRES = (
    Borde("trasera", "cintura"),
    Borde("trasera", "pinza"),
    Borde("trasera", "dobladillo"),
    Borde("trasera", "centro"),
    Borde("delantera", "cintura"),
    Borde("delantera", "pinza"),
    Borde("delantera", "dobladillo"),
    Borde("delantera", "centro"),
    Borde("cinturilla", "costura"),
)
