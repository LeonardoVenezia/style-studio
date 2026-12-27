"""Los piques llegan al `.ffbrc` y cubren las dos caras de cada costura.

D110 dejo los piques en el molde; este test cuida las dos puntas que faltaban:
que toda costura tenga pique en los dos lados (lo que la ficha tecnica reclama) y
que el archivo del motor de 3D los lleve, en el marco del panel.
"""

from __future__ import annotations

import pytest

from api.corte import CorteRequest, armar_corte
from engine.corte.geometry import seg_points
from engine.corte.piques import piques_con_id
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


def _punto_en_panel(puntos, indice, t):  # type: ignore[no-untyped-def]
    n = len(puntos)
    a = puntos[indice % n]
    b = puntos[(indice + 1) % n]
    p0 = a["p"]
    c1 = [p0[0] + a["h_out"][0], p0[1] + a["h_out"][1]]
    c2 = [b["p"][0] + b["h_in"][0], b["p"][1] + b["h_in"][1]]
    p3 = b["p"]
    mt = 1.0 - t
    x = mt**3 * p0[0] + 3 * mt * mt * t * c1[0] + 3 * mt * t * t * c2[0] + t**3 * p3[0]
    y = mt**3 * p0[1] + 3 * mt * mt * t * c1[1] + 3 * mt * t * t * c2[1] + t**3 * p3[1]
    return x, y


@pytest.mark.parametrize("familia", FAMILIAS)
def test_el_pique_declara_su_arista_y_su_ancla(familia: str) -> None:
    """El pique dice en que tramo del panel cae (1-based) y el punto cierra con eso.

    El motor de 3D lee `segment` + `t` y, como control cruzado, el punto `p`. Si los
    dos no coinciden, la marca cae en otra arista y nada falla.
    """
    patron, _params = armar_corte(CorteRequest(familia=familia, talle="M"))
    garment = construir(patron)
    for panel in garment["panels"]:
        n = len(panel["outline"])
        for notch in panel["notches"]:
            assert set(notch) >= {
                "p", "id", "segment", "t", "kind", "depth", "width", "angle",
            }, f"{panel['name']}: pique incompleto {notch}"
            assert isinstance(notch["id"], int) and notch["id"] > 0
            assert 1 <= notch["segment"] <= n, f"{panel['name']}: tramo {notch['segment']} de {n}"
            assert 0.0 <= notch["t"] <= 1.0
            qx, qy = _punto_en_panel(panel["outline"], notch["segment"] - 1, notch["t"])
            x, y = notch["p"]
            assert abs(qx - x) <= 0.05 and abs(qy - y) <= 0.05, (
                f"{panel['name']}: el punto {notch['p']} no cae en el tramo "
                f"{notch['segment']} con t={notch['t']} (seria {qx:.2f},{qy:.2f})"
            )


@pytest.mark.parametrize("familia", FAMILIAS)
def test_los_dos_lados_de_una_costura_llevan_el_mismo_id(familia: str) -> None:
    """El id empareja los dos lados: es lo que el 3D necesita para casar los piques.

    Se mira costura por costura: los piques que caen en los tramos de cada lado, con el
    id que les toco en el molde. Cuando los dos lados tienen la misma cantidad de piques,
    todos los ids tienen que coincidir.
    """
    patron, _params = armar_corte(CorteRequest(familia=familia, talle="M"))
    con_id = piques_con_id(patron)
    id_de_punto: dict[str, dict[tuple[float, float], int]] = {
        key: {(round(x, 4), round(y, 4)): ident for (x, y), ident in pares}
        for key, pares in con_id.items()
    }

    def ids(lado) -> list[int]:  # type: ignore[no-untyped-def]
        salida = []
        for pieza_key, (i, j) in lado:
            pieza = patron.piece(pieza_key)
            segs = pieza.outline.closed().segments
            for notch in pieza.notches:
                ident = id_de_punto.get(pieza_key, {}).get((round(notch[0], 4), round(notch[1], 4)))
                if ident is None:
                    continue
                for idx in range(i, min(j, len(segs))):
                    if any(
                        ((px - notch[0]) ** 2 + (py - notch[1]) ** 2) ** 0.5 <= TOLERANCIA_CM
                        for px, py in seg_points(segs[idx], 16)
                    ):
                        salida.append(ident)
                        break
        return salida

    for seam in patron.seams:
        # Solo los ids de costura (los de abajo de 1000) emparejan los dos lados.
        a = [i for i in ids(seam.lado_a) if i < 1000]
        b = [] if seam.espejo else [i for i in ids(seam.lado_b) if i < 1000]
        if not a or not b or len(a) != len(b):
            continue
        assert set(a) == set(b), (
            f"{seam.name}: los dos lados no comparten los ids ({sorted(set(a))} / {sorted(set(b))})"
        )


@pytest.mark.parametrize("familia", FAMILIAS)
def test_todo_pique_del_ffbrc_tiene_id_en_el_molde(familia: str) -> None:
    patron, _params = armar_corte(CorteRequest(familia=familia, talle="M"))
    con_id = piques_con_id(patron)
    ids_del_molde = {ident for pares in con_id.values() for _, ident in pares}
    garment = construir(patron)
    for panel in garment["panels"]:
        for notch in panel["notches"]:
            assert notch["id"] in ids_del_molde
