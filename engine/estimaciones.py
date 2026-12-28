"""Estimaciones de medidas del cuerpo a partir del busto o de la cintura.

Las formulas salen de la serie de trazados de gedwoods en BurdaStyle, adaptada de
Winifred Aldrich, "Metric Pattern Cutting for Women's Wear", 5a ed. (2008), y estan
citadas en docs/fuentes.md. Viven aca, sin dependencias, para que las use igual el
motor de corte y el de tejido: dos copias de la misma cuenta se separan con el tiempo.
"""

from __future__ import annotations


def sisa_desde_busto(busto: float) -> float:
    """Profundidad de sisa (armscye depth): +0,4 cm por cada 4 cm de busto."""
    return 19.8 + 0.1 * (busto - 76.0)


def nuca_a_cintura(busto: float) -> float:
    """Nuca a cintura: 41 cm en busto 88, +/-0,4 cm por 4 cm de busto."""
    return 41.0 + 0.1 * (busto - 88.0)


def cuello_desde_busto(busto: float) -> float:
    """Contorno de cuello: 37 cm en busto 88, +/-1 cm por 4 cm de busto."""
    return 37.0 + 0.25 * (busto - 88.0)


def hombro_desde_busto(busto: float) -> float:
    """Largo de hombro: 12,25 cm en busto 88, +/-0,25 cm por 4 cm de busto."""
    return 12.25 + 0.0625 * (busto - 88.0)


def brazo_desde_busto(busto: float) -> float:
    """Contorno de brazo relajado: ajuste lineal de la propia tabla del cuerpo.

    La tabla da 28,3 cm en busto 84 y 34,4 en 110; la recta que pasa por esos dos
    puntos es 28,3 + 0,2346 * (busto - 84) y reproduce los siete talles dentro de
    0,1 cm. Se usa cuando la persona da su busto y no su brazo (D116).
    """
    return 28.3 + 0.2346 * (busto - 84.0)


def espalda_desde_busto(busto: float) -> float:
    """Ancho de espalda: 34,4 cm en busto 88, +/-1 cm por 4 cm de busto.

    En la M de la curva comercial (busto 92) da 35,4. Ver D114: es la medida que
    usa el motor cuando la curva no trae una espalda propia de la marca.
    """
    return 34.4 + 0.25 * (busto - 88.0)


def tiro_desde_cintura(cintura: float) -> float:
    """Profundidad de tiro (body rise): 0,175 * cintura + 15,4 cm."""
    return 0.175 * cintura + 15.4


def boca_pierna_desde_cintura(cintura: float) -> float:
    """Ancho de boca de pierna: 0,125 * cintura + 13 cm."""
    return 0.125 * cintura + 13.0
