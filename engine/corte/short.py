"""Short: pantalon corto con tiro y boca propios, y cintura elastica.

No es "el pantalon con largo 45": un short se apoya mas abajo (tiro 2 cm menor),
termina en medio del muslo y la boca se calcula sobre el muslo, no sobre el
tobillo. La cintura va elastica: es la construccion habitual y la que el motor ya
verifica (D077, D078).
"""

from __future__ import annotations

from dataclasses import replace

from engine.corte.medidas import MedidasCuerpo
from engine.corte.pantalon import RODILLA_ESPALDA_CM, draft_pantalon
from engine.corte.patron import CortePattern, SeamPair

# ASUNCION: el short se apoya 2 cm mas abajo que el pantalon (tiro menor), la pierna
# termina en medio del muslo y la boca sale del muslo aproximado por la cadera, no de
# la cintura como en el pantalon largo (Aldrich da la boca del pantalon desde la cintura
# porque termina en el tobillo; el short termina en el muslo).
TIRO_MAS_BAJO = 2.0
LARGO = 45.0
MUSLO_SOBRE_CADERA = 0.55
HOLGURA_BOCA = 3.0


def boca_short(medidas: MedidasCuerpo) -> float:
    """Ancho de la boca del short (cm): media circunferencia de muslo con holgura."""
    return medidas.cadera * MUSLO_SOBRE_CADERA / 2.0 + HOLGURA_BOCA / 2.0


def draft_short(
    medidas: MedidasCuerpo,
    talle: str = "M",
    largo: float = LARGO,
    holgura_cintura: float = 1.0,
    holgura_cadera: float = 4.0,
    boca: float | None = None,
    bolsillos: str = "ninguno",
    bolsillo_tipo: str = "parche",
    bolsillo_ancho: float | None = None,
    bolsillo_alto: float | None = None,
    bolsillo_desde_costado: float | None = None,
    bolsillo_bajo_cintura: float | None = None,
    bolsillo_boca: float | None = None,
    rodilla_espalda_cm: float | None = None,
) -> CortePattern:
    """Traza el short sobre el pantalon, con tiro y boca propios y cintura elastica."""
    tiro = medidas.tiro - TIRO_MAS_BAJO
    # El bajo se dibuja a `tiro + largo`, no a `largo`: el bloque del pantalon solo
    # cierra con una pierna larga (probado con el bajo a 45 cm en los siete talles:
    # la entrepierna queda hasta 3,3 cm mas larga atras y el costado hasta 1,2, y
    # ninguna rodilla lo arregla). Asi, un short pedido con largo 45 mide 71,7 cm de
    # cintura al bajo en el talle M. Queda declarado como deuda de trazado en D109.
    base = medidas.con_medidas({"tiro": tiro, "cintura_al_suelo": tiro + largo})
    patron = draft_pantalon(
        base,
        talle,
        holgura_cintura=holgura_cintura,
        holgura_cadera=holgura_cadera,
        boca=boca if boca is not None else boca_short(medidas),
        rodilla_espalda_cm=rodilla_espalda_cm
        if rodilla_espalda_cm is not None
        else RODILLA_ESPALDA_CM,
        cintura_tipo="elastica",
        # Los bolsillos son los mismos del pantalon: el short se traza sobre sus
        # piezas (delantera y espalda), asi que la ubicacion bajo la cintura vale.
        bolsillos=bolsillos,
        bolsillo_tipo=bolsillo_tipo,
        bolsillo_ancho=bolsillo_ancho,
        bolsillo_alto=bolsillo_alto,
        bolsillo_desde_costado=bolsillo_desde_costado,
        bolsillo_bajo_cintura=bolsillo_bajo_cintura,
        bolsillo_boca=bolsillo_boca,
    )
    # Sin cierre: el borde delantero es el centro, no una bragueta con cierre.
    piezas = tuple(
        replace(p, edges=tuple("centro" if e == "bragueta" else e for e in p.edges))
        for p in patron.pieces
    )
    # Sin cierre, el centro delantero y el de la espalda se cosen contra su espejo.
    # Venian declarados libres (la bragueta del pantalon y su centro de espalda) y
    # la hoja los mandaba coser igual: el molde no los medía (D099).
    # El centro de la espalda ya viene declarado del pantalon: se agrega solo lo
    # que falta (el delantero, que en el pantalon era la bragueta y estaba libre).
    ya_cosidos = {tramo for seam in patron.seams for tramo in (*seam.lado_a, *seam.lado_b)}
    centros = tuple(
        (p.key, (i, i + 1))
        for p in piezas
        for i, borde in enumerate(p.edges)
        if borde == "centro" and (p.key, (i, i + 1)) not in ya_cosidos
    )
    costuras = tuple(
        SeamPair(f"centro_{key}", ((key, rango),), ((key, rango),), espejo=True)
        for key, rango in centros
    )
    return replace(
        patron,
        familia="short",
        pieces=piezas,
        seams=(*patron.seams, *costuras),
        libres=tuple(tramo for tramo in patron.libres if tramo not in centros),
        warnings=(
            *patron.warnings,
            "Short: tiro 2 cm más bajo que el pantalón y boca sobre el muslo.",
        ),
    )
