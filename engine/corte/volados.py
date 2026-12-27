"""Pollera de volados (falda escalonada): cinturilla y 2 a 4 niveles fruncidos.

Cada nivel es un rectangulo de tela plana. El primer nivel mide lo que la cadera
(cadera + holgura) y se frunce a la cintura; cada nivel siguiente mide `fruncido`
veces el anterior (se frunce al coser contra el borde de arriba). Las medidas
salen de formulas simples, sin pinzas.

Decisiones propias (ASUNCION, ver docs/fuentes.md):
- fruncido entre niveles 1,5 (rango de control 1,3 a 2,0; el habitual en polleras de
  volados de tela liviana);
- alturas de nivel crecientes (1; 1,15; 1,3; 1,45), para que los de abajo no se vean
  achatados;
- cada nivel se corta en 2 piezas (4 si media prenda pasa del ancho de la tela);
- la cinturilla es la de la pollera recta (largo = cintura + holgura + 3 cm de cierre).
"""

from __future__ import annotations

import math
from dataclasses import replace

from engine.corte.costuras import resolver, resolver_libres
from engine.corte.costuras.volados import declaraciones, libres
from engine.corte.geometry import Line, Outline
from engine.corte.medidas import MedidasCuerpo
from engine.corte.patron import CortePattern, MedidaObjetivo, Piece, SeamPair
from engine.corte.piques import con_piques
from engine.corte.pollera import banda_cinturilla

FRUNCIDO = 1.5
PESOS_ALTURA = (1.0, 1.15, 1.3, 1.45)
ALTO_CINTURILLA_TERMINADA = 4.0  # ancho terminado por defecto (ver pollera.py)
ANCHO_TELA_MAX = 135.0  # ASUNCION: ancho util de una pieza (tela de 140 cm)


def _rect(w: float, h: float) -> Outline:
    return Outline(
        [
            Line((0.0, 0.0), (w, 0.0)),
            Line((w, 0.0), (w, h)),
            Line((w, h), (0.0, h)),
            Line((0.0, h), (0.0, 0.0)),
        ]
    )


def draft_pollera_volados(
    medidas: MedidasCuerpo,
    talle: str = "M",
    largo: float = 70.0,
    holgura_cadera: float = 4.0,
    holgura_cintura: float = 2.0,
    niveles: int = 3,
    fruncido: float = FRUNCIDO,
    cinturilla_cm: float = ALTO_CINTURILLA_TERMINADA,
) -> CortePattern:
    """Traza la pollera de volados. `largo` va de la cintura al bajo."""
    if not 2 <= niveles <= 4:
        raise ValueError("los volados van de 2 a 4 niveles")
    alto_total = largo - cinturilla_cm
    if alto_total < 12.0 * niveles:
        raise ValueError(
            f"el largo no alcanza para {niveles} volados (minimo {12 * niveles + 4} cm)"
        )
    cadera_total = medidas.cadera + holgura_cadera
    cintura_total = medidas.cintura + holgura_cintura
    pesos = PESOS_ALTURA[:niveles]
    alturas = [alto_total * p / sum(pesos) for p in pesos]

    piezas: list[Piece] = []
    anchos: list[float] = []
    cortes: list[int] = []
    ancho = cadera_total
    for i in range(niveles):
        if i > 0:
            ancho *= fruncido
        cuts = 2
        while ancho / cuts > ANCHO_TELA_MAX:
            cuts += 2
        anchos.append(ancho)
        cortes.append(cuts)
        w = ancho / cuts
        h = alturas[i]
        ultimo = i == niveles - 1
        piezas.append(
            Piece(
                key=f"volado_{i + 1}",
                outline=_rect(w, h),
                cut=cuts,
                grainline=((w / 2.0, 3.0), (w / 2.0, h - 3.0)),
                edges=("costura", "costado", "dobladillo" if ultimo else "costura", "costado"),
            )
        )
    cin_largo = cintura_total + 3.0
    cinturilla = banda_cinturilla(cin_largo, cinturilla_cm)
    seams: tuple[SeamPair, ...] = ()
    objetivos = (
        MedidaObjetivo(
            name="cadera",
            objetivo_cm=cadera_total,
            tramos=(("volado_1", (0, 1)),),
            factor=float(cortes[0]),
            tolerancia_cm=0.3,
        ),
        # La cinturilla mide la cintura con holgura mas 3 cm de cruce del cierre:
        # el objetivo es la cintura y el cruce va declarado como constante, no
        # escondido en la tolerancia (D109).
        MedidaObjetivo(
            name="cintura",
            objetivo_cm=cintura_total,
            tramos=(("cinturilla", (0, 1)),),
            constante_cm=-3.0,
            tolerancia_cm=0.5,
        ),
        # Largo terminado: la suma de los niveles mas el ancho de la cinturilla,
        # que es lo que cuelga por encima del primer volado.
        MedidaObjetivo(
            name="largo",
            objetivo_cm=largo,
            tramos=tuple((f"volado_{i + 1}", (1, 2)) for i in range(niveles)),
            constante_cm=cinturilla_cm,
            tolerancia_cm=0.5,
        ),
    )
    patron = CortePattern(
        familia="pollera",
        talle=talle,
        pieces=(*piezas, cinturilla),
        seams=tuple(seams),
        objetivos=objetivos,
        meta={
            "niveles": float(niveles),
            "fruncido": fruncido,
            "fruncido_cintura": cadera_total / cintura_total,
            "ancho_ultimo": anchos[-1],
            "vuelo_bajo": math.ceil(anchos[-1]),
        },
    )
    return con_piques(
        replace(
            patron,
            seams=resolver(declaraciones(niveles, anchos, cortes), patron),
            libres=resolver_libres(libres(niveles), patron),
        )
    )
