"""Costuras de la remera de punto: las declara el borde, no el indice."""

from __future__ import annotations

from engine.corte.costuras import HOLGURA_COPA, Borde, DeclaracionCostura, largo_borde
from engine.corte.patron import CortePattern

# ASUNCION: el rib se cose al 85 % del escote (ver docs/fuentes.md).
ESCOTE_RIB = 0.85


def _ease_rib(patron: CortePattern) -> float:
    """El escote dibujado es media prenda: el embebido se mide contra la vuelta entera.

    La tira de cuello mide el 85 % del escote completo, asi que el lado del escote
    (que se declara con `factor=2.0`) le gana por el 15 % restante (D103).
    """
    escote = largo_borde(patron, "espalda", "cuello") + largo_borde(patron, "delantera", "cuello")
    entero = 2.0 * escote
    return entero - entero * ESCOTE_RIB


DECLARACION = (
    DeclaracionCostura("hombro", (Borde("espalda", "hombro"),), (Borde("delantera", "hombro"),)),
    DeclaracionCostura("costado", (Borde("espalda", "costado"),), (Borde("delantera", "costado"),)),
    # La copa son dos tramos curvos y cada uno se cose contra SU sisa: el tramo 0 es
    # la mitad de la espalda y el 1 la de la delantera. Declarar la copa entera contra
    # las dos sisas juntas dejaba pasar medio centimetro cruzado (la mitad de la
    # espalda cosida a la sisa delantera), que es lo que torcia la manga (D074).
    DeclaracionCostura(
        "copa_sisa_espalda",
        (Borde("manga", "copa", 0),),
        (Borde("espalda", "sisa"),),
        sin_direccion="marcos distintos: el grano de la manga no es el del cuerpo",
        # La copa va mas larga que la sisa: la diferencia es la holgura que se reparte
        # al coser (D115). Si no se declara, el verificador la lee como costura desigual.
        ease_cm=HOLGURA_COPA / 2.0,
    ),
    DeclaracionCostura(
        "copa_sisa_delantera",
        (Borde("manga", "copa", 1),),
        (Borde("delantera", "sisa"),),
        sin_direccion="marcos distintos: el grano de la manga no es el del cuerpo",
        # La copa va mas larga que la sisa: la diferencia es la holgura que se reparte
        # al coser (D115). Si no se declara, el verificador la lee como costura desigual.
        ease_cm=HOLGURA_COPA / 2.0,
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
        (Borde("espalda", "cuello"), Borde("delantera", "cuello")),
        (Borde("cuello", "rib", 0),),
        ease_cm=_ease_rib,
        factor=2.0,  # los paneles van dibujados a la mitad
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
