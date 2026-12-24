"""La boca de la pierna: la pedida se respeta, y el tope queda de red.

Desde D108 el pantalon y el short abren la rodilla de la espalda hasta que las dos
costuras cierran, asi que la boca pedida se respeta de 10 a 60 cm en los siete talles.
El acercamiento al maximo viable queda como ultimo recurso, para el caso en que
ninguna rodilla cierre: este test lo fuerza y comprueba que avisa y no rompe.
"""

from __future__ import annotations

import re

import pytest

import api.corte
from api.corte import CorteRequest, armar_corte
from engine.corte.medidas import MedidasCuerpo, boca_pierna_desde_cintura
from engine.corte.verificar import verificar

AJUSTE = re.compile(r"boca de la pierna (\d+(?:\.\d+)?) a (\d+(?:\.\d+)?) \(cm\)")


def _aviso_boca(patron) -> str | None:  # type: ignore[no-untyped-def]
    for aviso in patron.warnings:
        if AJUSTE.search(aviso):
            return aviso
    return None


def test_la_boca_pedida_se_respeta_sin_avisar() -> None:
    """De 10 a 60 cm el molde se abre solo: no se acerca la boca de nadie."""
    for boca in (10.0, 30.0, 45.0, 60.0):
        patron, params = armar_corte(CorteRequest(familia="pantalon", talle="M", boca_cm=boca))
        assert _aviso_boca(patron) is None
        assert verificar(patron, params=params).ok


def test_sin_rodilla_que_cierre_la_boca_se_acerca_y_avisa(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """Red de seguridad: si el trazado no llega, se acerca la boca y se dice."""
    monkeypatch.setattr(api.corte, "RODILLAS_ESPALDA_CM", (1.0,))
    patron, params = armar_corte(CorteRequest(familia="pantalon", talle="M", boca_cm=48.0))
    aviso = _aviso_boca(patron)
    assert aviso is not None, "tenia que avisar que acerco la boca"
    m = AJUSTE.search(aviso)
    assert m is not None
    pedida, aplicada = float(m.group(1)), float(m.group(2))
    assert pedida == 48.0
    formula = boca_pierna_desde_cintura(MedidasCuerpo.desde_talle("M").cintura)
    assert formula <= aplicada < pedida
    assert verificar(patron, params=params).ok


def test_el_short_estrecho_sin_rodilla_tambien_se_acerca(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(api.corte, "RODILLAS_ESPALDA_CM", (1.0,))
    patron, params = armar_corte(CorteRequest(familia="short", talle="M", boca_cm=12.0))
    assert _aviso_boca(patron) is not None
    assert verificar(patron, params=params).ok


def test_el_pantalon_sin_boca_pedida_no_cambia() -> None:
    patron, params = armar_corte(CorteRequest(familia="pantalon", talle="M"))
    assert patron.warnings == ()
    assert verificar(patron, params=params).ok


@pytest.mark.parametrize("talle", ("XS", "3XL"))
def test_la_boca_ancha_tambien_en_los_extremos(talle: str) -> None:
    patron, params = armar_corte(CorteRequest(familia="pantalon", talle=talle, boca_cm=60.0))
    assert _aviso_boca(patron) is None
    assert verificar(patron, params=params).ok
