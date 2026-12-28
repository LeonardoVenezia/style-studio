"""Recuperar el mapa de costuras mirando solo la geometria.

El mapa que hoy declara cada prenda (`SeamPair`) dice que tramo de que pieza
se cose contra que tramo de cual. Este modulo intenta reconstruirlo sin
saber nada de prendas: solo largo de borde, forma (perfil de curvatura),
direccion y posicion relativa dentro de la pieza.

Tres pasos:
1. Candidatos: dos segmentos (o tramos) son candidatos si sus largos
   coinciden dentro de la tolerancia del verificador (0,5 cm) o si caen en
   una clase de costura que admite diferencia de largo: `ease` (una costura
   declarada con embebido chico: la copa de la manga mide hasta 1 cm mas que
   su sisa), `embebido` (el rib mide ~85 % del escote) o `fruncido` (el volado
   mide ~1,5 veces el tramo contra el que se frunce).

   La clase `ease` esta medida y NO se usa por defecto: cuando la copa pasa a
   medir sisa + 1 cm (D115), la ventana de 1 cm deja de distinguir la sisa de la
   espalda de la delantera. La copa de la espalda prefiere la sisa delantera
   (puntaje 0,893) antes que la suya (0,882), y el par cruzado esta a 0,58 cm,
   adentro de la ventana. Con la ventana prendida la cobertura sube de 122 a 123
   de 270 componentes (una sola) y las fusiones de 50 a 53: no recupera las 42 de
   copa_sisa y ensucia el resto. Recuperarlas pide saber cual de los dos bordes
   lleva la ease, que es conocimiento de la prenda, no geometria.
2. Emparejamiento: cada segmento se cose a lo sumo una vez. Se elige por
   puntaje (largo, forma, direccion, altura en la pieza).
3. Uniones: los segmentos que quedaron sueltos se explican juntando 2 o 3
   contra uno (la copa de la manga contra la sisa entera, el escote contra
   el rib).

Lo que el recuperador NO ve: nombres de costura, etiquetas de borde
(`edges`), objetivos de medida, ni el talle.
"""

from __future__ import annotations

import itertools
from collections import Counter
from dataclasses import dataclass

from engine.corte.geometry import P
from engine.corte.patron import CortePattern, SeamPair

TOL = 0.5  # la misma tolerancia que usa `verificar`
MAX_SEGMENTOS = 3  # rango maximo de un tramo, como los que usa el motor hoy
MUESTRAS = 9
RATIOS = {"embebido": (0.84, 0.86), "fruncido": (0.655, 0.680)}
# La ease es una diferencia absoluta y de una sola mano: el lado que sobra va en
# `lado_a` y sobra hasta EASE_MAX. Una ventana simetrica aceptaria una copa mas
# corta que su sisa, que es lo contrario de lo que la costura declara.
EASE_MAX = 1.0
# Por que se cae una costura declarada, contado por separado: `no_cierra` es que sus
# largos no entran en la ease declarada; `tramo_inexistente` es que el borde no
# aparece con esos indices. Sin separarlos, las dos se leen como "la geometria no la
# encontro", que es otra cosa.
DESCARTES: Counter[str] = Counter()
UMBRAL = 0.55  # puntaje minimo para aceptar un par


@dataclass(frozen=True)
class Tramo:
    pieza: str
    i: int
    j: int
    largo: float
    perfil: tuple[float, ...]  # curvatura con signo, muestreada y normalizada
    dirx: float
    diry: float
    yfrac: float
    xfrac: float
    extremos: tuple[P, P]

    @property
    def clave(self) -> tuple[str, int, int]:
        return (self.pieza, self.i, self.j)

    @property
    def segmentos(self) -> tuple[int, ...]:
        return tuple(range(self.i, self.j))


def _perfil(pts: list[P], muestras: int = MUESTRAS) -> tuple[float, ...]:
    """Curvatura con signo a lo largo de la polilinea, normalizada."""
    if len(pts) < 3:
        return (0.0,) * (muestras - 1)
    largos = [((pts[k + 1][0] - pts[k][0]) ** 2 + (pts[k + 1][1] - pts[k][1]) ** 2) ** 0.5 for k in range(len(pts) - 1)]
    total = sum(largos) or 1.0
    valores: list[float] = []
    acumulado = 0.0
    objetivo = 0
    for k in range(len(pts) - 1):
        acumulado += largos[k]
        if objetivo < muestras - 1 and acumulado >= total * (objetivo + 1) / (muestras - 1):
            objetivo += 1
        v1 = (pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]) if k > 0 else (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
        v2 = (pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1])
        cross = v1[0] * v2[1] - v1[1] * v2[0]
        valores.append(cross)
    # remuestreo simple por promedio de bloques
    n = len(valores)
    salida = []
    for m in range(muestras - 1):
        a = int(m * n / (muestras - 1))
        b = max(a + 1, int((m + 1) * n / (muestras - 1)))
        salida.append(sum(valores[a:b]) / (b - a))
    norma = max(1e-9, sum(abs(v) for v in salida))
    return tuple(v / norma for v in salida)


def _similitud_perfil(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    """Coseno entre el perfil de a y el de b recorrido al reves y con signo opuesto.

    Al coser, los dos bordes se recorren en sentidos contrarios: la curva
    tiene que "cerrar" como imagen espejada. Dos bordes rectos se parecen
    (1,0); uno recto contra uno curvo, no (0,0).
    """
    if not a or not b or len(a) != len(b):
        return 0.0
    na = sum(x * x for x in a) ** 0.5
    nb = sum(x * x for x in b) ** 0.5
    if na < 1e-6 and nb < 1e-6:
        return 1.0
    if na < 1e-6 or nb < 1e-6:
        return 0.0
    br = tuple(-x for x in reversed(b))
    return sum(x * y for x, y in zip(a, br, strict=True)) / (na * nb)


def tramos(patron: CortePattern, max_segmentos: int = MAX_SEGMENTOS) -> list[Tramo]:
    salida: list[Tramo] = []
    for pieza in patron.pieces:
        contorno = pieza.outline.closed()
        segs = contorno.segments
        pts_todo = contorno.points(n=8)
        xs = [p[0] for p in pts_todo]
        ys = [p[1] for p in pts_todo]
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        ancho = max(x1 - x0, 1e-9)
        alto = max(y1 - y0, 1e-9)
        for i in range(len(segs)):
            for j in range(i + 1, min(len(segs), i + max_segmentos) + 1):
                sub = contorno.sub_outline(i, j)
                largo = sub.length()
                if largo < 0.5:
                    continue
                pol = sub.points(n=12)
                a, b = pol[0], pol[-1]
                dx, dy = b[0] - a[0], b[1] - a[1]
                n = (dx * dx + dy * dy) ** 0.5 or 1.0
                mx = sum(p[0] for p in pol) / len(pol)
                my = sum(p[1] for p in pol) / len(pol)
                salida.append(
                    Tramo(
                        pieza=pieza.key,
                        i=i,
                        j=j,
                        largo=largo,
                        perfil=_perfil(pol),
                        dirx=dx / n,
                        diry=dy / n,
                        yfrac=(my - y0) / alto,
                        xfrac=(mx - x0) / ancho,
                        extremos=(a, b),
                    )
                )
    return salida


def clase_de(a: Tramo, b: Tramo, clases: tuple[str, ...]) -> str | None:
    hi, lo = max(a.largo, b.largo), min(a.largo, b.largo)
    if hi - lo <= TOL:
        return "igual"
    ratio = lo / hi
    for nombre in clases:
        if nombre == "igual":
            continue
        if nombre == "ease":
            # Diferencia chica y en una sola direccion: `a` es el lado que sobra y
            # sobra hasta EASE_MAX. Nunca se admite un `a` mas corto que `b`, que
            # seria declarar una copa mas corta que su sisa.
            if TOL < a.largo - b.largo <= EASE_MAX:
                return nombre
            continue
        r0, r1 = RATIOS[nombre]
        if r0 <= ratio <= r1:
            return nombre
    return None


def puntaje(a: Tramo, b: Tramo, clase: str = "igual") -> float:
    hi = max(a.largo, b.largo)
    s_largo = 1.0 - (hi - min(a.largo, b.largo)) / hi
    s_forma = (_similitud_perfil(a.perfil, b.perfil) + 1.0) / 2.0
    s_dir = abs(a.dirx * b.dirx + a.diry * b.diry)
    s_pos = 1.0 - min(1.0, abs(a.yfrac - b.yfrac))
    base = 0.45 * s_largo + 0.35 * s_forma + 0.10 * s_dir + 0.10 * s_pos
    # Un largo igual gana siempre a una clase con diferencia permitida: si no,
    # una coincidencia de ratio (38,4 contra 60,5 = 0,63) le roba el par bueno.
    # Entre dos pares igual de buenos gana el que explica mas borde: asi la
    # costura entera (3 tramos) le gana a un pedazo suelto de la misma costura.
    # Coser un borde con otro de la misma pieza es raro (tubo de manga, anillo
    # del cuello): se prefiere entre piezas salvo que no haya nada mejor.
    base -= 0.08 if a.pieza == b.pieza else 0.0
    return base + (0.2 if clase == "igual" else 0.0) + 1e-4 * (a.largo + b.largo)


def _tocan(a: Tramo, b: Tramo) -> bool:
    """Tramos que comparten un vertice no se cosen entre si.

    Cubre los segmentos contiguos y las dos patas de una pinza, que se
    juntan en la punta.
    """
    if a.pieza != b.pieza:
        return False  # las piezas se dibujan superpuestas: coincidir no dice nada
    for p in a.extremos:
        for q in b.extremos:
            if abs(p[0] - q[0]) < 1e-6 and abs(p[1] - q[1]) < 1e-6:
                return True
    return False


def _misma_pieza_plausible(a: Tramo, b: Tramo) -> bool:
    """Dentro de una misma pieza solo se cose un borde con su opuesto.

    Es el caso del tubo de la manga, el anillo del cuello y el costado del
    volado: dos bordes paralelos que se recorren en sentidos contrarios.
    """
    if a.pieza != b.pieza:
        return True
    return a.dirx * b.dirx + a.diry * b.diry <= -0.5


def _candidatos(ts: list[Tramo], clases: tuple[str, ...]) -> list[tuple[float, Tramo, Tramo, str]]:
    pares = []
    for a, b in itertools.combinations(ts, 2):
        if a.pieza == b.pieza and (a.i < b.j and b.i < a.j):
            continue  # se pisan
        if _tocan(a, b):
            continue
        if not _misma_pieza_plausible(a, b):
            continue
        if "ease" in clases and a.largo < b.largo:
            # El lado que sobra tiene que quedar en `a`: la ease se declara positiva.
            a, b = b, a
        clase = clase_de(a, b, clases)
        if clase is None:
            continue
        p = puntaje(a, b, clase)
        if p < UMBRAL:
            continue
        pares.append((p, a, b, clase))
    return pares


def _claves(t: Tramo) -> set[tuple[str, int]]:
    return {(t.pieza, s) for s in t.segmentos}


def emparejar(
    pares: list[tuple[float, Tramo, Tramo, str]], ya_usados: set[tuple[str, int]] | None = None
) -> list[tuple[float, Tramo, Tramo, str]]:
    """Emparejamiento por "mejor mutuo": un par se acepta solo si cada lado es
    el mejor candidato del otro entre los segmentos que quedan libres.

    Es mas conservador que tomar el puntaje mas alto de la lista: corta las
    coincidencias de largo entre bordes rectos que no tienen nada que ver.
    """
    usados: set[tuple[str, int]] = set(ya_usados or ())
    elegidos: list[tuple[float, Tramo, Tramo, str]] = []
    while True:
        libres = [p for p in pares if not (_claves(p[1]) & usados or _claves(p[2]) & usados)]
        if not libres:
            break
        mejor: dict[tuple[str, int], tuple[float, int]] = {}
        for idx, (sc, a, b, _) in enumerate(libres):
            for clave in _claves(a) | _claves(b):
                if clave not in mejor or sc > mejor[clave][0]:
                    mejor[clave] = (sc, idx)
        mutuos = [
            idx
            for idx, (sc, a, b, _) in enumerate(libres)
            if all(mejor[c][1] == idx for c in _claves(a) | _claves(b))
        ]
        if not mutuos:
            break
        idx = max(mutuos, key=lambda i: libres[i][0])
        sc, a, b, clase = libres[idx]
        usados |= _claves(a) | _claves(b)
        elegidos.append((sc, a, b, clase))
    return elegidos


def juntar(
    ts: list[Tramo], elegidos: list[tuple[float, Tramo, Tramo, str]], clases: tuple[str, ...]
) -> list[tuple[Tramo, list[Tramo], str]]:
    """Explica los segmentos sueltos juntando 2 o 3 tramos contra uno."""
    usados: set[tuple[str, int]] = set()
    for _, a, b, _ in elegidos:
        usados |= {(a.pieza, s) for s in a.segmentos}
        usados |= {(b.pieza, s) for s in b.segmentos}
    sueltos = [t for t in ts if not ({(t.pieza, s) for s in t.segmentos} & usados)]
    uniones: list[tuple[Tramo, list[Tramo], str]] = []
    tomados: set[tuple[str, int]] = set()
    for grande in sorted(sueltos, key=lambda t: -t.largo):
        if (grande.pieza, grande.i) in tomados:
            continue
        opciones = [
            t
            for t in sueltos
            if t.clave != grande.clave
            and not ({(t.pieza, s) for s in t.segmentos} & tomados)
            and not (t.pieza == grande.pieza and t.i < grande.j and grande.i < t.j)
        ]
        mejor: tuple[float, list[Tramo], str] | None = None
        for n in (2,):
            for grupo in itertools.combinations(opciones, n):
                suma = sum(t.largo for t in grupo)
                hi, lo = max(suma, grande.largo), min(suma, grande.largo)
                if hi - lo <= TOL:
                    clase = "igual"
                else:
                    ratio = lo / hi
                    clase = ""
                    for nombre in clases:
                        if nombre not in ("embebido",):
                            continue
                        r0, r1 = RATIOS[nombre]
                        if r0 <= ratio <= r1:
                            clase = nombre
                            break
                    if not clase:
                        continue
                    if len({t.pieza for t in grupo}) < 2:
                        continue  # la union 1:2 es entre piezas (escote de espalda + delantera)
                dif = hi - lo
                if mejor is None or dif < mejor[0]:
                    mejor = (dif, list(grupo), clase)
        if mejor is not None:
            _, grupo, clase = mejor
            uniones.append((grande, grupo, clase))
            tomados |= {(grande.pieza, s) for s in grande.segmentos}
            for t in grupo:
                tomados |= {(t.pieza, s) for s in t.segmentos}
    return uniones


def _pares_declarados(
    ts: list[Tramo], declaradas: tuple[SeamPair, ...] | None
) -> list[tuple[Tramo, Tramo, float]]:
    """Pares que fija la declaracion: las costuras que declaran ease.

    Cuando el molde es nuestro, el motor ya sabe cual de los dos bordes lleva la
    ease (la copa, no la sisa). Eso es lo que la geometria sola no puede ver: en
    un molde ajeno, la ventana que admite el par bueno admite tambien el cruzado.
    """
    indice = {(t.pieza, t.i, t.j): t for t in ts}
    fijos: list[tuple[Tramo, Tramo, float]] = []
    for s in declaradas or ():
        if s.ease_cm <= TOL:
            continue
        if len(s.lado_a) != 1 or len(s.lado_b) != 1:
            # La costura declarada tiene varios tramos de un lado (escote contra rib,
            # volado fruncido): no es un par de tramos y no se consulta aca.
            DESCARTES["varios_tramos"] += 1
            continue
        (ka, ra), (kb, rb) = s.lado_a[0], s.lado_b[0]
        a = indice.get((ka, ra[0], ra[1]))
        b = indice.get((kb, rb[0], rb[1]))
        if a is None or b is None:
            # El tramo declarado no existe con esos indices: el borde se partio
            # distinto al construir el tramo.
            DESCARTES["tramo_inexistente"] += 1
            continue
        # No se busca: se consulta. El par lo dice el mapa; lo unico que se
        # comprueba es que sus largos entren en la ease declarada.
        if abs(a.largo - b.largo - s.ease_cm) > TOL:
            DESCARTES["no_cierra"] += 1
            continue
        fijos.append((a, b, s.ease_cm))
    return fijos


def recuperar(
    patron: CortePattern,
    clases: tuple[str, ...] = ("igual", "embebido", "fruncido"),
    declaradas: tuple[SeamPair, ...] | None = None,
) -> tuple[SeamPair, ...]:
    """Mapa de costuras reconstruido por geometria.

    Con `declaradas`, las costuras que declaran ease se fijan por declaracion y el
    resto se sigue recuperando por geometria. Sin `declaradas` es geometria pura.
    """
    ts = tramos(patron)
    fijos = _pares_declarados(ts, declaradas)
    ya_usados: set[tuple[str, int]] = set()
    for a, b, _ in fijos:
        ya_usados |= _claves(a) | _claves(b)
    elegidos = emparejar(_candidatos(ts, clases), ya_usados)
    costuras: list[SeamPair] = []
    for k, (a, b, ease) in enumerate(fijos):
        costuras.append(
            SeamPair(
                name=f"d{k:02d}_declarada",
                lado_a=((a.pieza, (a.i, a.j)),),
                lado_b=((b.pieza, (b.i, b.j)),),
                ease_cm=ease,
            )
        )
    for k, (_, a, b, clase) in enumerate(elegidos):
        if clase == "ease" and a.largo < b.largo:
            # El que sobra va en `lado_a`: la ease se declara positiva, del lado
            # que sobra, no repartida para los dos lados.
            a, b = b, a
        ease = 0.0 if clase == "igual" else a.largo - b.largo
        costuras.append(
            SeamPair(
                name=f"g{k:02d}_{clase}",
                lado_a=((a.pieza, (a.i, a.j)),),
                lado_b=((b.pieza, (b.i, b.j)),),
                ease_cm=ease,
            )
        )
    return tuple(costuras)
