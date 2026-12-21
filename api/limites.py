"""Tope de uso del modo IA del chat de corte.

Cuenta cada interpretacion con IA (no cada mensaje: si un pedido necesita dos
llamadas al modelo, son dos). Cuando se llega al tope el chat sigue andando en
modo basico, con un aviso; nunca devuelve un error.

El tope se cambia por variable de entorno, sin tocar codigo:

- `IA_TOPE_MENSUAL`: interpretaciones por mes calendario (por defecto 20000).
- `IA_CONTADOR`: `sqlite` (cuenta compartida, necesita un disco que persista
  entre instancias) o `memoria` (cuenta por instancia). Por defecto usa sqlite
  si hay `DATABASE_PATH` y memoria si no.

Si el contador no responde, el chat sigue con IA: un contador caido no puede
frenar el producto. La red es el tope por proceso que ya tiene el cliente del
modelo (`SUBQ_MAX_CALLS`, por defecto 300 llamadas por instancia).
"""

from __future__ import annotations

import os
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path

TOPE_MENSUAL_ENV = "IA_TOPE_MENSUAL"
CONTADOR_ENV = "IA_CONTADOR"
TOPE_MENSUAL_POR_DEFECTO = 20000
AVISO_TOPE_IA = (
    "Se alcanzó el límite mensual del modo IA: el chat sigue funcionando en modo básico."
)


def periodo_actual(hoy: datetime | None = None) -> str:
    """Mes calendario del tope, como `2026-12`."""
    ahora = hoy or datetime.now(UTC)
    return f"{ahora.year:04d}-{ahora.month:02d}"


class ContadorMemoria:
    """Cuenta por instancia: es la red cuando no hay disco compartido."""

    def __init__(self) -> None:
        self._usos: dict[str, int] = {}
        self._lock = threading.Lock()

    def sumar(self, periodo: str) -> int | None:
        with self._lock:
            self._usos[periodo] = self._usos.get(periodo, 0) + 1
            return self._usos[periodo]

    def total(self, periodo: str) -> int | None:
        with self._lock:
            return self._usos.get(periodo, 0)


class ContadorSQLite:
    """Cuenta compartida en la base que ya usa el producto.

    Solo es global si el archivo persiste entre instancias (Docker con volumen).
    En un servidor sin disco compartido cada instancia cuenta lo suyo.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS ia_uso ("
                " periodo TEXT PRIMARY KEY,"
                " usos INTEGER NOT NULL"
                ")"
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=10)

    def sumar(self, periodo: str) -> int | None:
        with self._connect() as connection:
            fila = connection.execute(
                "INSERT INTO ia_uso (periodo, usos) VALUES (?, 1)"
                " ON CONFLICT(periodo) DO UPDATE SET usos = usos + 1"
                " RETURNING usos",
                (periodo,),
            ).fetchone()
        return int(fila[0]) if fila else None

    def total(self, periodo: str) -> int | None:
        with self._connect() as connection:
            fila = connection.execute(
                "SELECT usos FROM ia_uso WHERE periodo = ?", (periodo,)
            ).fetchone()
        return int(fila[0]) if fila else 0


class TopeIA:
    """Decide si hay lugar para una interpretacion con IA y lleva la cuenta."""

    def __init__(self, contador: ContadorMemoria | ContadorSQLite, tope_mensual: int) -> None:
        self.contador = contador
        self.tope_mensual = tope_mensual
        self.alcanzado = False

    def permitir(self) -> bool:
        """Suma una interpretacion y dice si esta dentro del tope.

        Nunca lanza: si el contador falla, permite (la red es el tope por proceso).
        """
        if self.tope_mensual <= 0:
            return True
        try:
            usos = self.contador.sumar(periodo_actual())
        except Exception:
            return True
        if usos is None:
            return True
        if usos > self.tope_mensual:
            self.alcanzado = True
            return False
        return True


def _entero(valor: str | None, por_defecto: int) -> int:
    try:
        return int(valor) if valor not in (None, "") else por_defecto
    except ValueError:
        return por_defecto


def tope_desde_env(env: dict[str, str] | None = None) -> TopeIA:
    values = os.environ if env is None else env
    clase = (values.get(CONTADOR_ENV) or "").strip().lower()
    if not clase:
        clase = "sqlite" if values.get("DATABASE_PATH") else "memoria"
    if clase == "sqlite":
        contador: ContadorMemoria | ContadorSQLite = ContadorSQLite(
            Path(values.get("DATABASE_PATH") or "data/tejedora.sqlite3")
        )
    else:
        contador = ContadorMemoria()
    return TopeIA(contador, _entero(values.get(TOPE_MENSUAL_ENV), TOPE_MENSUAL_POR_DEFECTO))
