"""Short: pantalon corto con tiro y boca propios, y cintura elastica.

No es "el pantalon con largo 45": un short se apoya mas abajo (tiro 2 cm menor),
termina en medio del muslo y la boca se calcula sobre el muslo, no sobre el
tobillo. La cintura va elastica: es la construccion habitual y la que el motor ya
verifica (D077, D078).
"""

from __future__ import annotations

from dataclasses import replace

from engine.corte.medidas import MedidasCuerpo
from engine.corte.pantalon import draft_pantalon
from engine.corte.patron import CortePattern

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
) -> CortePattern:
    """Traza el short sobre el pantalon, con tiro y boca propios y cintura elastica."""
    tiro = medidas.tiro - TIRO_MAS_BAJO
    base = medidas.con_medidas({"tiro": tiro, "cintura_al_suelo": tiro + largo})
    patron = draft_pantalon(
        base,
        talle,
        holgura_cintura=holgura_cintura,
        holgura_cadera=holgura_cadera,
        boca=boca if boca is not None else boca_short(medidas),
        cintura_tipo="elastica",
    )
    # Sin cierre: el borde delantero es el centro, no una bragueta con cierre.
    piezas = tuple(
        replace(p, edges=tuple("centro" if e == "bragueta" else e for e in p.edges))
        for p in patron.pieces
    )
    return replace(
        patron,
        familia="short",
        pieces=piezas,
        warnings=(
            *patron.warnings,
            "Short: tiro 2 cm más bajo que el pantalón y boca sobre el muslo.",
        ),
    )
