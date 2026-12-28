"""Costuras del buzo de cuello redondo: cuerpo de remera con punos y cinturilla.

El cuerpo es el mismo de la remera, asi que las costuras de arriba son las mismas.
Lo propio del buzo son las dos piezas de punto: el puno (en la manga) y la
cinturilla (en el bajo del cuerpo). Las dos se cosen estiradas, y el estiramiento
va declarado como embebido: es una decision de diseno, no un parecido.
"""

from __future__ import annotations

from engine.corte.costuras import HOLGURA_COPA, Borde, DeclaracionCostura, largo_borde
from engine.corte.patron import CortePattern

# ASUNCION: el punto del puno y de la cinturilla se estira al 90 % (ver docs/fuentes.md).
RIB_PUNO = 0.90
RIB_CINTURILLA = 0.90


def _ease_rib(patron: CortePattern) -> float:
    """El escote dibujado es media prenda: se mide contra la vuelta entera (D103)."""
    escote = largo_borde(patron, "espalda", "cuello") + largo_borde(patron, "delantera", "cuello")
    entero = 2.0 * escote
    return entero - entero * 0.85


def _ease_puno(patron: CortePattern) -> float:
    boca = largo_borde(patron, "manga", "dobladillo")
    return boca * RIB_PUNO - boca


def _ease_cinturilla(patron: CortePattern) -> float:
    bajo = largo_borde(patron, "espalda", "dobladillo") + largo_borde(patron, "delantera", "dobladillo")
    # El embebido es largo_a - largo_b: el bajo del cuerpo va primero (con
    # `factor=2.0`, porque el dibujo es media prenda) y la banda (mas corta)
    # segunda, asi que el estiramiento suma (D103).
    entero = 2.0 * bajo
    return entero - entero * RIB_CINTURILLA


DECLARACION = (
    DeclaracionCostura("hombro", (Borde("espalda", "hombro"),), (Borde("delantera", "hombro"),)),
    DeclaracionCostura("costado", (Borde("espalda", "costado"),), (Borde("delantera", "costado"),)),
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
    DeclaracionCostura(
        "manga_tubo", (Borde("manga", "lado_manga", 0),), (Borde("manga", "lado_manga", 1),)
    ),
    DeclaracionCostura("cuello_anillo", (Borde("cuello", "rib", 1),), (Borde("cuello", "rib", 3),)),
    DeclaracionCostura(
        "cuello_escote",
        (Borde("espalda", "cuello"), Borde("delantera", "cuello")),
        (Borde("cuello", "rib", 0),),
        ease_cm=_ease_rib,
        factor=2.0,  # los paneles van dibujados a la mitad
    ),
    # El puno se cose a la boca de la manga estirado: mide el 90 % y el resto se
    # reparte cosiendo. La costura verifica largo (con el embebido declarado) y forma.
    DeclaracionCostura(
        "puno_manga",
        (Borde("puno", "costura", 0),),
        (Borde("manga", "dobladillo"),),
        ease_cm=_ease_puno,
    ),
    # El puno se cierra en tubo: sus dos puntas se cosen entre si (copia espejada).
    DeclaracionCostura("puno_anillo", (Borde("puno", "costura", 1),), (Borde("puno", "costura", 3),)),
    # La cinturilla tambien se cierra en anillo por sus dos puntas.
    DeclaracionCostura(
        "cinturilla_anillo", (Borde("cinturilla", "costura", 1),), (Borde("cinturilla", "costura", 3),)
    ),
    # La cinturilla da la vuelta entera sobre el bajo del cuerpo: los dos paneles van
    # cortados al doblez, asi que su bajo sumado ya es la vuelta entera.
    DeclaracionCostura(
        "cinturilla_cuerpo",
        (Borde("espalda", "dobladillo"), Borde("delantera", "dobladillo")),
        (Borde("cinturilla", "costura", 0),),
        ease_cm=_ease_cinturilla,
        factor=2.0,  # los paneles van dibujados a la mitad
    ),
)

# No se cosen: centros al doblez, el borde alto del rib, las dos puntas de cada
# pieza de punto (el puno se cierra en tubo contra su propia copia espejada, igual
# que el tiro del pantalon, y la cinturilla tambien) y el borde libre de la
# cinturilla.
LIBRES = (
    Borde("espalda", "centro_doblado"),
    Borde("delantera", "centro_doblado"),
    Borde("cuello", "rib", 2),
    Borde("puno", "costura", 2),
    Borde("cinturilla", "costura", 2),
)
