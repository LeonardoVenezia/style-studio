"""Geometria 2D para patrones de corte (tela plana).

El eje x crece hacia la derecha y el eje y crece hacia ABAJO, como en el
papel de patronaje (y como en SVG). Todas las medidas son centimetros.

Un contorno (`Outline`) es una secuencia de segmentos (rectas y curvas de
Bezier cubicas). Las operaciones clasicas del trazado a regla ("medir sobre
la curva", "pivotar la regla hasta cortar la linea") se vuelven calculos
exactos: longitud de curva por subdivision e interseccion circulo-linea.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

# Numero de subdivisiones por curva para medir longitudes y dibujar.
SUBDIVISIONES = 64

P = tuple[float, float]


def p_add(a: P, b: P) -> P:
    return (a[0] + b[0], a[1] + b[1])


def p_sub(a: P, b: P) -> P:
    return (a[0] - b[0], a[1] - b[1])


def p_scale(a: P, k: float) -> P:
    return (a[0] * k, a[1] * k)


def p_mid(a: P, b: P) -> P:
    return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)


def p_lerp(a: P, b: P, t: float) -> P:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def p_dist(a: P, b: P) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def p_norm(a: P) -> float:
    return math.hypot(a[0], a[1])


def p_unit(a: P) -> P:
    n = p_norm(a)
    if n == 0:
        raise ValueError("vector nulo")
    return (a[0] / n, a[1] / n)


def p_perp(a: P) -> P:
    """Perpendicular girada 90 grados en sentido antihorario (pantalla)."""
    return (-a[1], a[0])


@dataclass(frozen=True)
class Line:
    a: P
    b: P

    def point_at(self, t: float) -> P:
        return p_lerp(self.a, self.b, t)


@dataclass(frozen=True)
class Cubic:
    """Bezier cubica con puntos de control a, c1, c2, b."""

    a: P
    c1: P
    c2: P
    b: P

    def point_at(self, t: float) -> P:
        mt = 1.0 - t
        k0 = mt * mt * mt
        k1 = 3.0 * mt * mt * t
        k2 = 3.0 * mt * t * t
        k3 = t * t * t
        return (
            k0 * self.a[0] + k1 * self.c1[0] + k2 * self.c2[0] + k3 * self.b[0],
            k0 * self.a[1] + k1 * self.c1[1] + k2 * self.c2[1] + k3 * self.b[1],
        )


Segment = Line | Cubic


def seg_points(seg: Segment, n: int = SUBDIVISIONES) -> list[P]:
    return [seg.point_at(i / n) for i in range(n + 1)]


def seg_length(seg: Segment) -> float:
    if isinstance(seg, Line):
        return p_dist(seg.a, seg.b)
    pts = seg_points(seg)
    return sum(p_dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def split_segment(seg: Segment, t: float) -> tuple[Segment, Segment]:
    """Parte un segmento en dos en el parametro `t` sin cambiar la forma.

    En una cubica es de Casteljau: los dos tramos juntos dibujan exactamente la
    misma curva que el original, asi que partir un borde para meter una pinza no
    mueve el borde.
    """
    if isinstance(seg, Line):
        m = seg.point_at(t)
        return Line(seg.a, m), Line(m, seg.b)
    m1 = p_lerp(seg.a, seg.c1, t)
    m2 = p_lerp(seg.c1, seg.c2, t)
    m3 = p_lerp(seg.c2, seg.b, t)
    n1 = p_lerp(m1, m2, t)
    n2 = p_lerp(m2, m3, t)
    medio = p_lerp(n1, n2, t)
    return Cubic(seg.a, m1, n1, medio), Cubic(medio, n2, m3, seg.b)


def curve_through(a: P, through: P, b: P) -> Cubic:
    """Bezier cubica de a a b que pasa (aprox.) por `through` en t=0.5.

    Los puntos de control se eligen hacia el punto dado; es la version
    computable de la regla francesa ("que la curva pase por este punto").
    """
    c1 = p_lerp(a, through, 2.0 / 3.0)
    c2 = p_lerp(b, through, 2.0 / 3.0)
    return Cubic(a, c1, c2, b)


def curve_bulge(a: P, b: P, desvio: float, t: float = 0.5) -> Cubic:
    """Curva de a a b que se desvia `desvio` cm de la cuerda.

    El desvio es perpendicular a la recta a-b, hacia la izquierda del
    sentido a->b si es positivo (con y hacia abajo, "izquierda" es el lado
    del giro antihorario). Equivale a "desviar como maximo X cm" de las
    instrucciones de trazado a mano. El punto de control se pone al doble
    del desvio porque la curva llega aprox. a la mitad del control.
    """
    chord = p_sub(b, a)
    perp = p_unit(p_perp(chord))
    through = p_add(p_lerp(a, b, t), p_scale(perp, desvio * 2.0))
    return curve_through(a, through, b)


class Outline:
    """Contorno: secuencia de segmentos encadenados."""

    def __init__(self, segments: Sequence[Segment]):
        if not segments:
            raise ValueError("un Outline necesita al menos un segmento")
        for prev, nxt in itertools.pairwise(segments):
            if p_dist(prev.b, nxt.a) > 1e-6:
                raise ValueError(f"segmentos no encadenados: {prev.b} -> {nxt.a}")
        self._segments = tuple(segments)

    @property
    def segments(self) -> tuple[Segment, ...]:
        return self._segments

    @property
    def start(self) -> P:
        return self._segments[0].a

    @property
    def end(self) -> P:
        return self._segments[-1].b

    def length(self) -> float:
        return sum(seg_length(s) for s in self._segments)

    def is_closed(self, tol: float = 1e-6) -> bool:
        return p_dist(self.start, self.end) <= tol

    def closed(self) -> Outline:
        """Devuelve el contorno cerrado con una recta si hace falta."""
        if self.is_closed():
            return self
        return Outline([*self._segments, Line(self.end, self.start)])

    def reversed(self) -> Outline:
        segs: list[Segment] = []
        for s in reversed(self._segments):
            if isinstance(s, Line):
                segs.append(Line(s.b, s.a))
            else:
                segs.append(Cubic(s.b, s.c2, s.c1, s.a))
        return Outline(segs)

    def translated(self, dx: float, dy: float) -> Outline:
        d = (dx, dy)

        def mv(pt: P) -> P:
            return p_add(pt, d)

        segs: list[Segment] = []
        for s in self._segments:
            if isinstance(s, Line):
                segs.append(Line(mv(s.a), mv(s.b)))
            else:
                segs.append(Cubic(mv(s.a), mv(s.c1), mv(s.c2), mv(s.b)))
        return Outline(segs)

    def mirrored_x(self, x_axis: float = 0.0) -> Outline:
        def mv(pt: P) -> P:
            return (2 * x_axis - pt[0], pt[1])

        segs: list[Segment] = []
        for s in self._segments:
            if isinstance(s, Line):
                segs.append(Line(mv(s.a), mv(s.b)))
            else:
                segs.append(Cubic(mv(s.a), mv(s.c1), mv(s.c2), mv(s.b)))
        return Outline(segs).reversed()

    def points(self, n: int = SUBDIVISIONES) -> list[P]:
        pts: list[P] = []
        for s in self._segments:
            sp = seg_points(s, n)
            pts.extend(sp if not pts else sp[1:])
        return pts

    def sub_outline(self, i: int, j: int) -> Outline:
        return Outline(self._segments[i:j])

    def __iter__(self) -> Iterator[Segment]:
        return iter(self._segments)


def circle_line_intersection(center: P, radius: float, a: P, b: P) -> list[P]:
    """Intersecciones de un circulo con la recta que pasa por a y b.

    Es la version computable de "pivotar la regla con el cero en un punto
    hasta marcar la medida sobre la linea".
    """
    d = p_sub(b, a)
    f = p_sub(a, center)
    aa = d[0] * d[0] + d[1] * d[1]
    bb = 2 * (f[0] * d[0] + f[1] * d[1])
    cc = f[0] * f[0] + f[1] * f[1] - radius * radius
    disc = bb * bb - 4 * aa * cc
    if disc < 0 or aa == 0:
        return []
    sq = math.sqrt(disc)
    return [p_lerp(a, b, (-bb + sq) / (2 * aa)), p_lerp(a, b, (-bb - sq) / (2 * aa))]


def offset_closed(outline: Outline, dist: float) -> Outline:
    """Desplaza un contorno cerrado hacia afuera (margen de costura).

    Aproximacion por polilinea: cada vertice se mueve por la normal
    promedio con correccion de angulo (miter), limitada para evitar
    picos. Exacto en lados rectos; en esquinas muy agudas puede variar.
    """
    pts = outline.closed().points(n=16)
    if pts and p_dist(pts[0], pts[-1]) <= 1e-9:
        pts = pts[:-1]
    n = len(pts)
    if n < 3:
        raise ValueError("contorno demasiado corto para offset")
    # Orientacion: area con signo (con y hacia abajo, area > 0 = interior a la der.).
    area = 0.0
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        area += x0 * y1 - x1 * y0
    sign = 1.0 if area > 0 else -1.0
    out_pts: list[P] = []
    for i in range(n):
        prev = pts[(i - 1) % n]
        cur = pts[i]
        nxt = pts[(i + 1) % n]
        d1 = p_unit(p_sub(cur, prev))
        d2 = p_unit(p_sub(nxt, cur))
        n1 = p_scale(p_perp(d1), -sign)
        n2 = p_scale(p_perp(d2), -sign)
        s = p_add(n1, n2)
        miter = p_unit(s) if p_norm(s) > 1e-9 else n1
        cos_half = max(0.25, miter[0] * n1[0] + miter[1] * n1[1])
        out_pts.append(p_add(cur, p_scale(miter, dist / cos_half)))
    segs: list[Segment] = [Line(out_pts[i], out_pts[(i + 1) % n]) for i in range(n)]
    return Outline(segs)
