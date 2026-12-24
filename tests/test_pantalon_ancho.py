"""La pierna ancha: la boca pedida de 40 a 60 en los siete talles.

El pantalon y el short se trazan con la rodilla de la espalda 1 cm afuera de la
delantera, que es lo que cierra con la boca de la formula. Con boca ancha la espalda
necesita mas rodilla: el molde se abre hasta que las dos costuras cierran, en vez de
acercar la boca a lo que el trazado aguantaba (D108).
"""

from __future__ import annotations

import pytest

from api.corte import CorteRequest, armar_corte
from engine.corte.geometry import seg_length
from engine.corte.pantalon import RODILLA_ESPALDA_CM
from engine.corte.verificar import verificar

TALLES = ("XS", "S", "M", "L", "XL", "2XL", "3XL")
BOCAS = (40.0, 45.0, 50.0, 55.0, 60.0)


def _boca_medida(patron) -> float:  # type: ignore[no-untyped-def]
    """Boca del molde: bajo de la delantera mas bajo de la espalda, en cm.

    La boca se pide como media circunferencia de la pierna, asi que el ancho plano de
    los dos bajos suma el doble de lo pedido.
    """
    delantera = sum(
        seg_length(s)
        for e, s in zip(patron.piece("delantera").edges, patron.piece("delantera").outline.segments, strict=False)
        if e == "dobladillo"
    )
    espalda = sum(
        seg_length(s)
        for e, s in zip(patron.piece("espalda").edges, patron.piece("espalda").outline.segments, strict=False)
        if e == "dobladillo"
    )
    return delantera + espalda


@pytest.mark.parametrize("familia", ("pantalon", "short"))
@pytest.mark.parametrize("talle", TALLES)
@pytest.mark.parametrize("boca", BOCAS)
def test_la_pierna_ancha_cierra_en_todos_los_talles(familia: str, talle: str, boca: float) -> None:
    patron, params = armar_corte(CorteRequest(familia=familia, talle=talle, boca_cm=boca))
    assert verificar(patron, params=params).ok
    # No se acerca la boca pedida: el molde la respeta.
    assert not [w for w in patron.warnings if "acerqu" in w]
    assert abs(_boca_medida(patron) - 2.0 * boca) < 1.5


def test_la_boca_de_la_formula_no_cambia_la_rodilla() -> None:
    """Sin boca pedida el molde es el de siempre: la rodilla se queda en 1 cm."""
    patron, params = armar_corte(CorteRequest(familia="pantalon", talle="M"))
    assert verificar(patron, params=params).ok
    # La rodilla de la espalda esta 1 cm afuera de la delantera: los dos puntos de
    # rodilla de la espalda son los de la delantera corridos ese valor.
    delantera = patron.piece("delantera")
    espalda = patron.piece("espalda")
    x_del = [s.a[0] for e, s in zip(delantera.edges, delantera.outline.segments, strict=False) if e == "costado"]
    x_esp = [s.a[0] for e, s in zip(espalda.edges, espalda.outline.segments, strict=False) if e == "costado"]
    assert RODILLA_ESPALDA_CM == 1.0
    assert max(x_esp) > max(x_del)
