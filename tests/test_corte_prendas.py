"""Tests de las familias de corte: pollera, pantalon y remera.

Verifican las propiedades estructurales en todos los talles y valores
"golden" del talle M calculados a mano desde las formulas de la fuente
(gedwoods/BurdaStyle, adaptado de Aldrich; ver docs/fuentes.md).
"""

from __future__ import annotations

import pytest

from engine.corte import (
    MedidasCuerpo,
    draft_pantalon,
    draft_pollera,
    draft_remera,
    verificar,
)
from engine.corte.svg import pattern_svg

TALLES = ["XS", "S", "M", "L", "XL", "2XL", "3XL"]


@pytest.mark.parametrize("talle", TALLES)
def test_pollera_verifica(talle: str) -> None:
    m = MedidasCuerpo.desde_talle(talle)
    report = verificar(draft_pollera(m, talle=talle))
    assert report.ok, report.issues


@pytest.mark.parametrize("talle", TALLES)
def test_pantalon_verifica(talle: str) -> None:
    m = MedidasCuerpo.desde_talle(talle)
    report = verificar(draft_pantalon(m, talle=talle))
    assert report.ok, report.issues


@pytest.mark.parametrize("talle", TALLES)
def test_remera_verifica(talle: str) -> None:
    m = MedidasCuerpo.desde_talle(talle)
    report = verificar(draft_remera(m, talle=talle))
    assert report.ok, report.issues


def test_pollera_golden_m() -> None:
    m = MedidasCuerpo.desde_talle("M")
    pat = draft_pollera(m, talle="M")
    # Fuente paso 1: ancho medio patron = cadera/2 + holgura/2 = 51,5.
    assert pat.meta["ancho_cadera_trasera"] + pat.meta["ancho_cadera_delantera"] == pytest.approx(
        51.5
    )
    # Paso 6: costado a cadera/4 + holgura/2 desde el centro trasero.
    assert pat.meta["ancho_cadera_trasera"] == pytest.approx(26.5)
    # Paso 7: punto J de cintura trasera en cintura/4 + 4,25.
    trasera = pat.piece("trasera")
    assert trasera.outline.start == pytest.approx((0.0, 0.0))
    # Cinturilla: cintura + holgura + extension 3.
    cinturilla = pat.piece("cinturilla")
    assert cinturilla.outline.length() == pytest.approx(2 * (76 + 1 + 3) + 16)


def test_pantalon_golden_m() -> None:
    m = MedidasCuerpo.desde_talle("M")
    pat = draft_pantalon(m, talle="M")
    # Paso 2: tiro = 0,175 * cintura + 15,4 = 28,7.
    assert pat.meta["tiro"] == pytest.approx(28.7)
    # Paso 13: boca = 0,125 * cintura + 13 = 22,5.
    assert pat.meta["boca"] == pytest.approx(22.5)
    # Cadera total = cadera + holgura (delantera +1, espalda +3 por lado).
    total = pat.meta["cadera_delantera"] + pat.meta["cadera_espalda"]
    assert total == pytest.approx(100 / 2 + 2.0)


def test_remera_golden_m() -> None:
    m = MedidasCuerpo.desde_talle("M")
    pat = draft_remera(m, talle="M")
    # La copa mide exactamente la suma de sisas (resuelto por biseccion).
    assert pat.meta["copa"] == pytest.approx(
        pat.meta["sisa_espalda"] + pat.meta["sisa_delantera"], abs=0.05
    )
    # Ancho de cuarto de patron: (busto + holgura) / 4.
    delantera = pat.piece("delantera")
    hem = delantera.outline.segments[4]
    assert abs(hem.b[0] - hem.a[0]) == pytest.approx((94 + 8) / 4)
    # Escote delantero mas profundo que el trasero.
    assert pat.meta["escote"] > 2 * 7.5


@pytest.mark.parametrize("familia", ["pollera", "pantalon", "remera"])
def test_svg_valido(familia: str) -> None:
    import xml.etree.ElementTree as ET

    m = MedidasCuerpo.desde_talle("M")
    draft = {"pollera": draft_pollera, "pantalon": draft_pantalon, "remera": draft_remera}[familia]
    svg = pattern_svg(draft(m, talle="M"))
    ET.fromstring(svg)
    assert "<svg" in svg and "</svg>" in svg


def test_remera_medidas_personalizadas() -> None:
    m = MedidasCuerpo.desde_talle("M").con(busto=110.0)
    pat = draft_remera(m, talle="M")
    report = verificar(pat)
    assert report.ok, report.issues
    delantera = pat.piece("delantera")
    hem = delantera.outline.segments[4]
    assert abs(hem.b[0] - hem.a[0]) == pytest.approx((110 + 8) / 4)
