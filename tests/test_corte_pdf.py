"""Tests del PDF imprimible a escala (engine/corte/pdf.py)."""

from __future__ import annotations

import pytest

from engine.corte import (
    MedidasCuerpo,
    ParametrosCorte,
    draft_pantalon,
    draft_pollera,
    draft_remera,
)
from engine.corte.geometry import Line, Outline
from engine.corte.patron import CortePattern, Piece
from engine.corte.pdf import (
    A4_H_CM,
    A4_W_CM,
    CM_PT,
    HEADER_H_CM,
    MARGEN_HOJA_CM,
    TILE_H_CM,
    TILE_W_CM,
    _texto_pdf,
    armar_plano,
    paginas_contenido,
    pattern_pdf,
    pdf_xy,
)

PARAMS = ParametrosCorte()


def _patron_chico() -> CortePattern:
    """Una pieza de 10 x 10 cm: entra en una sola pagina."""
    piece = Piece(
        key="cuadrado",
        outline=Outline(
            [
                Line((0.0, 0.0), (10.0, 0.0)),
                Line((10.0, 0.0), (10.0, 10.0)),
                Line((10.0, 10.0), (0.0, 10.0)),
                Line((0.0, 10.0), (0.0, 0.0)),
            ]
        ),
        cut=2,
        edges=("costura", "costura", "dobladillo", "centro_doblado"),
    )
    return CortePattern(familia="pollera", talle="M", pieces=(piece,))


def test_pdf_estructura() -> None:
    pdf = pattern_pdf(_patron_chico())
    assert pdf.startswith(b"%PDF-1.4\n")
    assert pdf.endswith(b"%%EOF\n")
    assert b"xref" in pdf and b"trailer" in pdf
    assert b"/Type /Catalog" in pdf
    assert b"/BaseFont /Helvetica" in pdf


def test_pdf_determinista() -> None:
    m = MedidasCuerpo.desde_talle("M")
    pat = draft_pollera(m)
    assert pattern_pdf(pat) == pattern_pdf(pat)


def test_una_pagina_para_pieza_chica() -> None:
    assert len(paginas_contenido(_patron_chico())) == 1


def test_mediabox_a4_en_todas_las_paginas() -> None:
    m = MedidasCuerpo.desde_talle("M")
    pdf = pattern_pdf(draft_pollera(m))
    w = f"{A4_W_CM * CM_PT:.2f}"
    h = f"{A4_H_CM * CM_PT:.2f}"
    mediabox = f"/MediaBox [0 0 {w} {h}]".encode("ascii")
    plano = armar_plano(draft_pollera(m), PARAMS)
    assert pdf.count(mediabox) == plano.paginas


def test_cuadrado_de_control_exacto() -> None:
    """El cuadrado de control mide 5 cm = 141,73 pt en la pagina 1."""
    contenido = paginas_contenido(_patron_chico())[0]
    # x0 = margen + 12 cm; el lado es 5 cm exactos.
    x0 = (MARGEN_HOJA_CM + 12.0) * CM_PT
    lado = 5.0 * CM_PT
    assert f"{x0:.2f}" in contenido
    assert f"{lado:.2f}" in contenido
    assert "control: 5 x 5 cm" in contenido


def test_escala_un_cm_en_puntos() -> None:
    x0, _ = pdf_xy(0.0, 0.0, 0, 0)
    x1, _ = pdf_xy(1.0, 0.0, 0, 0)
    assert x1 - x0 == pytest.approx(CM_PT, abs=1e-9)
    _, y0 = pdf_xy(0.0, 0.0, 0, 0)
    _, y1 = pdf_xy(0.0, 1.0, 0, 0)
    assert y0 - y1 == pytest.approx(CM_PT, abs=1e-9)  # y crece hacia arriba


def test_tiles_contiguos_sin_solape_ni_hueco() -> None:
    """Cada tile cubre exactamente su franja del lienzo, borde con borde."""
    for col in range(3):
        x_izq, _ = pdf_xy(col * TILE_W_CM, 0.0, col, 0)
        x_der, _ = pdf_xy((col + 1) * TILE_W_CM, 0.0, col, 0)
        assert x_izq == pytest.approx(MARGEN_HOJA_CM * CM_PT, abs=1e-9)
        assert x_der == pytest.approx((MARGEN_HOJA_CM + TILE_W_CM) * CM_PT, abs=1e-9)


def test_piezas_aparecen_en_el_pdf() -> None:
    m = MedidasCuerpo.desde_talle("M")
    pat = draft_remera(m)
    texto = "\n".join(paginas_contenido(pat))
    for nombre in ("Espalda", "Delantera", "Manga", "Cuello"):
        assert nombre in texto, nombre


def test_header_solo_en_primera_pagina() -> None:
    m = MedidasCuerpo.desde_talle("M")
    pat = draft_pantalon(m)
    paginas = paginas_contenido(pat)
    # El content stream escapa los acentos en octal (cp1252), asi que se compara
    # el texto ya escapado: es lo que queda impreso en la hoja.
    assert _texto_pdf("Imprimí al 100 %") in paginas[0]
    for contenido in paginas[1:]:
        assert _texto_pdf("Imprimí al 100 %") not in contenido


def test_etiqueta_de_pagina() -> None:
    paginas = paginas_contenido(_patron_chico())
    assert _texto_pdf("Hoja 1 de 1 · fila 1, columna 1") in paginas[0]


def test_conteo_paginas_golden() -> None:
    """Golden de paginas por familia en talle M (layout actual)."""
    m = MedidasCuerpo.desde_talle("M")
    esperado = {"pollera": 16, "pantalon": 25, "remera": 15}
    for draft, nombre in (
        (draft_pollera, "pollera"),
        (draft_pantalon, "pantalon"),
        (draft_remera, "remera"),
    ):
        plano = armar_plano(draft(m), PARAMS)
        assert plano.paginas == esperado[nombre], nombre
        assert len(paginas_contenido(draft(m))) == esperado[nombre]


def test_cinturilla_se_gira_y_entra_en_columna() -> None:
    m = MedidasCuerpo.desde_talle("M")
    plano = armar_plano(draft_pollera(m), PARAMS)
    cin = next(p for p in plano.piezas if p.piece.key == "cinturilla")
    w = cin.bbox[2] - cin.bbox[0]
    h = cin.bbox[3] - cin.bbox[1]
    assert w <= TILE_W_CM and h > TILE_H_CM  # vertical, no horizontal


def test_header_entra_en_el_tile() -> None:
    assert HEADER_H_CM < TILE_H_CM
    assert TILE_W_CM > 0 and TILE_H_CM > 0
