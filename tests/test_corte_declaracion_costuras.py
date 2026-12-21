"""Tests de la declaracion de costuras por prenda (engine/corte/costuras/).

La declaracion vive fuera del trazado y se escribe con nombres de pieza y de
borde. Estos tests son el contrato: si un borde cambia de nombre o una pieza
desaparece, aca se ve antes de que lo vea el carril de simulacion.
"""

from __future__ import annotations

import pytest

from engine.corte import (
    MedidasCuerpo,
    draft_pantalon,
    draft_pollera,
    draft_remera,
    draft_vestido,
    verificar,
)
from engine.corte.costuras import Borde, DeclaracionCostura, Tramo, resolver
from engine.corte.costuras import pantalon as costuras_pantalon
from engine.corte.costuras import pollera as costuras_pollera
from engine.corte.costuras import remera as costuras_remera
from engine.corte.costuras import vestido as costuras_vestido
from engine.corte.volados import draft_pollera_volados

M = MedidasCuerpo.desde_talle("M")


def _nombres(patron) -> list[str]:
    return [s.name for s in patron.seams]


@pytest.mark.parametrize(
    ("declaraciones", "patron"),
    [
        (costuras_pollera.declaraciones(draft_pollera(M, "M")), draft_pollera(M, "M")),
        (
            costuras_pollera.declaraciones(draft_pollera(M, "M", cintura_tipo="elastica")),
            draft_pollera(M, "M", cintura_tipo="elastica"),
        ),
        (costuras_pantalon.declaraciones(draft_pantalon(M, "M")), draft_pantalon(M, "M")),
        (
            costuras_pantalon.declaraciones(draft_pantalon(M, "M", cintura_tipo="elastica")),
            draft_pantalon(M, "M", cintura_tipo="elastica"),
        ),
        (costuras_remera.DECLARACION, draft_remera(M, "M")),
        (costuras_vestido.declaraciones(), draft_vestido(M, "M")),
    ],
)
def test_toda_pieza_y_borde_declarado_existe(declaraciones, patron) -> None:
    """Resolver no puede fallar: cada (pieza, borde) declarado tiene segmentos."""
    seams = resolver(declaraciones, patron)
    assert len(seams) == len(declaraciones)
    for seam in seams:
        assert seam.lado_a and seam.lado_b
        for pieza, (i, j) in (*seam.lado_a, *seam.lado_b):
            assert 0 <= i < j <= len(patron.piece(pieza).outline.closed().segments)


def test_las_costuras_resueltas_son_las_de_siempre() -> None:
    # Los centros van declarados desde D099: se cosen contra su espejo.
    assert _nombres(draft_pollera(M, "M")) == [
        "costado",
        "centro_trasero",
        "centro_delantero",
        "cintura_cinturilla",
    ]
    assert _nombres(draft_pantalon(M, "M")) == [
        "entrepierna",
        "costado",
        "tiro_delantero",
        "tiro_espalda",
        "centro_espalda",
        "cintura_cinturilla",
    ]
    assert _nombres(draft_remera(M, "M")) == [
        "hombro",
        "costado",
        "copa_sisa_espalda",
        "copa_sisa_delantera",
        "manga_tubo",
        "cuello_anillo",
        "cuello_escote",
    ]
    assert _nombres(draft_vestido(M, "M")) == [
        "hombro",
        "costado_cuerpo",
        "cintura",
        "costado_falda",
        "copa_sisa_espalda",
        "copa_sisa_delantera",
        "manga_tubo",
        "cuello_anillo",
        "cuello_escote",
        # los centros de la falda, cosidos contra su espejo (D099)
        "centro_falda_trasera",
        "centro_falda_delantera",
    ]


def test_la_pinza_de_codo_agrega_su_costura_solo_con_manga_larga() -> None:
    corta = draft_vestido(M, "M", largo_manga=20.0)
    larga = draft_vestido(M, "M", largo_manga=M.largo_manga)
    assert "pinza_manga" not in _nombres(corta)
    assert "pinza_manga" in _nombres(larga)


def test_los_volados_declaran_una_costura_por_nivel_y_por_fruncido() -> None:
    for niveles in (2, 3, 4):
        patron = draft_pollera_volados(M, "M", niveles=niveles)
        nombres = _nombres(patron)
        assert sum(1 for n in nombres if n.startswith("costado_volado_")) == niveles
        assert sum(1 for n in nombres if n.startswith("fruncido_")) == niveles - 1
        assert verificar(patron).ok


def test_la_declaracion_se_escribe_por_borde_y_no_por_indice() -> None:
    """El contrato es (pieza, borde); los indices quedan solo como escape."""
    declaraciones = (
        *costuras_pollera.declaraciones(draft_pollera(M, "M")),
        *costuras_pantalon.declaraciones(draft_pantalon(M, "M")),
        *costuras_remera.DECLARACION,
        *costuras_vestido.declaraciones(),
    )
    for d in declaraciones:
        assert isinstance(d, DeclaracionCostura)
        for parte in (*d.lado_a, *d.lado_b):
            assert isinstance(parte, Borde | Tramo)
            if isinstance(parte, Tramo):
                raise AssertionError(f"{d.nombre}: declara un tramo por indice")


def test_el_permiso_de_direccion_lleva_motivo_y_solo_para_la_manga() -> None:
    """`sin_direccion` no puede ser un interruptor silencioso (D074).

    Una costura solo puede apagar el control de direccion si las dos piezas se
    dibujan en marcos distintos, y tiene que decir por que en el dato. Hoy la unica
    pieza en otro marco es la manga: si aparece otra, este test obliga a revisarlo.
    """
    from engine.corte.costuras import pantalon as costuras_pantalon
    from engine.corte.costuras import pollera as costuras_pollera
    from engine.corte.costuras import remera as costuras_remera
    from engine.corte.costuras import vestido as costuras_vestido

    casos = [
        *costuras_remera.DECLARACION,
        *costuras_vestido.declaraciones(draft_vestido(M, "M")),
        *costuras_pollera.declaraciones(draft_pollera(M, "M")),
        *costuras_pantalon.declaraciones(draft_pantalon(M, "M")),
    ]
    for declaracion in casos:
        if declaracion.sin_direccion is None:
            continue
        motivo = declaracion.sin_direccion
        assert len(motivo) >= 20, f"{declaracion.nombre}: motivo demasiado corto"
        assert "marco" in motivo, f"{declaracion.nombre}: el motivo tiene que decir que son marcos"
        piezas = {lado.pieza for lado in (*declaracion.lado_a, *declaracion.lado_b)}
        assert "manga" in piezas, f"{declaracion.nombre}: solo la manga va en otro marco"

