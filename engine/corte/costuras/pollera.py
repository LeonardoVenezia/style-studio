"""Costuras de la pollera recta."""

from __future__ import annotations

from engine.corte.costuras import Borde, DeclaracionCostura, largo_borde
from engine.corte.patron import CortePattern


def _elastica(patron: CortePattern) -> bool:
    return patron.opciones.get("cintura") == "elastica"


def _ease_elastica(patron: CortePattern) -> float:
    """Embebido de la cintura elastica: el cuerpo se frunce sobre la banda.

    La banda (con el elastico adentro) es mas corta que la cintura del cuerpo: la
    diferencia es el fruncido, y va declarada para que la costura verifique largo.
    """
    cuerpo = largo_borde(patron, "trasera", "cintura") + largo_borde(patron, "delantera", "cintura")
    banda = patron.piece("cinturilla")
    i = next(k for k, e in enumerate(banda.edges) if e == "costura")
    return 2.0 * cuerpo - banda.outline.sub_outline(i, i + 1).length()


# Los centros: la pieza se corta de a dos y cada mitad se cose contra su espejo.
# Antes quedaban libres y la hoja de armado mandaba coserlos igual: el molde no
# los medía (D099). En la espalda, el cierre deja abiertos los primeros 18 cm;
# esa abertura es del cierre, no del largo de la costura.
CENTROS = (
    DeclaracionCostura(
        "centro_trasero", (Borde("trasera", "centro"),), (Borde("trasera", "centro"),), espejo=True
    ),
    DeclaracionCostura(
        "centro_delantero",
        (Borde("delantera", "centro"),),
        (Borde("delantera", "centro"),),
        espejo=True,
    ),
)

DECLARACION_RIGIDA = (
    DeclaracionCostura("costado", (Borde("trasera", "costado"),), (Borde("delantera", "costado"),)),
    *CENTROS,
    # La cintura de los dos paneles se cose al lado largo de la cinturilla. Los 3 cm
    # de mas son el cruce del cierre, no un error: van declarados como embebido.
    DeclaracionCostura(
        "cintura_cinturilla",
        (Borde("trasera", "cintura"), Borde("delantera", "cintura")),
        (Borde("cinturilla", "costura", 0),),
        ease_cm=-3.0,  # la cinturilla es 3 cm mas larga: el cruce del cierre
        factor=2.0,  # los paneles van dibujados a la mitad
    ),
)

# Con cintura elastica la banda se cierra en anillo (sus dos puntas se cosen entre
# si) y el cuerpo se frunce sobre ella; no hay cruce de cierre.
DECLARACION_ELASTICA = (
    DeclaracionCostura("costado", (Borde("trasera", "costado"),), (Borde("delantera", "costado"),)),
    *CENTROS,
    DeclaracionCostura(
        "cintura_cinturilla",
        (Borde("trasera", "cintura"), Borde("delantera", "cintura")),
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


# No se cosen: las patas de las pinzas, los bajos, el borde alto de la cinturilla
# (va al doblez) y sus dos puntas (el cierre se cruza con boton, no se cose borde
# contra borde). Los centros si se cosen: van declarados en CENTROS.
# La cintura NO va aca: se cose a la cinturilla y se verifica (D072).
LIBRES = (
    Borde("trasera", "pinza"),
    Borde("trasera", "dobladillo"),
    Borde("delantera", "pinza"),
    Borde("delantera", "dobladillo"),
    Borde("cinturilla", "costura", 1),
    Borde("cinturilla", "costura", 2),
    Borde("cinturilla", "costura", 3),
)


def libres(patron: CortePattern) -> tuple[Borde, ...]:
    """Bordes libres de la pollera; con cintura elastica la banda cierra en anillo."""
    """Los bordes libres que esta version del molde tiene.

    Sin pinzas, los paneles no tienen borde `pinza`: se declara solo lo que la
    pieza tiene (un borde mal escrito sigue saltando, porque se pregunta por la
    pieza y no por el nombre pedido).
    """
    base = tuple(b for b in LIBRES if b.borde in patron.piece(b.pieza).edges)
    if not _elastica(patron):
        return base
    # La banda elastica se cierra en anillo: sus puntas ya no son libres.
    return tuple(b for b in base if not (b.pieza == "cinturilla" and b.ocurrencia in (1, 3)))
