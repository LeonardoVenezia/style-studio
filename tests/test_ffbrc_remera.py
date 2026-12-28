"""El `.ffbrc` de una prenda de punto: paneles al doblez y costuras con su largo.

La referencia es `docs/costuras-referencia.md`: los largos que salen aca tienen
que ser los mismos que los de la tabla, medidos con el motor.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from engine.corte.buzo import draft_buzo
from engine.corte.medidas import MedidasCuerpo
from engine.corte.remera import draft_remera
from engine.corte.vestido import draft_vestido
from scripts.ffbrc import construir, escribir


def _remera(talle: str = "M"):
    return construir(draft_remera(MedidasCuerpo.desde_talle(talle), talle))


def test_los_paneles_de_la_remera() -> None:
    """Espalda y delantera van enteras (medias piezas al doblez) y la manga de a dos."""
    g = _remera()
    assert [p["name"] for p in g["panels"]] == [
        "Espalda",
        "Delantera",
        "Manga L",
        "Manga R",
        "Cuello",
    ]
    # el medio patron tiene 6 tramos; con el doblez desplegado son 10
    assert [len(p["outline"]) for p in g["panels"]] == [10, 10, 5, 5, 4]


def test_las_costuras_de_la_remera_son_trece() -> None:
    """Hombro, costado, las dos copas, el tubo de cada manga, el rib y el escote."""
    g = _remera()
    assert len(g["seams"]) == 13
    # dos de cada costura que se repite en las dos mitades, mas el anillo del rib
    ratios = sorted((s["largo_a_mm"], s["largo_b_mm"]) for s in g["seams"])
    assert ratios == sorted(
        [
            (125.0, 125.0),  # hombro
            (125.0, 125.0),
            (386.0, 386.0),  # costado
            (386.0, 386.0),
            (220.7, 210.7),  # copa contra sisa de la espalda: 1 cm de holgura por lado
            (220.7, 210.7),
            (224.9, 214.9),  # copa contra sisa de la delantera
            (224.9, 214.9),
            (78.5, 78.5),  # tubo de la manga
            (78.5, 78.5),
            (35.0, 35.0),  # anillo del rib
            (219.8, 186.9),  # rib contra escote: media banda por lado, al 85 %
            (219.8, 186.9),
        ]
    )


def test_el_largo_de_cada_costura_es_el_de_la_tabla_de_referencia() -> None:
    """Los mismos numeros que `docs/costuras-referencia.md` para el talle M."""
    g = _remera("M")
    copas = [s for s in g["seams"] if s["largo_a_mm"] in (220.7, 224.9)]
    assert [s["largo_b_mm"] for s in copas] == [210.7, 210.7, 214.9, 214.9]
    # La copa va 1 cm mas larga que su sisa: esa diferencia es la holgura que se
    # reparte al coser (D115). Con la copa igual a la sisa la manga no la cubre.
    assert all(s["ratio"] == pytest.approx(220.7 / 210.7, abs=1e-3) for s in copas)


def test_cada_tramo_apunta_a_un_panel_que_existe() -> None:
    g = _remera()
    paneles = {p["id"]: len(p["outline"]) for p in g["panels"]}
    for seam in g["seams"]:
        for lado in ("a", "b"):
            for tramo in seam[lado]:
                assert tramo["panel"] in paneles
                # 1-based, igual que los piques: lo fija la muestra del formato.
                assert 1 <= tramo["segment"] <= paneles[tramo["panel"]]
                assert 0.0 <= tramo["t0"] < tramo["t1"] <= 1.0


def test_el_ratio_dice_que_lados_no_miden_lo_mismo() -> None:
    """El rib se cose estirado y la copa va mas larga que la sisa: el archivo lo declara."""
    g = _remera()
    rib = [s for s in g["seams"] if s["ratio"] > 1.1]
    assert len(rib) == 2
    for seam in rib:
        assert seam["ratio"] == pytest.approx(219.8 / 186.9, abs=1e-3)
    # Las cuatro copas: la copa mas larga que su sisa, por la holgura de copa.
    copas = [s for s in g["seams"] if 1.0 < s["ratio"] <= 1.1]
    assert len(copas) == 4
    for seam in copas:
        assert seam["ratio"] == pytest.approx(seam["largo_a_mm"] / seam["largo_b_mm"], abs=1e-4)
        assert 1.03 <= seam["ratio"] <= 1.06


def test_la_ida_y_vuelta_lee_lo_mismo_que_se_escribio(tmp_path: Path) -> None:
    g = _remera("S")
    ruta = tmp_path / "remera.ffbrc"
    escribir(g, str(ruta))
    with zipfile.ZipFile(ruta) as z:
        assert sorted(z.namelist()) == ["garment.json", "manifest.json"]
        leido = json.loads(z.read("garment.json"))
    assert leido["units"] == "mm"
    assert leido["panels"] == g["panels"]
    assert leido["seams"] == g["seams"]


@pytest.mark.parametrize("talle", ["XS", "S", "M", "L", "XL", "3XL"])
def test_la_remera_sale_en_todos_los_talles(talle: str) -> None:
    g = _remera(talle)
    assert len(g["panels"]) == 5
    assert len(g["seams"]) == 13


def test_el_buzo_sale_con_sus_bandas() -> None:
    g = construir(draft_buzo(MedidasCuerpo.desde_talle("M"), "M"))
    assert [p["name"] for p in g["panels"]] == [
        "Espalda",
        "Delantera",
        "Manga L",
        "Manga R",
        "Cuello",
        "Puno L",
        "Puno R",
        "Cinturilla",
    ]
    nombres = len(g["seams"])
    assert nombres > 13  # ademas de las de la remera, puno y cinturilla


def test_el_vestido_sale_con_la_falda() -> None:
    g = construir(draft_vestido(MedidasCuerpo.desde_talle("M"), "M"))
    nombres = [p["name"] for p in g["panels"]]
    assert "Falda trasera L" in nombres
    assert "Falda delantera R" in nombres
    assert len(g["seams"]) > 13
