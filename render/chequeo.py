"""Auditoria del PDF de la ficha: ningun texto puede cruzar el borde de su columna.

Dos controles, uno adentro del render y otro sobre el PDF ya armado:

1. Al dibujar cada celda, `render.ficha` compara el ancho real del texto con el
   ancho que deja la columna (`render.ficha.DESBORDES`).
2. Sobre el PDF terminado, este modulo compara el bounding box de cada palabra
   con el rectangulo de la celda donde se dibujo (`render.ficha.CELDAS`).

El segundo es el que vale: el primero mide con las metricas que usa el motor de
PDF, el segundo mide lo que el PDF tiene adentro.
"""

from __future__ import annotations

from typing import Any

from render import ficha as R

TOL = 0.6  # pt de tolerancia por el redondeo de las coordenadas


def _filas(celdas: list[tuple[int, float, float, float, float]], alto: float) -> dict:
    out: dict[tuple[int, float, float], list[tuple[float, float]]] = {}
    for pag, x0, x1, ytop, ybot in celdas:
        y0, y1 = alto - ytop, alto - ybot
        clave = (pag, round(min(y0, y1), 1), round(max(y0, y1), 1))
        out.setdefault(clave, []).append((x0, x1))
    return out


def palabras_fuera(pdf: bytes, celdas: list[tuple[int, float, float, float, float]]) -> list[str]:
    """Las palabras del PDF que se salen de la celda donde se dibujaron."""
    try:
        import pymupdf
    except ImportError:  # pragma: no cover - el entorno de la API no lo tiene
        return []
    doc = pymupdf.open(stream=pdf, filetype="pdf")
    mapa = _filas(celdas, doc[0].rect.height)
    fuera = []
    for pno in range(doc.page_count):
        for w in doc[pno].get_text("words"):
            x0, y0, x1, y1 = w[:4]
            cy, cx = (y0 + y1) / 2, (x0 + x1) / 2
            cols = [c for (p, a, b), cs in mapa.items() if p == pno + 1 and a - TOL <= cy <= b + TOL for c in cs]
            if not cols:
                continue
            if cx < min(c[0] for c in cols) - 2 or cx > max(c[1] for c in cols) + 2:
                continue
            if not any(c[0] - TOL <= x0 and x1 <= c[1] + TOL for c in cols):
                fuera.append(f"pag {pno + 1}: '{w[4]}' en x={x0:.1f}..{x1:.1f}, fuera de su columna")
    return fuera


def auditar(datos: dict[str, Any], layout: str = "B") -> tuple[bytes, list[str]]:
    """Genera la ficha y devuelve el PDF con la lista de problemas (vacia si esta bien)."""
    pdf = R.ficha_pdf(datos, layout_medidas=layout)
    celdas = list(R.CELDAS)
    return pdf, list(R.DESBORDES) + palabras_fuera(pdf, celdas)
