"""Ficha tecnica en PDF: las 9 paginas, a partir de lo que arma engine/ficha/datos.py.

El calculo vive en `engine/ficha`; aca solo se dibuja.

Nada se escribe a mano por prenda: la familia declara que se mide y como se dibuja
la vista; todo lo demas sale del motor de corte.
"""
from __future__ import annotations

import datetime
from io import BytesIO
from typing import Any

from reportlab.lib.colors import Color, white  # type: ignore[import-untyped]
from reportlab.lib.pagesizes import A4  # type: ignore[import-untyped]
from reportlab.pdfgen import canvas  # type: ignore[import-untyped]

from engine.ficha.datos import datos_desde_texto

W, H = A4
MARGEN = 1.4 * 28.35
GRIS = Color(0.36, 0.36, 0.36)
CLARO = Color(0.92, 0.92, 0.92)
ACENTO = Color(0.09, 0.09, 0.09)

# Registro de lo que se dibuja, para poder auditar el PDF despues de generarlo:
# cada celda de tabla y cada texto que no entra en su columna.
_PAGINA = [1]
CELDAS: list[tuple[int, float, float, float, float]] = []
DESBORDES: list[str] = []
CM = 28.3465
TALLES = ["XS", "S", "M", "L", "XL", "2XL", "3XL"]
PAGINAS = 9

# La ficha se imprime y se lee en la mesa del taller: los cuerpos de texto y de
# tabla suben respecto del diseno original (6,5 a 8,5 pt), que en papel y en el
# celular quedaba chico. Los titulos casi no cambian.
ESCALA_PUNTOS = {
    5.2: 7.2, 6.0: 7.4, 6.2: 7.6, 6.3: 7.6, 6.5: 8.2, 6.8: 8.4, 6.9: 8.4,
    7.0: 8.6, 7.4: 9.0, 7.5: 9.0, 7.6: 9.0, 8.0: 9.4, 8.5: 10.0, 9.0: 10.0,
    10.5: 11.5, 12.5: 13.5, 20.0: 24.0,
}


def fs(size: float) -> float:
    """Tamano de fuente en la ficha: mas grande que el original, misma jerarquia."""
    return ESCALA_PUNTOS.get(round(size, 1), round(size * 1.25, 2))
HOY = datetime.date.today().strftime("%d/%m/%Y")

FAMILIA_NOMBRE = {"vestido": "Vestido", "remera": "Remera", "pantalon": "Pantalón", "buzo": "Buzo", "short": "Short",
                  "pollera": "Pollera"}
NOMBRE_PIEZA = {
    "cuerpo_delantera": "Cuerpo delantero", "cuerpo_espalda": "Cuerpo espalda",
    "falda_delantera": "Falda delantera", "falda_trasera": "Falda trasera",
    "manga": "Manga", "cuello": "Tira de cuello (rib)", "delantera": "Delantera", "espalda": "Espalda",
    "cinturilla": "Cinturilla", "bolsillo": "Bolsillo", "puno": "Puño",
}
NOMBRE_CORTO = {"cuello": "Cuello", "cinturilla": "Cinturilla", "puno": "Puño", "manga": "Manga",
                "cuerpo_delantera": "Delantera", "cuerpo_espalda": "Espalda", "bolsillo": "Bolsillo"}
NOMBRE_ZONA = {
    "costado": "Costados", "hombro": "Hombros", "cintura": "Cintura", "centro": "Centro",
    "centro_doblado": "Centro al doblez", "copa": "Copa de manga", "sisa": "Sisa", "cuello": "Escote",
    "rib": "Tira de cuello", "dobladillo": "Dobladillos", "pinza": "Pinzas", "tiro": "Tiro",
    "entrepierna": "Entrepierna", "bragueta": "Bragueta", "lado_manga": "Bajo la manga", "costura": "Costuras",
}

# Vista: piezas que la forman (con su altura de arranque) y cotas a dibujar.
VISTAS = {
    "vestido": {
        "piezas": [("cuerpo_delantera", 0.0), ("falda_delantera", "largo_cuerpo")],
        "cotas": [("A", "v", 0, "total"), ("B", "v", 0, "largo_cuerpo"), ("C", "v", "largo_cuerpo", "total"),
                  ("D", "h", "sisa_y"), ("E", "h", "largo_cuerpo"), ("F", "h", "cadera"), ("G", "h", "total")],
    },
    "remera": {
        "piezas": [("delantera", 0.0)],
        "cotas": [("A", "v", 0, "total"), ("B", "h", "sisa_y"), ("C", "h", "total")],
    },
    "pantalon": {
        "piezas": [("delantera", 0.0)],
        "cotas": [("A", "v", 0, "total"), ("B", "v", 0, "tiro"), ("C", "h", 2.0), ("D", "h", "tiro"),
                  ("E", "h", "total")],
    },
    "pollera": {
        "piezas": [("delantera", 0.0)],
        "cotas": [("A", "v", 0, "total"), ("B", "h", 2.0), ("C", "h", "total")],
    },
    "short": {
        "piezas": [("delantera", 0.0)],
        "cotas": [("A", "v", 0, "total"), ("B", "v", "tiro"), ("C", "h", 2.0), ("D", "h", "tiro"),
                  ("E", "h", "total")],
    },
    "buzo": {
        "piezas": [("delantera", 0.0)],
        "cotas": [("A", "v", 0, "total"), ("B", "h", "sisa_y"), ("C", "h", "total")],
    },
}
CUERPO_FAMILIA = {
    "vestido": [("Busto", "busto"), ("Cintura", "cintura"), ("Cadera", "cadera"), ("Nuca a cintura", "nuca_a_cintura"),
                ("Tiro", "tiro"), ("Largo de brazo", "largo_manga"), ("Sisa", "sisa")],
    "remera": [("Busto", "busto"), ("Cintura", "cintura"), ("Cadera", "cadera"), ("Nuca a cintura", "nuca_a_cintura"),
               ("Hombro", "hombro"), ("Largo de brazo", "largo_manga"), ("Sisa", "sisa")],
    "pantalon": [("Cintura", "cintura"), ("Cadera", "cadera"), ("Tiro", "tiro"), ("Cintura al suelo", "cintura_al_suelo")],
    "pollera": [("Cintura", "cintura"), ("Cadera", "cadera"), ("Cintura a cadera", "cintura_a_cadera")],
    "short": [("Cintura", "cintura"), ("Cadera", "cadera"), ("Tiro", "tiro"), ("Cintura al suelo", "cintura_al_suelo")],
    "buzo": [("Busto", "busto"), ("Cintura", "cintura"), ("Cadera", "cadera"), ("Nuca a cintura", "nuca_a_cintura"),
             ("Hombro", "hombro"), ("Largo de brazo", "largo_manga"), ("Sisa", "sisa")],
}


TEXTO_FAMILIA = {
    "vestido": {
        "largos": "Los largos se toman desde el punto alto de hombro (HPS), salvo los que la tabla indica desde la cintura.",
        "piques": "hombro, sisa, cintura y bajo",
        "curva": ("10", "busto"),
    },
    "remera": {
        "largos": "Los largos se toman desde el punto alto de hombro (HPS), salvo los que la tabla indica desde la cintura.",
        "piques": "hombro, sisa, costado y bajo",
        "curva": ("10", "busto"),
    },
    "pantalon": {
        "largos": "Los largos se toman desde el borde superior de la cinturilla; el tiro se mide desde ese borde a la costura de tiro.",
        "piques": "cintura, tiro, entrepierna y bajo",
        "curva": ("8", "cadera"),
    },
    "pollera": {
        "largos": "Los largos se toman desde el borde superior de la cinturilla al bajo.",
        "piques": "cintura, costado y bajo",
        "curva": ("8", "cadera"),
    },
    "short": {
        "largos": "Los largos se toman desde el borde superior de la cinturilla; el tiro se mide desde ese borde a la costura de tiro.",
        "piques": "cintura, tiro, entrepierna y bajo",
        "curva": ("8", "cadera"),
    },
    "buzo": {
        "largos": "Los largos se toman desde el punto alto de hombro (HPS), salvo los que la tabla indica desde la cintura.",
        "piques": "hombro, sisa, costado y bajo",
        "curva": ("10", "busto"),
    },
}

TEXTO_DEFAULT = {
    "largos": "Los largos se toman desde el borde superior de la prenda, salvo los que la tabla indica desde la cintura.",
    "piques": "las costuras principales",
    "curva": (None, None),
}


def texto_familia(fam: str) -> dict[str, Any]:
    """Lo declarado para la familia; si es nueva, un texto neutro en vez de un error."""
    return TEXTO_FAMILIA.get(fam, TEXTO_DEFAULT)


COSTURA_UNE = {
    "hombro": "Hombro: delantera con espalda",
    "costado_cuerpo": "Costado del cuerpo: delantera con espalda",
    "cintura": "Cintura: cuerpo con falda",
    "costado_falda": "Costado de falda: delantera con trasera",
    "copa_sisa_espalda": "Copa de manga con sisa de espalda",
    "copa_sisa_delantera": "Copa de manga con sisa de delantera",
    "manga_tubo": "Tubo de manga, cerrado",
    "cuello_anillo": "Tira de cuello cerrada en anillo",
    "cuello_escote": "Tira de cuello al escote",
    "pinza_manga": "Pinza de manga",
    "centro_falda_trasera": "Centro de falda trasera, sobre sí mismo",
    "centro_falda_delantera": "Centro de falda delantera, sobre sí mismo",
    "entrepierna": "Entrepierna: delantera con espalda",
    "costado": "Costado: delantera con espalda",
    "tiro_delantero": "Tiro delantero, sobre sí mismo",
    "tiro_espalda": "Tiro de espalda, sobre sí mismo",
    "centro_espalda": "Centro de espalda, sobre sí mismo",
    "cintura_cinturilla": "Cinturilla a la cintura del pantalón",
}


CONTROL = {
    "Unión de hombros": "sin fruncido",
    "Costado": "sin fruncido; margen parejo",
    "Unión de cintura": "pinzas casadas; sin bolsas",
    "Manga en sisa": "piques casados",
    "Tubo de manga": "sin torsión; puño parejo",
    "Tira de cuello en anillo": "sin escalón en la unión",
    "Tira de cuello al escote": "sin ondas",
    "Pinza": "punta sin bolsa; planchada",
    "Centro": "sin desplazamiento",
    "Entrepierna": "sin fruncido; piques casados",
    "Tiro": "curva pareja; refuerzo en el cruce",
    "Bragueta": "cierre centrado; vista cubierta",
    "Dobladillo": "ancho constante; sin ondas",
    "Costura": "margen parejo",
    "Cintura con cinturilla": "sin arrugas",
}


def _costuras(n: int) -> str:
    """'1 costura' / '3 costuras'."""
    return f"{n} costura" if n == 1 else f"{n} costuras"


def _nombres(items: list[str], maximo: int = 4) -> str:
    """Lista corta en castellano: 'a, b, c y 3 más'."""
    nombres = [i.replace("_", " ") for i in items]
    if len(nombres) <= maximo:
        return ", ".join(nombres[:-1]) + f" y {nombres[-1]}" if len(nombres) > 1 else nombres[0]
    return ", ".join(nombres[:maximo]) + f" y {len(nombres) - maximo} más"


def n(v: float, dec: int = 1) -> str:
    return f"{v:.{dec}f}".replace(".", ",")


def nombre_prenda(d: dict[str, Any]) -> str:
    """Nombre de la prenda para mostrar: el de la familia, con acento, si el motor
    devuelve el nombre pelado ('pantalon')."""
    t = str(d["titulo"])
    if t.strip().lower() == d["familia"]:
        return FAMILIA_NOMBRE.get(d["familia"], t)
    return t


def titulo(c: canvas.Canvas, txt: str, y: float, size: float = 12.5) -> float:
    c.setFillColor(ACENTO)
    c.setFont("Helvetica-Bold", fs(size))
    c.drawString(MARGEN, y, txt)
    c.setStrokeColor(ACENTO)
    c.setLineWidth(0.8)
    c.line(MARGEN, y - 4, W - MARGEN, y - 4)
    return y - 18


def parrafo(
    c: canvas.Canvas,
    txt: str,
    y: float,
    size: float = 8.5,
    leading: float = 11.5,
    x: float | None = None,
    ancho: float | None = None,
    color: Color = GRIS,
    font: str = "Helvetica",
) -> float:
    x = MARGEN if x is None else x
    ancho = (W - 2 * MARGEN) if ancho is None else ancho
    size = fs(size)
    leading = max(leading, size * 1.32)
    c.setFillColor(color)
    c.setFont(font, size)
    linea = ""
    for p in txt.split():
        prueba = (linea + " " + p).strip()
        if c.stringWidth(prueba, font, size) > ancho:
            c.drawString(x, y, linea)
            y -= leading
            linea = p
        else:
            linea = prueba
    if linea:
        c.drawString(x, y, linea)
        y -= leading
    return y


def franja(x0: float, x1: float, ytop: float, ybot: float) -> None:
    """Registra un texto que ocupa el ancho entero de la tabla (una descripcion)."""
    CELDAS.append((_PAGINA[0], x0, x1, ytop, ybot))


ALTURA_MAYUS = 0.717   # alto de mayusculas y digitos, en em (Helvetica)
ALTURA_MINUS = 0.523   # alto de minuscula sin ascendente, en em
ALTURA_ASCENDENTE = 0.73  # ascendente de minuscula (b, d, l): pasa la mayuscula
ALTURA_ACENTO = 0.78      # letra acentuada (a con tilde)
ALTURA_ACENTO_MAYUS = 0.78  # mayuscula acentuada: el acento sube mas que la mayuscula
ALTURA_MAYUS_BOLD = 0.728  # la negrita de Helvetica es un pelo mas alta
DESCENSO = {"g": 0.21, "j": 0.21, "p": 0.21, "q": 0.21, "y": 0.21,
            ",": 0.14, ";": 0.14, "(": 0.20, ")": 0.20}


def tinta(t: str, size: float, negrita: bool = False) -> tuple[float, float]:
    """Alto y bajo de la tinta de un texto, medidos desde la linea base.

    No es la caja de la fuente: es lo que se ve. Sirve para centrar una fila por
    lo que ocupa el texto de verdad, sin que quede aire de mas arriba o de abajo.
    """
    if not t:
        return 0.0, 0.0
    tope = ALTURA_MAYUS_BOLD if negrita else ALTURA_MAYUS
    alto = ALTURA_MINUS
    for ch in t:
        if ch in "ÁÉÍÓÚÑ":
            alto = max(alto, ALTURA_ACENTO_MAYUS)
        elif ch in "áéíóúñ":
            alto = max(alto, ALTURA_ACENTO)
        elif ch in "bdfhkl":
            alto = max(alto, ALTURA_ASCENDENTE)
        elif ch.isupper() or ch.isdigit() or ch in "±#%&$@":
            alto = max(alto, tope)
    bajo = min([-DESCENSO[ch] for ch in t if ch in DESCENSO] or [0.0])
    return alto * size, bajo * size


def fila(
    c: canvas.Canvas,
    y: float,
    celdas: list[str],
    x0: float,
    anchos: list[int],
    size: float = 8,
    alto: float = 14,
    negrita: bool = False,
    fondo: Color | None = None,
    alinea: list[str] | None = None,
    wrap: tuple[int, ...] = (),
    pad_der: float = 4,
    extra_abajo: float = 0,
    banda_tope: float | None = None,
    achicar: tuple[int, ...] = (),
    centrar: bool | None = None,
) -> float:
    """Dibuja una fila de tabla y devuelve la y de la fila siguiente.

    `alto` es el paso de la fila (lo que el que llama resta despues); `extra_abajo`
    es el aire que se agrega debajo (por ejemplo la linea de descripcion). La franja
    de fondo cubre la fila entera, de borde a borde, para que las filas alternadas
    se toquen sin dejar sobrante ni cortar la descripcion.
    """
    alinea = alinea or ["l"] * len(celdas)
    size = fs(size)
    fuente = "Helvetica-Bold" if negrita else "Helvetica"
    lineas = {}
    nlin = 1
    for i in wrap:
        ancho_util = anchos[i] - 8
        palabras = str(celdas[i]).split()
        cur, ls = "", []
        for pal in palabras:
            t = (cur + " " + pal).strip()
            if not cur or c.stringWidth(t, fuente, size) <= ancho_util:
                cur = t
            else:
                ls.append(cur)
                cur = pal
        if cur:
            ls.append(cur)
        lineas[i] = ls or [""]
        nlin = max(nlin, len(ls))
    alto_total = alto * nlin
    paso = alto_total + extra_abajo
    # Borde de arriba de la fila. Por defecto, la altura de las mayusculas sobre la
    # linea base; el que necesita centrar el bloque de texto lo pasa explicito.
    tope = banda_tope if banda_tope is not None else y + size * 0.745
    if fondo is not None:
        c.setFillColor(fondo)
        c.rect(x0, tope - paso, sum(anchos), paso, stroke=0, fill=1)
    if centrar is None:
        # Todas las filas se centran; la unica excepcion es la que trae su propio
        # borde de arriba porque arma el bloque a mano.
        centrar = banda_tope is None
    if centrar:
        # Centrado vertical por tinta: se mide el alto real del texto que se dibuja
        # (no la caja de la fuente) y se deja el mismo aire arriba que abajo.
        ymin, ymax = 0.0, 0.0
        for i, celda in enumerate(celdas):
            textos = lineas.get(i, [str(celda)])
            for k, ln in enumerate(textos):
                alto_t, bajo_t = tinta(ln, size, negrita)
                dy = k * (size + 1.8)
                ymax = max(ymax, alto_t - dy)
                ymin = min(ymin, bajo_t - dy)
        y = (tope - paso) + (paso - (ymax - ymin)) / 2 - ymin
    c.setFillColor(ACENTO)
    c.setFont(fuente, size)
    # Ancho de la parte decimal (",0"): con esto la coma de todos los numeros de
    # una columna cae en la misma vertical, aunque el entero tenga 1, 2 o 3 cifras.
    ancho_dec = c.stringWidth(",0", fuente, size)
    x = x0

    def anota(ancho_celda: float, textos: list[str], alin: str, tam: float | None = None) -> None:
        """Registra la celda y avisa si algun texto no entra en su columna."""
        CELDAS.append((_PAGINA[0], x, x + ancho_celda, tope, tope - paso))
        margen_lado = pad_der + 2 if alin in ("r", "d") else 5
        disponible = ancho_celda - margen_lado
        for txt in textos:
            ancho_txt = c.stringWidth(txt, fuente, tam or size)
            if ancho_txt > disponible:
                DESBORDES.append(
                    f"pag {_PAGINA[0]}: '{txt}' mide {ancho_txt:.1f}pt y la columna deja {disponible:.1f}pt")

    for i, (celda, ancho) in enumerate(zip(celdas, anchos, strict=False)):
        t = str(celda)
        alin = alinea[i] if i < len(alinea) else "l"
        if alin == "d" and i not in lineas:
            ent, _, dec = t.rpartition(",")
            if ent:
                dec = "," + dec
            else:
                ent, dec = t, ""
            derecha = x + ancho - pad_der
            if dec:
                # numero con coma: la parte entera se corre para que la coma caiga siempre igual
                c.drawRightString(derecha - ancho_dec, y, ent)
                c.drawString(derecha - ancho_dec, y, dec)
            else:
                # texto sin coma (un encabezado): se alinea al borde derecho del numero
                c.drawRightString(derecha, y, ent)
            anota(ancho, [ent + dec], "d")
            x += ancho
            continue
        tam = size
        if i in achicar and i not in lineas:
            w0 = c.stringWidth(t, fuente, size)
            disponible = ancho - 5
            if w0 > disponible:
                tam = max(5.4, size * disponible / w0)
                c.setFont(fuente, tam)
        if i in lineas:
            for k, ln in enumerate(lineas[i]):
                yy = y - k * (size + 1.8)
                if alin == "r":
                    c.drawRightString(x + ancho - pad_der, yy, ln)
                elif alin == "c":
                    c.drawCentredString(x + ancho / 2, yy, ln)
                else:
                    c.drawString(x + 3, yy, ln)
            anota(ancho, lineas[i], alin)
        elif alin == "r":
            c.drawRightString(x + ancho - pad_der, y, t)
            anota(ancho, [t], alin, tam)
        elif alin == "c":
            c.drawCentredString(x + ancho / 2, y, t)
            anota(ancho, [t], alin, tam)
        else:
            c.drawString(x + 3, y, t)
            anota(ancho, [t], alin, tam)
        if tam != size:
            c.setFont(fuente, size)
        x += ancho
    c.setStrokeColor(Color(0.82, 0.82, 0.82))
    c.setLineWidth(0.4)
    c.line(x0, tope - paso, x0 + sum(anchos), tope - paso)
    return y - alto_total


def dim_h(
    c: canvas.Canvas,
    x1: float,
    x2: float,
    y: float,
    label: str,
    size: float = 6.2,
    arriba: bool = True,
    alinea: str = "centro",
) -> None:
    c.setStrokeColor(GRIS)
    c.setLineWidth(0.35)
    c.line(x1, y, x2, y)
    for x, s in ((x1, 1), (x2, -1)):
        c.line(x, y, x + 1.8 * s, y + 1.1)
        c.line(x, y, x + 1.8 * s, y - 1.1)
    c.setFillColor(ACENTO)
    size = fs(size)
    c.setFont("Helvetica", size)
    if alinea == "der":
        c.drawRightString(x2 - 1, y + (2.6 if arriba else -5.6), label)
    else:
        c.drawCentredString((x1 + x2) / 2, y + (2.6 if arriba else -5.6), label)


def dim_v(c: canvas.Canvas, x: float, y1: float, y2: float, label: str, size: float = 6.2) -> None:
    c.setStrokeColor(GRIS)
    c.setLineWidth(0.35)
    c.line(x, y1, x, y2)
    for y, s in ((y1, 1), (y2, -1)):
        c.line(x, y, x + 1.1, y + 1.8 * s)
        c.line(x, y, x - 1.1, y + 1.8 * s)
    c.saveState()
    c.translate(x - 2.6, (y1 + y2) / 2)
    c.rotate(90)
    c.setFillColor(ACENTO)
    size = fs(size)
    c.setFont("Helvetica", size)
    c.drawCentredString(0, 0, label)
    c.restoreState()


def globo(c: canvas.Canvas, x: float, y: float, letra: str, r: float = 6.0) -> None:
    c.setFillColor(white)
    c.setStrokeColor(ACENTO)
    c.setLineWidth(0.7)
    c.circle(x, y, r, stroke=1, fill=1)
    c.setFillColor(ACENTO)
    c.setFont("Helvetica-Bold", fs(6.0))
    c.drawCentredString(x, y - 2.0, letra)


def poligono(
    c: canvas.Canvas,
    pts: list[tuple[float, float]],
    x0: float,
    y0: float,
    esc: float,
    grosor: float = 0.9,
    color: Color = ACENTO,
    cerrado: bool = True,
) -> None:
    p = c.beginPath()
    for i, (x, y) in enumerate(pts):
        px, py = x0 + x * esc, y0 - y * esc
        if i == 0:
            p.moveTo(px, py)
        else:
            p.lineTo(px, py)
    if cerrado:
        p.close()
    c.setStrokeColor(color)
    c.setLineWidth(grosor)
    c.drawPath(p)


class Ficha:
    def __init__(self, d: dict[str, Any], layout_medidas: str = "B") -> None:
        self.d = d
        self.layout_medidas = layout_medidas
        self.fam = d["familia"]
        self.poms = d["poms"]
        self.valor = {p["cod"]: d["talles"][d["talle"]][p["cod"]] for p in self.poms}

    def marco(self, c, seccion, pag):
        _PAGINA[0] = pag
        c.setStrokeColor(Color(0.75, 0.75, 0.75))
        c.setLineWidth(0.5)
        c.line(MARGEN, H - MARGEN - 12, W - MARGEN, H - MARGEN - 12)
        c.setFont("Helvetica", fs(7.5))
        c.setFillColor(GRIS)
        c.drawString(MARGEN, H - MARGEN - 9,
                     f"{self.d.get('marca') or 'Marca a definir'}  ·  {self.d['estilo']}  ·  {FAMILIA_NOMBRE.get(self.fam, self.fam)}  ·  Rev 1")
        c.drawRightString(W - MARGEN, H - MARGEN - 9, seccion)
        c.line(MARGEN, MARGEN + 12, W - MARGEN, MARGEN + 12)
        c.drawString(MARGEN, MARGEN + 4, "Ficha técnica generada por el motor de moldes de style-studio. Las medidas salen del molde, no de una estimación.")
        c.drawRightString(W - MARGEN, MARGEN + 4, f"{pag} / {PAGINAS}")

    # ---------------------------------------------------------------- 1
    def portada(self, c: canvas.Canvas) -> None:
        d = self.d
        self.marco(c, "Portada y resumen", 1)
        y = H - MARGEN - 34
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(20))
        c.drawString(MARGEN, y, "FICHA TÉCNICA")
        c.setFont("Helvetica", fs(10.5))
        c.setFillColor(GRIS)
        tejido = "punto (jersey elástico)" if d["tejido"] == "punto" else "tejido plano (sarga, drill)"
        c.drawString(MARGEN, y - 16, f"{nombre_prenda(d)} · {tejido} · talle base {d['talle']}")
        y -= 38
        datos = [
            ("Marca", d.get("marca") or "A definir", "Estilo", d["estilo"]),
            ("Prenda", nombre_prenda(d), "Temporada", "Demo"),
            ("Talle base", d["talle"], "Curva de talles", "XS a 3XL (7 talles)"),
            ("Fecha", HOY, "Versión", "Rev 1"),
            ("Diseñada en", "chat de style-studio", "Molde", "motor de corte (verificado)"),
            ("Tejido", "140 cm de ancho", "Consumo", f"{n(d['plan']['largo']/100,2)} m (plan de corte)"),
        ]
        anchos = [62, 148, 96, 208]
        yt = y
        for k, f in enumerate(datos):
            fila(c, yt, list(f), MARGEN, anchos, size=8, alto=16, fondo=CLARO if k % 2 == 0 else None)
            yt -= 16
        y = yt - 24
        y = titulo(c, "Qué es esta ficha", y)
        y = parrafo(c, "El documento que el taller lee para producir: el plano acotado, la tabla de medidas por talle con su tolerancia, los "
                       "materiales y avíos, las operaciones de costura con su código ISO, los márgenes por zona, el plan de corte y las notas de "
                       "confección. El molde de corte va aparte, adjunto, para quien corta.", y)
        y -= 8
        y = titulo(c, "Lo que define esta prenda", y)
        lineas = []
        for p in self.poms[:6]:
            if p["cod"] in self.valor:
                lineas.append(f"{p['nombre']}: {n(self.valor[p['cod']])} cm.")
        lineas.append(f"{len(d['piezas'])} piezas, {len(d['costuras'])} costuras verificadas, {d['darts']} pinzas.")
        for linea in lineas:
            c.setFillColor(ACENTO)
            c.setFont("Helvetica", fs(8.5))
            c.drawString(MARGEN + 2, y, "·")
            y = parrafo(c, linea, y, x=MARGEN + 10, ancho=W - 2 * MARGEN - 10)
        y -= 8
        y = titulo(c, "Contenido", y)
        items = [
            ("1", "Portada y resumen", "datos del estilo y del molde"),
            ("2", "Vistas acotadas", "frente con las cotas A a la última"),
            ("3", "Despiece y márgenes", "piezas, corte, hilo y margen por zona"),
            ("4", "Plan de corte", "acomodo de las piezas y comprobación del consumo"),
            ("5", "Tabla de medidas", "punto de medida, método, tolerancia, 7 talles y escalado"),
            ("6", "Materiales y avíos", "BOM, ficha de tela y consumo"),
            ("7", "Operaciones de costura", "costura ISO 4916, puntada ISO 4915, máquina, SPI y control"),
            ("8", "Confección", "paso a paso y costuras declaradas"),
            ("9", "Control y pendientes", "etiquetas, muestreo, revisiones y lo que falta"),
        ]
        for num, tit, det in items:
            c.setFillColor(ACENTO)
            c.setFont("Helvetica-Bold", fs(8))
            c.drawString(MARGEN + 2, y, num)
            c.drawString(MARGEN + 16, y, tit)
            c.setFont("Helvetica", fs(8))
            c.setFillColor(GRIS)
            c.drawString(MARGEN + 165, y, det)
            y -= 12.5
        c.showPage()

    # ---------------------------------------------------------------- 2
    def vistas(self, c: canvas.Canvas) -> None:
        d = self.d
        self.marco(c, "Vistas y puntos de medida", 2)
        y = H - MARGEN - 34
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(12.5))
        c.drawString(MARGEN, y, f"Vista acotada (talle base {d['talle']})")
        y -= 13
        y = parrafo(c, "Vista plana del frente, armada con las piezas del molde espejadas sobre el centro. Las letras remiten a la tabla de puntos de "
                       "medida de la página 5: el dibujo ubica cada punto, los números están en la tabla. Contornos completos, prenda extendida y sin "
                       "estirar.", y)
        spec = VISTAS.get(self.fam)
        if spec is None:
            c.setFont("Helvetica", fs(9))
            c.drawString(MARGEN, y - 20, "Sin vista declarada para esta familia.")
            c.showPage()
            return
        piezas = {p["key"]: p for p in d["piezas"]}
        total = 0.0
        for key, off in spec["piezas"]:
            p = piezas[key]
            o = d["meta"].get(off, 0.0) if isinstance(off, str) else off
            total = max(total, p["bbox"][3] + o)
        halfw = max(max(a for a, _ in piezas[key]["costura"]) - min(a for a, _ in piezas[key]["costura"])
                    for key, off in spec["piezas"])
        esc = min(CM / 15.0, 380.0 / max(total, 1), 56.0 / max(halfw, 1.0))
        x0 = MARGEN + 120
        y0 = y - 6
        puntos = {}
        for key, off in spec["piezas"]:
            p = piezas[key]
            o = d["meta"].get(off, 0.0) if isinstance(off, str) else off
            minx = p["bbox"][0]
            pts = [(a - minx, b + o) for a, b in p["costura"]]
            poligono(c, pts, x0, y0, esc)
            poligono(c, [(-a, b) for a, b in pts], x0, y0, esc)
            for et in ("sisa", "cuello", "dobladillo", "cintura", "hombro"):
                if et in p.get("edges", []) and et not in puntos:
                    i = p["edges"].index(et)
                    puntos[et] = (pts[i][0], pts[i][1])
        c.setStrokeColor(Color(0.6, 0.6, 0.6))
        c.setLineWidth(0.4)
        c.setDash(2, 2)
        c.line(x0, y0, x0, y0 - total * esc)
        c.setDash()
        y_cintura = d["meta"].get("largo_cuerpo", 0.0)
        y_tiro = d["meta"].get("tiro", 0.0)
        ref = {"total": total, "largo_cuerpo": y_cintura, "cadera": y_cintura + 20.0 if y_cintura else total * 0.45,
               "tiro": y_tiro or total * 0.45, "sisa_y": puntos.get("sisa", (0, total * 0.25))[1]}
        ancho_max = halfw
        for cota in spec["cotas"]:
            cod, tipo = cota[0], cota[1]
            a = cota[2]
            b = cota[3] if len(cota) > 3 else None
            if cod not in self.valor:
                continue
            val = self.valor[cod]
            if tipo == "v":
                ya = ref.get(a) if isinstance(a, str) else a
                yb = ref.get(b) if isinstance(b, str) else b
                if ya is None or yb is None:
                    continue
                dim_v(c, max(MARGEN + 6, x0 - ancho_max * esc - 34), y0 - ya * esc, y0 - yb * esc, f"{cod}  {n(val)}")
            else:
                yy = ref.get(a) if isinstance(a, str) else a
                if yy is None:
                    continue
                dim_h(c, x0 - ancho_max * esc, x0 + ancho_max * esc, y0 - yy * esc - 8, f"{cod}  {n(val)}", alinea="der")
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(9))
        c.drawCentredString(x0, y0 - total * esc - 26, "FRENTE")
        c.setFont("Helvetica", fs(7))
        c.setFillColor(GRIS)
        c.drawCentredString(x0, y0 - total * esc - 36, f"escala 1:{round(CM/esc)}")

        # manga o cinturilla aparte
        otra = "manga" if "manga" in piezas else ("cinturilla" if "cinturilla" in piezas else None)
        if otra:
            p = piezas[otra]
            h_p = max(p["bbox"][3] - p["bbox"][1], 1)
            w_p = max(p["bbox"][2] - p["bbox"][0], 1)
            tope = min(452.0, y0 - total * esc - 40)
            alto_disp = max(tope - 236.0, 60.0)
            esc2 = min(CM / 8.0, 150.0 / w_p, alto_disp / h_p)
            ox = MARGEN + 46
            oy = tope
            pts = [(a - p["bbox"][0], b - p["bbox"][1]) for a, b in p["costura"]]
            poligono(c, pts, ox, oy, esc2)
            cx = ox + w_p * esc2 / 2
            c.setFillColor(ACENTO)
            c.setFont("Helvetica-Bold", fs(9))
            c.drawCentredString(cx, oy - h_p * esc2 - 13, NOMBRE_PIEZA.get(otra, otra).upper())
            c.setFont("Helvetica", fs(7))
            c.setFillColor(GRIS)
            c.drawCentredString(cx, oy - h_p * esc2 - 22,
                                ("1 pieza" if p["cut"] == 1 else f"{p['cut']} piezas")
                                + f" · {n(w_p)} x {n(h_p)} cm")
        # leyenda
        lx = max(W - MARGEN - (330 if len(self.poms) > 8 else 165), x0 + ancho_max * esc + 16)
        ly = y - 6
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(8.5))
        c.drawString(lx, ly, "Letras de la tabla de medidas")
        yy = ly - 14
        for k, p in enumerate(self.poms):
            col = k // 8
            y2 = yy - (k % 8) * 12
            c.setFont("Helvetica-Bold", fs(7.4))
            c.setFillColor(ACENTO)
            c.drawString(lx + col * 148, y2, p["cod"])
            c.setFont("Helvetica", fs(7.4))
            c.setFillColor(GRIS)
            c.drawString(lx + 14 + col * 148, y2, p["nombre"])
        yn = 200
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(8.5))
        c.drawString(MARGEN, yn, "Convenciones de medición")
        yn -= 14
        for txt in [
            "Prenda extendida sobre mesa plana, sin estirar, con cierres cerrados y 24 h de relajada.",
            "Los contornos se dan completos; en la prenda se miden borde a borde y se multiplican por 2 (por 4 en piezas al doblez).",
            texto_familia(self.fam)["largos"],
            "Regla rígida o cinta metálica, siempre la misma. Se anota con un decimal.",
        ]:
            c.setFont("Helvetica", fs(7.6))
            c.setFillColor(GRIS)
            c.drawString(MARGEN + 2, yn, "·")
            yn = parrafo(c, txt, yn, size=7.6, leading=10.5, x=MARGEN + 8, ancho=W - 2 * MARGEN - 8)
        c.showPage()

    # ---------------------------------------------------------------- 3
    def despiece(self, c: canvas.Canvas) -> None:
        d = self.d
        self.marco(c, "Despiece y márgenes", 3)
        y = H - MARGEN - 34
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(12.5))
        c.drawString(MARGEN, y, f"Despiece del molde (talle {d['talle']})")
        y -= 13
        y = parrafo(c, f"Piezas a escala 1:9, con la línea de corte (gris) y la de costura (negro). El molde imprimible va aparte: {d['paginas_a4']} "
                       "hojas A4 a escala real más una hoja de armado.", y)
        piezas = d["piezas"]
        col_x = [MARGEN + 8, MARGEN + 190, MARGEN + 372]
        col_w = 162.0
        row_h = 196.0
        row_top = [y - 26, y - 26 - row_h]
        for k, p in enumerate(piezas[:6]):
            col, row = k % 3, k // 3
            xs = [a for a, _ in p["costura"]]
            ys = [b for _, b in p["costura"]]
            w_cm, h_cm = max(xs) - min(xs), max(ys) - min(ys)
            esc = min(CM / 9.0, (col_w - 12) / max(w_cm, 1), (row_h - 46) / max(h_cm, 1))
            ox = col_x[col] - min(xs) * esc
            oy = row_top[row] - min(ys) * esc
            c.setFillColor(ACENTO)
            c.setFont("Helvetica-Bold", fs(8))
            c.drawString(col_x[col], row_top[row] + 26, NOMBRE_PIEZA.get(p["key"], p["key"]))
            c.setFont("Helvetica", fs(6.2))
            c.setFillColor(GRIS)
            corte_txt = "1 al doblez" if p["fold"] else ("1 pieza" if p["cut"] == 1 else f"{p['cut']} piezas")
            c.drawString(col_x[col], row_top[row] + 16,
                         f"{corte_txt} · {n(p['bbox'][2]-p['bbox'][0])} x {n(p['bbox'][3]-p['bbox'][1])} cm · m "
                         + "/".join(n(m) for m in p["margenes"]))
            poligono(c, p["costura"], ox, oy, esc, grosor=0.9)
            poligono(c, p["corte"], ox, oy, esc, grosor=0.55, color=Color(0.62, 0.62, 0.62))
            if p.get("grainline"):
                g1, g2 = p["grainline"]
                c.setStrokeColor(ACENTO)
                c.setLineWidth(0.6)
                c.line(ox + g1[0] * esc, oy - g1[1] * esc, ox + g2[0] * esc, oy - g2[1] * esc)
                c.line(ox + g2[0] * esc, oy - g2[1] * esc, ox + g2[0] * esc - 4, oy - g2[1] * esc - 5)
                c.line(ox + g2[0] * esc, oy - g2[1] * esc, ox + g2[0] * esc + 4, oy - g2[1] * esc - 5)
        # margenes por zona
        yn = row_top[1] - row_h - 12
        libre = yn - (MARGEN + 46)
        alto_fila = max(9.0, min(12.0, (libre - 27) / max(len(d["zonas"]), 1)))
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(9))
        c.drawString(MARGEN, yn, "Margen por zona (no hay un margen único)")
        yn -= 14
        anchos = [110, 55, 250, 55]
        fila(c, yn, ["Zona", "Margen", "Piezas donde aplica", "Tramos"], MARGEN, anchos, size=7, alto=13, negrita=True, fondo=CLARO,
             alinea=["l", "r", "l", "r"], pad_der=8)
        yn -= 13
        for k, z in enumerate(d["zonas"]):
            fila(c, yn, [NOMBRE_ZONA.get(z["zona"], z["zona"]), f"{n(z['margen'])} cm",
                         ", ".join(NOMBRE_PIEZA.get(p, p) for p in z["piezas"]), z["tramos"]],
                 MARGEN, anchos, size=6.8, alto=alto_fila, fondo=None if k % 2 else Color(0.965, 0.965, 0.965),
                 alinea=["l", "r", "l", "r"], pad_der=8, achicar=(2,))
            yn -= alto_fila
        c.setFont("Helvetica", fs(7))
        c.setFillColor(GRIS)
        c.drawString(MARGEN, yn - 4, f"Costura {n(d['margenes_param']['costura'])} · curva {n(d['margenes_param']['curva'])} · "
                                     f"dobladillo {n(d['margenes_param']['dobladillo'])} · doblez 0 (se corta con la tela doblada).")
        c.showPage()

    # ---------------------------------------------------------------- 4
    def plan(self, c: canvas.Canvas) -> None:
        d = self.d
        pl = d["plan"]
        self.marco(c, "Plan de corte", 4)
        y = H - MARGEN - 34
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(12.5))
        c.drawString(MARGEN, y, "Plan de corte y comprobación del consumo")
        y -= 13
        y = parrafo(c, "Acomodo propuesto de las piezas sobre tela abierta de 140 cm, sin rotarlas (todas al hilo), con 1 cm entre piezas. Las piezas al "
                       "doblez se muestran abiertas. Es un acomodo de verificación: el marcado definitivo lo hace el taller, y ese marcado manda.", y)
        piezas = {p["key"]: p for p in d["piezas"]}
        esc = min(CM / 16.0, 430.0 / pl["ancho"], (y - 10 - (MARGEN + 235)) / pl["largo"])
        ox, oy = MARGEN + 26, y - 10
        c.setStrokeColor(Color(0.7, 0.7, 0.7))
        c.setLineWidth(0.6)
        c.rect(ox, oy - pl["largo"] * esc, pl["ancho"] * esc, pl["largo"] * esc, stroke=1, fill=0)
        for b in pl["piezas"]:
            p = piezas[b["key"]]
            xs = [a for a, _ in p["corte"]]
            ys = [bb for _, bb in p["corte"]]
            minx, maxy = min(xs), max(ys)
            w, h = b["w"], b["h"]
            pts = [(b["x"] + (a - minx), b["y"] + (maxy - bb)) for a, bb in p["corte"]]
            poligono(c, pts, ox, oy, esc, grosor=0.6)
            if b["fold"]:
                poligono(c, [(2 * b["x"] + w - a, yy) for a, yy in pts], ox, oy, esc, grosor=0.6)
            c.setFillColor(GRIS)
            # La etiqueta tiene que entrar en la pieza: si es angosta (la tira de
            # cuello, el puno), se acorta el nombre y se achica la letra.
            etiqueta = NOMBRE_CORTO.get(b["key"], NOMBRE_PIEZA.get(b["key"], b["key"]))
            ancho_pieza = w * esc
            tam = fs(5.2)
            while tam > 4.0 and c.stringWidth(etiqueta, "Helvetica", tam) > ancho_pieza - 2:
                tam -= 0.3
            c.setFont("Helvetica", tam)
            c.drawCentredString(ox + (b["x"] + w / 2.0) * esc, oy - (b["y"] + h / 2.0) * esc - 2, etiqueta)
        dim_v(c, ox - 16, oy, oy - pl["largo"] * esc, f"{n(pl['largo'])} cm")
        dim_h(c, ox, ox + pl["ancho"] * esc, oy + 8, "140 cm de ancho")
        # números
        yn = MARGEN + 232
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(9))
        c.drawString(MARGEN, yn, "Comprobación del consumo")
        yn -= 14
        fila(c, yn, ["Concepto", "Valor"], MARGEN, [200, 110], size=7, alto=13, negrita=True, fondo=CLARO)
        yn -= 13
        filas = [
            ("Largo que ocupa este plan", f"{n(pl['largo'])} cm"),
            ("Estimación del motor", f"{n(d['tela_motor_cm'])} cm"),
            ("Diferencia", (
                f"{n(d['tela_motor_cm'] - pl['largo'])} cm a favor del plan"
                if pl["largo"] <= d["tela_motor_cm"]
                else f"{n(pl['largo'] - d['tela_motor_cm'])} cm más que el motor"
            )),
            ("Aprovechamiento de la tela", f"{n(pl['aprovechamiento'])} %"),
            ("Tela sobrante en el plan", f"{n(pl['sobrante'],0)} cm²"),
            ("Piezas colocadas", f"{len(pl['piezas'])}"),
        ]
        for k, (a, b) in enumerate(filas):
            fila(c, yn, [a, b], MARGEN, [200, 110], size=7, alto=12, fondo=None if k % 2 else Color(0.965, 0.965, 0.965),
                 alinea=["l", "r"], pad_der=8)
            yn -= 12
        yn -= 12
        c.setFont("Helvetica", fs(7.4))
        c.setFillColor(GRIS)
        aviso_plan = (
            "El plan no supera la estimación del motor: el consumo de la ficha queda cubierto con el número del motor."
            if pl["largo"] <= d["tela_motor_cm"]
            else "Este acomodo ocupa más tela que la estimación del motor: para cotizar, el consumo es el que dé el "
                 "marcado del taller sobre el rollo real, no el de esta página."
        )
        for txt in [
            aviso_plan,
            "El acomodo no considera el ancho real del rollo, el orillo ni los defectos de la tela: eso lo resuelve el taller.",
            "Si el taller entrega un marcado con menos consumo, ese número reemplaza al de esta página.",
        ]:
            c.drawString(MARGEN + 2, yn, "·")
            yn = parrafo(c, txt, yn, size=7.4, leading=9.6, x=MARGEN + 8, ancho=300)
        c.showPage()

    # ---------------------------------------------------------------- 5
    def _filas_medida(self, c, y, anchos, alineacion):
        """Los numeros de una fila de la tabla de medidas, ya calculados."""
        d = self.d
        out = []
        for p in self.poms:
            vals = [d["talles"][t][p["cod"]] for t in TALLES]
            esc = (vals[-1] - vals[0]) / (len(vals) - 1)
            out.append((p, [p["cod"], p["nombre"], p["tol"]] + [n(v) for v in vals] + ["", n(esc)]))
        return out

    def _medidas_en_la_fila(self, c, y, anchos, alineacion):
        """Version A: nombre y descripcion en la misma fila, bloque centrado.

        El bloque se centra en la fila y el interlineado va mas cerrado que el de
        un parrafo, para que se lea como una unidad y no como dos renglones.
        """
        paso = 27
        st, sd = fs(6.9), fs(6.3)
        lead = round(st * 1.05, 2)
        asc = st * 0.745
        bloque = asc + lead + sd * 0.21
        for k, (p, celdas) in enumerate(self._filas_medida(c, y, anchos, alineacion)):
            tope = y
            y_tit = tope - (paso - bloque) / 2 - asc
            fila(c, y_tit, celdas, MARGEN, anchos, size=6.9, alto=paso,
                 fondo=None if k % 2 else Color(0.965, 0.965, 0.965), alinea=alineacion, pad_der=6, banda_tope=tope)
            c.setFillColor(GRIS)
            c.setFont("Helvetica-Oblique", sd)
            c.drawString(MARGEN + 16, y_tit - lead, p["metodo"])
            franja(MARGEN + 12, MARGEN + sum(anchos) - 4, y_tit - lead + sd * 0.745, y_tit - lead - sd * 0.25)
            y = tope - paso
        return y - 6

    def _medidas_con_leyenda(self, c, y, anchos, alineacion):
        """Version B: una linea por punto de medida y las descripciones en leyenda."""
        paso = 16
        for k, (_p, celdas) in enumerate(self._filas_medida(c, y, anchos, alineacion)):
            fila(c, y, celdas, MARGEN, anchos, size=6.9, alto=paso,
                 fondo=None if k % 2 else Color(0.965, 0.965, 0.965), alinea=alineacion, pad_der=6)
            y -= paso
        y -= 12
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(8.5))
        c.drawString(MARGEN, y, "Cómo se mide cada punto")
        y -= 4
        c.setStrokeColor(ACENTO)
        c.setLineWidth(0.5)
        c.line(MARGEN, y, W - MARGEN, y)
        y -= 10
        for p, _ in self._filas_medida(c, y, anchos, alineacion):
            c.setFillColor(ACENTO)
            c.setFont("Helvetica-Bold", fs(7.2))
            c.drawString(MARGEN + 2, y, p["cod"] + ".")
            y = parrafo(c, p["metodo"], y, size=7.2, leading=9.4, x=MARGEN + 18, ancho=W - 2 * MARGEN - 18)
        return y

    def medidas(self, c: canvas.Canvas) -> None:
        d = self.d
        self.marco(c, "Tabla de medidas", 5)
        y = H - MARGEN - 34
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(12.5))
        c.drawString(MARGEN, y, "Puntos de medida por talle (cm)")
        y -= 13
        y = parrafo(c, "Medidas de la prenda terminada, no del cuerpo. La tolerancia es la propuesta de esta revisión y se acuerda con el taller antes de la "
                       "muestra. El escalado es la diferencia entre talles consecutivos, calculada sobre esta misma curva.", y)
        y -= 10
        anchos = [18, 140, 30] + [35] * 7 + [14] + [46]
        alineacion = ["c", "l", "d"] + ["d"] * 7 + ["c", "d"]
        fila(c, y, ["", "Punto de medida", "Tol.", *TALLES, "", "Escalado"], MARGEN, anchos, size=6.6, alto=18, negrita=True,
             fondo=CLARO, alinea=alineacion, pad_der=6)
        y -= 18
        if self.layout_medidas == "A":
            y = self._medidas_en_la_fila(c, y, anchos, alineacion)
        else:
            y = self._medidas_con_leyenda(c, y, anchos, alineacion)
        y -= 12
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(8.5))
        c.drawString(MARGEN, y, "Cómo leer la tabla")
        y -= 13
        for txt in [
            "Los contornos se miden completos; las piezas al doblez se abren para medir.",
            "El escalado sale de la curva de talles del motor. Si la marca usa otra curva, la tabla se regenera: no se corrige a mano.",
            "El largo de manga de los talles sale del largo de brazo de cada talle; el talle base coincide con el que se diseñó en el chat.",
            "Los puntos con objetivo declarado (los que el motor verifica contra el cuerpo) están calculados y verificados; el resto se mide sobre las piezas.",
        ]:
            c.setFont("Helvetica", fs(7.4))
            c.setFillColor(GRIS)
            c.drawString(MARGEN + 2, y, "·")
            y = parrafo(c, txt, y, size=7.4, leading=10, x=MARGEN + 8, ancho=W - 2 * MARGEN - 8)
        y -= 12
        y = titulo(c, "Medidas del cuerpo de la curva (referencia)", y)
        y = parrafo(c, "No se miden en la prenda: son las del cuerpo con el que el motor trazó cada talle, y explican el escalado de arriba.", y)
        y -= 6
        anchos3 = [120] + [33] * 7
        fila(c, y, ["Medida del cuerpo", *TALLES], MARGEN, anchos3, size=6.8, alto=14, negrita=True, fondo=CLARO,
             alinea=["l"] + ["d"] * 7, pad_der=8)
        y -= 14
        campos = CUERPO_FAMILIA.get(self.d["familia"], [])
        for k, (nombre, campo) in enumerate(campos):
            fila(c, y, [nombre] + [n(d["talles"][t]["_cuerpo"].get(campo, 0)) for t in TALLES], MARGEN, anchos3, size=6.8, alto=12,
                 fondo=None if k % 2 else Color(0.965, 0.965, 0.965), alinea=["l"] + ["d"] * 7, pad_der=8)
            y -= 12
        c.showPage()

    # ---------------------------------------------------------------- 6
    def materiales(self, c: canvas.Canvas) -> None:
        d = self.d
        self.marco(c, "Materiales y avíos", 6)
        y = H - MARGEN - 34
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(12.5))
        c.drawString(MARGEN, y, "Materiales y avíos (BOM)")
        y -= 13
        y = parrafo(c, "Lo que el molde fija (ancho y consumo de tela, avíos que pide el trazado) sale del motor. Lo que elige la marca (composición, color, "
                       "proveedor) queda marcado como pendiente: esta ficha no inventa especificaciones de tela ni de avíos.", y)
        y -= 8
        anchos = [16, 110, 258, 70, 60]
        fila(c, y, ["#", "Componente", "Especificación", "Consumo", "Estado"], MARGEN, anchos, size=7, alto=16, negrita=True, fondo=CLARO,
             alinea=["c", "l", "l", "r", "c"])
        y -= 16
        filas = []
        for m in d["materiales"]:
            bajo = m.lower()
            if "entretela" in bajo:
                nombre = "Entretela"
            elif "elástico" in bajo or "elastico" in bajo:
                nombre = "Elástico de cintura"
            elif "tela" in bajo and ("ancho" in bajo or "cm" in bajo):
                nombre = "Tela principal"
            elif "rib" in bajo or "cuello" in bajo:
                nombre = "Rib de cuello"
            elif "cierre" in bajo:
                nombre = "Cierre"
            elif "botón" in bajo or "boton" in bajo:
                nombre = "Botón y entretela"
            elif "hilo" in bajo:
                nombre = "Hilo de confección"
            else:
                nombre = m.split(",")[0][:30] or "Avío"
            filas.append((nombre, m, "a definir"))
        filas.append(("Etiqueta de marca", "Tejida o impresa, 3 x 3 cm aprox., en el cuello.", "la marca"))
        filas.append(("Etiqueta de composición", "Composición y cuidado, según normativa del país de venta.", "la marca"))
        for k, (nombre, esp, estado) in enumerate(filas):
            y = fila(c, y, [str(k + 1), nombre, esp, "—", estado], MARGEN, anchos, size=6.8, alto=13,
                     fondo=None if k % 2 else Color(0.965, 0.965, 0.965), alinea=["c", "l", "l", "r", "c"], wrap=(1, 2))
        y -= 18
        y = titulo(c, "Ficha de tela", y)
        y = parrafo(c, "Los campos vacíos los completa la marca con su proveedor. El molde exige un ancho útil de 140 cm y, en punto, elasticidad.", y)
        y -= 6
        anchos2 = [130, 190, 130]
        fila(c, y, ["Campo", "Valor", "Quién lo define"], MARGEN, anchos2, size=7, alto=15, negrita=True, fondo=CLARO)
        y -= 15
        tela = [
            ("Composición", "—", "marca / proveedor"),
            ("Gramaje (g/m²)", "—", "marca / proveedor"),
            ("Ancho útil", "140 cm", "motor (mínimo para el molde)"),
            ("Elasticidad en el ancho", "≥ 30 %" if d["tejido"] == "punto" else "no aplica (tejido plano)", "motor (requisito del molde)"),
            ("Encogimiento", "—", "proveedor (ensayo)"),
            ("Color / referencia", "—", "marca (Pantone TCX o muestra)"),
            ("Proveedor y código", "—", "marca"),
        ]
        for k, f in enumerate(tela):
            fila(c, y, list(f), MARGEN, anchos2, size=7, alto=13, fondo=None if k % 2 else Color(0.965, 0.965, 0.965))
            y -= 13
        y -= 16
        y = titulo(c, "Consumo y corte", y)
        for txt in [
            f"Consumo según el plan de corte de la página 4: {n(d['plan']['largo'])} cm de tela de 140 cm (el motor estimaba {n(d['tela_motor_cm'])} cm).",
            "Piezas a cortar: " + ", ".join(f"{NOMBRE_PIEZA.get(p['key'], p['key'])} " + ("al doblez" if p["fold"] else f"x{p['cut']}")
                                            for p in d["piezas"]) + ".",
            "El consumo se confirma con el marcado del taller: el motor no calcula marcado.",
        ]:
            c.setFillColor(GRIS)
            c.setFont("Helvetica", fs(7.5))
            c.drawString(MARGEN + 2, y, "·")
            y = parrafo(c, txt, y, size=7.5, leading=10, x=MARGEN + 8, ancho=W - 2 * MARGEN - 150)
        bx, by, bs = W - MARGEN - 104, 300, 88
        c.setStrokeColor(GRIS)
        c.setLineWidth(0.6)
        c.setDash(3, 3)
        c.rect(bx, by, bs, bs, stroke=1, fill=0)
        c.setDash()
        c.setFillColor(GRIS)
        c.setFont("Helvetica", fs(6.8))
        c.drawCentredString(bx + bs / 2, by + bs / 2 - 2, "muestra de color")
        c.drawCentredString(bx + bs / 2, by + bs / 2 - 11, "(pegar aquí)")
        c.showPage()

    # ---------------------------------------------------------------- 7
    def operaciones(self, c: canvas.Canvas) -> None:
        d = self.d
        self.marco(c, "Operaciones de costura", 7)
        y = H - MARGEN - 34
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(12.5))
        c.drawString(MARGEN, y, "Operaciones de costura (ISO 4916 / ISO 4915)")
        y -= 13
        y = parrafo(c, "Una línea por unión: la costura dice cómo se apoyan las telas (ISO 4916) y la puntada cómo se cruza el hilo (ISO 4915). Van juntas porque "
                       "una sin la otra deja la operación a interpretación. SPI es puntadas por pulgada.", y)
        y -= 8
        anchos = [50, 86, 42, 38, 86, 42, 42, 128]
        fila(c, y, ["Área", "Operación", "Costura", "Puntada", "Máquina", "SPI", "Margen", "Control"], MARGEN, anchos, size=6.6,
             alto=16, negrita=True, fondo=CLARO, alinea=["l", "l", "c", "c", "l", "r", "d", "l"], pad_der=6)
        y -= 16
        for k, op in enumerate(d["operaciones"]):
            area = NOMBRE_PIEZA.get(op["area"]) or NOMBRE_ZONA.get(op["area"]) or str(op["area"]).capitalize()
            y = fila(c, y, [area, op["operacion"], op["costura"], op["puntada"], op["maquina"],
                            op["spi"], n(op["margen"]), CONTROL.get(op["operacion"], "")], MARGEN, anchos, size=6.5, alto=15,
                     fondo=None if k % 2 else Color(0.965, 0.965, 0.965), alinea=["l", "l", "c", "c", "l", "r", "d", "l"], pad_der=6,
                     wrap=(0, 1, 4, 5, 7), extra_abajo=3)
            y -= 3
        y -= 14
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(8.5))
        c.drawString(MARGEN, y, "Qué significa cada columna")
        y -= 13
        for txt in [
            "Costura 1.01.01: dos capas superpuestas unidas cerca del borde (la costura más común, en plano y en punto).",
            "Puntada 514: remallado de 4 hilos, la puntada estándar para costuras de punto; estira con la tela. Puntada 301: recta de una aguja, para tejido plano y pinzas.",
            "Puntada 602: recubridora de 2 agujas, para dobladillos de punto: plano por dentro y por fuera.",
            "SPI según el manual de construcción de punto: 12 a 14 en remallado, 14 a 16 en recubridora, 10 a 12 en recta.",
            "Aguja: punta de bola 80/12 en punto (no corta la malla); 80/12 o 90/14 punta normal en tejido plano.",
            "Hilo: poliéster texturizado en los loops de remalladora y recubridora; el mismo color de la tela.",
        ]:
            c.setFont("Helvetica", fs(7.3))
            c.setFillColor(GRIS)
            c.drawString(MARGEN + 2, y, "·")
            y = parrafo(c, txt, y, size=7.3, leading=9.6, x=MARGEN + 8, ancho=W - 2 * MARGEN - 8)
        y -= 10
        c.setFont("Helvetica-Bold", fs(8))
        c.setFillColor(ACENTO)
        c.drawString(MARGEN, y, "De dónde salen los códigos")
        y -= 12
        y = parrafo(c, "ISO 4915 numera la puntada (301, 401, 504, 514, 602…) e ISO 4916 la costura (clase 1 superpuesta, clase 6 borde acabado). El formato de "
                       "línea y las densidades salen de tech packs publicados y de un manual de construcción de punto de fábrica: Smasher Studio (plantilla de tech "
                       "pack, columnas costura/puntada/SPI/margen), Techpackz (guía de costuras y puntadas) y el manual KNIT CONSTRUCTION STANDARDS (SPI por "
                       "puntada). Los valores de SPI y las agujas son propuesta: se confirman con el taller en la primera muestra.", y)
        if self.d.get("tejido") == "punto":
            y -= 4
            c.setFillColor(ACENTO)
            c.setFont("Helvetica-Bold", fs(7.6))
            c.drawString(MARGEN, y, "Prenda de punto:")
            c.setFont("Helvetica", fs(7.6))
            c.setFillColor(GRIS)
            y = parrafo(c, "el molde declara costura 1.01.01 (puntada 301) en hombros y costados. En jersey, el taller suele cerrar esas uniones con "
                           "remalladora 514 y cubrir el ruedo con 602; conviene definirlo con la muestra, porque cambia la máquina y el margen.", y,
                        size=7.6, leading=10, x=MARGEN + 78, ancho=W - 2 * MARGEN - 78)
        c.showPage()

    # ---------------------------------------------------------------- 8
    def confeccion(self, c: canvas.Canvas) -> None:
        d = self.d
        self.marco(c, "Confección", 8)
        y = H - MARGEN - 34
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(12.5))
        c.drawString(MARGEN, y, "Notas de confección")
        y -= 13
        y = parrafo(c, "Los pasos salen del molde (piezas, pinzas y bordes que tiene el patrón), no de una receta genérica. Las operaciones y sus códigos están en "
                       "la página 7.", y)
        y -= 8
        y = titulo(c, "Paso a paso", y)
        for k, paso in enumerate(d["pasos"], start=1):
            c.setFillColor(ACENTO)
            c.setFont("Helvetica-Bold", fs(7.8))
            c.drawString(MARGEN, y, f"{k}.")
            y = parrafo(c, paso, y, size=7.8, leading=10, x=MARGEN + 14, ancho=W - 2 * MARGEN - 14)
            y -= 3
        y -= 6
        y = titulo(c, "Costuras que el molde declara", y)
        anchos = [110, 250, 70]
        y = fila(c, y, ["Costura", "Une", "Embebido"], MARGEN, anchos, size=7, alto=14, negrita=True, fondo=CLARO)
        for k, cs in enumerate(d["costuras"]):
            une = COSTURA_UNE.get(cs["name"], cs["name"].replace("_", " ").capitalize())
            embebido = f"{n(cs['ease'])} cm" if cs["ease"] else "—"
            y = fila(c, y, [cs["name"].replace("_", " ").capitalize(), une, embebido], MARGEN, anchos, size=7,
                     alto=12, fondo=None if k % 2 else Color(0.965, 0.965, 0.965))
        y -= 10
        y = titulo(c, "Advertencias del molde", y)
        notas = list(d["notas"]) or ["Sin advertencias."]
        sin_pique = d.get("empalmes_sin_pique") or []
        if sin_pique:
            notas.append(
                f"El molde marca {d['notches']} piques y queda{'n' if len(sin_pique) > 1 else ''} "
                f"{_costuras(len(sin_pique))} sin pique de empalme: "
                f"{_nombres(sin_pique)}."
            )
        for txt in notas:
            c.setFillColor(GRIS)
            c.setFont("Helvetica", fs(7.5))
            c.drawString(MARGEN + 2, y, "·")
            y = parrafo(c, txt, y, size=7.5, leading=10, x=MARGEN + 8, ancho=W - 2 * MARGEN - 8)
        c.showPage()

    # ---------------------------------------------------------------- 9
    def control(self, c: canvas.Canvas) -> None:
        d = self.d
        self.marco(c, "Control, revisiones y pendientes", 9)
        y = H - MARGEN - 34
        c.setFillColor(ACENTO)
        c.setFont("Helvetica-Bold", fs(12.5))
        c.drawString(MARGEN, y, "Etiquetas, control y pendientes")
        y -= 20
        y = titulo(c, "Puntos críticos y muestreo", y)
        criticos = [p for p in self.poms if p["cod"] in ("A", "B", "C", "D", "E", "K")]
        for p in criticos[:4]:
            fila(c, y, [p["cod"], p["nombre"], p["tol"] + " cm"], MARGEN, [30, 200, 70], size=7.4, alto=12)
            y -= 12
        y -= 6
        for txt in [
            "Plan de muestreo propuesto: ISO 2859-1 / ANSI-ASQ Z1.4, nivel general II, AQL 2,5 para defectos mayores y 4,0 para menores. Críticos: cero.",
            "Defecto crítico: costura abierta, pieza cortada al revés, medida fuera de tolerancia en un punto crítico.",
            "Antes de producir: muestra de aprobación medida contra la tabla de la página 5 y aprobada por escrito.",
            "Etiquetas: marca en el cuello; composición y cuidado en el costado, a 10 cm del bajo. Arte y contenido los define la marca.",
            "Empaque: pendiente de definir por la marca. El molde no condiciona el empaque.",
        ]:
            c.setFillColor(GRIS)
            c.setFont("Helvetica", fs(7.5))
            c.drawString(MARGEN + 2, y, "·")
            y = parrafo(c, txt, y, size=7.5, leading=10, x=MARGEN + 8, ancho=W - 2 * MARGEN - 8)
        y -= 8
        y = titulo(c, "Registro de revisiones", y)
        anchos = [30, 62, 300, 62]
        y = fila(c, y, ["Rev", "Fecha", "Qué cambió", "Estado"], MARGEN, anchos, size=7, alto=14, negrita=True, fondo=CLARO)
        y = fila(c, y, ["1", HOY, "Primera versión, generada con el molde: medidas por talle, despiece, plan de corte, BOM, operaciones con código ISO y control por paso.",
                        "Vigente"], MARGEN, anchos, size=7, alto=20, wrap=(2,), alinea=["c", "c", "l", "c"])
        y -= 22
        y = titulo(c, "Pendientes antes de mandarla a un taller", y)
        sin_pique = d.get("empalmes_sin_pique") or []
        pend = []
        if sin_pique:
            verbo = "no tienen" if len(sin_pique) > 1 else "no tiene"
            esas = "esas costuras" if len(sin_pique) > 1 else "esa costura"
            pend.append(("Piques", f"{_costuras(len(sin_pique))} {verbo} pique de empalme en el molde: "
                                   f"{_nombres(sin_pique)}. Sin pique, quien cose casa {esas} a ojo. Es del motor."))
        pend += [
            ("Avíos y color", "Etiquetas, arte, empaque, composición, gramaje y color: los define la marca con su proveedor."),
            ("Tolerancias y SPI", "Los de esta ficha son propuesta; se acuerdan con el taller antes de la muestra."),
            ("Marcado", "El plan de corte es de verificación: el marcado del taller manda y define el consumo final."),
            ("Muestra", "Sin muestra física medida contra esta tabla no hay aprobación."),
        ]
        curva = d.get("curva") or {}
        paso_curva = curva.get("paso")
        if paso_curva is not None and not 4 <= paso_curva <= 6:
            pend.insert(1, ("Curva de talles", f"La curva del motor sube {n(paso_curva)} cm de {curva.get('contorno')} por talle; "
                                                "una curva comercial (EN 13402-3, ASTM) sube 4 a 6 cm. Hay que elegir."))
        for k, (t, d_) in enumerate(pend, start=1):
            c.setFillColor(ACENTO)
            c.setFont("Helvetica-Bold", fs(7.6))
            c.drawString(MARGEN, y, f"{k}.")
            c.drawString(MARGEN + 12, y, t)
            y -= 9.5
            y = parrafo(c, d_, y, size=7.4, leading=9.2, x=MARGEN + 12, ancho=W - 2 * MARGEN - 12)
            y -= 2
        y -= 10
        y = parrafo(c, "De dónde salen los números: del motor de corte de style-studio, el mismo que genera el molde. El motor traza las piezas a partir de las medidas "
                       "del talle, verifica que cada costura cierre contra su par y que los objetivos declarados se cumplan; si no cierra, no devuelve molde. Esta ficha "
                       "lee esas piezas: ningún número lo escribió un modelo de lenguaje.", y, size=7.2, leading=9)
        c.showPage()


def ficha_pdf(datos: dict[str, Any], layout_medidas: str = "B") -> bytes:
    """El PDF de la ficha, en memoria. No toca disco ni red.

    `layout_medidas`: "A" deja el nombre y la descripcion en la misma fila, con el
    bloque centrado; "B" deja una linea por punto y manda las descripciones a una
    leyenda con la letra de cada fila.
    """
    CELDAS.clear()
    DESBORDES.clear()
    _PAGINA[0] = 1
    f = Ficha(datos, layout_medidas)
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f"Ficha tecnica - {datos['titulo']} - {datos['estilo']}")
    c.setAuthor(datos.get("marca") or "style-studio")
    c.setSubject("Ficha tecnica de confeccion")
    for paso in (f.portada, f.vistas, f.despiece, f.plan, f.medidas, f.materiales, f.operaciones,
                 f.confeccion, f.control):
        paso(c)
    c.save()
    return buf.getvalue()


if __name__ == "__main__":
    import sys

    fam = sys.argv[1] if len(sys.argv) > 1 else "vestido"
    textos = {
        "vestido": "un vestido midi con manga larga y escote en V, talle M",
        "remera": "una remera de manga corta, talle M",
        "pantalon": "un pantalon recto, talle M",
        "pollera": "una pollera midi, talle M",
        "short": "un short, talle M",
        "buzo": "un buzo de frisa, talle M",
    }
    datos = datos_desde_texto(textos[fam], f"SS-{fam[:3].upper()}-M")
    pdf = ficha_pdf(datos)
    with open(f"/tmp/ficha-{fam}.pdf", "wb") as fh:
        fh.write(pdf)
    print(fam, len(pdf), "bytes")
