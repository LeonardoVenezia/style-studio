"""Bolsillo de parche: pieza aparte, bordes libres y hoja que dice donde va (D080)."""

from __future__ import annotations

import pytest

from engine.corte import MedidasCuerpo, draft_pantalon, draft_pollera, verificar
from engine.corte.armado import instrucciones
from engine.corte.bolsillos import ALTO_CM, ANCHO_CM, BOLSILLOS


@pytest.mark.parametrize("donde", list(BOLSILLOS))
def test_la_pollera_verifica_con_bolsillos(donde: str) -> None:
    patron = draft_pollera(MedidasCuerpo.desde_talle("M"), "M", bolsillos=donde)
    report = verificar(patron)
    assert report.ok, [i.detail for i in report.issues]
    claves = [p.key for p in patron.pieces]
    if donde == "ninguno":
        assert not any(k.startswith("bolsillo") for k in claves)
    elif donde == "ambos":
        assert "bolsillo_delantero" in claves and "bolsillo_trasero" in claves
    else:
        assert f"bolsillo_{donde}" in claves


@pytest.mark.parametrize("donde", ["delantero", "trasero", "ambos"])
def test_el_pantalon_verifica_con_bolsillos(donde: str) -> None:
    patron = draft_pantalon(
        MedidasCuerpo.desde_talle("M"), "M", cintura_tipo="elastica", bolsillos=donde
    )
    assert verificar(patron).ok


def test_la_pieza_del_bolsillo_es_un_rectangulo_aparte() -> None:
    patron = draft_pollera(MedidasCuerpo.desde_talle("M"), "M", bolsillos="trasero")
    pieza = next(p for p in patron.pieces if p.key == "bolsillo_trasero")
    xs = [pt[0] for seg in pieza.outline.segments for pt in (seg.a, seg.b)]
    ys = [pt[1] for seg in pieza.outline.segments for pt in (seg.a, seg.b)]
    assert max(xs) - min(xs) == pytest.approx(ANCHO_CM)
    assert max(ys) - min(ys) == pytest.approx(ALTO_CM)
    assert pieza.cut == 2
    # arriba se dobla; los otros tres lados son costura
    assert pieza.edges[0] == "dobladillo"
    assert pieza.edges.count("costura") == 3


def test_la_hoja_dice_donde_va_y_como_se_cose() -> None:
    """Un molde que dibuja el bolsillo y no explica donde va no esta terminado."""
    patron = draft_pollera(MedidasCuerpo.desde_talle("M"), "M", bolsillos="ambos")
    ins = instrucciones(patron)
    pasos = " ".join(ins.pasos)
    assert "Bolsillo delantero" in pasos and "Bolsillo trasero" in pasos
    assert "cm del costado" in pasos and "bajo la cintura" in pasos
    assert "pespunteá" in pasos
    piezas = " ".join(ins.piezas)
    assert "Bolsillo (delantero)" in piezas and "Bolsillo (trasero)" in piezas


def test_bolsillo_desconocido_falla() -> None:
    with pytest.raises(ValueError):
        draft_pollera(MedidasCuerpo.desde_talle("M"), "M", bolsillos="cargo")


def test_el_tamano_y_la_altura_se_eligen() -> None:
    """14 x 16 y 4/7 cm son los valores por defecto, no lo unico que hay."""
    patron = draft_pollera(
        MedidasCuerpo.desde_talle("M"),
        "M",
        bolsillos="trasero",
        bolsillo_ancho=16,
        bolsillo_alto=18,
        bolsillo_bajo_cintura=9,
    )
    assert verificar(patron).ok
    pieza = next(p for p in patron.pieces if p.key == "bolsillo_trasero")
    xs = [pt[0] for seg in pieza.outline.segments for pt in (seg.a, seg.b)]
    ys = [pt[1] for seg in pieza.outline.segments for pt in (seg.a, seg.b)]
    assert max(xs) - min(xs) == pytest.approx(16.0)
    assert max(ys) - min(ys) == pytest.approx(18.0)
    # la hoja de armado usa la altura elegida, no el valor de la fuente
    assert "9 cm bajo la cintura" in " ".join(instrucciones(patron).pasos)


def test_la_vista_previa_nombra_los_bolsillos() -> None:
    """Salian como "bolsillo_delantero" crudo en la vista previa del molde."""
    from engine.corte.medidas import ParametrosCorte
    from engine.corte.svg import pattern_svg

    patron = draft_pollera(MedidasCuerpo.desde_talle("M"), "M", bolsillos="ambos")
    svg = pattern_svg(patron, params=ParametrosCorte())
    assert "Bolsillo del." in svg and "Bolsillo tras." in svg
    assert "bolsillo_delantero" not in svg


def _costado(pieza: object, y: float) -> float:
    from engine.corte.bolsillos import costado_x

    valor = costado_x(pieza, y)  # type: ignore[arg-type]
    assert valor is not None
    return valor


@pytest.mark.parametrize(
    ("familia", "cuerpo_delantero", "cuerpo_trasero"),
    [("pollera", "delantera", "trasera"), ("pantalon", "delantera", "espalda")],
)
def test_la_marca_queda_a_la_distancia_que_dice_la_hoja(
    familia: str, cuerpo_delantero: str, cuerpo_trasero: str
) -> None:
    """El pedido del padre: medir la marca contra el costado, no mirarla.

    Si el signo "hacia adentro" se invierte, la marca cae afuera de la pieza y
    este test falla en vez de dibujar un bolsillo donde no va.
    """
    from engine.corte.bolsillos import UBICACION

    patron = (
        draft_pollera(MedidasCuerpo.desde_talle("M"), "M", bolsillos="ambos")
        if familia == "pollera"
        else draft_pantalon(MedidasCuerpo.desde_talle("M"), "M", bolsillos="ambos")
    )
    assert verificar(patron).ok
    for cuerpo, ubic in ((cuerpo_delantero, "delantero"), (cuerpo_trasero, "trasero")):
        pieza = next(p for p in patron.pieces if p.key == cuerpo)
        assert len(pieza.marks) == 1, f"{familia}/{cuerpo}: falta la marca del bolsillo"
        marca = pieza.marks[0]
        xs = [pt[0] for seg in marca.segments for pt in (seg.a, seg.b)]
        ys = [pt[1] for seg in marca.segments for pt in (seg.a, seg.b)]
        # eje vertical: el borde de arriba esta a la altura pedida y el alto es el del bolsillo
        assert min(ys) == pytest.approx(UBICACION[ubic]["bajo_cintura_cm"])
        assert max(ys) - min(ys) == pytest.approx(ALTO_CM)
        # eje horizontal: el lado mas cercano al costado queda a la distancia de la hoja
        costado = _costado(pieza, min(ys))
        lado = min(xs, key=lambda x: abs(x - costado))
        assert abs(abs(lado - costado) - UBICACION[ubic]["desde_costado_cm"]) < 0.05
        # y la marca entera adentro de la pieza
        cuerpo_xs = [pt[0] for seg in pieza.outline.segments for pt in (seg.a, seg.b)]
        assert min(xs) > min(cuerpo_xs) and max(xs) < max(cuerpo_xs)
        assert max(ys) < max(pt[1] for seg in pieza.outline.segments for pt in (seg.a, seg.b))


def test_la_marca_respeta_la_altura_elegida() -> None:
    patron = draft_pollera(
        MedidasCuerpo.desde_talle("M"), "M", bolsillos="trasero", bolsillo_bajo_cintura=9
    )
    pieza = next(p for p in patron.pieces if p.key == "trasera")
    marca = pieza.marks[0]
    ys = [pt[1] for seg in marca.segments for pt in (seg.a, seg.b)]
    assert min(ys) == pytest.approx(9.0)


def test_bolsillo_de_vivo_verifica_y_trae_sus_piezas() -> None:
    """Vivo, bolsa y la boca marcada sobre el cuerpo (una linea, no un rectangulo)."""
    from engine.corte.bolsillos import BOLSA_ALTO_CM, VIVO_BOCA_CM, VIVO_EXTRA_CM

    for familia, cuerpo in (("pollera", "delantera"), ("pantalon", "delantera")):
        patron = (
            draft_pollera(MedidasCuerpo.desde_talle("M"), "M", bolsillos="delantero", bolsillo_tipo="vivo")
            if familia == "pollera"
            else draft_pantalon(MedidasCuerpo.desde_talle("M"), "M", bolsillos="delantero", bolsillo_tipo="vivo")
        )
        assert verificar(patron).ok, familia
        claves = [p.key for p in patron.pieces]
        assert "vivo" in claves and "bolsa" in claves
        pieza = next(p for p in patron.pieces if p.key == cuerpo)
        assert len(pieza.marks) == 1
        boca = pieza.marks[0]
        # la boca es una linea del largo pedido
        assert len(boca.segments) == 1
        assert boca.length() == pytest.approx(VIVO_BOCA_CM)
        vivo = next(p for p in patron.pieces if p.key == "vivo")
        xs = [pt[0] for seg in vivo.outline.segments for pt in (seg.a, seg.b)]
        assert max(xs) - min(xs) == pytest.approx(VIVO_BOCA_CM + 2 * VIVO_EXTRA_CM)
        bolsa = next(p for p in patron.pieces if p.key == "bolsa")
        ys = [pt[1] for seg in bolsa.outline.segments for pt in (seg.a, seg.b)]
        assert max(ys) - min(ys) == pytest.approx(BOLSA_ALTO_CM)


def test_la_hoja_explica_el_bolsillo_de_vivo() -> None:
    patron = draft_pollera(
        MedidasCuerpo.desde_talle("M"), "M", bolsillos="delantero", bolsillo_tipo="vivo"
    )
    pasos = " ".join(instrucciones(patron).pasos)
    assert "Bolsillo de vivo" in pasos
    assert "13 cm" in pasos and "cm del costado" in pasos
    assert "Abrí la tela" in pasos and "Bolsa:" in pasos
    assert "Vivo del bolsillo" in " ".join(instrucciones(patron).piezas)


@pytest.mark.parametrize(
    ("familia", "cuerpo"),
    [("pollera", "delantera"), ("pantalon", "delantera"), ("pantalon", "espalda")],
)
def test_la_boca_del_vivo_queda_determinada(familia: str, cuerpo: str) -> None:
    """La boca se corta con tijera: largo, distancia al costado y altura, medidos."""
    from engine.corte.bolsillos import UBICACION, VIVO_BOCA_CM

    donde = "trasero" if cuerpo in ("trasera", "espalda") else "delantero"
    patron = (
        draft_pollera(MedidasCuerpo.desde_talle("M"), "M", bolsillos=donde, bolsillo_tipo="vivo")
        if familia == "pollera"
        else draft_pantalon(MedidasCuerpo.desde_talle("M"), "M", bolsillos=donde, bolsillo_tipo="vivo")
    )
    assert verificar(patron).ok
    pieza = next(p for p in patron.pieces if p.key == cuerpo)
    marca = pieza.marks[0]
    (x1, y1), (x2, y2) = marca.segments[0].a, marca.segments[0].b
    # largo de la boca
    assert abs(x1 - x2) == pytest.approx(VIVO_BOCA_CM)
    # horizontal: el extremo mas cercano al costado, a la distancia de la hoja
    costado = _costado(pieza, y1)
    cerca = min(x1, x2, key=lambda x: abs(x - costado))
    assert abs(abs(cerca - costado) - UBICACION[donde]["desde_costado_cm"]) < 0.05
    # vertical: la altura pedida, y los dos extremos a la misma altura (linea recta)
    assert y1 == pytest.approx(UBICACION[donde]["bajo_cintura_cm"])
    assert y1 == pytest.approx(y2)
    # adentro de la pieza
    cuerpo_xs = [pt[0] for seg in pieza.outline.segments for pt in (seg.a, seg.b)]
    assert min(x1, x2) > min(cuerpo_xs) and max(x1, x2) < max(cuerpo_xs)


def test_el_vivo_dice_sobre_que_pieza_va() -> None:
    """Decia "sobre el delantero" aunque el bolsillo fuera trasero."""
    from api.corte import CorteRequest, armar_corte

    for donde, esperado in (("trasero", "sobre el trasero"), ("delantero", "sobre el delantero")):
        patron, _ = armar_corte(
            CorteRequest(familia="pantalon", talle="M", bolsillos=donde, bolsillo_tipo="vivo")
        )
        pasos = " ".join(instrucciones(patron).pasos)
        assert esperado in pasos


def test_la_boca_del_vivo_se_puede_elegir() -> None:
    from api.corte import CorteRequest, armar_corte

    patron, _ = armar_corte(
        CorteRequest(
            familia="pantalon", talle="M", bolsillos="delantero", bolsillo_tipo="vivo", bolsillo_boca=15
        )
    )
    assert verificar(patron).ok
    pieza = next(p for p in patron.pieces if p.key == "delantera")
    assert pieza.marks[0].length() == pytest.approx(15.0)
    assert "boca de 15 cm" in " ".join(instrucciones(patron).pasos)


def test_las_piezas_del_vivo_llevan_nombre() -> None:
    """En la vista previa salian en minuscula: "vivo" y "bolsa"."""
    from api.corte import CorteRequest, armar_corte
    from engine.corte.svg import NOMBRES

    patron, _ = armar_corte(
        CorteRequest(familia="pantalon", talle="M", bolsillos="delantero", bolsillo_tipo="vivo")
    )
    for pieza in patron.pieces:
        if pieza.key in ("vivo", "bolsa"):
            assert NOMBRES["es"][pieza.key][0].isupper()


def test_el_tipo_de_bolsillo_se_cambia_en_un_turno_siguiente() -> None:
    """"mejor de parche" se ignoraba: el brief seguia en vivo."""
    from api.corte import ChatRequest, chat_turno

    primero = chat_turno(ChatRequest(mensaje="un pantalon con bolsillo de vivo"))
    assert primero["brief"]["bolsillo_tipo"] == "vivo"
    segundo = chat_turno(ChatRequest(mensaje="mejor de parche", brief=primero["brief"]))
    assert segundo["brief"]["bolsillo_tipo"] == "parche"
    tercero = chat_turno(ChatRequest(mensaje="y la boca de 14", brief=segundo["brief"]))
    assert tercero["brief"]["bolsillo_tipo"] == "parche"
    cuarto = chat_turno(ChatRequest(mensaje="volve al de vivo, boca de 15", brief=tercero["brief"]))
    assert cuarto["brief"]["bolsillo_tipo"] == "vivo"
    assert cuarto["brief"]["bolsillo_boca"] == 15


def test_el_vivo_avisa_cuando_se_piden_los_dos() -> None:
    """La web ofrecia "Los dos" y el molde traia uno solo, sin decir nada."""
    from api.corte import CorteRequest, armar_corte

    for familia in ("pollera", "pantalon"):
        patron, _ = armar_corte(
            CorteRequest(familia=familia, talle="M", bolsillos="ambos", bolsillo_tipo="vivo")
        )
        assert any("va de a uno" in w for w in patron.warnings)
        uno, _ = armar_corte(
            CorteRequest(familia=familia, talle="M", bolsillos="delantero", bolsillo_tipo="vivo")
        )
        assert not any("va de a uno" in w for w in uno.warnings)


def test_el_short_tambien_lleva_bolsillo() -> None:
    """El chat aceptaba "un short con bolsillo" y devolvia el short sin bolsillo,
    sin decir nada."""
    from api.corte import CorteRequest, armar_corte

    parche, _ = armar_corte(
        CorteRequest(familia="short", talle="M", bolsillos="delantero", bolsillo_tipo="parche")
    )
    assert "bolsillo_delantero" in {p.key for p in parche.pieces}
    vivo, _ = armar_corte(
        CorteRequest(familia="short", talle="M", bolsillos="trasero", bolsillo_tipo="vivo")
    )
    assert {"vivo", "bolsa"} <= {p.key for p in vivo.pieces}
    pasos = " ".join(instrucciones(vivo).pasos)
    assert "sobre el trasero" in pasos
    assert verificar(vivo).ok


def test_la_boca_de_la_pierna_se_puede_pedir_en_cm() -> None:
    """Antes "boca de 20 cm" se avisaba; ahora el molde la usa."""
    from api.corte import ChatRequest, CorteRequest, armar_corte, chat_turno
    from engine.corte.medidas import MedidasCuerpo
    from engine.corte.pantalon import draft_pantalon

    patron, _ = armar_corte(CorteRequest(familia="pantalon", talle="M", boca_cm=20))
    assert verificar(patron).ok
    # la boca que el motor declara es la pedida
    directo = draft_pantalon(MedidasCuerpo.desde_talle("M"), "M", boca=20)
    assert len(patron.pieces) == len(directo.pieces)

    dicho = chat_turno(ChatRequest(mensaje="un pantalon con boca de 20 cm"))["mensaje"]
    assert "Boca de la pierna: 20 cm" in dicho
    assert "todavía no la cambio" not in dicho

    # si el numero no entra, el aviso dice que paso con el numero
    ancha = chat_turno(ChatRequest(mensaje="un pantalon con boca de 40 cm"))["mensaje"]
    assert "Pediste 40 cm de boca" in ancha
    assert "la dejé en" in ancha
