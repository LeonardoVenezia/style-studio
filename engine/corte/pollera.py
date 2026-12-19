"""Pollera recta (falda recta) con pinzas y cinturilla.

Trazado segun gedwoods/BurdaStyle, "Drafting the Basic Skirt"
(http://www.burdastyle.com/techniques/drafting-the-basic-skirt), adaptado de
Winifred Aldrich, Metric Pattern Cutting for Women's Wear, 5a ed.

Convenciones de la fuente que se respetan:
- la holgura de cadera va toda al panel trasero;
- el trasero lleva dos pinzas (14 y 12,5 cm) y el delantero una (10 cm);
- si cadera - cintura > 30 cm, las pinzas y las adiciones de cintura crecen.

Diferencias declaradas:
- las holguras son parametros (por defecto las de la fuente: +3 cm en
  cadera, +1 cm en cintura);
- las curvas suaves ("curvar levemente hacia abajo") se aproximan con una
  Bezier de desvio 0,3 cm (ASUNCION).
"""

from __future__ import annotations

from dataclasses import replace

from engine.corte.costuras import resolver, resolver_libres
from engine.corte.costuras.pollera import DECLARACION, LIBRES
from engine.corte.geometry import Line, Outline, P
from engine.corte.medidas import MedidasCuerpo
from engine.corte.patron import (
    CortePattern,
    MedidaObjetivo,
    Piece,
    SeamPair,
)
from engine.corte.trazado import curve_down, curve_side, dart_on_line

# Constantes de la fuente (cm).
DESVIO_CINTURA = 0.3
DESVIO_COSTADO = 0.5
SUBIDA_CINTURA = 1.25
PINZA_ANCHO = 2.0
PINZA_ANCHO_ANCHO = 2.5
PINZA_TRASERA_1_LARGO = 14.0
PINZA_TRASERA_2_LARGO = 12.5
PINZA_DELANTERA_LARGO = 10.0
UMBRAL_CADERA_CINTURA = 30.0


def draft_pollera(
    medidas: MedidasCuerpo,
    talle: str = "M",
    largo: float = 60.0,
    holgura_cadera: float = 3.0,
    holgura_cintura: float = 1.0,
    vuelo: float = 0.0,
) -> CortePattern:
    """Traza la pollera recta. Devuelve piezas cerradas listas para verificar."""
    cadera = medidas.cadera
    cintura = medidas.cintura
    h2 = medidas.cintura_a_cadera
    ancho_total = cadera / 2.0 + holgura_cadera / 2.0  # A->B (media prenda)

    a: P = (0.0, 0.0)
    b: P = (ancho_total, 0.0)
    c: P = (0.0, largo)
    d: P = (ancho_total, largo)
    # Costado: toda la holgura al trasero (fuente, paso 6).
    gx = cadera / 4.0 + holgura_cadera / 2.0
    g: P = (gx, h2)
    # Vuelo (pollera trapecio): el bajo se abre `vuelo` cm en cada costado de
    # cada pieza; 0 = recta. ASUNCION: bajo recto (sin curva de dobladillo).
    h_t: P = (gx + vuelo, largo)
    h_d: P = (gx - vuelo, largo)

    amplio = (cadera - cintura) > UMBRAL_CADERA_CINTURA
    pinza_ancho = PINZA_ANCHO_ANCHO if amplio else PINZA_ANCHO
    # Cintura: cintura/4 + pinzas + holgura/4 (fuente: +4,25 trasero y
    # +2,25 delantero con pinzas de 2 y holgura de 1).
    # El borde de cintura de cada pieza mide cintura/4 + lo que se comen sus
    # pinzas + su parte de la holgura. En el regimen `amplio` son las pinzas
    # mas anchas las que absorben la diferencia cadera-cintura: sumarle
    # centimetros al borde lo dejaba mas largo que el objetivo (medido 65,76
    # contra 62,20 en un cuerpo 93,2 de cadera y 61,2 de cintura).
    add_trasera = 2 * pinza_ancho + holgura_cintura / 4.0
    add_delantera = pinza_ancho + holgura_cintura / 4.0

    j: P = (cintura / 4.0 + add_trasera, -SUBIDA_CINTURA)
    q: P = (ancho_total - (cintura / 4.0 + add_delantera), -SUBIDA_CINTURA)

    # Pinzas del trasero: centradas en 1/3 y 2/3 de A->J.
    d1 = dart_on_line(a, j, 1.0 / 3.0, pinza_ancho, PINZA_TRASERA_1_LARGO)
    d2 = dart_on_line(a, j, 2.0 / 3.0, pinza_ancho, PINZA_TRASERA_2_LARGO)
    # Pinza delantera: 1/3 desde Q hacia B (fuente, paso 17).
    d3 = dart_on_line(q, b, 1.0 / 3.0, pinza_ancho, PINZA_DELANTERA_LARGO)

    trasera_outline = Outline(
        [
            curve_down(a, d1.p1, DESVIO_CINTURA),
            Line(d1.p1, d1.apex),
            Line(d1.apex, d1.p2),
            curve_down(d1.p2, d2.p1, DESVIO_CINTURA),
            Line(d2.p1, d2.apex),
            Line(d2.apex, d2.p2),
            curve_down(d2.p2, j, DESVIO_CINTURA),
            curve_side(j, g, DESVIO_COSTADO, -1.0),
            Line(g, h_t),
            Line(h_t, c),
            Line(c, a),
        ]
    ).closed()
    delantera_outline = Outline(
        [
            curve_down(b, d3.p2, DESVIO_CINTURA),
            Line(d3.p2, d3.apex),
            Line(d3.apex, d3.p1),
            curve_down(d3.p1, q, DESVIO_CINTURA),
            curve_side(q, g, DESVIO_COSTADO, 1.0),
            Line(g, h_d),
            Line(h_d, d),
            Line(d, b),
        ]
    ).closed()

    grain_t = ((j[0] + 0.0) / 2.0, 0.0)
    grain_d = ((q[0] + ancho_total) / 2.0, 0.0)
    trasera = Piece(
        key="trasera",
        outline=trasera_outline,
        cut=2,
        darts=(d1, d2),
        notches=(g,),
        grainline=(grain_t, (grain_t[0], largo)),
        edges=(
            "cintura",
            "pinza",
            "pinza",
            "cintura",
            "pinza",
            "pinza",
            "cintura",
            "costado",
            "costado",
            "dobladillo",
            "centro",
        ),
    )
    delantera = Piece(
        key="delantera",
        outline=delantera_outline,
        cut=2,
        darts=(d3,),
        notches=(g,),
        grainline=(grain_d, (grain_d[0], largo)),
        edges=(
            "cintura",
            "pinza",
            "pinza",
            "cintura",
            "costado",
            "costado",
            "dobladillo",
            "centro",
        ),
    )
    # Cinturilla: rectangulo (ancho terminado 4 cm doblada). ASUNCION:
    # extension de 3 cm para el cierre; ver docs/fuentes.md.
    cin_largo = cintura + holgura_cintura + 3.0
    cinturilla = Piece(
        key="cinturilla",
        outline=Outline(
            [
                Line((0.0, 0.0), (cin_largo, 0.0)),
                Line((cin_largo, 0.0), (cin_largo, 8.0)),
                Line((cin_largo, 8.0), (0.0, 8.0)),
                Line((0.0, 8.0), (0.0, 0.0)),
            ]
        ),
        cut=1,
        grainline=((0.0, 4.0), (cin_largo, 4.0)),
        edges=("costura", "costura", "costura", "costura"),
    )

    seams: tuple[SeamPair, ...] = ()

    objetivos = (
        MedidaObjetivo(
            name="cintura",
            objetivo_cm=cintura + holgura_cintura,
            tramos=(("trasera", (0, 7)), ("delantera", (0, 4))),
            pinzas=(("trasera", 0), ("trasera", 1), ("delantera", 0)),
            factor=2.0,
            # La cintura curva queda ~0,5 cm mas larga que el recto de la
            # formula; se ajusta al coser (tolerancia de costura habitual).
            tolerancia_cm=0.75,
        ),
    )
    patron = CortePattern(
        familia="pollera",
        talle=talle,
        pieces=(trasera, delantera, cinturilla),
        seams=seams,
        objetivos=objetivos,
        meta={
            "cadera_linea": h2,
            "ancho_cadera_trasera": gx,
            "ancho_cadera_delantera": ancho_total - gx,
            "objetivo_cadera": cadera + holgura_cadera,
        },
    )
    return replace(
        patron,
        seams=resolver(DECLARACION, patron),
        libres=resolver_libres(LIBRES, patron),
    )
