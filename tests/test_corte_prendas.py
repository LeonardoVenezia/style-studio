"""Tests de las familias de corte: pollera, pantalon y remera.

Verifican las propiedades estructurales en todos los talles y valores
"golden" del talle M calculados a mano desde las formulas de la fuente
(gedwoods/BurdaStyle, adaptado de Aldrich; ver docs/fuentes.md).
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from engine.corte import (
    MedidasCuerpo,
    draft_pantalon,
    draft_pollera,
    draft_remera,
    draft_vestido,
    verificar,
)
from engine.corte.prendas import remera as controles_remera
from engine.corte.svg import pattern_svg
from engine.corte.verificar import CorteReport
from engine.sizes import BODY_SIZES

TALLES = ["XS", "S", "M", "L", "XL", "2XL", "3XL"]


@pytest.mark.parametrize("talle", TALLES)
def test_pollera_verifica(talle: str) -> None:
    m = MedidasCuerpo.desde_talle(talle)
    report = verificar(draft_pollera(m, talle=talle))
    assert report.ok, report.issues


@pytest.mark.parametrize("talle", TALLES)
def test_pantalon_verifica(talle: str) -> None:
    m = MedidasCuerpo.desde_talle(talle)
    report = verificar(draft_pantalon(m, talle=talle))
    assert report.ok, report.issues


@pytest.mark.parametrize("talle", TALLES)
def test_remera_verifica(talle: str) -> None:
    m = MedidasCuerpo.desde_talle(talle)
    report = verificar(draft_remera(m, talle=talle))
    assert report.ok, report.issues


def test_pollera_golden_m() -> None:
    m = MedidasCuerpo.desde_talle("M")
    pat = draft_pollera(m, talle="M")
    # Fuente paso 1: ancho medio patron = cadera/2 + holgura/2 = 51,5.
    assert pat.meta["ancho_cadera_trasera"] + pat.meta["ancho_cadera_delantera"] == pytest.approx(
        51.5
    )
    # Paso 6: costado a cadera/4 + holgura/2 desde el centro trasero.
    assert pat.meta["ancho_cadera_trasera"] == pytest.approx(26.5)
    # Paso 7: punto J de cintura trasera en cintura/4 + 4,25.
    trasera = pat.piece("trasera")
    assert trasera.outline.start == pytest.approx((0.0, 0.0))
    # Cinturilla: cintura + holgura + extension 3.
    cinturilla = pat.piece("cinturilla")
    # La cinturilla da la vuelta entera sobre la cintura DIBUJADA (los paneles van a
    # la mitad) mas 3 cm de cruce del cierre; el perimetro suma los 2 lados de 8 cm.
    from engine.corte.costuras import largo_borde

    cintura_dibujada = largo_borde(pat, "trasera", "cintura") + largo_borde(
        pat, "delantera", "cintura"
    )
    assert cinturilla.outline.length() == pytest.approx(2 * (2 * cintura_dibujada + 3) + 16)


def test_pantalon_golden_m() -> None:
    m = MedidasCuerpo.desde_talle("M")
    pat = draft_pantalon(m, talle="M")
    # Paso 2: tiro = 0,175 * cintura + 15,4 = 28,7.
    assert pat.meta["tiro"] == pytest.approx(28.7)
    # Paso 13: boca = 0,125 * cintura + 13 = 22,5.
    assert pat.meta["boca"] == pytest.approx(22.5)
    # Cadera total = cadera + holgura (delantera +1, espalda +3 por lado).
    total = pat.meta["cadera_delantera"] + pat.meta["cadera_espalda"]
    assert total == pytest.approx(100 / 2 + 2.0)


def test_remera_golden_m() -> None:
    m = MedidasCuerpo.desde_talle("M")
    pat = draft_remera(m, talle="M")
    # La copa mide la suma de sisas MAS la holgura de copa (2 cm, 1 por lado): es la
    # diferencia que se reparte al coser. Igual que la sisa dejaba la manga corta (D115).
    assert pat.meta["copa"] == pytest.approx(
        pat.meta["sisa_espalda"] + pat.meta["sisa_delantera"] + 2.0, abs=0.05
    )
    # Ancho de cuarto de patron: (busto + holgura) / 4.
    delantera = pat.piece("delantera")
    hem = delantera.outline.segments[4]
    assert abs(hem.b[0] - hem.a[0]) == pytest.approx((BODY_SIZES["M"].bust_cm + 8) / 4)
    # Escote delantero mas profundo que el trasero.
    assert pat.meta["escote"] > 2 * 7.5


@pytest.mark.parametrize("familia", ["pollera", "pantalon", "remera"])
def test_svg_valido(familia: str) -> None:
    import xml.etree.ElementTree as ET

    m = MedidasCuerpo.desde_talle("M")
    draft = {"pollera": draft_pollera, "pantalon": draft_pantalon, "remera": draft_remera}[familia]
    svg = pattern_svg(draft(m, talle="M"))
    ET.fromstring(svg)
    assert "<svg" in svg and "</svg>" in svg


def test_remera_medidas_personalizadas() -> None:
    m = MedidasCuerpo.desde_talle("M").con(busto=110.0)
    pat = draft_remera(m, talle="M")
    report = verificar(pat)
    assert report.ok, report.issues
    delantera = pat.piece("delantera")
    hem = delantera.outline.segments[4]
    assert abs(hem.b[0] - hem.a[0]) == pytest.approx((110 + 8) / 4)


# --- tipo de pinza: cintura (fuente) o ninguna ---


@pytest.mark.parametrize("talle", ["XS", "S", "M", "L", "XL", "2XL", "3XL"])
@pytest.mark.parametrize("cuerpo", [None, {"busto": 87.5, "cintura": 61.2, "cadera": 93.2}])
def test_pollera_sin_pinzas_verifica(talle, cuerpo) -> None:
    m = MedidasCuerpo.desde_talle(talle)
    if cuerpo:
        m = m.con_medidas(cuerpo)
    patron = draft_pollera(m, talle, pinzas="ninguna")
    report = verificar(patron)
    assert report.ok, report.issues
    # Sin pinzas: ni piezas con pinzas ni tramos etiquetados como tales.
    assert all(not p.darts for p in patron.pieces)
    assert all("pinza" not in p.edges for p in patron.pieces)


def test_la_pollera_sin_pinzas_toma_la_diferencia_en_el_costado() -> None:
    m = MedidasCuerpo.desde_talle("M").con_medidas({"busto": 87.5, "cintura": 61.2, "cadera": 93.2})
    con = draft_pollera(m, "M")
    sin = draft_pollera(m, "M", pinzas="ninguna")
    # La cintura queda en un solo tramo (sin huecos de pinza); con pinzas son tres.
    assert sin.piece("trasera").edges.count("cintura") == 1
    assert con.piece("trasera").edges.count("cintura") == 3
    # El costado sin pinzas es mas largo: absorbe la diferencia cadera-cintura.
    assert sin.piece("trasera").outline.sub_outline(1, 2).length() > (
        con.piece("trasera").outline.sub_outline(7, 8).length()
    )


def test_tipo_de_pinza_desconocido_no_pasa() -> None:
    with pytest.raises(ValueError, match="tipo de pinza"):
        draft_pollera(MedidasCuerpo.desde_talle("M"), "M", pinzas="francesa")


def test_el_chat_entiende_sin_pinzas() -> None:
    from api.corte import ChatRequest, chat_turno

    out = chat_turno(ChatRequest(mensaje="una pollera recta sin pinzas"))
    assert out["listo"]
    assert out["pedido"]["pinzas"] == "ninguna"  # type: ignore[index]
    assert "Sin pinzas" in out["mensaje"]  # type: ignore[operator]
    # En una prenda que no elige tipo de pinza se avisa en vez de cambiar nada.
    otra = chat_turno(ChatRequest(mensaje="una remera sin pinzas"))
    assert otra["pedido"].get("pinzas") is None  # type: ignore[union-attr]
    assert any("tipo de pinza" in a for a in otra["no_soportado"])  # type: ignore[attr-defined]


# --- escote: redondo (fuente), en V, cuadrado y barco ---


@pytest.mark.parametrize("talle", ["XS", "S", "M", "L", "XL", "2XL", "3XL"])
@pytest.mark.parametrize("escote", ["redondo", "en_v", "cuadrado", "barco"])
def test_remera_con_cada_escote_verifica(talle, escote) -> None:
    patron = draft_remera(MedidasCuerpo.desde_talle(talle), talle, escote=escote)
    report = verificar(patron)
    assert report.ok, report.issues


@pytest.mark.parametrize("escote", ["redondo", "en_v", "cuadrado", "barco"])
def test_vestido_con_cada_escote_verifica(escote) -> None:
    m = MedidasCuerpo.desde_talle("M").con_medidas({"busto": 87.5, "cintura": 61.2, "cadera": 93.2})
    report = verificar(draft_vestido(m, "M", escote=escote))
    assert report.ok, report.issues


def test_el_escote_cuadrado_tiene_dos_tramos_y_el_resto_uno() -> None:
    m = MedidasCuerpo.desde_talle("M")
    for escote, tramos in (("redondo", 1), ("en_v", 1), ("barco", 1), ("cuadrado", 2)):
        patron = draft_remera(m, "M", escote=escote)
        assert patron.piece("delantera").edges.count("cuello") == tramos
        # La espalda no cambia: siempre redonda y de un tramo.
        assert patron.piece("espalda").edges.count("cuello") == 1


def test_el_rib_sigue_al_escote_elegido() -> None:
    m = MedidasCuerpo.desde_talle("M")
    redondo = draft_remera(m, "M", escote="redondo")
    v = draft_remera(m, "M", escote="en_v")
    # El rib mide el 85 % del escote: si el escote cambia, el rib cambia con el.
    assert abs(v.meta["escote"] - redondo.meta["escote"]) > 0.1
    # El rib es un rectangulo: 2 * largo + 2 * 3,5 de alto. El escote del molde es
    # media prenda, asi que la tira mide el 85 % de la vuelta entera (D103).
    assert v.piece("cuello").outline.length() - 7.0 == pytest.approx(
        2 * (2 * v.meta["escote"]) * 0.85, abs=0.6
    )
    assert v.piece("cuello").outline.length() < redondo.piece("cuello").outline.length()


def test_la_profundidad_del_escote_se_puede_pedir_en_cm() -> None:
    m = MedidasCuerpo.desde_talle("M")
    hondo = draft_remera(m, "M", escote="en_v", escote_cm=20.0)
    assert hondo.meta["escote"] > draft_remera(m, "M", escote="en_v").meta["escote"]


def test_escote_desconocido_no_pasa() -> None:
    with pytest.raises(ValueError, match="escote desconocido"):
        draft_remera(MedidasCuerpo.desde_talle("M"), "M", escote="italiano")


def test_el_chat_entiende_el_escote_y_lo_declara() -> None:
    from api.corte import ChatRequest, chat_turno

    out = chat_turno(ChatRequest(mensaje="una remera con escote en v de 12 cm"))
    assert out["listo"]
    pedido = out["pedido"]
    assert pedido["escote"] == "en_v"  # type: ignore[index]
    assert pedido["escote_cm"] == 12.0  # type: ignore[index]
    assert "escote" in out["mensaje"].lower()  # type: ignore[union-attr]
    # En una prenda sin escote se avisa en vez de cambiarlo.
    otra = chat_turno(ChatRequest(mensaje="una pollera con escote barco"))
    assert otra["pedido"].get("escote") is None  # type: ignore[union-attr]
    assert any("no lleva escote" in a for a in otra["no_soportado"])  # type: ignore[attr-defined]


def test_la_costura_del_cuello_cierra_en_todos_los_escotes() -> None:
    from engine.corte.costuras import remera as costuras_remera
    from engine.corte.costuras import resolver

    m = MedidasCuerpo.desde_talle("M")
    for escote in ("redondo", "en_v", "cuadrado", "barco"):
        patron = draft_remera(m, "M", escote=escote)
        pares = resolver(costuras_remera.DECLARACION, patron)
        cuello = [p for p in pares if p.name == "cuello_escote"]
        assert cuello, escote
        # El escote se declara por borde: el cuadrado (dos tramos) entra igual.
        assert cuello[0].ease_cm != 0.0
        assert patron.piece("delantera").edges.count("cuello") in (1, 2)


# --- ubicacion de las pinzas: mismo ancho, misma forma, hilo afuera (D075) ---

UBICACIONES = ("repartidas", "al_centro", "al_costado")


@pytest.mark.parametrize("talle", TALLES)
@pytest.mark.parametrize("ubicacion", UBICACIONES)
def test_la_pollera_verifica_con_cada_ubicacion_de_pinzas(talle, ubicacion) -> None:
    patron = draft_pollera(MedidasCuerpo.desde_talle(talle), talle, pinzas_ubicacion=ubicacion)
    report = verificar(patron)
    assert report.ok, report.issues


@pytest.mark.parametrize("ubicacion", UBICACIONES)
def test_la_ubicacion_no_cambia_el_ancho_de_cintura_ni_el_costado(ubicacion) -> None:
    # La regla del padre: si al compensar el borde la pieza cambia de forma, el test
    # la fija. Mismo ancho de cintura y misma forma de costado con las pinzas donde sea.
    m = MedidasCuerpo.desde_talle("M")
    base = draft_pollera(m, "M", pinzas_ubicacion="repartidas")
    otra = draft_pollera(m, "M", pinzas_ubicacion=ubicacion)
    for pieza in ("trasera", "delantera"):
        pb, po = base.piece(pieza), otra.piece(pieza)
        cb = [seg for seg, e in zip(pb.outline.closed().segments, pb.edges, strict=True) if e == "costado"]
        co = [seg for seg, e in zip(po.outline.closed().segments, po.edges, strict=True) if e == "costado"]
        assert len(cb) == len(co)
        for sb, so in zip(cb, co, strict=True):
            assert sb.a == pytest.approx(so.a, abs=1e-9)
            assert sb.b == pytest.approx(so.b, abs=1e-9)
        # Ancho de cintura: los extremos del borde de cintura, iguales.
        cint_b = [seg for seg, e in zip(pb.outline.closed().segments, pb.edges, strict=True) if e == "cintura"]
        cint_o = [seg for seg, e in zip(po.outline.closed().segments, po.edges, strict=True) if e == "cintura"]
        assert cint_b[0].a == pytest.approx(cint_o[0].a, abs=1e-9)
        assert cint_b[-1].b == pytest.approx(cint_o[-1].b, abs=1e-9)


@pytest.mark.parametrize("talle", TALLES)
@pytest.mark.parametrize("ubicacion", UBICACIONES)
def test_el_hilo_no_cae_dentro_de_una_pinza(talle, ubicacion) -> None:
    patron = draft_pollera(MedidasCuerpo.desde_talle(talle), talle, pinzas_ubicacion=ubicacion)
    for pieza in ("trasera", "delantera"):
        p = patron.piece(pieza)
        assert p.grainline is not None
        x = p.grainline[0][0]
        for d in p.darts:
            lo, hi = min(d.p1[0], d.p2[0]), max(d.p1[0], d.p2[0])
            assert not lo <= x <= hi, f"{pieza}: el hilo cae dentro de una pinza"


@pytest.mark.parametrize("talle", TALLES)
def test_la_cintura_dibujada_mide_lo_mismo_con_las_pinzas_donde_sea(talle) -> None:
    # El borde de cintura se compensa solo: la suma de los tramos de cintura no cambia
    # con la ubicacion de las pinzas (antes crecia hasta 0,8 cm al juntarlas).
    from engine.corte.costuras import largo_borde

    m = MedidasCuerpo.desde_talle(talle)
    largos = [
        sum(largo_borde(draft_pollera(m, talle, pinzas_ubicacion=u), pieza, "cintura")
            for pieza in ("trasera", "delantera"))
        for u in UBICACIONES
    ]
    # Queda un residuo de ~0,08 cm (el desvio se escala con el tramo, no es exacto):
    # muy por debajo de la tolerancia de 0,75 y diez veces menos que el 0,8 de antes.
    assert max(largos) - min(largos) < 0.15, largos


def test_ubicacion_de_pinza_desconocida_no_pasa() -> None:
    with pytest.raises(ValueError, match="ubicacion de pinza desconocida"):
        draft_pollera(MedidasCuerpo.desde_talle("M"), "M", pinzas_ubicacion="al_hombro")


def test_el_chat_entiende_donde_van_las_pinzas() -> None:
    from api.corte import ChatRequest, chat_turno

    out = chat_turno(ChatRequest(mensaje="una pollera con pinzas al costado"))
    assert out["listo"]
    assert out["pedido"]["pinzas_ubicacion"] == "al_costado"  # type: ignore[index]
    assert "costado" in out["mensaje"]  # type: ignore[operator]
    centro = chat_turno(ChatRequest(mensaje="pollera con pinzas cerca del centro"))
    assert centro["pedido"]["pinzas_ubicacion"] == "al_centro"  # type: ignore[index]
    # Sin pinzas no hay ubicacion, y en otra prenda se avisa.
    sin = chat_turno(ChatRequest(mensaje="pollera sin pinzas al centro"))
    assert sin["pedido"].get("pinzas_ubicacion") is None  # type: ignore[union-attr]
    assert any("sin pinzas a la vez" in a for a in sin["no_soportado"])  # type: ignore[attr-defined]
    otra = chat_turno(ChatRequest(mensaje="una remera con pinzas al costado"))
    assert any("ubicación de las pinzas" in a for a in otra["no_soportado"])  # type: ignore[attr-defined]


# --- cintura elastica (D077) ---


@pytest.mark.parametrize("talle", TALLES)
def test_la_pollera_con_cintura_elastica_verifica(talle) -> None:
    patron = draft_pollera(MedidasCuerpo.desde_talle(talle), talle, cintura_tipo="elastica")
    report = verificar(patron)
    assert report.ok, report.issues


def test_la_cintura_elastica_va_sin_pinzas_y_frunce_el_cuerpo() -> None:
    m = MedidasCuerpo.desde_talle("M")
    elastica = draft_pollera(m, "M", cintura_tipo="elastica")
    rigida = draft_pollera(m, "M", cintura_tipo="rigida")
    # Sin pinzas: el fruncido toma la diferencia cadera-cintura.
    assert not elastica.piece("trasera").darts
    assert not elastica.piece("delantera").darts
    # El cuerpo es mas ancho que la banda: eso es el fruncido, y va declarado.
    cint = next(s for s in elastica.seams if s.name == "cintura_cinturilla")
    assert cint.ease_cm > 5.0
    # La banda mide la cintura (el elastico adentro), no el cuerpo.
    banda = elastica.piece("cinturilla")
    largo_banda = banda.outline.sub_outline(0, 1).length()
    assert largo_banda == pytest.approx(m.cintura + 1.0, abs=0.01)
    # Con cintura rigida la banda da la vuelta entera y hay cruce de cierre.
    assert rigida.piece("cinturilla").outline.sub_outline(0, 1).length() > largo_banda


def test_la_banda_elastica_se_cierra_en_anillo() -> None:
    patron = draft_pollera(MedidasCuerpo.desde_talle("M"), "M", cintura_tipo="elastica")
    assert any(s.name == "cinturilla_anillo" for s in patron.seams)


def test_cintura_desconocida_no_pasa() -> None:
    with pytest.raises(ValueError, match="tipo de cintura desconocido"):
        draft_pollera(MedidasCuerpo.desde_talle("M"), "M", cintura_tipo="con_tiradores")


def test_el_chat_entiende_la_cintura_elastica() -> None:
    from api.corte import ChatRequest, chat_turno

    out = chat_turno(ChatRequest(mensaje="una pollera recta con cintura elastica"))
    assert out["listo"]
    assert out["pedido"]["cintura"] == "elastica"  # type: ignore[index]
    assert "elástica" in out["mensaje"]  # type: ignore[operator]
    # El pantalon ya la ofrece; el vestido todavia no.
    pantalon = chat_turno(ChatRequest(mensaje="un pantalon con cintura elastica"))
    assert pantalon["pedido"]["cintura"] == "elastica"  # type: ignore[index]
    otra = chat_turno(ChatRequest(mensaje="un vestido con cintura elastica"))
    assert any("todavía no ofrece cintura elástica" in a for a in otra["no_soportado"])  # type: ignore[attr-defined]


@pytest.mark.parametrize("talle", TALLES)
def test_el_pantalon_con_cintura_elastica_verifica(talle) -> None:
    patron = draft_pantalon(MedidasCuerpo.desde_talle(talle), talle, cintura_tipo="elastica")
    report = verificar(patron)
    assert report.ok, report.issues


def test_el_pantalon_elastico_va_sin_pinzas_y_con_banda_corta() -> None:
    m = MedidasCuerpo.desde_talle("M")
    elastica = draft_pantalon(m, "M", cintura_tipo="elastica")
    rigida = draft_pantalon(m, "M", cintura_tipo="rigida")
    assert not elastica.piece("delantera").darts
    assert not elastica.piece("espalda").darts
    banda = elastica.piece("cinturilla").outline.sub_outline(0, 1).length()
    assert banda == pytest.approx(m.cintura + 1.0, abs=0.01)
    assert rigida.piece("cinturilla").outline.sub_outline(0, 1).length() > banda
    assert any(s.name == "cinturilla_anillo" for s in elastica.seams)


def test_el_ancho_de_la_cinturilla_es_parametro() -> None:
    """La banda se corta del doble: el alto de la pieza es 2 x el ancho terminado."""
    from engine.corte.medidas import MedidasCuerpo
    from engine.corte.pantalon import draft_pantalon
    from engine.corte.pollera import draft_pollera
    from engine.corte.volados import draft_pollera_volados

    m = MedidasCuerpo.desde_talle("M")

    def alto(pieza) -> float:
        ys = [p[1] for p in pieza.outline.points()]
        return max(ys) - min(ys)

    # Por defecto 4 cm terminada: 8 cm de pieza.
    assert alto(draft_pollera(m, "M", largo=60).piece("cinturilla")) == pytest.approx(8.0)
    assert alto(draft_pollera(m, "M", largo=60, cinturilla_cm=6).piece("cinturilla")) == (
        pytest.approx(12.0)
    )
    assert alto(draft_pantalon(m, "M", cinturilla_cm=5).piece("cinturilla")) == pytest.approx(10.0)
    # La pollera de volados descuenta el ancho pedido del alto de los niveles.
    con_5 = draft_pollera_volados(m, "M", largo=90, niveles=3, cinturilla_cm=5)
    assert alto(con_5.piece("cinturilla")) == pytest.approx(10.0)
    # La linea de hilo cae por donde se dobla: el medio.
    banda = draft_pollera(m, "M", largo=60, cinturilla_cm=6).piece("cinturilla")
    assert banda.grainline[0][1] == pytest.approx(6.0)
    assert banda.grainline[1][1] == pytest.approx(6.0)

    # Fuera de 2 a 8 cm el trazado no lo inventa: avisa.
    for ancho in (1.0, 9.0):
        with pytest.raises(ValueError):
            draft_pollera(m, "M", largo=60, cinturilla_cm=ancho)


# --- la remera sin mapa de costuras: el control de forma no aplica ---

# Lo que mide el control hoy con el mapa declarado (talle M). Es el numero que no
# tiene que moverse: si cambia, el guard de abajo tapo una medida real.
METRICAS_REMERA_M = {
    "ancho_dif": 0.0,
    "copa_altura": 12.412,
    "copa_menos_sisa": 2.0,
    "copa_mitad_delantera": 22.490362,
    "copa_mitad_espalda": 22.074681,
    "copa_sobre_sisa": 0.626236,
    "copa_sube_y_baja": 1.0,
    "escote_ancho": 8.1,
    "escote_ancho_dif": 0.7,
    "escote_angulo_doblez": 0.0,
    "escote_caida_delantera": 10.6,
    "escote_caida_espalda": 1.5,
    "escote_curvo": 1.0,
    "escote_hombro_angulo": 90.0,
    "escote_tramos": 1.0,
    "hombro_largo": 12.5,
    "hombro_pendiente": 16.642551,
    "largo_dif": 0.0,
    "manga_biceps": 33.2,
    "sisa_dif_espalda_delantera": 0.0,
    "sisa_flecha": 2.911509,
    "sisa_monotona": 1.0,
    "sisa_profundidad": 19.82,
}


def _remera_sin_mapa(talle: str = "M"):
    """La remera como la ve el que no tiene el mapa: sin bordes etiquetados ni costuras."""
    patron = draft_remera(MedidasCuerpo.desde_talle(talle), talle=talle)
    return replace(patron, pieces=tuple(replace(p, edges=()) for p in patron.pieces), seams=())


def test_la_remera_sin_mapa_declara_el_control_no_aplicable() -> None:
    report = CorteReport()
    controles_remera.controlar(_remera_sin_mapa(), report)
    # No es un fallo: el molde no tiene nada mal. Es un limite conocido y queda dicho.
    assert report.issues == []
    assert [i.code for i in report.no_aplicables] == ["forma_remera"]
    assert "limite conocido" in report.no_aplicables[0].detail


def test_la_remera_sin_mapa_no_revienta_al_verificar() -> None:
    # Antes el control buscaba el escote por nombre y tiraba IndexError con el mapa oculto.
    report = verificar(_remera_sin_mapa(), cobertura=False, forma=False)
    codigos = [i.code for i in report.no_aplicables]
    assert "forma_remera" in codigos
    # Sin etiquetas de borde tampoco se puede calcular el contorno de corte: se declara
    # no aplicable en vez de inventar un cruce (mismo limite conocido).
    assert "linea_cruzada" in codigos
    assert not [i for i in report.issues if i.code in ("forma_remera", "linea_cruzada")]


def test_la_remera_con_mapa_mide_lo_mismo() -> None:
    patron = draft_remera(MedidasCuerpo.desde_talle("M"), talle="M")
    medido = controles_remera.metricas_remera(patron)
    assert set(medido) == set(METRICAS_REMERA_M)
    for nombre, valor in METRICAS_REMERA_M.items():
        assert medido[nombre] == pytest.approx(valor, abs=1e-6), nombre
    report = CorteReport()
    controles_remera.controlar(patron, report)
    assert report.issues == [] and report.no_aplicables == []


@pytest.mark.parametrize("familia", ["remera", "buzo", "vestido"])
@pytest.mark.parametrize("talle", ["XS", "S", "M", "L", "XL"])
def test_la_copa_va_mas_larga_que_la_sisa(familia: str, talle: str) -> None:
    """D115: la copa tiene que cubrir la sisa con holgura, no medir lo mismo.

    Se mide sobre el molde armado, con los bordes etiquetados: la copa (los dos tramos
    de arriba de la manga) contra la sisa de la espalda mas la delantera.
    """
    from api.corte import CorteRequest, armar_corte
    from engine.corte.costuras import rangos_borde

    patron, _params = armar_corte(CorteRequest(familia=familia, talle=talle))
    claves = {pieza.key for pieza in patron.pieces}
    espalda = "espalda" if "espalda" in claves else "cuerpo_espalda"
    delantera = "delantera" if "delantera" in claves else "cuerpo_delantera"
    sisa = sum(
        patron.piece(pieza).outline.sub_outline(i, j).length()
        for pieza in (espalda, delantera)
        for _, (i, j) in rangos_borde(patron.piece(pieza), "sisa")
    )
    manga = patron.piece("manga")
    copa = sum(
        manga.outline.sub_outline(i, j).length() for _, (i, j) in rangos_borde(manga, "copa")
    )
    holgura = copa - sisa
    assert 1.5 <= holgura <= 3.0, f"{familia} {talle}: la copa mide {copa:.2f} y la sisa {sisa:.2f}"


@pytest.mark.parametrize("familia", ["remera", "buzo", "vestido"])
@pytest.mark.parametrize("talle", ["XS", "S", "M", "L", "XL"])
def test_el_ancho_de_manga_sale_del_brazo(familia: str, talle: str) -> None:
    """D116: el tubo de la manga se mide contra el brazo, no contra la copa.

    Si el ancho saliera del largo de copa, una copa mas larga ensancharia la manga. Se
    fija que el contorno del tubo sea el del brazo mas su holgura, en todos los talles,
    y que la copa siga entrando en la sisa con la holgura de copa.
    """
    from api.corte import CorteRequest, armar_corte
    from engine.corte.costuras import HOLGURA_COPA
    from engine.corte.medidas import MedidasCuerpo
    from engine.corte.remera import HOLGURA_MANGA

    patron, _params = armar_corte(CorteRequest(familia=familia, talle=talle))
    brazo = MedidasCuerpo.desde_talle(talle).brazo
    manga = patron.piece("manga")
    puntos = manga.outline.closed().points(n=64)
    ancho = max(p[0] for p in puntos) - min(p[0] for p in puntos)
    assert ancho == pytest.approx(brazo + HOLGURA_MANGA, abs=0.02)
    sisa = patron.meta["sisa_espalda"] + patron.meta["sisa_delantera"]
    assert patron.meta["copa"] == pytest.approx(sisa + HOLGURA_COPA, abs=0.05)
