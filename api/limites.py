"""Tope de uso del modo IA del chat de corte.

Cuenta cada interpretacion con IA (no cada mensaje: si un pedido necesita dos
llamadas al modelo, son dos). Cuando se llega al tope el chat sigue andando en
modo basico, con un aviso; nunca devuelve un error.

El tope se cambia por variable de entorno, sin tocar codigo:

- `IA_TOPE_MENSUAL`: interpretaciones por mes calendario (por defecto 20000).
- `IA_CONTADOR`: `blob` (cuenta compartida en un store privado de Vercel
  Blob), `sqlite` (cuenta compartida, necesita un disco que persista entre
  instancias) o `memoria` (cuenta por instancia). Por defecto usa sqlite si
  hay `DATABASE_PATH` y memoria si no.
- `IA_TOPE_LOCAL`: interpretaciones por instancia cuando el contador
  compartido no responde (por defecto 2000).

Si el contador compartido no responde, el chat sigue con IA y la cuenta pasa a
un contador local por instancia, con su propio tope (`IA_TOPE_LOCAL`): un
contador caido no frena el producto ni le tira un error a la persona. Es la
condicion que el usuario aprobo el 21-dic-2026, no un criterio tecnico nuestro
(ver DECISIONS.md, D101).
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

import httpx

TOPE_MENSUAL_ENV = "IA_TOPE_MENSUAL"
CONTADOR_ENV = "IA_CONTADOR"
TOPE_LOCAL_ENV = "IA_TOPE_LOCAL"
TOPE_MENSUAL_POR_DEFECTO = 20000
TOPE_LOCAL_POR_DEFECTO = 2000
BLOB_TOKEN_ENV = "BLOB_READ_WRITE_TOKEN"
BLOB_STORE_ENV = "BLOB_STORE_ID"
BLOB_URL_BASE_ENV = "IA_BLOB_URL_BASE"
BLOB_API_URL = "https://blob.vercel-storage.com"
BLOB_API_VERSION = "12"
BLOB_TIMEOUT_SEGUNDOS = 3.0
AVISO_TOPE_IA = (
    "Se alcanzó el límite mensual del modo IA: el chat sigue funcionando en modo básico."
)


def periodo_actual(hoy: datetime | None = None) -> str:
    """Mes calendario del tope, como `2026-12`."""
    ahora = hoy or datetime.now(UTC)
    return f"{ahora.year:04d}-{ahora.month:02d}"


class Contador(Protocol):
    """Lo que el tope le pide a un contador: sumar uno y leer el total."""

    def sumar(self, periodo: str) -> int | None: ...

    def total(self, periodo: str) -> int | None: ...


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


def _store_sin_prefijo(store_id: str) -> str:
    """El host del CDN quiere el id sin `store_` (el resto de la API lo acepta igual)."""
    return store_id[len("store_") :] if store_id.startswith("store_") else store_id


def _store_desde_token(token: str) -> str:
    """El id del store viene en el token: `vercel_blob_rw_<store>_<secreto>`."""
    partes = token.split("_")
    return partes[3] if len(partes) > 3 else ""


class ContadorBlob:
    """Cuenta compartida en un store privado de Vercel Blob.

    Una lectura (que no pasa por el CDN: `?cache=0`) y una escritura por
    interpretacion. Cualquier falla se propaga: el que decide que hacer con el
    contador caido es el tope, no el contador.
    """

    def __init__(
        self,
        token: str,
        store_id: str = "",
        base_url: str = "",
        cliente: httpx.Client | None = None,
        timeout: float = BLOB_TIMEOUT_SEGUNDOS,
    ) -> None:
        store = _store_sin_prefijo(store_id or _store_desde_token(token))
        if not store:
            raise ValueError("falta el id del store de Blob")
        self.store = store
        self.base_url = base_url.rstrip("/") or f"https://{store}.private.blob.vercel-storage.com"
        self._token = token
        self._cliente = cliente or httpx.Client(timeout=timeout)

    def _headers(self) -> dict[str, str]:
        return {
            "authorization": f"Bearer {self._token}",
            "x-api-version": BLOB_API_VERSION,
            "x-vercel-blob-store-id": self.store,
        }

    @staticmethod
    def _pathname(periodo: str) -> str:
        return f"ia/uso-{periodo}.json"

    def sumar(self, periodo: str) -> int:
        usos = self.total(periodo) + 1
        respuesta = self._cliente.put(
            f"{BLOB_API_URL}/{self._pathname(periodo)}",
            headers={
                **self._headers(),
                "x-add-random-suffix": "0",
                "x-allow-overwrite": "1",
                "x-content-type": "application/json",
            },
            content=json.dumps({"periodo": periodo, "usos": usos}).encode("utf-8"),
        )
        if respuesta.status_code >= 300:
            raise RuntimeError(f"Blob contesto {respuesta.status_code} al escribir el contador")
        return usos

    def total(self, periodo: str) -> int:
        respuesta = self._cliente.get(
            f"{self.base_url}/{self._pathname(periodo)}",
            params={"cache": "0"},
            headers=self._headers(),
        )
        if respuesta.status_code == 404:
            return 0
        if respuesta.status_code >= 300:
            raise RuntimeError(f"Blob contesto {respuesta.status_code} al leer el contador")
        datos = respuesta.json()
        usos = datos.get("usos") if isinstance(datos, dict) else None
        if not isinstance(usos, int):
            raise RuntimeError("el contador de Blob no tiene un entero en `usos`")
        return usos


class TopeIA:
    """Decide si hay lugar para una interpretacion con IA y lleva la cuenta."""

    def __init__(
        self,
        contador: Contador,
        tope_mensual: int,
        respaldo: Contador | None = None,
        tope_local: int = TOPE_LOCAL_POR_DEFECTO,
    ) -> None:
        self.contador = contador
        self.tope_mensual = tope_mensual
        self.respaldo = respaldo
        self.tope_local = tope_local
        self.alcanzado = False
        self.en_respaldo = False

    def permitir(self) -> bool:
        """Suma una interpretacion y dice si esta dentro del tope.

        Nunca lanza: si el contador compartido falla, cuenta en el respaldo local
        con su propio tope (un contador caido no frena el producto).
        """
        if self.tope_mensual <= 0:
            return True
        try:
            usos = self.contador.sumar(periodo_actual())
        except Exception:
            return self._permitir_en_respaldo()
        if usos is None:
            return self._permitir_en_respaldo()
        if usos > self.tope_mensual:
            self.alcanzado = True
            return False
        return True

    def _permitir_en_respaldo(self) -> bool:
        """Cuenta por instancia cuando el contador compartido no responde."""
        if self.respaldo is None:
            return True
        self.en_respaldo = True
        if self.tope_local <= 0:
            return True
        try:
            usos = self.respaldo.sumar(periodo_actual())
        except Exception:
            return True
        if usos is None:
            return True
        if usos > self.tope_local:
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
    tope = _entero(values.get(TOPE_MENSUAL_ENV), TOPE_MENSUAL_POR_DEFECTO)
    tope_local = _entero(values.get(TOPE_LOCAL_ENV), TOPE_LOCAL_POR_DEFECTO)
    if clase == "blob":
        token = (values.get(BLOB_TOKEN_ENV) or "").strip()
        if token:
            return TopeIA(
                ContadorBlob(
                    token,
                    values.get(BLOB_STORE_ENV) or "",
                    values.get(BLOB_URL_BASE_ENV) or "",
                ),
                tope,
                respaldo=ContadorMemoria(),
                tope_local=tope_local,
            )
        # Sin credencial no hay cuenta compartida: se cuenta por instancia, como antes.
        return TopeIA(ContadorMemoria(), tope, tope_local=tope_local)
    contador: ContadorMemoria | ContadorSQLite
    if clase == "sqlite":
        contador = ContadorSQLite(Path(values.get("DATABASE_PATH") or "data/tejedora.sqlite3"))
    else:
        contador = ContadorMemoria()
    return TopeIA(contador, tope, tope_local=tope_local)
