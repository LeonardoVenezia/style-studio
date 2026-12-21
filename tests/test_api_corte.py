from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.main import app


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


@pytest.mark.parametrize("familia", ["pollera", "pantalon", "remera"])
def test_corte_json(client: TestClient, familia: str) -> None:
    r = client.post("/corte", json={"familia": familia, "talle": "M"})
    assert r.status_code == 200
    d = r.json()
    assert d["verificado"] is True
    assert d["paginas_a4"] > 1
    assert d["piezas"]
    assert d["svg"].startswith("<svg")


@pytest.mark.parametrize("familia", ["pollera", "pantalon", "remera"])
def test_corte_pdf(client: TestClient, familia: str) -> None:
    r = client.post("/corte/pdf", json={"familia": familia, "talle": "S"})
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF-1.4")
    assert f"corte_{familia}_S.pdf" in r.headers["content-disposition"]


def test_corte_pdf_determinista(client: TestClient) -> None:
    body = {"familia": "pollera", "talle": "M", "largo": 55}
    assert (
        client.post("/corte/pdf", json=body).content == client.post("/corte/pdf", json=body).content
    )


def test_corte_medidas_reales_cambian_paginas_o_piezas(client: TestClient) -> None:
    base = client.post("/corte", json={"familia": "pollera"}).json()
    larga = client.post("/corte", json={"familia": "pollera", "largo": 100}).json()
    assert larga["paginas_a4"] >= base["paginas_a4"]
    ok = client.post(
        "/corte", json={"familia": "pollera", "medidas": {"cadera": 104.0, "cintura": 80.0}}
    )
    assert ok.status_code == 200


def test_corte_medidas_incoherentes_rechazadas(client: TestClient) -> None:
    """Cadera 150 con la cintura del talle M: el verificador no deja pasar el patron."""
    r = client.post("/corte", json={"familia": "pollera", "medidas": {"cadera": 150.0}})
    assert r.status_code == 422
    assert "invalido" in r.json()["detail"]


def test_corte_cuerpo_de_cintura_definida_cierra(client: TestClient) -> None:
    """Un cuerpo medido (87,5 / 61,2 / 93,2) arma remera y pollera sin 422."""
    cuerpo = {"busto": 87.5, "cintura": 61.2, "cadera": 93.2}
    for familia in ("remera", "pollera"):
        r = client.post("/corte", json={"familia": familia, "medidas": cuerpo})
        assert r.status_code == 200, r.json()


@pytest.mark.parametrize(
    "body",
    [
        {"familia": "sombrero"},
        {"familia": "pollera", "talle": "ZZZ"},
        {"familia": "pollera", "medidas": {"nariz": 5}},
        {"familia": "pollera", "medidas": {"cadera": 900}},
        {"familia": "pollera", "largo": 2},
        {"familia": "remera", "holgura_busto": -3},
    ],
)
def test_corte_invalido_422(client: TestClient, body: dict[str, object]) -> None:
    assert client.post("/corte", json=body).status_code == 422
    assert client.post("/corte/pdf", json=body).status_code == 422


def test_corte_remera_medidas_y_holguras_de_la_ui(client: TestClient) -> None:
    """Lo mismo que manda la pantalla: medidas propias, holgura, manga y largo."""
    body = {
        "familia": "remera",
        "medidas": {"busto": 100, "hombro": 13, "cuello": 38, "sisa": 22},
        "largo": 65,
        "largo_manga": 25,
        "holgura_busto": 10,
    }
    assert client.post("/corte", json=body).status_code == 200
    assert client.post("/corte/pdf", json=body).status_code == 200


def test_extremos_se_ajustan_y_avisan_en_vez_de_fallar() -> None:
    from api.corte import CorteRequest, armar_corte

    patron, _ = armar_corte(CorteRequest(familia="pollera", holgura_cadera=12))
    assert any("no cierra" in w for w in patron.warnings)
    patron, _ = armar_corte(CorteRequest(familia="pantalon", holgura_cadera=25, boca_extra=8))
    assert any("no cierra" in w for w in patron.warnings)


def test_el_ancho_de_cinturilla_llega_al_molde(client: TestClient) -> None:
    """El parametro viaja por la API: la pieza se corta del doble del ancho pedido."""
    from api.corte import CorteRequest, armar_corte

    patron, _ = armar_corte(CorteRequest(familia="pollera", talle="M", cinturilla_cm=6))
    banda = patron.piece("cinturilla")
    ys = [p[1] for p in banda.outline.points()]
    assert max(ys) - min(ys) == pytest.approx(12.0)

    assert client.post(
        "/corte", json={"familia": "pantalon", "talle": "M", "cinturilla_cm": 5}
    ).status_code == 200
    # Fuera del rango que el molde sabe hacer: lo dice en vez de trazarlo.
    assert client.post(
        "/corte", json={"familia": "pollera", "talle": "M", "cinturilla_cm": 9}
    ).status_code != 200


def test_los_avisos_del_chat_se_imprimen_en_el_pdf() -> None:
    """El aviso del tobillo vivia solo en el chat: en la mesa de corte no estaba."""
    from api.corte import ChatRequest, CorteRequest, armar_corte, chat_turno, pdf_corte
    from engine.corte.armado import instrucciones, lineas_hoja

    r = chat_turno(ChatRequest(mensaje="un pantalon al tobillo"))
    pedido = r["pedido"]
    assert pedido["avisos"]
    patron, params = armar_corte(
        CorteRequest(**{k: v for k, v in pedido.items() if k in CorteRequest.model_fields})
    )
    hoja = "\n".join(lineas_hoja(instrucciones(patron, params)))
    assert "OJO CON ESTE MOLDE" in hoja
    assert "4 cm más corto" in hoja
    # el PDF se genera con esa hoja (y no revienta con los avisos adentro)
    assert len(pdf_corte(patron, params)) > 1000
