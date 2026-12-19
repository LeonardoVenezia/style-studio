"""Medidas para marcar piezas simples directo en la tela, sin imprimir.

Un molde completo son 20 a 60 hojas A4 para pegar. Las piezas que son un
rectangulo (volados, cinturilla, tira de cuello) no necesitan papel: se marcan
con regla y escuadra sobre la tela con dos medidas. Este modulo las reconoce y
devuelve la medida de corte (linea de corte, ya con los margenes por borde) y la
de costura, para que la persona pueda elegir.

Todo sale del contorno de la pieza y de `margenes.py`: no hay numeros nuevos.
"""

from __future__ import annotations

from dataclasses import dataclass

from engine.corte.margenes import outline_corte
from engine.corte.medidas import ParametrosCorte
from engine.corte.patron import CortePattern, Piece

TOLERANCIA_RECTANGULO = 1e-6


@dataclass(frozen=True)
class PiezaMarcable:
    """Pieza que se puede marcar en la tela con dos medidas."""

    key: str
    nombre: str
    ancho_corte: float
    alto_corte: float
    ancho_costura: float
    alto_costura: float
    cortar: int
    doblez: bool

    @property
    def cm2(self) -> float:
        return self.ancho_corte * self.alto_corte * self.cortar


def _es_rectangulo(piece: Piece, params: ParametrosCorte) -> bool:
    """True si el contorno de corte es exactamente el rectangulo de su bbox."""
    puntos = outline_corte(piece, params).points()
    xs = [p[0] for p in puntos]
    ys = [p[1] for p in puntos]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    if x1 - x0 < 1e-6 or y1 - y0 < 1e-6:
        return False
    esquinas = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for esquina in esquinas:
        if not any(
            abs(p[0] - esquina[0]) <= TOLERANCIA_RECTANGULO
            and abs(p[1] - esquina[1]) <= TOLERANCIA_RECTANGULO
            for p in puntos
        ):
            return False
    # Todo punto tiene que caer sobre un borde del rectangulo: si hay un vertice
    # adentro (un pico, una pinza, una curva), no es un rectangulo.
    for p in puntos:
        en_x = abs(p[0] - x0) <= 1e-6 or abs(p[0] - x1) <= 1e-6
        en_y = abs(p[1] - y0) <= 1e-6 or abs(p[1] - y1) <= 1e-6
        if not (en_x or en_y):
            return False
    return True


def piezas_marcables(
    pattern: CortePattern,
    params: ParametrosCorte | None = None,
    nombres: dict[str, str] | None = None,
) -> tuple[PiezaMarcable, ...]:
    """Piezas del molde que se pueden marcar en la tela con dos medidas."""
    params = params or ParametrosCorte()
    nombres = nombres or {}
    out: list[PiezaMarcable] = []
    for piece in pattern.pieces:
        if not _es_rectangulo(piece, params):
            continue
        costura = piece.outline.closed().points()
        corte = outline_corte(piece, params).points()
        out.append(
            PiezaMarcable(
                key=piece.key,
                nombre=nombres.get(piece.key, piece.key.replace("_", " ").capitalize()),
                ancho_corte=round(max(p[0] for p in corte) - min(p[0] for p in corte), 1),
                alto_corte=round(max(p[1] for p in corte) - min(p[1] for p in corte), 1),
                ancho_costura=round(max(p[0] for p in costura) - min(p[0] for p in costura), 1),
                alto_costura=round(max(p[1] for p in costura) - min(p[1] for p in costura), 1),
                cortar=piece.cut,
                doblez=piece.fold,
            )
        )
    return tuple(out)


def lineas_marcado(piezas: tuple[PiezaMarcable, ...]) -> tuple[str, ...]:
    """Una linea por pieza, en castellano, para la hoja de instrucciones."""
    if not piezas:
        return ()
    lineas = [
        "Estas piezas no hace falta imprimirlas: marcalas con regla y escuadra sobre la tela, "
        "con el hilo paralelo al orillo (la medida ya incluye los margenes de costura)."
    ]
    for pieza in piezas:
        cortes = f"cortar {pieza.cortar}" + (" (al doblez)" if pieza.doblez else "")
        lineas.append(
            f"{pieza.nombre}: rectangulo de {pieza.ancho_corte:g} x {pieza.alto_corte:g} cm "
            f"({cortes}); linea de costura {pieza.ancho_costura:g} x {pieza.alto_costura:g} cm."
        )
    return tuple(lineas)
