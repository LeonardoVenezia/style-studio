"""Piezas que se marcan en la tela sin imprimir (rectangulos)."""

from __future__ import annotations

import pytest

from engine.corte import MedidasCuerpo, draft_pollera, draft_remera, draft_vestido, verificar
from engine.corte.armado import NOMBRE_PIEZA, instrucciones, lineas_hoja
from engine.corte.marcado import lineas_marcado, piezas_marcables
from engine.corte.medidas import ParametrosCorte
from engine.corte.volados import draft_pollera_volados


def test_volados_y_cinturilla_se_marcan_sin_imprimir() -> None:
    m = MedidasCuerpo.desde_talle("M")
    pat = draft_pollera_volados(m, "M", niveles=3)
    marcables = piezas_marcables(pat, ParametrosCorte(), NOMBRE_PIEZA)
    assert [p.key for p in marcables] == ["volado_1", "volado_2", "volado_3", "cinturilla"]
    for pieza in marcables:
        # La medida de corte incluye los margenes: siempre mayor que la de costura.
        assert pieza.ancho_corte > pieza.ancho_costura
        assert pieza.alto_corte > pieza.alto_costura


def test_la_medida_de_corte_lleva_los_margenes_por_borde() -> None:
    m = MedidasCuerpo.desde_talle("M")
    pat = draft_pollera_volados(m, "M", niveles=2)
    cinturilla = next(
        p for p in piezas_marcables(pat, ParametrosCorte()) if p.key == "cinturilla"
    )
    # La cinturilla es toda "costura": 1,5 cm por lado.
    assert cinturilla.ancho_corte == pytest.approx(cinturilla.ancho_costura + 3.0, abs=0.05)
    assert cinturilla.alto_corte == pytest.approx(cinturilla.alto_costura + 3.0, abs=0.05)


def test_las_piezas_con_curvas_no_se_marcan() -> None:
    m = MedidasCuerpo.desde_talle("M")
    for pat in (draft_remera(m, "M"), draft_pollera(m, "M"), draft_vestido(m, "M")):
        assert verificar(pat).ok
        marcables = {p.key for p in piezas_marcables(pat, ParametrosCorte())}
        # Ni el cuerpo de la remera ni las faldas ni las mangas son rectangulos.
        assert "espalda" not in marcables
        assert "falda_trasera" not in marcables
        assert "manga" not in marcables


def test_el_rib_es_un_rectangulo() -> None:
    m = MedidasCuerpo.desde_talle("M")
    for pat in (draft_remera(m, "M"), draft_vestido(m, "M")):
        marcables = piezas_marcables(pat, ParametrosCorte(), NOMBRE_PIEZA)
        assert [p.key for p in marcables] == ["cuello"]
        assert marcables[0].nombre == NOMBRE_PIEZA["cuello"]


def test_la_hoja_de_instrucciones_tiene_la_seccion() -> None:
    m = MedidasCuerpo.desde_talle("M")
    ins = instrucciones(draft_pollera_volados(m, "M", niveles=3))
    assert ins.marcado
    assert "rectángulo de" in ins.marcado[1]
    texto = "\n".join(lineas_hoja(ins))
    assert "PARA MARCAR EN LA TELA" in texto.upper()


def test_sin_piezas_rectangulares_no_hay_lineas() -> None:
    assert lineas_marcado(()) == ()
