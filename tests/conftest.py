"""Fixtures compartidas de la suite.

El limite de tasa de la API (`api.main.limiter`) es estado del proceso: cuenta
los pedidos por cliente y ventana de un minuto. TestClient usa siempre el mismo
cliente, asi que sin esto los pedidos de un archivo de tests gastan la cuota del
siguiente y el que corre despues recibe 429 ("demasiadas solicitudes") segun el
orden y la velocidad de la corrida. Se reinicia antes de cada test: ningun test
depende de cuantos pedidos hicieron los demas, y el que prueba el limite
(`test_analyze_rate_limit`) sigue armando su propio limitador.
"""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _limite_de_tasa_limpio() -> None:
    from api.main import limiter

    limiter.reset()
