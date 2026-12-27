from __future__ import annotations

import xml.etree.ElementTree as ET
from itertools import product

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from engine.garments import (
    ImpossibleProportionsError,
    generate,
)
from engine.gauge import Gauge
from engine.ir import Pattern
from engine.simulator import simulate
from engine.sizes import BODY_SIZES
from engine.spec import (
    BodyLength,
    Category,
    Construction,
    Fit,
    GarmentSpec,
    Neckline,
    PatternParams,
    SleeveLength,
    Technique,
    YarnWeight,
)
from engine.text import render_pattern_text
from render.pdf import render_pattern_pdf
from render.schematic import render_raglan_schematic_svg


def base_spec(**overrides: object) -> GarmentSpec:
    data: dict[str, object] = {
        "categoria": Category.PULLOVER,
        "tecnica": Technique.NEEDLES,
        "construccion": Construction.RAGLAN_TOP_DOWN,
    }
    data.update(overrides)
    return GarmentSpec(**data)  # type: ignore[arg-type]


def counts(pattern: Pattern) -> dict[str, tuple[int, int]]:
    return {
        section.id: (section.start_stitches, section.end_stitches) for section in pattern.sections
    }


def measurement(pattern: Pattern, key: str) -> float:
    for item in pattern.measurements:
        if item.key == key:
            return item.value_cm
    raise KeyError(key)


def test_golden_size_m() -> None:
    pattern = generate(base_spec(), PatternParams(talla="M"))
    assert simulate(pattern).ok
    # Conteos de la curva comercial de D111: la M tiene busto 92 de cuerpo (no 94),
    # sisa 21,4 y espalda 35,4 (engine/curvas/talles-en-13402-3-mujer.json). El canesu
    # reparte esos puntos y por eso el cuerpo arranca en 196 y no en 200.
    assert counts(pattern) == {
        "neckband": (84, 84),
        "yoke": (84, 328),
        "body": (196, 216),
        "hem": (216, 216),
        "sleeve_left": (76, 40),
        "cuff_left": (40, 40),
        "sleeve_right": (76, 40),
        "cuff_right": (40, 40),
    }
    # Profundidad de canesu = sisa de la tabla (21,4) + 4 cm (docs/fuentes.md); 25,33
    # es el redondeo a vueltas. Contorno terminado = 92 de cuerpo + la holgura del
    # talle, y el largo de cuerpo es el de la curva (57,0).
    assert measurement(pattern, "yoke_depth") == pytest.approx(25.4, abs=0.3)
    assert measurement(pattern, "bust") == pytest.approx(98.2, abs=0.5)
    assert measurement(pattern, "body_length") == pytest.approx(57.0, abs=0.1)
    assert measurement(pattern, "sleeve_length") == pytest.approx(57.8, abs=0.3)
    assert pattern.materials.grams is not None
    assert pattern.materials.grams > 100
    assert pattern.materials.needle_mm == pytest.approx(4.0)


@pytest.mark.parametrize(
    ("size", "weight", "fit"),
    list(product(BODY_SIZES, YarnWeight, Fit)),
)
def test_all_sizes_weights_and_fits_simulate(size: str, weight: YarnWeight, fit: Fit) -> None:
    spec = base_spec(ajuste=fit)
    pattern = generate(spec, PatternParams(talla=size, peso_hilo=weight))
    report = simulate(pattern)
    assert report.ok, [issue.message for issue in report.issues]
    assert pattern.meta.size == size


@pytest.mark.parametrize(
    "neckline",
    [
        Neckline.CREW,
        Neckline.V_NECK,
        Neckline.BOAT,
        Neckline.TURTLENECK,
        Neckline.FUNNEL,
        Neckline.SQUARE,
    ],
)
@pytest.mark.parametrize("body_length", list(BodyLength))
@pytest.mark.parametrize(
    "sleeve_length",
    [SleeveLength.SHORT, SleeveLength.THREE_QUARTER, SleeveLength.LONG],
)
def test_length_and_neckline_variants_simulate(
    neckline: Neckline, body_length: BodyLength, sleeve_length: SleeveLength
) -> None:
    spec = base_spec(escote=neckline, largo_cuerpo=body_length, largo_manga=sleeve_length)
    pattern = generate(spec, PatternParams(talla="M"))
    report = simulate(pattern)
    assert report.ok, [issue.message for issue in report.issues]
    expected = {
        BodyLength.CROPPED: 43.0,
        BodyLength.WAIST: 48.0,
        BodyLength.HIP: 58.0,
        BodyLength.TUNIC: 66.0,
        BodyLength.LONG: 73.0,
    }
    assert measurement(pattern, "body_length") == pytest.approx(expected[body_length], abs=1.0)


def test_sleeveless_raglan_goes_to_set_in_and_says_so() -> None:
    pattern = generate(base_spec(largo_manga=SleeveLength.SLEEVELESS), PatternParams(talla="M"))
    assert pattern.meta.family == "set_in"
    assert "approx_sleeveless" in {w.code for w in pattern.warnings}
    assert simulate(pattern).ok


def test_gloves_are_approximated_as_mittens_and_say_so() -> None:
    pattern = generate(
        GarmentSpec(categoria=Category.GLOVES, tecnica=Technique.NEEDLES),
        PatternParams(),
    )
    assert pattern.meta.family == "mittens"
    assert "approx_gloves" in {w.code for w in pattern.warnings}
    assert simulate(pattern).ok


def test_crochet_pullover_has_its_own_family() -> None:
    pattern = generate(
        GarmentSpec(categoria=Category.PULLOVER, tecnica=Technique.CROCHET),
        PatternParams(),
    )
    assert pattern.meta.family == "crochet_pullover"
    assert simulate(pattern).ok


def test_custom_measurements_are_used() -> None:
    params = PatternParams(talla="M", medidas_cm={"bust": 110.0, "body_length": 65.0})
    pattern = generate(base_spec(), params)
    assert simulate(pattern).ok
    assert measurement(pattern, "bust") == pytest.approx(116.0, abs=2.5)
    assert measurement(pattern, "body_length") == pytest.approx(65.0, abs=1.0)


def test_text_svg_and_pdf_are_generated() -> None:
    pattern = generate(base_spec(), PatternParams(talla="M"))
    text_es = render_pattern_text(pattern)
    text_en = render_pattern_text(pattern, lang="en")
    assert "M" in text_es
    assert "216" in text_es
    assert "Sleeve" in text_en or "sleeve" in text_en
    assert "Canesú" in text_es

    svg = render_raglan_schematic_svg(pattern)
    root = ET.fromstring(svg)
    assert root.tag.endswith("svg")

    pdf = render_pattern_pdf(pattern)
    assert pdf.startswith(b"%PDF")


def test_generation_is_deterministic() -> None:
    spec = base_spec(escote=Neckline.V_NECK, largo_manga=SleeveLength.THREE_QUARTER)
    params = PatternParams(talla="L", peso_hilo=YarnWeight.WORSTED)
    first = generate(spec, params)
    second = generate(spec, params)
    assert counts(first) == counts(second)
    assert render_pattern_text(first) == render_pattern_text(second)


@given(
    size=st.sampled_from(list(BODY_SIZES)),
    stitches=st.floats(min_value=8.0, max_value=40.0),
    rows=st.floats(min_value=10.0, max_value=50.0),
    fit=st.sampled_from(list(Fit)),
    body_length=st.sampled_from(list(BodyLength)),
    sleeve_length=st.sampled_from(
        [SleeveLength.SHORT, SleeveLength.THREE_QUARTER, SleeveLength.LONG]
    ),
    neckline=st.sampled_from([Neckline.CREW, Neckline.V_NECK, Neckline.BOAT, Neckline.TURTLENECK]),
)
@settings(
    max_examples=120,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow],
)
def test_property_generated_patterns_always_simulate(
    size: str,
    stitches: float,
    rows: float,
    fit: Fit,
    body_length: BodyLength,
    sleeve_length: SleeveLength,
    neckline: Neckline,
) -> None:
    spec = base_spec(
        ajuste=fit,
        largo_cuerpo=body_length,
        largo_manga=sleeve_length,
        escote=neckline,
    )
    params = PatternParams(
        talla=size,
        densidad=Gauge(stitches_per_10cm=stitches, rows_per_10cm=rows),
    )
    try:
        pattern = generate(spec, params)
    except ImpossibleProportionsError as error:
        assert error.key in {"error.impossible_proportions", "error.unsupported_sleeve"}
        return
    report = simulate(pattern)
    assert report.ok, [issue.message for issue in report.issues]
