"""API liviana de /corte para funciones serverless (Vercel).

Solo usa el motor de corte (stdlib + pydantic) y FastAPI: sin opencv,
numpy ni weasyprint. Reutiliza `api.corte`. Limite de pedidos: lo da la
plataforma (esta version no guarda estado).
"""

from __future__ import annotations

import os

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from api.corte import (
    ChatRequest,
    CorteRequest,
    acceso_valido,
    armar_corte,
    chat_turno,
    pdf_corte,
    pdf_plotter,
    resumen_corte,
)
from api.ficha import ficha_de
from engine import ENGINE_VERSION
from engine.corte.svg import pattern_svg

app = FastAPI(title="Corte API", version=ENGINE_VERSION)
_origenes = [o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origenes,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Acceso-Chat"],
)


def _armar(payload: CorteRequest):  # type: ignore[no-untyped-def]
    try:
        return armar_corte(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "engine_version": ENGINE_VERSION}


@app.post("/corte")
async def corte(payload: CorteRequest) -> dict[str, object]:
    patron, params = _armar(payload)
    return {**resumen_corte(patron, params), "svg": pattern_svg(patron, params=params)}


@app.post("/corte/pdf")
async def corte_pdf(payload: CorteRequest, formato: str = "a4") -> Response:
    """`formato=a4` (hojas para imprimir y pegar) o `formato=plotter` (una hoja grande)."""
    patron, params = _armar(payload)
    plotter = formato == "plotter"
    contenido = pdf_plotter(patron, params) if plotter else pdf_corte(patron, params)
    sufijo = "_plotter" if plotter else ""
    nombre = f"corte_{patron.familia}_{patron.talle}{sufijo}.pdf"
    return Response(
        content=contenido,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


@app.post("/corte/ficha")
async def corte_ficha(payload: CorteRequest) -> Response:
    """La ficha tecnica del mismo molde: lo que lee el taller para producirlo."""
    patron, params = _armar(payload)
    contenido = ficha_de(patron, params, payload)
    nombre = f"ficha_{patron.familia}_{patron.talle}.pdf"
    return Response(
        content=contenido,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


@app.post("/corte/chat")
async def corte_chat(
    payload: ChatRequest, x_acceso_chat: str | None = Header(default=None)
) -> dict[str, object]:
    return chat_turno(payload, acceso_valido(x_acceso_chat))
