"""Matriz de cortabilidad: todo lo que el producto sabe armar, revisado de una.

No fija la forma de ningun molde. Recorre las combinaciones que el chat puede
pedir y comprueba que cada una sale cortable, con controles de estructura y de
cantidad que no necesitan abrir el PDF:

- el verificador del molde no reporta nada;
- cada pieza aparece una vez y entera, en el plano A4 y en la hoja del plotter;
- el plotter entra en un rollo o informa el ancho que falta, y no escala nada;
- la cantidad declarada (`cut`) coincide en el patron y en la hoja de armado, y
  los paneles del `.ffbrc` son los que corresponden a esas cantidades;
- las bandas (cuello, puno, cinturilla) miden el perimetro entero por su factor;
- las medidas objetivo que el molde declara cierran contra el cuerpo, y las
  prendas que tienen cadera y largo (pollera, pantalon, short y vestido) los
  declaran: sin eso, una cadera mal trazada no la ve nadie (D109).

Lo que la matriz NO controla todavia: la cadera de la remera y del buzo (no
tienen linea de cadera en el molde) y el largo de la manga.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from engine.corte.armado import NOMBRE_PIEZA, instrucciones
from engine.corte.medidas import ParametrosCorte
from engine.corte.objetivos import medir_objetivo
from engine.corte.patron import CortePattern
from engine.corte.pdf import armar_plano
from engine.corte.plotter import ROLLOS_CM, armar_hoja
from engine.corte.verificar import verificar

TALLES = ("XS", "S", "M", "L", "XL", "2XL", "3XL")
FAMILIAS = ("remera", "buzo", "vestido", "pollera", "pantalon", "short")

# Tolerancias de la matriz, en cm. No son las del verificador: son las del
# control de cantidad, que compara dos cuentas que tienen que dar igual.
TOLERANCIA_BANDA = 0.2  # entre el perimetro por su factor y el largo de la banda

# Objetivos que cada familia tiene que declarar. La matriz falla si una deja de
# hacerlo: es lo que convierte "este molde mide la cadera" en un control y no en
# una intencion. La remera y el buzo no tienen linea de cadera en el molde.
OBJETIVOS_OBLIGATORIOS: dict[str, tuple[str, ...]] = {
    "pollera": ("cintura", "cadera", "largo"),
    "pantalon": ("cintura", "cadera", "largo"),
    "short": ("cintura", "cadera", "largo"),
    "vestido": ("cintura", "cadera", "largo"),
}


@dataclass(frozen=True)
class Caso:
    """Una combinacion de la matriz: lo que se le pide al motor."""

    etiqueta: str
    pedido: dict[str, Any]


@dataclass(frozen=True)
class Fila:
    """Lo que mide un caso, para la tabla de la matriz."""

    etiqueta: str
    familia: str
    talle: str
    piezas: int
    paginas_a4: int
    plotter_ancho_cm: float
    plotter_alto_cm: float
    plotter_entra: bool
    paneles_ffbrc: int
    desvio_max_cm: float
    objetivos: int
    # Lo que el molde mide de cadera y de largo (None si la familia no los declara).
    cadera_cm: float | None
    largo_cm: float | None


def casos_base() -> tuple[Caso, ...]:
    """Las 42: cada familia con cada talle, sin tocar ningun parametro."""
    return tuple(
        Caso(f"{familia} {talle}", {"familia": familia, "talle": talle})
        for familia in FAMILIAS
        for talle in TALLES
    )


def casos_variantes() -> tuple[Caso, ...]:
    """Las variantes que el chat puede pedir de verdad, una por opcion."""
    variantes: list[Caso] = []

    def suma(familia: str, etiqueta: str, **pedido: Any) -> None:
        variantes.append(
            Caso(f"{familia} {etiqueta}", {"familia": familia, "talle": "M", **pedido})
        )

    # Pollera: volados, vuelo, cintura elastica, sin pinzas.
    for niveles in (2, 3, 4):
        suma("pollera", f"volados {niveles}", volados=niveles)
    for vuelo in (10.0, 20.0):
        suma("pollera", f"vuelo {vuelo:g}", vuelo=vuelo)
    suma("pollera", "cintura elastica", cintura="elastica")
    suma("pollera", "sin pinzas", pinzas="ninguna")
    suma("pollera", "larga 100", largo=100.0)
    suma("pollera", "corta 35", largo=35.0)
    suma("pollera", "volados 3 larga", volados=3, largo=95.0)
    suma("pollera", "volados 4 3XL", talle="3XL", volados=4)

    # Pantalon: los tres anchos de boca, cintura elastica, bolsillos.
    for boca in (40.0, 48.0, 56.0):
        suma("pantalon", f"boca {boca:g}", boca_cm=boca)
    suma("pantalon", "boca -4", boca_extra=-4.0)
    suma("pantalon", "cintura elastica", cintura="elastica")
    suma("pantalon", "bolsillos delantero", bolsillos="delantero")
    suma("pantalon", "bolsillos trasero", bolsillos="trasero")
    suma("pantalon", "bolsillos ambos", bolsillos="ambos")
    suma("pantalon", "bolsillo vivo", bolsillos="delantero", bolsillo_tipo="vivo")
    suma("pantalon", "cinturilla 8", cinturilla_cm=8.0)
    suma("pantalon", "largo 95", largo=95.0)
    suma("pantalon", "3XL boca 56", talle="3XL", boca_cm=56.0)

    # Short.
    suma("short", "boca 48", boca_cm=48.0)
    suma("short", "bolsillos ambos", bolsillos="ambos")
    suma("short", "cintura elastica", cintura="elastica")
    suma("short", "largo 45", largo=45.0)

    # Remera: escotes, manga larga, holguras.
    for escote in ("en_v", "cuadrado", "barco"):
        suma("remera", f"escote {escote}", escote=escote)
    suma("remera", "manga larga", largo_manga=55.0)
    suma("remera", "holgura 20", holgura_busto=20.0)
    suma("remera", "largo 80", largo=80.0)
    suma("remera", "3XL escote barco", talle="3XL", escote="barco")

    # Buzo: escote, cinturilla, holgura.
    suma("buzo", "escote en_v", escote="en_v")
    suma("buzo", "cinturilla 8", cinturilla_cm=8.0)
    suma("buzo", "holgura 16", holgura_busto=16.0)
    suma("buzo", "largo 70", largo=70.0)

    # Vestido.
    suma("vestido", "escote barco", escote="barco")
    suma("vestido", "largo 110", largo=110.0)
    suma("vestido", "corto 40", largo=40.0)
    suma("vestido", "3XL largo 100", talle="3XL", largo=100.0)

    # Margenes de corte distintos: el molde cambia de contorno, no de forma.
    suma("remera", "margen 2", margen_costura=2.0, margen_curva=1.5)
    suma("pollera", "margen dobladillo 5", margen_dobladillo=5.0)

    # Pierna ancha de verdad: la boca pedida de 40 a 60 en los siete talles, que es lo
    # que el trazado tiene que resolver sin acercarla (D108).
    for talle in TALLES:
        for boca in (40.0, 60.0):
            variantes.append(
                Caso(
                    f"pantalon {talle} boca {boca:g}",
                    {"familia": "pantalon", "talle": talle, "boca_cm": boca},
                )
            )
            variantes.append(
                Caso(
                    f"short {talle} boca {boca:g}",
                    {"familia": "short", "talle": talle, "boca_cm": boca},
                )
            )
    for boca in (45.0, 50.0, 55.0):
        suma("pantalon", f"boca {boca:g}", boca_cm=boca)

    return tuple(variantes)


def casos_medidas_propias() -> tuple[Caso, ...]:
    """Cuerpos que no son un talle: es donde aparecen los casos al limite."""
    return (
        Caso(
            "remera medidas propias amplias",
            {"familia": "remera", "talle": "M", "medidas": {"busto": 118.0}},
        ),
        Caso(
            "pollera cadera ancha y larga",
            {
                "familia": "pollera",
                "talle": "M",
                "medidas": {"cintura": 104.0, "cadera": 128.0},
                "largo": 100.0,
            },
        ),
        Caso(
            "pantalon tiro largo",
            {
                "familia": "pantalon",
                "talle": "M",
                "medidas": {"tiro": 33.0, "cadera": 106.0},
            },
        ),
        Caso(
            "vestido cintura marcada",
            {
                "familia": "vestido",
                "talle": "M",
                "medidas": {"busto": 88.0, "cintura": 70.0, "cadera": 96.0},
            },
        ),
    )


def casos() -> tuple[Caso, ...]:
    """La matriz entera: base, variantes y medidas propias."""
    return (*casos_base(), *casos_variantes(), *casos_medidas_propias())


def _largo(patron: CortePattern, lados: tuple[tuple[str, tuple[int, int]], ...]) -> float:
    """Largo de un lado declarado, en cm, sobre la linea de costura."""
    return sum(patron.piece(pieza).outline.sub_outline(i, j).length() for pieza, (i, j) in lados)


def _dentro(bbox: tuple[float, float, float, float], ancho: float, alto: float) -> bool:
    x0, y0, x1, y1 = bbox
    return x0 >= -1e-6 and y0 >= -1e-6 and x1 <= ancho + 1e-6 and y1 <= alto + 1e-6


def paneles_ffbrc(patron: CortePattern) -> int:
    """Paneles que le corresponden al `.ffbrc`: la pieza al doblez va entera."""
    return sum(1 if pieza.fold else pieza.cut for pieza in patron.pieces)


def revisar(caso: Caso, patron: CortePattern, params: ParametrosCorte) -> list[str]:
    """Los problemas de un caso. Lista vacia quiere decir que es cortable."""
    fallas: list[str] = []

    reporte = verificar(patron, params=params)
    for issue in reporte.issues:
        fallas.append(f"verificador {issue.code}: {issue.detail}")

    claves = sorted(pieza.key for pieza in patron.pieces)

    # A4: cada pieza una vez y entera dentro del lienzo.
    plano = armar_plano(patron, params)
    en_plano = sorted(pp.piece.key for pp in plano.piezas)
    if en_plano != claves:
        fallas.append(f"plano A4: piezas {en_plano} != patron {claves}")
    for pp in plano.piezas:
        if not _dentro(pp.bbox, plano.canvas_w, plano.canvas_h):
            fallas.append(f"plano A4: {pp.piece.key} se sale del lienzo")
    if plano.paginas < 1:
        fallas.append("plano A4: sin paginas")

    # Plotter: cada pieza una vez y entera dentro de la hoja, sin escalar.
    hoja = armar_hoja(patron, params)
    en_hoja = sorted(pp.piece.key for pp in hoja.piezas)
    if en_hoja != claves:
        fallas.append(f"plotter: piezas {en_hoja} != patron {claves}")
    for pp in hoja.piezas:
        if not _dentro(pp.bbox, hoja.ancho_cm, hoja.alto_cm):
            fallas.append(f"plotter: {pp.piece.key} se sale de la hoja")
    if hoja.entra:
        if hoja.rollo_cm is None:
            fallas.append("plotter: entra pero no dice en que rollo")
        elif hoja.ancho_cm > hoja.rollo_cm:
            fallas.append(
                f"plotter: entra en un rollo de {hoja.rollo_cm} cm con hoja de {hoja.ancho_cm} cm"
            )
    else:
        if hoja.ancho_cm <= ROLLOS_CM[-1]:
            fallas.append(
                f"plotter: dice que no entra con hoja de {hoja.ancho_cm} cm y rollo de "
                f"{ROLLOS_CM[-1]} cm"
            )
        if hoja.ancho_necesario_cm < hoja.ancho_cm:
            fallas.append("plotter: el ancho necesario es menor que la hoja")

    # Cantidades: la hoja de armado dice lo mismo que el patron.
    armado = instrucciones(patron, params)
    if len(armado.piezas) != len(patron.pieces):
        fallas.append(
            f"armado: {len(armado.piezas)} piezas listadas y el patron tiene {len(patron.pieces)}"
        )
    for pieza in patron.pieces:
        nombre = NOMBRE_PIEZA.get(pieza.key, pieza.key.capitalize())
        dichas = [linea for linea in armado.piezas if linea.startswith(nombre)]
        if not dichas:
            fallas.append(f"armado: falta la pieza {pieza.key}")
            continue
        if not any(linea.startswith(f"{nombre} x{pieza.cut}") for linea in dichas):
            fallas.append(
                f"armado: {pieza.key} va x{pieza.cut} y la hoja dice {dichas[0]!r}"
            )

    # Bandas: el rib y la cinturilla miden el perimetro entero por su factor.
    # El lado dibujado a la mitad se cuenta dos veces y tiene que dar el largo de
    # la banda mas el embebido declarado. Una banda con la mitad del largo (D103)
    # cae aca.
    for seam in patron.seams:
        if seam.factor == 1.0:
            continue
        a = _largo(patron, seam.lado_a)
        b = _largo(patron, seam.lado_b)
        if min(a, b) <= 0.0:
            fallas.append(f"banda {seam.name}: un lado mide cero")
            continue
        entero = a * seam.factor
        if abs(entero - b - float(seam.ease_cm)) > TOLERANCIA_BANDA:
            fallas.append(
                f"banda {seam.name}: el perimetro entero mide {entero:.1f} cm, la banda "
                f"{b:.1f} cm y el embebido declarado {float(seam.ease_cm):.1f} cm"
            )

    # Medidas objetivo: lo que el molde declara tiene que cerrar contra el cuerpo.
    if not patron.objetivos:
        fallas.append("sin objetivos: el molde no declara ninguna medida contra el cuerpo")
    declarados = {obj.name for obj in patron.objetivos}
    for nombre in OBJETIVOS_OBLIGATORIOS.get(patron.familia, ()):
        if nombre not in declarados:
            fallas.append(f"objetivos: {patron.familia} no declara {nombre}")
    for obj in patron.objetivos:
        medido = medir_objetivo(patron, obj)
        if abs(medido - obj.objetivo_cm) > obj.tolerancia_cm:
            fallas.append(
                f"objetivo {obj.name}: mide {medido:.2f} y el objetivo es "
                f"{obj.objetivo_cm:.2f} cm (tol {obj.tolerancia_cm})"
            )

    return fallas


def medir(caso: Caso, patron: CortePattern, params: ParametrosCorte) -> Fila:
    """Los numeros de un caso para la tabla."""
    plano = armar_plano(patron, params)
    hoja = armar_hoja(patron, params)
    desvio = 0.0
    medidas: dict[str, float] = {}
    for obj in patron.objetivos:
        valor = medir_objetivo(patron, obj)
        medidas[obj.name] = valor
        desvio = max(desvio, abs(valor - obj.objetivo_cm))
    return Fila(
        etiqueta=caso.etiqueta,
        familia=str(caso.pedido["familia"]),
        talle=str(caso.pedido.get("talle", "M")),
        piezas=len(patron.pieces),
        paginas_a4=plano.paginas,
        plotter_ancho_cm=hoja.ancho_cm,
        plotter_alto_cm=hoja.alto_cm,
        plotter_entra=hoja.entra,
        paneles_ffbrc=paneles_ffbrc(patron),
        desvio_max_cm=desvio,
        objetivos=len(patron.objetivos),
        cadera_cm=medidas.get("cadera"),
        largo_cm=medidas.get("largo"),
    )
