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
    assert patron.meta["copa"] == pytest.approx(41.61, abs=0.02)
    assert patron.meta["biceps"] == pytest.approx(15.17, abs=0.02)


def test_molde_pollera_sobre_el_cuerpo_fbal() -> None:
    m = MedidasCuerpo.desde_talle("M").con_medidas(FBAL)
    patron = draft_pollera(m, "M")
    assert patron.piece("cinturilla").outline.closed().length() == pytest.approx(
        2 * (65.2 + 8.0), abs=0.05
    )
    assert patron.meta["objetivo_cadera"] == pytest.approx(96.2, abs=0.01)
