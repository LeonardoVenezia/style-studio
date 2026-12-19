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
from dataclasses import dataclass, field

from engine.corte.controles import controles_geometricos
from engine.corte.geometry import P, p_dist, seg_points
from engine.corte.medidas import ParametrosCorte
from engine.corte.patron import CortePattern, Piece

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

    @property
    def ok(self) -> bool:
        return not self.issues

    def add(self, code: str, detail: str) -> None:
        self.issues.append(Issue(code, detail))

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
    return sum(x * y for x, y in zip(a, b, strict=True)) / (na * nb)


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


def _tangentes_lado(
    patron: CortePattern,
    lado: tuple[tuple[str, tuple[int, int]], ...],
    n: int = MUESTRAS_COMPUESTA,
) -> list[P]:
    """Tangentes muestreadas por largo de arco a lo largo de un lado.

    Se recorre tramo por tramo: entre dos tramos de piezas distintas el borde
    salta (las piezas se dibujan superpuestas), asi que ahi no hay tangente que
    valga y no se inventa.
    """
    tramos: list[tuple[list[P], float]] = []
    for piece_key, (i, j) in lado:
        contorno = patron.piece(piece_key).outline.closed()
        pts: list[P] = []
        for k in range(i, j):
            tramo = seg_points(contorno.segments[k], 8)
            pts.extend(tramo if not pts else tramo[1:])
        largo = 0.0
        for a, b in itertools.pairwise(pts):
            largo += ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
        tramos.append((pts, largo))
    total = sum(largo for _, largo in tramos) or 1.0
    salida: list[P] = []
    for pts, largo in tramos:
        cuantas = max(2, round(n * largo / total))
        for m in range(cuantas):
            idx = (m / (cuantas - 1)) * (len(pts) - 1)
            i0 = min(int(idx), len(pts) - 2)
            i1 = i0 + 1
            dx = pts[i1][0] - pts[i0][0]
            dy = pts[i1][1] - pts[i0][1]
            norma = (dx * dx + dy * dy) ** 0.5 or 1.0
            salida.append((dx / norma, dy / norma))
    return salida


def _remuestrear(t: list[P], n: int) -> list[P]:
    return [t[round(i * (len(t) - 1) / (n - 1))] for i in range(n)]


def _forma_compuesta(
    patron: CortePattern,
    lado_a: tuple[tuple[str, tuple[int, int]], ...],
    lado_b: tuple[tuple[str, tuple[int, int]], ...],
) -> tuple[float, float]:
    """(parecido 0..1, alineacion 0..1) comparando los dos lados punto a punto.

    MEDIDO Y NO DISCRIMINA (19-dic-2026, experiments/verificador-abierto): con
    esta comparacion, 0 de 42 sustituciones de igual largo en un lado compuesto
    se atajan, y dar vuelta el orden de los tramos de la sisa no se nota (54/54
    pasan). Una variante por tramo (minimo en vez de promedio) ataja 24 de 42,
    pero las costuras buenas llegan a 0,48 y el umbral tendria que ser 0,45:
    margen 0,03, no sirve para producir. Por eso queda apagada por defecto: una
    costura compuesta se acepta con largo y cobertura, sin comparar forma. Ese
    es el limite conocido; cubrirlo pide resolver que tramo va con cual (una
    asignacion), no un umbral.

    Con un lado de varios tramos la cuerda y el perfil del conjunto no describen
    el borde; se compara el campo de tangentes muestreado por largo de arco: al
    coser, el punto al mismo largo de un lado cae sobre el punto al mismo largo
    del otro, y ahi las tangentes tienen que ser paralelas. Se prueban las dos
    orientaciones y se toma la mejor, porque el orden en que se declaro cada
    lado no cambia el cosido.
    """
    ta = _tangentes_lado(patron, lado_a)
    tb = _tangentes_lado(patron, lado_b)
    if len(ta) < 2 or len(tb) < 2:
        return 1.0, 1.0
    n = min(len(ta), len(tb))
    a = _remuestrear(ta, n)
    b = _remuestrear(tb, n)

    def parecido(x: list[P], y: list[P]) -> float:
        return sum(abs(x[i][0] * y[i][0] + x[i][1] * y[i][1]) for i in range(len(x))) / len(x)

    forma = max(parecido(a, b), parecido(a, list(reversed(b))))
    alineacion = max(
        abs(a[0][0] * b[0][0] + a[0][1] * b[0][1]),
        abs(a[0][0] * b[-1][0] + a[0][1] * b[-1][1]),
    )
    return forma, alineacion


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
    forma_compuesta: bool = False,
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
        la = _lados_length(pattern, seam.lado_a)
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
        simple = len(seam.lado_a) == 1 and len(seam.lado_b) == 1
        medir = _forma if simple else _forma_compuesta
        if not simple and not forma_compuesta:
            medir = None
        if forma and medir is not None and abs(seam.ease_cm) <= TOL_EASE_FORMA:
            parecido, orientacion = medir(pattern, seam.lado_a, seam.lado_b)
            if parecido < UMBRAL_FORMA:
                report.add(
                    "costura_forma",
                    f"{seam.name}: los bordes no se parecen (forma {parecido:.2f} < {UMBRAL_FORMA})",
                )
            if orientacion < UMBRAL_ORIENTACION:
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
