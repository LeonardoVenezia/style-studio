"""Camino 2: una IA propone el mapa y el verificador lo confirma o lo rechaza.

El mapa de costuras es conocimiento de prenda: que borde va con cual. Una IA
puede proponerlo (por prenda nueva, una vez) y el nucleo geometrico decide si
la propuesta se sostiene. Este modulo mide dos cosas:

1. Cuanto confirma de verdad el verificador. Se le dan propuestas *malas
   pero plausibles* (un borde parecido en lugar del correcto, dos costuras
   intercambiadas) y se cuenta cuantas deja pasar. Si una propuesta
   equivocada pasa, el verificador no esta confirmando el mapa: solo mide
   largos.
2. Que pasa con una propuesta incompleta (una costura menos). El verificador
   no tiene forma de notarlo: menos costuras son menos controles.

La propuesta de la IA en si no se corre aca: no hay clave ni gasto
permitido en este carril. Queda escrito el pedido (`PROMPT`) y el validador
(`cargar_propuesta`) para que otro agente lo corra con clave, y se mide el
porton con propuestas generadas por mutacion del mapa declarado (que es lo
que produce una IA cuando se equivoca: un borde parecido, un intercambio).

Uso:
    python proponer.py     # escribe propuestas.json
"""

from __future__ import annotations

import itertools
import json
import pathlib
import sys
from collections import Counter, defaultdict
from dataclasses import replace

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from api.corte import armar_corte  # noqa: E402
from corpus import casos as casos_corpus  # noqa: E402
from engine.corte.patron import CortePattern, SeamPair  # noqa: E402
from engine.corte.verificar import verificar  # noqa: E402
from recuperar import TOL, tramos  # noqa: E402

PROMPT = """\
Sos el que declara las costuras de un molde de corte. Recibis las piezas con
su contorno dividido en segmentos (rectas y curvas), sin nombres: cada
segmento tiene indice, largo, si es recto o curvo, y su posicion relativa
dentro de la pieza (x, y entre 0 y 1, con y hacia abajo).

Devolve SOLO un JSON con esta forma:

{"costuras": [{"nombre": "texto corto",
               "lado_a": [["pieza", i, j], ...],
               "lado_b": [["pieza", i, j], ...],
               "ease_cm": 0.0}],
 "libres": [["pieza", i, j], ...]}

Reglas:
- Cada tramo es [pieza, i, j]: los segmentos i..j-1 de esa pieza.
- Cada borde se cose una sola vez, salvo que el molde lo repita (piezas que
  se cortan dos veces).
- Todo borde que no se cosa tiene que estar en "libres" (dobladillos, centro
  al doblez, cintura abierta). Si un borde no esta ni cosido ni libre, la
  propuesta esta incompleta.
- Los largos de los dos lados tienen que coincidir dentro de 0,5 cm, salvo
  embebido (el rib mide ~85 % del escote) o fruncido (el volado mide ~150 %
  del tramo de arriba), que van declarados en ease_cm.
- No inventes numeros de medida: no hacen falta.
"""


def describir(patron: CortePattern) -> dict[str, object]:
    """Lo que ve la IA: piezas y segmentos, sin nombres de costura."""
    piezas = []
    for p in patron.pieces:
        contorno = p.outline.closed()
        segs = contorno.segments
        pts = contorno.points(n=8)
        xs = [q[0] for q in pts]
        ys = [q[1] for q in pts]
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        detalle = []
        for i, s in enumerate(segs):
            pol = [s.point_at(t / 8) for t in range(9)]
            mx = sum(q[0] for q in pol) / 9
            my = sum(q[1] for q in pol) / 9
            detalle.append(
                {
                    "i": i,
                    "largo_cm": round(contorno.sub_outline(i, i + 1).length(), 2),
                    "recto": s.__class__.__name__ == "Line",
                    "x": round((mx - x0) / max(x1 - x0, 1e-9), 2),
                    "y": round((my - y0) / max(y1 - y0, 1e-9), 2),
                }
            )
        piezas.append({"pieza": p.key, "cortar": p.cut, "doblez": p.fold, "segmentos": detalle})
    return {"piezas": piezas}


def cargar_propuesta(crudo: dict[str, object]) -> tuple[SeamPair, ...]:
    """Convierte la respuesta de la IA en costuras verificables."""
    costuras = []
    for k, c in enumerate(crudo.get("costuras", [])):  # type: ignore[union-attr]
        lado_a = tuple((str(p), (int(i), int(j))) for p, i, j in c["lado_a"])  # type: ignore[index]
        lado_b = tuple((str(p), (int(i), int(j))) for p, i, j in c["lado_b"])  # type: ignore[index]
        costuras.append(
            SeamPair(
                name=str(c.get("nombre") or f"ia_{k}"),  # type: ignore[union-attr]
                lado_a=lado_a,
                lado_b=lado_b,
                ease_cm=float(c.get("ease_cm") or 0.0),  # type: ignore[union-attr]
            )
        )
    return tuple(costuras)


def _largo(patron: CortePattern, lado: tuple[tuple[str, tuple[int, int]], ...]) -> float:
    return sum(patron.piece(p).outline.closed().sub_outline(i, j).length() for p, (i, j) in lado)


def mutaciones(patron: CortePattern) -> dict[str, list[tuple[SeamPair, ...]]]:
    """Propuestas equivocadas pero plausibles, a partir del mapa declarado."""
    declaradas = patron.seams
    salida: dict[str, list[tuple[SeamPair, ...]]] = defaultdict(list)
    tramos_todos = tramos(patron)

    # 1. Sustitucion: cambiar un lado por otro borde de largo parecido.
    for k, c in enumerate(declaradas):
        objetivo = _largo(patron, c.lado_b)
        usados = {(p, s) for p, (i, j) in c.lado_a + c.lado_b for s in range(i, j)}
        for t in tramos_todos:
            if abs(t.largo - objetivo) > TOL:
                continue
            if any((t.pieza, s) in usados for s in t.segmentos):
                continue
            nuevo = replace(
                c, name=f"{c.name}_sust", lado_b=((t.pieza, (t.i, t.j)),), ease_cm=0.0
            )
            otras = tuple(x for idx, x in enumerate(declaradas) if idx != k)
            salida["sustitucion"].append((*otras, nuevo))

    # 2. Intercambio: dos costuras se quedan con el lado equivocado.
    for (i, a), (j, b) in itertools.combinations(list(enumerate(declaradas)), 2):
        if abs(_largo(patron, a.lado_b) - _largo(patron, b.lado_b)) > TOL:
            continue
        if a.lado_b == b.lado_b:
            continue
        nuevas = list(declaradas)
        nuevas[i] = replace(a, lado_b=b.lado_b)
        nuevas[j] = replace(b, lado_b=a.lado_b)
        salida["intercambio"].append(tuple(nuevas))

    # 3. Falta: una costura menos.
    for k in range(len(declaradas)):
        salida["falta"].append(tuple(x for idx, x in enumerate(declaradas) if idx != k))
    return dict(salida)


def main() -> None:
    por_tipo: dict[str, Counter[str]] = defaultdict(Counter)
    filas = []
    for caso in casos_corpus():
        if caso.patron is None:
            continue
        patron = caso.patron
        _, params = armar_corte(_pedido(caso.id))
        fila: dict[str, object] = {"caso": caso.id, "mutaciones": {}}
        for tipo, propuestas in mutaciones(patron).items():
            aceptadas = 0
            for prop in propuestas:
                reporte = verificar(replace(patron, seams=prop), params=params)
                if reporte.ok:
                    aceptadas += 1
            fila["mutaciones"][tipo] = {"propuestas": len(propuestas), "aceptadas": aceptadas}  # type: ignore[index]
            por_tipo[tipo]["propuestas"] += len(propuestas)
            por_tipo[tipo]["aceptadas"] += aceptadas
        # bordes que el mapa deja libres (ni cosidos ni declarados)
        cosidos = {
            (p, s)
            for c in patron.seams
            for lado in (c.lado_a, c.lado_b)
            for p, (i, j) in lado
            for s in range(i, j)
        }
        total = sum(len(p.outline.closed().segments) for p in patron.pieces)
        fila["segmentos"] = total
        fila["cosidos"] = len(cosidos)
        fila["libres"] = total - len(cosidos)
        filas.append(fila)

    resumen = {
        "casos": len(filas),
        "por_tipo": {
            k: {
                "propuestas": v["propuestas"],
                "aceptadas": v["aceptadas"],
                "tasa": round(v["aceptadas"] / v["propuestas"], 3) if v["propuestas"] else None,
            }
            for k, v in por_tipo.items()
        },
        "segmentos": sum(f["segmentos"] for f in filas),  # type: ignore[misc]
        "cosidos": sum(f["cosidos"] for f in filas),  # type: ignore[misc]
        "libres": sum(f["libres"] for f in filas),  # type: ignore[misc]
    }
    salida = pathlib.Path(__file__).resolve().parent / "propuestas.json"
    salida.write_text(
        json.dumps({"resumen": resumen, "filas": filas}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(json.dumps(resumen, indent=2, ensure_ascii=False))


def _pedido(caso_id: str):
    from api.corte import CorteRequest

    partes = caso_id.split("/")
    familia = "pollera" if partes[0] == "pollera-volados" else partes[0]
    extra: dict[str, object] = {}
    for kv in partes[2:]:
        k, v = kv.split("=")
        valor = None if v == "None" else float(v)
        if k == "manga":
            extra["largo_manga"] = valor
        elif k == "vuelo":
            extra["vuelo"] = valor
        elif k == "niveles":
            extra["volados"] = int(valor)  # type: ignore[arg-type]
        elif k == "boca":
            extra["boca_extra"] = valor
    return CorteRequest(familia=familia, talle=partes[1], **extra)  # type: ignore[arg-type]


if __name__ == "__main__":
    main()
