"""Remera (camiseta) de tejido de punto, sin pinzas, cortada al hilo.

Bloque sin pinzas derivado del corpiño base de gedwoods/BurdaStyle
(adaptado de Aldrich, 5a ed.): se toman las formulas de cuello, hombro,
sisa y anchos, y se eliminan las pinzas (la tela de punto no las necesita).
Decisiones propias marcadas como ASUNCION inline y en docs/fuentes.md:
- caida del cuello delantero (cuello/5 + 3) y su ancho extra (+0,5);
- hueco de la sisa trasera 2 cm y delantera 3 cm (curva simple);
- altura de copa de manga 0,58 * sisa (tejido de punto, copa baja);
- ancho de boca de manga corta: biceps - 2 cm;
- cuello de rib al 85 % del contorno de escote.

La manga se dimensiona por calculo: su copa mide lo mismo que la suma de
las sisas delantera y trasera (tolerancia 0,5 cm), resuelto por biseccion
sobre el ancho de biceps. Nada sale de un LLM.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from engine.corte.costuras import HOLGURA_COPA, rangos_borde, resolver, resolver_libres
from engine.corte.costuras.remera import DECLARACION, LIBRES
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
    seg_length,
    split_segment,
)
from engine.corte.medidas import MedidasCuerpo
from engine.corte.patron import (
    CortePattern,
    Dart,
    MedidaObjetivo,
    Piece,
)
from engine.corte.piques import con_piques

TOLERANCIA_COPA = 0.4
# El codo cae a esta fraccion del tramo sobaco-puno (ASUNCION: 0,45, el codo a
# unos 33 cm del hombro en un brazo de 58).
FRACCION_CODO = 0.45
# Pinza de codo: boca de 2,5 cm y 8 cm de largo desde el borde de la espalda.
# ASUNCION: es la medida clasica para que el codo doble sin tirar; ver
# docs/fuentes.md.
# Holgura de manga sobre el contorno de brazo (D116): el ancho del tubo sale del brazo,
# no del largo de copa. 3 cm de contorno es lo habitual en manga encajada de punto
# (2 a 4 cm); el ancho ya no se mueve si cambia la copa.
HOLGURA_MANGA = 3.0
PINZA_CODO_ANCHO = 2.5
PINZA_CODO_LARGO = 8.0
# Forma del escote delantero. La espalda queda redonda y baja como en la fuente: lo que
# se elige es el delantero, que es lo que se ve.
ESCOTES = ("redondo", "en_v", "cuadrado", "barco")


@dataclass(frozen=True)
class BodiceHalf:
    """Media pieza de cuerpo trazada, con el escote ya resuelto.

    `neck_count` dice cuantos segmentos ocupa el escote (1 en redondo, en V y barco; 2 en
    cuadrado), asi el que arma la pieza sabe donde empieza el hombro sin contar a mano.
    """

    segs: list[Segment]
    neck_count: int
    hombro: P
    axila: P
    centro: P

    @property
    def escote(self) -> Outline:
        return Outline(self.segs[: self.neck_count])

    @property
    def sisa(self) -> Outline:
        i = self.neck_count + 1
        return Outline(self.segs[i : i + 1])

    @property
    def edges(self) -> tuple[str, ...]:
        return ("cuello",) * self.neck_count + (
            "hombro",
            "sisa",
            "costado",
            "dobladillo",
            "centro_doblado",
        )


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


def _escote_redondo(a: P, g: P, caida: float, ang: float) -> Segment:
    """Escote redondo: sale horizontal del centro y llega al hombro a 90 grados."""
    k = caida * 0.4
    return Cubic(a, (g[0] * 0.6, caida), (g[0] - k * math.sin(ang), k * math.cos(ang)), g)


def _escote_delantero(a: P, g: P, caida: float, ang: float, tipo: str) -> list[Segment]:
    """Segmentos del escote delantero, de la punta del hombro (g) al centro (a)."""
    if tipo == "en_v":
        return [Line(a, g)]
    if tipo == "cuadrado":
        # Cruza recto desde el centro y sube recto hasta el hombro: dos tramos.
        return [Line(a, (g[0], caida)), Line((g[0], caida), g)]
    if tipo == "barco":
        # Ancho y casi sin caida: la curva se apoya apenas abajo de la linea del hombro.
        return [curve_through(a, (g[0] * 0.55, caida * 0.35), g)]
    return [_escote_redondo(a, g, caida, ang)]


def _bodice_half(
    medidas: MedidasCuerpo,
    ancho: float,
    largo: float,
    delantera: bool,
    escote: str = "redondo",
    escote_cm: float | None = None,
) -> BodiceHalf:
    """Media pieza de cuerpo (se corta al hilo, centro en x=0).

    Devuelve (segmentos, punta_hombro, axila, cuello_puntos) con el
    contorno: escote, hombro, sisa, costado, bajo, centro.
    """
    cuello = medidas.cuello
    sisa = medidas.sisa
    hombro = medidas.hombro
    drop_hombro = sisa / 5.0 - 0.7  # fuente, paso 10 del corpiño

    if escote not in ESCOTES:
        raise ValueError(f"escote desconocido: {escote} (opciones: {', '.join(ESCOTES)})")
    if delantera:
        caida = cuello / 5.0 + 3.0  # ASUNCION
        ancho_cuello = cuello / 5.0 + 0.5  # ASUNCION
        hueco = 3.0  # ASUNCION
        if escote == "barco":
            # Barco: bien ancho y casi sin caida.
            # ASUNCION: el barco ensancha 2 cm por mitad, con tope en 10,5
            # para que en los talles grandes no se escape del ancho de
            # escote que el verificador acepta (hasta 11 cm).
            ancho_cuello = min(cuello / 5.0 + 2.0, 10.5)
            caida = 2.0
        if escote_cm is not None:
            caida = escote_cm
    else:
        caida = 1.5  # fuente, paso 2
        ancho_cuello = cuello / 5.0 - 0.2  # fuente, paso 8
        hueco = 2.0  # ASUNCION
        if escote == "barco":
            # El barco es igual adelante y atras: mismo ancho y misma caida.
            # ASUNCION: el barco ensancha 2 cm por mitad, con tope en 10,5
            # para que en los talles grandes no se escape del ancho de
            # escote que el verificador acepta (hasta 11 cm).
            ancho_cuello = min(cuello / 5.0 + 2.0, 10.5)
            caida = 2.0

    a: P = (0.0, caida)
    g: P = (ancho_cuello, 0.0)
    # Escote redondo: sale horizontal del centro (queda liso al abrir el doblez) y sube
    # vertical al hombro, como en un molde de remera estandar.
    # Llega al hombro a 90 grados (perpendicular a la linea del hombro): esquina limpia.
    ang = math.atan2(drop_hombro, max((hombro**2 - drop_hombro**2) ** 0.5, 1.0))
    neck: list[Segment] = (
        _escote_delantero(a, g, caida, ang, escote)
        if delantera
        else [_escote_redondo(a, g, caida, ang)]
    )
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
    segs: list[Segment] = [*neck, shoulder, armhole, side, hem, center]
    return BodiceHalf(segs=segs, neck_count=len(neck), hombro=i_pt, axila=underarm, centro=a)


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


def cap_con_holgura(armhole_e: float, armhole_d: float) -> tuple[float, float, float]:
    """Largo de copa y de cada mitad, con la holgura de copa repartida mitad y mitad."""
    media = HOLGURA_COPA / 2.0
    return armhole_e + armhole_d + HOLGURA_COPA, armhole_e + media, armhole_d + media


def _draft_sleeve(
    brazo: float,
    sisa: float,
    largo_manga: float,
    boca: float | None = None,
    codo: float = 0.0,
    pinza_codo: float = 0.0,
    largo_pinza: float = PINZA_CODO_LARGO,
    target_espalda: float | None = None,
    target_delantera: float | None = None,
) -> MangaTrazo:
    """Manga encajada: el ancho del tubo sale del brazo y la copa de la sisa.

    El biceps es `(brazo + HOLGURA_MANGA) / 2`: la manga se mide contra el brazo, no
    contra el largo de copa, asi una copa mas larga no infla la manga (D116). La forma
    de cada mitad de copa se resuelve por biseccion sobre `k` para que mida su sisa mas
    la holgura de copa.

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

    def media_copa(
        w: float, izquierda: bool, k: float = 1.0, h: float | None = None
    ) -> Cubic:
        """Media copa en S. `k` escala la altura de los puntos de control: con k=0 la
        media copa es la mas larga y se acorta al crecer k."""
        alto = altura if h is None else h
        top: P = (0.0, 0.0)
        axila: P = (-w, alto) if izquierda else (w, alto)
        if izquierda:
            # Espalda: sube empinada desde la axila y se aplana arriba.
            return Cubic(axila, (-w * 0.9, alto * 0.38 * k), (-w * 0.45, 0.0), top)
        # Delantera: algo mas profunda que la de la espalda.
        return Cubic(top, (w * 0.4, 0.0), (w * 0.85, alto * 0.45 * k), axila)

    w = (brazo + HOLGURA_MANGA) / 2.0

    # El ancho sale del brazo, asi que el largo de copa lo resuelve la altura de copa:
    # con un tubo ancho y una copa alta, la copa se pasa de largo y no entra en la sisa.
    # Se mantiene la altura de la regla (0,58 de la sisa) mientras alcance y, si no, se
    # mueve lo justo hasta que cada mitad llegue a su sisa mas la holgura (D116).
    def _alcanza(h: float, objetivo: float, izquierda: bool) -> bool:
        largo_max = seg_length(media_copa(w, izquierda, 0.0, h))
        largo_min = seg_length(media_copa(w, izquierda, 2.0, h))
        return largo_min - 1e-9 <= objetivo <= largo_max + 1e-9

    objetivos = [
        (objetivo, izquierda)
        for objetivo, izquierda in ((target_espalda, True), (target_delantera, False))
        if objetivo is not None
    ]
    if objetivos and not all(_alcanza(altura, obj, izq) for obj, izq in objetivos):
        base = altura
        for paso in range(1, 121):
            for h in (base - 0.25 * paso, base + 0.25 * paso):
                if h <= 0.0:
                    continue
                if all(_alcanza(h, obj, izq) for obj, izq in objetivos):
                    altura = h
                    break
            else:
                continue
            break

    # Cada mitad de la copa tiene que medir lo que SU sisa, no solo la suma: si la
    # copa se ajusta nada mas que al total, la mitad de la espalda puede caer en la
    # sisa delantera (0,5 cm en el talle M) y la manga se cose torcida. Se resuelve
    # la forma de cada mitad por biseccion sobre `k`, sin mover el biceps ni el alto
    # de copa, asi el molde cambia de forma y no de medida (D074).
    def _k_para(objetivo: float, izquierda: bool) -> float:
        lo_k, hi_k = 0.0, 2.0
        for _ in range(60):
            mid_k = (lo_k + hi_k) / 2.0
            # El largo baja al crecer k (los puntos de control se acercan a la cuerda).
            if seg_length(media_copa(w, izquierda, mid_k)) > objetivo:
                lo_k = mid_k
            else:
                hi_k = mid_k
        return (lo_k + hi_k) / 2.0

    k_esp = _k_para(target_espalda, True) if target_espalda else 1.0
    k_del = _k_para(target_delantera, False) if target_delantera else 1.0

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
    cap = Outline([media_copa(w, True, k_esp), media_copa(w, False, k_del)])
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
    escote: str = "redondo",
    escote_cm: float | None = None,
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
    espalda_half = _bodice_half(medidas, ancho, largo, False, escote=escote)
    delantera_half = _bodice_half(medidas, ancho, largo, True, escote=escote, escote_cm=escote_cm)

    espalda = Piece(
        key="espalda",
        outline=Outline(espalda_half.segs).closed(),
        cut=1,
        fold=True,
        grainline=((2.0, 5.0), (2.0, largo - 5.0)),
        edges=espalda_half.edges,
    )
    delantera = Piece(
        key="delantera",
        outline=Outline(delantera_half.segs).closed(),
        cut=1,
        fold=True,
        grainline=((2.0, delantera_half.centro[1] + 4.0), (2.0, largo - 5.0)),
        edges=delantera_half.edges,
    )

    armhole_e = espalda_half.sisa.length()
    armhole_d = delantera_half.sisa.length()
    _copa_total, copa_espalda, copa_delantera = cap_con_holgura(armhole_e, armhole_d)
    sleeve = _draft_sleeve(
        medidas.brazo,
        medidas.sisa,
        largo_manga,
        target_espalda=copa_espalda,
        target_delantera=copa_delantera,
    )
    manga = Piece(
        key="manga",
        outline=sleeve.outline,
        cut=2,
        darts=(sleeve.pinza,) if sleeve.pinza is not None else (),
        grainline=((0.0, 2.0), (0.0, largo_manga - 2.0)),
        edges=sleeve.edges,
    )

    escote_largo = espalda_half.escote.length() + delantera_half.escote.length()
    # El escote dibujado es media prenda: la tira da la vuelta entera, asi que su
    # largo es el 85 % del escote completo (2 x el dibujado). Con media pieza la
    # banda quedaba a la mitad y el verificador no lo veia: comparaba mitad contra
    # mitad (D103).
    rib_largo = 2.0 * escote_largo * 0.85  # ASUNCION: rib al 85 % del escote entero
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

    # Mapa de costuras: la declaracion vive en engine/corte/costuras/remera.py, por
    # nombre de pieza y de borde. Aca solo se resuelve contra las piezas ya trazadas.
    objetivos = (
        MedidaObjetivo(
            name="busto",
            objetivo_cm=medidas.busto + holgura_busto,
            tramos=(
                *rangos_borde(espalda, "dobladillo"),
                *rangos_borde(delantera, "dobladillo"),
            ),
            factor=2.0,
            tolerancia_cm=0.3,
        ),
    )
    patron = CortePattern(
        familia="remera",
        talle=talle,
        pieces=(espalda, delantera, manga, cuello),
        seams=(),
        objetivos=objetivos,
        warnings=avisos,
        meta={
            "sisa_espalda": armhole_e,
            "sisa_delantera": armhole_d,
            "copa": sleeve.outline.sub_outline(*sleeve.copa).length(),
            "biceps": sleeve.biceps,
            "escote": escote_largo,
        },
    )
    return con_piques(
        replace(
            patron,
            seams=resolver(DECLARACION, patron),
            libres=resolver_libres(LIBRES, patron),
        )
    )
