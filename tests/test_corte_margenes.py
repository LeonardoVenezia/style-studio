"""Tests de margenes de costura y dobladillo (engine/corte/margenes.py)."""

from __future__ import annotations

import pytest

from engine.corte import (
    MedidasCuerpo,
    ParametrosCorte,
    draft_pantalon,
    draft_pollera,
    draft_remera,
)
from engine.corte.geometry import Line, Outline
from engine.corte.margenes import (
    distancia_minima,
    margen_borde,
    margenes_pieza,
    outline_corte,
    piques_corte,
)
from engine.corte.patron import Piece


def _punto_en_poligono(p: tuple[float, float], poly: list[tuple[float, float]]) -> bool:
    """Ray casting: True si p esta dentro del poligono."""
    x, y = p
    dentro = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > y) != (y1 > y):
            xc = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
            if xc > x:
                dentro = not dentro
    return dentro


def test_valores_por_borde() -> None:
    params = ParametrosCorte()
    assert margen_borde("costado", params) == 1.5
    assert margen_borde("cintura", params) == 1.5
    assert margen_borde("tiro", params) == 1.5
    assert margen_borde("dobladillo", params) == 3.0
    assert margen_borde("sisa", params) == 1.0
    assert margen_borde("cuello", params) == 1.0
    assert margen_borde("copa", params) == 1.0
    assert margen_borde("centro_doblado", params) == 0.0
    assert margen_borde("otro_cualquiera", params) == 1.5


def test_margenes_rectos_exactos() -> None:
    """Cuadrado de 10 cm: costado arriba, dobladillo abajo, hilo a la izquierda."""
    piece = Piece(
        key="cuadrado",
        outline=Outline(
            [
                Line((0.0, 0.0), (10.0, 0.0)),
                Line((10.0, 0.0), (10.0, 10.0)),
                Line((10.0, 10.0), (0.0, 10.0)),
                Line((0.0, 10.0), (0.0, 0.0)),
            ]
        ),
        edges=("costura", "costura", "dobladillo", "centro_doblado"),
    )
    params = ParametrosCorte()
    corte = outline_corte(piece, params)
    pts = corte.points(n=8)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    # Arriba y derecha: 1,5; abajo: 3; izquierda (hilo): 0.
    assert min(ys) == pytest.approx(-1.5, abs=0.02)
    assert max(ys) == pytest.approx(13.0, abs=0.02)
    assert max(xs) == pytest.approx(11.5, abs=0.02)
    assert min(xs) == pytest.approx(0.0, abs=0.02)
    # La esquina hilo-dobladillo cae exactamente en el cruce de los offsets.
    esquina = min(pts, key=lambda p: p[0] ** 2 + (p[1] - 13.0) ** 2)
    assert esquina[0] == pytest.approx(0.0, abs=0.02)
    assert esquina[1] == pytest.approx(13.0, abs=0.02)


def test_contorno_corte_contiene_costura() -> None:
    """Todos los puntos de la linea de costura quedan dentro del corte.

    Excepcion: los puntos del borde al hilo quedan SOBRE el corte; se
    admiten si el vertice de corte mas cercano esta a menos de 2 mm.
    """
    m = MedidasCuerpo.desde_talle("M")
    params = ParametrosCorte()
    for draft in (draft_pollera, draft_pantalon, draft_remera):
        for piece in draft(m).pieces:
            poly = outline_corte(piece, params).points(n=8)
            for p in piece.outline.closed().points(n=8):
                if not _punto_en_poligono(p, poly):
                    dist = min(((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** 0.5 for q in poly)
                    assert dist < 0.2, f"{piece.key}: punto de costura fuera del corte"


def test_distancia_por_borde_en_prenda_real() -> None:
    """En el pantalon, cada sub-arista recta conserva su margen declarado."""
    m = MedidasCuerpo.desde_talle("M")
    params = ParametrosCorte()
    pat = draft_pantalon(m)
    esp = pat.piece("espalda")
    corte = outline_corte(esp, params)
    pts_corte = corte.points(n=4)
    segs = esp.outline.closed().segments
    margenes = margenes_pieza(esp, params)
    # Segmento 9: costado rodilla-bajo (recto, margen 1,5).
    s = segs[9]
    assert isinstance(s, Line)
    assert distancia_minima(pts_corte, s.a, s.b) == pytest.approx(1.5, abs=0.08)
    # Bajo de la pollera (dobladillo recto, margen 3): los vertices de
    # corte del propio segmento caen exactamente a 3 cm de la recta base.
    trasera = draft_pollera(m).piece("trasera")
    corte_p = outline_corte(trasera, params)
    s = trasera.outline.closed().segments[9]
    assert isinstance(s, Line)
    vertices = corte_p.points(n=1)  # un vertice por punto aplanado
    # Las pinzas no suman vertices al contorno de corte (se cose antes de cortar):
    # los vertices del bajo son los que caen en la altura de la recta base + 3.
    alto = max(s.a[1], s.b[1])
    x0, x1 = sorted((s.a[0], s.b[0]))
    base = [v for v in vertices if abs(v[1] - (alto + 3.0)) < 0.02 and x0 < v[0] < x1]
    assert len(base) > 4
    for p in base:
        d = distancia_minima([p], s.a, s.b)
        assert d == pytest.approx(3.0, abs=0.02)
    assert margenes[10] == 3.0
    assert margenes[7] == 1.5


def test_hilo_doblado_sin_margen() -> None:
    m = MedidasCuerpo.desde_talle("M")
    params = ParametrosCorte()
    esp = draft_remera(m).piece("espalda")
    corte = outline_corte(esp, params)
    # El centro al hilo (x = 0) no se mueve: el corte llega hasta x = 0 y
    # ningun punto del corte cae a la izquierda del centro.
    xs = [p[0] for p in corte.points(n=8)]
    assert min(xs) == pytest.approx(0.0, abs=1e-6)


def test_piques_cruzan_el_margen() -> None:
    m = MedidasCuerpo.desde_talle("M")
    params = ParametrosCorte()
    trasera = draft_pollera(m).piece("trasera")
    ticks = piques_corte(trasera, params)
    # Un pique dibujado por cada pique del molde: el de la cadera y los de empalme (D110).
    assert len(ticks) == len(trasera.notches) > 1
    afuera, adentro = ticks[0]  # el de la cadera, sobre el costado
    largo = ((afuera[0] - adentro[0]) ** 2 + (afuera[1] - adentro[1]) ** 2) ** 0.5
    # Cruza el margen del costado (1,5) con un poco de exceso a cada lado.
    assert largo == pytest.approx(1.5 + 0.05 + 0.2, abs=0.1)


def test_area_corte_mayor_que_costura() -> None:
    m = MedidasCuerpo.desde_talle("M")
    params = ParametrosCorte()

    def area(o: Outline) -> float:
        pts = o.points(n=16)
        a = 0.0
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            a += x0 * y1 - x1 * y0
        return abs(a) / 2.0

    for draft in (draft_pollera, draft_pantalon, draft_remera):
        for piece in draft(m).pieces:
            assert area(outline_corte(piece, params)) > area(piece.outline.closed())


# --- Margenes configurables de punta a punta: pedido -> parametros -> corte ---


def _ancho_corte(pieza: Piece, params: ParametrosCorte) -> float:
    pts = outline_corte(pieza, params).points()
    return max(p[0] for p in pts) - min(p[0] for p in pts)


def test_el_margen_de_costura_mueve_la_linea_de_corte() -> None:
    m = MedidasCuerpo.desde_talle("M")
    patron = draft_pollera(m, "M")
    fino = ParametrosCorte(margen_costura=1.0)
    ancho = ParametrosCorte(margen_costura=2.5)
    # Los dos costados de la pieza: 1,5 cm mas de margen a cada lado = 3 cm mas de ancho.
    assert _ancho_corte(patron.piece("trasera"), ancho) == pytest.approx(
        _ancho_corte(patron.piece("trasera"), fino) + 3.0, abs=0.05
    )


def test_el_margen_de_curva_se_puede_cambiar_por_pedido() -> None:
    from api.corte import CorteRequest, armar_corte

    base, params_base = armar_corte(CorteRequest(familia="remera", talle="M"))
    otra, params_otra = armar_corte(CorteRequest(familia="remera", talle="M", margen_curva=2.0))
    assert params_base.margen_curva == 1.0 and params_otra.margen_curva == 2.0
    # El escote y la sisa son bordes curvos: con 1 cm mas de margen el contorno de corte
    # se alarga. El ancho no cambia porque lo fijan el costado y el doblez.
    largo_base = outline_corte(base.piece("espalda"), params_base).length()
    largo_otra = outline_corte(otra.piece("espalda"), params_otra).length()
    assert largo_otra > largo_base + 0.5


def test_el_chat_entiende_los_margenes() -> None:
    from api.corte import ChatRequest, chat_turno

    out = chat_turno(
        ChatRequest(mensaje="una pollera recta con margen de costura de 2 y dobladillo de 4 cm")
    )
    assert out["listo"]
    pedido = out["pedido"]
    assert pedido["margen_costura"] == 2.0  # type: ignore[index]
    assert pedido["margen_dobladillo"] == 4.0  # type: ignore[index]
    assert "Márgenes" in out["mensaje"]  # type: ignore[operator]


def test_el_margen_no_se_confunde_con_una_medida() -> None:
    from engine.corte.interprete import interpretar

    b = interpretar("remera con sisa 20")
    assert b.medidas == {"sisa": 20.0}
    assert b.margen_costura is None and b.margen_curva is None and b.margen_dobladillo is None
    # Un margen fuera de rango se ignora en vez de romper el pedido.
    fuera = interpretar("pollera con margen de costura 9")
    assert fuera.margen_costura is None


def test_el_margen_cero_no_rompe_el_contorno_de_corte() -> None:
    """Un pedido con margen de costura 0 tiene que dar un molde valido (D117).

    Con margen 0 en los costados y margen de curva y dobladillo en los otros bordes,
    el offset dejaba un lazo de 0,07 cm en la axila, pegado al cierre del poligono. El
    control de auto-interseccion lo leia como un cruce y el pedido entero se caia con
    `linea_cruzada`. El lazo se mide por largo y se saca, sin perder el contorno.
    """
    from api.corte import CorteRequest, armar_corte
    from engine.corte.controles import autointersecciones

    patron, params = armar_corte(CorteRequest(familia="remera", talle="M", margen_costura=0.0))
    for pieza in patron.pieces:
        corte = outline_corte(pieza, params).points(n=16)[:-1]
        assert autointersecciones(corte) == 0, f"{pieza.key}: el contorno de corte se cruza"
        costura = pieza.outline.closed().points(n=16)
        assert len(corte) > 0.9 * len(costura), f"{pieza.key}: el contorno de corte se comio puntos"

    manga = patron.piece("manga")
    corte = outline_corte(manga, params).points(n=16)[:-1]
    costura = manga.outline.closed().points(n=16)

    def _dist(punto: tuple[float, float]) -> float:
        return min(
            distancia_minima([punto], costura[i], costura[(i + 1) % len(costura)])
            for i in range(len(costura))
        )

    assert max(_dist(p) for p in corte) == pytest.approx(3.0, abs=0.1)
