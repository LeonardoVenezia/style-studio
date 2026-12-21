"""Los centros se declaran como costura contra el espejo y la geometria no cambia."""

from __future__ import annotations

import pytest

from api.corte import armar_corte, pedido_desde_diseno
from engine.corte import Brief, disenar, verificar
from engine.corte.verificar import _tramo_length

ESPERADOS = {
    "pollera": {"centro_trasero", "centro_delantero"},
    "pantalon": {"centro_espalda"},
    "short": {"centro_espalda", "centro_delantera"},
    "vestido": {"centro_falda_trasera", "centro_falda_delantera"},
}


@pytest.mark.parametrize("familia", sorted(ESPERADOS))
def test_el_centro_es_una_costura_contra_su_espejo(familia: str) -> None:
    d = disenar(Brief(prenda=familia, talle="M"))
    patron, _ = armar_corte(pedido_desde_diseno(d))
    centros = {s.name: s for s in patron.seams if s.name.startswith("centro_")}
    assert set(centros) == ESPERADOS[familia]
    for seam in centros.values():
        assert seam.espejo is True
        # los dos lados son el mismo borde: la pieza contra su espejo
        assert seam.lado_a == seam.lado_b
        assert seam.ease_cm == 0.0
        assert seam.factor == 1.0
        largo = sum(_tramo_length(patron, k, r) for k, r in seam.lado_a)
        assert largo > 0.0


@pytest.mark.parametrize("familia", sorted(ESPERADOS))
def test_el_centro_ya_no_se_declara_libre(familia: str) -> None:
    """Un borde no puede estar cosido y libre a la vez: el verificador lo rechaza."""
    d = disenar(Brief(prenda=familia, talle="M"))
    patron, _ = armar_corte(pedido_desde_diseno(d))
    cosidos = {tramo for s in patron.seams for tramo in (*s.lado_a, *s.lado_b)}
    for tramo in patron.libres:
        assert tramo not in cosidos, f"{familia}: {tramo} esta libre y cosido"
    assert verificar(patron).ok, familia


def test_la_pollera_s_declara_los_dos_centros_de_sesenta() -> None:
    d = disenar(Brief(prenda="pollera", talle="S"))
    patron, _ = armar_corte(pedido_desde_diseno(d))
    largos = {
        s.name: round(sum(_tramo_length(patron, k, r) for k, r in s.lado_a), 2)
        for s in patron.seams
        if s.name.startswith("centro_")
    }
    assert largos == {"centro_trasero": 60.0, "centro_delantero": 60.0}
