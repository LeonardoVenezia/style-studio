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

from engine.corte.bolsillos import con_bolsillos
from engine.corte.costuras import resolver, resolver_libres
from engine.corte.costuras.pollera import declaraciones, libres
from engine.corte.geometry import Line, Outline, P, p_dist, seg_length
from engine.corte.medidas import MedidasCuerpo
from engine.corte.patron import (
    CortePattern,
    Dart,
    MedidaObjetivo,
    Piece,
    SeamPair,
)
from engine.corte.piques import con_piques
from engine.corte.trazado import curve_down, curve_side, dart_on_line

# ASUNCION: ancho de cinturilla terminada. La banda se corta del doble y se dobla
# al medio, asi que el alto de la pieza es el doble del ancho terminado. Va de 2 a
# 8 cm: menos no deja lugar para el doblez ni para la entretela, y mas de 8 deja de
# ser cinturilla (es un canesu). Ver docs/fuentes.md.
CINTURILLA_TERMINADA_CM = 4.0
CINTURILLA_MIN_CM = 2.0
CINTURILLA_MAX_CM = 8.0


def banda_cinturilla(largo: float, cinturilla_cm: float = CINTURILLA_TERMINADA_CM) -> Piece:
    """Pieza de cinturilla: rectangulo de `largo` por el doble del ancho terminado.

    Va doblada al medio, asi que el alto de la pieza es 2 x el ancho terminado y la
    linea de hilo cae en el medio (por donde se dobla).
    """
    if not CINTURILLA_MIN_CM <= cinturilla_cm <= CINTURILLA_MAX_CM:
        raise ValueError(
            f"la cinturilla va de {CINTURILLA_MIN_CM:g} a {CINTURILLA_MAX_CM:g} cm terminada"
        )
    alto = 2.0 * cinturilla_cm
    return Piece(
        key="cinturilla",
        outline=Outline(
            [
                Line((0.0, 0.0), (largo, 0.0)),
                Line((largo, 0.0), (largo, alto)),
                Line((largo, alto), (0.0, alto)),
                Line((0.0, alto), (0.0, 0.0)),
            ]
        ),
        cut=1,
        grainline=((0.0, cinturilla_cm), (largo, cinturilla_cm)),
        edges=("costura", "costura", "costura", "costura"),
    )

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
# Donde van las pinzas de cintura a lo largo de la cintura (fraccion desde el
# centro hacia el costado en la trasera, y desde el costado hacia el centro en la
# delantera). "repartidas" es lo de la fuente; las otras dos se ofrecen desde que
# el borde de cintura se compensa solo (D075).
CINTURAS = ("rigida", "elastica")
# ASUNCION: el cuerpo se corta 12 cm mas ancho que la banda y se frunce sobre ella
# (fruncido 1,2). La banda lleva el elastico adentro y mide la cintura.
FRUNCIDO_ELASTICO = 12.0
UBICACIONES_PINZAS = ("repartidas", "al_centro", "al_costado")
FRACCIONES_PINZAS = {
    "repartidas": (1.0 / 3.0, 2.0 / 3.0, 1.0 / 3.0),
    "al_centro": (0.15, 0.35, 0.85),
    "al_costado": (0.62, 0.85, 0.15),
}

# Tramo de cintura a partir del cual la curva usa el desvio completo. Mas corto que
# esto, el desvio se escala con el largo: si no, un tramo corto entre dos pinzas se
# arquea lo mismo que uno largo y la cintura sale mas larga que el objetivo.
SPAN_DESVIO_CINTURA = 6.0


def _desvio_cintura(a: P, b: P) -> float:
    """Desvio de la curva de cintura para el tramo a-b (cm).

    Escala con el largo del tramo: mover las pinzas junta los tramos y, con un
    desvio fijo, la suma de la cintura crecia hasta 0,8 cm y se pasaba de la
    tolerancia. Asi el borde mide lo mismo con las pinzas donde sea, sin tocar el
    ancho de cintura ni la forma del costado (D075).
    """
    return DESVIO_CINTURA * min(1.0, p_dist(a, b) / SPAN_DESVIO_CINTURA)


def _hilo_libre(x0: float, x1: float, darts: tuple[Dart, ...]) -> float:
    """X del hilo: el medio de la cintura, salvo que caiga dentro de una pinza.

    Si el medio cae en una pinza se mueve al medio del tramo libre mas ancho. El
    resto de las ubicaciones deja el hilo donde estaba: moverlo sin necesidad
    cambia la pieza sin motivo.
    """
    medio = (x0 + x1) / 2.0
    dentro = any(min(d.p1[0], d.p2[0]) <= medio <= max(d.p1[0], d.p2[0]) for d in darts)
    if not darts or not dentro:
        return medio
    ocupados = sorted((min(d.p1[0], d.p2[0]), max(d.p1[0], d.p2[0])) for d in darts)
    huecos: list[tuple[float, float]] = []
    cursor = x0
    for lo, hi in ocupados:
        if lo > cursor:
            huecos.append((cursor, lo))
        cursor = max(cursor, hi)
    if cursor < x1:
        huecos.append((cursor, x1))
    if not huecos:
        return (x0 + x1) / 2.0
    lo, hi = max(huecos, key=lambda h: h[1] - h[0])
    return (lo + hi) / 2.0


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
    cintura_tipo: str = "rigida",
    cinturilla_cm: float = CINTURILLA_TERMINADA_CM,
    bolsillos: str = "ninguno",
    bolsillo_tipo: str = "parche",
    bolsillo_ancho: float | None = None,
    bolsillo_alto: float | None = None,
    bolsillo_desde_costado: float | None = None,
    bolsillo_bajo_cintura: float | None = None,
    bolsillo_boca: float | None = None,
) -> CortePattern:
    """Traza la pollera recta. Devuelve piezas cerradas listas para verificar.

    `pinzas` elige el tipo: "cintura" (dos pinzas atras y una adelante, lo de la
    fuente) o "ninguna" (la diferencia cadera-cintura se absorbe en la curva del
    costado). `pinzas_ubicacion` corre las pinzas de cintura sobre el borde:
    "repartidas" (1/3 y 2/3 atras, 1/3 adelante), "al_costado" o "al_centro".
    """
    if cintura_tipo not in CINTURAS:
        raise ValueError(
            f"tipo de cintura desconocido: {cintura_tipo} (opciones: {', '.join(CINTURAS)})"
        )
    if cintura_tipo == "elastica":
        # Con elastico el fruncido reemplaza a las pinzas: no se dibujan.
        pinzas = "ninguna"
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
        if cintura_tipo == "elastica":
            # El cuerpo se frunce sobre la banda: su cintura es mas ancha.
            add_trasera += FRUNCIDO_ELASTICO / 4.0
            add_delantera += FRUNCIDO_ELASTICO / 4.0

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
                curve_down(a, d1.p1, _desvio_cintura(a, d1.p1)),
                Line(d1.p1, d1.apex),
                Line(d1.apex, d1.p2),
                curve_down(d1.p2, d2.p1, _desvio_cintura(d1.p2, d2.p1)),
                Line(d2.p1, d2.apex),
                Line(d2.apex, d2.p2),
                curve_down(d2.p2, j, _desvio_cintura(d2.p2, j)),
                curve_side(j, g, DESVIO_COSTADO, -1.0),
                Line(g, h_t),
                Line(h_t, c),
                Line(c, a),
            ]
        ).closed()
        delantera_outline = Outline(
            [
                curve_down(b, d3.p2, _desvio_cintura(b, d3.p2)),
                Line(d3.p2, d3.apex),
                Line(d3.apex, d3.p1),
                curve_down(d3.p1, q, _desvio_cintura(d3.p1, q)),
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

    # El hilo va en el tramo de cintura mas ancho que no cae dentro de una pinza: con
    # las pinzas al centro o al costado, el punto medio de la pieza puede quedar
    # dentro de una (D075).
    grain_t = (_hilo_libre(0.0, j[0], darts_trasera), 0.0)
    grain_d = (_hilo_libre(q[0], ancho_total, darts_delantera), 0.0)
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
    # Cinturilla: rectangulo (va doblada al medio, alto = 2 x el ancho terminado).
    # ASUNCION: extension de 3 cm para el cierre; ver docs/fuentes.md.
    # El largo sale de la cintura DIBUJADA (dos paneles, sin los huecos de las
    # pinzas), no de la formula: la cintura curva queda ~0,5 cm mas larga y si
    # la cinturilla se corta con la formula, la union no cierra (D072).
    cintura_dibujada = sum(
        seg_length(seg)
        for pieza in (trasera, delantera)
        for seg, etiqueta in zip(pieza.outline.closed().segments, pieza.edges, strict=True)
        if etiqueta == "cintura"
    )
    # Con elastico no hay cruce de cierre: la banda mide la cintura (el elastico va
    # adentro) y el cuerpo se frunce sobre ella.
    cin_largo = (
        cintura + holgura_cintura  # el elastico adentro: la banda mide la cintura
        if cintura_tipo == "elastica"
        else 2.0 * cintura_dibujada + 3.0  # vuelta entera + cruce del cierre
    )
    cinturilla = banda_cinturilla(cin_largo, cinturilla_cm)

    seams: tuple[SeamPair, ...] = ()

    objetivos = (
        MedidaObjetivo(
            name="cintura",
            objetivo_cm=cintura + holgura_cintura,
            # Con elastico la medida que manda es la banda (el elastico adentro); el
            # cuerpo se verifica contra ella por la costura, con el fruncido declarado.
            tramos=(
                (("cinturilla", (0, 1)),)
                if cintura_tipo == "elastica"
                else (_tramo_cintura(trasera), _tramo_cintura(delantera))
            ),
            pinzas=(("trasera", 0), ("trasera", 1), ("delantera", 0)) if con_pinzas else (),
            factor=1.0 if cintura_tipo == "elastica" else 2.0,
            # La cintura curva queda ~0,5 cm mas larga que el recto de la
            # formula; se ajusta al coser (tolerancia de costura habitual).
            tolerancia_cm=0.75,
        ),
        # Cadera: la tela que da la vuelta al cuerpo a la altura de la cadera,
        # medida sobre las dos piezas dibujadas a la mitad (D109). Antes vivia
        # solo en `meta`, que no controla nadie.
        MedidaObjetivo(
            name="cadera",
            objetivo_cm=cadera + holgura_cadera,
            tramos=(("trasera", (0, 0)), ("delantera", (0, 0))),
            factor=2.0,
            modo="ancho",
            altura_cm=h2,
            tolerancia_cm=0.5,
        ),
        # Largo: de la cintura al bajo sobre el centro del delantero, que es
        # donde se mide el largo de una pollera. La trasera mide lo mismo.
        MedidaObjetivo(
            name="largo",
            objetivo_cm=largo,
            tramos=(("delantera", (0, 0)),),
            modo="largo",
            tolerancia_cm=0.5,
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
        opciones={"cintura": cintura_tipo, "bolsillos": bolsillos, "bolsillo_tipo": bolsillo_tipo},
    )
    patron = con_piques(
        replace(
            patron,
            seams=resolver(declaraciones(patron), patron),
            libres=resolver_libres(libres(patron), patron),
        )
    )
    if bolsillos == "ninguno":
        return patron
    if bolsillo_tipo == "vivo":
        from engine.corte.bolsillos import con_bolsillo_vivo

        # el vivo va de a uno: adelante o atras, no en las dos
        donde = "delantero" if bolsillos in ("delantero", "ambos") else "trasero"
        aviso_vivo: tuple[str, ...] = ()
        if bolsillos == "ambos":
            aviso_vivo = (
                "Bolsillo de vivo: va de a uno por vez; el molde trae el delantero. "
                "Para el de atrás, pedilo aparte.",
            )
        from engine.corte.bolsillos import VIVO_BOCA_CM

        con_vivo = con_bolsillo_vivo(
            patron,
            donde,
            boca=bolsillo_boca if bolsillo_boca is not None else VIVO_BOCA_CM,
            desde_costado=bolsillo_desde_costado,
            bajo_cintura=bolsillo_bajo_cintura,
        )
        return replace(con_vivo, warnings=(*con_vivo.warnings, *aviso_vivo))
    from engine.corte.bolsillos import ALTO_CM, ANCHO_CM

    return con_bolsillos(
        patron,
        bolsillos,
        ancho=bolsillo_ancho if bolsillo_ancho is not None else ANCHO_CM,
        alto=bolsillo_alto if bolsillo_alto is not None else ALTO_CM,
        desde_costado=bolsillo_desde_costado,
        bajo_cintura=bolsillo_bajo_cintura,
    )
