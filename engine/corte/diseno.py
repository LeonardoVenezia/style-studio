"""Herramienta de diseno: de un pedido en lenguaje natural a parametros de corte.

Principio del repo: la IA interpreta; el codigo calcula. Un `Brief` es lo unico
que el interprete (reglas o modelo) puede producir: palabras clave de un
vocabulario cerrado (prenda, largo, ajuste, manga) mas los numeros que la
persona escribio. TODOS los centimetros que no escribio ella salen de las
tablas de criterios de abajo, que estan probadas contra el verificador en
todos los talles. Lo que el motor no sabe hacer queda en `no_soportado` y se
le dice a la persona, junto con la alternativa mas cercana.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from engine.corte.armado import CIERRE_PANTALON_CM, CIERRE_POLLERA_CM
from engine.corte.medidas import MedidasCuerpo, boca_pierna_desde_cintura
from engine.corte.pantalon import draft_pantalon
from engine.corte.pollera import CINTURILLA_MAX_CM, CINTURILLA_MIN_CM
from engine.corte.short import TIRO_MAS_BAJO, boca_short
from engine.corte.verificar import verificar
from engine.sizes import BODY_SIZES

Prenda = Literal["pollera", "pantalon", "short", "remera", "vestido", "buzo"]
Largo = Literal["muy_corto", "corto", "medio", "largo", "muy_largo"]
Ajuste = Literal["ajustado", "regular", "suelto", "muy_suelto"]
Manga = Literal["corta", "codo", "tres_cuartos", "larga"]
Vuelo = Literal["recta", "leve", "marcado", "campana"]
Pierna = Literal["pitillo", "recto", "ancho"]
Pinzas = Literal["cintura", "ninguna"]
UbicacionPinzas = Literal["repartidas", "al_centro", "al_costado"]
Cintura = Literal["rigida", "elastica"]
ETIQUETA_UBICACION = {
    "repartidas": "repartidas como las de la fuente",
    "al_centro": "corridas hacia el centro",
    "al_costado": "corridas hacia el costado",
}
Escote = Literal["redondo", "en_v", "cuadrado", "barco"]
Bolsillos = Literal["delantero", "trasero", "ambos"]
BolsilloTipo = Literal["parche", "vivo"]
ETIQUETA_ESCOTE = {
    "redondo": "redondo",
    "en_v": "en V",
    "cuadrado": "cuadrado",
    "barco": "barco",
}

# ASUNCION: rango razonable de las medidas que la persona escribe, en cm. Fuera de
# esto el molde no lo traza a ciegas: acota al borde y lo dice. Ver docs/fuentes.md.
MEDIDAS_RAZONABLES: dict[str, tuple[float, float, str]] = {
    "cintura": (50.0, 150.0, "cintura"),
    "cadera": (60.0, 160.0, "cadera"),
    "busto": (60.0, 160.0, "busto"),
    "tiro": (15.0, 45.0, "tiro"),
    "sisa": (10.0, 40.0, "sisa"),
    "hombro": (8.0, 25.0, "hombro"),
    "cuello": (25.0, 55.0, "cuello"),
    "largo_manga": (20.0, 75.0, "largo de manga"),
    "cintura_al_suelo": (85.0, 125.0, "cintura al piso"),
    "nuca_a_cintura": (30.0, 50.0, "nuca a cintura"),
}

# ASUNCION: con elastica adentro la banda necesita lugar para la elastica y las dos
# costuras; menos de 3 cm terminada no alcanza.
CINTURILLA_ELASTICA_MIN_CM = 3.0
# ASUNCION: de un cierre se quiere ver al menos 8 cm; si la cinturilla lo tapa mas
# que eso, el molde lo dice y no lo acomoda solo.
CIERRE_VISIBLE_MIN_CM = 8.0

# Vuelo de la pollera: cm que se abre el bajo en CADA costado (probado en 7 talles).
VUELOS: dict[str, float] = {"recta": 0.0, "leve": 6.0, "marcado": 14.0, "campana": 22.0}
# Boca del pantalon: cm de diferencia sobre la boca de la formula (rango probado 0 a +8;
# el pitillo pide menos y se corrige por talle si el molde no cierra).
PIERNAS: dict[str, float] = {"pitillo": -3.0, "recto": 0.0, "ancho": 8.0}

PRENDAS: tuple[str, ...] = ("pollera", "pantalon", "short", "remera", "vestido", "buzo")
LARGOS_ORDEN: tuple[str, ...] = ("muy_corto", "corto", "medio", "largo", "muy_largo")
AJUSTES: tuple[str, ...] = ("ajustado", "regular", "suelto", "muy_suelto")

# ASUNCION: centimetros de largo "de catalogo" para una persona de talle medio
# (largo desde la cintura en pollera y pantalon, desde el hombro en remera).
# No se escalan por altura. Son criterios editables; el test
# `test_criterios_verifican_en_todos_los_talles` los valida con `verificar`.
LARGOS: dict[str, dict[str, float]] = {
    "pollera": {"muy_corto": 40.0, "corto": 48.0, "medio": 58.0, "largo": 75.0, "muy_largo": 90.0},
    "remera": {"muy_corto": 45.0, "corto": 55.0, "medio": 62.0, "largo": 70.0, "muy_largo": 80.0},
    # Vestido: largo de la cintura al bajo (el cuerpo mide nuca a cintura).
    "vestido": {"muy_corto": 35.0, "corto": 45.0, "medio": 55.0, "largo": 65.0, "muy_largo": 80.0},
    # Pantalón: largo = cintura al piso (cm). 104 es el valor base del motor.
    # Short: largo de cintura al bajo (el tiro va aparte, 2 cm mas bajo que el pantalon).
    "short": {"muy_corto": 32.0, "corto": 38.0, "medio": 45.0, "largo": 52.0, "muy_largo": 58.0},
    "pantalon": {
        "muy_corto": 70.0,
        "corto": 82.0,
        "medio": 94.0,
        "largo": 104.0,
        "muy_largo": 108.0,
    },
}

# ASUNCION: holgura total sobre el contorno del cuerpo (cm). Los topes de
# pollera y pantalon son lo maximo que el trazado recto verifica en todos los
# talles; mas holgura pide otra silueta (campana, pierna ancha), que no hay.
HOLGURAS: dict[str, dict[str, float]] = {
    "pollera": {"ajustado": 1.0, "regular": 3.0, "suelto": 6.0, "muy_suelto": 8.0},
    "pantalon": {"ajustado": 2.0, "regular": 4.0, "suelto": 5.0, "muy_suelto": 6.0},
    "short": {"ajustado": 2.0, "regular": 4.0, "suelto": 5.0, "muy_suelto": 6.0},
    "remera": {"ajustado": 4.0, "regular": 8.0, "suelto": 16.0, "muy_suelto": 28.0},
    # Vestido: la holgura del ajuste va al busto; la falda usa las de la pollera.
    "vestido": {"ajustado": 4.0, "regular": 8.0, "suelto": 16.0, "muy_suelto": 28.0},
    # Buzo: mas aire que la remera por debajo (lleva cinturilla que lo toma).
    "buzo": {"ajustado": 8.0, "regular": 14.0, "suelto": 20.0, "muy_suelto": 30.0},
}

# Manga de remera, desde el hombro (cm). "larga" usa el largo de brazo del talle.
MANGAS: dict[str, float | None] = {"corta": 20.0, "codo": 30.0, "tres_cuartos": 42.0, "larga": None}

ETIQUETA_LARGO = {
    "pollera": {
        "muy_corto": "mini",
        "corto": "corta",
        "medio": "a la rodilla",
        "largo": "midi",
        "muy_largo": "maxi",
    },
    "remera": {
        "muy_corto": "crop",
        "corto": "corta",
        "medio": "largo clásico",
        "largo": "larga",
        "muy_largo": "muy larga",
    },
    "vestido": {
        "muy_corto": "corto",
        "corto": "corta",
        "medio": "a la rodilla",
        "largo": "midi",
        "muy_largo": "maxi",
    },
    "short": {
        "muy_corto": "muy corto",
        "corto": "corto",
        "medio": "al muslo",
        "largo": "sobre la rodilla",
        "muy_largo": "a la rodilla",
    },
    "pantalon": {
        "muy_corto": "pescador",
        "corto": "capri",
        "medio": "tobillero",
        "largo": "largo clásico",
        "muy_largo": "largo clásico",
    },
}
# Nombre con articulo para los avisos: "la pollera", "el pantalón". La clave interna
# va sin tilde; lo que lee la persona no.
_NOMBRE_CON_ARTICULO = {
    "pollera": "la pollera",
    "pantalon": "el pantalón",
    "short": "el short",
    "remera": "la remera",
    "vestido": "el vestido",
    "buzo": "el buzo",
}


def _nombre_prenda(prenda: str) -> str:
    """Con articulo y con tilde, para los avisos: "la pollera", "el pantalón"."""
    return _NOMBRE_CON_ARTICULO.get(prenda, f"la {prenda}")


ETIQUETA_AJUSTE = {
    "ajustado": "ajustado",
    "regular": "regular",
    "suelto": "suelto",
    "muy_suelto": "muy suelto (oversize)",
}

# Pedidos conocidos que el motor NO hace, con la alternativa mas cercana.
ALTERNATIVAS: dict[str, str] = {
    "short": "Todavía no hago shorts. El pantalón con largo muy corto (pescador) es lo más cerca.",
    "campera": (
        "Todavía no hago camperas ni abrigos. Lo más parecido que tengo es el buzo: manga "
        "larga, cuerpo cerrado y cinturilla abajo."
    ),
    "camisa": "Todavía no hago camisas (cuello y botones). Te armo una remera, que es lo más parecido.",
    "estampa": "El molde no lleva estampa: el diseño floreado lo ponés vos con la tela que elijas.",
    "musculosa": "Todavía no hago prendas sin mangas. Te armo una remera con manga corta.",
    "volado": "Los volados los hago solo en la pollera. Te armo la prenda lisa.",
    "bolsillo": "Todavía no agrego bolsillos. Te armo la prenda lisa.",
    "campana": "Una campana completa (círculo) todavía no la hago; te armo la pollera con el mayor vuelo que sé hacer.",
    "pierna ancha": "Ensanché la boca del pantalón; el muslo queda clásico (todavía no hago palazzo de tiro amplio).",
    "cintura alta": "Todavía no cambio la altura de la cintura. Te armo la cintura clásica.",
    "bolsillo cargo": (
        "El bolsillo cargo (con fuelle y solapa) todavía no lo hago: te armo el de parche."
    ),
    "forro": "El molde sale de una sola capa: forro todavía no hago.",
    "abertura": "La abertura en el bajo todavía no la hago: el molde sale cerrado.",
    "cierre al costado": (
        "El cierre va donde lo traza la prenda (adelante en el pantalón y en la pollera). "
        "Correrlo al costado todavía no lo hago."
    ),
    "cinturilla ancha": (
        "La cinturilla va de 4 cm terminada (8 cm de tela doblada al medio). Si la querés "
        "más ancha, decime cuántos cm: la hago de 2 a 8 cm."
    ),
    "sin cinturilla": "La prenda sale con cinturilla; sin cinturilla todavía no la hago.",
    "dobladillo ancho": (
        "El dobladillo va de 3 cm. Si lo querés más ancho, pedímelo con el número "
        "(«dobladillo de 5 cm») y lo cambio."
    ),
    "cierre invisible": (
        "El cierre va común, de 18 cm en la pollera; el invisible todavía no lo hago."
    ),
    "cordon": "El molde no lleva cordón ni jareta: la cintura va con cinturilla.",
    "trabilla": (
        "No lleva trabillas (pasadores) para el cinturón: la cinturilla va lisa."
    ),
    "pliegues": (
        "Los pliegues y las tablas todavía no los hago: el vuelo sale por el costado."
    ),
    "fruncido": (
        "El fruncido lo hago solo con cintura elástica; con cintura rígida la tela va lisa."
    ),
    "bolsillo interior": (
        "El bolsillo metido en la costura todavía no lo hago: tengo el de parche "
        "(aplicado) y el de vivo (ribete)."
    ),
    "capucha": "La prenda sale sin capucha; capucha todavía no hago.",
    "canguro": (
        "El bolsillo canguro del buzo todavía no lo hago: el buzo sale sin bolsillo."
    ),
    "cintura baja": "Todavía no cambio la altura de la cintura. Te armo la cintura clásica.",
    "cuello alto": "El cuello alto todavía no lo hago; el escote sale redondo.",
    "canesu": "El canesú (la pieza de arriba en la espalda) todavía no lo hago.",
    "vista": "La vista (la pieza de adentro del borde) todavía no la hago.",
    "doble tela": "La prenda sale de una sola capa: doble tela todavía no hago.",
    "deshilachado": "El bajo va doblado y cosido; deshilachado todavía no lo hago.",
    "jogger": (
        "El jogger (puño en el tobillo y elástico) todavía no lo hago: el pantalón sale "
        "con cinturilla y el bajo recto."
    ),
    "jean": (
        "El jean (cinco bolsillos y tela de denim) todavía no lo hago: el pantalón clásico sí, "
        "con bolsillo de parche o de vivo."
    ),
    "ribete": "El ribete en el borde todavía no lo hago; el bolsillo de ribete sí, si lo pedís así.",
    "puntilla": "La puntilla y el encaje no los hago: el bajo va con dobladillo simple.",
    "rodillera": "La rodillera no la hago: la pierna va lisa.",
    "cinturon": "El cinturón no viene con el molde: la prenda sale sin cinturón.",
    "lazo": "El lazo no viene con el molde: la cintura va con la cinturilla lisa.",
    "velcro": "La cinturilla cierra con gancho o botón; con velcro no la hago.",
    "botones": "La cinturilla cierra con un gancho o un botón; varios botones no los hago.",
    "tela de punto": (
        "Este molde está trazado para tela plana. De punto el calce, los márgenes y el remate "
        "cambian: si la querés de jersey, decímelo y lo vemos antes de cortar."
    ),
    "tela plana": (
        "Este molde está trazado para tela de punto. Con una tela plana el calce queda justo y "
        "las costuras no dan de sí: avisame antes de cortar."
    ),
    "reversible": (
        "Una prenda reversible se arma distinto: sin costuras a la vista y el bajo limpio de los "
        "dos lados. Ese molde todavía no lo hago; este sale con las costuras de un solo lado."
    ),
    "tobillo pantalon": (
        "En el pantalón, «al tobillo» lo tomé 4 cm más corto que el largo al piso: ese despeje es "
        "una estimación mía, no sale de la fuente. Si lo querés exacto, pedímelo en cm."
    ),
    "boca de pierna": (
        "La boca de la pierna se elige por pierna (pitillo, recto o ancho); "
        "con un número todavía no la cambio."
    ),
    "tiras": "Las tiras finas (tirantes) todavía no las hago: el hombro va con manga o al bies.",
    "puños": "Los puños los lleva el buzo; esta prenda sale con el bajo de la manga común.",
    "ranglan": "La manga ranglán todavía no la hago: la manga va montada en la sisa.",
    "cintura rigida short": (
        "El short va con cintura elástica; con cintura rígida y cierre todavía no lo hago."
    ),
}


PREGUNTA_PRENDA = (
    "¿Qué querés que arme: una pollera, un pantalón, un short, una remera o un buzo?"
)
PREGUNTA_PRENDA_2 = (
    "Para seguir necesito que elijas una prenda: pollera, pantalón, short, remera o buzo. "
    "Si preferís, decime «elegí vos» y te armo una remera suelta de manga corta."
)


class Brief(BaseModel):
    """Pedido ya interpretado: vocabulario cerrado + numeros escritos por la persona."""

    model_config = ConfigDict(extra="forbid")

    prenda: Prenda | None = None
    talle: str | None = None
    # Suposiciones que hizo el interprete y el molde tiene que declarar
    # ("boca angosta: la tome como 18 cm"): van a los ajustes, no a los avisos.
    supuestos: list[str] = Field(default_factory=list)
    # La persona confirmo que la cintura mayor que la cadera es a proposito.
    cintura_confirmada: bool = False
    medidas: dict[str, float] = Field(default_factory=dict)
    largo: Largo | None = None
    largo_cm: float | None = Field(default=None, gt=10, le=150)
    ajuste: Ajuste | None = None
    manga: Manga | None = None
    manga_cm: float | None = Field(default=None, gt=0, le=80)
    vuelo: Vuelo | None = None
    volados: int | None = Field(default=None, ge=2, le=4)  # pollera: niveles
    pierna: Pierna | None = None
    # Boca de la pierna terminada, en cm. Pisa a `pierna` si vienen las dos.
    boca_cm: float | None = Field(default=None, ge=10, le=60)
    # Margenes de corte en cm: los mismos que usan el trazado, el PDF y el armado.
    margen_costura: float | None = Field(default=None, ge=0, le=5)
    margen_curva: float | None = Field(default=None, ge=0, le=5)
    margen_dobladillo: float | None = Field(default=None, ge=0, le=10)
    pinzas: Pinzas | None = None
    pinzas_ubicacion: UbicacionPinzas | None = None
    cintura: Cintura | None = None
    # Ancho de cinturilla terminada, en cm. El molde la corta del doble (va doblada).
    cinturilla_cm: float | None = Field(default=None, ge=1, le=15)
    escote: Escote | None = None
    escote_cm: float | None = Field(default=None, ge=1, le=40)
    bolsillos: Bolsillos | None = None
    bolsillo_tipo: BolsilloTipo | None = None
    bolsillo_ancho: float | None = Field(default=None, ge=8, le=24)
    bolsillo_alto: float | None = Field(default=None, ge=8, le=26)
    bolsillo_bajo_cintura: float | None = Field(default=None, ge=1, le=20)
    bolsillo_boca: float | None = Field(default=None, ge=8, le=20)
    elegido: str | None = Field(
        default=None, max_length=200
    )  # lo que eligio el chat por la persona
    # Campos que el interprete tuvo que acotar al rango del molde: el molde lo dice
    # y no se atribuye el numero pedido.
    acotados: list[str] = Field(default_factory=list, max_length=6)
    no_soportado: list[str] = Field(default_factory=list, max_length=6)


@dataclass(frozen=True)
class Diseno:
    """Resultado de `disenar`: lo que hay que generar y por que."""

    prenda: str | None
    talle: str
    medidas: dict[str, float]
    largo: float | None = None
    largo_manga: float | None = None
    holgura_cadera: float | None = None
    holgura_busto: float | None = None
    vuelo: float | None = None  # pollera: cm de apertura por costado
    boca_extra: float | None = None  # pantalon: cm sobre la boca de la formula
    boca_cm: float | None = None  # pantalon y short: boca terminada, en cm
    volados: int | None = None  # pollera: cantidad de niveles fruncidos
    margen_costura: float | None = None  # cm de margen en las costuras
    margen_curva: float | None = None  # cm de margen en sisas, escotes y copas
    margen_dobladillo: float | None = None  # cm de margen en los dobladillos
    pinzas: str | None = None  # pollera: "cintura" o "ninguna"
    pinzas_ubicacion: str | None = None  # pollera: donde van las pinzas
    cintura_tipo: str | None = None  # pollera: "rigida" o "elastica"
    cinturilla_cm: float | None = None  # pollera y pantalon: ancho terminado, en cm
    escote: str | None = None  # remera/vestido: forma del escote
    escote_cm: float | None = None  # profundidad del escote delantero
    bolsillos: str | None = None  # pollera/pantalon/short: "delantero", "trasero" o "ambos"
    bolsillo_tipo: str | None = None  # "parche" o "vivo"
    bolsillo_ancho: float | None = None
    bolsillo_alto: float | None = None
    bolsillo_bajo_cintura: float | None = None
    bolsillo_boca: float | None = None
    ajustes: tuple[str, ...] = ()  # cada decision de criterio, en castellano
    no_soportado: tuple[str, ...] = ()  # avisos con la alternativa mas cercana
    pregunta: str | None = None  # falta algo: la prenda
    extra: dict[str, float] = field(default_factory=dict)

    @property
    def listo(self) -> bool:
        return self.prenda is not None and self.pregunta is None


def _fmt(x: float) -> str:
    return f"{x:g}"


def _coma(x: float) -> str:
    """Numero como se escribe aca: con coma decimal."""
    return f"{x:g}".replace(".", ",")


def boca_pantalon(talle: str, medidas: dict[str, float], extra: float) -> float:
    cintura = MedidasCuerpo.desde_talle(talle).con_medidas(medidas).cintura
    return boca_pierna_desde_cintura(cintura) + extra


def boca_short_pedido(talle: str, medidas: dict[str, float]) -> float:
    return boca_short(MedidasCuerpo.desde_talle(talle).con_medidas(medidas))


def _pantalon_cierra(
    talle: str,
    medidas: dict[str, float],
    cintura_al_suelo: float,
    holgura: float | None,
    boca_extra: float = 0.0,
) -> bool:
    base = MedidasCuerpo.desde_talle(talle).con_medidas(medidas)
    try:
        patron = draft_pantalon(
            base.con(cintura_al_suelo=cintura_al_suelo),
            talle,
            holgura_cadera=holgura if holgura is not None else 4.0,
            boca=boca_pantalon(talle, medidas, boca_extra) if boca_extra else None,
        )
    except ValueError:
        return False
    return verificar(patron, geometria=False).ok


def _largo_pantalon_viable(
    talle: str,
    medidas: dict[str, float],
    pedido: float,
    holgura: float | None,
    boca_extra: float = 0.0,
) -> float:
    """Pantalon corto en talles grandes: el trazado de la entrepierna solo cierra
    desde cierto largo. Sube de a 2 cm hasta el minimo que verifica."""
    cm = pedido
    while cm < 120 and not _pantalon_cierra(talle, medidas, cm, holgura, boca_extra):
        cm += 2.0
    return cm


def disenar(brief: Brief) -> Diseno:
    """Aplica los criterios al brief. No genera el molde: devuelve parametros
    verificables que `api.corte.armar_corte` convierte en patron y verifica."""
    avisos = tuple(dict.fromkeys(brief.no_soportado))
    talle = brief.talle if brief.talle in BODY_SIZES else "M"
    ajustes: list[str] = []
    if brief.talle and brief.talle not in BODY_SIZES:
        ajustes.append(
            f"No conozco el talle {brief.talle}; uso el M. Talles: {', '.join(BODY_SIZES)}."
        )
    if brief.prenda is None:
        return Diseno(
            prenda=None,
            talle=talle,
            medidas=dict(brief.medidas),
            ajustes=tuple(ajustes),
            no_soportado=avisos,
            pregunta=PREGUNTA_PRENDA,
        )
    prenda = brief.prenda
    if brief.elegido:
        ajustes.append(brief.elegido)
    ajustes.extend(brief.supuestos)
    largo: float | None = None
    medidas = dict(brief.medidas)
    # Medidas fuera de lo razonable: se acotan al borde y se dice cual se uso.
    for campo, (bajo, alto, nombre) in MEDIDAS_RAZONABLES.items():
        valor = medidas.get(campo)
        if valor is None or bajo <= valor <= alto:
            continue
        acotado = min(max(valor, bajo), alto)
        medidas[campo] = acotado
        avisos = (
            *avisos,
            f"La medida que pediste ({nombre} {_coma(valor)} cm) está fuera de lo razonable "
            f"({_coma(bajo)} a {_coma(alto)} cm): usé {_coma(acotado)} cm. Si es a propósito, "
            "decímelo y la dejo.",
        )
    efectivas = MedidasCuerpo.desde_talle(talle).con_medidas(medidas)
    if efectivas.cintura >= efectivas.cadera:
        # Un molde con la cintura mayor que la cadera casi siempre es un error de
        # tipeo, y un PDF que sale se imprime y se corta igual: se pregunta antes de
        # armarlo. Hay cuerpos reales con esa forma, asi que si la persona confirma
        # se arma tal cual y no se vuelve a preguntar.
        cintura_txt = _fmt(round(efectivas.cintura, 1))
        cadera_txt = _fmt(round(efectivas.cadera, 1))
        if not brief.cintura_confirmada:
            return Diseno(
                prenda=prenda,
                talle=talle,
                medidas=dict(medidas),
                ajustes=tuple(ajustes),
                no_soportado=avisos,
                pregunta=(
                    f"La cintura ({cintura_txt} cm) es mayor que la cadera ({cadera_txt} cm): "
                    "casi siempre es un error de tipeo. ¿Está bien así?"
                ),
            )
        ajustes.append(f"Cintura: {cintura_txt} cm, la que confirmaste.")
    boca_extra: float | None = None
    boca_cm: float | None = None
    if prenda in ("pantalon", "short") and brief.boca_cm is not None:
        base = (
            boca_pantalon(talle, medidas, 0.0)
            if prenda == "pantalon"
            else boca_short_pedido(talle, medidas)
        )
        pedido_boca = round(brief.boca_cm - base, 1)
        ref = medidas.get("cintura_al_suelo") or LARGOS[prenda][brief.largo or "largo"]
        holg_p = HOLGURAS[prenda][brief.ajuste] if brief.ajuste else None
        boca_extra = max(-8.0, min(8.0, pedido_boca))
        # El short tiene su propio trazado: el cierre del pantalon no dice nada de el.
        while (
            prenda == "pantalon"
            and boca_extra < 0
            and not _pantalon_cierra(talle, medidas, ref, holg_p, boca_extra)
        ):
            boca_extra += 1.0
        boca_cm = round(brief.boca_cm, 1)
        real = round(base + boca_extra, 1)
        if not any("Boca" in supuesto for supuesto in brief.supuestos):
            ajustes.append(f"Boca de la pierna: {_fmt(real)} cm.")
        if abs(real - boca_cm) > 0.05:
            motivo = (
                "no cierra en ese talle"
                if boca_extra != pedido_boca and pedido_boca < -8.0
                else "queda fuera de lo que el trazado puede mover"
            )
            avisos = (
                *avisos,
                f"Pediste {_fmt(boca_cm)} cm de boca; la dejé en {_fmt(real)} cm porque {motivo}.",
            )
            boca_cm = real
    elif prenda == "pantalon" and brief.pierna is not None:
        pedido_boca = PIERNAS[brief.pierna]
        ref = medidas.get("cintura_al_suelo") or LARGOS["pantalon"][brief.largo or "largo"]
        holg_p = HOLGURAS["pantalon"][brief.ajuste] if brief.ajuste else None
        boca_extra = pedido_boca
        while boca_extra < 0 and not _pantalon_cierra(talle, medidas, ref, holg_p, boca_extra):
            boca_extra += 1.0
        boca_extra = min(boca_extra, 0.0) if pedido_boca < 0 else boca_extra
        real = boca_pantalon(talle, medidas, boca_extra)
        ajustes.append(f"Pierna {brief.pierna}: boca de {_fmt(round(real, 1))} cm.")
        if boca_extra != pedido_boca:
            avisos = (
                *avisos,
                f"En el talle {talle} un pantalón {brief.pierna} tan angosto no cierra; "
                f"dejé la boca más angosta que me da un molde correcto ({_fmt(round(real, 1))} cm).",
            )
    vuelo: float | None = None
    if prenda in ("pollera", "vestido") and brief.vuelo is not None:
        vuelo = VUELOS[brief.vuelo]
        ajustes.append(
            ("Pollera recta." if prenda == "pollera" else "Falda recta.")
            if vuelo == 0
            else f"Vuelo {brief.vuelo}: el bajo se abre {_fmt(vuelo)} cm por costado."
        )
    volados: int | None = None
    if prenda == "pollera" and brief.volados:
        volados = brief.volados
        ajustes.append(
            f"Pollera de {volados} volados: cada nivel se frunce 1,5 veces contra el de arriba."
        )
        if vuelo:
            vuelo = None
            avisos = (*avisos, "Con volados el vuelo lo da el fruncido; ignoré el vuelo aparte.")
    elif prenda not in ("pollera", "vestido") and brief.volados:
        avisos = (*avisos, f"{_nombre_prenda(prenda).capitalize()} no lleva volados; ignoré ese pedido.")
    if prenda not in ("pollera", "vestido") and brief.vuelo is not None:
        avisos = (*avisos, f"{_nombre_prenda(prenda).capitalize()} no lleva vuelo; ignoré ese pedido.")
    if prenda == "short" and brief.pierna is not None:
        avisos = (
            *avisos,
            "La boca del short sale del muslo, no del tobillo: no la cambio por tipo de pierna.",
        )
    elif prenda != "pantalon" and brief.pierna is not None:
        avisos = (*avisos, f"{_nombre_prenda(prenda).capitalize()} no tiene piernas; ignoré ese pedido.")
    # En el vestido el largo pedido es el de la falda: el cuerpo suma nuca a cintura.
    # Decir "Largo: 65 cm" de un vestido que mide 106 es un numero que no se sostiene
    # en el molde (D109).
    como_largo = "Falda" if prenda == "vestido" else "Largo"
    if brief.largo_cm is not None:
        if prenda == "pantalon":
            medidas["cintura_al_suelo"] = brief.largo_cm
        else:
            largo = brief.largo_cm
        if brief.largo is not None:
            # El numero no lo escribio la persona: lo derivo el interprete (pantalon
            # "al tobillo", con el despeje del piso). No se lo atribuyo.
            ajustes.append(f"Largo al tobillo: {_fmt(brief.largo_cm)} cm de cintura al piso.")
        elif "largo_cm" in brief.acotados:
            # El numero no entraba en el rango: se acoto y el aviso dice en cuanto quedo.
            ajustes.append(f"{como_largo}: {_fmt(brief.largo_cm)} cm.")
        else:
            ajustes.append(f"{como_largo}: {_fmt(brief.largo_cm)} cm, el que pediste.")
    elif brief.largo is not None:
        cm = LARGOS[prenda][brief.largo]
        etiqueta = ETIQUETA_LARGO[prenda][brief.largo]
        if prenda == "pantalon":
            holgura = HOLGURAS["pantalon"][brief.ajuste] if brief.ajuste else None
            real = (
                _largo_pantalon_viable(talle, medidas, cm, holgura, boca_extra or 0.0)
                if "cintura_al_suelo" not in medidas
                else cm
            )
            medidas.setdefault("cintura_al_suelo", real)
            ajustes.append(f"Largo {etiqueta}: {_fmt(real)} cm de cintura al piso.")
            if real != cm:
                avisos = (
                    *avisos,
                    f"En el talle {talle} el pantalón {etiqueta} no cierra a {_fmt(cm)} cm; "
                    f"el mínimo que me da un molde correcto es {_fmt(real)} cm.",
                )
        else:
            largo = cm
            ajustes.append(f"{como_largo} {etiqueta}: {_fmt(cm)} cm de cintura al bajo.")
    if volados and largo is not None and largo < 12.0 * volados + 4.0:
        minimo = 12.0 * volados + 4.0
        avisos = (
            *avisos,
            f"Para {volados} volados el largo mínimo es {_fmt(minimo)} cm; lo dejé en {_fmt(minimo)}.",
        )
        largo = minimo
    if prenda == "short":
        if brief.cintura is None:
            avisos = (
                *avisos,
                "La cintura va con elástica: este molde no hace short con cierre y botón.",
            )
        if largo is None:
            largo = LARGOS["short"]["medio"]
            ajustes.append(f"Largo al muslo: {_fmt(largo)} cm de cintura al bajo.")
        boca = boca_short_pedido(talle, medidas)
        tiro = MedidasCuerpo.desde_talle(talle).con_medidas(medidas).tiro - TIRO_MAS_BAJO
        ajustes.append(
            f"Boca de {_fmt(round(boca, 1))} cm sobre el muslo y tiro de "
            f"{_fmt(round(tiro, 1))} cm ({_fmt(TIRO_MAS_BAJO)} cm más bajo que el pantalón)."
        )
    bolsillos: str | None = None
    if brief.bolsillos is not None:
        if prenda in ("pollera", "pantalon", "short"):
            bolsillos = brief.bolsillos
            donde = {
                "delantero": "adelante",
                "trasero": "atrás",
                "ambos": "adelante y atrás",
            }[bolsillos]
            if brief.bolsillo_tipo == "vivo":
                medida = f"boca de {_fmt(brief.bolsillo_boca or 13)} cm"
            else:
                medida = f"{_fmt(brief.bolsillo_ancho or 14)} x {_fmt(brief.bolsillo_alto or 16)} cm"
            clase = "de vivo" if brief.bolsillo_tipo == "vivo" else "de parche"
            detalle = f"Bolsillos {clase} {donde}, de {medida}"
            if brief.bolsillo_bajo_cintura is not None:
                detalle += f", a {_fmt(brief.bolsillo_bajo_cintura)} cm bajo la cintura"
            ajustes.append(detalle + ".")
        else:
            avisos = (*avisos, f"{_nombre_prenda(prenda).capitalize()} todavía no lleva bolsillos.")
    holg = HOLGURAS[prenda]
    h_cadera = h_busto = None
    if brief.ajuste is not None:
        cm = holg[brief.ajuste]
        if prenda in ("remera", "vestido", "buzo"):
            h_busto = cm
            ajustes.append(
                f"Ajuste {ETIQUETA_AJUSTE[brief.ajuste]}: {_fmt(cm)} cm de holgura en el busto."
            )
        else:
            h_cadera = cm
            ajustes.append(
                f"Ajuste {ETIQUETA_AJUSTE[brief.ajuste]}: {_fmt(cm)} cm de holgura en la cadera."
            )
    largo_manga: float | None = None
    if prenda in ("remera", "vestido", "buzo"):
        if brief.manga_cm is not None:
            largo_manga = brief.manga_cm
            ajustes.append(f"Manga de {_fmt(largo_manga)} cm, la que pediste.")
        elif brief.manga is not None:
            fijo = MANGAS[brief.manga]
            largo_manga = (
                fijo
                if fijo is not None
                else medidas.get("largo_manga") or MedidasCuerpo.desde_talle(talle).largo_manga
            )
            ajustes.append(
                f"Manga {brief.manga.replace('_', ' ')}: {_fmt(largo_manga)} cm desde el hombro."
            )
    elif brief.manga is not None or brief.manga_cm is not None:
        avisos = (*avisos, f"{_nombre_prenda(prenda).capitalize()} no lleva mangas; ignoré ese pedido.")
    # Margenes de corte: solo se nombran los que la persona cambio.
    pedidos = [
        (nombre, valor)
        for nombre, valor in (
            ("costuras", brief.margen_costura),
            ("curvas", brief.margen_curva),
            ("dobladillo", brief.margen_dobladillo),
        )
        if valor is not None
    ]
    if pedidos:
        ajustes.append("Márgenes: " + ", ".join(f"{n} {_fmt(v)} cm" for n, v in pedidos) + ".")
    pinzas: str | None = None
    if brief.pinzas is not None:
        if prenda == "pollera":
            pinzas = brief.pinzas
            # Con ubicacion elegida, la linea de abajo ya dice donde van las pinzas.
            if brief.pinzas_ubicacion is None:
                ajustes.append(
                    "Sin pinzas: la diferencia cadera-cintura la toma el costado."
                    if pinzas == "ninguna"
                    else "Pinzas de cintura como las de la fuente."
                )
        elif prenda == "short":
            avisos = (*avisos, "El short va sin pinzas: el elástico toma la diferencia.")
        elif brief.pinzas_ubicacion is None:
            # Con ubicacion pedida habla el aviso de abajo: uno solo, no dos.
            avisos = (*avisos, f"{_nombre_prenda(prenda).capitalize()} todavía no elige tipo de pinza; la dejé como la fuente.")
    ubicacion: str | None = None
    if brief.pinzas_ubicacion is not None:
        if prenda == "pollera" and (brief.pinzas is None or brief.pinzas == "cintura"):
            ubicacion = brief.pinzas_ubicacion
            ajustes.append(f"Pinzas de cintura {ETIQUETA_UBICACION[ubicacion]}.")
        elif prenda == "pollera":
            avisos = (*avisos, "Pediste pinzas corridas y sin pinzas a la vez; las saqué.")
        elif prenda == "short" or (prenda == "pantalon" and brief.cintura == "elastica"):
            avisos = (
                *avisos,
                "Con cintura elástica va sin pinzas: el fruncido toma la diferencia, así que "
                "la ubicación que pediste no se usa.",
            )
        else:
            avisos = (
                *avisos,
                f"{_nombre_prenda(prenda).capitalize()} todavía no elige ni el tipo ni la "
                "ubicación de las pinzas; las dejé como la fuente.",
            )
    escote: str | None = None
    escote_cm: float | None = None
    if brief.escote is not None or brief.escote_cm is not None:
        if prenda in ("remera", "vestido", "buzo"):
            escote = brief.escote or "redondo"
            escote_cm = brief.escote_cm
            detalle = f"Escote {ETIQUETA_ESCOTE[escote]}"
            if escote_cm is not None:
                detalle += f", {_fmt(escote_cm)} cm de profundidad en el delantero"
            ajustes.append(detalle + ".")
        else:
            avisos = (*avisos, f"{_nombre_prenda(prenda).capitalize()} no lleva escote; ignoré ese pedido.")
    cintura_tipo: str | None = None
    cinturilla_cm: float | None = None
    if prenda == "short":
        cintura_tipo = "elastica"
        if brief.cintura == "rigida":
            # El short no lleva cintura rigida con cierre: se dice en vez de
            # contestar "listo" como si se hubiera hecho.
            avisos = (*avisos, ALTERNATIVAS["cintura rigida short"])
        ajustes.append("Cintura elástica: el fruncido toma la diferencia y va sin pinzas.")
    elif brief.cintura is not None:
        if prenda in ("pollera", "pantalon"):
            cintura_tipo = brief.cintura
            if cintura_tipo == "elastica":
                ajustes.append("Cintura elástica: el fruncido toma la diferencia y va sin pinzas.")
        else:
            avisos = (
                *avisos,
                f"{_nombre_prenda(prenda).capitalize()} todavía no ofrece cintura elástica; "
                "la dejé rígida.",
            )
    if prenda in ("pollera", "pantalon") and brief.cinturilla_cm is not None:
        pedido = brief.cinturilla_cm
        cinturilla_cm = min(max(pedido, CINTURILLA_MIN_CM), CINTURILLA_MAX_CM)
        ajustes.append(
            f"Cinturilla: {_fmt(cinturilla_cm)} cm terminada "
            f"({_fmt(2.0 * cinturilla_cm)} cm de tela doblada al medio)."
        )
        if cinturilla_cm != pedido:
            motivo = (
                "menos no deja lugar para el doblez ni para la entretela"
                if pedido < CINTURILLA_MIN_CM
                else "más de 8 cm deja de ser cinturilla: es un canesú"
            )
            avisos = (
                *avisos,
                f"Pediste {_fmt(pedido)} cm de cinturilla; la dejé en {_fmt(cinturilla_cm)} cm "
                f"porque {motivo}.",
            )
        cierre = CIERRE_POLLERA_CM if prenda == "pollera" else CIERRE_PANTALON_CM
        a_la_vista = cierre - cinturilla_cm
        if a_la_vista < CIERRE_VISIBLE_MIN_CM:
            avisos = (
                *avisos,
                f"Con la cinturilla de {_fmt(cinturilla_cm)} cm, del cierre de {cierre} cm "
                f"quedan {_fmt(a_la_vista)} cm a la vista: para una banda así el cierre va "
                "más largo. No lo cambié: decime si lo alargo.",
            )
        if cintura_tipo == "elastica" and cinturilla_cm < CINTURILLA_ELASTICA_MIN_CM:
            avisos = (
                *avisos,
                f"Con cintura elástica, una banda de {_fmt(cinturilla_cm)} cm no deja lugar "
                f"para la elástica y las costuras; la más angosta que hago es "
                f"{_fmt(CINTURILLA_ELASTICA_MIN_CM)} cm.",
            )
    elif brief.cinturilla_cm is not None and prenda not in ("pollera", "pantalon"):
        avisos = (
            *avisos,
            f"{_nombre_prenda(prenda).capitalize()} no lleva cinturilla; el ancho que pediste "
            "no cambia nada.",
        )

    return Diseno(
        prenda=prenda,
        talle=talle,
        medidas=medidas,
        largo=largo,
        largo_manga=largo_manga,
        holgura_cadera=h_cadera,
        holgura_busto=h_busto,
        vuelo=vuelo,
        volados=volados,
        boca_extra=boca_extra,
        boca_cm=boca_cm,
        margen_costura=brief.margen_costura,
        margen_curva=brief.margen_curva,
        margen_dobladillo=brief.margen_dobladillo,
        pinzas=pinzas,
        pinzas_ubicacion=ubicacion,
        cintura_tipo=cintura_tipo,
        cinturilla_cm=cinturilla_cm,
        escote=escote,
        escote_cm=escote_cm,
        bolsillos=bolsillos,
        bolsillo_tipo=brief.bolsillo_tipo,
        bolsillo_ancho=brief.bolsillo_ancho,
        bolsillo_alto=brief.bolsillo_alto,
        bolsillo_bajo_cintura=brief.bolsillo_bajo_cintura,
        bolsillo_boca=brief.bolsillo_boca,
        ajustes=tuple(ajustes),
        no_soportado=avisos,
    )
