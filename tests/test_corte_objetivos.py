"""Cadera y largos como objetivos declarados (D109).

Los objetivos se miden sobre la geometria dibujada, no sobre la formula que la
trazo. Estos tests fijan las tres cosas que eso tiene que cumplir:

- la cadera mide lo que da la vuelta al cuerpo, desde la linea central de cada
  pieza hasta su costado (no el borde mas salido: la curva del tiro sobresale);
- el largo mide la prenda de la cintura al bajo, sobre el centro;
- la matriz exige que pollera, pantalon, short y vestido los declaren.
"""

from __future__ import annotations

import itertools
from dataclasses import replace

import pytest

from api.corte import CorteRequest, armar_corte
from engine.corte.geometry import seg_points
from engine.corte.matriz import OBJETIVOS_OBLIGATORIOS, casos_base, revisar
from engine.corte.objetivos import medir_objetivo
from engine.corte.patron import MedidaObjetivo
from engine.sizes import BODY_SIZES

TALLES = ("XS", "S", "M", "L", "XL", "2XL", "3XL")
CON_CADERA = ("pollera", "pantalon", "short", "vestido")


def _patron(familia: str, talle: str = "M", **pedido: object):  # type: ignore[no-untyped-def]
    patron, params = armar_corte(CorteRequest(familia=familia, talle=talle, **pedido))
    return patron, params


def _objetivo(patron, nombre: str) -> MedidaObjetivo:  # type: ignore[no-untyped-def]
    for obj in patron.objetivos:
        if obj.name == nombre:
            return obj
    raise AssertionError(f"{patron.familia} no declara el objetivo {nombre}")


def _fondo_en(pieza, x: float) -> float:  # type: ignore[no-untyped-def]
    """y mas bajo del contorno en la vertical x, medido aparte de `objetivos.py`."""
    ys: list[float] = []
    for seg in pieza.outline.closed().segments:
        puntos = seg_points(seg, 600)
        for a, b in itertools.pairwise(puntos):
            if (a[0] - x) * (b[0] - x) <= 0 and abs(b[0] - a[0]) > 1e-12:
                t = (x - a[0]) / (b[0] - a[0])
                if 0.0 <= t <= 1.0:
                    ys.append(a[1] + t * (b[1] - a[1]))
    return max(ys)


def test_la_cadera_mide_la_vuelta_entera_del_cuerpo() -> None:
    patron, _ = _patron("pollera")
    obj = _objetivo(patron, "cadera")
    assert obj.modo == "ancho"
    assert obj.factor == 2.0  # los paneles van dibujados a la mitad
    # La cadera del talle M mas la holgura de la fuente (+3 cm).
    assert obj.objetivo_cm == BODY_SIZES["M"].hip_cm + 3.0
    assert abs(medir_objetivo(patron, obj) - obj.objetivo_cm) < 1e-6


@pytest.mark.parametrize("familia", CON_CADERA)
@pytest.mark.parametrize("talle", TALLES)
def test_cadera_y_largo_cierran_en_los_siete_talles(familia: str, talle: str) -> None:
    patron, _ = _patron(familia, talle)
    for nombre in OBJETIVOS_OBLIGATORIOS[familia]:
        obj = _objetivo(patron, nombre)
        medido = medir_objetivo(patron, obj)
        assert abs(medido - obj.objetivo_cm) <= obj.tolerancia_cm, f"{nombre}: {medido}"


def test_el_largo_de_la_pollera_es_de_la_cintura_al_bajo() -> None:
    patron, _ = _patron("pollera", largo=85.0)
    obj = _objetivo(patron, "largo")
    assert obj.modo == "largo"
    assert medir_objetivo(patron, obj) == pytest.approx(85.0)
    # El centro del delantero mide lo mismo que el objetivo: el bajo no se movio.
    delantera = patron.piece("delantera")
    assert _fondo_en(delantera, max(p[0] for p in delantera.outline.points())) == pytest.approx(
        85.0
    )


def test_el_largo_del_vestido_es_el_de_la_falda() -> None:
    patron, _ = _patron("vestido", largo=110.0)
    obj = _objetivo(patron, "largo")
    assert obj.objetivo_cm == 110.0
    assert medir_objetivo(patron, obj) == pytest.approx(110.0)
    # El vestido entero mide ademas el cuerpo: el largo pedido es el de la falda.
    assert patron.meta["largo_cuerpo"] > 30.0


def test_el_pantalon_respeta_el_largo_pedido() -> None:
    """Antes el `largo` del pedido se ignoraba en el pantalon y salia el del talle."""
    patron, _ = _patron("pantalon", largo=95.0)
    obj = _objetivo(patron, "largo")
    assert obj.objetivo_cm == 95.0
    assert medir_objetivo(patron, obj) == pytest.approx(95.0)
    # El bajo del delantero cae a 95 cm del borde de la cintura (y=0).
    assert _fondo_en(patron.piece("delantera"), 0.0) == pytest.approx(95.0)


def test_la_cadera_del_pantalon_no_cuenta_la_curva_del_tiro() -> None:
    """El borde mas salido de la espalda en la cadera es la curva del tiro.

    Contarla daria 2,6 cm de mas en el talle M: por eso la cadera se mide desde la
    linea central de la pieza y no desde el extremo de su contorno.
    """
    patron, _ = _patron("pantalon")
    obj = _objetivo(patron, "cadera")
    medido = medir_objetivo(patron, obj)
    assert medido == pytest.approx(BODY_SIZES["M"].hip_cm + 4.0)
    espalda = patron.piece("espalda")
    # El contorno entero a la altura de la cadera es mas ancho que la cadera.
    xs: list[float] = []
    for seg in espalda.outline.closed().segments:
        puntos = seg_points(seg, 600)
        for a, b in itertools.pairwise(puntos):
            if (a[1] - 20.0) * (b[1] - 20.0) <= 0 and abs(b[1] - a[1]) > 1e-12:
                t = (20.0 - a[1]) / (b[1] - a[1])
                if 0.0 <= t <= 1.0:
                    xs.append(a[0] + t * (b[0] - a[0]))
    # La mitad que le toca a la espalda es cadera/4 + 3/8 de la holgura (26,5 cm).
    assert max(xs) - min(xs) == pytest.approx(27.8, abs=0.1)


def test_el_short_declara_el_largo_que_dibuja() -> None:
    """Deuda declarada en D109: el bajo se dibuja a `tiro + largo`.

    Un short pedido con largo 45 mide 71,7 cm de cintura al bajo en el talle M,
    porque el bloque del pantalon no cierra con una pierna corta. El objetivo
    declara lo que el molde dibuja; cuando se resuelva el trazado, este test
    cambia con el banco.
    """
    patron, _ = _patron("short", largo=45.0)
    obj = _objetivo(patron, "largo")
    assert medir_objetivo(patron, obj) == pytest.approx(45.0 + patron.meta["tiro"])


def test_los_volados_declaran_cintura_y_largo() -> None:
    patron, _ = _patron("pollera", volados=3)
    cintura = _objetivo(patron, "cintura")
    largo = _objetivo(patron, "largo")
    # La cinturilla trae 3 cm de cruce del cierre: van declarados como constante.
    assert cintura.constante_cm == -3.0
    assert medir_objetivo(patron, cintura) == pytest.approx(cintura.objetivo_cm)
    # El largo terminado es la suma de los niveles mas el ancho de la cinturilla.
    assert medir_objetivo(patron, largo) == pytest.approx(70.0)


def test_la_matriz_exige_los_objetivos_de_cada_familia() -> None:
    patron, params = _patron("pollera")
    sin_cadera = replace(
        patron, objetivos=tuple(o for o in patron.objetivos if o.name != "cadera")
    )
    fallas = revisar(casos_base()[2], sin_cadera, params)
    assert any("no declara cadera" in falla for falla in fallas)


def test_un_modo_de_objetivo_desconocido_no_se_mide_en_silencio() -> None:
    patron, _ = _patron("pollera")
    raro = replace(_objetivo(patron, "cadera"), modo="perimetro")
    with pytest.raises(ValueError, match="modo de objetivo desconocido"):
        medir_objetivo(patron, raro)
