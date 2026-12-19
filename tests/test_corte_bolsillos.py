"""Bolsillo de parche: pieza aparte, bordes libres y hoja que dice donde va (D080)."""

from __future__ import annotations

import pytest

from engine.corte import MedidasCuerpo, draft_pantalon, draft_pollera, verificar
from engine.corte.armado import instrucciones
from engine.corte.bolsillos import ALTO_CM, ANCHO_CM, BOLSILLOS


@pytest.mark.parametrize("donde", list(BOLSILLOS))
def test_la_pollera_verifica_con_bolsillos(donde: str) -> None:
    patron = draft_pollera(MedidasCuerpo.desde_talle("M"), "M", bolsillos=donde)
    report = verificar(patron)
    assert report.ok, [i.detail for i in report.issues]
    claves = [p.key for p in patron.pieces]
    if donde == "ninguno":
        assert not any(k.startswith("bolsillo") for k in claves)
    elif donde == "ambos":
        assert "bolsillo_delantero" in claves and "bolsillo_trasero" in claves
    else:
        assert f"bolsillo_{donde}" in claves


@pytest.mark.parametrize("donde", ["delantero", "trasero", "ambos"])
def test_el_pantalon_verifica_con_bolsillos(donde: str) -> None:
    patron = draft_pantalon(
        MedidasCuerpo.desde_talle("M"), "M", cintura_tipo="elastica", bolsillos=donde
    )
    assert verificar(patron).ok


def test_la_pieza_del_bolsillo_es_un_rectangulo_aparte() -> None:
    patron = draft_pollera(MedidasCuerpo.desde_talle("M"), "M", bolsillos="trasero")
    pieza = next(p for p in patron.pieces if p.key == "bolsillo_trasero")
    xs = [pt[0] for seg in pieza.outline.segments for pt in (seg.a, seg.b)]
    ys = [pt[1] for seg in pieza.outline.segments for pt in (seg.a, seg.b)]
    assert max(xs) - min(xs) == pytest.approx(ANCHO_CM)
    assert max(ys) - min(ys) == pytest.approx(ALTO_CM)
    assert pieza.cut == 2
    # arriba se dobla; los otros tres lados son costura
    assert pieza.edges[0] == "dobladillo"
    assert pieza.edges.count("costura") == 3


def test_la_hoja_dice_donde_va_y_como_se_cose() -> None:
    """Un molde que dibuja el bolsillo y no explica donde va no esta terminado."""
    patron = draft_pollera(MedidasCuerpo.desde_talle("M"), "M", bolsillos="ambos")
    ins = instrucciones(patron)
    pasos = " ".join(ins.pasos)
    assert "Bolsillo delantero" in pasos and "Bolsillo trasero" in pasos
    assert "cm del costado" in pasos and "bajo la cintura" in pasos
    assert "pespunteá" in pasos
    piezas = " ".join(ins.piezas)
    assert "Bolsillo (delantero)" in piezas and "Bolsillo (trasero)" in piezas


def test_bolsillo_desconocido_falla() -> None:
    with pytest.raises(ValueError):
        draft_pollera(MedidasCuerpo.desde_talle("M"), "M", bolsillos="cargo")


def test_el_tamano_y_la_altura_se_eligen() -> None:
    """14 x 16 y 4/7 cm son los valores por defecto, no lo unico que hay."""
    patron = draft_pollera(
        MedidasCuerpo.desde_talle("M"),
        "M",
        bolsillos="trasero",
        bolsillo_ancho=16,
        bolsillo_alto=18,
        bolsillo_bajo_cintura=9,
    )
    assert verificar(patron).ok
    pieza = next(p for p in patron.pieces if p.key == "bolsillo_trasero")
    xs = [pt[0] for seg in pieza.outline.segments for pt in (seg.a, seg.b)]
    ys = [pt[1] for seg in pieza.outline.segments for pt in (seg.a, seg.b)]
    assert max(xs) - min(xs) == pytest.approx(16.0)
    assert max(ys) - min(ys) == pytest.approx(18.0)
    # la hoja de armado usa la altura elegida, no el valor de la fuente
    assert "9 cm bajo la cintura" in " ".join(instrucciones(patron).pasos)


def test_la_vista_previa_nombra_los_bolsillos() -> None:
    """Salian como "bolsillo_delantero" crudo en la vista previa del molde."""
    from engine.corte.medidas import ParametrosCorte
    from engine.corte.svg import pattern_svg

    patron = draft_pollera(MedidasCuerpo.desde_talle("M"), "M", bolsillos="ambos")
    svg = pattern_svg(patron, params=ParametrosCorte())
    assert "Bolsillo (delantero)" in svg and "Bolsillo (trasero)" in svg
    assert "bolsillo_delantero" not in svg
