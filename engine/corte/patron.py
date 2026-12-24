"""Modelo de un patron de corte: piezas, pinzas, costuras a verificar.

A diferencia del motor de tejido (grilla de puntos), un patron de corte es
un conjunto de piezas 2D (paneles de tela) con su contorno, pinzas, piques
y hilo de tela. La "simulacion" es la verificacion geometrica: costuras que
se cosen entre si deben medir lo mismo (o la diferencia declarada para
embeber), y las circunferencias del patron deben cerrar contra las medidas
objetivo dentro de tolerancia.

Todo numero sale de codigo determinista (ver AGENTS.md): las formulas de
trazado estan documentadas en docs/fuentes.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from engine.corte.geometry import Outline, P


@dataclass(frozen=True)
class Dart:
    """Pinza: ancho en el borde y punta.

    `p1` y `p2` son los puntos del borde entre los que se cierra la pinza;
    `apex` es la punta. El ancho es la distancia p1-p2 sobre el borde.
    """

    p1: P
    p2: P
    apex: P


@dataclass(frozen=True)
class Piece:
    """Una pieza de tela a cortar.

    - `outline`: contorno de costura (sin margen), cerrado.
    - `cut`: cuantas veces se corta (2 = par).
    - `fold`: si se corta con el borde `start->end` al hilo doblado.
    - `darts`: pinzas a coser antes de armar.
    - `notches`: piques de empalme (posicion sobre el contorno).
    - `grainline`: par de puntos que marca el hilo de tela.
    - `edges`: etiqueta de cada segmento del contorno cerrado (mismo
      orden y largo), para margenes por tipo de borde: "cintura",
      "costado", "dobladillo", "cuello", "sisa", "copa", "tiro",
      "entrepierna", "pinza", "centro", "centro_doblado", ...
      Vacio = todos "costura". Ver `margenes.py`.
    """

    key: str
    outline: Outline
    cut: int = 2
    fold: bool = False
    darts: tuple[Dart, ...] = ()
    notches: tuple[P, ...] = ()
    grainline: tuple[P, P] | None = None
    edges: tuple[str, ...] = ()
    # Marcas que no se cortan: la ubicacion de un bolsillo, por ejemplo. Van
    # punteadas sobre la pieza y no son contorno ni pique.
    marks: tuple[Outline, ...] = ()

    def __post_init__(self) -> None:
        if self.edges:
            n = len(self.outline.closed().segments)
            if len(self.edges) != n:
                raise ValueError(
                    f"pieza {self.key}: {len(self.edges)} etiquetas para {n} segmentos"
                )


@dataclass(frozen=True)
class SeamPair:
    """Dos tramos de contorno que se cosen entre si.

    Cada lado es una lista de rangos de segmentos (pieza, (i, j)) cuya
    suma de largos se compara. `ease_cm` es la diferencia de largo
    permitida a proposito (embebido): |largo_a - largo_b - ease| debe
    quedar dentro de la tolerancia del verificador.
    """

    name: str
    lado_a: tuple[tuple[str, tuple[int, int]], ...]
    lado_b: tuple[tuple[str, tuple[int, int]], ...]
    ease_cm: float = 0.0
    # 2 cuando el lado A esta dibujado como media prenda (un panel de dos): su largo
    # se cuenta dos veces para compararlo con una pieza que da la vuelta entera.
    factor: float = 1.0
    # True cuando la costura une una pieza con su propio espejo (el centro de una
    # pieza que se corta de a dos). Los dos lados son el mismo borde: el largo se
    # compara contra si mismo y no hay forma ni direccion que comparar, porque el
    # espejo ya invierte el sentido.
    espejo: bool = False
    # Motivo por el que esta costura NO compara direccion de cuerdas (o None). Solo
    # vale cuando las dos piezas se dibujan en marcos distintos: la manga va con su
    # grano vertical, no en el marco del cuerpo. El motivo va en el dato para que se
    # lea por que, y no se puede apagar sin justificar (D074).
    sin_direccion: str | None = None


@dataclass(frozen=True)
class MedidaObjetivo:
    """Medida del cuerpo que el patron promete cumplir (cintura, cadera, largo).

    `modo` elige como se mide sobre la geometria (ver `objetivos.py`):

    - "tramo": `tramos` son tramos (pieza, (i, j)) cuya suma de largos, menos el
      ancho de las pinzas que caen dentro, da `objetivo_cm`.
    - "ancho": `tramos` son piezas (el rango no se usa); a la altura
      `altura_cm`, cada una mide desde su linea central hasta la costura del
      costado.
    - "largo": una sola pieza; la distancia vertical entre el borde
      `desde_borde` y el `hasta_borde`, sobre su linea central.

    `factor` es 2 cuando lo dibujado es media prenda (los paneles van a la
    mitad). `constante_cm` se suma al final: el cruce del cierre de una
    cinturilla o su ancho terminado.
    """

    name: str
    objetivo_cm: float
    tramos: tuple[tuple[str, tuple[int, int]], ...]
    pinzas: tuple[tuple[str, int], ...] = ()  # (piece key, dart index)
    factor: float = 1.0  # 2 si el tramo dibujado es media prenda
    tolerancia_cm: float = 0.5
    modo: str = "tramo"  # "tramo" | "ancho" | "largo"
    altura_cm: float = 0.0  # para "ancho": a que altura se mide
    desde_borde: str = "cintura"  # para "largo": borde de arriba
    hasta_borde: str = "dobladillo"  # para "largo": borde de abajo
    constante_cm: float = 0.0  # lo que la pieza mide de mas por construccion


@dataclass(frozen=True)
class CortePattern:
    """Patron de corte completo, listo para verificar y dibujar.

    `libres` es parte de la declaracion de la prenda: los tramos que no se
    cosen (dobladillo, centro al doblez, cintura abierta, patas de pinza).
    El verificador exige que cada segmento este cosido o declarado libre:
    sin eso, una costura que falta no se nota (hay menos controles y nada
    avisa).
    """

    familia: str
    talle: str
    pieces: tuple[Piece, ...]
    seams: tuple[SeamPair, ...] = ()
    objetivos: tuple[MedidaObjetivo, ...] = ()
    libres: tuple[tuple[str, tuple[int, int]], ...] = ()
    warnings: tuple[str, ...] = ()
    meta: dict[str, float] = field(default_factory=dict)
    # Opciones de construccion que no son numeros (tipo de cintura, por ejemplo):
    # las consumen las declaraciones de costura para armar el mapa que corresponde.
    opciones: dict[str, str] = field(default_factory=dict)
    # Como se nombra el talle en la prenda cuando NO sale de un talle (por ejemplo
    # "medidas propias (cintura 64, cadera 92,9)"). Vacio = sale de un talle.
    etiqueta: str = ""

    @property
    def nombre_talle(self) -> str:
        """Lo que se imprime en la prenda: "talle M" o "medidas propias (...)".

        Un molde que dice un talle que no es, es un dato falso en la prenda que se
        vende: cuando sale de medidas propias se nombra por las medidas.
        """
        return self.etiqueta or f"talle {self.talle}"

    def piece(self, key: str) -> Piece:
        for p in self.pieces:
            if p.key == key:
                return p
        raise KeyError(f"pieza desconocida: {key}")
