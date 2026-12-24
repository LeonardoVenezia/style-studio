"""Instrucciones de armado, materiales y metraje estimado.

Todo sale de codigo a partir del patron generado: las piezas y cuantas veces se
cortan, las pinzas, los bordes con cierre o dobladillo. Los pasos son los de
costura habitual para cada prenda (ver docs/fuentes.md); los numeros que no
salen del patron son ASUNCIONES etiquetadas (largo del cierre, ancho de tela).
"""

from __future__ import annotations

import math
import re
import textwrap
from collections.abc import Iterable
from dataclasses import dataclass

from engine.corte.marcado import lineas_marcado, piezas_marcables
from engine.corte.margenes import outline_corte
from engine.corte.medidas import ParametrosCorte
from engine.corte.patron import CortePattern, Piece

DOBLADILLO_BOLSILLO = 3.0  # ASUNCION: el borde de arriba del bolsillo se dobla 3 cm
ANCHO_TELA_CM = 140.0  # ASUNCION: ancho de tela habitual (pollera/pantalon/remera)
MARGEN_TELA_CM = 10.0  # ASUNCION: sobrante para error de corte y encogimiento
CIERRE_POLLERA_CM = 18  # ASUNCION: cierre comun de pollera
CIERRE_PANTALON_CM = 15  # ASUNCION: cierre comun de pantalon

NOMBRE_PIEZA = {
    "trasera": "Trasera",
    "delantera": "Delantera",
    "espalda": "Espalda",
    "cinturilla": "Cinturilla",
    "manga": "Manga",
    "cuello": "Cuello (tira de cuello)",
    "puno": "Puño",
    "bolsillo_delantero": "Bolsillo (delantero)",
    "bolsillo_trasero": "Bolsillo (trasero)",
    "bolsillo": "Bolsillo",
    "vivo": "Vivo del bolsillo",
    "bolsa": "Bolsa del bolsillo",
    "cuerpo_espalda": "Cuerpo espalda",
    "cuerpo_delantera": "Cuerpo delantera",
    "falda_trasera": "Falda trasera",
    "falda_delantera": "Falda delantera",
    "volado_1": "Volado 1 (arriba)",
    "volado_2": "Volado 2",
    "volado_3": "Volado 3",
    "volado_4": "Volado 4 (abajo)",
}


@dataclass(frozen=True)
class Instrucciones:
    familia: str
    piezas: tuple[str, ...]  # "Trasera x2", ...
    materiales: tuple[str, ...]
    pasos: tuple[str, ...]
    tela_cm: float  # largo de tela estimado, de ancho ANCHO_TELA_CM
    notas: tuple[str, ...] = ()
    marcado: tuple[str, ...] = ()  # piezas simples que se marcan sin imprimir
    # Avisos del molde (los mismos que el chat muestra en "Ojo:"): van impresos en la
    # hoja de armado, porque en la mesa de corte el chat ya no esta.
    avisos: tuple[str, ...] = ()

    @property
    def tela_m(self) -> float:
        return self.tela_cm / 100.0


def _bbox(piece: Piece, params: ParametrosCorte) -> tuple[float, float]:
    pts = outline_corte(piece, params).points()
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return max(xs) - min(xs), max(ys) - min(ys)


def _es_doblez(piece: Piece) -> bool:
    return piece.fold or "centro_doblado" in piece.edges


def tela_estimada_cm(pattern: CortePattern, params: ParametrosCorte | None = None) -> float:
    """Largo de tela (ancho ANCHO_TELA_CM) para cortar todo, redondeado a 10 cm.

    Tela doblada al medio, orillo con orillo: se acomoda en la mitad del ancho.
    Una pieza "par" (cut 2) o al doblez es UN lugar sobre la tela doblada; las
    de cut 1 sin doblez se cuentan como lugar completo (conservador).
    Si alguna pieza no entra en media tela se corta en una capa, sin doblar.
    """
    params = params or ParametrosCorte()
    medidas: list[tuple[float, float]] = []
    for piece in pattern.pieces:
        w, h = _bbox(piece, params)
        medidas.append((w, h))
    doblada = all(w <= ANCHO_TELA_CM / 2 for w, _h in medidas)
    ancho = ANCHO_TELA_CM / 2 if doblada else ANCHO_TELA_CM
    lugares: list[tuple[float, float]] = []
    for piece, (w, h) in zip(pattern.pieces, medidas, strict=True):
        n = piece.cut
        if doblada and not _es_doblez(piece):
            n = math.ceil(piece.cut / 2)
        lugares += [(w, h)] * max(1, n)
    lugares.sort(key=lambda wh: -wh[1])
    largo = 0.0
    x = 0.0
    fila_h = 0.0
    for w, h in lugares:
        if x > 0 and x + w > ancho:
            largo += fila_h
            x, fila_h = 0.0, 0.0
        x += w + 1.0
        fila_h = max(fila_h, h)
    largo += fila_h + MARGEN_TELA_CM
    return float(math.ceil(largo / 10.0) * 10)


def _lista_piezas(pattern: CortePattern) -> tuple[str, ...]:
    out = []
    for p in pattern.pieces:
        nombre = NOMBRE_PIEZA.get(p.key, p.key.capitalize())
        extra = " (al doblez)" if _es_doblez(p) else (" (par, en espejo)" if p.cut == 2 else "")
        out.append(f"{nombre} x{p.cut}{extra}")
    return tuple(out)


def _cintura_cm(pattern: CortePattern) -> float:
    for o in pattern.objetivos:
        if o.name == "cintura":
            return o.objetivo_cm
    return 0.0


def instrucciones(pattern: CortePattern, params: ParametrosCorte | None = None) -> Instrucciones:
    params = params or ParametrosCorte()
    tela = tela_estimada_cm(pattern, params)
    piezas = _lista_piezas(pattern)
    cos = f"{params.margen_costura:g}"
    dob = f"{params.margen_dobladillo:g}"
    # Un molde sin pinzas no tiene puntas que marcar: el paso dice solo los piques.
    hay_pinzas = any(piece.darts for piece in pattern.pieces)
    corte = (
        "Lavá y planchá la tela. Doblala al medio, derecho con derecho y orillo con orillo, "
        "con el hilo (la flecha de cada pieza) paralelo al orillo. Cortá por la línea continua: "
        f"{', '.join(piezas)}. "
        + ("Marcá los piques y las puntas de las pinzas." if hay_pinzas else "Marcá los piques.")
    )
    pinzas = (
        "Pinzas: doblá cada pinza al medio, derecho con derecho, uniendo las dos líneas; "
        "cosé desde el borde hasta la punta y terminá deslizando la última puntada fuera de "
        "la tela, sin retroceder. Planchalas hacia el centro."
    )
    fam = pattern.familia
    materiales: list[str]
    pasos: list[str]
    notas: list[str] = []
    if fam == "pollera" and "niveles" in pattern.meta:
        n = int(pattern.meta["niveles"])
        materiales = [
            f"Tela liviana plana (algodón, viscosa, crepe) de {ANCHO_TELA_CM:g} cm de ancho: "
            f"{tela / 100:.1f} m aprox.".replace(".", ","),
            f"1 cierre de {CIERRE_POLLERA_CM} cm",
            "1 gancho o botón y entretela para la cinturilla",
            "Hilo del color de la tela",
        ]
        pasos = [
            "Lavá y planchá la tela. Cortá cada volado con el hilo (la flecha) en vertical, "
            f"por la línea continua: {', '.join(piezas)}.",
            "Costados de cada volado: unilos derecho con derecho y cosé; cada nivel queda como "
            "un anillo. Planchá las costuras abiertas.",
            "Fruncido: en el borde de arriba de cada nivel (menos el primero) pasá dos hileras de "
            "puntada larga a 0,6 cm y 1,2 cm del borde y tirá del hilo hasta que mida lo "
            "mismo que el borde de abajo del nivel anterior. Repartí el fruncido parejo.",
            f"Uní los {n} niveles de arriba hacia abajo: derecho con derecho, coincidiendo las "
            f"costuras de costado, y cosé con un margen de {cos} cm. Terminá los bordes con "
            "overlock o zigzag.",
            "Cintura: fruncí el borde de arriba del primer nivel hasta que mida lo mismo que la "
            "cinturilla (sin los 3 cm del cierre). Cosé la cinturilla, dejando 18 cm abiertos "
            "en el costado para el cierre.",
            "Cierre y gancho en la abertura del costado.",
            f"Dobladillo del último volado: doblá {dob} cm hacia el revés, planchá y cosé.",
        ]
        notas.append(
            "El fruncido es 1,5 veces entre niveles; el largo del cierre y la entretela son "
            "estimaciones habituales."
        )
    elif fam == "pollera" and pattern.opciones.get("cintura") == "elastica":
        materiales = [
            f"Tela tejida plana (gabardina, sarga, lino) de {ANCHO_TELA_CM:g} cm de ancho: "
            f"{tela / 100:.1f} m aprox.".replace(".", ","),
            "1 elástico de 3 cm de ancho, del largo de tu cintura",
            "Hilo del color de la tela",
        ]
        pasos = [
            corte,
            "Centro trasero: unilo derecho con derecho y cosé de punta a punta. Planchá la "
            "costura abierta.",
            "Centro delantero: unilo derecho con derecho y planchá la costura abierta.",
            "Costados: unilos derecho con derecho haciendo coincidir los piques de la cadera. "
            "Planchá las costuras abiertas.",
            "Cinturilla: cerrá la banda en un anillo, doblala al medio a lo largo con el elástico "
            "adentro (el elástico mide la cintura) y cosela al borde de la cintura frunciendo el "
            "cuerpo hasta que coincida con la banda.",
            f"Dobladillo: doblá {dob} cm hacia el revés, planchá y cosé con puntada invisible o "
            "pespunte.",
        ]
        notas.append(
            "La cintura va sin pinzas: el fruncido sobre el elástico toma la diferencia entre "
            "cadera y cintura."
        )
    elif fam == "pollera":
        materiales = [
            f"Tela tejida plana (gabardina, sarga, lino) de {ANCHO_TELA_CM:g} cm de ancho: "
            f"{tela / 100:.1f} m aprox.".replace(".", ","),
            f"1 cierre de {CIERRE_POLLERA_CM} cm",
            "1 gancho o botón para la cinturilla",
            "Entretela termoadhesiva para la cinturilla (20 cm)",
            "Hilo del color de la tela",
        ]
        pasos = [
            corte,
            pinzas,
            "Centro trasero: unilos derecho con derecho y cosé, dejando abierto "
            f"{CIERRE_POLLERA_CM} cm desde la cintura para el cierre. Abrí la costura y planchala.",
            f"Cierre: colocalo en la abertura del centro trasero (margen de {cos} cm).",
            "Centro delantero: unilo derecho con derecho y planchá la costura abierta.",
            "Costados: unilos derecho con derecho haciendo coincidir los piques de la cadera. "
            "Planchá las costuras abiertas.",
            "Cinturilla: pegale la entretela, doblala al medio a lo largo y cosela al borde de "
            "la cintura con la extensión del lado del cierre; doblá y pasá la costura por el "
            "revés. Poné el gancho.",
            f"Dobladillo: doblá {dob} cm hacia el revés, plancha y cosé con puntada invisible o "
            "pespunte.",
        ]
        notas.append(
            "El largo del cierre y la entretela son estimaciones habituales, no salen del molde."
        )
    elif fam == "short":
        materiales = [
            f"Tela tejida plana (gabardina, sarga, drill) de {ANCHO_TELA_CM:g} cm de ancho: "
            f"{tela / 100:.1f} m aprox.".replace(".", ","),
            "1 elástico de 3 cm de ancho, del largo de tu cintura",
            "Hilo del color de la tela",
        ]
        pasos = [
            corte,
            "Entrepierna: cosé la costura interna de cada pierna (delantera y espalda, por "
            "separado) con los piques coincidiendo. Planchá abierta.",
            "Costados: unilos derecho con derecho; planchá abiertos.",
            "Tiro: cerrá el centro delantero cosiendo la delantera con su par espejado por el "
            "tiro, desde la cintura hasta el punto de entrepierna; después la espalda con su "
            "espejo por el centro trasero. En el short no va cierre: el elástico de la cintura "
            "da la abertura.",
            "Cinturilla: cerrá la banda en un anillo, doblala al medio con el elástico adentro y "
            "cosela al borde de la cintura frunciendo el cuerpo hasta que coincida con la banda.",
            f"Dobladillo: doblá {dob} cm hacia el revés en cada pierna, planchá y cosé. En la "
            "boca ancha conviene un dobladillo simple y un pespunte a máquina.",
        ]
        notas.append(
            "El short va sin pinzas: el fruncido sobre el elástico toma la diferencia entre "
            "cadera y cintura. El tiro está 2 cm más bajo que el del pantalón y la boca sale del "
            "muslo, no del tobillo: no es un pantalón acortado."
        )
    elif fam == "pantalon" and pattern.opciones.get("cintura") == "elastica":
        materiales = [
            f"Tela tejida plana (gabardina, sarga, drill) de {ANCHO_TELA_CM:g} cm de ancho: "
            f"{tela / 100:.1f} m aprox.".replace(".", ","),
            "1 elástico de 3 cm de ancho, del largo de tu cintura",
            "Hilo del color de la tela",
        ]
        pasos = [
            corte,
            "Entrepierna: cosé la costura interna de cada pierna (delantera y espalda, por "
            "separado) con los piques coincidiendo. Planchá abierta.",
            "Costados: unilos derecho con derecho; planchá abiertos.",
            "Tiro: cerrá el centro delantero cosiendo la delantera con su par espejado por el "
            "tiro, desde la cintura hasta el punto de entrepierna; después la espalda con su "
            "espejo por el centro trasero. Con cintura elástica no va cierre.",
            "Cinturilla: cerrá la banda en un anillo, doblala al medio con el elástico adentro y "
            "cosela al borde de la cintura frunciendo el cuerpo hasta que coincida con la banda.",
            f"Dobladillo: doblá {dob} cm hacia el revés en cada pierna, planchá y cosé.",
        ]
        notas.append(
            "La cintura va sin pinzas: el fruncido sobre el elástico toma la diferencia entre "
            "cadera y cintura."
        )
    elif fam == "pantalon":
        materiales = [
            f"Tela tejida plana (gabardina, sarga, drill) de {ANCHO_TELA_CM:g} cm de ancho: "
            f"{tela / 100:.1f} m aprox.".replace(".", ","),
            f"1 cierre de {CIERRE_PANTALON_CM} cm",
            "1 botón y entretela para la cintura",
            "Hilo del color de la tela",
        ]
        pasos = [
            corte,
            pinzas,
            "Entrepierna: cosé la costura interna de cada pierna (delantera y espalda, por "
            "separado) con los piques coincidiendo. Planchá abierta.",
            "Costados: unilos derecho con derecho; planchá abiertos.",
            # El texto sigue lo que declara el verificador: cada tiro se cose contra su copia
            # espejada (centro delantero y centro de la espalda), no el delantero contra la
            # espalda. Dos verdades distintas para la misma costura confunden al que cose.
            "Tiro: cerrá el centro delantero cosiendo la delantera con su par espejado por el "
            "tiro, desde la bragueta hasta el punto de entrepierna; después la espalda con su "
            f"espejo por el centro trasero, dos pasadas en la curva. Cierre de "
            f"{CIERRE_PANTALON_CM} cm en la bragueta.",
            "Cinturilla: pegale la entretela, doblala al medio a lo largo y cosela al borde de "
            "la cintura con la extensión del lado del cierre; doblá y pasá la costura por el "
            "revés. Poné el botón y hacé el ojal.",
            f"Dobladillo: doblá {dob} cm hacia el revés en cada pierna, planchá y cosé.",
        ]
        notas.append(
            "Este molde no incluye bolsillos: es una tarea de terminación aparte. El cierre, la "
            "entretela y el botón son estimaciones habituales."
        )
    elif fam == "vestido":
        materiales = [
            f"Tela de punto elástica (jersey de algodón, viscosa) de {ANCHO_TELA_CM:g} cm de "
            f"ancho: {tela / 100:.1f} m aprox. (con al menos 30 % de elasticidad)".replace(".", ","),
            "Tela de punto o rib para el cuello (ya incluida en las piezas)",
            "Hilo del color de la tela y aguja para punto (punta redonda)",
        ]
        pasos = [
            corte.replace(
                "Cortá por la línea continua",
                "Cortá el cuerpo (espalda y delantera) al doblez (el lado del doblez va sobre la "
                "tela doblada) por la línea continua",
            ),
            "Pinzas del cuerpo y de la falda: doblá cada pinza al medio, derecho con derecho, "
            "uní las dos líneas y cosé del borde a la punta. Planchalas hacia el centro.",
            "Hombros: unilos derecho con derecho con puntada elástica.",
            "Cuello: cerrá la tira en un anillo, doblala al medio a lo largo y cosela al escote "
            "estirándola un poco.",
            "Mangas: cosé la copa de cada manga en la sisa con el tubo abierto.",
            "Cintura: uní el cuerpo con la falda derecho con derecho, haciendo coincidir las "
            "pinzas y las costuras de costado; cosé con puntada elástica.",
            "Costados: cerralos de una pasada, del bajo de la manga al bajo de la falda.",
            f"Dobladillos: doblá {dob} cm en las mangas y en el bajo; cosé con aguja doble.",
        ]
        if any(p.key == "manga" and p.darts for p in pattern.pieces):
            # La manga larga trae pinza de codo: se cose antes de cerrar el tubo de la manga.
            pasos.insert(
                2,
                "Pinza de codo: doblá la pinza de cada manga al medio, derecho con derecho, "
                "uní las dos líneas y cosé del borde a la punta. Planchala hacia atrás. Va "
                "antes que el tubo de la manga.",
            )
        notas.append(
            "Las pinzas del cuerpo y de la falda son una sola pinza continua: al unir la cintura "
            "tienen que coincidir."
        )
    elif fam == "buzo":
        materiales = [
            f"Tela de punto gruesa (frisa, rústico, canguro) de {ANCHO_TELA_CM:g} cm de ancho: "
            f"{tela / 100:.1f} m aprox.".replace(".", ","),
            "Rib o puño de punto para el cuello, los puños y la cinturilla (ya incluido en las "
            "piezas)",
            "Hilo del color de la tela y aguja para punto (punta redonda)",
        ]
        pasos = [
            corte.replace(
                "Cortá por la línea continua",
                "Cortá la espalda y la delantera al doblez (el lado del doblez va sobre la tela "
                "doblada) por la línea continua",
            ),
            "Hombros: unilos derecho con derecho con puntada elástica (zigzag angosto u overlock).",
            "Cuello: cerrá la tira de cuello en un anillo, doblala al medio a lo largo y cosela "
            "al escote estirándola un poco.",
            "Mangas: cosé la copa de cada manga en la sisa con el tubo abierto.",
            "Puños: cerrá cada puño en un anillo, doblalo al medio y coselo a la boca de la manga "
            "estirándolo hasta que coincida (el puño mide menos a propósito).",
            "Costados y tubo de manga: cerralos de una pasada, del puño al bajo del cuerpo.",
            "Cinturilla: cerrá la tira en un anillo, doblala al medio y cosela al bajo del cuerpo "
            "estirándola hasta que coincida con la vuelta entera.",
        ]
        notas.append(
            "El puño y la cinturilla se cosen estirados: el molde los da más cortos que el borde "
            "al que van y esa diferencia es la que hace que ajusten."
        )
    else:
        materiales = [
            f"Tela de punto elástica (jersey de algodón, viscosa) de {ANCHO_TELA_CM:g} cm de "
            f"ancho: {tela / 100:.1f} m aprox. (con al menos 30 % de elasticidad)".replace(".", ","),
            "Tela de punto o rib para el cuello (ya incluida en las piezas)",
            "Hilo del color de la tela y aguja para punto (punta redonda)",
        ]
        pasos = [
            corte.replace(
                "Cortá por la línea continua",
                "Cortá la espalda y la delantera al doblez (el lado del doblez va sobre la tela "
                "doblada) por la línea continua",
            ),
            "Hombros: unilos derecho con derecho con puntada elástica (zigzag angosto u overlock).",
            "Cuello: cerrá la tira de cuello en un anillo, doblala al medio a lo largo y "
            "repartila en cuatro partes iguales. Cosela al escote, derecho con derecho, "
            "estirándola un poco para que acompañe la curva.",
            "Mangas: cosé la copa de cada manga en la sisa, haciendo coincidir los piques.",
            "Costados: cerrá de una pasada cada costado junto con el lado de la manga, desde la "
            "manga hasta el bajo.",
            f"Dobladillos: doblá {dob} cm en las mangas y en el bajo; cosé con aguja doble o "
            "zigzag angosto para que el punto no se corte.",
        ]
        notas.append("En tela de punto usá puntada elástica en todas las costuras.")
    pasos.extend(_pasos_bolsillos(pattern))
    pasos.extend(_pasos_bolsillo_vivo(pattern))
    return Instrucciones(
        familia=fam,
        piezas=_comas(piezas),
        materiales=_comas(materiales),
        pasos=_comas(pasos),
        tela_cm=tela,
        notas=_comas(notas),
        marcado=_comas(lineas_marcado(piezas_marcables(pattern, params, NOMBRE_PIEZA))),
        avisos=_comas(pattern.warnings),
    )


def _pasos_bolsillo_vivo(pattern: CortePattern) -> list[str]:
    """Bolsillo de vivo: abrir la boca, coser el vivo, cerrar la bolsa."""
    if "vivo" not in {p.key for p in pattern.pieces}:
        return []
    from engine.corte.bolsillos import VIVO_ANCHO_CM, VIVO_BOCA_CM

    boca = pattern.meta.get("bolsillo_vivo_boca_cm", VIVO_BOCA_CM)
    ancho = pattern.meta.get("bolsillo_vivo_ancho_cm", VIVO_ANCHO_CM)
    desde = pattern.meta.get("bolsillo_vivo_desde_costado_cm", 6.0)
    altura = pattern.meta.get("bolsillo_vivo_bajo_cintura_cm", 4.0)
    # donde esta la marca: el trasero cae en la trasera/espalda, el delantero en la delantera
    cuerpo = next(
        (
            "el trasero"
            if p.key in ("trasera", "espalda")
            else "el delantero"
            for p in pattern.pieces
            if p.marks and p.key in ("trasera", "espalda", "delantera")
        ),
        "el delantero",
    )
    return [
        f"Bolsillo de vivo: marcá la boca de {boca:g} cm sobre {cuerpo}, a {desde:g} cm del "
        f"costado y a {altura:g} cm bajo la cintura.",
        f"Vivo: doblá la tira al medio a lo largo, derecho con derecho, y cosé las dos puntas. "
        f"Coselo por el revés sobre la línea de la boca, centrado, con la costura a "
        f"{ancho / 2.0:g} cm de la marca.",
        "Abrí la tela por el medio de la boca y en diagonal hacia las puntas, sin cortar la "
        "costura; dá vuelta el vivo hacia el revés, planchá y pespunteá las puntas.",
        "Bolsa: cosé las dos piezas de la bolsa por el borde de abajo y los costados, derecho con "
        "derecho, y unila a las costuras del vivo por arriba. Terminá los bordes con overlock.",
    ]


def _pasos_bolsillos(pattern: CortePattern) -> list[str]:
    """Donde va cada bolsillo y como se cose, con las medidas del molde."""
    from engine.corte.bolsillos import UBICACION

    salida: list[str] = []
    for pieza in pattern.pieces:
        if not pieza.key.startswith("bolsillo"):
            continue
        ubic = "trasero" if pieza.key.endswith("trasero") else "delantero"
        datos = {
            "desde_costado_cm": pattern.meta.get(
                f"bolsillo_{ubic}_desde_costado_cm", UBICACION[ubic]["desde_costado_cm"]
            ),
            "bajo_cintura_cm": pattern.meta.get(
                f"bolsillo_{ubic}_bajo_cintura_cm", UBICACION[ubic]["bajo_cintura_cm"]
            ),
        }
        salida.append(
            f"Bolsillo {ubic}: doblá {DOBLADILLO_BOLSILLO:g} cm del borde de arriba hacia el "
            "revés y pespuntealo. Apoyalo sobre el "
            f"{'trasero' if ubic == 'trasero' else 'delantero'} de la prenda, a "
            f"{datos['desde_costado_cm']:g} cm del costado y con el borde de arriba a "
            f"{datos['bajo_cintura_cm']:g} cm bajo la cintura. Planchá, hilvaná y pespunteá a "
            "0,2 cm del borde por los tres lados, rematando bien las puntas."
        )
    return salida


def _comas(lineas: Iterable[str]) -> tuple[str, ...]:
    """Decimales con coma en todo el texto que se imprime.

    Los numeros salian con punto ("1.5 cm", "83.5 x 11 cm") al lado de otros que
    ya iban con coma: en la hoja de armado se leia como dos convenciones.
    """
    return tuple(re.sub(r"(?<=\d)\.(?=\d)", ",", linea) for linea in lineas)


def lineas_hoja(
    instr: Instrucciones, ancho: int = 98, encabezado: tuple[str, ...] = ()
) -> list[str]:
    """Texto de la hoja final del PDF ("Como armarla"), ya cortado en renglones.

    `encabezado`: renglones que identifican el molde (prenda, talle, cuantas
    hojas). Van arriba de todo porque en la mesa de corte esta hoja se mezcla
    con otros moldes y antes no decia de que prenda era.
    """
    out = ["CÓMO ARMARLA", ""]
    if encabezado:
        out += [*list(encabezado), ""]
    if instr.piezas:
        out += [*textwrap.wrap("Piezas: " + ", ".join(instr.piezas) + ".", ancho), ""]
    if instr.avisos:
        out.append("OJO CON ESTE MOLDE")
        for a in instr.avisos:
            out += textwrap.wrap("- " + a, ancho, subsequent_indent="  ")
        out.append("")
    out.append("Materiales")
    for m in instr.materiales:
        out += textwrap.wrap("- " + m, ancho, subsequent_indent="  ")
    out += ["", "Pasos"]
    for i, p in enumerate(instr.pasos, 1):
        out += textwrap.wrap(f"{i}. {p}", ancho, subsequent_indent="   ")
    if instr.marcado:
        out += ["", "Para marcar en la tela (sin imprimir)"]
        for linea in instr.marcado:
            out += textwrap.wrap("- " + linea, ancho, subsequent_indent="  ")
    if instr.notas:
        out += ["", "Notas"]
        for n in instr.notas:
            out += textwrap.wrap("- " + n, ancho, subsequent_indent="  ")
    return out
