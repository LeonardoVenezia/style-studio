"""Como se mide un objetivo declarado por un molde de corte.

Un objetivo es una medida que el molde promete cumplir contra el cuerpo: la
cintura, la cadera, el largo de la prenda. Se mide sobre la geometria dibujada,
no sobre la formula que la trazo: si el trazado cambia y la medida se va, el
control lo ve. Es el mismo criterio que el verificador aplica a las costuras.

Tres formas de medir, en `MedidaObjetivo.modo`:

- `tramo`: suma de largos de borde (una cintura, una banda), menos las pinzas
  que caen adentro, por el factor de media prenda. Es la que usa todo lo que ya
  existia.
- `ancho`: a la altura `altura_cm`, el ancho de cada pieza desde su linea
  central hasta la costura del costado; se suman las piezas y se multiplica por
  el factor de media prenda. Es la cadera: la tela que da la vuelta al cuerpo a
  esa altura. Se mide desde la linea central y no desde el borde mas salido de
  la pieza porque la curva del tiro de la espalda del pantalon sobresale hacia
  adentro de la cadera y contarla daria 2,6 cm de mas (medido en el talle M).
- `largo`: distancia vertical entre el borde de arriba (`desde_borde`) y el de
  abajo (`hasta_borde`), medida sobre la linea central de la pieza. Es el largo
  de la prenda: de la cintura al bajo en pollera y vestido, de la cintura al
  piso en pantalon.

`constante_cm` se suma al final. Existe para lo que la pieza mide de mas por
construccion y no es error: el cruce del cierre de una cinturilla, o el ancho
terminado de una cinturilla que se corta al doble.
"""

from __future__ import annotations

from engine.corte.geometry import Segment, p_dist, seg_points
from engine.corte.patron import CortePattern, MedidaObjetivo, Piece

MODOS = ("tramo", "ancho", "largo")

# Etiquetas de borde que marcan la linea central de una pieza. El centro al hilo
# doblado y el centro de una pieza cortada de a dos son la misma linea; la
# bragueta del pantalon es el centro delantero aunque lleve cierre.
ETIQUETAS_CENTRO = ("centro", "centro_doblado", "bragueta")

# Muestras por segmento para buscar el cruce de una recta con una curva. Las
# curvas del molde son suaves (desvios de 0,3 a 1 cm) y despues de muestrear se
# afina por biseccion, asi que el error queda muy por debajo del miligramo.
MUESTRAS = 256
ITERACIONES_BISECCION = 40


def medir_objetivo(patron: CortePattern, obj: MedidaObjetivo) -> float:
    """Lo que el molde mide para un objetivo, en cm."""
    if obj.modo == "tramo":
        return _tramo(patron, obj)
    if obj.modo == "ancho":
        return _ancho(patron, obj)
    if obj.modo == "largo":
        return _largo(patron, obj)
    raise ValueError(f"modo de objetivo desconocido: {obj.modo} (opciones: {', '.join(MODOS)})")


def _pares(pieza: Piece) -> list[tuple[Segment, str]]:
    """Segmentos del contorno cerrado con su etiqueta de borde."""
    segmentos = pieza.outline.closed().segments
    etiquetas = pieza.edges or ("costura",) * len(segmentos)
    return list(zip(segmentos, etiquetas, strict=True))


def _tramo(patron: CortePattern, obj: MedidaObjetivo) -> float:
    total = sum(
        patron.piece(pieza).outline.sub_outline(i, j).length() for pieza, (i, j) in obj.tramos
    )
    # Descontar pinzas: al coserlas, las patas (borde -> punta -> borde) se pliegan
    # y no forman parte del borde final.
    for pieza, indice in obj.pinzas:
        d = patron.piece(pieza).darts[indice]
        total -= 2.0 * p_dist(d.p1, d.apex)
    return total * obj.factor + obj.constante_cm


def _ancho(patron: CortePattern, obj: MedidaObjetivo) -> float:
    total = 0.0
    for pieza, _rango in obj.tramos:
        p = patron.piece(pieza)
        centro = _x_centro(p)
        cruces = _cruces(p, "costado", obj.altura_cm)
        if not cruces:
            raise ValueError(
                f"objetivo {obj.name}: {pieza} no tiene costado a la altura {obj.altura_cm:g} cm"
            )
        total += max(abs(x - centro) for x in cruces)
    return total * obj.factor + obj.constante_cm


def _largo(patron: CortePattern, obj: MedidaObjetivo) -> float:
    if len(obj.tramos) != 1:
        raise ValueError(
            f"objetivo {obj.name}: el largo se mide en una pieza, no en {len(obj.tramos)}"
        )
    pieza = patron.piece(obj.tramos[0][0])
    x = _x_centro(pieza)
    arriba = _y_borde(pieza, obj.desde_borde, x, obj.name)
    abajo = _y_borde(pieza, obj.hasta_borde, x, obj.name)
    return (abajo - arriba) * obj.factor + obj.constante_cm


def _x_centro(pieza: Piece) -> float:
    """x de la linea central de la pieza, en el marco en que esta dibujada.

    Es el borde central (centro al hilo doblado, centro de una pieza de a dos,
    bragueta) tomado en su punto mas bajo: a la altura del cuerpo esa linea ya
    esta en el lugar donde se mide. Si la pieza no declara centro, vale el grano
    de la tela cuando es vertical.
    """
    for seg, etiqueta in _pares(pieza):
        if etiqueta in ETIQUETAS_CENTRO:
            return seg.a[0] if seg.a[1] >= seg.b[1] else seg.b[0]
    if pieza.grainline is not None:
        (x0, _y0), (x1, _y1) = pieza.grainline
        if abs(x1 - x0) <= 0.1:
            return x0
    raise ValueError(f"la pieza {pieza.key} no declara linea central ni grano vertical")


def _y_borde(pieza: Piece, etiqueta: str, x: float, objetivo: str) -> float:
    """y del borde etiquetado mas cerca de la vertical `x`."""
    mejor: tuple[float, float] | None = None
    for seg, borde in _pares(pieza):
        if borde != etiqueta:
            continue
        for punto in seg_points(seg, MUESTRAS):
            distancia = abs(punto[0] - x)
            if mejor is None or distancia < mejor[0]:
                mejor = (distancia, punto[1])
    if mejor is None:
        raise ValueError(f"objetivo {objetivo}: {pieza.key} no tiene borde {etiqueta}")
    return mejor[1]


def _cruces(pieza: Piece, etiqueta: str, y: float) -> list[float]:
    """x donde los bordes etiquetados cortan la recta horizontal `y`."""
    xs: list[float] = []
    for seg, borde in _pares(pieza):
        if borde == etiqueta:
            xs.extend(_cruces_horizontales(seg, y))
    return xs


def _cruces_horizontales(seg: Segment, y: float) -> list[float]:
    """x donde el segmento corta la recta horizontal y (vacio si no la corta)."""
    salida: list[float] = []
    anterior = seg.point_at(0.0)
    da = anterior[1] - y
    for i in range(1, MUESTRAS + 1):
        t = i / MUESTRAS
        actual = seg.point_at(t)
        db = actual[1] - y
        if abs(db) < 1e-12:
            salida.append(actual[0])
        elif da * db < 0.0:
            salida.append(_biseccion_x(seg, y, (i - 1) / MUESTRAS, t, da))
        anterior, da = actual, db
    if abs(da) < 1e-12 and not salida:
        salida.append(anterior[0])
    return salida


def _biseccion_x(seg: Segment, y: float, lo: float, hi: float, da: float) -> float:
    """x del cruce, afinado por biseccion sobre el parametro del segmento."""
    for _ in range(ITERACIONES_BISECCION):
        medio = (lo + hi) / 2.0
        dm = seg.point_at(medio)[1] - y
        if (dm < 0.0) == (da < 0.0):
            lo = medio
        else:
            hi = medio
    return seg.point_at((lo + hi) / 2.0)[0]
