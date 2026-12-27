"""Datos de una ficha tecnica, para cualquier prenda que arme el motor de corte.

Todo sale del motor: piezas, margenes, medidas, costuras, materiales y pasos. La ficha
no vuelve a interpretar el pedido ni a trazar nada: recibe el patron ya verificado y lo
lee. Lo unico que se declara por familia es QUE se mide (los puntos de medida) y como se
nombra cada operacion; los valores los calcula el motor en cada talle.
"""
from __future__ import annotations

import itertools
import math
from typing import TYPE_CHECKING, Any

from engine.corte.armado import instrucciones, tela_estimada_cm
from engine.corte.geometry import seg_length, seg_points
from engine.corte.margenes import margen_borde, outline_corte
from engine.corte.medidas import MedidasCuerpo
from engine.corte.pdf import armar_plano
from engine.corte.svg import titulo_patron

if TYPE_CHECKING:
    from collections.abc import Sequence

    from api.corte import CorteRequest
    from engine.corte import CortePattern, ParametrosCorte
    from engine.corte.patron import Piece

TALLES = ["XS", "S", "M", "L", "XL", "2XL", "3XL"]
BASE = "M"
ANCHO_TELA = 140.0
GAP = 1.0
BORDE = 2.0


# ------------------------------------------------------------------ medidas
def _cruces(pieza: Piece, y: float) -> list[float]:
    xs = []
    for seg in pieza.outline.closed().segments:
        pts = seg_points(seg, 400)
        for a, b in itertools.pairwise(pts):
            if (a[1] - y) * (b[1] - y) <= 0 and abs(a[1] - b[1]) > 1e-9:
                t = (y - a[1]) / (b[1] - a[1])
                xs.append(a[0] + t * (b[0] - a[0]))
    return xs


def ancho_en(pieza: Piece, y: float) -> float:
    xs = _cruces(pieza, y)
    return max(xs) - min(xs) if xs else 0.0


def ancho_max(pieza: Piece) -> float:
    ys = [s.a[1] for s in pieza.outline.closed().segments]
    return max(ancho_en(pieza, min(ys) + (max(ys) - min(ys)) * i / 200.0) for i in range(201))


def alto(pieza: Piece) -> float:
    ys = [s.a[1] for s in pieza.outline.closed().segments]
    return max(ys) - min(ys)


def borde(pieza: Piece, tag: str) -> float:
    return sum(seg_length(s) for s, t in zip(pieza.outline.closed().segments, pieza.edges, strict=False) if t == tag)


class C:
    """Contexto de un talle: el patron y sus piezas."""

    def __init__(self, patron: CortePattern) -> None:
        self.p = patron
        self.meta = patron.meta

    def obj(self, nombre: str) -> float:
        return next(o.objetivo_cm for o in self.p.objetivos if o.name == nombre)

    def meta_(self, clave: str, factor: float = 1.0) -> float:
        return self.meta[clave] * factor

    def alto(self, pieza: str) -> float:
        return alto(self.p.piece(pieza))

    def ancho_max(self, pieza: str) -> float:
        return ancho_max(self.p.piece(pieza))

    def ancho_en(self, pieza: str, y: float) -> float:
        return ancho_en(self.p.piece(pieza), y)

    def borde(self, pieza: str, tag: str) -> float:
        return borde(self.p.piece(pieza), tag)

    def ancho_bajo(self, pieza: str) -> float:
        """Ancho de la pieza a medio centimetro del bajo (el eje y crece hacia abajo)."""
        p = self.p.piece(pieza)
        ys = [s.a[1] for s in p.outline.closed().segments]
        if not ys:
            return 0.0
        return ancho_en(p, max(ys) - 0.5)


# Puntos de medida por familia: (codigo, nombre, metodo, extractor, tolerancia)
POMS = {
    "vestido": [
        ("A", "Largo total", "Del punto alto de hombro (HPS) al bajo, por el centro del frente.",
         lambda c: c.meta_("largo_cuerpo") + c.meta_("largo_falda"), "±1,5"),
        ("B", "Largo cuerpo", "De HPS a la línea de cintura.", lambda c: c.meta_("largo_cuerpo"), "±1,0"),
        ("C", "Largo falda", "De la cintura al bajo.", lambda c: c.meta_("largo_falda"), "±1,5"),
        ("D", "Contorno de busto", "1 cm bajo la sisa: ancho de la pieza delantera al doblez x 4.",
         lambda c: 4 * c.ancho_max("cuerpo_delantera"), "±2,0"),
        ("E", "Contorno de cintura", "Borde de cintura cosido, sin estirar.", lambda c: c.obj("cintura"), "±1,0"),
        ("F", "Contorno de cadera", "A 20 cm bajo la cintura, borde a borde, por panel.",
         lambda c: 2 * (c.ancho_en("falda_trasera", 20.0) + c.ancho_en("falda_delantera", 20.0)), "±1,5"),
        ("G", "Contorno de bajo", "En el ruedo, borde a borde, por panel.",
         lambda c: 2 * (c.ancho_bajo("falda_trasera") + c.ancho_bajo("falda_delantera")), "±1,5"),
        ("H", "Largo de hombro", "Sobre la costura de hombro, de escote a punta.",
         lambda c: c.borde("cuerpo_delantera", "hombro"), "±0,5"),
        ("I", "Recorrido de sisa", "Sobre la curva, de hombro a sobaco.",
         lambda c: c.meta_("sisa_delantera"), "±0,5"),
        ("J", "Recorrido de escote", "Delantero más espalda, de hombro a hombro.", lambda c: c.meta_("escote"), "±0,5"),
        ("K", "Largo de manga", "De la punta de hombro al borde del puño.", lambda c: c.alto("manga"), "±1,0"),
        ("L", "Ancho de manga", "Perpendicular al eje, a 2,5 cm bajo la sisa, en plano.",
         lambda c: c.ancho_max("manga"), "±1,0"),
        ("M", "Boca de manga", "Borde a borde en el puño, en plano.",
         lambda c: c.ancho_en("manga", c.alto("manga") - 0.5), "±0,5"),
        ("N", "Tira de cuello", "Largo de la tira al hilo, sin costura.", lambda c: c.ancho_max("cuello"), "±0,5"),
    ],
    "remera": [
        ("A", "Largo total", "De HPS al bajo, por el centro del frente.", lambda c: c.alto("delantera"), "±1,5"),
        ("B", "Contorno de busto", "1 cm bajo la sisa: ancho de la pieza delantera al doblez x 4.",
         lambda c: c.obj("busto"), "±2,0"),
        ("C", "Contorno de bajo", "En el ruedo, ancho de la pieza delantera al doblez x 4.",
         lambda c: 4 * c.ancho_bajo("delantera"), "±1,5"),
        ("D", "Largo de hombro", "Sobre la costura de hombro, de escote a punta.",
         lambda c: c.borde("delantera", "hombro"), "±0,5"),
        ("E", "Recorrido de sisa", "Sobre la curva, de hombro a sobaco.", lambda c: c.meta_("sisa_delantera"), "±0,5"),
        ("F", "Recorrido de escote", "Delantero más espalda, de hombro a hombro.", lambda c: c.meta_("escote"), "±0,5"),
        ("G", "Largo de manga", "De la punta de hombro al borde de la manga.", lambda c: c.alto("manga"), "±1,0"),
        ("H", "Ancho de manga", "Perpendicular al eje, a 2,5 cm bajo la sisa, en plano.",
         lambda c: c.ancho_max("manga"), "±1,0"),
        ("I", "Boca de manga", "Borde a borde en el ruedo de la manga, en plano.",
         lambda c: c.ancho_en("manga", c.alto("manga") - 0.5), "±0,5"),
        ("J", "Tira de cuello", "Largo de la tira al hilo, sin costura.", lambda c: c.ancho_max("cuello"), "±0,5"),
    ],
    "pantalon": [
        ("A", "Largo total", "Del borde superior de la cinturilla al bajo, por el costado.",
         lambda c: c.alto("delantera"), "±1,5"),
        ("B", "Tiro", "De la cintura a la línea de tiro, por el centro del frente.", lambda c: c.meta_("tiro"), "±1,0"),
        ("C", "Contorno de cintura", "Borde de cintura cosido, sin estirar.", lambda c: c.obj("cintura"), "±1,0"),
        ("D", "Contorno de cadera", "A la altura de la cadera, borde a borde por panel.",
         lambda c: c.meta_("objetivo_cadera"), "±1,5"),
        ("E", "Boca de pierna", "Borde a borde en el bajo, en plano.", lambda c: c.meta_("boca"), "±0,5"),
        ("F", "Largo de cinturilla", "Largo de la tira cortada al hilo.", lambda c: c.ancho_max("cinturilla"), "±1,0"),
        ("G", "Alto de cinturilla", "Alto de la cinturilla terminada.", lambda c: c.alto("cinturilla"), "±0,3"),
        ("H", "Costado", "De la cintura al bajo, sobre la costura de costado.", lambda c: c.borde("delantera", "costado"), "±1,0"),
        ("I", "Entrepierna", "De la línea de tiro al bajo, sobre la costura de entrepierna.",
         lambda c: c.borde("delantera", "entrepierna"), "±1,0"),
        ("J", "Tiro delantero", "Sobre la curva de tiro del delantero.", lambda c: c.borde("delantera", "tiro"), "±0,5"),
    ],
}

POMS["pollera"] = [
    ("A", "Largo total", "Del borde superior de la cinturilla al bajo, por el costado.",
     lambda c: c.alto("delantera"), "±1,5"),
    ("B", "Contorno de cintura", "Borde de cintura cosido, sin estirar.", lambda c: c.obj("cintura"), "±1,0"),
    ("C", "Contorno de cadera", "A la altura de la cadera, borde a borde por panel.",
     lambda c: c.meta_("objetivo_cadera"), "±1,5"),
    ("D", "Contorno de bajo", "En el ruedo, borde a borde, delantera mas trasera.",
     lambda c: 2 * (c.ancho_bajo("delantera") + c.ancho_bajo("trasera")), "±1,5"),
    ("E", "Largo de cinturilla", "Largo de la tira cortada al hilo.", lambda c: c.ancho_max("cinturilla"), "±1,0"),
    ("F", "Alto de cinturilla", "Alto de la cinturilla terminada.", lambda c: c.alto("cinturilla"), "±0,3"),
    ("G", "Costado", "De la cintura al bajo, sobre la costura de costado.",
     lambda c: c.borde("delantera", "costado"), "±1,0"),
]
POMS["short"] = [
    ("A", "Largo total", "Del borde superior de la cinturilla al bajo, por el costado.",
     lambda c: c.alto("delantera"), "±1,0"),
    ("B", "Tiro", "De la cintura a la linea de tiro, por el centro del frente.", lambda c: c.meta_("tiro"), "±1,0"),
    ("C", "Contorno de cintura", "Borde de cintura cosido, sin estirar.", lambda c: c.obj("cintura"), "±1,0"),
    ("D", "Contorno de cadera", "A la altura de la cadera, borde a borde por panel.",
     lambda c: c.meta_("objetivo_cadera"), "±1,5"),
    ("E", "Boca de pierna", "Borde a borde en el bajo, en plano.", lambda c: c.meta_("boca"), "±0,5"),
    ("F", "Largo de cinturilla", "Largo de la tira cortada al hilo.", lambda c: c.ancho_max("cinturilla"), "±1,0"),
    ("G", "Alto de cinturilla", "Alto de la cinturilla terminada.", lambda c: c.alto("cinturilla"), "±0,3"),
    ("H", "Entrepierna", "De la linea de tiro al bajo, sobre la costura de entrepierna.",
     lambda c: c.borde("delantera", "entrepierna"), "±1,0"),
    ("I", "Tiro delantero", "Sobre la curva de tiro del delantero.", lambda c: c.borde("delantera", "tiro"), "±0,5"),
]
POMS["buzo"] = [
    ("A", "Largo total", "De HPS al bajo, por el centro del frente.", lambda c: c.alto("delantera"), "±1,5"),
    ("B", "Contorno de busto", "1 cm bajo la sisa: ancho de la pieza delantera al doblez x 4.",
     lambda c: c.obj("busto"), "±2,0"),
    ("C", "Contorno de bajo", "En el bajo del cuerpo, donde entra la cinturilla: ancho al doblez x 4.",
     lambda c: 4 * c.ancho_bajo("delantera"), "±1,5"),
    ("D", "Largo de hombro", "Sobre la costura de hombro, de escote a punta.",
     lambda c: c.borde("delantera", "hombro"), "±0,5"),
    ("E", "Recorrido de sisa", "Sobre la curva, de hombro a sobaco.", lambda c: c.meta_("sisa_delantera"), "±0,5"),
    ("F", "Recorrido de escote", "Delantero mas espalda, de hombro a hombro.", lambda c: c.meta_("escote"), "±0,5"),
    ("G", "Largo de manga", "De la punta de hombro al borde del puno.", lambda c: c.alto("manga"), "±1,0"),
    ("H", "Ancho de manga", "Perpendicular al eje, a 2,5 cm bajo la sisa, en plano.",
     lambda c: c.ancho_max("manga"), "±1,0"),
    ("I", "Boca de manga", "Borde a borde en el ruedo de la manga, en plano.",
     lambda c: c.ancho_en("manga", c.alto("manga") - 0.5), "±0,5"),
    ("J", "Largo de puno", "Largo de la tira del puno al hilo.", lambda c: c.ancho_max("puno"), "±0,5"),
    ("K", "Alto de puno", "Alto del puno terminado.", lambda c: c.alto("puno"), "±0,3"),
    ("L", "Tira de cuello", "Largo de la tira al hilo, sin costura.", lambda c: c.ancho_max("cuello"), "±0,5"),
]

# Cuando una familia todavia no tiene tabla declarada, la ficha lista lo que el motor
# verifica: los objetivos del patron. No inventa puntos de medida ni valores.
def _poms_del_motor(patron: CortePattern) -> list[tuple[str, str, str, Any, str]]:
    filas: list[tuple[str, str, str, Any, str]] = []
    for i, o in enumerate(patron.objetivos):
        nombre = o.name.replace("_", " ").capitalize()
        filas.append((
            chr(ord("A") + i),
            f"Contorno de {nombre}",
            "Objetivo que el motor verifica sobre la prenda terminada.",
            (lambda c, n=o.name: c.obj(n)),
            f"±{o.tolerancia_cm:.1f}".replace(".", ","),
        ))
    return filas


# Operaciones: por tipo de borde de la costura y por tejido.
OPERACIONES = {
    "hombro": ("Unión de hombros", "1.01.01", "514", "12 a 14"),
    "costado": ("Costado", "1.01.01", "514", "12 a 14"),
    "cintura": ("Unión de cintura", "1.01.01", "514", "12 a 14"),
    "copa": ("Manga en sisa", "1.01.01", "514", "12 a 14"),
    "lado_manga": ("Tubo de manga", "1.01.01", "514", "12 a 14"),
    "rib": ("Tira de cuello en anillo", "1.01.01", "514", "12 a 14"),
    "cuello": ("Tira de cuello al escote", "1.01.01", "514", "12 a 14"),
    "pinza": ("Pinza", "1.01.01", "301", "10 a 12"),
    "centro": ("Centro", "1.01.01", "514", "12 a 14"),
    "entrepierna": ("Entrepierna", "1.01.01", "301", "10 a 12"),
    "tiro": ("Tiro", "1.01.01", "301", "10 a 12"),
    "bragueta": ("Bragueta", "1.01.01", "301", "10 a 12"),
    "costura": ("Costura", "1.01.01", "514", "12 a 14"),
}
OPERACIONES_PLANO = {
    "entrepierna": ("Entrepierna", "1.01.01", "301", "10 a 12"),
    "tiro": ("Tiro", "1.01.01", "301", "10 a 12"),
    "costado": ("Costado", "1.01.01", "301", "10 a 12"),
    "centro": ("Centro de espalda", "1.01.01", "301", "10 a 12"),
    "cintura": ("Cintura con cinturilla", "1.01.01", "301", "10 a 12"),
    "bragueta": ("Bragueta", "1.01.01", "301", "10 a 12"),
    "costura": ("Costura", "1.01.01", "301", "10 a 12"),
}
MAQUINA = {"514": "Remalladora 4 hilos", "301": "Recta 1 aguja", "602": "Recubridora 2 agujas", "504": "Remalladora 3 hilos"}


def operaciones(
    patron: CortePattern, tejido: str, materiales: Sequence[str] = ()
) -> list[dict[str, Any]]:
    tabla = OPERACIONES if tejido == "punto" else OPERACIONES_PLANO
    filas = []
    vistos = set()
    for s in patron.seams:
        pa = patron.piece(s.lado_a[0][0])
        pb = patron.piece(s.lado_b[0][0])
        ta = pa.edges[s.lado_a[0][1][0]] if pa.edges else "costura"
        tb = pb.edges[s.lado_b[0][1][0]] if pb.edges else "costura"
        clave = ta if ta in tabla else (tb if tb in tabla else "costura")
        if clave in vistos:
            continue
        vistos.add(clave)
        nombre, costura_iso, puntada, spi = tabla[clave]
        margen = margen_borde(ta, _PARAMS[0])
        filas.append({
            "area": pa.key if ta == clave else pb.key,
            "operacion": nombre,
            "costura": costura_iso,
            "puntada": puntada,
            "maquina": MAQUINA.get(puntada, ""),
            "spi": spi,
            "margen": margen,
            "costuras_molde": s.name,
        })
    # dobladillos: por pieza que tenga borde de dobladillo
    for p in patron.pieces:
        if "dobladillo" in p.edges:
            filas.append({
                "area": p.key,
                "operacion": "Dobladillo",
                "costura": "6.02.01",
                "puntada": "602" if tejido == "punto" else "301",
                "maquina": MAQUINA["602" if tejido == "punto" else "301"],
                "spi": "14 a 16" if tejido == "punto" else "10 a 12",
                "margen": margen_borde("dobladillo", _PARAMS[0]),
                "costuras_molde": "",
            })
    # avios que pide el trazado: cierre y boton no son costuras del molde, pero el taller los necesita
    texto = " ".join(materiales).lower()
    if "cierre" in texto:
        filas.append({"area": "frente", "operacion": "Colocación de cierre", "costura": "a definir", "puntada": "301",
                      "maquina": MAQUINA["301"], "spi": "10 a 12", "margen": 1.5, "costuras_molde": ""})
    if "botón" in texto or "boton" in texto:
        filas.append({"area": "cintura", "operacion": "Ojal y botón", "costura": "a definir", "puntada": "304",
                      "maquina": "Ojaladora / recta", "spi": "según máquina", "margen": 0.0, "costuras_molde": ""})
    return filas


_PARAMS: list[Any] = [None]


# ------------------------------------------------------------------ plan de corte
def plan_desde_piezas(piezas: list[dict[str, Any]]) -> dict[str, Any]:
    """Acomodo anaquel con las mismas polilineas que dibuja la ficha (sin sobrepasar el bbox)."""
    cajas = []
    for p in piezas:
        xs = [a for a, _ in p["corte"]]
        ys = [b for _, b in p["corte"]]
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        n = 1 if p["fold"] else p["cut"]
        w_plano = w * 2 if p["fold"] else w
        for k in range(n):
            cajas.append({"key": p["key"], "w": round(w_plano, 2), "h": round(h, 2), "fold": p["fold"], "n": k + 1})
    cajas.sort(key=lambda b: (-b["h"], -b["w"]))
    x, y, alto_fila = BORDE, BORDE, 0.0
    colocadas = []
    for b in cajas:
        if x + b["w"] > ANCHO_TELA - BORDE:
            y += alto_fila + GAP
            x, alto_fila = BORDE, 0.0
        colocadas.append({**b, "x": round(x, 2), "y": round(y, 2)})
        x += b["w"] + GAP
        alto_fila = max(alto_fila, b["h"])
    largo = y + alto_fila + BORDE
    area = sum(b["w"] * b["h"] for b in cajas)
    return {"ancho": ANCHO_TELA, "largo": round(largo, 1), "piezas": colocadas,
            "aprovechamiento": round(100.0 * area / (ANCHO_TELA * largo), 1),
            "sobrante": round(ANCHO_TELA * largo - area, 0)}



def empalmes_sin_pique(patron: CortePattern, tol_cm: float = 0.6) -> list[str]:
    """Costuras que el molde no marca con pique en los dos lados.

    Se mide sobre el patron: un pique cubre una costura si cae sobre alguno de los
    tramos que esa costura une. Si el motor agrega los piques, la lista se vacia sola.
    """
    faltan: list[str] = []
    for seam in patron.seams:
        piezas = {k for lado in (seam.lado_a, seam.lado_b) for k, _ in lado}
        if len(piezas) == 1:
            # Costura de una pieza consigo misma (centro al espejo, anillo de una tira):
            # los dos lados son el mismo borde, el molde no marca pique y no hace falta.
            continue
        lados = [seam.lado_a] if seam.espejo else [seam.lado_a, seam.lado_b]
        if all(_lado_con_pique(patron, lado, tol_cm) for lado in lados):
            continue
        faltan.append(seam.name)
    return faltan


def _lado_con_pique(
    patron: CortePattern, lado: tuple[tuple[str, tuple[int, int]], ...], tol_cm: float
) -> bool:
    for key, (i, j) in lado:
        pieza = patron.piece(key)
        if not pieza.notches:
            continue
        segs = pieza.outline.closed().segments
        for idx in range(i, min(j + 1, len(segs))):
            # Un punto cada 2 mm: con menos, un pique que cae entre dos muestras
            # (no siempre esta justo en el medio del tramo) se lee como ausente.
            muestras = max(16, int(seg_length(segs[idx]) / 0.2))
            pts = seg_points(segs[idx], muestras)
            for nx, ny in pieza.notches:
                if any(math.hypot(nx - px, ny - py) <= tol_cm for px, py in pts):
                    return True
    return False


# ------------------------------------------------------------------ armado
def datos_ficha(
    patron: CortePattern,
    params: ParametrosCorte,
    pedido: CorteRequest,
    estilo: str = "",
    texto: str = "",
) -> dict[str, Any]:
    """Arma los datos de la ficha leyendo el patron que ya devolvio el motor."""
    from api.corte import armar_corte  # local: api.corte importa este modulo

    _PARAMS[0] = params
    fam = patron.familia
    poms_def = POMS.get(fam) or _poms_del_motor(patron)
    tejido = "punto" if fam in ("vestido", "remera", "buzo") else "plano"
    ins = instrucciones(patron, params)

    # medidas por talle
    talles = {}
    for talle in TALLES:
        m = MedidasCuerpo.desde_talle(talle)
        upd: dict[str, Any] = {"talle": talle}
        if fam in ("vestido", "remera", "buzo") and pedido.largo_manga:
            upd["largo_manga"] = m.largo_manga if pedido.largo_manga >= 40 else pedido.largo_manga
        p2, _ = armar_corte(pedido.model_copy(update=upd))
        c = C(p2)
        talles[talle] = {cod: round(fn(c), 2) for cod, _, _, fn, _ in poms_def}
        talles[talle]["_cuerpo"] = {k: round(v, 1) for k, v in m.__dict__.items() if isinstance(v, (int, float))}

    # piezas y margenes
    piezas: list[dict[str, Any]] = []
    zonas: dict[str, dict[str, Any]] = {}
    for p in patron.pieces:
        oc = p.outline.closed()
        pts = [s.a for s in oc.segments]
        corte = outline_corte(p, params)
        xs = [q[0] for q in pts]
        ys = [q[1] for q in pts]
        margenes = [margen_borde(t, params) for t in (p.edges or ("costura",) * len(oc.segments))]
        piezas.append({
            "key": p.key, "cut": p.cut, "fold": p.fold, "darts": len(p.darts), "notches": len(p.notches),
            "bbox": [round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)],
            "costura": [[round(a, 2), round(b, 2)] for s in oc.segments for a, b in seg_points(s, 12)],
            "corte": [[round(a, 2), round(b, 2)] for s in corte.segments for a, b in seg_points(s, 6)],
            "grainline": [[round(v, 2) for v in p.grainline[0]], [round(v, 2) for v in p.grainline[1]]] if p.grainline else None,
            "margenes": sorted(set(margenes)),
            "edges": list(p.edges or ()),
        })
        for t, mz in zip((p.edges or ("costura",) * len(oc.segments)), margenes, strict=False):
            z = zonas.setdefault(t, {"margen": mz, "piezas": set(), "tramos": 0})
            z["piezas"].add(p.key)
            z["tramos"] += 1
    zonas_lista = [{"zona": k, "margen": v["margen"], "piezas": sorted(v["piezas"]), "tramos": v["tramos"]}
             for k, v in sorted(zonas.items(), key=lambda kv: (-kv[1]["margen"], kv[0]))]

    plano = armar_plano(patron, params)
    _titulo = titulo_patron(patron, "es")
    _titulo = _titulo[:1].upper() + _titulo[1:]
    out = {
        "texto": texto, "estilo": estilo, "familia": fam, "tejido": tejido,
        "titulo": _titulo, "talle": patron.talle, "nombre_talle": patron.nombre_talle,
        "diseno": {k: v for k, v in pedido.model_dump(exclude_none=True).items() if k not in ("medidas", "avisos")},
        "piezas": piezas, "zonas": zonas_lista,
        "poms": [{"cod": c, "nombre": n_, "metodo": m_, "tol": t_} for c, n_, m_, _, t_ in poms_def],
        "talles": talles,
        "objetivos": [{"name": o.name, "cm": round(o.objetivo_cm, 2), "tol": o.tolerancia_cm} for o in patron.objetivos],
        "meta": {k: round(v, 2) for k, v in patron.meta.items()},
        "costuras": [{"name": s.name, "ease": round(s.ease_cm, 2)} for s in patron.seams],
        "operaciones": operaciones(patron, tejido, ins.materiales),
        "materiales": list(ins.materiales), "pasos": list(ins.pasos), "notas": list(ins.notas),
        "tela_motor_cm": ins.tela_cm, "tela_estimada": round(tela_estimada_cm(patron, params), 1),
        "plan": plan_desde_piezas(piezas),
        "paginas_a4": plano.paginas, "plotter": [round(plano.canvas_w, 1), round(plano.canvas_h, 1)],
        "warnings": list(patron.warnings),
        "notches": sum(len(p.notches) for p in patron.pieces),
        "darts": sum(len(p.darts) for p in patron.pieces),
        "curva": _curva(talles, fam, poms_def),
        "empalmes_sin_pique": empalmes_sin_pique(patron),
        "margenes_param": {"costura": params.margen_costura, "curva": params.margen_curva, "dobladillo": params.margen_dobladillo},
    }
    return out


CONTORNO_CURVA = {
    "vestido": "Contorno de busto", "remera": "Contorno de busto", "buzo": "Contorno de busto",
    "pantalon": "Contorno de cadera", "short": "Contorno de cadera", "pollera": "Contorno de cadera",
}


def _curva(
    talles: dict[str, dict[str, float]], fam: str, poms_def: Sequence[tuple[str, str, str, Any, str]]
) -> dict[str, Any]:
    """Cuanto sube el contorno principal por talle, medido sobre la propia tabla."""
    nombre = CONTORNO_CURVA.get(fam)
    if not nombre:
        return {"contorno": None, "paso": None}
    cod = next((c for c, n_, _, _, _ in poms_def if n_ == nombre), None)
    if cod is None or "XS" not in talles or "3XL" not in talles:
        return {"contorno": nombre, "paso": None}
    paso = (talles["3XL"][cod] - talles["XS"][cod]) / (len(TALLES) - 1)
    return {"contorno": nombre.replace("Contorno de ", ""), "paso": round(paso, 1)}


def datos_desde_texto(texto: str, estilo: str = "") -> dict[str, Any]:
    """Atajo para pruebas y para la CLI: interpreta el pedido y arma la ficha."""
    from api.corte import armar_corte, pedido_desde_diseno
    from engine.corte.diseno import disenar
    from engine.corte.interprete import interpretar

    pedido = pedido_desde_diseno(disenar(interpretar(texto)))
    patron, params = armar_corte(pedido)
    return datos_ficha(patron, params, pedido, estilo, texto)


if __name__ == "__main__":
    import json
    import sys

    familia = sys.argv[1] if len(sys.argv) > 1 else "vestido"
    textos = {
        "vestido": "un vestido midi con manga larga y escote en V, talle M",
        "remera": "una remera de manga corta, talle M",
        "pantalon": "un pantalon recto, talle M",
        "pollera": "una pollera midi, talle M",
        "short": "un short, talle M",
        "buzo": "un buzo de frisa, talle M",
    }
    datos = datos_desde_texto(textos[familia], f"SS-{familia[:3].upper()}-M")
    print(json.dumps({k: datos[k] for k in ("familia", "curva", "tela_motor_cm")}, ensure_ascii=False))
    print("poms", [(p["cod"], p["nombre"]) for p in datos["poms"]])
    print("plan", datos["plan"]["largo"], "| piezas", len(datos["piezas"]), "| ops", len(datos["operaciones"]))
