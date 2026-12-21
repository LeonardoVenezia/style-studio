"""Costuras del pantalon clasico."""

from __future__ import annotations

from engine.corte.costuras import Borde, DeclaracionCostura, largo_borde
from engine.corte.patron import CortePattern


def _elastica(patron: CortePattern) -> bool:
    return patron.opciones.get("cintura") == "elastica"


def _ease_elastica(patron: CortePattern) -> float:
    """Embebido de la cintura elastica: el cuerpo se frunce sobre la banda."""
    cuerpo = largo_borde(patron, "delantera", "cintura") + largo_borde(patron, "espalda", "cintura")
    banda = patron.piece("cinturilla")
    i = next(k for k, e in enumerate(banda.edges) if e == "costura")
    return 2.0 * cuerpo - banda.outline.sub_outline(i, i + 1).length()


# El centro de la espalda se cose contra su espejo: la hoja lo manda ("despues la
# espalda con su espejo por el centro trasero") y antes el molde lo declaraba
# libre, asi que no lo medía (D099).
CENTROS = (
    DeclaracionCostura(
        "centro_espalda", (Borde("espalda", "centro"),), (Borde("espalda", "centro"),), espejo=True
    ),
)

DECLARACION_RIGIDA = (
    # Entrepierna: la espalda queda ~1 cm mas larga (se embebe al coser).
    DeclaracionCostura(
        "entrepierna", (Borde("delantera", "entrepierna"),), (Borde("espalda", "entrepierna"),)
    ),
    # Costado: la espalda queda mas larga por la cadera trasera. Esa diferencia es de
    # diseno y se embebe al coser, asi que va declarada (0,3 cm) en vez de quedar
    # tapada por la tolerancia (D078).
    DeclaracionCostura(
        "costado",
        (Borde("delantera", "costado"),),
        (Borde("espalda", "costado"),),
        ease_cm=-0.3,
    ),
    # El tiro no se cose contra la otra pieza: cada tiro se une a su propia copia
    # espejada (centro delantero y centro de la espalda). El molde se dibuja a la
    # mitad, asi que la copia es identica y la costura cierra por construccion; lo
    # que agrega la declaracion es que el borde deja de estar sin declarar.
    DeclaracionCostura(
        "tiro_delantero", (Borde("delantera", "tiro"),), (Borde("delantera", "tiro"),), espejo=True
    ),
    DeclaracionCostura(
        "tiro_espalda", (Borde("espalda", "tiro"),), (Borde("espalda", "tiro"),), espejo=True
    ),
    *CENTROS,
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
# Con cintura elastica la banda se cierra en anillo (no hay cruce de cierre) y el
# cuerpo se frunce sobre ella.
DECLARACION_ELASTICA = (
    DeclaracionCostura(
        "entrepierna", (Borde("delantera", "entrepierna"),), (Borde("espalda", "entrepierna"),)
    ),
    DeclaracionCostura(
        "costado",
        (Borde("delantera", "costado"),),
        (Borde("espalda", "costado"),),
        ease_cm=-0.3,
    ),
    DeclaracionCostura(
        "tiro_delantero", (Borde("delantera", "tiro"),), (Borde("delantera", "tiro"),), espejo=True
    ),
    DeclaracionCostura(
        "tiro_espalda", (Borde("espalda", "tiro"),), (Borde("espalda", "tiro"),), espejo=True
    ),
    *CENTROS,
    DeclaracionCostura(
        "cintura_cinturilla",
        (Borde("delantera", "cintura"), Borde("espalda", "cintura")),
        (Borde("cinturilla", "costura", 0),),
        ease_cm=_ease_elastica,
        factor=2.0,
    ),
    DeclaracionCostura(
        "cinturilla_anillo", (Borde("cinturilla", "costura", 1),), (Borde("cinturilla", "costura", 3),)
    ),
)


def declaraciones(patron: CortePattern) -> tuple[DeclaracionCostura, ...]:
    return DECLARACION_ELASTICA if _elastica(patron) else DECLARACION_RIGIDA


def libres(patron: CortePattern) -> tuple[Borde, ...]:
    """Bordes libres del pantalon; con elastico no hay pinzas y la banda cierra."""
    base = tuple(b for b in LIBRES if b.borde in patron.piece(b.pieza).edges)
    if not _elastica(patron):
        return base
    return tuple(b for b in base if not (b.pieza == "cinturilla" and b.ocurrencia in (1, 3)))


LIBRES = (
    Borde("delantera", "pinza"),
    Borde("delantera", "dobladillo"),
    Borde("delantera", "bragueta"),
    Borde("espalda", "pinza"),
    Borde("espalda", "dobladillo"),
    Borde("cinturilla", "costura", 1),
    Borde("cinturilla", "costura", 2),
    Borde("cinturilla", "costura", 3),
)
