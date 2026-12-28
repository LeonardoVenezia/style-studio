"""Declaracion de costuras por prenda, separada del trazado.

El trazado (`remera.py`, `pollera.py`, ...) dice como se dibuja cada pieza. Este
paquete dice, aparte, que borde de que pieza se cose con que otro borde. Es el
contrato que consumen el verificador, el mapa de costuras y el carril de
simulacion: nombres de pieza y de borde, no numeros de segmento escritos a mano.

Una costura se declara con `Borde` (por nombre de borde, opcionalmente por cual
ocurrencia del borde) y, cuando hace falta un tramo exacto, con `Tramo` (indices).
`resolver` convierte la declaracion en `SeamPair` con los rangos ya resueltos, asi
el verificador sigue trabajando con largos y nada mas.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from engine.corte.geometry import p_dist
from engine.corte.patron import CortePattern, Piece, SeamPair


@dataclass(frozen=True)
class Borde:
    """Todos los segmentos (o solo algunas ocurrencias) de un borde de una pieza."""

    pieza: str
    borde: str
    ocurrencia: int | tuple[int, ...] | None = None


@dataclass(frozen=True)
class Tramo:
    """Rango de segmentos por indice, para lo que no se puede nombrar por borde."""

    pieza: str
    desde: int
    hasta: int


Lado = tuple[Borde | Tramo, ...]


@dataclass(frozen=True)
class DeclaracionCostura:
    """Una costura declarada: dos lados que se cosen y el embebido permitido.

    `ease_cm` puede ser un numero o una funcion del patron ya trazado, para los
    casos en que la diferencia de largo sale de la geometria (costados, rib).
    """

    nombre: str
    lado_a: Lado
    lado_b: Lado
    ease_cm: float | Callable[[CortePattern], float] = 0.0
    # 2 si el lado A esta dibujado como media prenda (los paneles de la pollera se
    # trazan a la mitad y la cinturilla da la vuelta entera).
    factor: float = 1.0
    # Motivo por el que esta costura no compara direccion de cuerdas (o None). Solo
    # para costuras entre piezas dibujadas en marcos distintos: el largo y la forma
    # se comparan igual, la direccion no (D074).
    sin_direccion: str | None = None
    # La costura une una pieza con su propio espejo (el centro de una pieza que se
    # corta de a dos): los dos lados se declaran con el mismo borde.
    espejo: bool = False


def largo_borde(patron: CortePattern, pieza: str, borde: str) -> float:
    """Largo total de un borde de una pieza (todos sus segmentos)."""
    p = patron.piece(pieza)
    total = 0.0
    for i, etiqueta in enumerate(p.edges):
        if etiqueta == borde:
            total += p.outline.sub_outline(i, i + 1).length()
    return total


# Holgura de copa: la copa va MAS LARGA que la sisa, y esa diferencia es la que se
# reparte al coser. En tejido de punto son 2 cm en total (1 por lado), que es lo que
# entra sin fruncir; en tejido plano serian 3 a 4. Sin esta holgura la copa mide
# exactamente la sisa y la manga no cubre la sisa sin estirar (D115).
HOLGURA_COPA = 2.0


def rangos_borde(pieza: Piece, borde: str) -> tuple[tuple[str, tuple[int, int]], ...]:
    """Rangos de segmentos contiguos de un borde de la pieza (por nombre)."""
    indices = [i for i, etiqueta in enumerate(pieza.edges) if etiqueta == borde]
    return _rangos(pieza.key, indices) if indices else ()


def ancho_pinza(patron: CortePattern, pieza: str, indice: int = 0) -> float:
    """Boca de una pinza de la pieza (cm); 0 si no tiene."""
    darts = patron.piece(pieza).darts
    if indice >= len(darts):
        return 0.0
    return p_dist(darts[indice].p1, darts[indice].p2)


def _rangos(pieza: str, bordes: Sequence[int]) -> tuple[tuple[str, tuple[int, int]], ...]:
    """Indices de segmento -> rangos contiguos, en orden."""
    if not bordes:
        raise ValueError(f"pieza {pieza}: el borde declarado no tiene segmentos")
    out: list[tuple[str, tuple[int, int]]] = []
    inicio = bordes[0]
    previo = bordes[0]
    for i in bordes[1:]:
        if i == previo + 1:
            previo = i
            continue
        out.append((pieza, (inicio, previo + 1)))
        inicio = i
        previo = i
    out.append((pieza, (inicio, previo + 1)))
    return tuple(out)


def _lado(patron: CortePattern, lado: Lado) -> tuple[tuple[str, tuple[int, int]], ...]:
    out: list[tuple[str, tuple[int, int]]] = []
    for parte in lado:
        if isinstance(parte, Tramo):
            out.append((parte.pieza, (parte.desde, parte.hasta)))
            continue
        pieza = patron.piece(parte.pieza)
        indices = [i for i, etiqueta in enumerate(pieza.edges) if etiqueta == parte.borde]
        if parte.ocurrencia is not None:
            pedidas = (
                (parte.ocurrencia,) if isinstance(parte.ocurrencia, int) else parte.ocurrencia
            )
            indices = [indices[k] for k in pedidas if k < len(indices)]
        out.extend(_rangos(parte.pieza, indices))
    return tuple(out)


def resolver_libres(
    declaraciones: Sequence[Borde | Tramo], patron: CortePattern
) -> tuple[tuple[str, tuple[int, int]], ...]:
    """Bordes que no se cosen: dobladillo, centro al doblez, cintura abierta...

    Es la otra mitad de la declaracion de una prenda. Sin ella, una costura que
    falta no se nota: el verificador solo controla lo que esta declarado, y
    "menos costuras" son menos controles. Con la lista de libres, el control de
    cobertura puede exigir que cada borde este cosido o declarado libre.
    """
    return _lado(patron, tuple(declaraciones))


def resolver(
    declaraciones: Sequence[DeclaracionCostura], patron: CortePattern
) -> tuple[SeamPair, ...]:
    """Declaraciones -> `SeamPair` con los rangos de segmentos ya resueltos."""
    out: list[SeamPair] = []
    for d in declaraciones:
        ease = d.ease_cm(patron) if callable(d.ease_cm) else d.ease_cm
        out.append(
            SeamPair(
                d.nombre,
                _lado(patron, d.lado_a),
                _lado(patron, d.lado_b),
                ease_cm=ease,
                factor=d.factor,
                sin_direccion=d.sin_direccion,
                espejo=d.espejo,
            )
        )
    return tuple(out)


__all__ = [
    "Borde",
    "DeclaracionCostura",
    "Lado",
    "Tramo",
    "ancho_pinza",
    "largo_borde",
    "rangos_borde",
    "resolver",
    "resolver_libres",
]
