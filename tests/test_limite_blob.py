"""Contador compartido del tope de IA en un store privado de Vercel Blob.

El store se simula con `httpx.MockTransport`: mismos pedidos que haria la API de
Blob (lectura sin cache y escritura con overwrite), sin red y sin credenciales.
"""

from __future__ import annotations

import json

import httpx
import pytest

from api.corte import ChatRequest, chat_turno
from api.limites import (
    AVISO_TOPE_IA,
    BLOB_API_URL,
    ContadorBlob,
    ContadorMemoria,
    TopeIA,
    periodo_actual,
    tope_desde_env,
)

TOKEN = "vercel_blob_rw_deprueba_secreto"
STORE = "deprueba"


class StoreFalso:
    """Un store privado de Blob en memoria."""

    def __init__(self, fallar_en: str | None = None, contenido_raro: bool = False) -> None:
        self.blobs: dict[str, dict[str, object]] = {}
        self.pedidos: list[httpx.Request] = []
        self.fallar_en = fallar_en
        self.contenido_raro = contenido_raro

    def __call__(self, pedido: httpx.Request) -> httpx.Response:
        self.pedidos.append(pedido)
        if self.fallar_en == pedido.method:
            return httpx.Response(500, json={"error": "store caido"})
        nombre = pedido.url.path.lstrip("/")
        if pedido.method == "PUT":
            self.blobs[nombre] = json.loads(pedido.content)
            return httpx.Response(200, json={"url": str(pedido.url), "pathname": nombre})
        if nombre not in self.blobs:
            return httpx.Response(404, json={"error": "no existe"})
        if self.contenido_raro:
            return httpx.Response(200, json={"usos": "tres"})
        return httpx.Response(200, json=self.blobs[nombre])


def contador(store: StoreFalso, **kwargs: object) -> ContadorBlob:
    cliente = httpx.Client(transport=httpx.MockTransport(store))
    return ContadorBlob(TOKEN, cliente=cliente, **kwargs)  # type: ignore[arg-type]


def test_cuenta_cada_interpretacion_en_el_store() -> None:
    store = StoreFalso()
    c = contador(store)
    assert c.sumar("2026-12") == 1
    assert c.sumar("2026-12") == 2
    assert store.blobs["ia/uso-2026-12.json"] == {"periodo": "2026-12", "usos": 2}
    assert c.total("2026-12") == 2
    # otro mes arranca de cero
    assert c.sumar("2027-01") == 1


def test_lee_sin_cache_y_escribe_sin_sufijo_ni_duplicado() -> None:
    store = StoreFalso()
    contador(store, store_id=f"store_{STORE}").sumar("2026-12")
    lectura, escritura = store.pedidos
    assert lectura.method == "GET"
    assert lectura.url.host == f"{STORE}.private.blob.vercel-storage.com"
    assert lectura.url.params["cache"] == "0"  # el CDN devolveria el valor viejo
    assert lectura.headers["authorization"] == f"Bearer {TOKEN}"
    assert escritura.method == "PUT"
    assert str(escritura.url).startswith(BLOB_API_URL)
    assert escritura.headers["x-api-version"] == "12"
    assert escritura.headers["x-vercel-blob-store-id"] == STORE
    assert escritura.headers["x-add-random-suffix"] == "0"
    assert escritura.headers["x-allow-overwrite"] == "1"


def test_el_id_del_store_sale_del_token() -> None:
    store = StoreFalso()
    c = contador(store)
    assert c.store == STORE
    assert c.base_url == f"https://{STORE}.private.blob.vercel-storage.com"


def test_si_el_store_falla_cuenta_por_instancia_con_su_tope() -> None:
    store = StoreFalso(fallar_en="GET")
    limite = TopeIA(contador(store), 100, respaldo=ContadorMemoria(), tope_local=2)
    assert [limite.permitir() for _ in range(3)] == [True, True, False]
    assert limite.en_respaldo is True
    assert limite.alcanzado is True


def test_si_la_escritura_falla_tambien_cae_al_respaldo() -> None:
    store = StoreFalso(fallar_en="PUT")
    limite = TopeIA(contador(store), 100, respaldo=ContadorMemoria(), tope_local=5)
    assert limite.permitir() is True
    assert limite.en_respaldo is True
    assert limite.alcanzado is False


def test_un_contenido_que_no_es_un_entero_cae_al_respaldo() -> None:
    store = StoreFalso(contenido_raro=True)
    store.blobs[f"ia/uso-{periodo_actual()}.json"] = {"usos": "tres"}
    limite = TopeIA(contador(store), 100, respaldo=ContadorMemoria(), tope_local=5)
    assert limite.permitir() is True
    assert limite.en_respaldo is True


def test_sin_token_no_hay_cuenta_compartida() -> None:
    limite = tope_desde_env({"IA_CONTADOR": "blob"})
    assert isinstance(limite.contador, ContadorMemoria)
    assert limite.respaldo is None


def test_el_tope_local_se_lee_de_la_variable_de_entorno() -> None:
    limite = tope_desde_env(
        {
            "IA_CONTADOR": "blob",
            "BLOB_READ_WRITE_TOKEN": TOKEN,
            "BLOB_STORE_ID": f"store_{STORE}",
            "IA_TOPE_LOCAL": "7",
        }
    )
    assert isinstance(limite.contador, ContadorBlob)
    assert limite.contador.store == STORE
    assert limite.tope_local == 7
    assert isinstance(limite.respaldo, ContadorMemoria)


def test_el_chat_sigue_cuando_el_store_no_responde(monkeypatch: pytest.MonkeyPatch) -> None:
    """Con el store caido, el turno sigue: cuenta local y nunca devuelve error."""
    monkeypatch.setenv("SUBQ_API_KEY", "clave-de-prueba")

    def falso(texto: str, previo: object, reglas: object, permitir: object = None) -> None:
        if callable(permitir) and not permitir():
            return None
        return None

    monkeypatch.setattr("api.corte.interpretar_con_modelo", falso)
    store = StoreFalso(fallar_en="GET")
    limite = TopeIA(contador(store), 100, respaldo=ContadorMemoria(), tope_local=1)
    primera = chat_turno(ChatRequest(mensaje="una pollera"), usar_modelo=True, tope=limite)
    assert primera["listo"] is True
    assert "error" not in primera
    segunda = chat_turno(ChatRequest(mensaje="una pollera"), usar_modelo=True, tope=limite)
    # el tope local (1) ya se paso: cae a reglas y avisa, sin romper el turno
    assert segunda["modo"] == "basico"
    assert segunda["aviso_ia"] == AVISO_TOPE_IA
    assert segunda["listo"] is True
    assert limite.en_respaldo is True
