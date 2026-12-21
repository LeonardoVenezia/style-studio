"""El encabezado de la prenda: talle cuando sale de un talle, medidas cuando no."""

from __future__ import annotations

from api.corte import ChatRequest, armar_corte, chat_turno, pedido_desde_diseno, resumen_corte
from engine.corte import Brief, disenar
from engine.corte.pdf import pattern_pdf
from engine.corte.svg import pattern_svg


def _patron(medidas: dict[str, float] | None = None, talle: str | None = None):
    brief = Brief(prenda="pollera", talle=talle, medidas=medidas or {})
    return armar_corte(pedido_desde_diseno(disenar(brief)))


def test_con_medidas_propias_la_prenda_no_dice_un_talle() -> None:
    patron, params = _patron({"cintura": 64.0, "cadera": 92.9})
    assert patron.nombre_talle == "medidas propias (cintura 64, cadera 92,9)"
    assert "medidas propias" in pattern_svg(patron, params=params)
    assert b"medidas propias" in pattern_pdf(patron, params)
    assert resumen_corte(patron, params)["etiqueta_talle"] == patron.nombre_talle


def test_por_talle_sigue_diciendo_el_talle() -> None:
    patron, params = _patron(talle="M")
    assert patron.nombre_talle == "talle M"
    assert patron.etiqueta == ""
    assert b"talle M" in pattern_pdf(patron, params)


def test_el_chat_nombra_las_medidas_una_vez() -> None:
    r = chat_turno(ChatRequest(mensaje="una pollera con cintura 64 y cadera 92,9"))
    primera = str(r["mensaje"]).splitlines()[0]
    assert "a tus medidas (cintura 64, cadera 92,9)" in primera
    assert "talle" not in primera
