"""Remera (camiseta) de tejido de punto, sin pinzas, cortada al hilo.

Bloque sin pinzas derivado del corpiño base de gedwoods/BurdaStyle
(adaptado de Aldrich, 5a ed.): se toman las formulas de cuello, hombro,
sisa y anchos, y se eliminan las pinzas (la tela de punto no las necesita).
Decisiones propias marcadas como ASUNCION inline y en docs/fuentes.md:
- caida del cuello delantero (cuello/5 + 3) y su ancho extra (+0,5);
- hueco de la sisa trasera 2 cm y delantera 3 cm (curva simple);
- altura de copa de manga 0,55 * sisa (tejido de punto, copa baja);
- ancho de boca de manga corta: biceps - 2 cm;
- cuello de rib al 85 % del contorno de escote.

La manga se dimensiona por calculo: su copa mide lo mismo que la suma de
las sisas delantera y trasera (tolerancia 0,4 cm), resuelto por biseccion
sobre el ancho de biceps. Nada sale de un LLM.
"""

from __future__ import annotations

import math

from engine.corte.geometry import Cubic, Line, Outline, P, curve_through, p_add, p_lerp
from engine.corte.medidas import MedidasCuerpo
from engine.corte.patron import (
    CortePattern,
    MedidaObjetivo,
    Piece,
    SeamPair,
)

TOLERANCIA_COPA = 0.4
# El codo cae a esta fraccion del tramo sobaco-puno (ASUNCION: 0,45, el codo a
# unos 33 cm del hombro en un brazo de 58).
FRACCION_CODO = 0.45


def _armhole(shoulder: P, underarm: P, hueco: float) -> Cubic:
    """Sisa simple: curva del hombro a la axila, hundida `hueco` cm."""
    mid = p_lerp(shoulder, underarm, 0.5)
    through = p_add(mid, (-hueco * 2.0, 0.0))
    return curve_through(shoulder, through, underarm)


def _bodice_half(
    medidas: MedidasCuerpo,
    ancho: float,
    largo: float,
    delantera: bool,
) -> tuple[list[Cubic | Line], P, P, P]:
    """Media pieza de cuerpo (se corta al hilo, centro en x=0).

    Devuelve (segmentos, punta_hombro, axila, cuello_puntos) con el
    contorno: escote, hombro, sisa, costado, bajo, centro.
    """
    cuello = medidas.cuello
    sisa = medidas.sisa
    hombro = medidas.hombro
    drop_hombro = sisa / 5.0 - 0.7  # fuente, paso 10 del corpiño

    if delantera:
        caida = cuello / 5.0 + 3.0  # ASUNCION
        ancho_cuello = cuello / 5.0 + 0.5  # ASUNCION
        hueco = 3.0  # ASUNCION
    else:
        caida = 1.5  # fuente, paso 2
        ancho_cuello = cuello / 5.0 - 0.2  # fuente, paso 8
        hueco = 2.0  # ASUNCION

    a: P = (0.0, caida)
    g: P = (ancho_cuello, 0.0)
    # Escote redondo: sale horizontal del centro (queda liso al abrir el doblez) y sube
    # vertical al hombro, como en un molde de remera estandar.
    # Llega al hombro a 90 grados (perpendicular a la linea del hombro): esquina limpia.
    k = caida * 0.4
    ang = math.atan2(drop_hombro, max((hombro**2 - drop_hombro**2) ** 0.5, 1.0))
    neck = Cubic(a, (g[0] * 0.6, caida), (g[0] - k * math.sin(ang), k * math.cos(ang)), g)
    # Hombro: largo `hombro` con caida `drop_hombro` (fuente, pasos 10-11,
    # sin el cm de pinza por ser tejido de punto).
    run = max((hombro**2 - drop_hombro**2) ** 0.5, 1.0)
    i_pt: P = (g[0] + run, g[1] + drop_hombro)
    shoulder = Line(g, i_pt)
    # Axila en el marco comun (fuente: A a 1,5 del borde, A->B = sisa + 0,5),
    # igual para delantera y espalda aunque caiga el escote.
    underarm: P = (ancho, 1.5 + sisa + 0.5)
    armhole = _armhole(i_pt, underarm, hueco)
    hem_y = largo
    side = Line(underarm, (ancho, hem_y))
    hem = Line((ancho, hem_y), (0.0, hem_y))
    center = Line((0.0, hem_y), a)
    return [neck, shoulder, armhole, side, hem, center], i_pt, underarm, a


def _draft_sleeve(
    target_cap: float,
    sisa: float,
    largo_manga: float,
    boca: float | None = None,
    codo: float = 0.0,
) -> tuple[Outline, float]:
    """Manga cuya copa mide `target_cap`. Resuelve el biceps por biseccion
    (determinista, 60 iteraciones ~ exactitud 1e-12).

    `boca` es el ancho total del puno: si no viene, el clasico de manga corta
    (biceps - 4 cm, o sea 2 cm menos por lado). Para manga larga se pasa el
    puno real y los lados se angostan hacia abajo.

    `codo` adelanta el tramo de abajo del codo (cm): los dos lados pasan por un
    punto corrido hacia adelante en la linea del codo, asi la manga acompaña el
    brazo en vez de bajar como un tubo. 0 = manga recta.
    """
    altura = sisa * 0.58  # ASUNCION: copa de tejido de punto (algo mas baja que en tejido plano)

    def cap_outline(w: float) -> Outline:
        top: P = (0.0, 0.0)
        left: P = (-w, altura)
        right: P = (w, altura)
        # Copa en S: sube empinada desde la axila y se aplana arriba. El lado de la
        # delantera (derecha) es algo mas profundo que el de la espalda (izquierda).
        return Outline(
            [
                Cubic(left, (-w * 0.9, altura * 0.38), (-w * 0.45, 0.0), top),
                Cubic(top, (w * 0.4, 0.0), (w * 0.85, altura * 0.45), right),
            ]
        )

    lo, hi = 4.0, 40.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if cap_outline(mid).length() < target_cap:
            lo = mid
        else:
            hi = mid
    w = (lo + hi) / 2.0
    cuff = w - 2.0 if boca is None else boca / 2.0  # ASUNCION: manga corta, 2 cm menos por lado
    u1: P = (-w, altura)
    u2: P = (w, altura)
    c2: P = (-cuff, largo_manga)
    c1: P = (cuff, largo_manga)
    # Curva del codo: a partir de la linea del codo el lado se adelanta `codo` cm.
    # Los dos lados llevan el mismo corrimiento, asi el tubo sigue cerrando.
    if codo:
        y_codo = altura + (largo_manga - altura) * FRACCION_CODO
        t = (y_codo - altura) / (largo_manga - altura)
        x_codo = w + (cuff - w) * t
        lado_der: Line | Cubic = curve_through(u2, (x_codo + codo, y_codo), c1)
        lado_izq: Line | Cubic = curve_through(c2, (-x_codo + codo, y_codo), u1)
    else:
        lado_der = Line(u2, c1)
        lado_izq = Line(c2, u1)
    cap = cap_outline(w)
    segs: list[Cubic | Line] = [
        cap.segments[0],
        cap.segments[1],
        lado_der,
        Line(c1, c2),
        lado_izq,
    ]
    return Outline(segs).closed(), w


def draft_remera(
    medidas: MedidasCuerpo,
    talle: str = "M",
    largo: float = 62.0,
    largo_manga: float = 20.0,
    holgura_busto: float = 8.0,
) -> CortePattern:
    """Traza la remera: espalda y delantera al hilo, manga y cuello."""
    ancho = (medidas.busto + holgura_busto) / 4.0
    # La manga no puede ser mas corta que su copa (+4 cm de caida): si no, la boca queda
    # por encima de la axila y el contorno se cruza. Se sube al minimo y se avisa.
    avisos: tuple[str, ...] = ()
    manga_min = medidas.sisa * 0.58 + 4.0
    if largo_manga < manga_min:
        avisos = (
            f"La manga mas corta que entra en este talle mide {manga_min:.0f} cm "
            f"(pediste {largo_manga:.0f}); la dejé en {manga_min:.0f} cm.",
        )
        largo_manga = manga_min
    segs_e, hombro_e, axila_e, a_e = _bodice_half(medidas, ancho, largo, False)
    segs_d, hombro_d, axila_d, a_d = _bodice_half(medidas, ancho, largo, True)
    _ = (hombro_e, axila_e, hombro_d, axila_d, a_e, a_d)

    espalda = Piece(
        key="espalda",
        outline=Outline(segs_e).closed(),
        cut=1,
        fold=True,
        grainline=((2.0, 5.0), (2.0, largo - 5.0)),
        edges=("cuello", "hombro", "sisa", "costado", "dobladillo", "centro_doblado"),
    )
    delantera = Piece(
        key="delantera",
        outline=Outline(segs_d).closed(),
        cut=1,
        fold=True,
        grainline=((2.0, medidas.cuello / 5.0 + 3.0 + 4.0), (2.0, largo - 5.0)),
        edges=("cuello", "hombro", "sisa", "costado", "dobladillo", "centro_doblado"),
    )

    armhole_e = Outline(segs_e[2:3]).length()
    armhole_d = Outline(segs_d[2:3]).length()
    sleeve_outline, biceps = _draft_sleeve(armhole_e + armhole_d, medidas.sisa, largo_manga)
    manga = Piece(
        key="manga",
        outline=sleeve_outline,
        cut=2,
        grainline=((0.0, 2.0), (0.0, largo_manga - 2.0)),
        edges=("copa", "copa", "lado_manga", "dobladillo", "lado_manga"),
    )

    escote = Outline(segs_e[0:1]).length() + Outline(segs_d[0:1]).length()
    rib_largo = escote * 0.85  # ASUNCION: rib al 85 %
    cuello = Piece(
        key="cuello",
        outline=Outline(
            [
                Line((0.0, 0.0), (rib_largo, 0.0)),
                Line((rib_largo, 0.0), (rib_largo, 3.5)),
                Line((rib_largo, 3.5), (0.0, 3.5)),
                Line((0.0, 3.5), (0.0, 0.0)),
            ]
        ),
        cut=1,
        grainline=((0.0, 1.75), (rib_largo, 1.75)),
        edges=("rib", "rib", "rib", "rib"),
    )

    # Mapa de costuras. Las piezas de torso son medias piezas cortadas al doblez: cada
    # una da el panel entero y cada costura se declara una vez (vale para los dos lados,
    # en espejo). La manga se corta 2 veces: una manga por lado.
    seams = (
        SeamPair("hombro", (("espalda", (1, 2)),), (("delantera", (1, 2)),), ease_cm=0.0),
        SeamPair("costado", (("espalda", (3, 4)),), (("delantera", (3, 4)),), ease_cm=0.0),
        # La copa (2 tramos) se cose contra la sisa completa (del. + esp.).
        SeamPair(
            "copa_sisa",
            (("manga", (0, 2)),),
            (("espalda", (2, 3)), ("delantera", (2, 3))),
            ease_cm=0.0,
        ),
        # Tubo de la manga: los dos bordes bajo la copa se cosen entre si (sobaco).
        # En la prenda real va en la misma pasada que el costado, desde la manga al bajo.
        SeamPair("manga_tubo", (("manga", (2, 3)),), (("manga", (4, 5)),), ease_cm=0.0),
        # El rib se cierra en anillo por sus dos extremos cortos.
        SeamPair("cuello_anillo", (("cuello", (1, 2)),), (("cuello", (3, 4)),), ease_cm=0.0),
        # El rib se cose al escote estirado: mide el 85 % del escote (ASUNCION), o sea
        # 0,15 x escote menos que el borde del escote.
        SeamPair(
            "cuello_escote",
            (("cuello", (0, 1)),),
            (("espalda", (0, 1)), ("delantera", (0, 1))),
            ease_cm=rib_largo - escote,
        ),
    )
    objetivos = (
        MedidaObjetivo(
            name="busto",
            objetivo_cm=medidas.busto + holgura_busto,
            tramos=(("espalda", (4, 5)), ("delantera", (4, 5))),
            factor=2.0,
            tolerancia_cm=0.3,
        ),
    )
    return CortePattern(
        familia="remera",
        talle=talle,
        pieces=(espalda, delantera, manga, cuello),
        seams=seams,
        objetivos=objetivos,
        warnings=avisos,
        meta={
            "sisa_espalda": armhole_e,
            "sisa_delantera": armhole_d,
            "copa": sleeve_outline.sub_outline(0, 2).length(),
            "biceps": biceps,
            "escote": escote,
        },
    )
