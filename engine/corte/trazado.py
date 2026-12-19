"""Operaciones de trazado reutilizables (regla y regla francesa).

Todas las curvas "suaves" del trazado manual se aproximan con una Bezier
cubica cuyo punto medio pasa por el desvio pedido.
"""

from __future__ import annotations

from engine.corte.geometry import (
    Cubic,
    P,
    curve_through,
    p_add,
    p_lerp,
    p_mid,
    p_norm,
    p_perp,
    p_scale,
    p_sub,
    p_unit,
)
from engine.corte.patron import Dart


def curve_down(a: P, b: P, desvio: float = 0.3) -> Cubic:
    """Curva suave que se arquea hacia abajo (+y) `desvio` cm."""
    through = p_add(p_mid(a, b), (0.0, desvio * 2.0))
    return curve_through(a, through, b)


def curve_up(a: P, b: P, desvio: float = 0.3) -> Cubic:
    """Curva suave que se arquea hacia arriba (-y) `desvio` cm."""
    through = p_add(p_mid(a, b), (0.0, -desvio * 2.0))
    return curve_through(a, through, b)


def curve_side(a: P, b: P, desvio: float, hacia: float) -> Cubic:
    """Curva de costura lateral: se desvia `desvio` cm en direccion x `hacia`.

    `hacia` es -1.0 (izquierda) o 1.0 (derecha): hacia afuera de la pieza.
    """
    through = p_add(p_mid(a, b), (hacia * desvio * 2.0, 0.0))
    return curve_through(a, through, b)


def dart_on_line(a: P, b: P, fraccion: float, ancho: float, largo: float) -> Dart:
    """Pinza sobre la recta a->b, centrada en `fraccion` del recorrido.

    Las patas se abren `ancho`/2 a cada lado del centro y la punta cae
    `largo` cm en perpendicular hacia abajo de la prenda (+y relativo).
    """
    d = p_unit(p_sub(b, a))
    center = p_lerp(a, b, fraccion)
    p1 = p_add(center, p_scale(d, -ancho / 2.0))
    p2 = p_add(center, p_scale(d, ancho / 2.0))
    # p_perp(d) apunta a +y cuando d apunta a +x (eje y hacia abajo).
    apex = p_add(center, p_scale(p_perp(d), largo))
    if p_norm(p_sub(apex, center)) < largo - 1e-9:
        raise ValueError("pinza degenerada")
    return Dart(p1=p1, p2=p2, apex=apex)
