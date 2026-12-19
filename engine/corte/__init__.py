"""Motor de patrones de corte (corte y confeccion, tela plana).

Familias: pollera recta, pantalon clasico, short, remera de punto, vestido y buzo. Principio
rector igual que el motor de tejido: la IA interpreta; el codigo calcula.
Las formulas de trazado estan documentadas en docs/fuentes.md (serie de
bloques de gedwoods/BurdaStyle, adaptada de Aldrich, Metric Pattern
Cutting, 5a ed.).
"""

from engine.corte.buzo import draft_buzo
from engine.corte.diseno import Brief, Diseno, disenar
from engine.corte.margenes import margen_borde, outline_corte, piques_corte
from engine.corte.medidas import MedidasCuerpo, ParametrosCorte
from engine.corte.pantalon import draft_pantalon
from engine.corte.patron import CortePattern, Dart, MedidaObjetivo, Piece, SeamPair
from engine.corte.pdf import armar_plano, paginas_contenido, pattern_pdf
from engine.corte.pollera import draft_pollera
from engine.corte.remera import draft_remera
from engine.corte.short import boca_short, draft_short
from engine.corte.verificar import CorteReport, Issue, verificar
from engine.corte.vestido import draft_vestido

__all__ = [
    "Brief",
    "CortePattern",
    "CorteReport",
    "Dart",
    "Diseno",
    "Issue",
    "MedidaObjetivo",
    "MedidasCuerpo",
    "ParametrosCorte",
    "Piece",
    "SeamPair",
    "armar_plano",
    "boca_short",
    "disenar",
    "draft_buzo",
    "draft_pantalon",
    "draft_pollera",
    "draft_remera",
    "draft_short",
    "draft_vestido",
    "margen_borde",
    "outline_corte",
    "paginas_contenido",
    "pattern_pdf",
    "piques_corte",
    "verificar",
]
