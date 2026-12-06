"""Tests de la geometria del motor de corte."""

from __future__ import annotations

import math

import pytest

from engine.corte.geometry import (
    Cubic,
    Line,
    Outline,
    circle_line_intersection,
    curve_bulge,
    offset_closed,
    p_dist,
)


def test_line_length() -> None:
    assert Line((0, 0), (3, 4)).a == (0, 0)
    o = Outline([Line((0, 0), (3, 4))])
    assert o.length() == pytest.approx(5.0)


def test_bulge_desvio() -> None:
    c = curve_bulge((0, 0), (10, 0), 1.0)
    mid = c.point_at(0.5)
    assert mid[1] == pytest.approx(1.0, abs=0.05)
    o = Outline([c])
    assert o.length() > 10.0


def test_outline_encadenado() -> None:
    with pytest.raises(ValueError, match="no encadenados"):
        Outline([Line((0, 0), (1, 0)), Line((5, 5), (6, 6))])


def test_outline_closed_y_reverse() -> None:
    o = Outline([Line((0, 0), (1, 0)), Line((1, 0), (1, 1))])
    c = o.closed()
    assert c.is_closed()
    r = c.reversed()
    assert r.is_closed()
    assert r.length() == pytest.approx(c.length())


def test_mirror_preserva_largos() -> None:
    o = Outline([curve_bulge((0, 0), (10, 3), 1.5), Line((10, 3), (10, 8))])
    m = o.mirrored_x()
    assert m.length() == pytest.approx(o.length())


def test_circle_line() -> None:
    hits = circle_line_intersection((0, 0), 5.0, (-10, 3), (10, 3))
    assert len(hits) == 2
    assert hits[0][1] == pytest.approx(3.0)
    assert abs(hits[0][0]) == pytest.approx(4.0)
    assert circle_line_intersection((0, 0), 2.0, (-10, 5), (10, 5)) == []


def test_offset_rectangulo() -> None:
    o = Outline(
        [
            Line((0, 0), (10, 0)),
            Line((10, 0), (10, 10)),
            Line((10, 10), (0, 10)),
            Line((0, 10), (0, 0)),
        ]
    )
    off = offset_closed(o, 1.0)
    pts = off.points(n=4)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    assert min(xs) == pytest.approx(-1.0, abs=0.05)
    assert max(xs) == pytest.approx(11.0, abs=0.05)
    assert min(ys) == pytest.approx(-1.0, abs=0.05)
    assert max(ys) == pytest.approx(11.0, abs=0.05)


def test_cubic_length_curva_conocida() -> None:
    # Media circunferencia aproximada por una cubica: el largo debe superar
    # la cuerda y quedar cerca del arco real dentro del 5 %.
    r = 10.0
    k = 4 * (math.sqrt(2) - 1) / 3  # aproximacion clasica de cuarto de circulo
    c = Cubic((r, 0), (r, k * r), (k * r, r), (0, r))
    o = Outline([c])
    assert o.length() == pytest.approx(math.pi * r / 2, rel=0.01)
    assert p_dist(o.start, o.end) == pytest.approx(math.sqrt(2) * r)
