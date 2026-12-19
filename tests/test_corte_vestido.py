"""Tests del vestido: cuerpo de remera y falda recta unidos en la cintura."""

from __future__ import annotations

import pytest

from engine.corte import MedidasCuerpo, draft_vestido, verificar
from engine.corte.geometry import Cubic

TALLES = ["XS", "S", "M", "L", "XL", "2XL", "3XL"]
FBAL = {"busto": 87.5, "cintura": 61.2, "cadera": 93.2}
PIEZAS = (
    "cuerpo_espalda",
    "cuerpo_delantera",
    "falda_trasera",
    "falda_delantera",
    "manga",
    "cuello",
)


@pytest.mark.parametrize("talle", TALLES)
def test_vestido_verifica(talle: str) -> None:
    report = verificar(draft_vestido(MedidasCuerpo.desde_talle(talle), talle=talle))
    assert report.ok, report.issues


def test_nombres_de_pieza_estables() -> None:
    pat = draft_vestido(MedidasCuerpo.desde_talle("M"), "M")
    assert tuple(p.key for p in pat.pieces) == PIEZAS
    assert pat.familia == "vestido"


def test_cuerpo_y_falda_comparten_las_pinzas() -> None:
    """La pinza de cintura es una sola: mismo ancho, cuerpo hacia arriba y falda hacia abajo."""
    pat = draft_vestido(MedidasCuerpo.desde_talle("M").con_medidas(FBAL), "M")
    cuerpo = pat.piece("cuerpo_espalda")
    falda = pat.piece("falda_trasera")
    assert len(cuerpo.darts) == len(falda.darts) == 2
    for dc, df in zip(cuerpo.darts, falda.darts, strict=True):
        assert abs(dc.p2[0] - dc.p1[0]) == pytest.approx(abs(df.p2[0] - df.p1[0]), abs=0.01)
        assert dc.apex[1] < dc.p1[1]
        assert df.apex[1] > df.p1[1]


def test_costura_de_cintura_une_cuerpo_con_falda() -> None:
    pat = draft_vestido(MedidasCuerpo.desde_talle("M").con_medidas(FBAL), "M")
    costura = next(s for s in pat.seams if s.name == "cintura")
    assert {k for k, _ in costura.lado_a} == {"cuerpo_espalda", "cuerpo_delantera"}
    assert {k for k, _ in costura.lado_b} == {"falda_trasera", "falda_delantera"}
    largo_a = sum(pat.piece(k).outline.sub_outline(*r).length() for k, r in costura.lado_a)
    largo_b = sum(pat.piece(k).outline.sub_outline(*r).length() for k, r in costura.lado_b)
    assert largo_a == pytest.approx(largo_b, abs=0.05)


def test_vestido_tiene_las_ocho_costuras() -> None:
    pat = draft_vestido(MedidasCuerpo.desde_talle("M"), "M")
    assert [s.name for s in pat.seams] == [
        "hombro",
        "costado_cuerpo",
        "cintura",
        "costado_falda",
        "copa_sisa",
        "manga_tubo",
        "cuello_anillo",
        "cuello_escote",
    ]


def test_largo_del_vestido_es_cintura_al_bajo() -> None:
    pat = draft_vestido(MedidasCuerpo.desde_talle("M"), "M", largo=55.0)
    assert pat.meta["largo_falda"] == pytest.approx(55.0)
    assert pat.meta["largo_cuerpo"] == pytest.approx(pat.meta["cintura_y"])
    assert isinstance(pat.piece("cuerpo_espalda").outline.segments[0], Cubic)
