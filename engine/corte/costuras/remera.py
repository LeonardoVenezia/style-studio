"""Costuras de la remera de punto: las declara el borde, no el indice."""

from __future__ import annotations

from engine.corte.costuras import Borde, DeclaracionCostura, largo_borde
from engine.corte.patron import CortePattern

# ASUNCION: el rib se cose al 85 % del escote (ver docs/fuentes.md).
ESCOTE_RIB = 0.85


def _ease_rib(patron: CortePattern) -> float:
    escote = largo_borde(patron, "espalda", "cuello") + largo_borde(patron, "delantera", "cuello")
    return escote * ESCOTE_RIB - escote


DECLARACION = (
    DeclaracionCostura("hombro", (Borde("espalda", "hombro"),), (Borde("delantera", "hombro"),)),
    DeclaracionCostura("costado", (Borde("espalda", "costado"),), (Borde("delantera", "costado"),)),
    # La copa (los dos tramos curvos de la manga) se cose contra la sisa completa.
    DeclaracionCostura(
        "copa_sisa",
        (Borde("manga", "copa"),),
        (Borde("espalda", "sisa"), Borde("delantera", "sisa")),
    ),
    # Tubo de la manga: los dos bordes bajo la copa se cosen entre si (sobaco).
    DeclaracionCostura(
        "manga_tubo", (Borde("manga", "lado_manga", 0),), (Borde("manga", "lado_manga", 1),)
    ),
    # El rib se cierra en anillo por sus dos extremos cortos.
    DeclaracionCostura("cuello_anillo", (Borde("cuello", "rib", 1),), (Borde("cuello", "rib", 3),)),
    # El rib se cose al escote estirado: mide el 85 % del escote.
    DeclaracionCostura(
        "cuello_escote",
        (Borde("cuello", "rib", 0),),
        (Borde("espalda", "cuello"), Borde("delantera", "cuello")),
        ease_cm=_ease_rib,
    ),
)

# Bordes que no se cosen: bajos, centro al doblez y el borde alto del rib.
LIBRES = (
    Borde("espalda", "dobladillo"),
    Borde("espalda", "centro_doblado"),
    Borde("delantera", "dobladillo"),
    Borde("delantera", "centro_doblado"),
    Borde("manga", "dobladillo"),
    Borde("cuello", "rib", 2),
)
