"""Tablas de medidas corporales y holguras.

Fuente de los rangos de talle: Craft Yarn Council, "Standard Body
Measurements". Los valores usados son puntos medios redondeados de esos
rangos. Las holguras por ajuste y los largos son ASUNCIONES de este motor:
estan documentados en docs/fuentes.md y deben editarse si la prenda real
difiere.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

from engine.estimaciones import cuello_desde_busto, espalda_desde_busto, sisa_desde_busto
from engine.spec import Fit


@dataclass(frozen=True)
class BodySize:
    key: str
    bust_cm: float
    waist_cm: float
    hip_cm: float
    body_length_cm: float
    sleeve_length_cm: float
    upper_arm_cm: float
    neck_cm: float
    cross_back_cm: float
    armhole_cm: float = 21.0
    wrist_cm: float = 17.0


# Medidas en cm. `body_length_cm` es de nuca a cadera; `sleeve_length_cm` de
# hombro a muneca. ASUNCION: valores intermedios para tejido con holgura.
BODY_SIZES_MOTOR: dict[str, BodySize] = {
    "XS": BodySize("XS", 74, 58, 84, 54, 56, 26, 35, 36, 19, 15),
    "S": BodySize("S", 84, 68, 92, 56, 57, 28, 36, 38, 20, 16),
    "M": BodySize("M", 94, 76, 100, 58, 58, 30, 37, 40, 21, 16.5),
    "L": BodySize("L", 104, 84, 108, 60, 59, 32, 38, 42, 22, 17),
    "XL": BodySize("XL", 114, 92, 116, 62, 60, 34, 39, 44, 23, 18),
    "2XL": BodySize("2XL", 124, 100, 124, 63, 61, 37, 40, 46, 24, 19),
    "3XL": BodySize("3XL", 134, 108, 132, 64, 62, 40, 41, 48, 25, 20),
}

# Curva comercial por defecto: un archivo de datos, no codigo, para que la marca
# pueda poner la suya sin tocar nada. Ver `engine/curvas/` y `_tabla_activa`.
CURVA_POR_DEFECTO = Path(__file__).with_name("curvas") / "talles-en-13402-3-mujer.json"

ORDEN_TALLES: tuple[str, ...] = ("XS", "S", "M", "L", "XL", "2XL", "3XL")


def cargar_curva(ruta: Path) -> dict[str, BodySize]:
    """Lee una curva de talles de un archivo JSON y la valida.

    El archivo trae, por talle, la etiqueta y las medidas del cuerpo en cm. La
    progresion tiene que crecer (busto, cintura y cadera) y las etiquetas tienen
    que ser las del motor, de la mas chica a la mas grande: un archivo con un
    talle salteado o una medida que baja es un error de carga, no una curva.
    """
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    talles = datos["talles"]
    etiquetas = [str(t["etiqueta"]) for t in talles]
    if etiquetas != list(ORDEN_TALLES[: len(etiquetas)]):
        raise ValueError(
            f"curva {ruta.name}: las etiquetas tienen que ser "
            f"{list(ORDEN_TALLES[: len(etiquetas)])}"
        )
    if len(talles) < 2:
        raise ValueError(f"curva {ruta.name}: hacen falta al menos dos talles")
    out: dict[str, BodySize] = {}
    anterior: dict[str, float] = {}
    for t in talles:
        fila = {
            "busto": float(t["busto"]),
            "cintura": float(t["cintura"]),
            "cadera": float(t["cadera"]),
        }
        for clave, valor in anterior.items():
            if fila[clave] <= valor:
                raise ValueError(f"curva {ruta.name}: {clave} no crece en {t['etiqueta']}")
        anterior = fila
        busto = fila["busto"]
        # Espalda, cuello y sisa no son medidas de la norma: son estimaciones con
        # formula (docs/fuentes.md). La curva las trae solo si la marca quiere una
        # medida propia; si no estan, se derivan del busto. Ver D114.
        out[str(t["etiqueta"])] = BodySize(
            str(t["etiqueta"]),
            busto,
            fila["cintura"],
            fila["cadera"],
            float(t["largo_cuerpo"]),
            float(t["largo_manga"]),
            float(t["brazo"]),
            float(t["cuello"]) if "cuello" in t else cuello_desde_busto(busto),
            float(t["espalda"]) if "espalda" in t else espalda_desde_busto(busto),
            float(t["sisa"]) if "sisa" in t else sisa_desde_busto(busto),
            float(t["muneca"]),
        )
    return out


def _tabla_activa() -> dict[str, BodySize]:
    """La curva que usan el motor de corte y el de tejido.

    `CURVA_TALLES` elige: vacio o "comercial" usa el archivo por defecto,
    "motor" usa la tabla vieja (paso 10 cm), y cualquier otra cosa es la ruta de
    un archivo de curva propio (D111).
    """
    elegida = os.environ.get("CURVA_TALLES", "").strip()
    if elegida == "motor":
        return BODY_SIZES_MOTOR
    if elegida in ("", "comercial"):
        return cargar_curva(CURVA_POR_DEFECTO)
    return cargar_curva(Path(elegida))


BODY_SIZES: dict[str, BodySize] = _tabla_activa()

# Holgura positiva por ajuste (cm sobre el contorno del cuerpo).
# ASUNCION basada en convenciones habituales de patronaje de punto.
EASE_BY_FIT: dict[Fit, float] = {
    Fit.FITTED: -2.0,
    Fit.REGULAR: 6.0,
    Fit.LOOSE: 12.0,
    Fit.VERY_LOOSE: 20.0,
    Fit.OVERSIZED: 25.0,  # ASUNCION: oversize de patrones actuales, 20-30 cm
}

MEASUREMENT_KEYS = (
    "bust",
    "waist",
    "hip",
    "body_length",
    "sleeve_length",
    "upper_arm",
    "neck",
    "cross_back",
    "armhole",
    "wrist",
)


def ease_for_fit(fit: Fit | None) -> float:
    return EASE_BY_FIT[fit or Fit.REGULAR]


def resolve_body_size(size_key: str, overrides_cm: dict[str, float] | None = None) -> BodySize:
    """Devuelve la fila de talle con las medidas propias que la reemplacen."""
    key = size_key.strip().upper()
    if key not in BODY_SIZES:
        valid = ", ".join(BODY_SIZES)
        raise ValueError(f"talle desconocido {size_key!r}; talles: {valid}")
    base = BODY_SIZES[key]
    overrides = overrides_cm or {}
    unknown = set(overrides) - set(MEASUREMENT_KEYS)
    if unknown:
        raise ValueError(f"medidas desconocidas: {', '.join(sorted(unknown))}")
    return BodySize(
        key=base.key,
        bust_cm=overrides.get("bust", base.bust_cm),
        waist_cm=overrides.get("waist", base.waist_cm),
        hip_cm=overrides.get("hip", base.hip_cm),
        body_length_cm=overrides.get("body_length", base.body_length_cm),
        sleeve_length_cm=overrides.get("sleeve_length", base.sleeve_length_cm),
        upper_arm_cm=overrides.get("upper_arm", base.upper_arm_cm),
        neck_cm=overrides.get("neck", base.neck_cm),
        cross_back_cm=overrides.get("cross_back", base.cross_back_cm),
        armhole_cm=overrides.get("armhole", base.armhole_cm),
        wrist_cm=overrides.get("wrist", base.wrist_cm),
    )
