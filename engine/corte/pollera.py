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
from engine.corte.costuras.pollera import DECLARACION, libres
from engine.corte.geometry import Line, Outline, P, seg_length
from engine.corte.medidas import MedidasCuerpo
from engine.corte.patron import (
    CortePattern,
    Dart,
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
# Tipo de pinza: en la cintura (las de la fuente) o ninguna (la diferencia cadera-cintura
# la absorbe la curva del costado). Ubicacion: donde caen las pinzas de cintura sobre el
# borde, como fraccion del tramo centro-costado de cada pieza (trasera 1 y 2, delantera).
PINZAS = ("cintura", "ninguna")
# Ubicacion de las pinzas sobre el borde de cintura. Hoy solo la de la fuente: correr
# las pinzas al costado o al centro cambia el largo del borde curvo (hasta 0,8 cm de mas
# en la cintura) y hay que compensarlo antes de ofrecerlo. Ver D070.
UBICACIONES_PINZAS = ("repartidas",)
FRACCIONES_PINZAS = {
    "repartidas": (1.0 / 3.0, 2.0 / 3.0, 1.0 / 3.0),
}


def _tramo_cintura(pieza: Piece) -> tuple[str, tuple[int, int]]:
    """Tramo del primer al ultimo segmento de cintura, con las pinzas adentro.

    El verificador descuenta el ancho de las pinzas, asi que el tramo las tiene que
    incluir: si se sumaran solo los segmentos etiquetados `cintura` se descontarian
    dos veces.
    """
    indices = [i for i, etiqueta in enumerate(pieza.edges) if etiqueta == "cintura"]
    return (pieza.key, (indices[0], indices[-1] + 1))


def draft_pollera(
    medidas: MedidasCuerpo,
    talle: str = "M",
    largo: float = 60.0,
    holgura_cadera: float = 3.0,
    holgura_cintura: float = 1.0,
    vuelo: float = 0.0,
    pinzas: str = "cintura",
    pinzas_ubicacion: str = "repartidas",
) -> CortePattern:
    """Traza la pollera recta. Devuelve piezas cerradas listas para verificar.

    `pinzas` elige el tipo: "cintura" (dos pinzas atras y una adelante, lo de la
    fuente) o "ninguna" (la diferencia cadera-cintura se absorbe en la curva del
    costado). `pinzas_ubicacion` corre las pinzas de cintura sobre el borde:
    "repartidas" (1/3 y 2/3 atras, 1/3 adelante), "al_costado" o "al_centro".
    """
    if pinzas not in PINZAS:
        raise ValueError(f"tipo de pinza desconocido: {pinzas} (opciones: {', '.join(PINZAS)})")
    if pinzas_ubicacion not in UBICACIONES_PINZAS:
        raise ValueError(
            f"ubicacion de pinza desconocida: {pinzas_ubicacion} "
            f"(opciones: {', '.join(UBICACIONES_PINZAS)})"
        )
    cadera = medidas.cadera
    cintura = medidas.cintura
    h2 = medidas.cintura_a_cadera
    ancho_total = cadera / 2.0 + holgura_cadera / 2.0  # A->B (media prenda)

    a: P = (0.0, 0.0)
    b: P = (ancho_total, 0.0)
    c: P = (0.0, largo)
    d: P = (ancho_total, largo)
    # Costado: toda la holgura al trasero (fuente, paso 6). Sin pinzas la pollera es
    # simetrica (no hay pinzas que compensen), asi que la holgura se reparte por igual:
    # si no, el costado trasero queda mas largo que el delantero y la costura no cierra.
    gx = cadera / 4.0 + holgura_cadera / 2.0 if pinzas == "cintura" else ancho_total / 2.0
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
    if pinzas == "cintura":
        add_trasera = 2 * pinza_ancho + holgura_cintura / 4.0
        add_delantera = pinza_ancho + holgura_cintura / 4.0
    else:
        # Sin pinzas la cintura de cada pieza es solo su cuarto mas la holgura: la
        # diferencia con la cadera la toma la curva del costado.
        add_trasera = holgura_cintura / 4.0
        add_delantera = holgura_cintura / 4.0

    j: P = (cintura / 4.0 + add_trasera, -SUBIDA_CINTURA)
    q: P = (ancho_total - (cintura / 4.0 + add_delantera), -SUBIDA_CINTURA)

    # Pinzas de cintura: dos atras y una adelante, en las fracciones elegidas.
    f1, f2, f3 = FRACCIONES_PINZAS[pinzas_ubicacion]
    con_pinzas = pinzas == "cintura"
    d1 = dart_on_line(a, j, f1, pinza_ancho, PINZA_TRASERA_1_LARGO) if con_pinzas else None
    d2 = dart_on_line(a, j, f2, pinza_ancho, PINZA_TRASERA_2_LARGO) if con_pinzas else None
    d3 = dart_on_line(q, b, f3, pinza_ancho, PINZA_DELANTERA_LARGO) if con_pinzas else None

    edges_trasera: tuple[str, ...]
    edges_delantera: tuple[str, ...]
    darts_trasera: tuple[Dart, ...]
    darts_delantera: tuple[Dart, ...]
    if con_pinzas and d1 is not None and d2 is not None and d3 is not None:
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
        edges_trasera = (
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
        )
        edges_delantera = (
            "cintura",
            "pinza",
            "pinza",
            "cintura",
            "costado",
            "costado",
            "dobladillo",
            "centro",
        )
        darts_trasera = (d1, d2)
        darts_delantera = (d3,)
    else:
        trasera_outline = Outline(
            [
                curve_down(a, j, DESVIO_CINTURA),
                curve_side(j, g, DESVIO_COSTADO, -1.0),
                Line(g, h_t),
                Line(h_t, c),
                Line(c, a),
            ]
        ).closed()
        delantera_outline = Outline(
            [
                curve_down(b, q, DESVIO_CINTURA),
                curve_side(q, g, DESVIO_COSTADO, 1.0),
                Line(g, h_d),
                Line(h_d, d),
                Line(d, b),
            ]
        ).closed()
        edges_trasera = ("cintura", "costado", "costado", "dobladillo", "centro")
        edges_delantera = ("cintura", "costado", "costado", "dobladillo", "centro")
        darts_trasera = ()
        darts_delantera = ()

    grain_t = ((j[0] + 0.0) / 2.0, 0.0)
    grain_d = ((q[0] + ancho_total) / 2.0, 0.0)
    trasera = Piece(
        key="trasera",
        outline=trasera_outline,
        cut=2,
        darts=darts_trasera,
        notches=(g,),
        grainline=(grain_t, (grain_t[0], largo)),
        edges=edges_trasera,
    )
    delantera = Piece(
        key="delantera",
        outline=delantera_outline,
        cut=2,
        darts=darts_delantera,
        notches=(g,),
        grainline=(grain_d, (grain_d[0], largo)),
        edges=edges_delantera,
    )
    # Cinturilla: rectangulo (ancho terminado 4 cm doblada). ASUNCION:
    # extension de 3 cm para el cierre; ver docs/fuentes.md.
    # El largo sale de la cintura DIBUJADA (dos paneles, sin los huecos de las
    # pinzas), no de la formula: la cintura curva queda ~0,5 cm mas larga y si
    # la cinturilla se corta con la formula, la union no cierra (D072).
    cintura_dibujada = sum(
        seg_length(seg)
        for pieza in (trasera, delantera)
        for seg, etiqueta in zip(pieza.outline.closed().segments, pieza.edges, strict=True)
        if etiqueta == "cintura"
    )
    cin_largo = 2.0 * cintura_dibujada + 3.0  # vuelta entera + cruce del cierre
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
            tramos=(_tramo_cintura(trasera), _tramo_cintura(delantera)),
            pinzas=(("trasera", 0), ("trasera", 1), ("delantera", 0)) if con_pinzas else (),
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
        libres=resolver_libres(libres(patron), patron),
    )
