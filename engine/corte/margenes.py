"""Margenes de costura y dobladillo sobre el contorno de costura.

El trazado produce la linea de costura (sin margen), como los bloques de
la fuente (gedwoods/BurdaStyle: "seam allowances must be added before
this is a workable pattern"). Para cortar se agrega el margen por tipo de
borde, segun BurdaStyle, "Seam Allowances"
(https://www.burdastyle.com/seam-allowances, leido el 2026-12-06; ver
docs/fuentes.md):

- 1,5 a 2 cm en costuras (costados, hombros, cintura, centro, mangas):
  usamos 1,5 (`ParametrosCorte.margen_costura`);
- 1 a 1,5 cm en sisas, escotes, copas y bordes reforzados: usamos 1
  (`ParametrosCorte.margen_curva`);
- 2 a 5 cm en dobladillos: usamos 3 (`ParametrosCorte.margen_dobladillo`);
- 0 en el borde cortado con la tela doblada (al hilo).

Cada pieza etiqueta sus bordes (`Piece.edges`). El contorno de corte se
calcula por interseccion de las rectas offset de cada borde: una esquina
entre costado (1,5) y dobladillo (3) queda exactamente donde se cruzan
ambos margenes. Las curvas se aplanan a polilineas (16 subdivisiones por
segmento) antes de aplicar el offset.
"""

from __future__ import annotations

import itertools
import math

from engine.corte.geometry import (
    Line,
    Outline,
    P,
    p_add,
    p_dist,
    p_norm,
    p_perp,
    p_scale,
    p_sub,
    p_unit,
    seg_points,
)
from engine.corte.medidas import ParametrosCorte
from engine.corte.patron import Piece

# Subdivisiones por segmento curvo al aplanar para el offset.
SUBDIV_OFFSET = 16

# Bordes con margen corto (curvas y bordes reforzados, fuente: 1-1,5 cm).
BORDES_CURVA = frozenset({"cuello", "sisa", "copa", "rib"})
# Bordes de dobladillo (fuente: 2-5 cm).
BORDES_DOBLADILLO = frozenset({"dobladillo"})
# Bordes sin margen: se cortan con la tela doblada.
BORDES_DOBLADOS = frozenset({"centro_doblado"})

# Limite del miter: la esquina no se aleja mas que 4 veces el margen mayor.
MITER_LIMITE = 4.0


def margen_borde(borde: str, params: ParametrosCorte) -> float:
    """Margen en cm para un tipo de borde, segun la fuente citada arriba."""
    if borde in BORDES_DOBLADOS:
        return 0.0
    if borde in BORDES_DOBLADILLO:
        return params.margen_dobladillo
    if borde in BORDES_CURVA:
        return params.margen_curva
    return params.margen_costura


def margenes_pieza(piece: Piece, params: ParametrosCorte) -> tuple[float, ...]:
    """Margen por segmento del contorno (cerrado), en el orden del Outline."""
    segs = piece.outline.closed().segments
    tags = piece.edges if piece.edges else ("costura",) * len(segs)
    return tuple(margen_borde(tag, params) for tag in tags)


def _aplanar(piece: Piece, params: ParametrosCorte, n: int) -> tuple[list[P], list[float]]:
    """Polilinea del contorno cerrado + margen de cada sub-arista.

    Devuelve (puntos, distancias) con distancias[k] correspondiente a la
    arista puntos[k] -> puntos[k+1] (ciclica).
    """
    segs = piece.outline.closed().segments
    dists_seg = margenes_pieza(piece, params)
    tags = piece.edges if piece.edges else ("costura",) * len(segs)
    pts: list[P] = []
    dists: list[float] = []
    previo_pinza = False
    d_prev = dists_seg[0]
    for seg, d, tag in zip(segs, dists_seg, tags, strict=True):
        sp = seg_points(seg, n)
        if tag == "pinza":
            # La pinza se cose antes de cortar el margen: el contorno de corte pasa
            # recto por encima del hueco (sin picos), con el margen del borde vecino.
            if not previo_pinza:
                pts.append(sp[0])
                dists.append(d_prev)
            previo_pinza = True
            continue
        previo_pinza = False
        d_prev = d
        for a, _b in itertools.pairwise(sp):
            pts.append(a)
            dists.append(d)
    if len(pts) >= 2 and p_dist(pts[0], pts[-1]) <= 1e-9:
        # El ultimo sub-arista es degenerada (cierre); no deberia ocurrir
        # porque pairwise ya no repite el punto inicial salvo cierre exacto.
        pts.pop()
        dists.pop()
    return pts, dists


def _signo_area(pts: list[P]) -> float:
    """Signo del area poligonal (con y hacia abajo, > 0 = interior a la der.)."""
    area = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        area += x0 * y1 - x1 * y0
    return 1.0 if area > 0 else -1.0


def _interseccion(o1: P, u1: P, o2: P, u2: P) -> P | None:
    """Interseccion de las rectas o1+s*u1 y o2+t*u2; None si paralelas."""
    den = u1[0] * u2[1] - u1[1] * u2[0]
    if abs(den) < 1e-12:
        return None
    dx = o2[0] - o1[0]
    dy = o2[1] - o1[1]
    s = (dx * u2[1] - dy * u2[0]) / den
    return (o1[0] + s * u1[0], o1[1] + s * u1[1])


def _offset_polilinea(pts: list[P], dists: list[float]) -> list[P]:
    """Offset hacia afuera con distancia por arista e interseccion en esquinas."""
    m = len(pts)
    sign = _signo_area(pts)
    dirs: list[P] = []
    normals: list[P] = []
    for k in range(m):
        u = p_unit(p_sub(pts[(k + 1) % m], pts[k]))
        dirs.append(u)
        normals.append(p_scale(p_perp(u), -sign))
    out: list[P] = []
    for j in range(m):
        k_prev = (j - 1) % m
        o1 = p_add(pts[k_prev], p_scale(normals[k_prev], dists[k_prev]))
        o2 = p_add(pts[j], p_scale(normals[j], dists[j]))
        p = _interseccion(o1, dirs[k_prev], o2, dirs[j])
        if p is None:
            # Aristas casi colineales: offset simple por la normal.
            p = p_add(pts[j], p_scale(normals[j], dists[j]))
        d_max = max(dists[k_prev], dists[j])
        # En esquinas convexas (punta de tela) se limita el miter para
        # evitar picos. En esquinas concavas (punta de una pinza) NO: el
        # margen sigue el hueco entero y cierra en un pico por debajo de la
        # punta, como en un patron de papel (se recorta despues de coser).
        cruz = (dirs[k_prev][0] * dirs[j][1] - dirs[k_prev][1] * dirs[j][0]) * sign
        limite = MITER_LIMITE * d_max
        alej = p_dist(p, pts[j])
        if cruz > 0.0 and alej > limite > 0.0:
            p = p_add(pts[j], p_scale(p_unit(p_sub(p, pts[j])), limite))
        out.append(p)
    return out


def _cruce(a: P, b: P, c: P, d: P) -> P | None:
    """Punto donde se cruzan los segmentos a-b y c-d (None si no se cruzan)."""
    r = p_sub(b, a)
    s = p_sub(d, c)
    den = r[0] * s[1] - r[1] * s[0]
    if abs(den) < 1e-12:
        return None
    ac = p_sub(c, a)
    t = (ac[0] * s[1] - ac[1] * s[0]) / den
    u = (ac[0] * r[1] - ac[1] * r[0]) / den
    if 1e-9 < t < 1 - 1e-9 and 1e-9 < u < 1 - 1e-9:
        return p_add(a, p_scale(r, t))
    return None


def _largo_arco(pts: list[P], desde: int, hasta: int) -> float:
    """Largo de la polilinea de `desde` a `hasta` avanzando, en indices ciclicos."""
    n = len(pts)
    total = 0.0
    k = desde
    while True:
        total += p_dist(pts[k % n], pts[(k + 1) % n])
        k += 1
        if k % n == hasta % n or k - desde > n:
            break
    return total


def _quitar_lazos(pts: list[P]) -> list[P]:
    """Saca los lazos que el offset deja en las esquinas: reemplaza el tramo del
    lazo por el punto de cruce.

    El lazo se mide por LARGO, no por distancia de indices: cuando el cruce cae
    junto al cierre del poligono (por ejemplo en la axila, donde el borde de la
    copa lleva margen y el costado de la manga no), los dos indices estan a media
    vuelta y el lazo quedaba. Se saca el arco mas corto de los dos.
    """
    for _ in range(40):
        n = len(pts)
        if n < 4:
            return pts
        for i in range(n):
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue
                x = _cruce(pts[i], pts[(i + 1) % n], pts[j], pts[(j + 1) % n])
                if x is None:
                    continue
                adelante = _largo_arco(pts, i, j)
                atras = _largo_arco(pts, j, i)
                if adelante <= atras:
                    # El lazo es el tramo de i a j: queda x en su lugar.
                    pts = [*pts[: i + 1], x, *pts[j + 1 :]]
                else:
                    # El lazo cruza el cierre del poligono: se saca el tramo de
                    # j a i (que pasa por el indice 0) y x cierra el resto.
                    pts = [*pts[i + 1 : j + 1], x]
                break
            else:
                continue
            break
        else:
            return pts
    return pts


def outline_corte(piece: Piece, params: ParametrosCorte, n: int = SUBDIV_OFFSET) -> Outline:
    """Contorno de corte (con margenes) de una pieza, cerrado.

    Exacto en bordes rectos; en curvas, aproximacion por polilinea con
    interseccion de rectas offset en cada vertice. En las esquinas entre
    bordes de distinto margen el vertice cae en el cruce de ambos offsets.
    """
    pts, dists = _aplanar(piece, params, n)
    if len(pts) < 3:
        raise ValueError("contorno demasiado corto para margenes")
    out = _quitar_lazos(_offset_polilinea(pts, dists))
    m = len(out)
    return Outline([Line(out[i], out[(i + 1) % m]) for i in range(m)])


def piques_corte(
    piece: Piece, params: ParametrosCorte, n: int = SUBDIV_OFFSET
) -> list[tuple[P, P]]:
    """Piques como marcas que cruzan el margen: (punto_corte, punto_costura).

    El pique va desde un poco afuera de la linea de corte hasta un poco
    adentro de la linea de costura, para marcarlo con una tijera o tiza.
    """
    if not piece.notches:
        return []
    pts, dists = _aplanar(piece, params, n)
    m = len(pts)
    sign = _signo_area(pts)
    normals: list[P] = []
    for k in range(m):
        u = p_unit(p_sub(pts[(k + 1) % m], pts[k]))
        normals.append(p_scale(p_perp(u), -sign))
    out: list[tuple[P, P]] = []
    for notch in piece.notches:
        k = min(range(m), key=lambda i: p_dist(notch, pts[i]))
        k_prev = (k - 1) % m
        vn = p_add(normals[k_prev], normals[k])
        vn = p_unit(vn) if p_norm(vn) > 1e-9 else normals[k]
        d = max(dists[k_prev], dists[k])
        afuera = p_add(pts[k], p_scale(vn, d + 0.05))
        adentro = p_add(pts[k], p_scale(vn, -0.2))
        out.append((afuera, adentro))
    return out


def distancia_minima(pts: list[P], a: P, b: P) -> float:
    """Distancia minima de cada punto de `pts` al segmento a-b (para tests)."""
    ab = p_sub(b, a)
    largo2 = ab[0] * ab[0] + ab[1] * ab[1]
    best = math.inf
    for p in pts:
        if largo2 == 0.0:
            best = min(best, p_dist(p, a))
            continue
        t = ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / largo2
        t = max(0.0, min(1.0, t))
        proy = (a[0] + t * ab[0], a[1] + t * ab[1])
        best = min(best, p_dist(p, proy))
    return best
