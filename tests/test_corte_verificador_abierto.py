"""Invariantes nuevas del verificador: cobertura de bordes y forma de la costura.

- Cobertura: cada borde esta cosido una vez o declarado libre. Sin esto, una
  costura que falta no se nota (menos costuras son menos controles).
- Forma: dos bordes del mismo largo tienen que parecerse y entrar en la misma
  direccion. Sin esto, cualquier emparejamiento de bordes iguales pasa.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from engine.corte import MedidasCuerpo, draft_pantalon, draft_pollera, draft_remera, verificar
from engine.corte.costuras.vestido import LIBRES as LIBRES_VESTIDO
from engine.corte.verificar import UMBRAL_FORMA, _forma, _forma_por_tramo, orden_de_costura

TALLES = ("S", "M", "XL")


def _remera(talle: str = "M"):
    return draft_remera(MedidasCuerpo.desde_talle(talle), talle)


def _pollera(talle: str = "M"):
    return draft_pollera(MedidasCuerpo.desde_talle(talle), talle)


def _pantalon(talle: str = "M"):
    return draft_pantalon(MedidasCuerpo.desde_talle(talle), talle)


@pytest.mark.parametrize("talle", TALLES)
def test_todo_borde_queda_cosido_o_declarado_libre(talle: str) -> None:
    for patron in (_remera(talle), _pollera(talle), _pantalon(talle)):
        reporte = verificar(patron)
        assert reporte.ok, [(i.code, i.detail) for i in reporte.issues]
        assert patron.libres, f"{patron.familia}: no declara ningun borde libre"


def test_sacar_una_costura_se_detecta() -> None:
    patron = _remera()
    sin_hombro = replace(
        patron, seams=tuple(s for s in patron.seams if s.name != "hombro")
    )
    reporte = verificar(sin_hombro)
    assert not reporte.ok
    codigos = {i.code for i in reporte.issues}
    assert "borde_sin_declarar" in codigos
    # Los dos hombros (espalda y delantera) quedan sin declarar.
    assert sum(1 for i in reporte.issues if i.code == "borde_sin_declarar") == 2


def test_un_borde_cosido_y_libre_a_la_vez_se_detecta() -> None:
    patron = _pollera()
    costado = ("trasera", (7, 9))
    reporte = verificar(replace(patron, libres=(*patron.libres, costado)))
    assert any(i.code == "borde_dos_veces" for i in reporte.issues)


def test_forma_recto_contra_curvo_no_se_parece() -> None:
    patron = _remera()
    recto = (("espalda", (3, 4)),)  # costado: recta
    curvo = (("espalda", (2, 3)),)  # sisa: curva
    parecido, _ = _forma(patron, recto, curvo)
    assert parecido < UMBRAL_FORMA


def test_forma_dos_curvas_iguales_se_parecen() -> None:
    patron = _remera()
    parecido, alineacion = _forma(patron, (("espalda", (2, 3)),), (("delantera", (2, 3)),))
    assert parecido >= UMBRAL_FORMA
    assert alineacion >= 0.5


def test_el_vestido_declara_sus_libres() -> None:
    # El vestido no se arma aca (necesita manga y largo), pero su declaracion
    # tiene que cubrir las piezas del cuerpo y la falda.
    piezas = {b.pieza for b in LIBRES_VESTIDO}
    assert {"cuerpo_espalda", "cuerpo_delantera", "falda_trasera", "falda_delantera"} <= piezas


def test_forma_compuesta_sin_asignacion_posible() -> None:
    # La copa de la manga (43 cm) contra el bajo de la espalda (25,5 cm): no hay
    # forma de repartir el bajo para que cubra la copa, asi que no hay asignacion.
    patron = _remera()
    copa = next(s for s in patron.seams if s.name == "copa_sisa")
    parecido, _ = _forma_por_tramo(patron, copa.lado_a, (("espalda", (4, 5)),))
    assert parecido == 0.0


def test_orden_de_costura_de_la_copa() -> None:
    # La salida que consume el carril de simulacion: que tramo va con que tramo.
    patron = _remera()
    copa = next(s for s in patron.seams if s.name == "copa_sisa")
    orden = orden_de_costura(patron, copa)
    assert orden is not None
    assert len(orden) == 1
    tramo_a, tramos_b = orden[0]
    assert tramo_a == copa.lado_a[0]
    assert {pieza for pieza, _ in tramos_b} == {"espalda", "delantera"}
