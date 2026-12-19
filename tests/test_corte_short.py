"""Short: tiro y boca propios, cintura elastica (D079).

El short no es un pantalon con largo 45: se apoya 2 cm mas abajo (tiro menor),
termina en medio del muslo y la boca sale del muslo, no del tobillo.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.main import app
from engine.corte import CortePattern, MedidasCuerpo, draft_pantalon, draft_short, verificar
from engine.corte.armado import instrucciones
from engine.corte.geometry import seg_length
from engine.corte.short import TIRO_MAS_BAJO, boca_short
from engine.sizes import BODY_SIZES


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


@pytest.mark.parametrize("talle", list(BODY_SIZES))
def test_short_verifica_en_todos_los_talles(talle: str) -> None:
    patron = draft_short(MedidasCuerpo.desde_talle(talle), talle)
    report = verificar(patron)
    assert report.ok, [i.detail for i in report.issues]
    assert patron.familia == "short"


def _alto(patron: CortePattern) -> float:
    pieza = next(p for p in patron.pieces if p.key == "delantera")
    return max(pt[1] for seg in pieza.outline.segments for pt in (seg.a, seg.b))


def _borde(patron: CortePattern, key: str, tipo: str) -> float:
    pieza = next(p for p in patron.pieces if p.key == key)
    return sum(
        seg_length(seg)
        for seg, edge in zip(pieza.outline.segments, pieza.edges, strict=True)
        if edge == tipo
    )


def test_short_tiene_tiro_propio_mas_bajo_que_el_pantalon() -> None:
    medidas = MedidasCuerpo.desde_talle("M")
    short = draft_short(medidas, "M")
    # El tiro se apoya TIRO_MAS_BAJO cm mas abajo y de ahi sale el largo pedido.
    assert _alto(short) == pytest.approx(medidas.tiro - TIRO_MAS_BAJO + 45.0)
    # El pantalon con el mismo talle llega al piso: no es el mismo molde acortado.
    assert _alto(draft_pantalon(medidas, "M")) == pytest.approx(medidas.cintura_al_suelo)


def test_short_tiene_boca_propia_de_muslo() -> None:
    medidas = MedidasCuerpo.desde_talle("M")
    short = draft_short(medidas, "M")
    pantalon = draft_pantalon(medidas, "M")
    assert boca_short(medidas) > medidas.cadera / 4.0
    assert _borde(short, "delantera", "dobladillo") > 1.3 * _borde(
        pantalon, "delantera", "dobladillo"
    )


def test_short_va_sin_pinzas_y_con_cintura_elastica() -> None:
    patron = draft_short(MedidasCuerpo.desde_talle("L"), "L")
    assert patron.opciones["cintura"] == "elastica"
    for pieza in patron.pieces:
        assert not pieza.darts
    assert "cinturilla" in [p.key for p in patron.pieces]


def test_short_no_declara_bragueta() -> None:
    """Sin cierre: el borde delantero es el centro, no una bragueta con cierre."""
    patron = draft_short(MedidasCuerpo.desde_talle("M"), "M")
    bordes = {e for p in patron.pieces for e in p.edges}
    assert "bragueta" not in bordes
    assert "centro" in bordes


def test_short_armado_sin_cierre() -> None:
    ins = instrucciones(draft_short(MedidasCuerpo.desde_talle("M"), "M"))
    texto = " ".join(ins.pasos)
    materiales = " ".join(ins.materiales)
    assert "no va cierre" in texto
    assert "elástico" in materiales
    assert "cierre" not in materiales
    assert any("no es un pantalón acortado" in n for n in ins.notas)


def test_api_short(client: TestClient) -> None:
    r = client.post("/corte", json={"familia": "short", "talle": "M"})
    assert r.status_code == 200
    d = r.json()
    assert d["verificado"] is True
    assert d["familia"] == "short"
    assert "cinturilla" in d["piezas"]
    nombres = [c["nombre"] for c in d["costuras"]]
    assert "cintura_cinturilla" in nombres


def test_api_short_largo_propio(client: TestClient) -> None:
    r = client.post("/corte", json={"familia": "short", "talle": "M", "largo": 38})
    assert r.status_code == 200
    assert r.json()["verificado"] is True
