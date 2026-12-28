"""Tests del molde sobre un cuerpo medido (no el talle de la tabla).

Cubre dos cosas que solo aparecen con medidas reales:
- `con_medidas` re-deriva las medidas de arriba del busto real y el tiro de la
  cintura real (con `.con` quedaban las del talle);
- la pollera cierra cuando la diferencia cadera-cintura pasa el umbral de la
  fuente (30 cm), que ningun talle de la tabla alcanza.
"""

from __future__ import annotations

import pytest

from engine.corte import MedidasCuerpo, draft_pollera, draft_remera, verificar
from engine.corte.costuras import HOLGURA_COPA
from engine.corte.medidas import (
    cuello_desde_busto,
    espalda_desde_busto,
    hombro_desde_busto,
    nuca_a_cintura,
    sisa_desde_busto,
    tiro_desde_cintura,
)

FBAL = {"busto": 87.5, "cintura": 61.2, "cadera": 93.2}
BASIC = {"busto": 90.16, "cintura": 71.53, "cadera": 96.9}


def test_con_medidas_rederiva_las_medidas_de_arriba_del_busto_real() -> None:
    m = MedidasCuerpo.desde_talle("M").con_medidas({"busto": 87.5})
    assert m.busto == pytest.approx(87.5)
    assert m.cuello == pytest.approx(cuello_desde_busto(87.5))
    assert m.hombro == pytest.approx(hombro_desde_busto(87.5))
    assert m.espalda == pytest.approx(espalda_desde_busto(87.5))
    assert m.sisa == pytest.approx(sisa_desde_busto(87.5))
    assert m.nuca_a_cintura == pytest.approx(nuca_a_cintura(87.5))


def test_con_medidas_rederiva_el_tiro_de_la_cintura_real() -> None:
    m = MedidasCuerpo.desde_talle("M").con_medidas({"cintura": 61.2})
    assert m.tiro == pytest.approx(tiro_desde_cintura(61.2))


def test_con_medidas_respeta_la_medida_que_dio_la_persona() -> None:
    m = MedidasCuerpo.desde_talle("M").con_medidas(
        {"busto": 87.5, "cuello": 35.0, "cintura": 61.2, "tiro": 27.0}
    )
    assert m.cuello == pytest.approx(35.0)
    assert m.tiro == pytest.approx(27.0)
    assert m.sisa == pytest.approx(sisa_desde_busto(87.5))


def test_con_medidas_rechaza_medidas_desconocidas() -> None:
    with pytest.raises(KeyError):
        MedidasCuerpo.desde_talle("M").con_medidas({"pierna": 60.0})


def test_remera_cuerpo_medido_verifica_y_usa_su_escote() -> None:
    m = MedidasCuerpo.desde_talle("M").con_medidas(FBAL)
    patron = draft_remera(m, "M")
    assert verificar(patron).ok
    # El escote sale del busto real: el rib es mas corto que el del talle M.
    rib_m = MedidasCuerpo.desde_talle("M")
    assert patron.meta["escote"] < draft_remera(rib_m, "M").meta["escote"]


def test_pollera_cadera_cintura_grande_verifica() -> None:
    """Con 32 cm de diferencia la fuente pide pinzas mas anchas: el molde cierra."""
    m = MedidasCuerpo.desde_talle("M").con_medidas(FBAL)
    patron = draft_pollera(m, "M")
    assert verificar(patron).ok
    trasera = patron.piece("trasera")
    assert trasera.darts[0].p1[0] - trasera.darts[0].p2[0] != 0.0
    assert abs(trasera.darts[0].p1[0] - trasera.darts[0].p2[0]) == pytest.approx(2.5, abs=0.01)


@pytest.mark.parametrize("cintura", [55.0, 58.0, 61.2, 64.0, 68.0, 71.53, 75.0])
@pytest.mark.parametrize("cadera", [88.0, 90.0, 93.2, 96.9, 100.0])
def test_pollera_cierra_en_cuerpos_de_cintura_definida(cintura: float, cadera: float) -> None:
    m = MedidasCuerpo.desde_talle("M").con_medidas(
        {"busto": 87.5, "cintura": cintura, "cadera": cadera}
    )
    report = verificar(draft_pollera(m, "M"))
    assert report.ok, report.issues


def test_molde_remera_sobre_el_cuerpo_fbal() -> None:
    m = MedidasCuerpo.desde_talle("M").con_medidas(FBAL)
    patron = draft_remera(m, "M")
    assert patron.meta["escote"] == pytest.approx(21.43, abs=0.02)
    # La copa se compara contra la sisa MAS la holgura de copa declarada en las
    # costuras, no contra la sisa a secas: la copa tiene que ir mas larga que la sisa,
    # y esa diferencia es la que se reparte al coser (D115). Compararla contra la sisa
    # sola dejaba el test pidiendo una manga sin holgura.
    assert patron.meta["copa"] == pytest.approx(
        patron.meta["sisa_espalda"] + patron.meta["sisa_delantera"] + HOLGURA_COPA, abs=0.02
    )
    # El ancho de manga sale del brazo, no del largo de copa (D116): este cuerpo tiene
    # busto 87,5, asi que el brazo se re-deriva del busto (29,12) y el tubo queda en
    # (29,12 + 3,0) / 2 = 16,06 de media manga.
    assert patron.meta["biceps"] == pytest.approx(16.06, abs=0.02)


def test_molde_pollera_sobre_el_cuerpo_fbal() -> None:
    m = MedidasCuerpo.desde_talle("M").con_medidas(FBAL)
    patron = draft_pollera(m, "M")
    # La cinturilla da la vuelta entera sobre la cintura dibujada (los paneles van a
    # la mitad) mas 3 cm de cruce; el perimetro suma los dos lados de 8 cm (D073).
    from engine.corte.costuras import largo_borde

    dibujada = largo_borde(patron, "trasera", "cintura") + largo_borde(patron, "delantera", "cintura")
    assert patron.piece("cinturilla").outline.closed().length() == pytest.approx(
        2 * (2 * dibujada + 3.0 + 8.0), abs=0.05
    )
    assert patron.meta["objetivo_cadera"] == pytest.approx(96.2, abs=0.01)


def test_alto_escala_las_verticales_estimadas() -> None:
    base = MedidasCuerpo.desde_talle("M")
    alto = MedidasCuerpo.desde_talle("M", alto=180.0)
    factor = 180.0 / 168.0
    assert alto.alto == 180.0
    assert alto.cintura_al_suelo == pytest.approx(104.0 * factor)
    assert alto.cintura_a_cadera == pytest.approx(20.0 * factor)
    assert alto.nuca_a_cintura == pytest.approx(base.nuca_a_cintura * factor)
    # El tiro sale de la cintura por la formula de la fuente: no se escala.
    assert alto.tiro == pytest.approx(base.tiro)


def test_las_verticales_conservan_su_proporcion_con_la_altura() -> None:
    """Con altura, las tres verticales escalan por el mismo factor: el cuerpo no se deforma."""
    from engine.corte.medidas import ALTO_REFERENCIA, CABEZA_Y_CUELLO

    base = MedidasCuerpo.desde_talle("M")
    for altura in (150.0, 160.0, 175.0, 190.0):
        m = MedidasCuerpo.desde_talle("M", alto=altura)
        factor = altura / ALTO_REFERENCIA
        assert m.nuca_a_cintura == pytest.approx(base.nuca_a_cintura * factor)
        assert m.cintura_a_cadera == pytest.approx(base.cintura_a_cadera * factor)
        assert m.cintura_al_suelo == pytest.approx(base.cintura_al_suelo * factor)
    # El ancla de las verticales del motor: 41 + 104 + 23 = 168 con el busto de la
    # tabla en 88 (la formula de nuca a cintura da 41 justo ahi).
    justo = MedidasCuerpo.desde_talle("M").con_medidas({"busto": 88.0})
    assert justo.nuca_a_cintura + justo.cintura_al_suelo + CABEZA_Y_CUELLO == pytest.approx(
        ALTO_REFERENCIA, abs=0.01
    )


def test_con_medidas_toma_la_altura_y_respeta_lo_que_dio_la_persona() -> None:
    m = MedidasCuerpo.desde_talle("M").con_medidas({"alto": 160.0})
    assert m.cintura_al_suelo == pytest.approx(104.0 * 160.0 / 168.0)
    assert m.nuca_a_cintura == pytest.approx(
        MedidasCuerpo.desde_talle("M").nuca_a_cintura * 160.0 / 168.0
    )
    fijo = MedidasCuerpo.desde_talle("M").con_medidas({"alto": 160.0, "cintura_al_suelo": 100.0})
    assert fijo.cintura_al_suelo == pytest.approx(100.0)


def test_con_medidas_rechaza_altura_invalida() -> None:
    with pytest.raises(ValueError):
        MedidasCuerpo.desde_talle("M").con_medidas({"alto": 0.0})


@pytest.mark.parametrize("altura", [150.0, 168.0, 190.0])
def test_prendas_verifican_con_altura(altura: float) -> None:
    from engine.corte import draft_pantalon, draft_vestido

    m = MedidasCuerpo.desde_talle("M", alto=altura)
    for familia, patron in (
        ("remera", draft_remera(m, "M")),
        ("pollera", draft_pollera(m, "M")),
        ("vestido", draft_vestido(m, "M")),
        ("pantalon", draft_pantalon(m, "M")),
    ):
        report = verificar(patron)
        assert report.ok, (familia, altura, report.issues)


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("mido 1,70", 170.0),
        ("mido 1.65 y quiero una pollera", 165.0),
        ("remera de 175 cm de alto", 175.0),
        ("alto 160", 160.0),
    ],
)
def test_el_chat_entiende_la_altura(texto: str, esperado: float) -> None:
    from engine.corte.interprete import interpretar

    brief = interpretar(texto)
    assert brief.medidas.get("alto") == pytest.approx(esperado)
