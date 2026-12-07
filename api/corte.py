"""Logica del endpoint /corte: pedido validado -> patron de corte verificado."""

from __future__ import annotations

from dataclasses import fields
from typing import Literal

from pydantic import BaseModel, Field

from engine.corte import (
    CortePattern,
    MedidasCuerpo,
    ParametrosCorte,
    armar_plano,
    draft_pantalon,
    draft_pollera,
    draft_remera,
    verificar,
)
from engine.sizes import BODY_SIZES

MEDIDAS_CAMPOS = tuple(f.name for f in fields(MedidasCuerpo))


class CorteRequest(BaseModel):
    familia: Literal["pollera", "pantalon", "remera"]
    talle: str = "M"
    # Medidas reales de la persona (cm); pisan las estimadas del talle.
    medidas: dict[str, float] = Field(default_factory=dict)
    largo: float | None = Field(default=None, gt=10, le=150)
    largo_manga: float | None = Field(default=None, gt=0, le=80)
    holgura_cintura: float | None = Field(default=None, ge=0, le=20)
    holgura_cadera: float | None = Field(default=None, ge=0, le=30)
    holgura_busto: float | None = Field(default=None, ge=0, le=40)
    margen_costura: float | None = Field(default=None, ge=0, le=5)
    margen_dobladillo: float | None = Field(default=None, ge=0, le=10)


def _sin_none(**kw: float | None) -> dict[str, float]:
    return {k: v for k, v in kw.items() if v is not None}


def armar_corte(req: CorteRequest) -> tuple[CortePattern, ParametrosCorte]:
    """Genera y verifica el patron. ValueError con mensaje claro si no cierra."""
    if req.talle not in BODY_SIZES:
        raise ValueError(f"talle desconocido: {req.talle}")
    invalidas = sorted(set(req.medidas) - set(MEDIDAS_CAMPOS))
    if invalidas:
        raise ValueError(f"medidas desconocidas: {', '.join(invalidas)}")
    if any(not 1 < v < 300 for v in req.medidas.values()):
        raise ValueError("las medidas deben estar entre 1 y 300 cm")
    medidas = MedidasCuerpo.desde_talle(req.talle).con(**req.medidas)
    params = ParametrosCorte(
        **_sin_none(margen_costura=req.margen_costura, margen_dobladillo=req.margen_dobladillo)
    )
    if req.familia == "pollera":
        patron = draft_pollera(
            medidas,
            req.talle,
            **_sin_none(
                largo=req.largo,
                holgura_cadera=req.holgura_cadera,
                holgura_cintura=req.holgura_cintura,
            ),
        )
    elif req.familia == "pantalon":
        patron = draft_pantalon(
            medidas,
            req.talle,
            **_sin_none(holgura_cadera=req.holgura_cadera, holgura_cintura=req.holgura_cintura),
        )
    else:
        patron = draft_remera(
            medidas,
            req.talle,
            **_sin_none(
                largo=req.largo,
                largo_manga=req.largo_manga,
                holgura_busto=req.holgura_busto,
            ),
        )
    verificar(patron).raise_if_failed()
    return patron, params


def resumen_corte(patron: CortePattern, params: ParametrosCorte) -> dict[str, object]:
    plano = armar_plano(patron, params)
    return {
        "familia": patron.familia,
        "talle": patron.talle,
        "piezas": [p.key for p in patron.pieces],
        "paginas_a4": plano.paginas,
        "warnings": list(patron.warnings),
        "objetivos": [{k: getattr(o, k) for k in o.__dataclass_fields__} for o in patron.objetivos],
        "verificado": True,
    }
