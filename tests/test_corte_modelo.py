"""Interprete con modelo: el modelo solo produce un Brief; sin clave o con falla, reglas."""

from __future__ import annotations

import pytest

from api.corte import ChatRequest, chat_turno
from engine.corte import modelo
from engine.corte.diseno import Brief
from engine.corte.interprete import interpretar


def test_sin_clave_no_llama(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SUBQ_API_KEY", raising=False)
    assert modelo.interpretar_con_modelo("pollera", None, Brief()) is None


def test_numeros_inventados_se_descartan() -> None:
    crudo = {"prenda": "remera", "medidas": {"busto": 98, "cintura": 70}, "largo_cm": 55}
    b = modelo.brief_desde_json(crudo, "remera, mido 98 de busto", None, Brief())
    assert b is not None and b.medidas == {"busto": 98.0} and b.largo_cm is None


def test_vocabulario_invalido_cae_a_none() -> None:
    assert modelo.brief_desde_json({"largo": "enorme"}, "x", None, Brief()) is None


def test_falla_del_modelo_usa_reglas(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUBQ_API_KEY", "x")

    def boom(*a: object, **k: object) -> dict[str, object]:
        raise OSError("sin red")

    monkeypatch.setattr(modelo, "_llamar", boom)
    out = chat_turno(ChatRequest(mensaje="una pollera corta"))
    assert out["listo"] and out["brief"]["largo"] == "corto"  # type: ignore[index]


def test_modelo_y_avisos_de_reglas(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUBQ_API_KEY", "x")
    monkeypatch.setattr(
        modelo,
        "_llamar",
        lambda *a, **k: {"prenda": "pollera", "vuelo": "marcado", "largo": "largo"},
    )
    # El aviso tiene que venir de las reglas aunque el modelo arme el resto del brief.
    # Los bolsillos ya se hacen, asi que el aviso se prueba con la estampa.
    out = chat_turno(ChatRequest(mensaje="pollera de fiesta floreada"), usar_modelo=True)
    assert out["pedido"]["vuelo"] == 14.0  # type: ignore[index]
    assert any("estampa" in a for a in out["no_soportado"])  # type: ignore[attr-defined]
    assert interpretar("x").prenda is None


def test_modelo_solo_con_clave_de_acceso(monkeypatch: pytest.MonkeyPatch) -> None:
    from api.corte import acceso_valido

    monkeypatch.setenv("SUBQ_API_KEY", "x")
    monkeypatch.setattr(modelo, "_llamar", lambda *a, **k: {"prenda": "remera"})
    monkeypatch.delenv("CHAT_ACCESS_KEY", raising=False)
    assert not acceso_valido("") and not acceso_valido("cualquiera")
    monkeypatch.setenv("CHAT_ACCESS_KEY", "secreta")
    assert acceso_valido("secreta") and not acceso_valido("otra") and not acceso_valido(None)
    req = ChatRequest(mensaje="algo para arriba")
    assert chat_turno(req, usar_modelo=False)["modelo"] is False
    assert chat_turno(req, usar_modelo=True)["modelo"] is True


CONVERSACION = [
    "quiero una camisa floreada como para ir a la playa",
    "bueno, improvisá algo fresco para el verano",
    "quiero una camisa floreada como para ir a la playa",
    "bueno, improvisá algo fresco para el verano",
]


def _correr(usar_modelo: bool) -> list[dict[str, object]]:
    brief = None
    outs = []
    for m in CONVERSACION:
        out = chat_turno(ChatRequest(mensaje=m, brief=brief), usar_modelo)
        brief = Brief.model_validate(out["brief"])
        outs.append(out)
    return outs


def test_camisa_playa_arma_remera_y_no_repite_mensajes() -> None:
    outs = _correr(False)
    assert outs[0]["listo"] and outs[0]["pedido"]["familia"] == "remera"  # type: ignore[index]
    assert outs[0]["pedido"]["largo_manga"] < 30  # type: ignore[index]  # manga corta
    msgs = [str(o["mensaje"]) for o in outs]
    assert "camisas" in msgs[0] and "estampa" in msgs[0]
    assert "camisas" not in msgs[1]  # el aviso no se repite
    assert msgs[0] != msgs[1]
    assert "mismo molde" in msgs[2] and "Listo, armé" not in msgs[2]


def test_delegar_sin_prenda_elige_remera_suelta_corta() -> None:
    out = chat_turno(ChatRequest(mensaje="improvisá algo fresco para el verano"))
    assert out["listo"] and out["brief"]["prenda"] == "remera"  # type: ignore[index]
    assert "Elegí yo por vos" in str(out["mensaje"])
    assert out["pedido"]["holgura_busto"] > 0  # type: ignore[index]


def test_pregunta_de_prenda_no_se_repite_igual() -> None:
    a = chat_turno(ChatRequest(mensaje="hola quiero algo lindo para mí con talle L"))
    b = chat_turno(ChatRequest(mensaje="no sé", brief=Brief.model_validate(a["brief"])))
    assert a["mensaje"] != b["mensaje"] and "elegí vos" in str(b["mensaje"])


def test_modelo_que_devuelve_null_no_borra_el_contexto(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUBQ_API_KEY", "x")
    monkeypatch.setattr(modelo, "_llamar", lambda *a, **k: {"prenda": None, "delega": True})
    brief = None
    for m in CONVERSACION:
        out = chat_turno(ChatRequest(mensaje=m, brief=brief), True)
        brief = Brief.model_validate(out["brief"])
        assert out["listo"] and out["brief"]["prenda"] == "remera"  # type: ignore[index]
