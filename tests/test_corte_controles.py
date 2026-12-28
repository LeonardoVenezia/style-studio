"""Controles geometricos objetivos: lineas dentro de la pieza, sin cruces, forma de remera."""

from dataclasses import replace

import pytest

from engine.corte import MedidasCuerpo, draft_pantalon, draft_pollera, draft_remera
from engine.corte.controles import autointersecciones
from engine.corte.prendas.remera import metricas_remera
from engine.corte.verificar import verificar

TALLES = ("XS", "S", "M", "L", "XL", "2XL", "3XL")


@pytest.mark.parametrize("talle", TALLES)
@pytest.mark.parametrize("draft", [draft_pollera, draft_pantalon, draft_remera])
def test_todos_los_talles_pasan_los_controles(draft, talle) -> None:  # type: ignore[no-untyped-def]
    rep = verificar(draft(MedidasCuerpo.desde_talle(talle), talle))
    assert rep.ok, [(i.code, i.detail) for i in rep.issues]


def test_detecta_contorno_cruzado() -> None:
    lazo = [(0.0, 0.0), (4.0, 4.0), (4.0, 0.0), (0.0, 4.0)]
    assert autointersecciones(lazo) == 1
    assert autointersecciones([(0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0)]) == 0


def test_detecta_hilo_fuera_de_la_pieza() -> None:
    pat = draft_remera(MedidasCuerpo.desde_talle("M"), "M")
    deli = pat.piece("delantera")
    mal = replace(deli, grainline=((2.0, 1.0), (2.0, 50.0)))  # arranca sobre el escote
    pat2 = replace(pat, pieces=(pat.piece("espalda"), mal, pat.piece("manga"), pat.piece("cuello")))
    codigos = {i.code for i in verificar(pat2).issues}
    assert "hilo_fuera" in codigos


def test_detecta_pinza_fuera_de_la_pieza() -> None:
    pat = draft_pollera(MedidasCuerpo.desde_talle("M"), "M")
    t = pat.piece("trasera")
    d = t.darts[0]
    mal = replace(t, darts=(replace(d, apex=(d.apex[0], -30.0)), *t.darts[1:]))
    pat2 = replace(pat, pieces=tuple(mal if p.key == "trasera" else p for p in pat.pieces))
    assert "pinza_fuera" in {i.code for i in verificar(pat2).issues}


def test_detecta_piezas_superpuestas_no_aplica_en_empaquetado_normal() -> None:
    pat = draft_pantalon(MedidasCuerpo.desde_talle("M"), "M")
    assert "piezas_superpuestas" not in {i.code for i in verificar(pat).issues}


def test_forma_remera_estandar_en_talle_m() -> None:
    m = metricas_remera(draft_remera(MedidasCuerpo.desde_talle("M"), "M"))
    assert m["escote_angulo_doblez"] < 1.0  # sale horizontal del doblez
    assert m["escote_hombro_angulo"] == pytest.approx(90.0, abs=1.0)  # esquina limpia
    assert 8.0 <= m["hombro_pendiente"] <= 25.0
    assert m["escote_caida_delantera"] > m["escote_caida_espalda"] + 2.0
    assert 0.45 <= m["copa_sobre_sisa"] <= 0.70
    assert m["sisa_monotona"] == 1.0
    assert m["ancho_dif"] == 0.0 and m["largo_dif"] == 0.0

def test_pieza_sin_etiquetas_sigue_controlando_pinza_e_hilo() -> None:
    # Sin etiquetas de borde no se puede calcular el contorno de corte, y ese control
    # se declara no aplicable. La pinza y el hilo se miden contra la linea de costura,
    # asi que se siguen controlando: un return temprano los dejaba sin cobertura.
    pat = draft_pollera(MedidasCuerpo.desde_talle("M"), "M")
    trasera = pat.piece("trasera")
    d = trasera.darts[0]
    ciega = replace(
        trasera,
        edges=(),
        darts=(replace(d, apex=(d.apex[0], -30.0)), *trasera.darts[1:]),
        grainline=((200.0, 0.0), (200.0, 60.0)),
    )
    pat2 = replace(
        pat,
        pieces=tuple(ciega if p.key == "trasera" else replace(p, edges=()) for p in pat.pieces),
        # Los objetivos se miden sobre bordes con nombre (costado a tal altura): sin
        # etiquetas no aplican, y aca se esta midiendo el control de la pieza.
        objetivos=(),
    )
    rep = verificar(pat2)
    codigos = {i.code for i in rep.issues}
    assert "pinza_fuera" in codigos
    assert "hilo_fuera" in codigos
    assert "linea_cruzada" not in codigos
    assert "linea_cruzada" in {i.code for i in rep.no_aplicables}
