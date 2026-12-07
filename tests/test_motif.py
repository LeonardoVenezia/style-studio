"""Capa de diseno: motivos radiales de crochet descriptos por bandas."""

from __future__ import annotations

import re

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from engine.document import build_document
from engine.garments import generate
from engine.simulator import simulate
from engine.spec import (
    Category,
    Colorwork,
    ColorworkType,
    GarmentSpec,
    MotifBand,
    MotifDesign,
    MotifShape,
    MotifStitch,
    PatternParams,
    Technique,
    YarnWeight,
)
from engine.stitches.kinds import StitchKind
from engine.text import render_document_text
from render.pdf import render_pattern_pdf
from render.schematic import render_schematic_svg


def motif_spec(design: MotifDesign, category: Category = Category.GRANNY_SQUARE) -> GarmentSpec:
    return GarmentSpec(
        categoria=category,
        tecnica=Technique.CROCHET,
        motivo=design,
        colorwork=Colorwork(tipo=ColorworkType.STRIPES, paleta=["crema", "verde", "rosa"]),
    )


MANDALA = MotifDesign(
    forma=MotifShape.SQUARE,
    simetria=8,
    bandas=[
        MotifBand(punto=MotifStitch.DC, color=0),
        MotifBand(punto=MotifStitch.POPCORN, color=1),
        MotifBand(punto=MotifStitch.MESH, color=0, peso=2),
        MotifBand(punto=MotifStitch.DC, color=2),
        MotifBand(punto=MotifStitch.HDC, color=0),
        MotifBand(punto=MotifStitch.DC, color=1),
    ],
)


def test_single_crochet_circle_grows_like_the_classic_flat_circle() -> None:
    design = MotifDesign(simetria=6, bandas=[MotifBand(punto=MotifStitch.SC)])
    pattern = generate(
        motif_spec(design, Category.OTHER), PatternParams(dimensiones_cm={"size": 12})
    )
    counts = [s.stitch_count_end for s in pattern.sections[0].steps]
    assert counts[:4] == [6, 12, 18, 24]
    assert simulate(pattern).ok


def test_square_motif_reads_like_a_commercial_pattern() -> None:
    pattern = generate(motif_spec(MANDALA), PatternParams())
    assert pattern.meta.family == "crochet_motif"
    assert simulate(pattern).ok
    steps = pattern.sections[0].steps
    kinds = {op.kind for s in steps for op in s.expanded_ops()}
    assert {StitchKind.POPCORN, StitchKind.SQUARE_TURN, StitchKind.CORNER_DC} <= kinds
    text = render_document_text(build_document([pattern], highlight="M"))
    assert "Banda 2: popcorns" in text and "color B (verde)" in text
    assert "cuadra el motivo" in text
    assert not re.search(r"\b(?:pattern|warning|motif|op|glossary)\.[a-z_.]+", text)
    assert "vueltas desde el centro" in render_schematic_svg(pattern)
    assert render_pattern_pdf(pattern).startswith(b"%PDF")


def test_every_round_repeats_the_same_sequence_around() -> None:
    pattern = generate(
        motif_spec(MANDALA.model_copy(update={"forma": MotifShape.CIRCLE})), PatternParams()
    )
    for step in pattern.sections[0].steps[1:]:
        assert step.stitch_count_end % MANDALA.simetria == 0


def test_motif_that_cannot_shrink_is_delivered_larger_and_says_so() -> None:
    design = MotifDesign(bandas=[MotifBand(punto=MotifStitch.SC, peso=1) for _ in range(16)])
    pattern = generate(
        motif_spec(design),
        PatternParams(peso_hilo=YarnWeight.SUPER_BULKY, dimensiones_cm={"size": 8}),
    )
    assert simulate(pattern).ok
    assert pattern.measurements[0].value_cm > 8
    assert "motif_resized" in {w.code for w in pattern.warnings}


def test_blanket_with_a_motif_gives_one_motif_and_says_so() -> None:
    pattern = generate(motif_spec(MANDALA, Category.BLANKET), PatternParams())
    assert pattern.meta.family == "crochet_motif"
    assert "approx_blanket_motif" in {w.code for w in pattern.warnings}


bands = st.lists(
    st.builds(
        MotifBand,
        punto=st.sampled_from(list(MotifStitch)),
        color=st.one_of(st.none(), st.integers(0, 2)),
        peso=st.integers(1, 4),
    ),
    min_size=1,
    max_size=10,
)


@settings(max_examples=150, deadline=None)
@given(
    shape=st.sampled_from(list(MotifShape)),
    symmetry=st.integers(3, 24),
    bands=bands,
    square_at=st.one_of(st.none(), st.integers(0, 9)),
    size=st.floats(8, 60),
    weight=st.sampled_from([w for w in YarnWeight if w is not YarnWeight.UNKNOWN]),
)
def test_any_described_motif_gives_a_verified_pattern(
    shape: MotifShape,
    symmetry: int,
    bands: list[MotifBand],
    square_at: int | None,
    size: float,
    weight: YarnWeight,
) -> None:
    design = MotifDesign(forma=shape, simetria=symmetry, bandas=bands, cuadrar_en_banda=square_at)
    pattern = generate(
        motif_spec(design), PatternParams(peso_hilo=weight, dimensiones_cm={"size": size})
    )
    assert simulate(pattern).ok
    measured = pattern.measurements[0]
    resized = "motif_resized" in {w.code for w in pattern.warnings}
    assert resized or abs(measured.value_cm - size) <= measured.tolerance_cm


@pytest.mark.parametrize("shape", ["circle", "square"])
def test_symbol_chart_draws_one_symbol_per_stitch(shape: str) -> None:
    """El grafico sale de la IR verificada: cada vuelta dibuja tantos simbolos
    como puntos produce (cadenas incluidas)."""
    from engine.garments.motif import _SOLID, _SPACED
    from render.crochet_chart import expand

    bands = [MotifBand(punto=p) for p in ("mesh", "dc", "cluster", "sc", "puff", "hdc", "tr")]
    design = MotifDesign(
        forma=shape, simetria=6, bandas=bands, cuadrar_en_banda=5 if shape == "square" else None
    )
    pattern = generate(
        GarmentSpec(categoria=Category.OTHER, tecnica=Technique.CROCHET, motivo=design),
        PatternParams(dimensiones_cm={"size": 25}),
    )
    assert simulate(pattern).ok
    for step in pattern.sections[0].steps:
        base = _SOLID.get(bands[0].punto) or _SPACED[bands[0].punto]
        glyphs = [k for item in step.items for k in expand(item, base, spaced=step.number == 1)]
        assert len(glyphs) == step.stitch_count_end, step.number
    svg = render_schematic_svg(pattern, lang="es")
    assert "Referencias" in svg and "punto alto" in svg


def test_granny_chart_symbols_match_rounds() -> None:
    from render.crochet_chart import expand

    pattern = generate(
        GarmentSpec(categoria=Category.GRANNY_SQUARE, tecnica=Technique.CROCHET), PatternParams()
    )
    for step in pattern.sections[0].steps:
        assert sum(len(expand(item, StitchKind.DC)) for item in step.items) == step.stitch_count_end


def test_large_motif_text_groups_repeated_units_and_chart_shows_a_sector() -> None:
    from engine.text import render_pattern_text

    design = MotifDesign(
        simetria=6, bandas=[MotifBand(punto=p) for p in ("dc", "mesh", "cluster", "hdc")]
    )
    pattern = generate(
        GarmentSpec(categoria=Category.OTHER, tecnica=Technique.CROCHET, motivo=design),
        PatternParams(dimensiones_cm={"size": 80}),
    )
    text = render_pattern_text(pattern, lang="es")
    assert re.search(r"\(cl, cad, saltar 1\) \d+ veces", text)
    assert "cl, cad, saltar 1, cl, cad, saltar 1, cl, cad, saltar 1" not in text
    assert "sector ampliado" in render_schematic_svg(pattern, lang="es")


def test_default_size_follows_the_photo_rounds_and_the_yarn() -> None:
    """Sin medida pedida no hay un numero fijo: cada banda lleva las vueltas
    de la foto (peso 1 = 1 vuelta) y la medida sale del hilo."""
    sizes = {}
    for weight in (YarnWeight.DK, YarnWeight.BULKY):
        pattern = generate(motif_spec(MANDALA), PatternParams(peso_hilo=weight))
        simulate(pattern)
        assert len(pattern.sections[0].steps) == 7  # 6 bandas, una de peso 2
        sizes[weight] = pattern.measurements[0].value_cm
        text = render_document_text(build_document([pattern]))
        assert "en punto bajo con ganchillo" in text  # muestra de crochet, no de dos agujas
        assert "ASUNCIÓN" not in text
    assert sizes[YarnWeight.BULKY] > sizes[YarnWeight.DK]


@pytest.mark.parametrize("square_at", [None, 5])
def test_every_chart_symbol_is_anchored_on_the_stitch_it_is_worked_into(
    square_at: int | None,
) -> None:
    """Principio del dibujo: cada simbolo sale del punto de la vuelta anterior
    donde se teje (en orden y dentro de esa vuelta), asi no hay que adivinar."""
    from render.crochet_chart import _anchors, expand

    design = MANDALA.model_copy(update={"cuadrar_en_banda": square_at})
    steps = (
        generate(motif_spec(design), PatternParams(dimensiones_cm={"size": 25})).sections[0].steps
    )
    for step, previous in zip(steps[1:], steps, strict=False):
        base = StitchKind.DC  # el conteo de simbolos no depende del punto base
        anchors = _anchors(step, base)
        glyphs = [k for item in step.items for k in expand(item, base)]
        assert len(anchors) == len(glyphs) == step.stitch_count_end
        assert anchors == sorted(anchors)
        assert anchors[0] >= 0 and anchors[-1] <= previous.stitch_count_end


def test_simulator_rejects_a_square_with_one_side_longer() -> None:
    """Cerrar la cuenta no alcanza: 10 pts de un lado y 11 del otro arruinan
    el cuadrado. El simulador lo detecta aunque el total este bien."""
    from dataclasses import replace

    from engine.ir import Step

    pattern = generate(motif_spec(MANDALA), PatternParams())
    assert simulate(pattern).ok
    section = pattern.sections[0]
    last = section.steps[-1]
    ops = list(last.expanded_ops())
    corner = next(
        i for i, op in enumerate(ops) if op.kind in {StitchKind.CORNER_DC, StitchKind.CORNER_SC}
    )
    # mover un punto de un lado al siguiente: mismo total, lados distintos
    plain = next(
        i
        for i in range(corner + 1, len(ops))
        if ops[i].kind is ops[corner - 1].kind and ops[i].times == 1
    )
    moved = [*ops[:plain], *ops[plain + 1 :]]
    moved.insert(corner, ops[plain])
    bad = Step(
        number=last.number,
        items=tuple(moved),
        stitch_count_end=last.stitch_count_end,
        note_key=last.note_key,
    )
    broken = replace(pattern, sections=(replace(section, steps=(*section.steps[:-1], bad)),))
    report = simulate(broken)
    assert not report.ok and "square_sides" in {issue.code for issue in report.issues}
