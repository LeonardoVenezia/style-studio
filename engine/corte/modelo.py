"""Interprete con modelo de lenguaje (SubQ Savant, API compatible con OpenAI).

El modelo SOLO traduce el texto a un `Brief` de vocabulario cerrado. No decide
centimetros: los numeros (medidas, largo, manga) se aceptan unicamente si la
persona los escribio en su mensaje; el resto sale de las tablas de `disenar`.
Cualquier falla (sin clave, red, timeout, JSON invalido) devuelve None y el
chat sigue con el interprete de reglas.

Config por entorno: SUBQ_API_KEY (obligatoria), SUBQ_BASE_URL, SUBQ_MODEL,
SUBQ_MAX_CALLS (tope de consultas por proceso, defecto 300).
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from collections.abc import Callable
from typing import Any

from pydantic import ValidationError

from engine.corte.diseno import ALTERNATIVAS, Brief
from engine.sizes import BODY_SIZES

BASE_URL = "https://api.subq.ai/v1"
MODELO = "subq-savant-1.4"
TIMEOUT_S = 25.0
MAX_TOKENS = 600
PRECIO_ENTRADA_USD_M = 0.10  # ASUNCION: precio publicado por SubQ en la vista previa
PRECIO_SALIDA_USD_M = 0.50

_llamadas = 0

SISTEMA = f"""Sos el interprete de un chat que arma moldes de ropa. Traducis el mensaje de la persona a un JSON
con estos campos y NADA mas (sin texto fuera del JSON). Usa null si no lo dijo.
- prenda: "pollera" | "pantalon" | "remera" | "vestido"
- talle: uno de {list(BODY_SIZES)} (solo si lo dijo)
- largo: "muy_corto" (mini/crop/pescador) | "corto" | "medio" (rodilla) | "largo" (midi) | "muy_largo" (maxi)
- ajuste: "ajustado" | "regular" | "suelto" | "muy_suelto" (oversize)
- manga: "corta" | "codo" | "tres_cuartos" | "larga" (solo remera)
- vuelo: "recta" | "leve" | "marcado" (trapecio/evase) | "campana" (solo pollera)
- pierna: "pitillo" | "recto" | "ancho" (solo pantalon)
- medidas: objeto con cintura, cadera, busto, hombro, cuello, tiro, sisa, alto en cm, SOLO si la persona escribio el numero
- largo_cm, manga_cm: numero SOLO si la persona lo escribio
- delega: true si la persona te deja elegir ("improvisa", "lo que quieras", "elegi vos")
- no_soportado: lista con claves de este conjunto si pide algo que no existe: {sorted(ALTERNATIVAS)}
Se te da el brief anterior de la conversacion: conservalo y cambia solo lo que el mensaje modifica
("mas larga" mueve un paso el largo; si cambia de prenda, descarta largo, ajuste, manga, vuelo y pierna).
Nunca inventes numeros ni medidas."""

_CAMPOS = {"prenda", "talle", "largo", "ajuste", "manga", "vuelo", "pierna"}


def _num_en(texto: str, valor: float) -> bool:
    """El numero aparece escrito en el mensaje (acepta coma o punto decimal)."""
    nums = {float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", texto)}
    return any(abs(valor - n) < 1e-9 for n in nums)


def _llamar(texto: str, previo: Brief | None, key: str) -> dict[str, Any]:
    base = os.environ.get("SUBQ_BASE_URL", BASE_URL).rstrip("/")
    cuerpo = {
        "model": os.environ.get("SUBQ_MODEL", MODELO),
        "messages": [
            {"role": "system", "content": SISTEMA},
            {
                "role": "user",
                "content": "Brief anterior: "
                + json.dumps(
                    (previo or Brief()).model_dump(exclude_none=True, exclude={"no_soportado"}),
                    ensure_ascii=False,
                )
                + "\nMensaje: "
                + texto,
            },
        ],
        "max_tokens": MAX_TOKENS,
    }
    req = urllib.request.Request(
        f"{base}/chat/completions",
        data=json.dumps(cuerpo).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        data = json.load(r)
    contenido = data["choices"][0]["message"]["content"] or ""
    m = re.search(r"\{.*\}", contenido, re.S)
    if not m:
        raise ValueError("sin JSON")
    out = json.loads(m.group(0))
    if not isinstance(out, dict):
        raise ValueError("JSON no es un objeto")
    return out


def brief_desde_json(
    crudo: dict[str, Any], texto: str, previo: Brief | None, reglas: Brief
) -> Brief | None:
    """Valida lo que devolvio el modelo contra el vocabulario cerrado y el texto."""
    # Base: lo que ya entendieron las reglas (incluye el contexto previo, los avisos y
    # lo que se eligio por la persona). El modelo solo suma valores que sí devolvio.
    datos = reglas.model_dump()
    prenda_modelo = crudo.get("prenda")
    if prenda_modelo and prenda_modelo != datos["prenda"]:
        for campo in ("largo", "ajuste", "manga", "vuelo", "pierna", "largo_cm", "manga_cm"):
            datos[campo] = None
        datos["elegido"] = None
    for campo in _CAMPOS:
        if crudo.get(campo) is not None:
            datos[campo] = crudo[campo]
    delega = bool(crudo.get("delega"))
    if delega and datos["prenda"] is None:
        datos.update(prenda="remera", manga="corta", ajuste="suelto")
        datos["elegido"] = (
            "Elegí yo por vos: una remera, manga corta, calce suelto (una opción cómoda de usar)."
        )
    medidas = dict(datos.get("medidas") or {})
    for k, v in (crudo.get("medidas") or {}).items():
        if isinstance(v, int | float) and _num_en(texto, float(v)):
            medidas[k] = float(v)
    datos["medidas"] = medidas
    for campo in ("largo_cm", "manga_cm"):
        v = crudo.get(campo)
        if isinstance(v, int | float) and _num_en(texto, float(v)):
            datos[campo] = float(v)
    # Si el modelo fijo un largo/manga por palabra, el numero anterior ya no vale.
    if crudo.get("largo") and "largo_cm" not in crudo:
        datos["largo_cm"] = None
    if crudo.get("manga") and "manga_cm" not in crudo:
        datos["manga_cm"] = None
    for clave in crudo.get("no_soportado") or []:
        aviso = ALTERNATIVAS.get(str(clave))
        if aviso and aviso not in datos["no_soportado"]:
            datos["no_soportado"].append(aviso)
    datos["no_soportado"] = datos["no_soportado"][:6]
    if datos.get("talle") not in (None, *BODY_SIZES):
        datos["talle"] = None
    try:
        return Brief.model_validate(datos)
    except ValidationError:
        return None


def interpretar_con_modelo(
    texto: str,
    previo: Brief | None,
    reglas: Brief,
    permitir: Callable[[], bool] | None = None,
) -> Brief | None:
    """Brief segun el modelo, o None si no hay clave o algo falla (usar reglas).

    `permitir` se consulta antes de cada llamada al modelo: es el tope de uso
    (mensual). Si dice que no, se sigue con las reglas y no se llama al modelo.
    """
    global _llamadas
    key = os.environ.get("SUBQ_API_KEY")
    if not key or _llamadas >= int(os.environ.get("SUBQ_MAX_CALLS", "300")):
        return None
    if permitir is not None and not permitir():
        return None
    _llamadas += 1
    try:
        crudo = _llamar(texto, previo, key)
    except Exception:
        return None
    return brief_desde_json(crudo, texto, previo, reglas)
