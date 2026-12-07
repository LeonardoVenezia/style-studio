"""Pollera de volados: molde, verificador, chat."""

import pytest

from api.corte import ChatRequest, CorteRequest, armar_corte, chat_turno
from engine.corte import MedidasCuerpo
from engine.corte.interprete import interpretar
from engine.corte.verificar import verificar
from engine.corte.volados import draft_pollera_volados

TALLES = ("XS", "S", "M", "L", "XL", "2XL", "3XL")


@pytest.mark.parametrize("talle", TALLES)
@pytest.mark.parametrize("niveles", [2, 3, 4])
def test_todos_los_talles_y_niveles_pasan(talle: str, niveles: int) -> None:
    pat = draft_pollera_volados(MedidasCuerpo.desde_talle(talle), talle, niveles=niveles)
    rep = verificar(pat)
    assert rep.ok, [(i.code, i.detail) for i in rep.issues]
    assert [p.key for p in pat.pieces][-1] == "cinturilla"
    assert [p.key for p in pat.pieces][:niveles] == [f"volado_{i + 1}" for i in range(niveles)]


def test_cada_nivel_es_1_5_veces_el_de_arriba() -> None:
    pat = draft_pollera_volados(MedidasCuerpo.desde_talle("M"), "M", niveles=3)

    def ancho(k: str) -> float:
        p = pat.piece(k)
        return p.outline.segments[0].b[0] * p.cut  # type: ignore[attr-defined]

    assert ancho("volado_2") / ancho("volado_1") == pytest.approx(1.5)
    assert ancho("volado_3") / ancho("volado_2") == pytest.approx(1.5)


def test_largo_insuficiente_da_error_claro() -> None:
    with pytest.raises(ValueError, match="largo no alcanza"):
        draft_pollera_volados(MedidasCuerpo.desde_talle("M"), "M", largo=30, niveles=4)


def test_interprete_volados() -> None:
    b = interpretar("quiero una pollera con volados")
    assert b.prenda == "pollera" and b.volados == 3 and not b.no_soportado
    assert interpretar("falda de 4 volados").volados == 4
    assert interpretar("pollera con dos niveles").volados is None  # "niveles" solo no alcanza
    r = interpretar("remera con volados")
    assert r.volados is None and r.no_soportado


def test_chat_pollera_volados() -> None:
    out = chat_turno(ChatRequest(mensaje="una pollera con tres volados larga talle L"))
    assert out["listo"] and out["pedido"]["volados"] == 3  # type: ignore[index]
    assert "volados" in str(out["mensaje"])


def test_api_con_volados() -> None:
    pat, _ = armar_corte(CorteRequest(familia="pollera", volados=2, talle="XL"))
    assert len(pat.pieces) == 3
