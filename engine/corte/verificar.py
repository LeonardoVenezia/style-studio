"""Verificador geometrico de patrones de corte.

Regla del proyecto: ningun patron se entrega si la verificacion falla
(equivalente del simulador de puntos para corte y confeccion).

Comprueba:
- cada pieza es un contorno cerrado con area positiva;
- las costuras que se cosen entre si miden lo mismo dentro de la tolerancia
  (o difieren exactamente en el embebido declarado);
- las medidas objetivo (cintura, busto, ...) cierran contra el objetivo
  dentro de tolerancia, descontando las pinzas.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable
from dataclasses import dataclass, field

from engine.corte.controles import controles_geometricos
from engine.corte.geometry import P, p_dist, seg_points
from engine.corte.medidas import ParametrosCorte
from engine.corte.patron import CortePattern, Piece, SeamPair

TOLERANCIA_COSTURA = 0.5
# Forma de la costura: ademas del largo, los dos bordes tienen que parecerse.
# Un borde recto cuenta como "sin curvatura"; dos rectos se parecen.
UMBRAL_FORMA = 0.5  # coseno minimo entre los perfiles de curvatura
UMBRAL_ORIENTACION = 0.5  # las tangentes de los extremos van en sentidos contrarios
TOL_EASE_FORMA = 0.5  # con embebido declarado mas grande, la forma cambia a proposito
MUESTRAS_FORMA = 9
MUESTRAS_COMPUESTA = 24  # muestras por largo de arco cuando un lado tiene varios tramos


@dataclass(frozen=True)
class Issue:
    code: str
    detail: str


@dataclass
class CorteReport:
    issues: list[Issue] = field(default_factory=list)
    # Controles que no se pudieron aplicar y por que. No son fallos: el molde puede
    # estar bien, pero queda dicho que ese control no lo cubre (limite conocido).
    no_aplicables: list[Issue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues

    def add(self, code: str, detail: str) -> None:
        self.issues.append(Issue(code, detail))

    def no_aplica(self, code: str, detail: str) -> None:
        self.no_aplicables.append(Issue(code, detail))

    def raise_if_failed(self) -> None:
        if self.issues:
            msgs = "; ".join(f"{i.code}: {i.detail}" for i in self.issues)
            raise ValueError(f"patron de corte invalido: {msgs}")


def _area(piece: Piece) -> float:
    pts = piece.outline.closed().points(n=16)
    area = 0.0
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        area += x0 * y1 - x1 * y0
    return abs(area) / 2.0


def _tramo_length(pattern: CortePattern, piece_key: str, rango: tuple[int, int]) -> float:
    piece = pattern.piece(piece_key)
    i, j = rango
    segs = piece.outline.segments
    if not (0 <= i < j <= len(segs)):
        raise ValueError(f"rango invalido {rango} en pieza {piece_key} ({len(segs)} segmentos)")
    return piece.outline.sub_outline(i, j).length()


def _lados_length(pattern: CortePattern, lados: tuple[tuple[str, tuple[int, int]], ...]) -> float:
    return sum(_tramo_length(pattern, k, r) for k, r in lados)


def _polilinea(patron: CortePattern, lado: tuple[tuple[str, tuple[int, int]], ...]) -> list[P]:
    """Puntos del lado, recorridos en el orden en que se declaro."""
    pts: list[P] = []
    for piece_key, (i, j) in lado:
        contorno = patron.piece(piece_key).outline.closed()
        for k in range(i, j):
            tramo = seg_points(contorno.segments[k], 12)
            pts.extend(tramo if not pts else tramo[1:])
    return pts


def _perfil(pts: list[P]) -> tuple[tuple[float, ...], bool]:
    """Curvatura con signo a lo largo del borde, normalizada. Devuelve si es recto."""
    if len(pts) < 3:
        return (0.0,) * (MUESTRAS_FORMA - 1), True
    valores: list[float] = []
    for k in range(1, len(pts) - 1):
        v1 = (pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1])
        v2 = (pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1])
        valores.append(v1[0] * v2[1] - v1[1] * v2[0])
    n = len(valores)
    bloques: list[float] = []
    for m in range(MUESTRAS_FORMA - 1):
        a = int(m * n / (MUESTRAS_FORMA - 1))
        b = max(a + 1, int((m + 1) * n / (MUESTRAS_FORMA - 1)))
        bloques.append(sum(valores[a:b]) / (b - a))
    escala = sum(abs(v) for v in bloques)
    if escala < 1e-4:  # recto: el ruido de coma flotante no es curvatura
        return (0.0,) * (MUESTRAS_FORMA - 1), True
    return tuple(v / escala for v in bloques), False


def _cos(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    na = sum(x * x for x in a) ** 0.5
    nb = sum(x * x for x in b) ** 0.5
    if na < 1e-9 or nb < 1e-9:
        return 0.0
    producto = 0.0
    for x, y in zip(a, b, strict=True):
        producto += float(x) * float(y)
    return float(producto / (na * nb))


def _cuerda(pts: list[P]) -> P:
    """Direccion de la cuerda del borde (de punta a punta)."""
    dx = pts[-1][0] - pts[0][0]
    dy = pts[-1][1] - pts[0][1]
    n = (dx * dx + dy * dy) ** 0.5 or 1.0
    return (dx / n, dy / n)


def _forma(
    patron: CortePattern,
    lado_a: tuple[tuple[str, tuple[int, int]], ...],
    lado_b: tuple[tuple[str, tuple[int, int]], ...],
) -> tuple[float, float]:
    """(parecido de forma 0..1, alineacion 0..1) entre los dos lados.

    La forma se compara en valor absoluto y en las dos orientaciones: las
    piezas espejadas invierten el signo de la curvatura, asi que el signo no
    dice nada por si solo. La alineacion compara la direccion de las cuerdas:
    dos bordes paralelos se pueden coser; uno vertical con uno horizontal, no.
    """
    pa, recto_a = _perfil(_polilinea(patron, lado_a))
    pb, recto_b = _perfil(_polilinea(patron, lado_b))
    if recto_a and recto_b:
        forma = 1.0
    elif recto_a or recto_b:
        forma = 0.0
    else:
        reverso = tuple(-x for x in reversed(pb))
        forma = max(abs(_cos(pa, pb)), abs(_cos(pa, reverso)))
    # Alineacion: los dos bordes tienen que ir en la misma direccion (o en la
    # espejada, que para el caso da lo mismo). Un borde vertical no se cose con
    # uno horizontal: la pieza habria que rotarla.
    ca = _cuerda(_polilinea(patron, lado_a))
    cb = _cuerda(_polilinea(patron, lado_b))
    alineacion = abs(ca[0] * cb[0] + ca[1] * cb[1])
    return forma, alineacion


def _tramos_polilinea(
    patron: CortePattern, lado: tuple[tuple[str, tuple[int, int]], ...]
) -> list[tuple[list[P], float]]:
    """Cada tramo del lado como polilinea, con su largo.

    No se concatenan: entre dos tramos de piezas distintas el borde salta (las
    piezas se dibujan superpuestas) y no hay continuidad que comparar.
    """
    out: list[tuple[list[P], float]] = []
    for piece_key, (i, j) in lado:
        contorno = patron.piece(piece_key).outline.closed()
        pts: list[P] = []
        for k in range(i, j):
            tramo = seg_points(contorno.segments[k], 12)
            pts.extend(tramo if not pts else tramo[1:])
        largo = 0.0
        for a, b in itertools.pairwise(pts):
            largo += ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
        out.append((pts, largo))
    return out


def _grupo_puntos(
    tramos: list[tuple[list[P], float]], i: int, j: int, muestras: int = 10
) -> list[P]:
    """Puntos muestreados por largo sobre los tramos i..j-1, sin unirlos."""
    sub = tramos[i:j]
    total = sum(largo for _, largo in sub) or 1.0
    out: list[P] = []
    for pts, largo in sub:
        k = max(2, round(muestras * largo / total))
        for m in range(k):
            idx = (m / (k - 1)) * (len(pts) - 1)
            i0 = min(int(idx), len(pts) - 2)
            f = idx - i0
            out.append(
                (
                    pts[i0][0] + f * (pts[i0 + 1][0] - pts[i0][0]),
                    pts[i0][1] + f * (pts[i0 + 1][1] - pts[i0][1]),
                )
            )
    return out


def _parecido_puntos(a: list[P], b: list[P]) -> float:
    """Parecido de forma entre dos polilineas (0..1), en las dos orientaciones."""
    pa, recto_a = _perfil(a)
    pb, recto_b = _perfil(b)
    if recto_a and recto_b:
        return 1.0
    if recto_a or recto_b:
        return 0.0
    reverso = tuple(-x for x in reversed(pb))
    return max(abs(_cos(pa, pb)), abs(_cos(pa, reverso)))


def _asignar(
    tramos_a: list[tuple[list[P], float]], tramos_b: list[tuple[list[P], float]]
) -> tuple[float, float, list[tuple[int, int, int]]] | None:
    """Que tramo de un lado va con que tramo del otro, en orden.

    Recorre A de punta a punta y para cada tramo elige el grupo de 1 o 2 tramos
    de B (desde donde quedo) cuyo largo coincide y cuya forma se parece mas. Si
    no hay forma de cubrir B entero, no hay asignacion: la costura no cierra y
    el verificador la rechaza.

    Devuelve (peor parecido, peor alineacion, camino) donde el camino es
    [(tramo de A, desde en B, hasta en B), ...]: eso es el orden de costura.
    """
    la = [largo for _, largo in tramos_a]
    lb = [largo for _, largo in tramos_b]
    j = 0
    peor = 1.0
    peor_orient = 1.0
    camino: list[tuple[int, int, int]] = []
    for i in range(len(tramos_a)):
        mejor: tuple[float, int] | None = None
        for cuantos in (1, 2):
            if j + cuantos > len(tramos_b):
                continue
            sa = la[i]
            sb = sum(lb[j : j + cuantos])
            if abs(sa - sb) > max(TOLERANCIA_COSTURA, 0.05 * max(sa, sb)):
                continue
            pa = _grupo_puntos(tramos_a, i, i + 1)
            pb = _grupo_puntos(tramos_b, j, j + cuantos)
            parecido = _parecido_puntos(pa, pb)
            if mejor is None or parecido > mejor[0]:
                mejor = (parecido, cuantos)
        if mejor is None:
            return None
        parecido, cuantos = mejor
        pa = _grupo_puntos(tramos_a, i, i + 1)
        pb = _grupo_puntos(tramos_b, j, j + cuantos)
        ca, cb = _cuerda(pa), _cuerda(pb)
        orient = abs(ca[0] * cb[0] + ca[1] * cb[1])
        peor = min(peor, parecido)
        peor_orient = min(peor_orient, orient)
        camino.append((i, j, j + cuantos))
        j += cuantos
    if j != len(tramos_b):
        return None
    return peor, peor_orient, camino


def _invertir(tramos: list[tuple[list[P], float]]) -> list[tuple[list[P], float]]:
    return [(list(reversed(pts)), largo) for pts, largo in reversed(tramos)]


def _forma_por_tramo(
    patron: CortePattern,
    lado_a: tuple[tuple[str, tuple[int, int]], ...],
    lado_b: tuple[tuple[str, tuple[int, int]], ...],
) -> tuple[float, float]:
    """Forma de una costura con un lado compuesto: se compara tramo contra tramo.

    No alcanza con comparar puntos al mismo largo (un tramo mal puesto entre
    cinco se diluye en el promedio): hay que resolver que tramo va con cual. Se
    prueban las dos orientaciones y se toma la mejor asignacion. Sin asignacion
    posible, la costura no cierra: (0, 0).
    """
    ta = _tramos_polilinea(patron, lado_a)
    tb = _tramos_polilinea(patron, lado_b)
    if not ta or not tb:
        return 1.0, 1.0
    opciones = [r for r in (_asignar(ta, tb), _asignar(ta, _invertir(tb))) if r is not None]
    if not opciones:
        return 0.0, 0.0
    mejor = max(opciones, key=lambda r: r[0])
    # La alineacion por cuerdas no aplica aca: la cuerda de un tramo de la copa y
    # la de un trozo de sisa no describen la misma cosa. La forma ya lo cubre.
    return mejor[0], 1.0


Orden = list[tuple[tuple[str, tuple[int, int]], tuple[tuple[str, tuple[int, int]], ...]]]


def orden_de_costura_con_sentido(
    patron: CortePattern, costura: SeamPair
) -> tuple[Orden, bool] | None:
    """Orden de costura y si el lado B corre al reves que el A.

    `invertido` es lo que necesita quien cose o simula para emparejar por largo y
    no por altura: el lado B se recorre desde su final hacia su principio. Se
    prueba primero sin invertir y despues invirtiendo; la asignacion que cierra
    es la que vale, y ahora se devuelve cual fue en vez de descartarla.
    """
    ta = _tramos_polilinea(patron, costura.lado_a)
    tb = _tramos_polilinea(patron, costura.lado_b)
    for invertido in (False, True):
        base = _invertir(tb) if invertido else tb
        r = _asignar(ta, base)
        if r is None:
            continue
        _, _, camino = r
        pares: Orden = []
        for i, j0, j1 in camino:
            pares.append((costura.lado_a[i], tuple(costura.lado_b[j] for j in range(j0, j1))))
        return pares, invertido
    return None


def orden_de_costura(patron: CortePattern, costura: SeamPair) -> Orden | None:
    """Orden de costura: que tramo va con que tramo.

    Es la salida que necesita el carril de simulacion para ubicar las piezas
    antes de vestir (que tramo de la copa se cose contra que tramo de la sisa y
    en que orden). Se calcula con la misma asignacion que usa el verificador.
    Devuelve None si la costura no admite una asignacion.
    """
    con_sentido = orden_de_costura_con_sentido(patron, costura)
    return None if con_sentido is None else con_sentido[0]


def _tramos_cubiertos(
    pattern: CortePattern,
) -> tuple[dict[tuple[str, int], str], dict[tuple[str, int], str]]:
    """Que segmento esta cosido (y por que costura) y cual declarado libre."""
    cosidos: dict[tuple[str, int], str] = {}
    for seam in pattern.seams:
        for lado in (seam.lado_a, seam.lado_b):
            for piece_key, (i, j) in lado:
                for s in range(i, j):
                    cosidos.setdefault((piece_key, s), seam.name)
    libres: dict[tuple[str, int], str] = {}
    for piece_key, (i, j) in pattern.libres:
        for s in range(i, j):
            libres.setdefault((piece_key, s), "libre")
    return cosidos, libres


def _cobertura(pattern: CortePattern, report: CorteReport) -> None:
    """Cada borde se cose una vez o se declara libre.

    Es la invariante que convierte "falta una costura" en un error: si un
    borde no esta ni cosido ni declarado libre, el mapa esta incompleto.
    No sabe nada de prendas: solo cuenta segmentos.
    """
    cosidos, libres = _tramos_cubiertos(pattern)
    for piece in pattern.pieces:
        segmentos = len(piece.outline.closed().segments)
        for s in range(segmentos):
            clave = (piece.key, s)
            etiqueta = piece.edges[s] if piece.edges else "?"
            if clave in cosidos and clave in libres:
                report.add(
                    "borde_dos_veces",
                    f"{piece.key}[{s}] ({etiqueta}): cosido en {cosidos[clave]} y declarado libre",
                )
            elif clave not in cosidos and clave not in libres:
                report.add(
                    "borde_sin_declarar",
                    f"{piece.key}[{s}] ({etiqueta}): no esta cosido ni declarado libre",
                )


def verificar(
    pattern: CortePattern,
    tol_costura: float = TOLERANCIA_COSTURA,
    params: ParametrosCorte | None = None,
    geometria: bool = True,
    cobertura: bool = True,
    forma: bool = True,
    forma_compuesta: bool = True,
) -> CorteReport:
    report = CorteReport()

    if cobertura:
        _cobertura(pattern, report)

    for piece in pattern.pieces:
        if not piece.outline.is_closed(tol=1e-4):
            report.add("pieza_abierta", f"{piece.key}: el contorno no cierra")
        area = _area(piece)
        if area < 1.0:
            report.add("pieza_degenerada", f"{piece.key}: area {area:.2f} cm2")
        for d in piece.darts:
            ancho = p_dist(d.p1, d.p2)
            if ancho <= 0.0:
                report.add("pinza_degenerada", f"{piece.key}: pinza de ancho {ancho:.2f}")

    for seam in pattern.seams:
        la = _lados_length(pattern, seam.lado_a) * seam.factor
        lb = _lados_length(pattern, seam.lado_b)
        diff = la - lb - seam.ease_cm
        if abs(diff) > tol_costura:
            report.add(
                "costura_desigual",
                f"{seam.name}: {la:.2f} vs {lb:.2f} cm (ease {seam.ease_cm}, "
                f"dif {diff:+.2f} > {tol_costura})",
            )
        # Dos bordes del mismo largo pueden ser cualquier cosa: si el embebido
        # declarado no explica la diferencia, la forma y la orientacion tienen
        # que coincidir. Es lo que separa "este borde va con este" de "miden
        # parecido".
        # DECISION: con un lado compuesto (la sisa son dos tramos de dos piezas,
        # la cintura cinco, el fruncido dos) el control de forma NO se aplica.
        # El motivo: la cuerda y el perfil de un borde compuesto no describen
        # nada (la cuerda de "espalda + delantera" atraviesa el cuerpo y no la
        # direccion del borde), asi que aplicarlo rechazaria costuras buenas.
        # No es un pendiente ni un atajo: es el alcance del control. Para
        # cubrirlas habria que comparar tramo contra tramo, que es otro trabajo.
        # Costura simple: perfil del borde entero. Costura con un lado compuesto
        # (la sisa son dos tramos de dos piezas, la cintura cinco): se resuelve
        # que tramo va con cual y se compara tramo contra tramo. Sin asignacion
        # posible, la costura no cierra.
        if seam.espejo:
            # Una pieza contra su espejo: el borde es el mismo de los dos lados, asi
            # que la forma y la direccion no dicen nada (el espejo invierte el
            # sentido a proposito). El largo ya se controlo arriba y tiene que dar
            # igual por construccion.
            continue
        simple = len(seam.lado_a) == 1 and len(seam.lado_b) == 1
        medir: Callable[
            [
                CortePattern,
                tuple[tuple[str, tuple[int, int]], ...],
                tuple[tuple[str, tuple[int, int]], ...],
            ],
            tuple[float, float],
        ] | None = _forma if simple else _forma_por_tramo
        if not simple and not forma_compuesta:
            medir = None
        if forma and medir is not None and abs(seam.ease_cm) <= TOL_EASE_FORMA:
            parecido, orientacion = medir(pattern, seam.lado_a, seam.lado_b)
            if parecido < UMBRAL_FORMA:
                report.add(
                    "costura_forma",
                    f"{seam.name}: los bordes no se parecen (forma {parecido:.2f} < {UMBRAL_FORMA})",
                )
            if seam.sin_direccion is None and orientacion < UMBRAL_ORIENTACION:
                report.add(
                    "costura_direccion",
                    f"{seam.name}: los bordes no van en la misma direccion "
                    f"({orientacion:.2f} < {UMBRAL_ORIENTACION})",
                )

    for obj in pattern.objetivos:
        total = _lados_length(pattern, obj.tramos)
        # Descontar pinzas: al coserla, las patas (borde->punta->borde) se
        # pliegan y no forman parte del borde final.
        for piece_key, dart_idx in obj.pinzas:
            piece = pattern.piece(piece_key)
            d = piece.darts[dart_idx]
            total -= 2.0 * p_dist(d.p1, d.apex)
        medida = total * obj.factor
        if abs(medida - obj.objetivo_cm) > obj.tolerancia_cm:
            report.add(
                "medida_fuera",
                f"{obj.name}: {medida:.2f} vs objetivo {obj.objetivo_cm:.2f} cm "
                f"(tol {obj.tolerancia_cm})",
            )

    if geometria:
        controles_geometricos(pattern, report, params)
    return report
