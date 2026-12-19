"""Medidas del cuerpo para patrones de corte y estimaciones documentadas.

Las formulas de estimacion salen de la serie de trazados de gedwoods en
BurdaStyle, adaptada de Winifred Aldrich, "Metric Pattern Cutting for
Women's Wear", 5a ed. (2008). Cada una esta citada en docs/fuentes.md.

Todo en cm. Nada de esto viene de un modelo de IA.
"""

from __future__ import annotations

from dataclasses import dataclass, fields, replace

from engine.sizes import BODY_SIZES


def sisa_desde_busto(busto: float) -> float:
    """Profundidad de sisa (armscye depth): +0,4 cm por cada 4 cm de busto.

    Fuente: gedwoods/BurdaStyle, bloque de corpiño, paso 3 (tabla 76->19,8
    con incremento 0,4 por 4 cm).
    """
    return 19.8 + 0.1 * (busto - 76.0)


def nuca_a_cintura(busto: float) -> float:
    """Nuca a cintura: 41 cm en busto 88, +/-0,4 cm por 4 cm de busto.

    Fuente: gedwoods/BurdaStyle, bloque de corpiño, paso 6.
    """
    return 41.0 + 0.1 * (busto - 88.0)


def cuello_desde_busto(busto: float) -> float:
    """Contorno de cuello: 37 cm en busto 88, +/-1 cm por 4 cm de busto.

    Fuente: gedwoods/BurdaStyle, bloque de corpiño, paso 8.
    """
    return 37.0 + 0.25 * (busto - 88.0)


def hombro_desde_busto(busto: float) -> float:
    """Largo de hombro: 12,25 cm en busto 88, +/-0,25 cm por 4 cm de busto.

    Fuente: gedwoods/BurdaStyle, bloque de corpiño, paso 11.
    """
    return 12.25 + 0.0625 * (busto - 88.0)


def espalda_desde_busto(busto: float) -> float:
    """Ancho de espalda: 34,4 cm en busto 88, +/-1 cm por 4 cm de busto.

    Fuente: gedwoods/BurdaStyle, bloque de corpiño, paso 14.
    """
    return 34.4 + 0.25 * (busto - 88.0)


def tiro_desde_cintura(cintura: float) -> float:
    """Profundidad de tiro (body rise): 0,175 * cintura + 15,4 cm.

    Fuente: gedwoods/BurdaStyle, bloque de pantalon, paso 2.
    """
    return 0.175 * cintura + 15.4


def boca_pierna_desde_cintura(cintura: float) -> float:
    """Ancho de boca de pierna: 0,125 * cintura + 13 cm.

    Fuente: gedwoods/BurdaStyle, bloque de pantalon, paso 13.
    """
    return 0.125 * cintura + 13.0


def _escala_alto(alto: float) -> float:
    """Factor de las verticales para una altura dada (1.0 en 168 cm)."""
    if alto <= 0.0:
        raise ValueError("la altura tiene que ser mayor que cero")
    return alto / ALTO_REFERENCIA


# ASUNCION: altura a la que ya estan calibradas las verticales del motor. No es un
# numero nuevo: 41 de nuca a cintura + 104 de cintura al piso + 23 de cabeza y
# cuello dan 168. Si la persona da su altura, las verticales estimadas se escalan
# por alto / 168 y la cuenta sigue cerrando.
ALTO_REFERENCIA = 168.0
CABEZA_Y_CUELLO = 23.0


@dataclass(frozen=True)
class MedidasCuerpo:
    """Medidas del cuerpo para corte. Los defaults derivan de BODY_SIZES.

    Todo campo puede pisarse con medidas reales de la persona; las
    estimaciones estan marcadas con su fuente arriba.
    """

    busto: float
    cintura: float
    cadera: float
    # Verticales
    cintura_a_cadera: float
    tiro: float
    cintura_al_suelo: float
    nuca_a_cintura: float
    # Horizontales / superiores
    cuello: float
    hombro: float
    espalda: float
    sisa: float
    muneca: float
    largo_manga: float
    # Altura de la persona (cm). Si viene, escala las verticales estimadas
    # (nuca-cintura, cintura-cadera y cintura-suelo); el tiro sigue saliendo de
    # la cintura por la formula de la fuente.
    alto: float | None = None

    @classmethod
    def desde_talle(cls, talle: str, alto: float | None = None) -> MedidasCuerpo:
        if talle not in BODY_SIZES:
            raise KeyError(f"talle desconocido: {talle}")
        s = BODY_SIZES[talle]
        # ASUNCION: cintura-cadera 20 cm y cintura-suelo 104 cm en todos los
        # talles (gedwoods no publica estimacion para estas; ver
        # docs/fuentes.md). Con altura, las verticales se escalan por
        # alto / ALTO_REFERENCIA.
        escala = 1.0 if alto is None else _escala_alto(alto)
        return cls(
            busto=s.bust_cm,
            cintura=s.waist_cm,
            cadera=s.hip_cm,
            cintura_a_cadera=20.0 * escala,
            tiro=tiro_desde_cintura(s.waist_cm),
            cintura_al_suelo=104.0 * escala,
            nuca_a_cintura=nuca_a_cintura(s.bust_cm) * escala,
            cuello=cuello_desde_busto(s.bust_cm),
            hombro=hombro_desde_busto(s.bust_cm),
            espalda=espalda_desde_busto(s.bust_cm),
            sisa=sisa_desde_busto(s.bust_cm),
            muneca=s.wrist_cm,
            largo_manga=s.sleeve_length_cm,
            alto=alto,
        )

    def con(self, **cambios: float) -> MedidasCuerpo:
        return replace(self, **cambios)

    def con_medidas(self, medidas: dict[str, float]) -> MedidasCuerpo:
        """Pisa medidas reales y re-deriva las que dependen de ellas.

        Las medidas de arriba (cuello, hombro, espalda, sisa, nuca a cintura)
        salen del contorno de busto por formula; si la persona da su busto y no
        da esas, se recalculan sobre el busto real en vez de quedar las del
        talle. Lo mismo el tiro con la cintura. Una medida dada siempre gana.
        """
        desconocidas = sorted(set(medidas) - set(MEDIDAS_CAMPOS))
        if desconocidas:
            raise KeyError(f"medidas desconocidas: {', '.join(desconocidas)}")
        out = replace(self, **medidas)
        if "busto" in medidas:
            busto = medidas["busto"]
            derivadas = {
                "cuello": cuello_desde_busto(busto),
                "hombro": hombro_desde_busto(busto),
                "espalda": espalda_desde_busto(busto),
                "sisa": sisa_desde_busto(busto),
                "nuca_a_cintura": nuca_a_cintura(busto),
            }
            for clave, valor in derivadas.items():
                if clave not in medidas:
                    out = replace(out, **{clave: valor})
        if "cintura" in medidas and "tiro" not in medidas:
            out = replace(out, tiro=tiro_desde_cintura(medidas["cintura"]))
        if "alto" in medidas:
            # Las verticales estimadas se reescalan desde la altura que ya tenia
            # el cuerpo (1,68 m si no tenia), sin tocar las que dio la persona.
            factor = _escala_alto(medidas["alto"]) / (
                1.0 if self.alto is None else _escala_alto(self.alto)
            )
            for clave in ("nuca_a_cintura", "cintura_a_cadera", "cintura_al_suelo"):
                if clave not in medidas:
                    out = replace(out, **{clave: getattr(out, clave) * factor})
        return out


MEDIDAS_CAMPOS: tuple[str, ...] = tuple(f.name for f in fields(MedidasCuerpo))


@dataclass(frozen=True)
class ParametrosCorte:
    """Parametros de prenda para el motor de corte."""

    # Largos de prenda (cm)
    largo_pollera: float = 60.0
    largo_remera: float = 62.0
    largo_manga_remera: float = 20.0  # manga corta desde el hombro
    # Holguras de prenda (cm sobre el contorno del cuerpo, totales)
    holgura_busto: float = 8.0  # remera tejido de punto: ajustada-comoda
    holgura_cintura: float = 2.0  # pollera/pantalon
    holgura_cadera: float = 4.0  # pollera/pantalon (minimo para caminar)
    # Margenes de corte (se agregan al dibujar, no al trazado). Valores
    # segun BurdaStyle, "Seam Allowances" (ver docs/fuentes.md): 1,5-2 cm
    # en costuras, 1-1,5 cm en curvas reforzadas (sisa/cuello/copa) y
    # 2-5 cm en dobladillos. El borde al hilo doblado queda sin margen.
    margen_costura: float = 1.5
    margen_curva: float = 1.0
    margen_dobladillo: float = 3.0
