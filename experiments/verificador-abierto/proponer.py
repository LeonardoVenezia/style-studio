"""Camino 2: una IA propone el mapa y el verificador lo confirma o lo rechaza.

El mapa de costuras es conocimiento de prenda: que borde va con cual. Una IA
puede proponerlo (por prenda nueva, una vez) y el nucleo geometrico decide si
la propuesta se sostiene. Este modulo mide cuanto filtra de verdad el
verificador: se le dan propuestas *equivocadas pero plausibles* y se cuenta
cuantas deja pasar.

Tipos de propuesta equivocada:

- `sustitucion`: un borde de largo parecido en lugar del correcto. Rompe la
  cobertura (el borde original queda sin coser), asi que la atrapa el control
  de cobertura.
- `sustitucion_libre`: lo mismo, pero declarando libre el borde que se saco.
  La cobertura queda intacta y los largos coinciden: solo lo puede atajar el
  control de forma.
- `intercambio`: dos costuras se quedan con el lado equivocado (hace falta
  que los dos lados midan lo mismo; en el catalogo de hoy no hay pares).
- `falta`: una costura menos. No rompe largos ni formas: solo lo atrapa la
  cobertura.

Se mide en tres configuraciones del verificador: el original (sin cobertura ni
forma), con cobertura, y con cobertura y forma.

La propuesta de la IA en si no se corre aca: no hay clave ni gasto permitido en
este carril. Queda escrito el pedido (`PROMPT`) y el validador
(`cargar_propuesta`) para que otro agente lo corra con clave.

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

from corpus import casos as casos_corpus
from recuperar import TOL, tramos

from api.corte import armar_corte
from engine.corte.patron import CortePattern, SeamPair
from engine.corte.verificar import verificar

CONFIGS: dict[str, dict[str, bool]] = {
    "original": {"cobertura": False, "forma": False},
    "cobertura": {"cobertura": True, "forma": False},
    "forma": {"cobertura": True, "forma": True, "forma_compuesta": False},
    "forma_compuesta": {"cobertura": True, "forma": True, "forma_compuesta": True},
}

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


def cargar_propuesta(crudo: dict[str, object]) -> tuple[tuple[SeamPair, ...], tuple[tuple[str, tuple[int, int]], ...]]:
    """Convierte la respuesta de la IA en costuras y bordes libres verificables."""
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
    libres = tuple((str(p), (int(i), int(j))) for p, i, j in crudo.get("libres", []))  # type: ignore[union-attr]
    return tuple(costuras), libres


def _largo(patron: CortePattern, lado: tuple[tuple[str, tuple[int, int]], ...]) -> float:
    return sum(patron.piece(p).outline.closed().sub_outline(i, j).length() for p, (i, j) in lado)


def _sacar_de_libres(
    libres: tuple[tuple[str, tuple[int, int]], ...], pieza: str, i: int, j: int
) -> tuple[tuple[str, tuple[int, int]], ...]:
    """Quita los segmentos i..j-1 de la lista de libres, partiendo el rango."""
    out: list[tuple[str, tuple[int, int]]] = []
    for p, (a, b) in libres:
        if p != pieza or b <= i or a >= j:
            out.append((p, (a, b)))
            continue
        if a < i:
            out.append((p, (a, i)))
        if j < b:
            out.append((p, (j, b)))
    return tuple(out)


def _en_libres(libres: tuple[tuple[str, tuple[int, int]], ...], pieza: str, i: int, j: int) -> bool:
    return all(
        any(p == pieza and a <= s < b for p, (a, b) in libres) for s in range(i, j)
    )


def _cubierto(patron: CortePattern) -> set[tuple[str, int]]:
    out: set[tuple[str, int]] = set()
    for c in patron.seams:
        for lado in (c.lado_a, c.lado_b):
            for p, (i, j) in lado:
                out |= {(p, s) for s in range(i, j)}
    for p, (i, j) in patron.libres:
        out |= {(p, s) for s in range(i, j)}
    return out


def mutaciones(patron: CortePattern) -> dict[str, list[CortePattern]]:
    """Propuestas equivocadas pero plausibles, a partir del mapa declarado."""
    declaradas = patron.seams
    salida: dict[str, list[CortePattern]] = defaultdict(list)
    todos = tramos(patron)
    cosidos = {
        (p, s)
        for c in declaradas
        for lado in (c.lado_a, c.lado_b)
        for p, (i, j) in lado
        for s in range(i, j)
    }

    for k, c in enumerate(declaradas):
        objetivo = _largo(patron, c.lado_b)
        otras = tuple(x for idx, x in enumerate(declaradas) if idx != k)
        for t in todos:
            if abs(t.largo - objetivo) > TOL:
                continue
            if any((t.pieza, s) in cosidos for s in t.segmentos):
                continue
            # 1. sustitucion: rompe la cobertura (el borde original queda suelto
            #    y el nuevo no estaba declarado libre).
            nueva = replace(c, name=f"{c.name}_sust", lado_b=((t.pieza, (t.i, t.j)),), ease_cm=0.0)
            salida["sustitucion"].append(replace(patron, seams=(*otras, nueva)))
            # 2. sustitucion_libre: saca el borde nuevo de la lista de libres y
            #    mete el original. Cobertura completa y largos iguales: lo unico
            #    que puede atajarla es el control de forma.
            if not _en_libres(patron.libres, t.pieza, t.i, t.j):
                continue
            libres = (
                *_sacar_de_libres(patron.libres, t.pieza, t.i, t.j),
                *c.lado_b,
            )
            salida["sustitucion_libre"].append(
                replace(patron, seams=(*otras, nueva), libres=libres)
            )

    # 3. intercambio: dos costuras se quedan con el lado equivocado.
    for (i, a), (j, b) in itertools.combinations(list(enumerate(declaradas)), 2):
        if abs(_largo(patron, a.lado_b) - _largo(patron, b.lado_b)) > TOL:
            continue
        if a.lado_b == b.lado_b:
            continue
        nuevas = list(declaradas)
        nuevas[i] = replace(a, lado_b=b.lado_b)
        nuevas[j] = replace(b, lado_b=a.lado_b)
        salida["intercambio"].append(replace(patron, seams=tuple(nuevas)))

    # 5. compuesto_reorden: dar vuelta el orden de los tramos de un lado
    #    compuesto (la mitad delantera de la copa contra la sisa trasera). No
    #    cambia largos ni cobertura: solo cambia que tramo va con cual.
    for k, c in enumerate(declaradas):
        if len(c.lado_b) < 2 or len(set(c.lado_b)) < 2:
            continue
        otras = tuple(x for idx, x in enumerate(declaradas) if idx != k)
        nueva = replace(c, name=f"{c.name}_orden", lado_b=tuple(reversed(c.lado_b)))
        salida["compuesto_reorden"].append(replace(patron, seams=(*otras, nueva)))

    # 6. compuesto_sustitucion: cambiar un tramo de un lado compuesto por un
    #    borde libre del mismo largo, declarando libre el tramo que se saco
    #    (cobertura completa y largos iguales).
    for k, c in enumerate(declaradas):
        if len(c.lado_b) < 2:
            continue
        otras = tuple(x for idx, x in enumerate(declaradas) if idx != k)
        for pos, (pieza, (i, j)) in enumerate(c.lado_b):
            objetivo = patron.piece(pieza).outline.closed().sub_outline(i, j).length()
            for t in todos:
                if abs(t.largo - objetivo) > TOL:
                    continue
                if any((t.pieza, s) in cosidos for s in t.segmentos):
                    continue
                if not _en_libres(patron.libres, t.pieza, t.i, t.j):
                    continue
                resto = tuple(x for idx, x in enumerate(c.lado_b) if idx != pos)
                nuevo = replace(
                    c,
                    name=f"{c.name}_comp",
                    lado_b=(*resto, (t.pieza, (t.i, t.j))),
                )
                libres = (*_sacar_de_libres(patron.libres, t.pieza, t.i, t.j), (pieza, (i, j)))
                salida["compuesto_sustitucion"].append(
                    replace(patron, seams=(*otras, nuevo), libres=libres)
                )

    # 4. falta: una costura menos.
    for k in range(len(declaradas)):
        salida["falta"].append(
            replace(patron, seams=tuple(x for idx, x in enumerate(declaradas) if idx != k))
        )
    return dict(salida)


def main() -> None:
    resumen: dict[str, object] = {"casos": 0, "por_config": {}, "por_tipo": {}}
    totales: dict[str, Counter[str]] = defaultdict(Counter)
    filas = []
    for caso in casos_corpus():
        if caso.patron is None:
            continue
        patron = caso.patron
        _, params = armar_corte(_pedido(caso.id))
        fila: dict[str, object] = {"caso": caso.id, "mutaciones": {}}
        for tipo, propuestas in mutaciones(patron).items():
            for nombre, cfg in CONFIGS.items():
                aceptadas = sum(
                    1 for prop in propuestas if verificar(prop, params=params, **cfg).ok
                )
                totales[f"{tipo}|{nombre}"]["propuestas"] += len(propuestas)
                totales[f"{tipo}|{nombre}"]["aceptadas"] += aceptadas
        cosidos = _cubierto(patron)
        total = sum(len(p.outline.closed().segments) for p in patron.pieces)
        fila["segmentos"] = total
        fila["cosidos_o_libres"] = len(cosidos)
        filas.append(fila)
        resumen["casos"] = int(resumen["casos"]) + 1  # type: ignore[arg-type]

    por_tipo: dict[str, dict[str, object]] = defaultdict(dict)
    for clave, cuenta in totales.items():
        tipo, config = clave.split("|")
        por_tipo[tipo][config] = {
            "propuestas": cuenta["propuestas"],
            "aceptadas": cuenta["aceptadas"],
            "tasa": round(cuenta["aceptadas"] / cuenta["propuestas"], 3) if cuenta["propuestas"] else None,
        }
    resumen["por_tipo"] = dict(por_tipo)
    resumen["por_config"] = {
        nombre: {
            "aceptadas": sum(t[1][nombre]["aceptadas"] for t in totales.items() if nombre in t[1]),
            "propuestas": sum(t[1][nombre]["propuestas"] for t in totales.items() if nombre in t[1]),
        }
        for nombre in CONFIGS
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
