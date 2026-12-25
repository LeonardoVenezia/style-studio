"""Variantes (vuelo, pierna) e instrucciones de armado del chat de corte."""

from __future__ import annotations

import pytest

from api.corte import ChatRequest, armar_corte, chat_turno, pdf_corte, pedido_desde_diseno
from engine.corte import Brief, MedidasCuerpo, disenar, draft_pollera, draft_remera, draft_vestido
from engine.corte.armado import instrucciones, lineas_hoja, tela_estimada_cm
from engine.corte.diseno import PIERNAS, VUELOS
from engine.sizes import BODY_SIZES


@pytest.mark.parametrize("talle", BODY_SIZES)
@pytest.mark.parametrize("vuelo", list(VUELOS))
def test_pollera_vuelos_verifican_en_todos_los_talles(talle: str, vuelo: str) -> None:
    d = disenar(Brief(prenda="pollera", talle=talle, vuelo=vuelo))  # type: ignore[arg-type]
    armar_corte(pedido_desde_diseno(d))


@pytest.mark.parametrize("talle", BODY_SIZES)
@pytest.mark.parametrize("pierna", list(PIERNAS))
@pytest.mark.parametrize("largo", ["corto", "largo"])
def test_pantalon_piernas_verifican_en_todos_los_talles(
    talle: str, pierna: str, largo: str
) -> None:
    d = disenar(Brief(prenda="pantalon", talle=talle, pierna=pierna, largo=largo))  # type: ignore[arg-type]
    armar_corte(pedido_desde_diseno(d))


def test_pitillo_angosto_avisa_cuando_corrige() -> None:
    # Con la curva comercial (D111) el 3XL largo ya cierra con la boca del pitillo;
    # el que no cierra es el capri, que lleva el mismo bajo a media pierna.
    d = disenar(Brief(prenda="pantalon", talle="3XL", pierna="pitillo", largo="corto"))
    assert d.boca_extra is not None and d.boca_extra > PIERNAS["pitillo"]
    assert any("no cierra" in a for a in d.no_soportado)


@pytest.mark.parametrize("prenda", ["pollera", "pantalon", "remera"])
@pytest.mark.parametrize("talle", BODY_SIZES)
def test_armado_completo_y_tela_razonable(prenda: str, talle: str) -> None:
    d = disenar(Brief(prenda=prenda, talle=talle))  # type: ignore[arg-type]
    patron, params = armar_corte(pedido_desde_diseno(d))
    ins = instrucciones(patron, params)
    assert len(ins.pasos) >= 5 and ins.materiales and ins.piezas
    assert 0.5 <= ins.tela_m <= 4.0
    assert lineas_hoja(ins)[0] == "CÓMO ARMARLA"


def test_tela_crece_con_el_talle() -> None:
    chico = draft_remera(MedidasCuerpo.desde_talle("XS"), "XS")
    grande = draft_remera(MedidasCuerpo.desde_talle("3XL"), "3XL")
    assert tela_estimada_cm(grande) >= tela_estimada_cm(chico)
    assert draft_pollera(MedidasCuerpo.desde_talle("M"), "M", vuelo=10).familia == "pollera"


def test_chat_trapecio_y_armado() -> None:
    out = chat_turno(ChatRequest(mensaje="pollera trapecio corta"))
    assert out["listo"] and out["pedido"]["vuelo"] == 14.0  # type: ignore[index]
    assert out["armado"]["pasos"] and out["armado"]["tela_m"] > 0  # type: ignore[index]


def test_chat_pitillo_con_bolsillos_aplica_los_dos() -> None:
    """Antes avisaba que los bolsillos no estaban; ahora el pedido lleva las dos cosas."""
    out = chat_turno(ChatRequest(mensaje="pantalón pitillo con bolsillos"))
    assert out["listo"] and "boca_extra" in out["pedido"]  # type: ignore[operator]
    assert out["pedido"]["bolsillos"] == "trasero"  # type: ignore[index]
    assert not any("bolsillo" in a for a in out["no_soportado"])  # type: ignore[attr-defined]


def test_chat_avisa_cuando_la_prenda_no_lleva_bolsillos() -> None:
    """El camino "esta prenda no lo soporta" sigue cubierto, con una que no los lleva."""
    out = chat_turno(ChatRequest(mensaje="un buzo con bolsillos"))
    assert any("bolsillos" in a for a in out["no_soportado"])  # type: ignore[attr-defined]
    assert "bolsillos" not in (out["pedido"] or {})


def test_pdf_incluye_hoja_de_armado() -> None:
    d = disenar(Brief(prenda="remera"))
    patron, params = armar_corte(pedido_desde_diseno(d))
    from engine.corte import pattern_pdf

    assert len(pdf_corte(patron, params)) > len(pattern_pdf(patron, params))


def test_pinza_de_codo_aparece_en_las_instrucciones() -> None:
    """La manga larga trae pinza de codo: la hoja de armado tiene que decir como coserla."""
    m = MedidasCuerpo.desde_talle("M")
    larga = instrucciones(draft_vestido(m, "M", largo_manga=m.largo_manga))
    corta = instrucciones(draft_vestido(m, "M", largo_manga=20.0))
    assert any(p.startswith("Pinza de codo") for p in larga.pasos)
    assert not any("Pinza de codo" in p for p in corta.pasos)
    # Va despues de las pinzas de cintura y antes de cerrar el tubo de la manga.
    i_codo = next(i for i, p in enumerate(larga.pasos) if p.startswith("Pinza de codo"))
    i_cintura = next(i for i, p in enumerate(larga.pasos) if p.startswith("Pinzas del cuerpo"))
    assert i_cintura < i_codo


def test_pantalon_rigido_usa_la_cinturilla_y_el_boton_que_lista() -> None:
    """La pieza de cinturilla y el boton estaban en el molde y en los materiales, pero
    ningun paso los usaba: la hoja pedia cortar una pieza que despues no ponia."""
    from engine.corte import MedidasCuerpo, draft_pantalon
    from engine.corte.armado import instrucciones

    ins = instrucciones(draft_pantalon(MedidasCuerpo.desde_talle("M"), "M"))
    pasos = " ".join(ins.pasos).lower()
    materiales = " ".join(ins.materiales).lower()
    assert "botón" in materiales
    assert "cinturilla" in pasos
    assert "botón" in pasos
    assert "ojal" in pasos


def test_pollera_de_volados_no_ofrece_elastico() -> None:
    """La hoja ofrecia 'o elastico si preferis cintura elastica' y el molde de volados
    no traza cintura elastica: prometia una prenda que no arma."""
    from engine.corte import MedidasCuerpo
    from engine.corte.armado import instrucciones
    from engine.corte.volados import draft_pollera_volados

    ins = instrucciones(draft_pollera_volados(MedidasCuerpo.desde_talle("M"), "M", niveles=3))
    materiales = " ".join(ins.materiales).lower()
    assert "elástico" not in materiales
    assert "cierre" in materiales


def test_hoja_sin_pinzas_no_pide_marcar_puntas_de_pinzas() -> None:
    """El short con elastica va sin pinzas: el paso 1 no puede pedirlas."""
    patron = armar_corte(pedido_desde_diseno(disenar(Brief(prenda="short"))))[0]
    hoja = instrucciones(patron)
    assert not any(piece.darts for piece in patron.pieces)
    assert "puntas de las pinzas" not in hoja.pasos[0]
    assert "Marcá los piques" in hoja.pasos[0]
