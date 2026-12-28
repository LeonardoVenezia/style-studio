"""Costuras del vestido: cuerpo de remera y falda recta unidos en la cintura."""

from __future__ import annotations

from engine.corte.costuras import (
    HOLGURA_COPA,
    Borde,
    DeclaracionCostura,
    ancho_pinza,
    largo_borde,
)
from engine.corte.patron import CortePattern

# ASUNCION: rib al 85 % del escote, igual que la remera.
ESCOTE_RIB = 0.85


def _ease_cuello(patron: CortePattern) -> float:
    escote = largo_borde(patron, "cuerpo_espalda", "cuello") + largo_borde(
        patron, "cuerpo_delantera", "cuello"
    )
    # El escote dibujado es media prenda: se mide contra la vuelta entera (D103).
    entero = 2.0 * escote
    return entero - entero * ESCOTE_RIB


def _ease_costado(patron: CortePattern) -> float:
    """El costado trasero es mas corto: lleva dos pinzas de cintura y el delantero una."""
    return largo_borde(patron, "cuerpo_espalda", "costado") - largo_borde(
        patron, "cuerpo_delantera", "costado"
    )


def _ease_manga(patron: CortePattern) -> float:
    """Con pinza de codo, el lado izquierdo viene partido: falta justo la boca."""
    return ancho_pinza(patron, "manga")


_BASE = (
    DeclaracionCostura(
        "hombro", (Borde("cuerpo_espalda", "hombro"),), (Borde("cuerpo_delantera", "hombro"),)
    ),
    DeclaracionCostura(
        "costado_cuerpo",
        (Borde("cuerpo_espalda", "costado"),),
        (Borde("cuerpo_delantera", "costado"),),
        ease_cm=_ease_costado,
    ),
    # La cintura compara solo los tramos entre pinzas: las pinzas del cuerpo y de la
    # falda son la misma pinza, continua (por eso se declaran por borde y no por indice).
    DeclaracionCostura(
        "cintura",
        (Borde("cuerpo_espalda", "cintura"), Borde("cuerpo_delantera", "cintura")),
        (Borde("falda_trasera", "cintura"), Borde("falda_delantera", "cintura")),
    ),
    DeclaracionCostura(
        "costado_falda", (Borde("falda_trasera", "costado"),), (Borde("falda_delantera", "costado"),)
    ),
    # Cada mitad de la copa contra su sisa: tramo 0 = espalda, tramo 1 = delantera.
    DeclaracionCostura(
        "copa_sisa_espalda",
        (Borde("manga", "copa", 0),),
        (Borde("cuerpo_espalda", "sisa"),),
        sin_direccion="marcos distintos: el grano de la manga no es el del cuerpo",
        # La copa va mas larga que la sisa: la diferencia es la holgura que se reparte
        # al coser (D115). Si no se declara, el verificador la lee como costura desigual.
        ease_cm=HOLGURA_COPA / 2.0,
    ),
    DeclaracionCostura(
        "copa_sisa_delantera",
        (Borde("manga", "copa", 1),),
        (Borde("cuerpo_delantera", "sisa"),),
        sin_direccion="marcos distintos: el grano de la manga no es el del cuerpo",
        # La copa va mas larga que la sisa: la diferencia es la holgura que se reparte
        # al coser (D115). Si no se declara, el verificador la lee como costura desigual.
        ease_cm=HOLGURA_COPA / 2.0,
    ),
    # El tubo de la manga cose el lado derecho con el izquierdo completo (con pinza de
    # codo el izquierdo viene en dos tramos: ocurrencias 1 y 2 del borde).
    DeclaracionCostura(
        "manga_tubo",
        (Borde("manga", "lado_manga", 0),),
        (Borde("manga", "lado_manga", (1, 2)),),
        ease_cm=_ease_manga,
    ),
    DeclaracionCostura("cuello_anillo", (Borde("cuello", "rib", 1),), (Borde("cuello", "rib", 3),)),
    DeclaracionCostura(
        "cuello_escote",
        (Borde("cuerpo_espalda", "cuello"), Borde("cuerpo_delantera", "cuello")),
        (Borde("cuello", "rib", 0),),
        ease_cm=_ease_cuello,
        factor=2.0,  # los paneles van dibujados a la mitad
    ),
)

# Los centros de la falda se cosen contra su espejo (la falda se corta de a dos).
# Antes quedaban libres y la hoja de armado manda coserlos: el molde no los medía
# (D099).
CENTROS_FALDA = (
    DeclaracionCostura(
        "centro_falda_trasera",
        (Borde("falda_trasera", "centro"),),
        (Borde("falda_trasera", "centro"),),
        espejo=True,
    ),
    DeclaracionCostura(
        "centro_falda_delantera",
        (Borde("falda_delantera", "centro"),),
        (Borde("falda_delantera", "centro"),),
        espejo=True,
    ),
)

# La pinza de codo se cose sobre si misma: las dos patas se declaran como la primera y la
# segunda ocurrencia del borde "pinza" de la manga.
PINZA_MANGA = DeclaracionCostura(
    "pinza_manga", (Borde("manga", "pinza", 0),), (Borde("manga", "pinza", 1),)
)


def _existe(patron: CortePattern, costura: DeclaracionCostura) -> bool:
    """El borde declarado existe en la pieza (la falda puede no tener centro)."""
    primero = costura.lado_a[0]
    if not isinstance(primero, Borde):
        return True
    return primero.borde in patron.piece(primero.pieza).edges


def declaraciones(patron: CortePattern | None = None) -> tuple[DeclaracionCostura, ...]:
    """Costuras del vestido; la de la pinza solo si la manga la tiene."""
    centros = tuple(c for c in CENTROS_FALDA if patron is None or _existe(patron, c))
    if patron is not None and "pinza" in patron.piece("manga").edges:
        return (*_BASE, PINZA_MANGA, *centros)
    return (*_BASE, *centros)


# Bordes que no se cosen: pinzas de cuerpo y falda, bajos de
# falda y manga, y el borde alto del rib.
LIBRES = (
    Borde("cuerpo_espalda", "pinza"),
    Borde("cuerpo_espalda", "centro_doblado"),
    Borde("cuerpo_delantera", "pinza"),
    Borde("cuerpo_delantera", "centro_doblado"),
    Borde("falda_trasera", "pinza"),
    Borde("falda_trasera", "dobladillo"),
    Borde("falda_delantera", "pinza"),
    Borde("falda_delantera", "dobladillo"),
    Borde("manga", "dobladillo"),
    Borde("cuello", "rib", 2),
)
