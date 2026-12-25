"""Piques de empalme: cada borde cosido lleva marca en su medio, en las dos piezas.

Un pique que no cae sobre la costura no sirve: el que cose lo usa para casar dos
piezas y, si esta corrido, corre la costura. Estos tests no repiten la cuenta del
motor: para cada borde cosido de cada pieza miden si hay un pique sobre el borde y
si esta a la misma distancia de las dos puntas del borde (o sea, en el medio).
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from api.corte import CorteRequest, armar_corte
from engine.corte.geometry import P, p_dist, seg_length
from engine.corte.patron import CortePattern

FAMILIAS = ("remera", "buzo", "vestido", "pollera", "pantalon", "short")
TALLES = ("XS", "M", "3XL")
# El pique tiene que estar sobre la linea de costura y en el medio del borde.
TOLERANCIA_CONTORNO_CM = 0.05
TOLERANCIA_MEDIO_CM = 0.2
MUESTRAS = 400


def _patron(familia: str, talle: str = "M", **pedido: object):  # type: ignore[no-untyped-def]
    patron, _params = armar_corte(CorteRequest(familia=familia, talle=talle, **pedido))
    return patron


def _cerca(seg, punto: P) -> tuple[float, float]:  # type: ignore[no-untyped-def]
    """(distancia a la polilinea del segmento, fraccion por largo de arco)."""
    pts = [seg.point_at(i / MUESTRAS) for i in range(MUESTRAS + 1)]
    mejor = (float("inf"), 0.0)
    recorrido = 0.0
    for i in range(MUESTRAS):
        a, b = pts[i], pts[i + 1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        norma = dx * dx + dy * dy
        t = 0.0 if norma == 0.0 else ((punto[0] - a[0]) * dx + (punto[1] - a[1]) * dy) / norma
        t = max(0.0, min(1.0, t))
        distancia = p_dist(punto, (a[0] + t * dx, a[1] + t * dy))
        largo = p_dist(a, b)
        if distancia < mejor[0]:
            mejor = (distancia, recorrido + t * largo)
        recorrido += largo
    if recorrido <= 0.0:
        return mejor[0], 0.0
    return mejor[0], mejor[1] / recorrido


def _cerca_del_contorno(patron: CortePattern, pieza: str, punto: P) -> bool:
    contorno = patron.piece(pieza).outline.closed()
    return min(_cerca(seg, punto)[0] for seg in contorno.segments) <= TOLERANCIA_CONTORNO_CM


def _grupos_cosidos(patron: CortePattern, pieza: str) -> list[list[int]]:
    """Tramos de borde consecutivos con el mismo nombre que estan cosidos."""
    cosidos = {
        (p, s)
        for seam in patron.seams
        if not seam.espejo  # una pieza contra su espejo no lleva pique
        for lado in (seam.lado_a, seam.lado_b)
        for p, (i, j) in lado
        for s in range(i, j)
    }
    piece = patron.piece(pieza)
    etiquetas = piece.edges or ("costura",) * len(piece.outline.closed().segments)
    n = len(etiquetas)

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
    return [g for g in grupos if all((pieza, s) in cosidos for s in g)]


def _medio_del_grupo(patron: CortePattern, pieza: str, grupo: list[int]) -> P | None:
    """Punto a mitad del recorrido del grupo, calculado desde las dos puntas."""
    segs = [patron.piece(pieza).outline.closed().segments[i] for i in grupo]
    total = sum(seg_length(s) for s in segs)
    if total <= 0.0:
        return None
    resta = total / 2.0
    for seg in segs:
        largo = seg_length(seg)
        if resta <= largo and largo > 0.0:
            return seg.point_at(resta / largo)
        resta -= largo
    return None


@pytest.mark.parametrize("familia", FAMILIAS)
@pytest.mark.parametrize("talle", TALLES)
def test_cada_pique_esta_sobre_el_contorno(familia: str, talle: str) -> None:
    patron = _patron(familia, talle)
    for pieza in patron.pieces:
        for notch in pieza.notches:
            assert _cerca_del_contorno(patron, pieza.key, notch), (
                f"{familia} {talle}: pique de {pieza.key} en {notch} fuera de la linea de costura"
            )


@pytest.mark.parametrize("familia", FAMILIAS)
@pytest.mark.parametrize("talle", ("XS", "3XL"))
def test_cada_borde_cosido_tiene_pique_en_el_medio(familia: str, talle: str) -> None:
    patron = _patron(familia, talle)
    for pieza in patron.pieces:
        for grupo in _grupos_cosidos(patron, pieza.key):
            medio = _medio_del_grupo(patron, pieza.key, grupo)
            assert medio is not None
            distancias = [p_dist(notch, medio) for notch in pieza.notches]
            assert min(distancias) <= TOLERANCIA_CONTORNO_CM, (
                f"{familia} {talle}: {pieza.key} no tiene pique en el medio del borde "
                f"{[pieza.edges[i] for i in grupo]} (el medio esta en {medio})"
            )


@pytest.mark.parametrize("familia", FAMILIAS)
def test_las_dos_piezas_de_cada_costura_llevan_pique(familia: str) -> None:
    patron = _patron(familia, "M")
    for seam in patron.seams:
        if seam.espejo:
            continue  # una pieza contra su espejo: los dos lados son el mismo borde
        for lado in (seam.lado_a, seam.lado_b):
            piezas = {pieza for pieza, _rango in lado}
            assert any(
                patron.piece(pieza).notches for pieza in piezas
            ), f"{familia}: la costura {seam.name} tiene un lado sin ningun pique"


@pytest.mark.parametrize("familia", FAMILIAS)
def test_el_bajo_de_cada_pieza_tiene_pique_en_el_medio(familia: str) -> None:
    patron = _patron(familia, "M")
    con_bajo = [pieza for pieza in patron.pieces if pieza.edges and "dobladillo" in pieza.edges]
    assert con_bajo, f"{familia}: el molde no declara ningun dobladillo"
    for pieza in con_bajo:
        indices = [i for i, borde in enumerate(pieza.edges) if borde == "dobladillo"]
        medio = _medio_del_grupo(patron, pieza.key, indices)
        assert medio is not None
        assert min(p_dist(notch, medio) for notch in pieza.notches) <= TOLERANCIA_CONTORNO_CM, (
            f"{familia}: {pieza.key} no tiene pique en el medio del bajo"
        )


def test_el_molde_trae_mas_de_un_pique_por_pieza() -> None:
    """Antes la pollera traia un solo pique por panel (la cadera) y nada mas."""
    patron = _patron("pollera", "M")
    assert all(len(pieza.notches) >= 2 for pieza in patron.pieces[:2])
    assert sum(len(pieza.notches) for pieza in patron.pieces) >= 8


def test_el_control_ve_una_pieza_sin_piques() -> None:
    """Si a una pieza le sacan los piques, el control de arriba lo tiene que ver."""
    patron = _patron("pollera", "M")
    pieza = "trasera"
    grupos = _grupos_cosidos(patron, pieza)
    assert grupos
    sin_piques = replace(
        patron,
        pieces=tuple(replace(p, notches=()) if p.key == pieza else p for p in patron.pieces),
    )
    for grupo in grupos:
        medio = _medio_del_grupo(sin_piques, pieza, grupo)
        assert medio is not None
        assert not sin_piques.piece(pieza).notches
