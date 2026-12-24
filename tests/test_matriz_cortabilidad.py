"""La matriz de cortabilidad: los 90 moldes que el producto sabe armar.

Cada caso se arma por la misma puerta que usa el chat (`CorteRequest` +
`armar_corte`) y tiene que salir cortable: piezas completas y una sola vez en el
plano A4 y en la hoja del plotter, cantidades declaradas iguales en la hoja de
armado y en el `.ffbrc`, bandas al perimetro entero y medidas objetivo cerrando
contra el cuerpo.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from api.corte import CorteRequest, armar_corte
from engine.corte.matriz import (
    casos,
    casos_base,
    casos_medidas_propias,
    casos_variantes,
    medir,
    paneles_ffbrc,
    revisar,
)
from engine.corte.objetivos import medir_objetivo
from engine.corte.pdf import armar_plano
from engine.corte.plotter import armar_hoja
from scripts.ffbrc import construir

CASOS = casos()


def test_la_matriz_tiene_las_combinaciones_que_dice() -> None:
    assert len(casos_base()) == 42  # 6 familias x 7 talles
    assert len(casos_variantes()) >= 40
    assert len(casos_medidas_propias()) == 4
    assert len(CASOS) == len(casos_base()) + len(casos_variantes()) + len(casos_medidas_propias())
    etiquetas = [caso.etiqueta for caso in CASOS]
    assert len(set(etiquetas)) == len(etiquetas), "hay etiquetas repetidas"


@pytest.mark.parametrize("caso", CASOS, ids=[caso.etiqueta for caso in CASOS])
def test_cada_molde_de_la_matriz_es_cortable(caso) -> None:  # type: ignore[no-untyped-def]
    patron, params = armar_corte(CorteRequest(**caso.pedido))
    assert revisar(caso, patron, params) == []


@pytest.mark.parametrize("caso", CASOS, ids=[caso.etiqueta for caso in CASOS])
def test_los_paneles_del_ffbrc_son_los_que_corresponden(caso) -> None:  # type: ignore[no-untyped-def]
    patron, _params = armar_corte(CorteRequest(**caso.pedido))
    garment = construir(patron)
    assert len(garment["panels"]) == paneles_ffbrc(patron)
    # Cada costura declarada tiene que llegar al archivo, aunque sea partida en tramos.
    assert len(garment["seams"]) >= len(patron.seams)
    # Cada panel es una pieza cortable: el nombre sale de la pieza.
    assert all(panel["outline"] for panel in garment["panels"])


def test_el_control_de_piezas_no_es_decorativo(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """Si el plano pierde una pieza, la matriz lo tiene que ver."""
    patron, params = armar_corte(CorteRequest(familia="remera", talle="M"))
    plano = armar_plano(patron, params)
    recortado = replace(plano, piezas=plano.piezas[:-1])
    monkeypatch.setattr("engine.corte.matriz.armar_plano", lambda *a, **k: recortado)
    fallas = revisar(casos_base()[0], patron, params)
    assert any("plano A4" in falla for falla in fallas)


def test_el_control_de_la_hoja_del_plotter_no_es_decorativo(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """Si el plotter dice que entra con una hoja mas ancha que el rollo, se ve."""
    patron, params = armar_corte(CorteRequest(familia="remera", talle="M"))
    hoja = armar_hoja(patron, params)
    ancha = replace(hoja, ancho_cm=hoja.ancho_cm + 10.0)
    monkeypatch.setattr("engine.corte.matriz.armar_hoja", lambda *a, **k: ancha)
    fallas = revisar(casos_base()[0], patron, params)
    assert any("plotter" in falla for falla in fallas)


def test_la_medida_objetivo_se_mide_contra_el_cuerpo() -> None:
    patron, _params = armar_corte(CorteRequest(familia="remera", talle="M"))
    (obj,) = patron.objetivos
    assert obj.name == "busto"
    assert abs(medir_objetivo(patron, obj) - obj.objetivo_cm) <= obj.tolerancia_cm
    # El objetivo sale del cuerpo: busto del talle M mas la holgura pedida.
    assert obj.objetivo_cm > 94.0


def test_la_fila_de_la_matriz_trae_los_numeros() -> None:
    caso = casos_base()[0]
    patron, params = armar_corte(CorteRequest(**caso.pedido))
    fila = medir(caso, patron, params)
    assert fila.piezas == len(patron.pieces)
    assert fila.paginas_a4 >= 1
    assert fila.plotter_ancho_cm > 0.0
    assert fila.paneles_ffbrc >= fila.piezas // 2
    assert fila.desvio_max_cm <= 0.5
