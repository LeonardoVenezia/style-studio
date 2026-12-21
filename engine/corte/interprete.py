"""Interprete de pedidos en castellano (reglas, sin IA ni costo).

Convierte el texto de la persona en un `Brief` de vocabulario cerrado. Es el
modo base del chat y lo que reemplaza un modelo de lenguaje si no hay uno
configurado. Un modelo hace el mismo trabajo (texto -> `Brief`) y pasa por la
misma herramienta `disenar`; ninguno inventa centimetros.
"""

from __future__ import annotations

import re
import unicodedata

from engine.corte.diseno import (
    AJUSTES,
    ALTERNATIVAS,
    LARGOS,
    LARGOS_ORDEN,
    Brief,
)
from engine.sizes import BODY_SIZES

_PRENDAS = {
    # El short va primero: "pantalon corto" tiene que caer en el short y no en el pantalon.
    "short": ("short", "shorts", "bermuda", "bermudas", "pantalon corto", "pantalones cortos"),
    "pollera": ("pollera", "falda"),
    # "jean" va aparte: es tela y prenda a la vez (ver _TELAS_QUE_SON_PRENDA).
    "pantalon": ("pantalon", "pantalones", "vaquero", "vaqueros"),
    "remera": ("remera", "camiseta", "playera", "t-shirt", "tshirt"),
    "buzo": ("buzo", "sweater", "sudadera", "hoodie", "frisa"),
    "vestido": ("vestido", "vestidito"),
}
# palabra clave -> clave de ALTERNATIVAS
_NO_SOPORTADO = {
    "campera": "campera",
    "abrigo": "campera",
    "tapado": "campera",
    "camisa": "camisa",
    "blusa": "camisa",
    "musculosa": "musculosa",
    "sin mangas": "musculosa",
    "sin manga": "musculosa",
    "volado": "volado",
    "volados": "volado",

    "floreada": "estampa",
    "floreado": "estampa",
    "estampada": "estampa",
    "estampado": "estampa",
    "flores": "estampa",
    "lunares": "estampa",
    "rayada": "estampa",

    "campana": "campana",
    "tiro alto": "cintura alta",
    "cintura alta": "cintura alta",

    # Pedidos de bolsillo que no son el de parche ni el de vivo.
    "cargo": "bolsillo cargo",
    "plastron": "bolsillo cargo",
    "con solapa": "bolsillo cargo",
    "con fuelle": "bolsillo cargo",

    # Cosas que el molde no hace y antes se aceptaban sin decir nada.
    "forro": "forro",
    "forrada": "forro",
    "forrado": "forro",
    "abertura": "abertura",
    "raja": "abertura",
    "cierre al costado": "cierre al costado",
    "cierre en el costado": "cierre al costado",
    "cierre lateral": "cierre al costado",

    # Segunda tanda de la auditoria (20-dic).
    "cinturilla ancha": "cinturilla ancha",
    "cintura ancha": "cinturilla ancha",
    "pretina ancha": "cinturilla ancha",
    "tiros altos": "cintura alta",
    "tiras": "tiras",
    "sin cinturilla": "sin cinturilla",
    "sin pretina": "sin cinturilla",
    "dobladillo ancho": "dobladillo ancho",
    "dobladillo amplio": "dobladillo ancho",
    "cierre invisible": "cierre invisible",
    "cordon": "cordon",
    "cordón": "cordon",
    "trabilla": "trabilla",
    "trabillas": "trabilla",
    "pasadores": "trabilla",
    "pliegues": "pliegues",
    "con tabla": "pliegues",
    "con tablas": "pliegues",
    "fruncido": "fruncido",
    "bolsillo interior": "bolsillo interior",
    "bolsillo en la costura": "bolsillo interior",
    "bolsillo de costura": "bolsillo interior",
    "bolsillo de ojal": "bolsillo interior",

    # Tercera tanda (20-dic).
    "capucha": "capucha",
    "canguro": "canguro",
    "cintura baja": "cintura baja",
    "cuello alto": "cuello alto",
    "canesu": "canesu",
    "con vista": "vista",
    "doble tela": "doble tela",
    "deshilachado": "deshilachado",
    "deshilachada": "deshilachado",
    "plisada": "pliegues",
    "plisado": "pliegues",
    "jogger": "jogger",
    "jean": "jean",
    "ribete": "ribete",
    # `plano()` saca los acentos: las claves van sin ellos.
    "punos": "puños",
    "puno": "puños",
    "ranglan": "ranglan",
    "raglan": "ranglan",

    # Cuarta tanda (21-dic): pedidos que se aceptaban en silencio.
    "puntilla": "puntilla",
    "puntillas": "puntilla",
    "encaje": "puntilla",
    "encajes": "puntilla",
    "tabla": "pliegues",
    "tiro bajo": "cintura baja",
    "tiros bajos": "cintura baja",
    "rodillera": "rodillera",
    "rodilleras": "rodillera",
    "cinturon": "cinturon",
    "lazo": "lazo",
    "lazada": "lazo",
    "velcro": "velcro",
    "bolsillo de reloj": "bolsillo cargo",
    "botones": "botones",
    "reversible": "reversible",
    "de doble faz": "reversible",
}
# El resto de lo no soportado no tiene prenda cercana segura.
# La prenda que se ofrece cuando la pedida no se hace. La campera va al buzo y no a
# la remera: manga larga, cuerpo cerrado, cinturilla abajo.
_PRENDA_CERCANA = {
    "camisa": "remera",
    "campera": "buzo",
    "musculosa": "remera",
}
# Que se elige cuando la prenda pedida cae a la remera: (ajuste, manga).
_DEFECTO_CERCANA = {
    "camisa": ("suelto", "corta"),
    "campera": ("muy_suelto", "larga"),
    "musculosa": (None, "corta"),
}
# El buzo no tiene ajuste de calce ni manga corta: se deja como el de la fuente.
# Prendas que el motor no hace. Se nombran antes de volver a preguntar cual, para
# que el pedido no quede sin respuesta. Las claves van como las deja `plano()`.
_PRENDAS_QUE_NO = {
    "chaleco": "el chaleco",
    "mono": "el mono",
    "jardinera": "la jardinera",
    "pijama": "el pijama",
    "capa": "la capa",
    "body": "el body",
    "polera": "la polera",
    "conjunto": "el conjunto",
    "bombacha": "la bombacha",
    "corpino": "el corpiño",
    "malla": "la malla",
    "enterito": "el enterito",
    "saco": "el saco",
    "blazer": "el blazer",
    "kimono": "el kimono",
    "tunica": "la túnica",
}

# Palabras que son tela y prenda a la vez. Solo eligen prenda si el pedido no nombra
# otra: "un jean" es un pantalon, pero "una campera de jean" es una campera de jean.
_TELAS_QUE_SON_PRENDA = {"jean": "pantalon", "jeans": "pantalon"}
_NOMBRE_PRENDA = {
    "pollera": "pollera",
    "pantalon": "pantalón",
    "short": "short",
    "remera": "remera",
    "buzo": "buzo",
    "vestido": "vestido",
}

_DELEGA = (
    "improvisa",
    "improvisame",
    "elegi vos",
    "elegime",
    "lo que quieras",
    "lo que quiera",
    "lo que te parezca",
    "como quieras",
    "sorprendeme",
    "cualquiera",
    "cualquier cosa",
    "a tu criterio",
    "me da igual",
    "me da lo mismo",
    "lo que sea",
)
_FRESCO = ("playa", "verano", "fresco", "fresca", "fresquito", "fresquita", "calor", "calurosa")


_MEDIDAS = {
    "cintura": "cintura",
    "cadera": "cadera",
    "busto": "busto",
    "pecho": "busto",
    "hombro": "hombro",
    "cuello": "cuello",
    "tiro": "tiro",
    "sisa": "sisa",
}
_NUM = r"(\d{1,3}(?:[.,]\d{1,2})?)"


def plano(texto: str) -> str:
    folded = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in folded if unicodedata.category(c) != "Mn")


def _num(s: str) -> float:
    return float(s.replace(",", "."))


def _cm(valor: float) -> str:
    """Numero en cm como se escribe aca: con coma, sin ceros de mas."""
    return f"{valor:g}".replace(".", ",")


def _tiene(low: str, *palabras: str) -> bool:
    return any(re.search(rf"\b{re.escape(p)}", low) for p in palabras)


_MARGENES = (
    ("margen_dobladillo", ("dobladillo", "dobladillos", "ruedo", "basta"), 10.0),
    ("margen_curva", ("curva", "curvas"), 5.0),
    ("margen_costura", ("costura", "costuras"), 5.0),
)
_CM = r"(\d+(?:[.,]\d+)?)"

# ASUNCION: despeje del piso para un pantalon "al tobillo". El largo de la fuente
# (cintura al piso, 104 cm) termina en el piso; un pantalon comun queda 4 cm mas
# corto. No sale de la fuente, se documenta en docs/fuentes.md.
TOBILLO_DESPECE_CM = 4.0

# ASUNCION: cuanto mueve "mas corta" / "mas larga" cuando el largo esta escrito en cm.
# Las etiquetas de catalogo se llevan 8 a 10 cm entre si; 5 cm es un paso que se nota
# sin comerse el numero pedido.
PASO_LARGO_CM = 5.0


def _margenes(low: str) -> dict[str, float]:
    """Margenes de corte pedidos en cm: "margen de costura de 2", "2 cm de dobladillo".

    Solo toca los margenes, no las medidas: "sisa 20" sigue siendo una medida.
    El numero puede ir antes o despues de la palabra, y sin "de" en el medio.
    """
    salida: dict[str, float] = {}
    for clave, palabras, tope in _MARGENES:
        for palabra in palabras:
            patrones = (
                rf"margen(?:es)? (?:de |en )?(?:la |las )?{palabra}(?: de)? {_CM}",
                rf"{palabra}(?: de)? {_CM} ?cm",
                rf"{_CM} ?cm (?:de )?margen(?:es)? (?:de |en )?(?:la |las )?{palabra}",
                rf"{_CM} ?cm (?:de )?{palabra}",
            )
            for patron in patrones:
                m = re.search(patron, low)
                if m:
                    valor = _num(m.group(1))
                    if 0.0 <= valor <= tope:
                        salida[clave] = valor
                    break
            if clave in salida:
                break
    if not salida:
        m = re.search(rf"margen(?:es)?(?: de)? {_CM}(?: ?cm)?", low) or re.search(
            rf"{_CM} ?cm de margen", low
        )
        if m:
            valor = _num(m.group(1))
            if 0.0 <= valor <= 5.0:
                salida["margen_costura"] = valor
    return salida


def _paso(valor: str | None, orden: tuple[str, ...], delta: int, base: str) -> str:
    i = orden.index(valor if valor in orden else base) + delta
    return orden[max(0, min(len(orden) - 1, i))]


# Limites de los numeros que la persona escribe, los mismos del `Brief`. Un numero
# fuera de rango no puede tumbar el pedido: se acota y se avisa (antes el chat
# devolvia un error de validacion y no contestaba nada).
_LIMITES_NUMEROS: dict[str, tuple[float, float, str]] = {
    "largo_cm": (11.0, 150.0, "largo"),
    "manga_cm": (1.0, 80.0, "manga"),
    "boca_cm": (10.0, 60.0, "boca de la pierna"),
    "escote_cm": (1.0, 40.0, "escote"),
    "bolsillo_boca": (8.0, 20.0, "boca del bolsillo"),
    "cinturilla_cm": (2.0, 8.0, "cinturilla"),
}


def _acotar_numeros(datos: dict[str, object]) -> None:
    """Acota los numeros al rango del `Brief` y deja el aviso en `no_soportado`."""
    avisos = list(datos["no_soportado"])  # type: ignore[call-overload]
    for campo, (bajo, alto, nombre) in _LIMITES_NUMEROS.items():
        valor = datos.get(campo)
        if not isinstance(valor, (int, float)):
            continue
        if valor < bajo or valor > alto:
            acotado = min(max(float(valor), bajo), alto)
            datos[campo] = acotado
            acotados = list(datos.get("acotados") or [])  # type: ignore[call-overload]
            if campo not in acotados:
                acotados.append(campo)
            datos["acotados"] = acotados
            aviso = (
                f"Pediste {_cm(float(valor))} cm de {nombre}; lo que hago va de {_cm(bajo)} a "
                f"{_cm(alto)} cm, así que lo dejé en {_cm(acotado)} cm."
            )
            if aviso not in avisos:
                avisos.append(aviso)
    datos["no_soportado"] = avisos[:6]


# Unidades que se pasan a cm antes de interpretar. No es una suposicion: es aritmetica,
# y el aviso dice que se hizo la cuenta.
# Telas de punto y telas planas: el molde esta trazado para una de las dos, y decirlo
# evita un calce que no es el que la persona espera.
_TELAS_DE_PUNTO = ("jersey", "punto", "rib", "lycra", "elastano", "felpa", "frisa", "interlock")
_TELAS_PLANAS = (
    "lino",
    "gabardina",
    # "algodon" queda afuera: es tanto jersey de algodon (punto) como popelina (plano).
    "sarga",
    "denim",
    "popelina",
    "viscosa",
    "crepe",
    "saten",
    "drill",
    "lana",
)
# El vestido va con las de punto: el trazado es el de la remera (cuerpo, manga y
# puntada elastica) y la hoja de armado pide jersey. Decir "plana" hacia que un
# vestido de lino entrara sin aviso y la hoja pidiera una tela elastica.
_PRENDAS_PLANAS = ("pollera", "pantalon", "short")
_PRENDAS_DE_PUNTO = ("remera", "buzo", "vestido")

# ASUNCION: "boca angosta" sin numero es la boca clasica de pantalon angosto.
# El ajuste dice cual se uso, en vez de ignorar el pedido.
BOCA_ANGOSTA_CM = 18.0

# "un metro y medio" se escribe tanto en castellano que conviene leerlo tal cual.
_METRO_Y_MEDIO = re.compile(r"\b(?:un |1 )?metro y medio\b")

_UNIDADES: tuple[tuple[str, float, str], ...] = (
    (r"(\d+(?:[.,]\d+)?)\s*(?:m|metros?)\b", 100.0, "m"),
    (r"(\d+(?:[.,]\d+)?)\s*(?:pulgadas?|inch(?:es)?|in)\b", 2.54, "pulgadas"),
)


def _en_cm(low: str) -> tuple[str, list[str]]:
    """Pasa metros y pulgadas a cm en el texto. Devuelve el texto y los avisos."""
    avisos: list[str] = []
    if _METRO_Y_MEDIO.search(low):
        low = _METRO_Y_MEDIO.sub("150 cm", low)
        avisos.append("Tomé «un metro y medio» como 150 cm.")
    for patron, factor, unidad in _UNIDADES:

        def _cambiar(m: re.Match[str], factor: float = factor, unidad: str = unidad) -> str:
            valor = _num(m.group(1)) * factor
            cuenta = f"{valor:.1f}".replace(".0", "").replace(".", ",")
            avisos.append(f"Tomé {m.group(1).replace('.', ',')} {unidad} como {cuenta} cm.")
            return f"{valor:.1f} cm"

        low = re.sub(patron, _cambiar, low)
    return low, avisos


def interpretar(texto: str, previo: Brief | None = None) -> Brief:
    """`previo` es el brief de turnos anteriores: lo nuevo lo pisa, el resto queda."""
    low = plano(texto)
    low, avisos_unidades = _en_cm(low)
    base = previo or Brief()
    datos = base.model_dump()
    datos["elegido"] = None


    # --- prenda (si cambia, se pierden largo/ajuste/manga: son de otra prenda)
    # Una tela que tambien es prenda ("de jean") no le gana a la prenda nombrada:
    # "una campera de jean" es una campera, no un pantalon.
    nombradas = [p for p, palabras in _PRENDAS.items() if _tiene(low, *palabras)]
    de_tela = False
    # Otras palabras de prenda que el motor no hace (campera, camisa, chaleco...):
    # si el pedido las nombra, la tela no elige por ellas.
    otras_prendas = (
        *_PRENDAS_QUE_NO,
        "campera",
        "abrigo",
        "tapado",
        "camisa",
        "blusa",
        "musculosa",
    )
    if not nombradas and not _tiene(low, *otras_prendas):
        for tela, prenda_tela in _TELAS_QUE_SON_PRENDA.items():
            if _tiene(low, tela):
                nombradas = [prenda_tela]
                de_tela = True
                break
    if "short" in nombradas and "pantalon" in nombradas and _tiene(
        low, "pantalon corto", "pantalones cortos", "bermuda", "bermudas"
    ):
        # "pantalon corto" es un short, no dos prendas.
        nombradas = [p for p in nombradas if p != "pantalon"]
    dudosas = nombradas[:2] if len(nombradas) > 1 else []
    if dudosas:
        # Dos prendas en un pedido: no se elige por orden de aparicion.
        datos.update(
            prenda=None,
            largo=None,
            largo_cm=None,
            ajuste=None,
            manga=None,
            manga_cm=None,
            vuelo=None,
            volados=None,
            pierna=None,
            no_soportado=[],
        )
    for prenda in ([] if dudosas else nombradas[:1]):
        palabras = _PRENDAS[prenda]
        if (de_tela or _tiene(low, *palabras)) and datos["prenda"] != prenda:
            datos.update(
                prenda=prenda,
                largo=None,
                largo_cm=None,
                ajuste=None,
                manga=None,
                manga_cm=None,
                vuelo=None,
                volados=None,
                pierna=None,
                no_soportado=[],
            )
            break

    # --- bolsillos (pollera y pantalon)
    if _tiene(low, "sin bolsillo", "sin bolsillos", "nada de bolsillos"):
        # Sin bolsillos es el molde de siempre: no hay bolsillo que sacar.
        datos["bolsillos"] = None
        for campo in ("bolsillo_tipo", "bolsillo_ancho", "bolsillo_alto", "bolsillo_boca"):
            datos[campo] = None
    elif _tiene(low, "bolsillo", "bolsillos", "cargo"):
        adelante = _tiene(low, "adelante", "delantero", "delantera", "delante")
        atras = _tiene(low, "atras", "atrás", "trasero", "traseros", "trasera")
        if adelante and atras:
            datos["bolsillos"] = "ambos"
        elif adelante:
            datos["bolsillos"] = "delantero"
        elif atras:
            datos["bolsillos"] = "trasero"
        else:
            # sin decir donde: el bolsillo tipico de cada prenda
            datos["bolsillos"] = "trasero" if datos["prenda"] == "pantalon" else "delantero"
        m_b = re.search(
            rf"bolsillos? de {_CM} ?(?:x|por) ?{_CM}", low
        )
        if m_b:
            datos["bolsillo_ancho"] = _num(m_b.group(1))
            datos["bolsillo_alto"] = _num(m_b.group(2))
        if _tiene(low, "de vivo", "vivo", "ribete"):
            datos["bolsillo_tipo"] = "vivo"
            # "boca de 15" o "boca de 15 cm" o "de 15 cm"
            m_boca = re.search(rf"boca (?:de )?{_CM}(?: ?cm)?", low) or re.search(
                rf"de {_CM} ?cm", low
            )
            if m_boca:
                datos["bolsillo_boca"] = _num(m_boca.group(1))
        m_c = re.search(rf"(?:a|con el borde de arriba a) {_CM} ?cm bajo la cintura", low)
        if m_c:
            datos["bolsillo_bajo_cintura"] = _num(m_c.group(1))

    # El tipo de bolsillo se puede cambiar en un turno siguiente, sin repetir
    # la palabra "bolsillo": "mejor de parche".
    if _tiene(low, "de parche", "parche"):
        datos["bolsillo_tipo"] = "parche"
    elif _tiene(low, "de vivo", "de ribete"):
        datos["bolsillo_tipo"] = "vivo"
    # "boca de 20 cm" es la boca del pantalon, no la del bolsillo: solo se toma
    # como boca del bolsillo si el pedido habla de un bolsillo o si el brief ya
    # trae un vivo (el caso de "y la boca de 14" en un turno siguiente).
    hay_bolsillo = (
        _tiene(low, "bolsillo", "bolsillos")
        or base.bolsillo_tipo == "vivo"
        or datos["bolsillo_tipo"] == "vivo"
    )
    # "cinturilla de 5 cm" / "pretina de 5" / "cinturilla 6 cm": ancho terminado.
    m_cin = re.search(rf"(?:cinturilla|pretina) (?:de )?{_CM}(?: ?cm)?", low) or re.search(
        rf"{_CM} ?cm de (?:cinturilla|pretina)", low
    )
    if m_cin:
        datos["cinturilla_cm"] = _num(m_cin.group(1))
        # El numero manda: no se avisa ademas que "otro ancho no lo hago".
        ancha = ALTERNATIVAS["cinturilla ancha"]
        if ancha in datos["no_soportado"]:
            datos["no_soportado"].remove(ancha)

    m_boca_suelta = re.search(rf"boca de {_CM}(?: ?cm)?", low)
    if m_boca_suelta and hay_bolsillo:
        datos["bolsillo_boca"] = _num(m_boca_suelta.group(1))
    elif m_boca_suelta and datos["prenda"] in ("pantalon", "short"):
        # La boca de la pierna, en cm: el molde la acepta como medida terminada.
        datos["boca_cm"] = _num(m_boca_suelta.group(1))
    # Una palabra cualitativa se convierte en un numero y el ajuste dice cual:
    # un molde con la suposicion declarada sirve mas que una pregunta.
    if (
        datos["prenda"] in ("pantalon", "short")
        and datos.get("boca_cm") is None
        and _tiene(low, "boca angosta", "boca ajustada", "boca chica", "pierna angosta")
    ):
        datos["boca_cm"] = BOCA_ANGOSTA_CM
        datos["supuestos"].append(
            f"Boca angosta: la tomé como {BOCA_ANGOSTA_CM:g} cm; si querés otra, decime los cm."
        )

    # La cintura mayor que la cadera se pregunta una vez (casi siempre es un error
    # de tipeo). Si la persona confirma, se arma tal cual y no se vuelve a preguntar.
    if base.medidas.get("cintura") is not None and not base.cintura_confirmada:
        cuantas = len(plano(texto).split())
        dijo_que_si = bool(
            _tiene(low, "esta bien", "es asi", "a proposito", "es correcto", "confirmo")
        ) or (cuantas <= 2 and _tiene(low, "si", "dale", "ok", "oka", "sip"))
        if dijo_que_si:
            datos["cintura_confirmada"] = True

    # --- pedidos que no hacemos (en la prenda actual o sin prenda)
    avisos = list(datos["no_soportado"])
    # Volados: solo en pollera (o sin prenda, si no pidio un vestido).
    pide_volados = _tiene(low, "volado", "volados", "escalonada", "por niveles", "tableada")
    if pide_volados and datos["prenda"] in (None, "pollera") and "vestido" not in low:
        datos["prenda"] = "pollera"
        m_n = re.search(r"\b(2|3|4|dos|tres|cuatro)\s+(?:volados|niveles|pisos)\b", low)
        cifras = {"dos": 2, "tres": 3, "cuatro": 4}
        if m_n:
            datos["volados"] = cifras.get(m_n.group(1)) or int(m_n.group(1))
        elif datos["volados"] is None:
            datos["volados"] = 3
        datos["vuelo"] = None
    for clave, alt in _NO_SOPORTADO.items():
        if alt == "volado" and datos["volados"]:
            continue
        # Con cintura elastica (o en el short, que siempre la lleva) el fruncido
        # es lo que se pide, no lo que falta.
        # El buzo ya lleva puños: ahi no falta nada.
        # El jean (cinco bolsillos, denim) solo se avisa si la prenda es un pantalon:
        # en una pollera o un buzo "de jean" es la tela, y el molde no cambia.
        if alt == "jean" and datos["prenda"] != "pantalon":
            continue
        if alt == "puños" and datos["prenda"] == "buzo":
            continue
        if alt == "fruncido" and (
            datos["cintura"] == "elastica"
            or datos["prenda"] == "short"
            or _tiene(low, "elastica", "elástica", "elastico", "elástico", "goma")
        ):
            continue
        if _tiene(low, clave):
            aviso = ALTERNATIVAS[alt]
            if aviso not in avisos:
                avisos.append(aviso)
            cercana = _PRENDA_CERCANA.get(alt)
            if cercana and datos["prenda"] in (None, cercana):
                if cercana == "pantalon":
                    datos.update(prenda=cercana, largo="muy_corto", largo_cm=None)
                else:
                    ajuste, manga = _DEFECTO_CERCANA[alt]
                    if datos["prenda"] != cercana:
                        datos.update(prenda=cercana, largo=None, largo_cm=None, ajuste=ajuste)
                        datos.update(manga=manga, manga_cm=None, vuelo=None, pierna=None)
    # La tela no cambia el molde: si no es la que el trazado asume, se dice.
    if datos["prenda"] in _PRENDAS_PLANAS and _tiene(low, *_TELAS_DE_PUNTO):
        aviso = ALTERNATIVAS["tela de punto"]
        if aviso not in avisos:
            avisos.append(aviso)
    elif datos["prenda"] in _PRENDAS_DE_PUNTO and _tiene(low, *_TELAS_PLANAS):
        aviso = ALTERNATIVAS["tela plana"]
        if aviso not in avisos:
            avisos.append(aviso)
    if datos["prenda"] == "buzo" and _tiene(
        low, "punos anchos", "puno ancho", "punos mas anchos", "punos anchos"
    ):
        aviso = (
            "El puño sale del ancho de la fórmula (no es más ancho que la manga): "
            "puños anchos todavía no hago."
        )
        if aviso not in avisos:
            avisos.append(aviso)
    if _tiene(low, "dos cinturas", "doble cintura", "dos cinturillas", "doble cinturilla"):
        aviso = (
            "No sé qué querés decir con dos cinturas: si es una cintura más ancha, decime cuántos "
            "cm; si es otra cosa, contámela y vemos."
        )
        if aviso not in avisos:
            avisos.append(aviso)
    if not dudosas and not nombradas and _tiene(low, "la otra", "el otro") and len(low.split()) <= 5:
        # "la otra" no dice cual: se pregunta en vez de contestar como si nada.
        aviso = "No sé cuál es «la otra»: decime qué prenda querés y te la armo."
        if aviso not in avisos:
            avisos.append(aviso)
    if dudosas:
        nombres = " y una ".join(_NOMBRE_PRENDA[p] for p in dudosas)
        aviso = f"Me pediste una {nombres}: hago una prenda por molde, así que decime cuál."
        if aviso not in avisos:
            avisos.append(aviso)
    elif datos["prenda"] is None:
        for palabra, nombre in _PRENDAS_QUE_NO.items():
            if _tiene(low, palabra):
                aviso = (
                    f"{nombre.capitalize()} no lo hago todavía: puedo hacer una pollera, un "
                    "pantalón, un short, una remera, un vestido o un buzo."
                )
                if aviso not in avisos:
                    avisos.append(aviso)
                break
    datos["no_soportado"] = avisos[:6]

    # --- talle
    # "talle" y "talla" son lo mismo; "en L" tambien es el talle.
    m = re.search(r"\btall[ae]:?\s*(3xl|2xl|xxl|xl|xs|s|m|l)\b", low) or re.search(
        r"\ben (3xl|2xl|xxl|xl|xs|s|m|l)\b", low
    )
    if m:
        t = m.group(1).upper()
        datos["talle"] = "2XL" if t == "XXL" else t
    elif re.search(r"\btall[ae]:?\s*\w+", low):
        m2 = re.search(r"\btall[ae]:?\s*(\w+)", low)
        assert m2 is not None
        datos["talle"] = m2.group(1).upper()

    # --- altura ("mido 1,70", "170 cm de alto", "alto 175")
    m_alto = (
        re.search(rf"\bmido\s*{_NUM}\s*(cm|m)?", low)
        or re.search(rf"{_NUM}\s*(cm|m)?\s*de\s*alto", low)
        or re.search(rf"\balto\s*(?:de|:)?\s*{_NUM}\s*(cm|m)?", low)
    )
    if m_alto:
        valor = _num(m_alto.group(1))
        unidad = (m_alto.group(2) or "").strip()
        if unidad == "m" or valor < 3.0:  # "1,70 m" son 170 cm
            valor *= 100.0
        if 120.0 <= valor <= 230.0:
            datos["medidas"]["alto"] = valor

    # --- numeros escritos por la persona
    medidas = dict(datos["medidas"])
    for palabra, campo in _MEDIDAS.items():
        for pat in (
            rf"\b{palabra}\s*(?:de|es|:)?\s*{_NUM}",
            rf"{_NUM}\s*(?:cm)?\s*de\s*{palabra}\b",
        ):
            mm = re.search(pat, low)
            if mm:
                medidas[campo] = _num(mm.group(1))
                break
    datos["medidas"] = medidas
    mm = re.search(rf"\bmanga\w*\s*(?:de|:)?\s*{_NUM}\s*(?:cm)?", low) or re.search(
        rf"{_NUM}\s*(?:cm)?\s*de\s*manga", low
    )
    if mm:
        datos["manga_cm"] = _num(mm.group(1))
        datos["manga"] = None
    mm = re.search(rf"{_NUM}\s*(?:cm|centimetros)?\s*de\s*largo", low) or re.search(
        rf"\blargo\w*\s*(?:de|:|es)?\s*{_NUM}", low
    )
    if mm and not re.search(rf"manga\w*\s*(?:de|:)?\s*{re.escape(mm.group(1))}", low):
        datos["largo_cm"] = _num(mm.group(1))
        datos["largo"] = None

    # --- manga
    if _tiene(low, "tres cuartos", "3/4"):
        datos.update(manga="tres_cuartos", manga_cm=None)
    elif _tiene(low, "manga larga", "mangas largas", "manga larga"):
        datos.update(manga="larga", manga_cm=None)
    elif _tiene(low, "manga corta", "mangas cortas", "manga al codo", "codo"):
        datos.update(manga="codo" if "codo" in low else "corta", manga_cm=None)

    # --- largo (palabras); "mas corta / mas larga" mueve un paso
    sin_manga = re.sub(r"mangas? (?:largas?|cortas?|al codo|tres cuartos|3/4)", "", low)
    nuevo: str | None = None
    if _tiene(low, "mini", "crop", "cropped", "pescador"):
        nuevo = "muy_corto"
    elif _tiene(low, "capri"):
        nuevo = "corto"
    elif _tiene(low, "rodilla"):
        nuevo = "medio"
    elif _tiene(low, "tobillo", "tobillero", "al tobillo"):
        # En una pollera o un vestido el tobillo es el largo maximo. En un
        # pantalon el largo de la fuente llega al piso, asi que "al tobillo" se
        # toma con un despeje (ASUNCION) y se avisa, en vez de entregar un
        # pantalon al piso sin decir nada.
        if datos["prenda"] == "pantalon":
            nuevo = "largo"
        else:
            nuevo = "largo" if datos["prenda"] == "short" else "muy_largo"
    elif _tiene(low, "midi"):
        nuevo = "largo"
    elif _tiene(low, "maxi", "hasta el piso", "hasta los pies"):
        nuevo = "muy_largo"
    elif _tiene(low, "mas corta", "mas corto", "mas cortita", "acortar", "acortala", "acortalo"):
        # Con un largo escrito en cm se mueve el numero: pasar a la etiqueta de abajo
        # saltaria 8 o 10 cm de golpe y perderia el numero que la persona pidio.
        if datos["largo_cm"] is not None:
            datos["largo_cm"] = max(11.0, float(datos["largo_cm"]) - PASO_LARGO_CM)
            datos["acotados"] = [*datos["acotados"], "largo_cm"]
        else:
            nuevo = _paso(datos["largo"], LARGOS_ORDEN, -1, "medio")
    elif _tiene(low, "mas larga", "mas largo", "alargar", "alargala", "alargalo"):
        if datos["largo_cm"] is not None:
            datos["largo_cm"] = min(150.0, float(datos["largo_cm"]) + PASO_LARGO_CM)
            datos["acotados"] = [*datos["acotados"], "largo_cm"]
        else:
            nuevo = _paso(datos["largo"], LARGOS_ORDEN, +1, "medio")
    elif _tiene(sin_manga, "corta", "corto", "cortita", "cortito") and "manga" not in sin_manga:
        # Igual que el largo: "una remera corta con manga corta" tiene dos "corto"
        # y el de la manga no puede apagar el de la prenda.
        nuevo = "corto"
    elif (
        _tiene(sin_manga, "larga", "largo")
        and "manga" not in sin_manga
        and datos["largo_cm"] is None
    ):
        # "un vestido largo con manga larga" tiene dos "largo": el de la manga ya
        # se tomo arriba, asi que el largo de la prenda se busca sin esa frase.
        nuevo = "largo"
    if nuevo:
        datos.update(largo=nuevo, largo_cm=None)
        # El despeje del tobillo se aplica despues del update, que limpia largo_cm. Si la
        # persona escribio el largo en cm ("al tobillo de 90 cm"), ese numero manda y el
        # despeje no se toca.
        if _tiene(low, "tobillo", "tobillero", "al tobillo") and datos["prenda"] == "pantalon":
            pedido_cm = re.search(rf"tobillo\s*(?:de\s*)?{_CM}", low) or re.search(
                rf"{_CM}\s*(?:cm|centimetros)?\s*de\s*largo", low
            )
            if pedido_cm:
                datos["largo_cm"] = _num(pedido_cm.group(1))
            else:
                datos["largo_cm"] = LARGOS["pantalon"]["largo"] - TOBILLO_DESPECE_CM
                aviso_tobillo = ALTERNATIVAS["tobillo pantalon"]
                if aviso_tobillo not in datos["no_soportado"]:
                    datos["no_soportado"].append(aviso_tobillo)

    # --- vuelo (pollera) y pierna (pantalon)
    if _tiene(low, "campana"):
        datos["vuelo"] = "campana"
    elif _tiene(low, "trapecio", "evase", "con vuelo", "vuelo marcado", "amplia de abajo"):
        datos["vuelo"] = "marcado"
    elif _tiene(low, "leve vuelo", "poco vuelo", "un poco de vuelo", "vuelo leve", "semi"):
        datos["vuelo"] = "leve"
    elif _tiene(low, "sin vuelo", "recta", "tubo", "lapiz"):
        datos["vuelo"] = "recta"
    if _tiene(low, "pitillo", "chupin", "skinny", "slim", "cigarrette", "cigarette"):
        datos["pierna"] = "pitillo"
    elif _tiene(low, "pierna ancha", "palazzo", "wide leg", "oxford", "acampanado", "bota"):
        datos["pierna"] = "ancho"
        if datos["prenda"] in (None, "pantalon") and _tiene(low, "palazzo", "wide leg", "oxford"):
            aviso = ALTERNATIVAS["pierna ancha"]
            if aviso not in datos["no_soportado"]:
                datos["no_soportado"] = [*datos["no_soportado"], aviso][:6]
    elif _tiene(low, "pierna recta", "pantalon recto", "recto"):
        datos["pierna"] = "recto"

    # --- ajuste
    aj: str | None = None
    if _tiene(low, "mas suelta", "mas suelto", "aflojar", "aflojala"):
        aj = _paso(datos["ajuste"], AJUSTES, +1, "regular")
    elif _tiene(low, "mas ajustada", "mas ajustado", "mas justa", "mas entallada", "ajustala"):
        aj = _paso(datos["ajuste"], AJUSTES, -1, "regular")
    elif _tiene(
        low,
        "oversize",
        "muy suelta",
        "muy suelto",
        "bien suelta",
        "bien suelto",
        "amplia",
        "amplio",
        "holgada",
        "holgado",
    ):
        aj = "muy_suelto"
    elif _tiene(
        low, "ajustada", "ajustado", "entallada", "entallado", "pegada", "pegado", "al cuerpo"
    ):
        aj = "ajustado"
    elif _tiene(low, "suelta", "suelto", "comoda", "comodo", "relajada", "relajado"):
        aj = "suelto"
    elif _tiene(low, "calce regular", "ajuste regular", "regular"):
        aj = "regular"
    if aj:
        datos["ajuste"] = aj

    # --- la persona delega ("improvisa", "lo que quieras") o pide algo fresco
    delega = _tiene(low, *_DELEGA)
    fresco = _tiene(low, *_FRESCO)
    elegido: list[str] = []
    if delega and datos["prenda"] is None:
        datos["prenda"] = "remera"
        elegido.append("una remera")
    prenda_ = datos["prenda"]
    if prenda_ and (delega or fresco):
        if prenda_ == "remera" and datos["manga"] is None and datos["manga_cm"] is None:
            datos["manga"] = "corta"
            elegido.append("manga corta")
        if datos["ajuste"] is None:
            datos["ajuste"] = "suelto"
            elegido.append("calce suelto")
        if prenda_ != "remera" and datos["largo"] is None and datos["largo_cm"] is None and fresco:
            datos["largo"] = "corto"
            elegido.append("largo corto")
    if elegido:
        motivo = "para el calor" if fresco else "una opción cómoda de usar"
        datos["elegido"] = f"Elegí yo por vos: {', '.join(elegido)} ({motivo})."

    # --- tipo de pinza (hoy solo la pollera elige)
    if _tiene(low, "sin pinzas", "sin pinza"):
        datos["pinzas"] = "ninguna"
    elif _tiene(low, "con pinzas", "con pinza", "pinzas de cintura", "pinza de cintura"):
        datos["pinzas"] = "cintura"
    # --- tipo de cintura (pollera)
    if _tiene(
        low,
        "cintura elastica",
        "cintura con elastico",
        "cintura de elastico",
        "elastico en la cintura",
        "con elastico",
        "elastizada",
        "cintura elastizada",
        "goma",
    ):
        datos["cintura"] = "elastica"
    elif _tiene(low, "cintura rigida", "con cierre", "con cinturilla"):
        datos["cintura"] = "rigida"

    # --- donde van las pinzas
    if _tiene(low, "pinzas al centro", "pinzas al medio", "pinzas cerca del centro"):
        datos["pinzas_ubicacion"] = "al_centro"
    elif _tiene(low, "pinzas al costado", "pinzas a los costados", "pinzas cerca del costado"):
        datos["pinzas_ubicacion"] = "al_costado"
    elif _tiene(low, "pinzas repartidas", "pinzas como la fuente"):
        datos["pinzas_ubicacion"] = "repartidas"

    # --- escote (remera y vestido): forma y profundidad del delantero
    if _tiene(low, "escote en v", "escote en pico", "cuello en v", "escote v"):
        datos["escote"] = "en_v"
    elif _tiene(low, "escote cuadrado", "cuello cuadrado"):
        datos["escote"] = "cuadrado"
    elif _tiene(low, "escote barco", "cuello barco", "escote a la base"):
        datos["escote"] = "barco"
    elif _tiene(low, "escote redondo", "cuello redondo"):
        datos["escote"] = "redondo"
    m = re.search(
        r"escote (?:redondo |en v |cuadrado |barco )?(?:de |con )?(?:una )?"
        r"(?:caida |profundidad )?(?:de )?(\d+(?:[.,]\d+)?)\s*cm",
        low,
    )
    if m:
        datos["escote_cm"] = float(m.group(1).replace(",", "."))

    # --- margenes de corte (no son medidas del cuerpo: van al parametro de corte)
    datos.update(_margenes(low))

    # --- un numero suelto en cm, sin decir que medida es: es el largo de la prenda.
    # Solo si es el unico numero con cm y no se uso para otra medida. Se dice siempre:
    # un numero solo puede ser el largo, la cintura o lo que la persona tenia en la cabeza.
    if datos["largo_cm"] is None and datos["largo"] is None:
        con_cm = re.findall(r"(\d+(?:[.,]\d+)?)\s*cm", low)
        ya_usado = (
            any(
                datos.get(campo) is not None
                for campo in (
                    "manga_cm",
                    "boca_cm",
                    "escote_cm",
                    "cinturilla_cm",
                    "bolsillo_boca",
                    "bolsillo_ancho",
                    "bolsillo_alto",
                )
            )
            or bool(datos["medidas"])
            or any(
                datos.get(campo)
                for campo in ("margen_costura", "margen_curva", "margen_dobladillo")
            )
        )
        avisos = list(datos["no_soportado"])
        if len(con_cm) == 1 and not ya_usado:
            valor = _num(con_cm[0])
            datos["largo_cm"] = valor
            if avisos_unidades:
                # La conversion ya explico el numero: se junta en un solo aviso.
                avisos_unidades.clear()
            aviso = (
                f"Tomé los {_cm(valor)} cm como largo de la prenda; si era otra medida, decímelo."
            )
            if aviso not in avisos:
                avisos.append(aviso)
        elif not con_cm and not ya_usado and datos["talle"] is None:
            # Sin "cm" el numero es dudoso: se pregunta en vez de asumir.
            sueltos = re.findall(r"\b(\d{2,3})\b", low)
            if len(sueltos) == 1:
                aviso = (
                    f"No sé qué son los {sueltos[0]}: decime si es el largo de la prenda "
                    "o una medida, y te armo el molde."
                )
                if aviso not in avisos:
                    avisos.append(aviso)
        datos["no_soportado"] = avisos[:6]

    if avisos_unidades:
        # Al final: el bloque de prenda limpia `no_soportado` cuando cambia la prenda.
        datos["no_soportado"] = [*datos["no_soportado"], *avisos_unidades][:6]
    _acotar_numeros(datos)
    return Brief.model_validate(datos)


def pide_ayuda(texto: str) -> bool:
    low = plano(texto)
    return (
        bool(
            re.search(
                r"\b(ayuda|que (podes|puedes|sabes) hacer|que hacen|que ofrecen|opciones|hola)\b",
                low,
            )
        )
        and len(low) < 60
    )


def talles_validos() -> tuple[str, ...]:
    return tuple(BODY_SIZES)
