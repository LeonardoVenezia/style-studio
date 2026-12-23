"""Mapa de costuras de remera y pollera.

El carril de simulacion arma la prenda a partir de este mapa: cada costura dice
que tramo de que pieza se cose con que tramo de cual otra. Estos tests fijan
las uniones que la prenda necesita y que antes no estaban declaradas (el tubo
de la manga y el cuello), para que no vuelvan a faltar.
"""

from __future__ import annotations

import pytest

from engine.corte import MedidasCuerpo, draft_pollera, draft_remera, verificar

FBAL = {"busto": 87.5, "cintura": 61.2, "cadera": 93.2}


def _largo(pat, lados):
    return sum(pat.piece(k).outline.sub_outline(*r).length() for k, r in lados)


@pytest.mark.parametrize("cuerpo", [FBAL, {"busto": 94.0, "cintura": 76.0, "cadera": 100.0}])
def test_remera_declara_todas_las_costuras(cuerpo: dict[str, float]) -> None:
    m = MedidasCuerpo.desde_talle("M").con_medidas(cuerpo)
    pat = draft_remera(m, "M")
    nombres = [s.name for s in pat.seams]
    assert nombres == [
        "hombro",
        "costado",
        "copa_sisa_espalda",
        "copa_sisa_delantera",
        "manga_tubo",
        "cuello_anillo",
        "cuello_escote",
    ]
    assert verificar(pat).ok


def test_tubo_de_la_manga_cierra_por_igual() -> None:
    m = MedidasCuerpo.desde_talle("M").con_medidas(FBAL)
    pat = draft_remera(m, "M")
    tubo = next(s for s in pat.seams if s.name == "manga_tubo")
    assert _largo(pat, tubo.lado_a) == pytest.approx(_largo(pat, tubo.lado_b), abs=0.01)


def test_cuello_entra_estirado_al_escote() -> None:
    """La tira mide el 85 % del escote entero, no de media prenda (D103).

    El escote dibujado es media prenda: se declara con `factor=2.0`, asi que la
    comparacion es vuelta entera contra vuelta entera.
    """
    m = MedidasCuerpo.desde_talle("M").con_medidas(FBAL)
    pat = draft_remera(m, "M")
    cuello = next(s for s in pat.seams if s.name == "cuello_escote")
    assert cuello.factor == 2.0
    rib = _largo(pat, cuello.lado_b)
    escote = _largo(pat, cuello.lado_a) * cuello.factor
    assert rib == pytest.approx(0.85 * escote, abs=0.01)
    assert cuello.ease_cm == pytest.approx(escote - rib, abs=0.01)


def test_pollera_costado_une_trasera_y_delantera() -> None:
    m = MedidasCuerpo.desde_talle("M").con_medidas(FBAL)
    pat = draft_pollera(m, "M")
    assert [s.name for s in pat.seams] == [
        "costado",
        "centro_trasero",
        "centro_delantero",
        "cintura_cinturilla",
    ]
    costado = pat.seams[0]
    assert costado.lado_a[0][0] == "trasera"
    assert costado.lado_b[0][0] == "delantera"
    # La holgura de cadera va toda al panel trasero: el costado trasero es algo mas largo.
    assert _largo(pat, costado.lado_a) - _largo(pat, costado.lado_b) == pytest.approx(
        -0.22, abs=0.05
    )


def test_mapa_de_costuras_del_vestido() -> None:
    """El mapa del vestido une cuerpo con falda y lista los centros de la falda."""
    from scripts.mapa_costuras import mapa

    m = MedidasCuerpo.desde_talle("M").con_medidas(FBAL)
    datos = mapa("vestido", m, "M")
    assert datos["verifica"] is True
    nombres = [c["nombre"] for c in datos["costuras"]]
    assert nombres == [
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
    cintura = next(c for c in datos["costuras"] if c["nombre"] == "cintura")
    assert {t["pieza"] for t in cintura["lado_a"]} == {"cuerpo_espalda", "cuerpo_delantera"}
    assert {t["pieza"] for t in cintura["lado_b"]} == {"falda_trasera", "falda_delantera"}
    uniones = [u["nombre"] for u in datos["uniones_no_verificadas"]]
    assert uniones == [
        "centro_doblado",
        "centro_trasero_falda",
        "centro_delantero_falda",
        "dobladillos",
    ]


def test_el_orden_de_costura_dice_si_hay_que_invertir() -> None:
    """El carril de 3D necesita emparejar por largo, no por altura: para eso
    tiene que saber si el lado B se recorre al reves que el A."""
    from engine.corte.buzo import draft_buzo
    from engine.corte.medidas import MedidasCuerpo
    from engine.corte.pantalon import draft_pantalon
    from engine.corte.pollera import draft_pollera
    from engine.corte.remera import draft_remera
    from engine.corte.short import draft_short
    from engine.corte.verificar import orden_de_costura, orden_de_costura_con_sentido

    medidas = MedidasCuerpo.desde_talle("S")
    for familia, draft in (
        ("pollera", draft_pollera),
        ("pantalon", draft_pantalon),
        ("short", draft_short),
        ("remera", draft_remera),
        ("buzo", draft_buzo),
    ):
        patron = draft(medidas, "S")
        for seam in patron.seams:
            con_sentido = orden_de_costura_con_sentido(patron, seam)
            # `orden_de_costura` sigue devolviendo exactamente lo mismo
            assert orden_de_costura(patron, seam) == (
                None if con_sentido is None else con_sentido[0]
            )
            if con_sentido is None:
                continue
            pares, invertido = con_sentido
            assert isinstance(invertido, bool), (familia, seam.name)
            # la asignacion cubre todos los tramos de los dos lados
            cubiertos_a = [a for a, _ in pares]
            cubiertos_b = [b for _, bs in pares for b in bs]
            assert len(cubiertos_a) == len(seam.lado_a), (familia, seam.name)
            assert len(cubiertos_b) == len(seam.lado_b), (familia, seam.name)
