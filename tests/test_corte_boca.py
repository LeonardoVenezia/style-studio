"""La boca de la pierna pedida se acerca al maximo que el trazado cierra.

El pantalon y el short se trazan con la boca de la formula; lejos de ahi las
costuras de la espalda se despegan de las de la delantera (entrepierna y
costado) y el verificador rechaza el molde. Antes eso salia como error con
mensaje interno; ahora se acerca de a 1 cm y se avisa, como ya se hacia con la
holgura de cadera.
"""

from __future__ import annotations

import re

import pytest

from api.corte import CorteRequest, armar_corte
from engine.corte.medidas import MedidasCuerpo, boca_pierna_desde_cintura
from engine.corte.short import boca_short
from engine.corte.verificar import verificar

AJUSTE = re.compile(r"boca de la pierna (\d+(?:\.\d+)?) a (\d+(?:\.\d+)?) \(cm\)")


def _aviso_boca(patron) -> str | None:  # type: ignore[no-untyped-def]
    for aviso in patron.warnings:
        if AJUSTE.search(aviso):
            return aviso
    return None


@pytest.mark.parametrize("boca", (40.0, 48.0, 56.0, 60.0))
def test_el_pantalon_ancho_se_acerca_y_sale_cortable(boca: float) -> None:
    patron, params = armar_corte(CorteRequest(familia="pantalon", talle="M", boca_cm=boca))
    aviso = _aviso_boca(patron)
    assert aviso is not None, "tenia que avisar que acerco la boca"
    m = AJUSTE.search(aviso)
    assert m is not None
    pedida, aplicada = float(m.group(1)), float(m.group(2))
    assert pedida == boca
    # Se acerca al maximo que cierra, no a la formula: queda entre la formula y lo pedido.
    formula = boca_pierna_desde_cintura(MedidasCuerpo.desde_talle("M").cintura)
    assert formula <= aplicada < boca
    assert aplicada >= 30.0, "el maximo viable del talle M no puede bajar de 30 cm"
    assert verificar(patron, params=params).ok


def test_la_boca_que_cierra_no_se_toca_ni_avisa() -> None:
    patron, params = armar_corte(CorteRequest(familia="pantalon", talle="M", boca_cm=30.0))
    assert _aviso_boca(patron) is None
    assert verificar(patron, params=params).ok


def test_el_short_estrecho_tambien_se_acerca() -> None:
    patron, params = armar_corte(CorteRequest(familia="short", talle="M", boca_cm=12.0))
    aviso = _aviso_boca(patron)
    assert aviso is not None
    m = AJUSTE.search(aviso)
    assert m is not None
    aplicada = float(m.group(2))
    assert aplicada > 12.0
    assert aplicada <= boca_short(MedidasCuerpo.desde_talle("M")) + 1.0
    assert verificar(patron, params=params).ok


def test_el_pantalon_con_la_boca_de_la_formula_no_cambia() -> None:
    """Sin boca pedida el molde es el de siempre: el ajuste no toca el caso comun."""
    patron, params = armar_corte(CorteRequest(familia="pantalon", talle="M"))
    assert patron.warnings == ()
    assert verificar(patron, params=params).ok
