"""Vestido de punto: cuerpo de remera y falda recta unidos en la cintura.

El cuerpo sale del mismo bloque que la remera (escote, hombro, sisa y copa, ver
`remera.py`) y la falda es la pollera recta (`pollera.py`). Lo propio del vestido
es la cintura: el cuerpo baja del sobaco a la cintura, y el borde de cintura del
cuerpo es el espejo del de la falda, con las mismas pinzas, para que la costura
de cintura cierre exacto y las pinzas queden continuas (suben en el cuerpo y
bajan en la falda).

Decisiones propias (ASUNCION, ver docs/fuentes.md):
- la cintura queda a `nuca_a_cintura` del hombro (estimacion del bloque de
  corpiño, la misma que usa el pantalon para el tiro);
- las pinzas de cintura del cuerpo tienen el mismo ancho y el mismo largo que
  las de la falda, asi la pinza es una sola que cruza la costura;
- el costado del cuerpo va del sobaco a la cintura con la misma curva suave que
  el costado de la falda (desvio 0,5 cm);
- holguras: 8 cm de busto (remera de punto), 1 cm de cintura y 3 cm de cadera
  (pollera recta). Una sola tela de punto para todo el vestido.

Nombres de pieza (estables, los usa el carril 3D): `cuerpo_espalda`,
`cuerpo_delantera`, `falda_trasera`, `falda_delantera`, `manga`, `cuello`.
"""

from __future__ import annotations

from dataclasses import replace

from engine.corte.costuras import rangos_borde, resolver, resolver_libres
from engine.corte.costuras.vestido import LIBRES, declaraciones
from engine.corte.geometry import Cubic, Line, Outline, P, p_add, p_lerp, p_scale, p_unit
from engine.corte.medidas import MedidasCuerpo
from engine.corte.patron import CortePattern, Dart, MedidaObjetivo, Piece, SeamPair
from engine.corte.piques import con_piques
from engine.corte.pollera import (
    DESVIO_CINTURA,
    PINZA_ANCHO,
    PINZA_ANCHO_ANCHO,
    PINZA_DELANTERA_LARGO,
    PINZA_TRASERA_1_LARGO,
    PINZA_TRASERA_2_LARGO,
    SUBIDA_CINTURA,
    UMBRAL_CADERA_CINTURA,
    draft_pollera,
)
from engine.corte.remera import (
    PINZA_CODO_ANCHO,
    _bodice_half,
    _draft_sleeve,
    cap_con_holgura,
)
from engine.corte.trazado import curve_side, curve_up

DESVIO_COSTADO = 0.5
ALTO_RIB = 3.5
# Desde este largo (hombro a puno) la manga se traza larga: los lados se angostan
# hasta el puno en vez de bajar rectos como en la manga corta.
MANGA_LARGA_MIN = 40.0
HOLGURA_PUNO = 2.0  # ASUNCION: puno de punto 2 cm mas que la muneca
CODO_CM = 1.5  # ASUNCION: cuanto se adelanta la manga en la linea del codo


def _pinzas_cintura(medidas: MedidasCuerpo) -> tuple[float, list[tuple[float, float, float]]]:
    """Ancho de pinza y (fraccion, ancho, largo) de las pinzas traseras y delanteras.

    Son las mismas que usa la pollera recta: si cambian alla, cambian aca.
    """
    amplio = (medidas.cadera - medidas.cintura) > UMBRAL_CADERA_CINTURA
    ancho = PINZA_ANCHO_ANCHO if amplio else PINZA_ANCHO
    traseras = [(1.0 / 3.0, ancho, PINZA_TRASERA_1_LARGO), (2.0 / 3.0, ancho, PINZA_TRASERA_2_LARGO)]
    delanteras = [(1.0 / 3.0, ancho, PINZA_DELANTERA_LARGO)]
    return ancho, traseras + delanteras


def _cintura(
    medidas: MedidasCuerpo, delantera: bool, y_cintura: float
) -> tuple[list[Line | Cubic], list[Dart], float]:
    """Borde de cintura del cuerpo: espejo del de la falda, con las pinzas hacia arriba."""
    ancho_pinza, todas = _pinzas_cintura(medidas)
    cuantas = 1 if delantera else 2
    pinzas = todas[2:] if delantera else todas[:2]
    holgura = 1.0
    add = cuantas * ancho_pinza + holgura / 4.0
    a: P = (0.0, y_cintura)
    j: P = (medidas.cintura / 4.0 + add, y_cintura - SUBIDA_CINTURA)
    d = p_unit((j[0] - a[0], j[1] - a[1]))
    darts: list[Dart] = []
    for fraccion, ancho, largo in pinzas:
        centro = p_lerp(a, j, fraccion)
        p1 = p_add(centro, p_scale(d, -ancho / 2.0))
        p2 = p_add(centro, p_scale(d, ancho / 2.0))
        apex = (centro[0], centro[1] - largo)
        darts.append(Dart(p1=p1, p2=p2, apex=apex))
    # El contorno de la pieza recorre la cintura del costado al centro: se arma en
    # ese orden para que los segmentos encadenen con el costado y con el centro.
    segs: list[Line | Cubic] = []
    desde = j
    for dart in reversed(darts):
        segs.append(curve_up(desde, dart.p2, DESVIO_CINTURA))
        segs.append(Line(dart.p2, dart.apex))
        segs.append(Line(dart.apex, dart.p1))
        desde = dart.p1
    segs.append(curve_up(desde, a, DESVIO_CINTURA))
    return segs, darts, j[0]


def _cuerpo(
    medidas: MedidasCuerpo,
    ancho_busto: float,
    y_cintura: float,
    delantera: bool,
    escote: str = "redondo",
    escote_cm: float | None = None,
) -> tuple[Piece, float, float]:
    """Media pieza de cuerpo: escote, hombro, sisa, costado a la cintura y cintura."""
    half = _bodice_half(
        medidas, ancho_busto, y_cintura, delantera, escote=escote, escote_cm=escote_cm
    )
    a = half.centro
    cintura_segs, darts, x_lado = _cintura(medidas, delantera, y_cintura)
    segs = list(half.segs[: half.neck_count + 2])  # escote, hombro, sisa
    sobaco = half.axila
    segs.append(curve_side(sobaco, (x_lado, y_cintura - SUBIDA_CINTURA), DESVIO_COSTADO, 1.0))
    segs.extend(cintura_segs)
    segs.append(Line((0.0, y_cintura), a))  # centro, al hilo doblado
    etiquetas: tuple[str, ...] = ("cuello",) * half.neck_count + ("hombro", "sisa", "costado")
    etiquetas += tuple(
        "pinza" if isinstance(s, Line) and s.b[1] != s.a[1] else "cintura" for s in cintura_segs
    )
    etiquetas += ("centro_doblado",)
    key = "cuerpo_delantera" if delantera else "cuerpo_espalda"
    hilo_desde = a[1] + 4.0
    pieza = Piece(
        key=key,
        outline=Outline(segs).closed(),
        cut=1,
        fold=True,
        darts=tuple(darts),
        grainline=((2.0, hilo_desde), (2.0, y_cintura - 4.0)),
        edges=etiquetas,
    )
    return pieza, x_lado, y_cintura


def draft_vestido(
    medidas: MedidasCuerpo,
    talle: str = "M",
    largo: float = 60.0,
    largo_manga: float = 20.0,
    holgura_busto: float = 8.0,
    holgura_cadera: float = 3.0,
    holgura_cintura: float = 1.0,
    vuelo: float = 0.0,
    escote: str = "redondo",
    escote_cm: float | None = None,
    boca_manga: float | None = None,
) -> CortePattern:
    """Traza el vestido: cuerpo, falda, manga y rib.

    `largo` es de la cintura al bajo; `vuelo` abre el bajo de la falda `vuelo` cm
    por costado de cada pieza (0 = recta). Con `largo_manga` de 40 cm o mas la
    manga se traza larga, angostando hasta el puno (`boca_manga`, o la muneca mas
    2 cm).
    """
    y_cintura = medidas.nuca_a_cintura
    ancho_busto = (medidas.busto + holgura_busto) / 4.0
    avisos: list[str] = []
    manga_min = medidas.sisa * 0.58 + 4.0
    if largo_manga < manga_min:
        avisos.append(
            f"La manga mas corta que entra en este talle mide {manga_min:.0f} cm "
            f"(pediste {largo_manga:.0f}); la deje en {manga_min:.0f} cm."
        )
        largo_manga = manga_min

    cuerpo_e, _, _ = _cuerpo(medidas, ancho_busto, y_cintura, False, escote, escote_cm)
    cuerpo_d, _, _ = _cuerpo(medidas, ancho_busto, y_cintura, True, escote, escote_cm)
    falda = draft_pollera(
        medidas,
        talle,
        largo=largo,
        holgura_cadera=holgura_cadera,
        holgura_cintura=holgura_cintura,
        vuelo=vuelo,
    )
    falda_t = replace(falda.piece("trasera"), key="falda_trasera")
    falda_d = replace(falda.piece("delantera"), key="falda_delantera")

    # Sisa y escote se buscan por borde: con escote cuadrado la pieza tiene un tramo mas.
    armhole_e = sum(
        cuerpo_e.outline.sub_outline(i, j).length() for _, (i, j) in rangos_borde(cuerpo_e, "sisa")
    )
    armhole_d = sum(
        cuerpo_d.outline.sub_outline(i, j).length() for _, (i, j) in rangos_borde(cuerpo_d, "sisa")
    )
    boca = boca_manga
    manga_larga = largo_manga >= MANGA_LARGA_MIN
    if boca is None and manga_larga:
        boca = medidas.muneca + HOLGURA_PUNO
    _copa_total, copa_espalda, copa_delantera = cap_con_holgura(armhole_e, armhole_d)
    sleeve = _draft_sleeve(
        medidas.brazo,
        medidas.sisa,
        largo_manga,
        boca,
        codo=CODO_CM if manga_larga else 0.0,
        pinza_codo=PINZA_CODO_ANCHO if manga_larga else 0.0,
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
    escote_largo = sum(
        cuerpo_e.outline.sub_outline(i, j).length() for _, (i, j) in rangos_borde(cuerpo_e, "cuello")
    ) + sum(
        cuerpo_d.outline.sub_outline(i, j).length() for _, (i, j) in rangos_borde(cuerpo_d, "cuello")
    )
    # Media prenda dibujada: la banda da la vuelta entera (D103).
    rib_largo = 2.0 * escote_largo * 0.85  # ASUNCION: rib al 85 % del escote, como la remera
    cuello = Piece(
        key="cuello",
        outline=Outline(
            [
                Line((0.0, 0.0), (rib_largo, 0.0)),
                Line((rib_largo, 0.0), (rib_largo, ALTO_RIB)),
                Line((rib_largo, ALTO_RIB), (0.0, ALTO_RIB)),
                Line((0.0, ALTO_RIB), (0.0, 0.0)),
            ]
        ),
        cut=1,
        grainline=((0.0, ALTO_RIB / 2.0), (rib_largo, ALTO_RIB / 2.0)),
        edges=("rib", "rib", "rib", "rib"),
    )

    seams: tuple[SeamPair, ...] = ()

    def _tramo_cintura(pieza: Piece) -> tuple[str, tuple[int, int]]:
        """Del primer al ultimo segmento de cintura, con las pinzas adentro."""
        idx = [i for i, e in enumerate(pieza.edges) if e == "cintura"]
        return (pieza.key, (idx[0], idx[-1] + 1))
    objetivos = (
        MedidaObjetivo(
            name="cintura",
            objetivo_cm=medidas.cintura + holgura_cintura,
            tramos=(_tramo_cintura(cuerpo_e), _tramo_cintura(cuerpo_d)),
            pinzas=(("cuerpo_espalda", 0), ("cuerpo_espalda", 1), ("cuerpo_delantera", 0)),
            factor=2.0,
            tolerancia_cm=0.75,
        ),
        # Cadera: la de la falda, que es la pollera recta dibujada a la mitad (D109).
        MedidaObjetivo(
            name="cadera",
            objetivo_cm=medidas.cadera + holgura_cadera,
            tramos=(("falda_trasera", (0, 0)), ("falda_delantera", (0, 0))),
            factor=2.0,
            modo="ancho",
            altura_cm=medidas.cintura_a_cadera,
            tolerancia_cm=0.5,
        ),
        # Largo: el de la falda, de la cintura al bajo. El vestido entero mide
        # ademas el cuerpo (nuca a cintura); ese largo lo fija el bloque de
        # corpiño y no se pide.
        MedidaObjetivo(
            name="largo",
            objetivo_cm=largo,
            tramos=(("falda_delantera", (0, 0)),),
            modo="largo",
            tolerancia_cm=0.5,
        ),
    )
    patron = CortePattern(
        familia="vestido",
        talle=talle,
        pieces=(cuerpo_e, cuerpo_d, falda_t, falda_d, manga, cuello),
        seams=seams,
        objetivos=objetivos,
        warnings=tuple(avisos),
        meta={
            "cintura_y": y_cintura,
            "largo_cuerpo": y_cintura,
            "largo_falda": largo,
            "sisa_espalda": armhole_e,
            "sisa_delantera": armhole_d,
            "copa": sleeve.outline.sub_outline(*sleeve.copa).length(),
            "biceps": sleeve.biceps,
            "pinza_codo": sleeve.pinza_intake,
            "pinza_codo_largo": sleeve.pinza_largo,
            "escote": escote_largo,
            "pinza_ancho": _pinzas_cintura(medidas)[0],
            "vuelo": vuelo,
            "boca_manga": boca if boca is not None else 2.0 * sleeve.biceps - 4.0,
        },
    )
    return con_piques(
        replace(
            patron,
            seams=resolver(declaraciones(patron), patron),
            libres=resolver_libres(LIBRES, patron),
        )
    )
