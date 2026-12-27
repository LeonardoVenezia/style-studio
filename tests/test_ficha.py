"""Tests de la ficha tecnica (engine/ficha y POST /corte/ficha)."""

from __future__ import annotations

from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from api.corte import CorteRequest, armar_corte, pedido_desde_diseno
from api.ficha import codigo_estilo, ficha_de
from api.main import app
from engine.corte.diseno import disenar
from engine.corte.interprete import interpretar
from engine.corte.pdf import armar_plano
from engine.ficha import datos_ficha
from engine.ficha.datos import _lado_con_pique, empalmes_sin_pique
from render.ficha import ficha_pdf

TEXTOS = {
    "pollera": "una pollera midi, talle M",
    "pantalon": "un pantalon recto, talle M",
    "short": "un short, talle M",
    "remera": "una remera de manga corta, talle M",
    "vestido": "un vestido midi con manga larga y escote en V, talle M",
    "buzo": "un buzo de frisa, talle M",
}


def _datos(familia: str) -> dict:
    pedido = pedido_desde_diseno(disenar(interpretar(TEXTOS[familia])))
    patron, params = armar_corte(pedido)
    return datos_ficha(patron, params, pedido, codigo_estilo(patron), TEXTOS[familia])


@pytest.mark.parametrize("familia", sorted(TEXTOS))
def test_ficha_tiene_las_secciones(familia: str) -> None:
    d = _datos(familia)
    assert d["familia"] == familia
    assert d["estilo"].startswith("SS-")
    assert d["poms"], "la ficha sin puntos de medida no sirve para medir la muestra"
    assert d["talles"]["M"], "falta la tabla por talle"
    assert d["piezas"] and d["zonas"], "faltan piezas o margenes por zona"
    assert d["operaciones"], "faltan operaciones de costura"
    assert d["materiales"] and d["pasos"], "faltan materiales o pasos"


@pytest.mark.parametrize("familia", sorted(TEXTOS))
def test_numeros_salen_del_motor(familia: str) -> None:
    d = _datos(familia)
    for talle, valores in d["talles"].items():
        for pom in d["poms"]:
            v = valores[pom["cod"]]
            assert isinstance(v, (int, float))
            assert 0 < v < 400, f"{familia} {talle} {pom['cod']} = {v}"
    # El plan es de verificacion: puede quedar por encima de la estimacion del motor
    # (el acomodo del taller es mejor), pero nunca en otro orden de magnitud.
    assert 0 < d["plan"]["largo"] <= 2.5 * d["tela_motor_cm"]
    assert 0 < d["plan"]["aprovechamiento"] < 100


@pytest.mark.parametrize("familia", sorted(TEXTOS))
def test_la_curva_sale_de_la_tabla(familia: str) -> None:
    """El paso de la curva se mide sobre la tabla, no se escribe a mano."""
    d = _datos(familia)
    paso = d["curva"]["paso"]
    assert paso is not None and 0 < paso < 20
    nombre = f"Contorno de {d['curva']['contorno']}"
    cod = next(p["cod"] for p in d["poms"] if p["nombre"] == nombre)
    assert d["talles"]["3XL"][cod] > d["talles"]["XS"][cod]


@pytest.mark.parametrize("familia", sorted(TEXTOS))
def test_pdf_de_la_ficha(familia: str) -> None:
    pdf = ficha_pdf(_datos(familia))
    assert pdf.startswith(b"%PDF")
    assert pdf.count(b"/Type /Page") >= 9, "la ficha son 9 paginas"


@pytest.mark.parametrize("familia", sorted(TEXTOS))
@pytest.mark.parametrize("layout", ["A", "B"])
def test_ningun_texto_desborda_su_columna(familia: str, layout: str) -> None:
    """Al dibujar, cada texto tiene que entrar en el ancho que le deja su columna."""
    from render import ficha as R

    R.ficha_pdf(_datos(familia), layout_medidas=layout)
    assert not R.DESBORDES, R.DESBORDES


@pytest.mark.parametrize("familia", sorted(TEXTOS))
def test_ningun_texto_cruza_su_columna_en_el_pdf(familia: str) -> None:
    """Lo mismo, medido sobre el PDF: el bounding box de cada palabra dentro de su celda."""
    pytest.importorskip("pymupdf")
    from render.chequeo import auditar

    pdf, problemas = auditar(_datos(familia), "B")
    assert pdf.startswith(b"%PDF")
    assert not problemas, problemas


def test_endpoint_ficha() -> None:
    client = TestClient(app)
    r = client.post("/corte/ficha", json={"familia": "pantalon", "talle": "M"})
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF")
    assert "ficha_pantalon_M.pdf" in r.headers["content-disposition"]


def test_ficha_y_molde_del_mismo_patron() -> None:
    """La ficha y el molde salen del mismo patron: mismas piezas y mismas hojas."""
    pedido = pedido_desde_diseno(disenar(interpretar(TEXTOS["remera"])))
    patron, params = armar_corte(pedido)
    d = datos_ficha(patron, params, pedido, codigo_estilo(patron))
    assert [p["key"] for p in d["piezas"]] == [p.key for p in patron.pieces]
    assert d["paginas_a4"] == armar_plano(patron, params).paginas
    assert ficha_de(patron, params, pedido).startswith(b"%PDF")


def test_el_aviso_de_piques_sale_del_molde() -> None:
    """El aviso se calcula sobre el patron: si el molde cubre las costuras, no aparece."""
    for familia in sorted(TEXTOS):
        pedido = pedido_desde_diseno(disenar(interpretar(TEXTOS[familia])))
        patron, _ = armar_corte(pedido)
        faltan = empalmes_sin_pique(patron)
        assert set(faltan) <= {s.name for s in patron.seams}

        piezas = []
        for pieza in patron.pieces:
            segs = pieza.outline.closed().segments
            puntos = set(pieza.notches)
            for seam in patron.seams:
                for lado in (seam.lado_a, seam.lado_b):
                    for key, (i, j) in lado:
                        if key == pieza.key:
                            for idx in range(i, min(j + 1, len(segs))):
                                puntos.add((segs[idx].a[0], segs[idx].a[1]))
            piezas.append(replace(pieza, notches=tuple(puntos)))
        tapado = replace(patron, pieces=tuple(piezas))
        assert empalmes_sin_pique(tapado) == [], familia


def test_un_pique_fuera_del_medio_del_tramo_cuenta() -> None:
    """El pique de la cinturilla no cae justo en el medio del lado largo.

    Se mira el molde del short: la cinturilla es una tira de 77 cm y el pique del
    lado que se cose a la cintura esta en 42,5, no en 38,5. Antes se muestreaba el
    tramo en 16 puntos y ese pique quedaba entre dos muestras, asi que la ficha
    avisaba "sin pique" sobre una costura que el molde si marca.
    """
    patron, _ = armar_corte(CorteRequest(familia="short", talle="M"))
    cinturilla = patron.piece("cinturilla")
    segs = cinturilla.outline.closed().segments
    medio = ((segs[0].a[0] + segs[0].b[0]) / 2, (segs[0].a[1] + segs[0].b[1]) / 2)
    en_el_lado = [n for n in cinturilla.notches if abs(n[1] - segs[0].a[1]) < 0.1]
    assert en_el_lado, "el molde tiene que marcar el lado largo de la cinturilla"
    assert abs(en_el_lado[0][0] - medio[0]) > 1.0, "el caso pierde sentido si cae justo en el medio"
    assert _lado_con_pique(patron, (("cinturilla", (0, 1)),), 0.6)


def test_la_curva_de_talles_sale_del_motor() -> None:
    """Con la curva comercial del motor, el pendiente de la curva ya no corresponde."""
    for familia in sorted(TEXTOS):
        d = _datos(familia)
        paso = d["curva"]["paso"]
        assert paso is not None
        assert 3.5 <= paso <= 6.5, f"{familia}: el motor sube {paso} cm por talle"
