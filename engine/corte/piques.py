"""Piques de empalme: donde se casan las dos piezas de una costura.

Un molde sin piques se cose adivinando. El que corta y cose no tiene donde casar
las dos piezas, la costura se corre y la prenda sale torcida; en una ficha
tecnica, el pique es lo que dice "estos dos puntos van juntos".

La regla es una sola: **cada borde cosido de cada pieza lleva un pique en su
medio**. Como el borde de una pieza y el de su companera se cosen enteros, los
dos medios se encuentran al coser y la costura se reparte pareja. Vale para el
hombro, la sisa (el borde de la sisa en el cuerpo y el de la copa en la manga),
la cintura, el costado, la entrepierna y la banda.

Ademas, cada pieza con dobladillo lleva un pique en el medio del bajo: es la
marca que hace que el ruedo se doble parejo y que el delantero y la espalda se
encuentren donde corresponde.

Las costuras de una pieza contra su espejo (el centro de una pieza que se corta
de a dos) no llevan pique: los dos lados son el mismo borde y las dos marcas
caerian en el mismo punto.

Los piques que ya trae el molde (la cadera de la pollera, la rodilla del
pantalon) se conservan: son puntos de la costura que el trazado ya eligio. Los
que se agregan no repiten uno que ya este a menos de 0.3 cm.
"""

from __future__ import annotations

from dataclasses import replace

from engine.corte.geometry import P, Segment, p_dist, seg_length
from engine.corte.patron import CortePattern, Piece

# Dos piques a menos de esto son el mismo punto.
TOLERANCIA_DUPLICADO_CM = 0.3
BORDE_BAJO = "dobladillo"


def piques_de_bordes(patron: CortePattern) -> dict[str, list[P]]:
    """Un pique en el medio de cada borde cosido de cada pieza."""
    cosidos = {
        (pieza, s)
        for seam in patron.seams
        for lado in (seam.lado_a, seam.lado_b)
        for pieza, (i, j) in lado
        for s in range(i, j)
    }
    out: dict[str, list[P]] = {}
    for pieza in patron.pieces:
        segmentos = pieza.outline.closed().segments
        etiquetas = pieza.edges or ("costura",) * len(segmentos)
        for grupo in _grupos(pieza.key, etiquetas, cosidos):
            if not all((pieza.key, s) in cosidos for s in grupo):
                continue
            punto = _medio(segmentos, grupo)
            if punto is not None:
                out.setdefault(pieza.key, []).append(punto)
    return out


def piques_de_bajo(patron: CortePattern) -> dict[str, list[P]]:
    """Medio del dobladillo de cada pieza que lo tiene."""
    out: dict[str, list[P]] = {}
    for pieza in patron.pieces:
        segmentos = pieza.outline.closed().segments
        etiquetas = pieza.edges or ("costura",) * len(segmentos)
        indices = [i for i, borde in enumerate(etiquetas) if borde == BORDE_BAJO]
        if not indices:
            continue
        punto = _medio(segmentos, indices)
        if punto is not None:
            out.setdefault(pieza.key, []).append(punto)
    return out


def piques_de_costuras(patron: CortePattern) -> dict[str, list[P]]:
    """Un pique en el medio de cada lado declarado de cada costura.

    La regla de arriba agrupa por borde, y un borde puede estar cosido en parte: el
    lado largo de una banda (que se cose a la cintura) y su punta de 8 cm (que se
    cose al otro extremo de la misma banda) son el mismo borde con dos costuras
    distintas, y el medio del grupo cae donde no va. Aca se recorre la declaracion:
    cada tramo que una costura cose lleva su pique en el medio, asi ninguna costura
    queda con marca de un solo lado.
    """
    out: dict[str, list[P]] = {}
    for seam in patron.seams:
        for lado in (seam.lado_a, seam.lado_b):
            for pieza, (i, j) in lado:
                segmentos = patron.piece(pieza).outline.closed().segments
                indices = [s for s in range(i, min(j, len(segmentos)))]
                if not indices:
                    continue
                punto = _medio(segmentos, indices)
                if punto is not None:
                    out.setdefault(pieza, []).append(punto)
    return out


def piques_con_id(patron: CortePattern) -> dict[str, list[tuple[P, int]]]:
    """Los piques de cada pieza con un id que empareja los dos lados de la costura.

    El id es el mismo en el pique del lado A y en el del lado B de una costura, que es
    lo que necesita el motor de 3D para casarlos. Los piques que no salen de una costura
    (la cadera, la rodilla, el medio del bajo) llevan un id propio a partir de 1000.
    """
    out: dict[str, list[tuple[P, int]]] = {}
    siguiente = 1
    for seam in patron.seams:
        lados = (seam.lado_a,) if seam.espejo else (seam.lado_a, seam.lado_b)
        # Un id por posicion dentro del lado: la primera marca de A con la primera de B.
        marcas: list[list[tuple[str, P]]] = []
        for lado in lados:
            propias: list[tuple[str, P]] = []
            for pieza, (i, j) in lado:
                segmentos = patron.piece(pieza).outline.closed().segments
                indices = [s for s in range(i, min(j, len(segmentos)))]
                if not indices:
                    continue
                punto = _medio(segmentos, indices)
                if punto is not None:
                    propias.append((pieza, punto))
            marcas.append(propias)
        for posicion in range(max((len(m) for m in marcas), default=0)):
            ident = siguiente
            siguiente += 1
            for propias in marcas:
                if posicion < len(propias):
                    pieza, punto = propias[posicion]
                    out.setdefault(pieza, []).append((punto, ident))
    # Los piques que no vienen de una costura (la cadera, la rodilla, el medio del bajo)
    # llevan id en otra centena: los de abajo de 1000 emparejan los dos lados de una
    # costura, los de 1000 para arriba marcan un punto suelto.
    suelto = 1000
    for clave, puntos in piques_de_bajo(patron).items():
        for punto in puntos:
            out.setdefault(clave, []).append((punto, suelto))
            suelto += 1
    # Los piques que ya traia el molde y no salen de una costura (la cadera, la rodilla,
    # el medio de un borde) llevan id propio: ninguno queda sin id.
    for pza in patron.pieces:
        cubiertos = [punto for punto, _ in out.get(pza.key, [])]
        for notch in pza.notches:
            if all(p_dist(notch, otro) > TOLERANCIA_DUPLICADO_CM for otro in cubiertos):
                out.setdefault(pza.key, []).append((notch, suelto))
                cubiertos.append(notch)
                suelto += 1
    return out


def con_piques(patron: CortePattern) -> CortePattern:
    """El molde con los piques de empalme agregados a cada pieza."""
    nuevos = piques_de_bordes(patron)
    for origen in (piques_de_costuras(patron), piques_de_bajo(patron)):
        for clave, puntos in origen.items():
            nuevos.setdefault(clave, []).extend(puntos)
    piezas: list[Piece] = []
    for pieza in patron.pieces:
        agregados: list[P] = []
        for punto in nuevos.get(pieza.key, []):
            if all(
                p_dist(punto, otro) > TOLERANCIA_DUPLICADO_CM
                for otro in (*pieza.notches, *agregados)
            ):
                agregados.append(punto)
        piezas.append(
            replace(pieza, notches=(*pieza.notches, *agregados)) if agregados else pieza
        )
    return replace(patron, pieces=tuple(piezas))


def _grupos(
    pieza: str, etiquetas: tuple[str, ...], cosidos: set[tuple[str, int]]
) -> list[list[int]]:
    """Grupos de segmentos consecutivos con el mismo borde y el mismo estado.

    El estado (cosido o libre) separa: los cuatro bordes de una banda se llaman
    todos "costura", pero uno se cose y tres no. El contorno es cerrado: si el
    ultimo y el primero comparten clave, es el mismo tramo.
    """
    n = len(etiquetas)
    if n == 0:
        return []

    def clave(i: int) -> tuple[str, bool]:
        return etiquetas[i], (pieza, i) in cosidos

    inicio = next((i for i in range(n) if clave(i) != clave(i - 1)), 0)
    grupos: list[list[int]] = []
    actual: list[int] = [inicio]
    for paso in range(1, n):
        i = (inicio + paso) % n
        if clave(i) == clave(actual[-1]):
            actual.append(i)
        else:
            grupos.append(actual)
            actual = [i]
    grupos.append(actual)
    return grupos


def _medio(segmentos: tuple[Segment, ...], indices: list[int]) -> P | None:
    """Punto a mitad del recorrido de esos segmentos."""
    largos = [seg_length(segmentos[i]) for i in indices]
    total = sum(largos)
    if total <= 0.0:
        return None
    resta = total / 2.0
    for i, largo in zip(indices, largos, strict=True):
        if resta <= largo + 1e-9 and largo > 0.0:
            return segmentos[i].point_at(max(0.0, min(1.0, resta / largo)))
        resta -= largo
    return None
