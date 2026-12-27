"""Logica del endpoint /corte: pedido validado -> patron de corte verificado."""

from __future__ import annotations

import hmac
import os
from dataclasses import fields, replace
from typing import Literal

from pydantic import BaseModel, Field

from api.limites import AVISO_TOPE_IA, TopeIA, tope_desde_env
from engine.corte import (
    Brief,
    CortePattern,
    Diseno,
    MedidasCuerpo,
    ParametrosCorte,
    armar_plano,
    disenar,
    draft_pantalon,
    draft_pollera,
    draft_remera,
    verificar,
)
from engine.corte.armado import instrucciones, lineas_hoja
from engine.corte.buzo import draft_buzo
from engine.corte.diseno import PREGUNTA_PRENDA_2
from engine.corte.interprete import interpretar, pide_ayuda
from engine.corte.marcado import piezas_marcables
from engine.corte.medidas import boca_pierna_desde_cintura
from engine.corte.modelo import interpretar_con_modelo
from engine.corte.pantalon import RODILLAS_ESPALDA_CM
from engine.corte.pdf import pattern_pdf
from engine.corte.piques import con_piques
from engine.corte.plotter import armar_hoja, plotter_pdf
from engine.corte.short import boca_short, draft_short
from engine.corte.svg import pattern_svg, titulo_patron
from engine.corte.vestido import draft_vestido
from engine.corte.volados import draft_pollera_volados
from engine.sizes import BODY_SIZES

MEDIDAS_CAMPOS = tuple(f.name for f in fields(MedidasCuerpo))


class CorteRequest(BaseModel):
    familia: Literal["pollera", "pantalon", "short", "remera", "vestido", "buzo"]
    talle: str = "M"
    # Medidas reales de la persona (cm); pisan las estimadas del talle.
    medidas: dict[str, float] = Field(default_factory=dict)
    largo: float | None = Field(default=None, gt=10, le=150)
    largo_manga: float | None = Field(default=None, gt=0, le=80)
    holgura_cintura: float | None = Field(default=None, ge=0, le=20)
    holgura_cadera: float | None = Field(default=None, ge=0, le=30)
    holgura_busto: float | None = Field(default=None, ge=0, le=40)
    vuelo: float | None = Field(default=None, ge=0, le=40)  # pollera: cm por costado
    volados: int | None = Field(default=None, ge=2, le=4)  # pollera: niveles fruncidos
    boca_extra: float | None = Field(default=None, ge=-8, le=8)  # pantalon: cm sobre la formula
    # Boca de la pierna terminada, en cm. Pisa a `boca_extra` si vienen las dos.
    boca_cm: float | None = Field(default=None, ge=10, le=60)
    # Ancho de cinturilla terminada, en cm (la pieza se corta del doble).
    cinturilla_cm: float | None = Field(default=None, ge=1, le=15)
    # Avisos del diseno (los que el chat muestra en "Ojo:"): se imprimen en la hoja
    # de armado del PDF, para que no queden solo en la pantalla.
    avisos: list[str] = Field(default_factory=list, max_length=6)
    pinzas: Literal["cintura", "ninguna"] | None = None  # pollera: tipo de pinza
    pinzas_ubicacion: Literal["repartidas", "al_centro", "al_costado"] | None = None
    cintura: Literal["rigida", "elastica"] | None = None  # pollera: tipo de cintura
    escote: Literal["redondo", "en_v", "cuadrado", "barco"] | None = None
    escote_cm: float | None = Field(default=None, ge=1, le=40)
    bolsillos: Literal["ninguno", "delantero", "trasero", "ambos"] | None = None
    bolsillo_tipo: Literal["parche", "vivo"] | None = None
    bolsillo_ancho: float | None = Field(default=None, ge=8, le=24)
    bolsillo_alto: float | None = Field(default=None, ge=8, le=26)
    bolsillo_desde_costado: float | None = Field(default=None, ge=2, le=20)
    bolsillo_bajo_cintura: float | None = Field(default=None, ge=1, le=20)
    bolsillo_boca: float | None = Field(default=None, ge=8, le=20)
    margen_costura: float | None = Field(default=None, ge=0, le=5)
    margen_curva: float | None = Field(default=None, ge=0, le=5)
    margen_dobladillo: float | None = Field(default=None, ge=0, le=10)


def _sin_none(**kw: float | None) -> dict[str, float]:
    return {k: v for k, v in kw.items() if v is not None}


def _medidas_texto(medidas: dict[str, float]) -> str:
    """Las medidas como se escriben aca: "cintura 64, cadera 92,9"."""
    orden = [campo for campo in MEDIDAS_CAMPOS if campo in medidas]
    return ", ".join(f"{campo} {medidas[campo]:g}".replace(".", ",") for campo in orden)


def _etiqueta_medidas(medidas: dict[str, float]) -> str:
    """Como se nombra la prenda cuando sale de medidas propias y no de un talle."""
    return f"medidas propias ({_medidas_texto(medidas)})"


def _armar_exacto(
    req: CorteRequest, rodilla_espalda_cm: float | None = None
) -> tuple[CortePattern, ParametrosCorte]:
    """Genera y verifica el patron tal cual se pidio. ValueError si no cierra."""
    if req.talle not in BODY_SIZES:
        raise ValueError(f"talle desconocido: {req.talle}")
    invalidas = sorted(set(req.medidas) - set(MEDIDAS_CAMPOS))
    if invalidas:
        raise ValueError(f"medidas desconocidas: {', '.join(invalidas)}")
    if any(not 1 < v < 300 for v in req.medidas.values()):
        raise ValueError("las medidas deben estar entre 1 y 300 cm")
    medidas = MedidasCuerpo.desde_talle(req.talle).con_medidas(req.medidas)
    params = ParametrosCorte(
        **_sin_none(
            margen_costura=req.margen_costura,
            margen_curva=req.margen_curva,
            margen_dobladillo=req.margen_dobladillo,
        )
    )
    if req.familia == "pollera" and req.volados:
        patron = draft_pollera_volados(
            medidas,
            req.talle,
            niveles=req.volados,
            **_sin_none(
                largo=req.largo,
                holgura_cadera=req.holgura_cadera,
                holgura_cintura=req.holgura_cintura,
                cinturilla_cm=req.cinturilla_cm,
            ),
        )
    elif req.familia == "pollera":
        patron = draft_pollera(
            medidas,
            req.talle,
            **_sin_none(
                largo=req.largo,
                holgura_cadera=req.holgura_cadera,
                holgura_cintura=req.holgura_cintura,
                vuelo=req.vuelo,
                pinzas=req.pinzas or "cintura",
                pinzas_ubicacion=req.pinzas_ubicacion or "repartidas",
                cintura_tipo=req.cintura or "rigida",
                cinturilla_cm=req.cinturilla_cm,
                bolsillos=req.bolsillos or "ninguno",
                bolsillo_tipo=req.bolsillo_tipo or "parche",
                bolsillo_ancho=req.bolsillo_ancho,
                bolsillo_alto=req.bolsillo_alto,
                bolsillo_desde_costado=req.bolsillo_desde_costado,
                bolsillo_bajo_cintura=req.bolsillo_bajo_cintura,
                bolsillo_boca=req.bolsillo_boca,
            ),
        )
    elif req.familia == "pantalon":
        # El largo del pantalon es de cintura al piso. Si viene en el pedido, manda
        # sobre la medida del cuerpo: antes se ignoraba y salia siempre el largo
        # del talle (D109).
        cuerpo = (
            medidas
            if req.largo is None
            else medidas.con_medidas({"cintura_al_suelo": req.largo})
        )
        patron = draft_pantalon(
            cuerpo,
            req.talle,
            **_sin_none(rodilla_espalda_cm=rodilla_espalda_cm),
            **_sin_none(
                holgura_cadera=req.holgura_cadera,
                holgura_cintura=req.holgura_cintura,
                boca=(
                    req.boca_cm
                    if req.boca_cm is not None
                    else (
                        None
                        if req.boca_extra is None
                        else boca_pierna_desde_cintura(medidas.cintura) + req.boca_extra
                    )
                ),
                cintura_tipo=req.cintura or "rigida",
                cinturilla_cm=req.cinturilla_cm,
                bolsillos=req.bolsillos or "ninguno",
                bolsillo_tipo=req.bolsillo_tipo or "parche",
                bolsillo_ancho=req.bolsillo_ancho,
                bolsillo_alto=req.bolsillo_alto,
                bolsillo_desde_costado=req.bolsillo_desde_costado,
                bolsillo_bajo_cintura=req.bolsillo_bajo_cintura,
                bolsillo_boca=req.bolsillo_boca,
            ),
        )
    elif req.familia == "short":
        patron = draft_short(
            medidas,
            req.talle,
            **_sin_none(rodilla_espalda_cm=rodilla_espalda_cm),
            **_sin_none(
                largo=req.largo,
                holgura_cadera=req.holgura_cadera,
                holgura_cintura=req.holgura_cintura,
                boca=(
                    req.boca_cm
                    if req.boca_cm is not None
                    else (None if req.boca_extra is None else boca_short(medidas) + req.boca_extra)
                ),
            ),
            bolsillos=req.bolsillos or "ninguno",
            bolsillo_tipo=req.bolsillo_tipo or "parche",
            **_sin_none(
                bolsillo_ancho=req.bolsillo_ancho,
                bolsillo_alto=req.bolsillo_alto,
                bolsillo_desde_costado=req.bolsillo_desde_costado,
                bolsillo_bajo_cintura=req.bolsillo_bajo_cintura,
                bolsillo_boca=req.bolsillo_boca,
            ),
        )
    elif req.familia == "buzo":
        patron = draft_buzo(
            medidas,
            req.talle,
            **_sin_none(
                largo=req.largo,
                largo_manga=req.largo_manga,
                holgura_busto=req.holgura_busto,
                escote=req.escote or "redondo",
                escote_cm=req.escote_cm,
            ),
        )
    elif req.familia == "vestido":
        patron = draft_vestido(
            medidas,
            req.talle,
            **_sin_none(
                largo=req.largo,
                largo_manga=req.largo_manga,
                holgura_busto=req.holgura_busto,
                holgura_cadera=req.holgura_cadera,
                holgura_cintura=req.holgura_cintura,
                vuelo=req.vuelo,
                escote=req.escote or "redondo",
                escote_cm=req.escote_cm,
            ),
        )
    else:
        patron = draft_remera(
            medidas,
            req.talle,
            **_sin_none(
                largo=req.largo,
                largo_manga=req.largo_manga,
                holgura_busto=req.holgura_busto,
                escote=req.escote or "redondo",
                escote_cm=req.escote_cm,
            ),
        )
    # Ultimo paso antes de verificar: los piques de empalme, ya con todas las costuras
    # del molde final (el short agrega el centro despues de trazar sobre el pantalon).
    patron = con_piques(patron)
    if req.medidas:
        # El molde sale de las medidas de la persona, no de un talle: la prenda lo dice.
        patron = replace(patron, etiqueta=_etiqueta_medidas(req.medidas))
    verificar(patron, params=params).raise_if_failed()
    if req.avisos:
        # Los avisos del chat viajan con el pedido para que queden impresos en el PDF.
        patron = replace(patron, warnings=(*patron.warnings, *req.avisos))
    return patron, params


# Como se nombra en el aviso cada parametro que se acerca al valor viable.
ETIQUETA_AJUSTE = {
    "boca_cm": "boca de la pierna",
    "boca_extra": "boca de la pierna (extra)",
    "holgura_cadera": "holgura de cadera",
}


PASO_FINO_RODILLA_CM = 0.1


def _rodilla_que_cierra(req: CorteRequest) -> tuple[CortePattern, ParametrosCorte] | None:
    """La rodilla de la espalda mas chica con la que el molde cierra.

    Primero con el paso grueso de `RODILLAS_ESPALDA_CM` y despues afinando entre la
    ultima que fallo y la que cerro, para que dos bocas parecidas no den moldes muy
    distintos. None si ninguna rodilla alcanza.
    """
    anterior = RODILLAS_ESPALDA_CM[0]
    for rodilla in RODILLAS_ESPALDA_CM[1:]:
        try:
            patron, params = _armar_exacto(req, rodilla_espalda_cm=rodilla)
        except ValueError:
            anterior = rodilla
            continue
        fina = round(anterior + PASO_FINO_RODILLA_CM, 2)
        while fina < rodilla - 1e-9:
            try:
                return _armar_exacto(req, rodilla_espalda_cm=fina)
            except ValueError:
                fina = round(fina + PASO_FINO_RODILLA_CM, 2)
        return patron, params
    return None


def armar_corte(req: CorteRequest) -> tuple[CortePattern, ParametrosCorte]:
    """Como `_armar_exacto`, pero si una holgura o boca extrema hace que el molde no cierre,
    la acerca de a pasos al valor neutro hasta el maximo viable y avisa (no da error)."""
    try:
        return _armar_exacto(req)
    except ValueError as exc:
        original = exc
    if req.familia == "remera":
        raise original
    if req.familia in ("pantalon", "short"):
        ajustado = _rodilla_que_cierra(req)
        if ajustado is not None:
            return ajustado
    try:
        medidas = MedidasCuerpo.desde_talle(req.talle).con_medidas(req.medidas)
    except KeyError:
        # Talle o medida desconocidos: el error bueno es el del pedido, no este.
        raise original from None
    boca_neutra = (
        boca_short(medidas)
        if req.familia == "short"
        else boca_pierna_desde_cintura(medidas.cintura)
    )
    actual = req
    for _ in range(60):
        cambios: dict[str, float] = {}
        if actual.holgura_cadera is not None and actual.holgura_cadera > 0.0:
            cambios["holgura_cadera"] = max(0.0, actual.holgura_cadera - 1.0)
        if req.familia in ("pantalon", "short"):
            if actual.boca_cm is not None:
                # La boca pedida se acerca de a 1 cm a la de la formula, que es la
                # que el trazado cierra: lejos de esa ventana, las costuras de la
                # espalda se despegan de las de la delantera (pantalon ancho).
                if actual.boca_cm > boca_neutra:
                    cambios["boca_cm"] = max(boca_neutra, actual.boca_cm - 1.0)
                elif actual.boca_cm < boca_neutra:
                    cambios["boca_cm"] = min(boca_neutra, actual.boca_cm + 1.0)
            elif actual.boca_extra not in (None, 0.0):
                b = actual.boca_extra or 0.0
                cambios["boca_extra"] = min(0.0, b + 1.0) if b < 0 else max(0.0, b - 1.0)
        if not cambios:
            break
        actual = actual.model_copy(update=cambios)
        try:
            patron, params = _armar_exacto(actual)
        except ValueError:
            continue
        ajustes = [
            f"{ETIQUETA_AJUSTE.get(nombre, nombre.replace('_', ' '))} "
            f"{getattr(req, nombre):g} a {getattr(actual, nombre):g}"
            for nombre in cambios
            if getattr(req, nombre) != getattr(actual, nombre)
        ]
        aviso = (
            "Con lo que pediste el molde no cierra; lo acerqué al máximo posible: "
            + ", ".join(ajustes)
            + " (cm)."
        )
        return replace(patron, warnings=(*patron.warnings, aviso)), params
    raise original


def _marcables_dict(patron: CortePattern, params: ParametrosCorte) -> list[dict[str, object]]:
    """Piezas rectangulares que se pueden marcar en la tela sin imprimir."""
    from engine.corte.armado import NOMBRE_PIEZA

    return [
        {
            "pieza": p.key,
            "nombre": p.nombre,
            "ancho_cm": p.ancho_corte,
            "alto_cm": p.alto_corte,
            "ancho_costura_cm": p.ancho_costura,
            "alto_costura_cm": p.alto_costura,
            "cortar": p.cortar,
        }
        for p in piezas_marcables(patron, params, NOMBRE_PIEZA)
    ]


def _costuras_dict(patron: CortePattern) -> list[dict[str, object]]:
    """Costuras del molde con el orden tramo-contra-tramo ya resuelto.

    El orden sale de `orden_de_costura`, la misma funcion que usa el verificador:
    el carril de simulacion lo lee de aca y no hay dos verdades. `None` cuando la
    costura tiene embebido declarado (no se compara forma ni se resuelve orden).
    """
    from engine.corte.verificar import orden_de_costura_con_sentido

    out: list[dict[str, object]] = []
    for seam in patron.seams:
        con_sentido = orden_de_costura_con_sentido(patron, seam)
        orden = None if con_sentido is None else con_sentido[0]
        out.append(
            {
                "nombre": seam.name,
                "lado_a": [list(t) for t in seam.lado_a],
                "lado_b": [list(t) for t in seam.lado_b],
                "ease_cm": round(seam.ease_cm, 2),
                "factor": seam.factor,
                # Si el lado B se recorre al reves que el A para emparejar los
                # tramos por largo (None cuando hay embebido declarado).
                "invertido": None if con_sentido is None else con_sentido[1],
                "orden": (
                    None
                    if orden is None
                    else [[list(a), [list(b) for b in bs]] for a, bs in orden]
                ),
            }
        )
    return out


def resumen_corte(patron: CortePattern, params: ParametrosCorte) -> dict[str, object]:
    plano = armar_plano(patron, params)
    return {
        "familia": patron.familia,
        "talle": patron.talle,
        "piezas": [p.key for p in patron.pieces],
        "paginas_a4": plano.paginas,
        "plotter": armar_hoja(patron, params).resumen(),
        "warnings": list(patron.warnings),
        "objetivos": [{k: getattr(o, k) for k in o.__dataclass_fields__} for o in patron.objetivos],
        "verificado": True,
        "marcables": _marcables_dict(patron, params),
        "etiqueta_talle": patron.nombre_talle,
        "costuras": _costuras_dict(patron),
    }


def pedido_desde_diseno(d: Diseno) -> CorteRequest:
    """Convierte el resultado de la herramienta de diseno en un pedido de corte."""
    if d.prenda is None:
        raise ValueError("falta elegir la prenda")
    return CorteRequest(
        familia=d.prenda,  # type: ignore[arg-type]
        talle=d.talle,
        medidas=d.medidas,
        largo=d.largo,
        largo_manga=d.largo_manga,
        holgura_cadera=d.holgura_cadera,
        holgura_busto=d.holgura_busto,
        vuelo=d.vuelo,
        volados=d.volados,
        boca_extra=d.boca_extra,
        boca_cm=d.boca_cm,
        margen_costura=d.margen_costura,
        margen_curva=d.margen_curva,
        margen_dobladillo=d.margen_dobladillo,
        pinzas=d.pinzas,  # type: ignore[arg-type]
        pinzas_ubicacion=d.pinzas_ubicacion,  # type: ignore[arg-type]
        cintura=d.cintura_tipo,  # type: ignore[arg-type]
        cinturilla_cm=d.cinturilla_cm,
        avisos=list(d.no_soportado),
        escote=d.escote,  # type: ignore[arg-type]
        escote_cm=d.escote_cm,
        bolsillos=d.bolsillos,  # type: ignore[arg-type]
        bolsillo_tipo=d.bolsillo_tipo,  # type: ignore[arg-type]
        bolsillo_ancho=d.bolsillo_ancho,
        bolsillo_alto=d.bolsillo_alto,
        bolsillo_bajo_cintura=d.bolsillo_bajo_cintura,
        bolsillo_boca=d.bolsillo_boca,
    )


# --------------------------------------------------------------------------
# Chat de diseno: el texto se interpreta (reglas o modelo) a un Brief, la
# herramienta `disenar` aplica los criterios y el codigo escribe la respuesta.

AYUDA = (
    "Puedo armarte el molde de una pollera, un pantalón, un short, una remera o un buzo, "
    "y dejarlos a tu medida. Contame cómo la querés: por ejemplo «una pollera corta y suelta» "
    "o «remera oversize con manga larga, talle L» o «pollera de tres volados». También podés darme tus medidas "
    "(«cintura 80, cadera 104»)."
)


class ChatRequest(BaseModel):
    mensaje: str = Field(min_length=1, max_length=600)
    brief: Brief | None = None


def _con_articulo(nombre: str) -> str:
    """Articulo correcto para el nombre de la prenda: "el pantalón clásico"."""
    return ("el " if nombre.startswith(("pantalón", "short", "vestido", "buzo")) else "la ") + nombre


def _texto_resultado(
    d: Diseno,
    paginas: int | None,
    error: str | None,
    avisos_extra: tuple[str, ...],
    talle_dicho: bool = True,
) -> str:
    if d.pregunta:
        partes = [*d.no_soportado, d.pregunta]
        return "\n\n".join(partes)
    nombre = {
        "pollera": "pollera recta",
        "pantalon": "pantalón clásico",
        "short": "short",
        "remera": "remera de punto",
        "vestido": "vestido",
        "buzo": "buzo de cuello redondo",
    }[d.prenda or ""]
    if error:
        return (
            f"No pude armar {_con_articulo(nombre)} con esos datos: las medidas no encajan entre sí "
            "(por ejemplo, una cadera muy distinta de la cintura). Revisalas o probá con las del talle."
        )
    if d.prenda == "pollera" and d.volados:
        nombre = f"pollera de {d.volados} volados"
    elif d.prenda == "pollera" and d.vuelo:
        nombre = "pollera con vuelo"
    elif d.prenda == "pantalon" and d.boca_extra is not None:
        nombre = "pantalón clásico"
    elif d.prenda == "short":
        nombre = "short con cintura elástica"
    medidas_txt = (
        f"a tus medidas ({_medidas_texto(d.medidas)})" if d.medidas else f"en talle {d.talle}"
    )
    pedido_txt = f"tu {nombre} {medidas_txt}"
    lineas: list[str] = []
    if d.no_soportado:
        # Lo que pidió no se hace: el aviso va primero. Encabezar con "Listo,
        # armé" una prenda que no pidió se lee como si se hubiera hecho.
        lineas.append("Ojo:\n" + "\n".join(f"• {a}" for a in d.no_soportado))
        lineas.append(f"Te dejo {_con_articulo(nombre)} {medidas_txt}.")
    else:
        lineas.append(f"Listo, armé {pedido_txt}.")
    ajustes = list(d.ajustes)
    if not talle_dicho and not d.medidas:
        # Decir lo que se asumió: el talle no se pregunta antes de mostrar algo,
        # pero tampoco se elige en silencio.
        ajustes.insert(0, f"No me dijiste talle: usé {d.talle}.")
    if ajustes:
        lineas.append("Lo que decidí:\n" + "\n".join(f"• {a}" for a in ajustes))
    if avisos_extra:
        lineas.append("Ojo:\n" + "\n".join(f"• {a}" for a in avisos_extra))
    if paginas:
        lineas.append(
            f"El molde se imprime en {paginas} hojas A4 a tamaño real, más una hoja con cómo armarla. Pedime cambios cuando quieras "
            "(«más corta», «más suelta», «manga larga»…)."
        )
    return "\n\n".join(lineas)


def pdf_corte(patron: CortePattern, params: ParametrosCorte) -> bytes:
    """PDF del molde con una hoja final de instrucciones de armado.

    La hoja lleva arriba de que prenda es y cuantas hojas son: en la mesa de
    corte se mezcla con otros moldes y no habia como saber cual era.
    """
    plano = armar_plano(patron, params)
    encabezado = (
        f"{titulo_patron(patron, 'es')} · {patron.nombre_talle}",
        f"{plano.paginas} hojas A4 más esta hoja.",
    )
    return pattern_pdf(
        patron, params, "es", lineas_hoja(instrucciones(patron, params), encabezado=encabezado)
    )


def pdf_plotter(patron: CortePattern, params: ParametrosCorte) -> bytes:
    """El molde entero en una hoja de plotter, a escala 1:1 (sin hoja de armado)."""
    return plotter_pdf(patron, params)


def _armado_dict(patron: CortePattern, params: ParametrosCorte) -> dict[str, object]:
    ins = instrucciones(patron, params)
    return {
        "piezas": list(ins.piezas),
        "materiales": list(ins.materiales),
        "pasos": list(ins.pasos),
        "notas": list(ins.notas),
        "marcado": list(ins.marcado),
        "tela_m": round(ins.tela_m, 1),
    }


def acceso_valido(clave: str | None) -> bool:
    """La clave de acceso habilita el modelo (que gasta credito). Sin CHAT_ACCESS_KEY
    configurada, nadie la tiene: el chat anda solo con reglas."""
    esperada = os.environ.get("CHAT_ACCESS_KEY", "")
    return bool(esperada) and hmac.compare_digest(clave or "", esperada)


def _texto_repetido(d: Diseno) -> str:
    return (
        "Ese pedido da el mismo molde que armé recién, así que lo dejé como está:\n"
        + "\n".join(f"• {a}" for a in d.ajustes)
        + "\n\nDecime qué querés distinto («más larga», «manga larga», talle L, tus medidas…)."
    )


def _igual(a: Brief, b: Brief) -> bool:
    return a.model_dump(exclude={"elegido"}) == b.model_dump(exclude={"elegido"})


_TOPE_IA: TopeIA | None = None


def tope_ia() -> TopeIA:
    """El tope de uso del modo IA, uno por proceso (la cuenta la lleva el contador)."""
    global _TOPE_IA
    if _TOPE_IA is None:
        _TOPE_IA = tope_desde_env()
    return _TOPE_IA


def chat_turno(
    req: ChatRequest, usar_modelo: bool = False, tope: TopeIA | None = None
) -> dict[str, object]:
    """Un turno del chat de diseno. Sin estado: el cliente devuelve el brief."""
    if req.brief is None and pide_ayuda(req.mensaje):
        return {"mensaje": AYUDA, "brief": Brief().model_dump(), "listo": False}
    reglas = interpretar(req.mensaje, req.brief)
    limite = tope or tope_ia()
    con_modelo = (
        interpretar_con_modelo(req.mensaje, req.brief, reglas, permitir=limite.permitir)
        if usar_modelo
        else None
    )
    brief = con_modelo or reglas
    d = disenar(brief)
    out: dict[str, object] = {
        "brief": brief.model_dump(),
        "listo": False,
        "modelo": con_modelo is not None,
        "modo": "ia" if con_modelo is not None else "basico",
    }
    if usar_modelo and con_modelo is None and limite.alcanzado:
        out["aviso_ia"] = AVISO_TOPE_IA
    # No repetir avisos que la persona ya leyo en turnos anteriores.
    vistos = set(req.brief.no_soportado) if req.brief else set()
    d_texto = replace(d, no_soportado=tuple(x for x in d.no_soportado if x not in vistos))
    if not d.listo:
        if req.brief is not None and req.brief.prenda is None:
            d_texto = replace(d_texto, pregunta=PREGUNTA_PRENDA_2)
        out["mensaje"] = _texto_resultado(d_texto, None, None, ())
        return out
    try:
        patron, params = armar_corte(pedido_desde_diseno(d))
    except ValueError as exc:
        out["mensaje"] = _texto_resultado(d, None, str(exc), ())
        out["error"] = str(exc)
        return out
    resumen = resumen_corte(patron, params)
    marcables = resumen.get("marcables") or []
    if marcables and not (req.brief is not None and _igual(req.brief, brief)):
        piezas_txt = ", ".join(
            f"{m['nombre']} {m['ancho_cm']:g} x {m['alto_cm']:g} cm"
            f"{' (x' + str(m['cortar']) + ')' if m['cortar'] > 1 else ''}"
            for m in marcables  # type: ignore[union-attr]
        )
        resumen["marcado_texto"] = (
            f"Sin imprimir podés marcar {piezas_txt}: son rectángulos, van con regla sobre la tela."
        )
    repetido = req.brief is not None and _igual(req.brief, brief)
    out.update(
        listo=True,
        mensaje=(
            _texto_repetido(d)
            if repetido
            else _texto_resultado(
                d_texto,
                int(resumen["paginas_a4"]),
                None,
                (),
                talle_dicho=brief.talle is not None,
            )
        ),
        pedido=pedido_desde_diseno(d).model_dump(exclude_none=True),
        resumen={k: v for k, v in resumen.items() if k != "objetivos"},
        marcado=resumen.get("marcado_texto", ""),
        ajustes=list(d.ajustes),
        no_soportado=list(d.no_soportado),
        armado=_armado_dict(patron, params),
        svg=pattern_svg(patron, params=params),
    )
    return out
