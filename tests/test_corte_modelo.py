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
    out = chat_turno(ChatRequest(mensaje="pollera de fiesta con volado"), usar_modelo=True)
    assert out["pedido"]["vuelo"] == 14.0  # type: ignore[index]
    assert out["no_soportado"]  # el aviso de volado viene de las reglas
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
