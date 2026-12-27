from __future__ import annotations

from itertools import product

import pytest

from engine.garments import generate
from engine.simulator import simulate
from engine.sizes import BODY_SIZES
from engine.spec import (
    BodyLength,
    Category,
    Construction,
    Fit,
    GarmentSpec,
    PatternParams,
    SleeveLength,
    Technique,
    YarnWeight,
)
from engine.text import render_pattern_text
from render.pdf import render_pattern_pdf
from render.schematic import render_schematic_svg


def set_in_spec(**updates) -> GarmentSpec:
    base = GarmentSpec(
        categoria=Category.PULLOVER,
        tecnica=Technique.NEEDLES,
        construccion=Construction.SET_IN_SLEEVE,
    )
    return base.model_copy(update=updates)


def test_set_in_golden_size_m() -> None:
    pattern = generate(set_in_spec(), PatternParams(talla="M"))
    report = simulate(pattern)
    assert report.ok, [issue.message for issue in report.errors]
    assert pattern.meta.family == "set_in"
    counts = {
        section.id: (section.start_stitches, section.end_stitches) for section in pattern.sections
    }
    # Talle M de la curva comercial de D111 (engine/curvas/talles-en-13402-3-mujer.json):
    # busto 92 de cuerpo, sisa 21,4, espalda 35,4 y cuello 38. Con DK 22 x 30 eso da
    # 78 pts de espalda (35,4 cm), copa que termina en 20 pts, y el delantero con escote
    # redondo: 16 pts centrales y cada hombro con 18 pts ((78 - 42) / 2). El cuello se
    # teje aparte: 100 pts de banda.
    assert counts == {
        "back": (0, 78),
        "front": (0, 52),
        "neck_right": (26, 18),
        "neck_left": (26, 18),
        "cuff_left": (0, 40),
        "sleeve_left": (40, 20),
        "cuff_right": (0, 40),
        "sleeve_right": (40, 20),
        "neck_band": (0, 100),
    }
    # El ancho de espalda no lo fija la norma (que da busto, cintura y cadera): sale de
    # la formula del motor, espalda = 34,4 + 0,25 * (busto - 88) = 35,4 en la M, y la
    # sisa de la misma tabla es 21,4. Ver docs/fuentes.md y D111.
    measures = {m.key: m.value_cm for m in pattern.measurements}
    assert measures["cross_back"] == pytest.approx(35.4, abs=0.3)
    assert measures["armhole"] == pytest.approx(21.4, abs=0.5)


@pytest.mark.parametrize(
    ("size", "weight", "fit"),
    list(product(BODY_SIZES, YarnWeight, Fit)),
)
def test_set_in_combinations_simulate(size: str, weight: YarnWeight, fit: Fit) -> None:
    pattern = generate(
        set_in_spec(ajuste=fit),
        PatternParams(talla=size, peso_hilo=weight),
    )
    report = simulate(pattern)
    assert report.ok, [issue.message for issue in report.errors]


@pytest.mark.parametrize(
    ("body_length", "sleeve_length"),
    [
        (BodyLength.CROPPED, SleeveLength.SHORT),
        (BodyLength.HIP, SleeveLength.THREE_QUARTER),
        (BodyLength.TUNIC, SleeveLength.LONG),
        (BodyLength.LONG, SleeveLength.LONG),
    ],
)
def test_set_in_variants_simulate(body_length: BodyLength, sleeve_length: SleeveLength) -> None:
    pattern = generate(
        set_in_spec(largo_cuerpo=body_length, largo_manga=sleeve_length),
        PatternParams(talla="M"),
    )
    report = simulate(pattern)
    assert report.ok, [issue.message for issue in report.errors]


def test_set_in_sleeveless_has_armhole_bands() -> None:
    pattern = generate(set_in_spec(largo_manga=SleeveLength.SLEEVELESS), PatternParams(talla="M"))
    assert simulate(pattern).ok
    assert not any(s.id.startswith("sleeve") for s in pattern.sections)


def test_set_in_text_svg_and_pdf() -> None:
    pattern = generate(set_in_spec(), PatternParams(talla="M"))
    text = render_pattern_text(pattern, lang="es")
    assert "Montar" in text
    assert "Copa de manga" in text
    svg = render_schematic_svg(pattern)
    assert "<svg" in svg
    pdf = render_pattern_pdf(pattern)
    assert pdf.startswith(b"%PDF")
