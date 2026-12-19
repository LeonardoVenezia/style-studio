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
from dataclasses import dataclass

from engine.corte.geometry import (
    Cubic,
    Line,
    Outline,
    P,
    Segment,
    curve_through,
    p_add,
    p_dist,
    p_lerp,
    p_perp,
    p_scale,
    p_sub,
    p_unit,
    split_segment,
)
from engine.corte.medidas import MedidasCuerpo
from engine.corte.patron import (
    CortePattern,
    Dart,
    MedidaObjetivo,
    Piece,
    SeamPair,
)

TOLERANCIA_COPA = 0.4
# El codo cae a esta fraccion del tramo sobaco-puno (ASUNCION: 0,45, el codo a
# unos 33 cm del hombro en un brazo de 58).
FRACCION_CODO = 0.45
# Pinza de codo: boca de 2,5 cm y 8 cm de largo desde el borde de la espalda.
# ASUNCION: es la medida clasica para que el codo doble sin tirar; ver
# docs/fuentes.md.
PINZA_CODO_ANCHO = 2.5
PINZA_CODO_LARGO = 8.0


@dataclass(frozen=True)
class MangaTrazo:
    """Trazo de la manga con las etiquetas de borde y el indice de cada tramo.

    Las costuras se declaran con estos indices y no con numeros escritos a mano:
    con pinza de codo el lado de la manga se parte en cuatro tramos y cualquier
    indice fijo pasaria a apuntar a otra cosa.
    """

    outline: Outline
    biceps: float
    edges: tuple[str, ...]
    pinza: Dart | None
    copa: tuple[int, int]
    lado_derecho: tuple[int, int]
    boca: tuple[int, int]
    lado_izquierdo: tuple[tuple[int, int], ...]
    pinza_tramos: tuple[int, int] | None

    @property
    def pinza_intake(self) -> float:
        """Boca de la pinza de codo (cm); 0 si la manga no lleva pinza."""
        if self.pinza is None:
            return 0.0
        return p_dist(self.pinza.p1, self.pinza.p2)

    @property
    def pinza_largo(self) -> float:
        """Largo de la pinza de codo (cm) desde el borde hasta la punta."""
        if self.pinza is None:
            return 0.0
        return p_dist(p_lerp(self.pinza.p1, self.pinza.p2, 0.5), self.pinza.apex)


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


def _t_por_altura(seg: Segment, y: float) -> float:
    """Parametro donde el lado de la manga (que sube) corta la altura `y`."""
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if seg.point_at(mid)[1] > y:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def _t_por_cuerda(seg: Segment, t0: float, objetivo: float, adelante: bool) -> float:
    """Parametro t, a partir de `t0`, donde la distancia a P(t0) llega a `objetivo`.

    Se mide sobre la cuerda y no sobre el arco: en un lado casi recto la
    diferencia es de milesimas de cm.
    """
    extremo = 1.0 if adelante else 0.0
    origen = seg.point_at(t0)
    if p_dist(seg.point_at(extremo), origen) <= objetivo:
        return extremo
    lo, hi = t0, extremo
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if p_dist(seg.point_at(mid), origen) < objetivo:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def _lado_con_pinza(
    lado: Segment, y_codo: float, ancho: float, largo: float
) -> tuple[list[Segment], Dart]:
    """Parte el lado en la linea del codo y abre la pinza hacia adentro de la manga.

    Devuelve los cuatro tramos del lado (bajo, pata, pata, alto) y la pinza. Al
    coser se unen las dos patas: ahi la manga toma la forma del codo doblado.
    """
    t_codo = _t_por_altura(lado, y_codo)
    t1 = _t_por_cuerda(lado, t_codo, ancho / 2.0, adelante=False)
    t2 = _t_por_cuerda(lado, t_codo, ancho / 2.0, adelante=True)
    bajo, resto = split_segment(lado, t1)
    medio, alto = split_segment(resto, (t2 - t1) / (1.0 - t1))
    p1 = bajo.b
    p2 = medio.b
    centro = p_lerp(p1, p2, 0.5)
    normal = p_perp(p_unit(p_sub(p2, p1)))
    if normal[0] < 0.0:
        normal = p_scale(normal, -1.0)
    apex = p_add(centro, p_scale(normal, largo))
    if apex[0] >= -0.5:
        raise ValueError(f"pinza de codo degenerada: la punta cae en x={apex[0]:.2f}")
    return [bajo, Line(p1, apex), Line(apex, p2), alto], Dart(p1=p1, p2=p2, apex=apex)


def _draft_sleeve(
    target_cap: float,
    sisa: float,
    largo_manga: float,
    boca: float | None = None,
    codo: float = 0.0,
    pinza_codo: float = 0.0,
    largo_pinza: float = PINZA_CODO_LARGO,
) -> MangaTrazo:
    """Manga cuya copa mide `target_cap`. Resuelve el biceps por biseccion
    (determinista, 60 iteraciones ~ exactitud 1e-12).

    `boca` es el ancho total del puno: si no viene, el clasico de manga corta
    (biceps - 4 cm, o sea 2 cm menos por lado). Para manga larga se pasa el
    puno real y los lados se angostan hacia abajo.

    `codo` adelanta el tramo de abajo del codo (cm): los dos lados pasan por un
    punto corrido hacia adelante en la linea del codo, asi la manga acompaña el
    brazo en vez de bajar como un tubo. 0 = manga recta.

    `pinza_codo` abre una pinza de ese ancho (cm) en el lado de la espalda, con
    la punta `largo_pinza` cm adentro de la manga. 0 = manga sin pinza.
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
    # Linea del codo: a esta altura el lado se adelanta `codo` cm.
    y_codo = altura + (largo_manga - altura) * FRACCION_CODO
    if codo:
        t = (y_codo - altura) / (largo_manga - altura)
        x_codo = w + (cuff - w) * t
        lado_der: Segment = curve_through(u2, (x_codo + codo, y_codo), c1)
        lado_izq: Segment = curve_through(c2, (-x_codo + codo, y_codo), u1)
    else:
        lado_der = Line(u2, c1)
        lado_izq = Line(c2, u1)
    # La pinza va del lado de la espalda (izquierda): se parte ese lado en cuatro
    # tramos y las dos patas se cosen entre si.
    tramos_izq: list[Segment]
    pinza: Dart | None = None
    if pinza_codo > 0.0:
        tramos_izq, pinza = _lado_con_pinza(lado_izq, y_codo, pinza_codo, largo_pinza)
    else:
        tramos_izq = [lado_izq]
    cap = cap_outline(w)
    segs: list[Segment] = [
        cap.segments[0],
        cap.segments[1],
        lado_der,
        Line(c1, c2),
        *tramos_izq,
    ]
    bordes = ["copa", "copa", "lado_manga", "dobladillo"]
    if pinza is None:
        bordes.append("lado_manga")
        lado_izq_tramos: tuple[tuple[int, int], ...] = ((4, 5),)
        pinza_tramos: tuple[int, int] | None = None
    else:
        bordes.extend(["lado_manga", "pinza", "pinza", "lado_manga"])
        lado_izq_tramos = ((4, 5), (7, 8))
        pinza_tramos = (5, 7)
    return MangaTrazo(
        outline=Outline(segs).closed(),
        biceps=w,
        edges=tuple(bordes),
        pinza=pinza,
        copa=(0, 2),
        lado_derecho=(2, 3),
        boca=(3, 4),
        lado_izquierdo=lado_izq_tramos,
        pinza_tramos=pinza_tramos,
    )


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
    sleeve = _draft_sleeve(armhole_e + armhole_d, medidas.sisa, largo_manga)
    manga = Piece(
        key="manga",
        outline=sleeve.outline,
        cut=2,
        darts=(sleeve.pinza,) if sleeve.pinza is not None else (),
        grainline=((0.0, 2.0), (0.0, largo_manga - 2.0)),
        edges=sleeve.edges,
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
            (("manga", sleeve.copa),),
            (("espalda", (2, 3)), ("delantera", (2, 3))),
            ease_cm=0.0,
        ),
        # Tubo de la manga: los dos bordes bajo la copa se cosen entre si (sobaco).
        # En la prenda real va en la misma pasada que el costado, desde la manga al bajo.
        SeamPair(
            "manga_tubo",
            (("manga", sleeve.lado_derecho),),
            tuple(("manga", r) for r in sleeve.lado_izquierdo),
            ease_cm=0.0,
        ),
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
            "copa": sleeve.outline.sub_outline(*sleeve.copa).length(),
            "biceps": sleeve.biceps,
            "escote": escote,
        },
    )
