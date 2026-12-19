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


def _punto_en_tramo(seg: object, t: float) -> tuple[float, float]:
    punto = getattr(seg, "point_at", None)
    if callable(punto):
        x, y = punto(t)
        return float(x), float(y)
    a = seg.a  # type: ignore[attr-defined]
    b = seg.b  # type: ignore[attr-defined]
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def costado_x(pieza: Piece, y: float, muestras: int = 2000) -> float | None:
    """x del borde etiquetado "costado" a la altura `y`.

    El costado es una curva: se muestrea y se toma el punto mas cercano a esa
    altura. El promedio de los extremos da corrido (0,8 cm en la pollera M).
    """
    mejor: tuple[float, float] | None = None
    for seg, borde in zip(pieza.outline.segments, pieza.edges, strict=False):
        if borde != "costado":
            continue
        for k in range(muestras + 1):
            x, py = _punto_en_tramo(seg, k / muestras)
            d = abs(py - y)
            if mejor is None or d < mejor[0]:
                mejor = (d, x)
    return None if mejor is None else mejor[1]


def marca_bolsillo(
    pieza: Piece, desde_costado: float, bajo_cintura: float, ancho: float, alto: float
) -> Outline | None:
    """Rectangulo de ubicacion sobre la pieza del cuerpo, en los dos ejes."""
    costado = costado_x(pieza, bajo_cintura)
    if costado is None:
        return None
    xs = [pt[0] for seg in pieza.outline.segments for pt in (seg.a, seg.b)]
    centro = (min(xs) + max(xs)) / 2.0
    hacia_adentro = 1.0 if centro > costado else -1.0
    x1 = costado + hacia_adentro * desde_costado
    x2 = x1 + hacia_adentro * ancho
    y1 = bajo_cintura
    y2 = bajo_cintura + alto
    return Outline(
        [
            Line((x1, y1), (x2, y1)),
            Line((x2, y1), (x2, y2)),
            Line((x2, y2), (x1, y2)),
            Line((x1, y2), (x1, y1)),
        ]
    ).closed()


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
    claves = {p.key for p in piezas}
    cuerpo = {
        # el bolsillo trasero cae en la trasera de la pollera o en la espalda del pantalon
        "trasero": next((k for k in ("trasera", "espalda") if k in claves), None),
        "delantero": "delantera" if "delantera" in claves else None,
    }
    libres = list(patron.libres)
    for ubic in ubicaciones:
        pieza = pieza_bolsillo(ancho, alto)
        pieza = replace(pieza, key=f"bolsillo_{ubic}")
        piezas.append(pieza)
        libres.append((pieza.key, (0, len(pieza.outline.segments))))
        clave = cuerpo[ubic]
        if clave is not None:
            for i, cuerpo_pieza in enumerate(piezas):
                if cuerpo_pieza.key != clave:
                    continue
                marca = marca_bolsillo(
                    cuerpo_pieza,
                    medida[ubic]["desde_costado_cm"],
                    medida[ubic]["bajo_cintura_cm"],
                    ancho,
                    alto,
                )
                if marca is not None:
                    piezas[i] = replace(cuerpo_pieza, marks=(*cuerpo_pieza.marks, marca))
    # `meta` es dict[str, float]: la ubicacion va como numeros planos, uno por borde.
    meta = dict(patron.meta)
    meta["bolsillo_ancho_cm"] = ancho
    meta["bolsillo_alto_cm"] = alto
    for ubic, valores in medida.items():
        meta[f"bolsillo_{ubic}_desde_costado_cm"] = valores["desde_costado_cm"]
        meta[f"bolsillo_{ubic}_bajo_cintura_cm"] = valores["bajo_cintura_cm"]
    return replace(patron, pieces=tuple(piezas), libres=tuple(libres), meta=meta)


# ---------- bolsillo de vivo ----------
# ASUNCION: medidas clasicas del bolsillo de vivo en pantalon o pollera.
VIVO_BOCA_CM = 13.0  # largo de la boca
VIVO_ANCHO_CM = 2.0  # ancho del vivo terminado
VIVO_EXTRA_CM = 3.0  # lo que sobra a cada punta para coser dentro de la costura
BOLSA_ALTO_CM = 14.0  # profundidad de la bolsa
BOLSA_MARGEN_CM = 1.5
TIPOS_BOLSILLO: tuple[str, ...] = ("parche", "vivo")


def pieza_vivo(boca: float = VIVO_BOCA_CM, ancho: float = VIVO_ANCHO_CM) -> Piece:
    """Tira del vivo: el doble del ancho terminado mas costuras, y la boca con puntas."""
    largo = boca + 2.0 * VIVO_EXTRA_CM
    alto = 2.0 * ancho + 2.0
    a: P = (0.0, 0.0)
    b: P = (largo, 0.0)
    c: P = (largo, alto)
    d: P = (0.0, alto)
    return Piece(
        key="vivo",
        outline=Outline([Line(a, b), Line(b, c), Line(c, d), Line(d, a)]).closed(),
        cut=1,
        edges=("costura", "costura", "costura", "costura"),
        grainline=((0.0, alto / 2.0), (largo, alto / 2.0)),
    )


def pieza_bolsa(boca: float = VIVO_BOCA_CM, alto: float = BOLSA_ALTO_CM) -> Piece:
    """Bolsa: dos rectangulos detras de la abertura."""
    ancho = boca + 2.0 * BOLSA_MARGEN_CM
    a: P = (0.0, 0.0)
    b: P = (ancho, 0.0)
    c: P = (ancho, alto)
    d: P = (0.0, alto)
    return Piece(
        key="bolsa",
        outline=Outline([Line(a, b), Line(b, c), Line(c, d), Line(d, a)]).closed(),
        cut=2,
        edges=("costura", "costura", "costura", "costura"),
        grainline=((ancho / 2.0, 0.0), (ancho / 2.0, alto)),
    )


def marca_boca(
    pieza: Piece, desde_costado: float, bajo_cintura: float, boca: float
) -> Outline | None:
    """La boca del vivo: una linea, no un rectangulo."""
    costado = costado_x(pieza, bajo_cintura)
    if costado is None:
        return None
    xs = [pt[0] for seg in pieza.outline.segments for pt in (seg.a, seg.b)]
    centro = (min(xs) + max(xs)) / 2.0
    hacia_adentro = 1.0 if centro > costado else -1.0
    x1 = costado + hacia_adentro * desde_costado
    x2 = x1 + hacia_adentro * boca
    return Outline([Line((x1, bajo_cintura), (x2, bajo_cintura))])


def con_bolsillo_vivo(
    patron: CortePattern,
    donde: str = "delantero",
    boca: float = VIVO_BOCA_CM,
    ancho_vivo: float = VIVO_ANCHO_CM,
    alto_bolsa: float = BOLSA_ALTO_CM,
    desde_costado: float | None = None,
    bajo_cintura: float | None = None,
) -> CortePattern:
    """Bolsillo de vivo: vivo, bolsa y la boca marcada sobre el cuerpo."""
    if donde not in ("delantero", "trasero"):
        raise ValueError(f"ubicacion desconocida: {donde} (opciones: delantero, trasero)")
    piezas = list(patron.pieces)
    claves = {p.key for p in piezas}
    cuerpo_key = (
        ("trasera", "espalda") if donde == "trasero" else ("delantera",)
    )
    cuerpo = next((k for k in cuerpo_key if k in claves), None)
    if cuerpo is None:
        raise ValueError(f"no encontre la pieza del cuerpo para el bolsillo {donde}")
    datos = UBICACION[donde]
    desde = datos["desde_costado_cm"] if desde_costado is None else desde_costado
    altura = datos["bajo_cintura_cm"] if bajo_cintura is None else bajo_cintura
    libres = list(patron.libres)
    for pieza in (pieza_vivo(boca, ancho_vivo), pieza_bolsa(boca, alto_bolsa)):
        piezas.append(pieza)
        libres.append((pieza.key, (0, len(pieza.outline.segments))))
    for i, p in enumerate(piezas):
        if p.key != cuerpo:
            continue
        marca = marca_boca(p, desde, altura, boca)
        if marca is not None:
            piezas[i] = replace(p, marks=(*p.marks, marca))
    meta = dict(patron.meta)
    # `meta` es dict[str, float]: la boca y la ubicacion van como numeros planos.
    meta["bolsillo_vivo_boca_cm"] = boca
    meta["bolsillo_vivo_ancho_cm"] = ancho_vivo
    meta["bolsillo_vivo_desde_costado_cm"] = desde
    meta["bolsillo_vivo_bajo_cintura_cm"] = altura
    return replace(patron, pieces=tuple(piezas), libres=tuple(libres), meta=meta)
