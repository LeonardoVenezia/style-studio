"""Bolsillo de parche: una pieza aparte que se aplica sobre el cuerpo.

El bolsillo de parche no se cose con costura de union: se aplica sobre la prenda
y se pespuntea. Por eso la pieza declara todos sus bordes libres y la hoja de
armado dice donde va y como se cose: el molde no puede dibujar la ubicacion sin
inventar una pieza que no existe.
"""

from __future__ import annotations

from dataclasses import replace

from engine.corte.geometry import Line, Outline, P
from engine.corte.patron import CortePattern, Piece

# ASUNCION: medidas clasicas de bolsillo de parche de pantalon o pollera.
ANCHO_CM = 14.0
ALTO_CM = 16.0
DOBLADILLO_SUPERIOR_CM = 3.0  # el borde de arriba se dobla y se pespunta

# Donde va, medido en cm desde el costado y desde la cintura (borde de arriba).
UBICACION: dict[str, dict[str, float]] = {
    "trasero": {"desde_costado_cm": 8.0, "bajo_cintura_cm": 7.0},
    "delantero": {"desde_costado_cm": 6.0, "bajo_cintura_cm": 4.0},
}
BOLSILLOS: tuple[str, ...] = ("ninguno", "delantero", "trasero", "ambos")


def pieza_bolsillo(ancho: float = ANCHO_CM, alto: float = ALTO_CM, cut: int = 2) -> Piece:
    """Rectangulo con el borde de arriba para doblar y pespuntar."""
    a: P = (0.0, 0.0)
    b: P = (ancho, 0.0)
    c: P = (ancho, alto)
    d: P = (0.0, alto)
    return Piece(
        key="bolsillo",
        outline=Outline([Line(a, b), Line(b, c), Line(c, d), Line(d, a)]).closed(),
        cut=cut,
        # arriba se dobla (dobladillo); los otros tres lados, costura
        edges=("dobladillo", "costura", "costura", "costura"),
        grainline=((ancho / 2.0, 0.0), (ancho / 2.0, alto)),
    )


def con_bolsillos(
    patron: CortePattern,
    donde: str,
    ancho: float = ANCHO_CM,
    alto: float = ALTO_CM,
    desde_costado: float | None = None,
    bajo_cintura: float | None = None,
) -> CortePattern:
    """Agrega la pieza del bolsillo y declara sus bordes libres.

    `donde`: "delantero", "trasero" o "ambos". Con "ambos" va una pieza por cada
    ubicacion (dos piezas de dos, que son cuatro bolsillos).
    """
    if donde == "ninguno":
        return patron
    if donde not in BOLSILLOS:
        raise ValueError(f"bolsillo desconocido: {donde} (opciones: {', '.join(BOLSILLOS)})")
    ubicaciones = ("delantero", "trasero") if donde == "ambos" else (donde,)
    medida = {
        ubic: {
            "desde_costado_cm": UBICACION[ubic]["desde_costado_cm"]
            if desde_costado is None
            else desde_costado,
            "bajo_cintura_cm": UBICACION[ubic]["bajo_cintura_cm"]
            if bajo_cintura is None
            else bajo_cintura,
        }
        for ubic in ubicaciones
    }
    piezas = list(patron.pieces)
    libres = list(patron.libres)
    for ubic in ubicaciones:
        pieza = pieza_bolsillo(ancho, alto)
        pieza = replace(pieza, key=f"bolsillo_{ubic}")
        piezas.append(pieza)
        libres.append((pieza.key, (0, len(pieza.outline.segments))))
    # `meta` es dict[str, float]: la ubicacion va como numeros planos, uno por borde.
    meta = dict(patron.meta)
    meta["bolsillo_ancho_cm"] = ancho
    meta["bolsillo_alto_cm"] = alto
    for ubic, valores in medida.items():
        meta[f"bolsillo_{ubic}_desde_costado_cm"] = valores["desde_costado_cm"]
        meta[f"bolsillo_{ubic}_bajo_cintura_cm"] = valores["bajo_cintura_cm"]
    return replace(patron, pieces=tuple(piezas), libres=tuple(libres), meta=meta)
