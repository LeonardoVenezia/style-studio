"""La ficha tecnica como respuesta del API: patron verificado -> PDF en memoria."""

from __future__ import annotations

from typing import TYPE_CHECKING

from engine.ficha import datos_ficha
from render.ficha import ficha_pdf

if TYPE_CHECKING:
    from api.corte import CorteRequest
    from engine.corte import CortePattern, ParametrosCorte

FAMILIA_CODIGO = {
    "pollera": "POL", "pantalon": "PAN", "short": "SHO", "remera": "REM", "vestido": "VES", "buzo": "BUZ",
}


def codigo_estilo(patron: CortePattern) -> str:
    """Codigo interno del estilo, para que la ficha y el molde se puedan citar."""
    return f"SS-{FAMILIA_CODIGO.get(patron.familia, patron.familia[:3].upper())}-{patron.talle}"


def ficha_de(
    patron: CortePattern,
    params: ParametrosCorte,
    pedido: CorteRequest,
    texto: str = "",
) -> bytes:
    """La ficha del patron que ya devolvio el motor, como PDF."""
    datos = datos_ficha(patron, params, pedido, codigo_estilo(patron), texto)
    return ficha_pdf(datos)
