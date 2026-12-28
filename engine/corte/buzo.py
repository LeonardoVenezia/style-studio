"""Buzo de cuello redondo: cuerpo de remera con punos y cinturilla de punto.

El cuerpo es el de la remera (mismo bodice, mismas sisas, mismos escotes): lo que
cambia es la holgura, el largo, y que el bajo del cuerpo y la boca de la manga se
terminan con piezas de punto en vez de con dobladillo. La capucha no entra: una
pieza sin fuente ni control de forma seria la primera prenda que "verifica" sin
verificar nada (D076).
"""

from __future__ import annotations

from dataclasses import replace

from engine.corte.costuras import rangos_borde, resolver, resolver_libres
from engine.corte.costuras.buzo import DECLARACION, LIBRES, RIB_CINTURILLA, RIB_PUNO
from engine.corte.geometry import Line, Outline, seg_length
from engine.corte.medidas import MedidasCuerpo
from engine.corte.patron import CortePattern, MedidaObjetivo, Piece
from engine.corte.piques import con_piques
from engine.corte.remera import _bodice_half, _draft_sleeve, cap_con_holgura

# ASUNCION: buzo de punto holgado (ver docs/fuentes.md).
HOLGURA_BUSTO = 14.0
LARGO = 66.0
LARGO_MANGA = 58.0
ALTO_PUNO = 7.0  # 3,5 cm terminado, doblado al medio
ALTO_CINTURILLA = 8.0  # 4 cm terminada
HOLGURA_PUNO = 2.0  # cm sobre el contorno de muneca, ya estirado
HOLGURA_BOCA_MANGA = 6.0  # la manga llega mas ancha que la muneca y el puno la toma


def _banda(key: str, largo: float, alto: float, borde: str = "costura", cut: int = 1) -> Piece:
    """Pieza rectangular de punto (puno o cinturilla), con sus cuatro bordes.

    `cut` es cuantas se cortan: la cinturilla da una vuelta sola, el puno va uno
    por manga (D104).
    """
    return Piece(
        key=key,
        outline=Outline(
            [
                Line((0.0, 0.0), (largo, 0.0)),
                Line((largo, 0.0), (largo, alto)),
                Line((largo, alto), (0.0, alto)),
                Line((0.0, alto), (0.0, 0.0)),
            ]
        ),
        cut=cut,
        grainline=((0.0, alto / 2.0), (largo, alto / 2.0)),
        edges=(borde, borde, borde, borde),
    )


def draft_buzo(
    medidas: MedidasCuerpo,
    talle: str = "M",
    largo: float = LARGO,
    largo_manga: float = LARGO_MANGA,
    holgura_busto: float = HOLGURA_BUSTO,
    escote: str = "redondo",
    escote_cm: float | None = None,
) -> CortePattern:
    """Traza el buzo: espalda y delantera al hilo, manga con puno, cuello y cinturilla."""
    ancho = (medidas.busto + holgura_busto) / 4.0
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
    boca_manga = medidas.muneca + HOLGURA_BOCA_MANGA
    _copa_total, copa_espalda, copa_delantera = cap_con_holgura(armhole_e, armhole_d)
    sleeve = _draft_sleeve(
        medidas.brazo,
        medidas.sisa,
        largo_manga,
        boca_manga,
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
    # Media prenda dibujada: la banda da la vuelta entera (D103).
    cuello = _banda("cuello", 2.0 * escote_largo * 0.85, 3.5, borde="rib")
    # El puno mide el 90 % de la boca de la manga: la diferencia es el estiramiento,
    # que va declarado como embebido en la costura (no es un parecido).
    # Un puno por manga: se cortan dos.
    puno = _banda("puno", boca_manga * RIB_PUNO, ALTO_PUNO, cut=2)
    # La cinturilla da la vuelta entera: el bajo dibujado de los dos paneles es media
    # prenda, asi que el largo es el doble, estirado al 90 %.
    bajo = sum(
        seg_length(seg)
        for mitad in (espalda_half, delantera_half)
        for seg, etiqueta in zip(mitad.segs, mitad.edges, strict=True)
        if etiqueta == "dobladillo"
    )
    cinturilla = _banda("cinturilla", 2.0 * bajo * RIB_CINTURILLA, ALTO_CINTURILLA)

    objetivos = (
        MedidaObjetivo(
            name="busto",
            objetivo_cm=medidas.busto + holgura_busto,
            tramos=(*rangos_borde(espalda, "dobladillo"), *rangos_borde(delantera, "dobladillo")),
            factor=2.0,
            tolerancia_cm=0.3,
        ),
    )
    patron = CortePattern(
        familia="buzo",
        talle=talle,
        pieces=(espalda, delantera, manga, cuello, puno, cinturilla),
        seams=(),
        objetivos=objetivos,
        warnings=avisos,
        meta={
            "sisa_espalda": armhole_e,
            "sisa_delantera": armhole_d,
            "copa": sleeve.outline.sub_outline(*sleeve.copa).length(),
            "biceps": sleeve.biceps,
            "escote": escote_largo,
            "bajo": bajo,
        },
    )
    return con_piques(
        replace(
            patron,
            seams=resolver(DECLARACION, patron),
            libres=resolver_libres(LIBRES, patron),
        )
    )
