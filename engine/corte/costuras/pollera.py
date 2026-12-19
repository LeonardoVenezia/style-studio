"""Costuras de la pollera recta."""

from __future__ import annotations

from engine.corte.costuras import Borde, DeclaracionCostura
from engine.corte.patron import CortePattern

DECLARACION = (
    DeclaracionCostura("costado", (Borde("trasera", "costado"),), (Borde("delantera", "costado"),)),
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

# No se cosen: las patas de las pinzas, los bajos y los centros de cada panel
# (cortados al doblez), el borde alto de la cinturilla (va al doblez) y sus dos
# puntas (el cierre se cruza con boton, no se cose borde contra borde).
# La cintura NO va aca: se cose a la cinturilla y se verifica (D072).
LIBRES = (
    Borde("trasera", "pinza"),
    Borde("trasera", "dobladillo"),
    Borde("trasera", "centro"),
    Borde("delantera", "pinza"),
    Borde("delantera", "dobladillo"),
    Borde("delantera", "centro"),
    Borde("cinturilla", "costura", 1),
    Borde("cinturilla", "costura", 2),
    Borde("cinturilla", "costura", 3),
)


def libres(patron: CortePattern) -> tuple[Borde, ...]:
    """Los bordes libres que esta version del molde tiene.

    Sin pinzas, los paneles no tienen borde `pinza`: se declara solo lo que la
    pieza tiene (un borde mal escrito sigue saltando, porque se pregunta por la
    pieza y no por el nombre pedido).
    """
    return tuple(b for b in LIBRES if b.borde in patron.piece(b.pieza).edges)
