"""El `.ffbrc` que lee el motor de 3D sale del molde, no de numeros a mano."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from engine.corte.medidas import MedidasCuerpo
from engine.corte.pollera import draft_pollera
from scripts.ffbrc import construir, escribir


@pytest.fixture(scope="module")
def garment():
    medidas = MedidasCuerpo.desde_talle("S").con_medidas({"cintura": 63.97, "cadera": 92.87})
    return construir(draft_pollera(medidas, "S")), medidas


def test_el_archivo_trae_los_cinco_paneles(garment) -> None:
    g, _ = garment
    assert [p["name"] for p in g["panels"]] == [
        "Trasera L",
        "Trasera R",
        "Delantera L",
        "Delantera R",
        "Cinturilla",
    ]
    assert [len(p["outline"]) for p in g["panels"]] == [11, 11, 8, 8, 4]


def test_la_geometria_es_la_del_molde(garment) -> None:
    """Los anchos son los del molde en mm, no un redondeo a mano."""
    g, medidas = garment
    patron = draft_pollera(medidas, "S")
    for panel in g["panels"][:4]:
        pieza = patron.piece("trasera" if panel["name"].startswith("Trasera") else "delantera")
        xs = [q[0] for s in pieza.outline.closed().segments for q in (s.a, s.b)]
        esperado = round((max(xs) - min(xs)) * 10.0, 1)
        xs_panel = [q["p"][0] for q in panel["outline"]]
        assert round(max(xs_panel) - min(xs_panel), 1) == esperado


def test_la_pieza_espejada_mide_lo_mismo(garment) -> None:
    g, _ = garment
    for i in (0, 2):
        izq, der = g["panels"][i], g["panels"][i + 1]

        def perimetro(panel: dict) -> float:
            pts = panel["outline"]
            return sum(
                ((pts[(k + 1) % len(pts)]["p"][0] - pts[k]["p"][0]) ** 2
                 + (pts[(k + 1) % len(pts)]["p"][1] - pts[k]["p"][1]) ** 2) ** 0.5
                for k in range(len(pts))
            )

        assert perimetro(izq) == pytest.approx(perimetro(der), abs=0.5)


def test_las_costuras_apuntan_a_tramos_que_existen(garment) -> None:
    g, _ = garment
    paneles = {p["id"]: len(p["outline"]) for p in g["panels"]}
    for seam in g["seams"]:
        for lado in ("a", "b"):
            for tramo in seam[lado]:
                assert tramo["panel"] in paneles
                assert 0 <= tramo["segment"] < paneles[tramo["panel"]]
    # costados, pinzas, centros y cinturilla: las mismas trece del molde
    assert len(g["seams"]) == 13
    cinturilla = [s for s in g["seams"] if len(s["b"]) > 1]
    assert len(cinturilla) == 1
    assert len(cinturilla[0]["b"]) == 10


def test_el_zip_tiene_manifest_y_garment(tmp_path: Path, garment) -> None:
    g, _ = garment
    ruta = tmp_path / "pollera.ffbrc"
    escribir(g, str(ruta))
    with zipfile.ZipFile(ruta) as z:
        assert sorted(z.namelist()) == ["garment.json", "manifest.json"]
        manifest = json.loads(z.read("manifest.json"))
        assert manifest["format"] == "formfabric"
        assert manifest["schema"] == 1
        assert json.loads(z.read("garment.json"))["units"] == "mm"


def test_la_cinturilla_declara_el_cruce_del_cierre(garment) -> None:
    """La banda se corta cintura + cruce del cierre y la costura va 1 a 1: el
    desbalance que mide el motor es el cruce, y esta escrito."""
    g, _ = garment
    cinturilla = g["cinturilla_mm"]
    paneles = g["cintura_paneles_mm"]
    assert cinturilla > paneles
    assert round(cinturilla - paneles, 1) == 30.0  # 3 cm de cruce para el boton
    banda = next(s for s in g["seams"] if len(s["b"]) > 1)
    assert banda["a"][0]["panel"] == 5
    # 1 a 1 como en el archivo de la M: el cruce queda como desbalance declarado
    assert banda["a"][0]["t0"] == 0.0
    assert banda["a"][0]["t1"] == 1.0
    for tramo in banda["b"]:
        assert tramo["t0"] == 0.0 and tramo["t1"] == 1.0


def test_el_mapa_dice_las_dos_medidas_de_la_cinturilla() -> None:
    from scripts.mapa_costuras import mapa

    medidas = MedidasCuerpo.desde_talle("S").con_medidas({"cintura": 63.97, "cadera": 92.87})
    salida = mapa("pollera", medidas, "S")
    assert salida["cinturilla_mm"] == pytest.approx(684.6, abs=0.1)
    assert salida["cintura_paneles_mm"] == pytest.approx(654.6, abs=0.1)
    assert salida["cruce_cierre_mm"] == pytest.approx(30.0, abs=0.1)
    assert "1 a 1" in salida["costura_cinturilla"]
    assert "30.0 mm" in salida["costura_cinturilla"]


def test_el_alto_de_la_prenda_armada_sale_del_molde() -> None:
    """Expectativa geometrica para el carril de 3D: alto del molde ya armado.

    No es una medicion de malla: sale de los paneles, la cintura (doblada al
    medio, asi que su alto terminado es la mitad) y el dobladillo.
    """
    from scripts.mapa_costuras import mapa

    medidas = MedidasCuerpo.desde_talle("S").con_medidas({"cintura": 63.97, "cadera": 92.87})
    salida = mapa("pollera", medidas, "S")
    alto = salida["alto_armado_mm"]
    assert alto is not None
    assert alto["alto_panel_mm"] == pytest.approx(612.5, abs=0.1)
    assert alto["cinturilla_cortada_mm"] == pytest.approx(80.0, abs=0.1)
    assert alto["cinturilla_terminada_mm"] == pytest.approx(40.0, abs=0.1)
    # en el centro la prenda es mas corta que en el costado: la cintura sube 12,5 mm
    assert alto["alto_centro_mm"] == pytest.approx(640.0, abs=0.1)
    assert alto["alto_costado_mm"] == pytest.approx(652.5, abs=0.1)
    assert alto["alto_costado_mm"] - alto["alto_centro_mm"] == pytest.approx(12.5, abs=0.1)
