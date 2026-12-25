"""Tests de la ficha tecnica (engine/ficha y POST /corte/ficha)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.corte import armar_corte, pedido_desde_diseno
from api.ficha import codigo_estilo, ficha_de
from api.main import app
from engine.corte.diseno import disenar
from engine.corte.interprete import interpretar
from engine.corte.pdf import armar_plano
from engine.ficha import datos_ficha
from render.ficha import ficha_pdf

TEXTOS = {
    "pollera": "una pollera midi, talle M",
    "pantalon": "un pantalon recto, talle M",
    "short": "un short, talle M",
    "remera": "una remera de manga corta, talle M",
    "vestido": "un vestido midi con manga larga y escote en V, talle M",
    "buzo": "un buzo de frisa, talle M",
}


def _datos(familia: str) -> dict:
    pedido = pedido_desde_diseno(disenar(interpretar(TEXTOS[familia])))
    patron, params = armar_corte(pedido)
    return datos_ficha(patron, params, pedido, codigo_estilo(patron), TEXTOS[familia])


@pytest.mark.parametrize("familia", sorted(TEXTOS))
def test_ficha_tiene_las_secciones(familia: str) -> None:
    d = _datos(familia)
    assert d["familia"] == familia
    assert d["estilo"].startswith("SS-")
    assert d["poms"], "la ficha sin puntos de medida no sirve para medir la muestra"
    assert d["talles"]["M"], "falta la tabla por talle"
    assert d["piezas"] and d["zonas"], "faltan piezas o margenes por zona"
    assert d["operaciones"], "faltan operaciones de costura"
    assert d["materiales"] and d["pasos"], "faltan materiales o pasos"


@pytest.mark.parametrize("familia", sorted(TEXTOS))
def test_numeros_salen_del_motor(familia: str) -> None:
    d = _datos(familia)
    for talle, valores in d["talles"].items():
        for pom in d["poms"]:
            v = valores[pom["cod"]]
            assert isinstance(v, (int, float))
            assert 0 < v < 400, f"{familia} {talle} {pom['cod']} = {v}"
    # El plan es de verificacion: puede quedar por encima de la estimacion del motor
    # (el acomodo del taller es mejor), pero nunca en otro orden de magnitud.
    assert 0 < d["plan"]["largo"] <= 2.5 * d["tela_motor_cm"]
    assert 0 < d["plan"]["aprovechamiento"] < 100


@pytest.mark.parametrize("familia", sorted(TEXTOS))
def test_la_curva_sale_de_la_tabla(familia: str) -> None:
    """El paso de la curva se mide sobre la tabla, no se escribe a mano."""
    d = _datos(familia)
    paso = d["curva"]["paso"]
    assert paso is not None and 0 < paso < 20
    nombre = f"Contorno de {d['curva']['contorno']}"
    cod = next(p["cod"] for p in d["poms"] if p["nombre"] == nombre)
    assert d["talles"]["3XL"][cod] > d["talles"]["XS"][cod]


@pytest.mark.parametrize("familia", sorted(TEXTOS))
def test_pdf_de_la_ficha(familia: str) -> None:
    pdf = ficha_pdf(_datos(familia))
    assert pdf.startswith(b"%PDF")
    assert pdf.count(b"/Type /Page") >= 9, "la ficha son 9 paginas"


def test_endpoint_ficha() -> None:
    client = TestClient(app)
    r = client.post("/corte/ficha", json={"familia": "pantalon", "talle": "M"})
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF")
    assert "ficha_pantalon_M.pdf" in r.headers["content-disposition"]


def test_ficha_y_molde_del_mismo_patron() -> None:
    """La ficha y el molde salen del mismo patron: mismas piezas y mismas hojas."""
    pedido = pedido_desde_diseno(disenar(interpretar(TEXTOS["remera"])))
    patron, params = armar_corte(pedido)
    d = datos_ficha(patron, params, pedido, codigo_estilo(patron))
    assert [p["key"] for p in d["piezas"]] == [p.key for p in patron.pieces]
    assert d["paginas_a4"] == armar_plano(patron, params).paginas
    assert ficha_de(patron, params, pedido).startswith(b"%PDF")
