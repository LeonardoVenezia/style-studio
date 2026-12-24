"""Tests del buzo de cuello redondo: cuerpo de remera con punos y cinturilla."""

from __future__ import annotations

import pytest

from engine.corte import MedidasCuerpo, draft_buzo, verificar
from engine.corte.patron import SeamPair


def _lado(patron, seam: SeamPair, lado: str) -> float:
    """Largo de un lado de una costura ya resuelta (en cm)."""
    tramos = seam.lado_a if lado == "a" else seam.lado_b
    return sum(patron.piece(p).outline.sub_outline(i, j).length() for p, (i, j) in tramos)


def _borde(patron, pieza: str, borde: str) -> float:
    """Largo de los tramos de un borde de una pieza (todos)."""
    p = patron.piece(pieza)
    return sum(
        p.outline.sub_outline(i, i + 1).length()
        for i, etiqueta in enumerate(p.edges)
        if etiqueta == borde
    )

TALLES = ["XS", "S", "M", "L", "XL", "2XL", "3XL"]


@pytest.mark.parametrize("talle", TALLES)
def test_el_buzo_verifica_en_todos_los_talles(talle: str) -> None:
    report = verificar(draft_buzo(MedidasCuerpo.desde_talle(talle), talle))
    assert report.ok, report.issues


def test_el_buzo_trae_punos_y_cinturilla() -> None:
    patron = draft_buzo(MedidasCuerpo.desde_talle("M"), "M")
    assert [p.key for p in patron.pieces] == [
        "espalda",
        "delantera",
        "manga",
        "cuello",
        "puno",
        "cinturilla",
    ]
    nombres = [s.name for s in patron.seams]
    assert "puno_manga" in nombres
    assert "cinturilla_cuerpo" in nombres


def test_el_puno_y_la_cinturilla_son_el_90_por_ciento_del_borde() -> None:
    """El estiramiento es una decision declarada, no un parecido.

    La costura verifica largo con el embebido declarado: el puno mide el 90 % de la
    boca de la manga y la cinturilla el 90 % del bajo del cuerpo.
    """
    patron = draft_buzo(MedidasCuerpo.desde_talle("M"), "M")
    por_nombre = {s.name: s for s in patron.seams}
    puno = por_nombre["puno_manga"]
    boca = _lado(patron, puno, "b")
    banda = _lado(patron, puno, "a")
    assert banda == pytest.approx(boca * 0.9, abs=1e-9)
    assert puno.ease_cm == pytest.approx(banda - boca, abs=1e-9)
    cint = por_nombre["cinturilla_cuerpo"]
    # El bajo dibujado es media prenda: la banda da la vuelta entera (D103).
    bajo = _lado(patron, cint, "a") * cint.factor
    banda_cint = _lado(patron, cint, "b")
    assert cint.factor == 2.0
    assert banda_cint == pytest.approx(bajo * 0.9, abs=1e-9)
    assert cint.ease_cm == pytest.approx(bajo - banda_cint, abs=1e-9)


@pytest.mark.parametrize("escote", ["redondo", "en_v", "cuadrado", "barco"])
def test_el_buzo_acepta_los_cuatro_escotes(escote: str) -> None:
    patron = draft_buzo(MedidasCuerpo.desde_talle("M"), "M", escote=escote)
    assert verificar(patron).ok


def test_el_buzo_es_mas_holgado_que_la_remera() -> None:
    from engine.corte import draft_remera

    m = MedidasCuerpo.desde_talle("M")
    buzo = draft_buzo(m, "M")
    remera = draft_remera(m, "M")
    assert _borde(buzo, "espalda", "dobladillo") > _borde(remera, "espalda", "dobladillo")


def test_el_chat_arma_un_buzo() -> None:
    from api.corte import ChatRequest, chat_turno

    out = chat_turno(ChatRequest(mensaje="un buzo de frisa talle L, manga larga"))
    assert out["listo"]
    assert out["pedido"]["familia"] == "buzo"  # type: ignore[index]
    assert "buzo" in out["mensaje"].lower()  # type: ignore[operator]
    # Ya no se ofrece como alternativa de la remera.
    assert not any("Todavía no hago buzos" in a for a in out["no_soportado"])  # type: ignore[attr-defined]


def test_la_respuesta_del_molde_trae_el_orden_de_costura() -> None:
    """El carril 3D lee el orden de la respuesta: misma funcion que el verificador."""
    from api.corte import resumen_corte
    from engine.corte.medidas import ParametrosCorte

    patron = draft_buzo(MedidasCuerpo.desde_talle("M"), "M")
    datos = resumen_corte(patron, ParametrosCorte())
    costuras = {c["nombre"]: c for c in datos["costuras"]}  # type: ignore[union-attr]
    copa = costuras["copa_sisa_espalda"]
    assert copa["orden"] == [[["manga", (0, 1)], [["espalda", (2, 3)]]]]
    # Las costuras con embebido declarado no resuelven orden (no se comparan por forma).
    assert costuras["cuello_escote"]["orden"] is None
    assert costuras["cinturilla_cuerpo"]["orden"] is None


def test_el_puno_se_llama_puno_con_tilde() -> None:
    """La pieza salia como "puno" crudo en la vista previa y en la hoja de armado."""
    from engine.corte import MedidasCuerpo, draft_buzo
    from engine.corte.armado import instrucciones

    patron = draft_buzo(MedidasCuerpo.desde_talle("M"), "M")
    ins = instrucciones(patron)
    assert any("Puño x" in p for p in ins.piezas)
    assert not any("puno" in p for p in ins.piezas)


def test_el_puno_va_de_a_dos_y_la_cinturilla_de_a_una() -> None:
    """Dos mangas, dos punos; el bajo da una vuelta sola (D104)."""
    patron = draft_buzo(MedidasCuerpo.desde_talle("M"), "M")
    assert patron.piece("puno").cut == 2
    assert patron.piece("cinturilla").cut == 1

