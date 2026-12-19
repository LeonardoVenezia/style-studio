"""Corpus de moldes que el motor de corte genera hoy.

El experimento del verificador abierto necesita molde reales, no de
laboratorio: se generan por el mismo camino que usa la web (`armar_corte`),
con el catalogo de opciones que existe hoy (manga, vuelo, volados, boca de
pierna) y tres talles para ver si el talle mueve los largos de borde lo
suficiente como para cambiar el resultado.

Uso:
    from corpus import patrones
    for caso in patrones():   # Caso(id, patron, error)
        ...
"""

from __future__ import annotations

import pathlib
import sys
from dataclasses import dataclass, replace

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from api.corte import CorteRequest, armar_corte  # noqa: E402
from engine.corte.patron import CortePattern  # noqa: E402

TALLES = ("S", "M", "XL")

# Manga de remera/vestido: 20 cm (corta), 30 (codo), 42 (tres cuartos) y None
# (larga, sale del largo de brazo del talle).
MANGAS = (20.0, 30.0, 42.0, None)
VUELOS = (None, 0.0, 6.0, 14.0, 22.0)
VOLADOS = (2, 3, 4)
BOCAS = (-3.0, 0.0, 8.0)


@dataclass(frozen=True)
class Caso:
    id: str
    patron: CortePattern | None
    error: str | None


def casos() -> list[Caso]:
    pedidos: list[tuple[str, CorteRequest]] = []
    for talle in TALLES:
        for manga in MANGAS:
            pedidos.append(
                (
                    f"remera/{talle}/manga={manga}",
                    CorteRequest(familia="remera", talle=talle, largo_manga=manga),
                )
            )
        for vuelo in VUELOS:
            pedidos.append(
                (
                    f"pollera/{talle}/vuelo={vuelo}",
                    CorteRequest(familia="pollera", talle=talle, vuelo=vuelo),
                )
            )
        for niveles in VOLADOS:
            pedidos.append(
                (
                    f"pollera-volados/{talle}/niveles={niveles}",
                    CorteRequest(familia="pollera", talle=talle, volados=niveles),
                )
            )
        for boca in BOCAS:
            pedidos.append(
                (
                    f"pantalon/{talle}/boca={boca}",
                    CorteRequest(familia="pantalon", talle=talle, boca_extra=boca),
                )
            )
        for manga in (20.0, 42.0, None):
            pedidos.append(
                (
                    f"vestido/{talle}/manga={manga}",
                    CorteRequest(familia="vestido", talle=talle, largo_manga=manga),
                )
            )
    salida: list[Caso] = []
    for cid, req in pedidos:
        try:
            patron, _ = armar_corte(req)
        except Exception as exc:  # el motor rechaza combinaciones que no cierran
            salida.append(Caso(cid, None, f"{type(exc).__name__}: {exc}"))
            continue
        salida.append(Caso(cid, patron, None))
    return salida


def ciego(patron: CortePattern) -> CortePattern:
    """El molde tal como lo ve el que tiene que recuperar el mapa.

    Sin costuras declaradas, sin objetivos y sin las etiquetas de borde
    (`edges`), que son parte del mapa: dicen "cintura", "sisa", "copa"...
    Queda solo la geometria: piezas, contornos, pinzas, piques e hilo.
    """
    piezas = tuple(replace(p, edges=()) for p in patron.pieces)
    return replace(patron, pieces=piezas, seams=(), objetivos=())
