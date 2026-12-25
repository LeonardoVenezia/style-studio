from __future__ import annotations

import itertools

import pytest

from api.corte import armar_corte, pedido_desde_diseno
from engine.corte import Brief, disenar
from engine.corte.diseno import HOLGURAS, LARGOS, MANGAS
from engine.sizes import BODY_SIZES

LARGOS_N = ["muy_corto", "corto", "medio", "largo", "muy_largo"]
AJUSTES_N = ["ajustado", "regular", "suelto", "muy_suelto"]


def test_tablas_cubren_todo() -> None:
    for prenda in ("pollera", "pantalon", "remera"):
        assert set(LARGOS[prenda]) == set(LARGOS_N)
        assert set(HOLGURAS[prenda]) == set(AJUSTES_N)
        vals = [LARGOS[prenda][k] for k in LARGOS_N]
        assert vals == sorted(vals)
        hs = [HOLGURAS[prenda][k] for k in AJUSTES_N]
        assert hs == sorted(hs)


@pytest.mark.parametrize("talle", list(BODY_SIZES))
@pytest.mark.parametrize("prenda", ["pollera", "pantalon", "remera"])
def test_criterios_verifican_en_todos_los_talles(prenda: str, talle: str) -> None:
    """Cada combinacion de largo x ajuste (x manga) produce un molde que verifica."""
    mangas = list(MANGAS) if prenda == "remera" else [None]
    for largo, ajuste, manga in itertools.product(LARGOS_N, AJUSTES_N, mangas):
        d = disenar(Brief(prenda=prenda, talle=talle, largo=largo, ajuste=ajuste, manga=manga))
        assert d.listo
        patron, _ = armar_corte(pedido_desde_diseno(d))
        assert patron.pieces


def test_sin_prenda_pregunta() -> None:
    d = disenar(Brief(largo="corto"))
    assert not d.listo
    assert d.pregunta and "pollera" in d.pregunta


def test_numeros_de_la_persona_mandan_sobre_el_criterio() -> None:
    d = disenar(Brief(prenda="pollera", largo="corto", largo_cm=52))
    assert d.largo == 52
    assert "48" not in " ".join(d.ajustes)


def test_pollera_corta_usa_el_criterio_y_lo_explica() -> None:
    d = disenar(Brief(prenda="pollera", largo="corto", ajuste="suelto"))
    assert d.largo == LARGOS["pollera"]["corto"]
    assert d.holgura_cadera == HOLGURAS["pollera"]["suelto"]
    assert any("48" in a for a in d.ajustes)


def test_manga_larga_usa_el_brazo_del_talle() -> None:
    d = disenar(Brief(prenda="remera", talle="L", manga="larga"))
    # El largo de manga sale del talle, que ahora viene de la curva comercial (D111).
    assert d.largo_manga == BODY_SIZES["L"].sleeve_length_cm


def test_pantalon_largo_va_a_cintura_al_suelo() -> None:
    d = disenar(Brief(prenda="pantalon", largo="medio"))
    assert d.largo is None
    assert d.medidas["cintura_al_suelo"] == LARGOS["pantalon"]["medio"]


def test_manga_en_pollera_se_avisa() -> None:
    d = disenar(Brief(prenda="pollera", manga="corta"))
    assert any("mangas" in a for a in d.no_soportado)


def test_talle_desconocido_cae_a_m_con_aviso() -> None:
    d = disenar(Brief(prenda="remera", talle="9XL"))
    assert d.talle == "M"
    assert any("9XL" in a for a in d.ajustes)


def test_no_soportado_se_conserva_sin_duplicados() -> None:
    d = disenar(Brief(prenda="pollera", no_soportado=["a", "a", "b"]))
    assert d.no_soportado == ("a", "b")


def test_pantalon_corto_en_talle_grande_sube_al_minimo_que_cierra() -> None:
    d = disenar(Brief(prenda="pantalon", talle="3XL", largo="muy_corto"))
    assert d.medidas["cintura_al_suelo"] > LARGOS["pantalon"]["muy_corto"]
    assert any("mínimo" in a for a in d.no_soportado)
    armar_corte(pedido_desde_diseno(d))
    # en talle M el criterio entra tal cual, sin aviso
    m = disenar(Brief(prenda="pantalon", talle="M", largo="muy_corto"))
    assert m.medidas["cintura_al_suelo"] == LARGOS["pantalon"]["muy_corto"]
    assert not m.no_soportado
