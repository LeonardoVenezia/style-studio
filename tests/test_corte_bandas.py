"""Las bandas que dan la vuelta al cuerpo miden el factor sobre la prenda entera.

El molde dibuja media prenda: un escote, un bajo, una sisa son medios contornos.
Una banda (la tira de cuello, la cinturilla del buzo) da la vuelta entera, asi que
su largo es el factor declarado sobre el perimetro completo. Compararla contra
media pieza sin el x2 fue el bug que dejo el cuello a la mitad (D103): el
verificador no lo veia porque comparaba mitad contra mitad.
"""

from __future__ import annotations

import pytest

from engine.corte.buzo import draft_buzo
from engine.corte.costuras import largo_borde
from engine.corte.medidas import MedidasCuerpo
from engine.corte.remera import draft_remera
from engine.corte.verificar import verificar
from engine.corte.vestido import draft_vestido

TALLES = ("XS", "S", "M", "L", "XL", "3XL")


def _banda(patron, pieza: str) -> float:
    """El lado largo de la banda, en cm."""
    return patron.piece(pieza).outline.sub_outline(0, 1).length()


@pytest.mark.parametrize("talle", TALLES)
def test_la_tira_de_cuello_rodea_el_escote_entero(talle: str) -> None:
    m = MedidasCuerpo.desde_talle(talle)
    for patron, pieza in (
        (draft_remera(m, talle), "cuello"),
        (draft_buzo(m, talle), "cuello"),
        (draft_vestido(m, talle), "cuello"),
    ):
        # el escote dibujado es media prenda: la vuelta entera es el doble
        escote = 2.0 * (
            largo_borde(patron, patron.pieces[0].key, "cuello")
            + largo_borde(patron, patron.pieces[1].key, "cuello")
        )
        assert _banda(patron, pieza) == pytest.approx(0.85 * escote, abs=0.02)


@pytest.mark.parametrize("talle", TALLES)
def test_la_cinturilla_del_buzo_rodea_el_bajo_entero(talle: str) -> None:
    patron = draft_buzo(MedidasCuerpo.desde_talle(talle), talle)
    bajo = 2.0 * (
        largo_borde(patron, "espalda", "dobladillo") + largo_borde(patron, "delantera", "dobladillo")
    )
    assert _banda(patron, "cinturilla") == pytest.approx(0.90 * bajo, abs=0.02)


@pytest.mark.parametrize("talle", TALLES)
def test_la_banda_declara_la_vuelta_entera_en_la_costura(talle: str) -> None:
    """El lado del cuerpo va con `factor=2.0`: la comparacion es entera contra entera."""
    m = MedidasCuerpo.desde_talle(talle)
    remera = {s.name: s for s in draft_remera(m, talle).seams}
    buzo = {s.name: s for s in draft_buzo(m, talle).seams}
    vestido = {s.name: s for s in draft_vestido(m, talle).seams}
    assert remera["cuello_escote"].factor == 2.0
    assert buzo["cuello_escote"].factor == 2.0
    assert vestido["cuello_escote"].factor == 2.0
    assert buzo["cinturilla_cuerpo"].factor == 2.0


@pytest.mark.parametrize("talle", TALLES)
def test_los_moldes_con_banda_siguen_verificando(talle: str) -> None:
    m = MedidasCuerpo.desde_talle(talle)
    for patron in (draft_remera(m, talle), draft_buzo(m, talle), draft_vestido(m, talle)):
        reporte = verificar(patron)
        assert reporte.ok, reporte.issues
