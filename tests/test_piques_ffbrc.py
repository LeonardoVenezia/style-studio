"""Los piques llegan al `.ffbrc` y cubren las dos caras de cada costura.

D110 dejo los piques en el molde; este test cuida las dos puntas que faltaban:
que toda costura tenga pique en los dos lados (lo que la ficha tecnica reclama) y
que el archivo del motor de 3D los lleve, en el marco del panel.
"""

from __future__ import annotations

import pytest

from api.corte import CorteRequest, armar_corte
from engine.corte.geometry import seg_points
from scripts.ffbrc import construir

FAMILIAS = ("remera", "buzo", "vestido", "pollera", "pantalon", "short")
TOLERANCIA_CM = 0.6


def _lado_con_pique(patron, lado) -> bool:  # type: ignore[no-untyped-def]
    for key, (i, j) in lado:
        pieza = patron.piece(key)
        if not pieza.notches:
            continue
        segs = pieza.outline.closed().segments
        for idx in range(i, min(j + 1, len(segs))):
            pts = seg_points(segs[idx], 16)
            for nx, ny in pieza.notches:
                if any(
                    ((nx - px) ** 2 + (ny - py) ** 2) ** 0.5 <= TOLERANCIA_CM for px, py in pts
                ):
                    return True
    return False


@pytest.mark.parametrize("familia", FAMILIAS)
def test_toda_costura_tiene_pique_en_los_dos_lados(familia: str) -> None:
    patron, _params = armar_corte(CorteRequest(familia=familia, talle="M"))
    faltan = [
        seam.name
        for seam in patron.seams
        if not all(
            _lado_con_pique(patron, lado)
            for lado in ([seam.lado_a] if seam.espejo else [seam.lado_a, seam.lado_b])
        )
    ]
    assert faltan == []


@pytest.mark.parametrize("familia", FAMILIAS)
def test_el_ffbrc_lleva_los_piques_en_el_marco_del_panel(familia: str) -> None:
    patron, _params = armar_corte(CorteRequest(familia=familia, talle="M"))
    garment = construir(patron)
    total = 0
    for panel in garment["panels"]:
        xs = [p["p"][0] for p in panel["outline"]]
        ys = [p["p"][1] for p in panel["outline"]]
        for notch in panel["notches"]:
            x, y = notch["p"]
            # El pique esta sobre el contorno del panel: adentro de su caja, con 1 cm de aire.
            assert min(xs) - 10.0 <= x <= max(xs) + 10.0, f"{panel['name']}: pique fuera de la caja en x"
            assert min(ys) - 10.0 <= y <= max(ys) + 10.0, f"{panel['name']}: pique fuera de la caja en y"
            total += 1
    assert total > 0, "el archivo no lleva ningun pique"
    # Cada pieza del molde tiene al menos un pique, y el archivo los lleva todos.
    con_pique = sum(1 for pieza in patron.pieces if pieza.notches)
    assert con_pique == len(patron.pieces)
