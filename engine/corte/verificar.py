"""Verificador geometrico de patrones de corte.

Regla del proyecto: ningun patron se entrega si la verificacion falla
(equivalente del simulador de puntos para corte y confeccion).

Comprueba:
- cada pieza es un contorno cerrado con area positiva;
- las costuras que se cosen entre si miden lo mismo dentro de la tolerancia
  (o difieren exactamente en el embebido declarado);
- las medidas objetivo (cintura, busto, ...) cierran contra el objetivo
  dentro de tolerancia, descontando las pinzas.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from engine.corte.controles import controles_geometricos
from engine.corte.geometry import p_dist
from engine.corte.medidas import ParametrosCorte
from engine.corte.patron import CortePattern, Piece

TOLERANCIA_COSTURA = 0.5


@dataclass(frozen=True)
class Issue:
    code: str
    detail: str


@dataclass
class CorteReport:
    issues: list[Issue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues

    def add(self, code: str, detail: str) -> None:
        self.issues.append(Issue(code, detail))

    def raise_if_failed(self) -> None:
        if self.issues:
            msgs = "; ".join(f"{i.code}: {i.detail}" for i in self.issues)
            raise ValueError(f"patron de corte invalido: {msgs}")


def _area(piece: Piece) -> float:
    pts = piece.outline.closed().points(n=16)
    area = 0.0
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        area += x0 * y1 - x1 * y0
    return abs(area) / 2.0


def _tramo_length(pattern: CortePattern, piece_key: str, rango: tuple[int, int]) -> float:
    piece = pattern.piece(piece_key)
    i, j = rango
    segs = piece.outline.segments
    if not (0 <= i < j <= len(segs)):
        raise ValueError(f"rango invalido {rango} en pieza {piece_key} ({len(segs)} segmentos)")
    return piece.outline.sub_outline(i, j).length()


def _lados_length(pattern: CortePattern, lados: tuple[tuple[str, tuple[int, int]], ...]) -> float:
    return sum(_tramo_length(pattern, k, r) for k, r in lados)


def verificar(
    pattern: CortePattern,
    tol_costura: float = TOLERANCIA_COSTURA,
    params: ParametrosCorte | None = None,
    geometria: bool = True,
) -> CorteReport:
    report = CorteReport()

    for piece in pattern.pieces:
        if not piece.outline.is_closed(tol=1e-4):
            report.add("pieza_abierta", f"{piece.key}: el contorno no cierra")
        area = _area(piece)
        if area < 1.0:
            report.add("pieza_degenerada", f"{piece.key}: area {area:.2f} cm2")
        for d in piece.darts:
            ancho = p_dist(d.p1, d.p2)
            if ancho <= 0.0:
                report.add("pinza_degenerada", f"{piece.key}: pinza de ancho {ancho:.2f}")

    for seam in pattern.seams:
        la = _lados_length(pattern, seam.lado_a)
        lb = _lados_length(pattern, seam.lado_b)
        diff = la - lb - seam.ease_cm
        if abs(diff) > tol_costura:
            report.add(
                "costura_desigual",
                f"{seam.name}: {la:.2f} vs {lb:.2f} cm (ease {seam.ease_cm}, "
                f"dif {diff:+.2f} > {tol_costura})",
            )

    for obj in pattern.objetivos:
        total = _lados_length(pattern, obj.tramos)
        # Descontar pinzas: al coserla, las patas (borde->punta->borde) se
        # pliegan y no forman parte del borde final.
        for piece_key, dart_idx in obj.pinzas:
            piece = pattern.piece(piece_key)
            d = piece.darts[dart_idx]
            total -= 2.0 * p_dist(d.p1, d.apex)
        medida = total * obj.factor
        if abs(medida - obj.objetivo_cm) > obj.tolerancia_cm:
            report.add(
                "medida_fuera",
                f"{obj.name}: {medida:.2f} vs objetivo {obj.objetivo_cm:.2f} cm "
                f"(tol {obj.tolerancia_cm})",
            )

    if geometria:
        controles_geometricos(pattern, report, params)
    return report
