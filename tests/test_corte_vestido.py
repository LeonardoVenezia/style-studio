"""Tests del vestido: cuerpo de remera y falda recta unidos en la cintura."""

from __future__ import annotations

import pytest

from engine.corte import MedidasCuerpo, draft_vestido, verificar
from engine.corte.geometry import Cubic, p_dist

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
    # 0,1 cm: el desvio de la cintura se escala con el tramo (D075), asi que el cuerpo
    # queda ~0,05 cm mas largo que la falda; el verificador lo acepta con su tolerancia.
    assert largo_a == pytest.approx(largo_b, abs=0.1)


def test_vestido_tiene_las_once_costuras() -> None:
    pat = draft_vestido(MedidasCuerpo.desde_talle("M"), "M")
    assert [s.name for s in pat.seams] == [
        "hombro",
        "costado_cuerpo",
        "cintura",
        "costado_falda",
        "copa_sisa_espalda",
        "copa_sisa_delantera",
        "manga_tubo",
        "cuello_anillo",
        "cuello_escote",
        # los centros de la falda, cosidos contra su espejo (D099)
        "centro_falda_trasera",
        "centro_falda_delantera",
    ]


def test_largo_del_vestido_es_cintura_al_bajo() -> None:
    pat = draft_vestido(MedidasCuerpo.desde_talle("M"), "M", largo=55.0)
    assert pat.meta["largo_falda"] == pytest.approx(55.0)
    assert pat.meta["largo_cuerpo"] == pytest.approx(pat.meta["cintura_y"])
    assert isinstance(pat.piece("cuerpo_espalda").outline.segments[0], Cubic)


CUERPOS = [None, FBAL]  # talle de la tabla y cuerpo medido


def _ancho(pieza):
    pts = pieza.outline.closed().points(n=16)
    return max(p[0] for p in pts) - min(p[0] for p in pts)


def _alto(pieza):
    pts = pieza.outline.closed().points(n=16)
    return max(p[1] for p in pts) - min(p[1] for p in pts)


@pytest.mark.parametrize("talle", TALLES)
@pytest.mark.parametrize("cuerpo", CUERPOS)
def test_vestido_con_vuelo_verifica(talle: str, cuerpo: dict[str, float] | None) -> None:
    m = MedidasCuerpo.desde_talle(talle)
    if cuerpo:
        m = m.con_medidas(cuerpo)
    recta = draft_vestido(m, talle)
    vuelo = draft_vestido(m, talle, vuelo=14.0)
    assert verificar(vuelo).ok
    # El bajo de cada pieza de falda se abre 14 cm por costado.
    for key in ("falda_trasera", "falda_delantera"):
        assert _ancho(vuelo.piece(key)) == pytest.approx(_ancho(recta.piece(key)) + 14.0, abs=0.05)
    assert vuelo.meta["vuelo"] == 14.0


@pytest.mark.parametrize("talle", TALLES)
@pytest.mark.parametrize("cuerpo", CUERPOS)
def test_vestido_con_manga_larga_verifica(talle: str, cuerpo: dict[str, float] | None) -> None:
    m = MedidasCuerpo.desde_talle(talle)
    if cuerpo:
        m = m.con_medidas(cuerpo)
    pat = draft_vestido(m, talle, largo_manga=m.largo_manga)
    assert verificar(pat).ok
    manga = pat.piece("manga")
    assert _alto(manga) == pytest.approx(m.largo_manga, abs=0.05)
    # Manga larga: el puno es la muneca mas 2 cm, no el ancho del biceps.
    assert pat.meta["boca_manga"] == pytest.approx(m.muneca + 2.0, abs=0.01)
    assert _ancho(manga) > pat.meta["boca_manga"]


def test_manga_corta_sigue_siendo_la_de_siempre() -> None:
    m = MedidasCuerpo.desde_talle("M")
    pat = draft_vestido(m, "M", largo_manga=20.0)
    # Sin puno propio: biceps - 4 cm, como la manga corta de la remera.
    assert pat.meta["boca_manga"] == pytest.approx(2.0 * pat.meta["biceps"] - 4.0, abs=0.01)


@pytest.mark.parametrize("talle", TALLES)
def test_vestido_vuelo_y_manga_larga_juntos(talle: str) -> None:
    m = MedidasCuerpo.desde_talle(talle)
    pat = draft_vestido(m, talle, largo_manga=m.largo_manga, vuelo=14.0)
    report = verificar(pat)
    assert report.ok, report.issues


def _manga_larga(talle: str = "M", cuerpo: dict[str, float] | None = FBAL):
    m = MedidasCuerpo.desde_talle(talle)
    if cuerpo:
        m = m.con_medidas(cuerpo)
    return m, draft_vestido(m, talle, largo_manga=m.largo_manga)


@pytest.mark.parametrize("talle", TALLES)
@pytest.mark.parametrize("cuerpo", CUERPOS, ids=["tabla", "medido"])
def test_manga_larga_lleva_pinza_de_codo(talle: str, cuerpo: dict[str, float] | None) -> None:
    m = MedidasCuerpo.desde_talle(talle)
    if cuerpo:
        m = m.con_medidas(cuerpo)
    pat = draft_vestido(m, talle, largo_manga=m.largo_manga)
    report = verificar(pat)
    assert report.ok, report.issues
    manga = pat.piece("manga")
    assert len(manga.darts) == 1
    # Las dos patas de la pinza son dos tramos del contorno, etiquetados como tales.
    assert [e for e in manga.edges if e == "pinza"] == ["pinza", "pinza"]


def test_pinza_de_codo_cae_en_la_linea_del_codo() -> None:
    m, pat = _manga_larga()
    manga = pat.piece("manga")
    (pinza,) = manga.darts
    altura = m.sisa * 0.58
    y_codo = altura + (m.largo_manga - altura) * 0.45
    assert (pinza.p1[1] + pinza.p2[1]) / 2.0 == pytest.approx(y_codo, abs=0.05)
    # Boca de 2,5 cm sobre el borde y 8 cm de largo hacia adentro.
    assert p_dist(pinza.p1, pinza.p2) == pytest.approx(2.5, abs=0.01)
    assert p_dist(((pinza.p1[0] + pinza.p2[0]) / 2.0, y_codo), pinza.apex) == pytest.approx(
        8.0, abs=0.05
    )
    # La punta entra hacia el centro de la manga: no sale de la pieza.
    assert abs(pinza.apex[0]) < abs(pinza.p1[0])
    assert pat.meta["pinza_codo"] == pytest.approx(2.5, abs=0.01)
    assert pat.meta["pinza_codo_largo"] == pytest.approx(8.0, abs=0.01)


def test_pinza_manga_se_cose_sobre_si_misma() -> None:
    _, pat = _manga_larga()
    costura = next(s for s in pat.seams if s.name == "pinza_manga")
    largo_a = sum(pat.piece(k).outline.sub_outline(*r).length() for k, r in costura.lado_a)
    largo_b = sum(pat.piece(k).outline.sub_outline(*r).length() for k, r in costura.lado_b)
    assert largo_a == pytest.approx(largo_b, abs=0.01)
    assert largo_a == pytest.approx(8.0, abs=0.3)


def test_manga_corta_no_lleva_pinza() -> None:
    pat = draft_vestido(MedidasCuerpo.desde_talle("M"), "M", largo_manga=20.0)
    assert pat.piece("manga").darts == ()
    assert "pinza_manga" not in [s.name for s in pat.seams]
    assert pat.meta["pinza_codo"] == 0.0
