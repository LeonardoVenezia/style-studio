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
    # El tiro no se cose contra la otra pieza: cada tiro se une a su propia copia
    # espejada (centro delantero y centro de la espalda). El molde se dibuja a la
    # mitad, asi que la copia es identica y la costura cierra por construccion; lo
    # que agrega la declaracion es que el borde deja de estar sin declarar.
    DeclaracionCostura(
        "tiro_delantero", (Borde("delantera", "tiro"),), (Borde("delantera", "tiro"),)
    ),
    DeclaracionCostura("tiro_espalda", (Borde("espalda", "tiro"),), (Borde("espalda", "tiro"),)),
    # La cintura de los dos paneles se cose al lado largo de la cinturilla; los 3 cm
    # de mas son el cruce del cierre (embebido declarado, como en la pollera).
    DeclaracionCostura(
        "cintura_cinturilla",
        (Borde("delantera", "cintura"), Borde("espalda", "cintura")),
        (Borde("cinturilla", "costura", 0),),
        ease_cm=-3.0,
        factor=2.0,
    ),
)

# No se cosen: las patas de las pinzas, los bajos, la bragueta (el cierre se
# cruza, no se cose borde contra borde), el centro de la espalda (al doblez), el
# borde alto de la cinturilla (va al doblez) y sus dos puntas.
#
# El `tiro` tampoco va aca y tampoco se cose contra la otra pieza: cada tiro se
# cose a su propia copia espejada (centro delantero y centro de la espalda), que
# es lo que declara `tiro_espejo` mas abajo (D072).
LIBRES = (
    Borde("delantera", "pinza"),
    Borde("delantera", "dobladillo"),
    Borde("delantera", "bragueta"),
    Borde("espalda", "pinza"),
    Borde("espalda", "dobladillo"),
    Borde("espalda", "centro"),
    Borde("cinturilla", "costura", 1),
    Borde("cinturilla", "costura", 2),
    Borde("cinturilla", "costura", 3),
)
