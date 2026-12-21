"""Tope de uso del modo IA del chat: cuenta, cae a modo basico y avisa."""

from __future__ import annotations

import pytest

from api.corte import ChatRequest, chat_turno
from api.limites import (
    AVISO_TOPE_IA,
    ContadorMemoria,
    TopeIA,
    periodo_actual,
    tope_desde_env,
)


def tope(tope_mensual: int) -> TopeIA:
    return TopeIA(ContadorMemoria(), tope_mensual)


def test_cuenta_cada_interpretacion_y_cae_a_modo_basico(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUBQ_API_KEY", "clave-de-prueba")
    llamadas: list[str] = []

    def falso(
        texto: str, previo: object, reglas: object, permitir: object = None
    ) -> None:
        # Igual que el de verdad: consulta el tope antes de llamar al modelo.
        if callable(permitir) and not permitir():
            return None
        llamadas.append(texto)
        return None

    monkeypatch.setattr("api.corte.interpretar_con_modelo", falso)
    limite = tope(2)
    for _ in range(2):
        r = chat_turno(ChatRequest(mensaje="una pollera"), usar_modelo=True, tope=limite)
        assert r["modo"] == "basico"  # el falso no devuelve brief: se usan las reglas
        assert "aviso_ia" not in r
    # tercera: el tope ya esta alcanzado y el aviso aparece; nunca un error
    r = chat_turno(ChatRequest(mensaje="una pollera"), usar_modelo=True, tope=limite)
    assert r["aviso_ia"] == AVISO_TOPE_IA
    assert r["modo"] == "basico"
    assert r["listo"] is True  # el chat sigue armando el molde con las reglas
    assert limite.contador.total(periodo_actual()) == 3


def test_el_tope_se_lee_de_la_variable_de_entorno() -> None:
    limite = tope_desde_env({"IA_TOPE_MENSUAL": "3", "IA_CONTADOR": "memoria"})
    assert limite.tope_mensual == 3
    por_defecto = tope_desde_env({"IA_CONTADOR": "memoria"})
    assert por_defecto.tope_mensual > 1000


def test_sin_tope_no_frena(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUBQ_API_KEY", "clave-de-prueba")
    limite = tope(0)
    for _ in range(5):
        assert limite.permitir() is True


def test_si_el_contador_no_responde_el_chat_sigue() -> None:
    class Roto:
        def sumar(self, periodo: str) -> int | None:
            raise RuntimeError("contador caido")

        def total(self, periodo: str) -> int | None:
            raise RuntimeError("contador caido")

    limite = TopeIA(Roto(), 1)  # type: ignore[arg-type]
    assert limite.permitir() is True
    assert limite.alcanzado is False


def test_el_periodo_es_el_mes_calendario() -> None:
    from datetime import UTC, datetime

    assert periodo_actual(datetime(2026, 12, 21, tzinfo=UTC)) == "2026-12"
    assert periodo_actual(datetime(2027, 1, 1, tzinfo=UTC)) == "2027-01"
