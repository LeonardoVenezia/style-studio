"""Pantalon clasico (delantera y espalda de pierna).

Trazado segun gedwoods/BurdaStyle, "Constructing the Basic Trouser Block"
(http://www.burdastyle.com/techniques/constructing-the-basic-trouser-block),
adaptado de Winifred Aldrich, Metric Pattern Cutting for Women's Wear, 5a ed.

Las operaciones manuales ("medir sobre la curva", "pivotar la regla") se
computan de forma exacta. Las curvas trazadas "a regla francesa" se
aproximan con Beziers por los puntos de paso indicados (ASUNCION: desvios y
tangentes razonables, ver docs/fuentes.md).

La espalda queda 1 cm mas larga en entrepierna y costado (fuente, pasos
21-22): es la diferencia clasica para embeber/estirar al coser; el
verificador la comprueba como `ease` declarado, no como error.
"""

from __future__ import annotations

import math
from dataclasses import replace

from engine.corte.bolsillos import con_bolsillos
from engine.corte.costuras import resolver, resolver_libres
from engine.corte.costuras.pantalon import declaraciones, libres
from engine.corte.geometry import (
    Line,
    Outline,
    P,
    Segment,
    curve_through,
    p_add,
    p_lerp,
    seg_length,
)
from engine.corte.medidas import MedidasCuerpo, boca_pierna_desde_cintura
from engine.corte.patron import (
    CortePattern,
    MedidaObjetivo,
    Piece,
    SeamPair,
)
from engine.corte.piques import con_piques
from engine.corte.pollera import (
    CINTURAS,
    CINTURILLA_TERMINADA_CM,
    FRUNCIDO_ELASTICO,
    banda_cinturilla,
)
from engine.corte.trazado import curve_down, curve_side, dart_on_line

_DIAG = math.sqrt(2.0) / 2.0


def _diag_crotch(cintura: float, espalda: bool) -> float:
    """Largo de la diagonal de entrepierna segun cintura (fuente, pasos 11/19)."""
    if espalda:
        if cintura < 66:
            return 4.0
        if cintura < 78:
            return 4.25
        if cintura <= 91:
            return 4.5
        return 4.75
    if cintura <= 66:
        return 2.75
    if cintura < 78:
        return 3.0
    if cintura <= 91:
        return 3.25
    return 3.5


def _extra_rodilla(cintura: float) -> float:
    """Extra de rodilla del delantero segun cintura (fuente, paso 14)."""
    if cintura < 78:
        return 1.3
    if cintura <= 91:
        return 1.5
    if cintura <= 103:
        return 1.7
    return 2.0


# Cuanto mas afuera de la delantera va la rodilla de la espalda. Con la boca de la
# formula, 1 cm alcanza para que las dos costuras cierren. Con boca ancha la espalda
# necesita mas: es lo que el verificador rechaza cuando la boca se aleja del molde, y
# `armar_corte` prueba valores hasta que el molde cierra.
RODILLA_ESPALDA_CM = 1.0
RODILLAS_ESPALDA_CM: tuple[float, ...] = (1.0, 2.0, 2.5, 3.0, 3.5, 4.0)


def draft_pantalon(
    medidas: MedidasCuerpo,
    talle: str = "M",
    holgura_cintura: float = 1.0,
    holgura_cadera: float = 4.0,
    boca: float | None = None,
    rodilla_espalda_cm: float = RODILLA_ESPALDA_CM,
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
    """Traza delantera y espalda del pantalon. Piezas cerradas verificables.

    `cintura_tipo`: "rigida" (cinturilla con cruce y cierre, pinzas de cintura) o
    "elastica" (banda con elastico adentro, cuerpo fruncido y sin pinzas).
    """
    if cintura_tipo not in CINTURAS:
        raise ValueError(
            f"tipo de cintura desconocido: {cintura_tipo} (opciones: {', '.join(CINTURAS)})"
        )
    con_pinzas = cintura_tipo == "rigida"
    fruncido = 0.0 if con_pinzas else FRUNCIDO_ELASTICO / 4.0
    cadera = medidas.cadera
    cintura = medidas.cintura
    tiro = medidas.tiro
    h2 = medidas.cintura_a_cadera
    suelo = medidas.cintura_al_suelo
    rodilla = tiro + (suelo - tiro) / 2.0 - 5.0
    boca = boca if boca is not None else boca_pierna_desde_cintura(cintura)
    extra = _extra_rodilla(cintura)
    ease_c = holgura_cintura / 4.0  # 0,25 con la fuente

    # ---------- Delantera ----------
    e: P = (-(cadera / 12.0 + 1.5), tiro)
    f: P = (e[0], h2)
    g_pt: P = (e[0], 0.0)
    h: P = (e[0] - (cadera / 16.0 + 0.5), tiro)
    i_pt: P = (f[0] + cadera / 4.0 + holgura_cadera / 8.0, h2)
    j: P = (g_pt[0] + 1.0, 0.0)
    # El +2 de la fuente es el ancho de la pinza delantera: sin pinzas no va.
    k: P = (j[0] + cintura / 4.0 + (2.0 if con_pinzas else 0.0) + ease_c + fruncido, 0.0)
    dardo_d = dart_on_line(j, k, (0.0 - j[0]) / (k[0] - j[0]), 2.0, 10.0)
    dd = _diag_crotch(cintura, False)
    diag_d = p_add(e, (-_DIAG * dd, -_DIAG * dd))
    media_boca = boca / 2.0 - 0.5
    l_pt: P = (-media_boca, suelo)
    m: P = (-(media_boca + extra), rodilla)
    n_pt: P = (media_boca, suelo)
    p_pt: P = (media_boca + extra, rodilla)

    cintura_del: list[Segment] = (
        [
            Line(j, dardo_d.p1),
            Line(dardo_d.p1, dardo_d.apex),
            Line(dardo_d.apex, dardo_d.p2),
            Line(dardo_d.p2, k),
        ]
        if con_pinzas
        else [Line(j, k)]
    )
    delantera_outline = Outline(
        [
            *cintura_del,
            curve_side(k, i_pt, 0.5, 1.0),  # costado cintura-cadera
            curve_side(i_pt, p_pt, 0.5, 1.0),  # costado cadera-rodilla
            Line(p_pt, n_pt),  # costado rodilla-bajo
            Line(n_pt, l_pt),  # bajo
            Line(l_pt, m),  # entrepierna bajo-rodilla
            curve_side(m, h, 0.5, -1.0),  # entrepierna rodilla-tiro
            # tiro delantero: curva por el extremo de la diagonal
            curve_through(h, diag_d, f),
            Line(f, j),  # bragueta
        ]
    ).closed()

    # ---------- Espalda ----------
    eb: P = (-(cadera / 12.0 + 1.5), tiro)
    hb: P = (eb[0] - (cadera / 16.0 + 0.5), tiro)
    q: P = p_lerp(eb, (0.0, tiro), 0.25)
    r: P = (q[0], h2)
    s: P = (q[0], 0.0)
    t: P = (q[0], tiro / 2.0)
    u: P = (s[0] + 2.0, 0.0)
    v: P = (u[0], -2.0)
    # 4,25 con la fuente: los 4 cm son las dos pinzas de la espalda.
    vw = cintura / 4.0 + (4.0 if con_pinzas else 0.0) + ease_c + fruncido
    # La fuente baja v 2 cm y compensa con la raiz; con elastico el ancho de cintura
    # va derecho para que el punto del costado caiga donde el de la delantera y la
    # costura cierre igual con el cuerpo fruncido (D078).
    w: P = (
        (v[0] + math.sqrt(max(vw * vw - 4.0, 0.0)), 0.0)
        if con_pinzas
        else (v[0] + vw, 0.0)
    )
    x: P = (hb[0] - (eb[0] - hb[0]) / 2.0, tiro)
    y: P = (x[0], tiro + 0.5)
    z: P = (r[0] + cadera / 4.0 + 3.0 * holgura_cadera / 8.0, h2)
    aa: P = (l_pt[0] - 1.0, suelo)
    ac: P = (n_pt[0] + 1.0, suelo)

    ab: P = (m[0] - rodilla_espalda_cm, rodilla)
    ad: P = (p_pt[0] + rodilla_espalda_cm, rodilla)
    # Pinzas de espalda sobre V->W a 1/3 y 2/3 (12 y 10 cm, 2 de ancho).
    pinza_e1 = dart_on_line(v, w, 1.0 / 3.0, 2.0, 12.0)
    pinza_e2 = dart_on_line(v, w, 2.0 / 3.0, 2.0, 10.0)
    de = _diag_crotch(cintura, True)
    diag_p = p_add(q, (-_DIAG * de, _DIAG * de))

    cintura_esp: list[Segment] = (
        [
            Line(v, pinza_e1.p1),
            Line(pinza_e1.p1, pinza_e1.apex),
            Line(pinza_e1.apex, pinza_e1.p2),
            Line(pinza_e1.p2, pinza_e2.p1),
            Line(pinza_e2.p1, pinza_e2.apex),
            Line(pinza_e2.apex, pinza_e2.p2),
            Line(pinza_e2.p2, w),
        ]
        if con_pinzas
        else [Line(v, w)]
    )
    espalda_outline = Outline(
        [
            *cintura_esp,
            curve_side(w, z, 0.5, 1.0),  # costado cintura-cadera
            curve_side(z, ad, 0.5, 1.0),  # costado cadera-rodilla
            Line(ad, ac),  # costado rodilla-bajo
            # 10 bajo de espalda, curvado 1 cm hacia abajo (fuente, paso 24)
            curve_down(ac, aa, 1.0),
            Line(aa, ab),  # 11 entrepierna bajo-rodilla
            curve_side(ab, y, 0.5, -1.0),  # 12 entrepierna rodilla-tiro
            # 13 tiro espalda: curva por el extremo de la diagonal
            curve_through(y, diag_p, t),
            Line(t, v),  # 14 subida central espalda
        ]
    ).closed()

    delantera = Piece(
        key="delantera",
        outline=delantera_outline,
        cut=2,
        darts=(dardo_d,) if con_pinzas else (),
        notches=(p_pt,),
        grainline=((0.0, tiro), (0.0, suelo)),
        edges=(
            (
                "cintura",
                "pinza",
                "pinza",
                "cintura",
            )
            if con_pinzas
            else ("cintura",)
        )
        + (
            "costado",
            "costado",
            "costado",
            "dobladillo",
            "entrepierna",
            "entrepierna",
            "tiro",
            "bragueta",
        ),
    )
    espalda = Piece(
        key="espalda",
        outline=espalda_outline,
        cut=2,
        darts=(pinza_e1, pinza_e2) if con_pinzas else (),
        notches=(ad,),
        grainline=((q[0] + 6.0, tiro), (q[0] + 6.0, suelo)),
        edges=(
            (
                "cintura",
                "pinza",
                "pinza",
                "cintura",
                "pinza",
                "pinza",
                "cintura",
            )
            if con_pinzas
            else ("cintura",)
        )
        + (
            "costado",
            "costado",
            "costado",
            "dobladillo",
            "entrepierna",
            "entrepierna",
            "tiro",
            "centro",
        ),
    )

    # Cinturilla: la pieza que el molde no tenia. Rectangulo (4 cm terminada, doblada)
    # con 3 cm de cruce para el cierre; el largo sale de la cintura DIBUJADA de los dos
    # paneles (van a la mitad), igual que en la pollera (D072).
    cintura_dibujada = sum(
        seg_length(seg)
        for pieza in (delantera, espalda)
        for seg, etiqueta in zip(pieza.outline.closed().segments, pieza.edges, strict=True)
        if etiqueta == "cintura"
    )
    cin_largo = (
        cintura + holgura_cintura  # el elastico adentro: la banda mide la cintura
        if not con_pinzas
        else 2.0 * cintura_dibujada + 3.0
    )
    cinturilla = banda_cinturilla(cin_largo, cinturilla_cm)

    seams: tuple[SeamPair, ...] = ()

    objetivos = (
        MedidaObjetivo(
            name="cintura",
            objetivo_cm=cintura + holgura_cintura,
            tramos=(
                (("delantera", (0, 4)), ("espalda", (0, 7)))
                if con_pinzas
                # Con elastico la medida que manda es la banda (el elastico adentro).
                else (("cinturilla", (0, 1)),)
            ),
            pinzas=(("delantera", 0), ("espalda", 0), ("espalda", 1)) if con_pinzas else (),
            # Con elastico la banda manda (el elastico adentro): se mide ella sola.
            factor=1.0 if not con_pinzas else 2.0,
            tolerancia_cm=0.6,
        ),
        # Cadera: el ancho de cada pierna desde su linea central (el centro de la
        # espalda, la bragueta del delantero) hasta el costado, a la altura de la
        # cadera, por dos (D109). No se mide el borde mas salido de la pieza: la
        # curva del tiro de la espalda sobresale hacia adentro y contarla daria
        # 2,6 cm de mas en el talle M.
        MedidaObjetivo(
            name="cadera",
            objetivo_cm=cadera + holgura_cadera,
            tramos=(("delantera", (0, 0)), ("espalda", (0, 0))),
            factor=2.0,
            modo="ancho",
            altura_cm=h2,
            tolerancia_cm=0.5,
        ),
        # Largo: de la cintura al bajo, sobre el centro del delantero. La espalda
        # mide 1 cm mas por la curva del bajo de la fuente (paso 24): es de diseno
        # y va declarado en el trazado, no en el objetivo.
        MedidaObjetivo(
            name="largo",
            objetivo_cm=suelo,
            tramos=(("delantera", (0, 0)),),
            modo="largo",
            tolerancia_cm=0.5,
        ),
    )
    patron = CortePattern(
        familia="pantalon",
        talle=talle,
        pieces=(delantera, espalda, cinturilla),
        seams=seams,
        objetivos=objetivos,
        opciones={"cintura": cintura_tipo, "bolsillos": bolsillos, "bolsillo_tipo": bolsillo_tipo},
        meta={
            "tiro": tiro,
            "cadera_delantera": cadera / 4.0 + holgura_cadera / 8.0,
            "cadera_espalda": cadera / 4.0 + 3.0 * holgura_cadera / 8.0,
            "objetivo_cadera": cadera + holgura_cadera,
            "boca": boca,
        },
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
