"""El plotter: una hoja, escala 1:1, tamano sacado del contenido.

El A4 no cambia; esto es la otra salida del mismo molde. Lo que se fija aca:
- la hoja entra en el rollo de 610 mm si se puede, y solo si no entra se usa el de
  914; si no entra en ninguno se informa el ancho necesario y no se escala nada;
- una pieza se gira solo si asi queda mas angosta;
- ninguna pieza se parte: cada una cae entera adentro de la hoja;
- la pagina del PDF mide exactamente la hoja.
"""

from __future__ import annotations

import pytest

from engine.corte.medidas import MedidasCuerpo, ParametrosCorte
from engine.corte.pantalon import draft_pantalon
from engine.corte.plotter import ROLLOS_CM, armar_hoja, plotter_pdf
from engine.corte.pollera import draft_pollera
from engine.corte.remera import draft_remera
from engine.corte.vestido import draft_vestido

TALLES = ("XS", "M", "3XL")


@pytest.mark.parametrize("talle", TALLES)
def test_la_remera_entra_en_el_rollo_de_61(talle: str) -> None:
    hoja = armar_hoja(draft_remera(MedidasCuerpo.desde_talle(talle), talle), ParametrosCorte())
    assert hoja.entra
    assert hoja.rollo_cm == ROLLOS_CM[0]  # el mas chico y barato primero
    assert hoja.ancho_cm <= hoja.rollo_cm
    assert hoja.alto_cm > hoja.ancho_cm  # una prenda es mas larga que ancha


@pytest.mark.parametrize("talle", TALLES)
@pytest.mark.parametrize(
    "draft",
    [draft_remera, draft_pollera, draft_pantalon, draft_vestido],
    ids=["remera", "pollera", "pantalon", "vestido"],
)
def test_ninguna_pieza_se_parte_ni_se_sale_de_la_hoja(draft, talle: str) -> None:
    hoja = armar_hoja(draft(MedidasCuerpo.desde_talle(talle), talle), ParametrosCorte())
    for pp in hoja.piezas:
        x0, y0, x1, y1 = pp.bbox
        assert x0 >= 0.0
        assert y0 >= 0.0
        assert x1 <= hoja.ancho_cm
        assert y1 <= hoja.alto_cm


def test_la_hoja_es_la_que_necesitan_las_piezas() -> None:
    """No hay hoja fija: el ancho es el que usan las piezas mas el margen."""
    hoja = armar_hoja(draft_remera(MedidasCuerpo.desde_talle("M"), "M"), ParametrosCorte())
    usado = max(pp.bbox[2] for pp in hoja.piezas)
    assert hoja.ancho_necesario_cm == pytest.approx(usado + 2 * 1.0, abs=0.01)
    assert hoja.ancho_cm == pytest.approx(hoja.ancho_necesario_cm, abs=0.01)


def test_una_prenda_grande_avisa_que_no_entra_en_rollo_comun() -> None:
    """Una falda muy amplia no entra en ningun rollo: se avisa, no se encoge."""
    medidas = MedidasCuerpo.desde_talle("3XL").con_medidas({"cintura": 100.0, "cadera": 400.0})
    patron = draft_pollera(medidas, "3XL", largo=150.0)
    hoja = armar_hoja(patron, ParametrosCorte())
    assert not hoja.entra
    assert hoja.rollo_cm is None
    assert hoja.ancho_necesario_cm > ROLLOS_CM[-1]
    # igual se genera: la hoja existe, lo que falta es el rollo
    assert plotter_pdf(patron, ParametrosCorte()).startswith(b"%PDF")


def test_la_pagina_del_pdf_mide_la_hoja() -> None:
    patron = draft_remera(MedidasCuerpo.desde_talle("M"), "M")
    params = ParametrosCorte()
    hoja = armar_hoja(patron, params)
    pdf = plotter_pdf(patron, params)
    inicio = pdf.index(b"/MediaBox [0 0 ") + len(b"/MediaBox [0 0 ")
    ancho_pt, alto_pt = (float(v) for v in pdf[inicio : pdf.index(b"]", inicio)].split())
    assert ancho_pt == pytest.approx(hoja.ancho_cm * 28.3465, abs=0.5)
    assert alto_pt == pytest.approx(hoja.alto_cm * 28.3465, abs=0.5)


def test_el_plotter_no_lleva_la_hoja_de_armado() -> None:
    """La hoja de armado sigue en el A4: el plotter es solo molde."""
    from api.corte import pdf_corte, pdf_plotter

    patron = draft_remera(MedidasCuerpo.desde_talle("M"), "M")
    params = ParametrosCorte()
    assert len(pdf_plotter(patron, params)) < len(pdf_corte(patron, params))
    assert b"Como coser" not in pdf_plotter(patron, params)


def test_el_chat_trae_el_bloque_del_plotter() -> None:
    """La pantalla del chat necesita el dato para ofrecer la hoja grande."""
    from api.corte import ChatRequest, chat_turno

    r = chat_turno(ChatRequest(mensaje="una remera talle M"), usar_modelo=False)
    plotter = r["resumen"]["plotter"]  # type: ignore[index]
    assert plotter["entra"] is True
    assert plotter["rollo_cm"] == 61.0
    assert plotter["ancho_cm"] > 0 and plotter["alto_cm"] > 0

