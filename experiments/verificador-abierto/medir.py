"""Mide el experimento: ¿se puede recuperar el mapa de costuras por geometria?

Corre el corpus de `corpus.py` con tres configuraciones del recuperador
(estricta, con embebido, con embebido y fruncido) y compara el mapa
recuperado contra el declarado en el codigo.

La comparacion es por *componente*: el conjunto de segmentos que quedan
cosidos entre si formando una unidad (un costado, una sisa con su copa, la
cintura con la pretina). Asi no importa como se agrupe el mapa en costuras
(una costura 1:2 y dos 1:1 que unen los mismos bordes cuentan igual).

Por caso y configuracion:
- cubiertos / faltan: componentes declaradas que el recuperador reconstruyo
  exactamente / que no.
- extras: componentes recuperadas que el mapa no declara. Ojo: varias son
  costuras reales que el mapa no verifica (centro espalda contra centro
  delantera, por ejemplo), no errores de costura.
- fusiones: componentes recuperadas que mezclan dos declaradas (coser la
  sisa contra el escote). Es el error caro.
- verifica: el mapa recuperado deja pasar el molde bueno.
- detecta_roto: el mapa recuperado sigue detectando una pieza escalada 3 %.

Uso:
    python medir.py            # escribe resultados.json
"""

from __future__ import annotations

import json
import pathlib
import sys
from collections import Counter, defaultdict
from dataclasses import replace

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from corpus import Caso, ciego
from corpus import casos as casos_corpus
from recuperar import DESCARTES, recuperar

from api.corte import armar_corte
from engine.corte.geometry import Cubic, Line, Outline
from engine.corte.patron import CortePattern, SeamPair
from engine.corte.verificar import verificar

# La clase `ease` se mide pero no entra en las configuraciones de referencia: con
# la copa 1 cm mas larga que su sisa (D115) la ventana de ease no distingue la sisa
# de la espalda de la delantera, y el par cruzado puntua mas alto que el bueno
# (0,893 contra 0,882 en la remera M). Los numeros estan en el README.
CONFIGS: dict[str, tuple[str, ...]] = {
    "estricto": ("igual",),
    "embebido": ("igual", "embebido"),
    "fruncido": ("igual", "embebido", "fruncido"),
    "ease": ("igual", "ease"),
}
# Configuracion que ademas recibe el mapa declarado: las costuras con ease se
# consultan en el mapa en vez de buscarse por geometria (molde propio).
CON_DECLARACION = "con_declaracion"


def componentes(costuras: tuple[SeamPair, ...]) -> set[frozenset[tuple[str, int]]]:
    """Conjuntos de segmentos cosidos entre si (componentes conexas)."""
    padre: dict[tuple[str, int], tuple[str, int]] = {}

    def find(x: tuple[str, int]) -> tuple[str, int]:
        padre.setdefault(x, x)
        while padre[x] != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x

    for c in costuras:
        a = [(pieza, s) for pieza, (i, j) in c.lado_a for s in range(i, j)]
        b = [(pieza, s) for pieza, (i, j) in c.lado_b for s in range(i, j)]
        for na in a:
            for nb in b:
                if na == nb:
                    continue
                ra, rb = find(na), find(nb)
                if ra != rb:
                    padre[ra] = rb
    grupos: dict[tuple[str, int], set[tuple[str, int]]] = defaultdict(set)
    for x in list(padre):
        grupos[find(x)].add(x)
    return {frozenset(v) for v in grupos.values() if len(v) > 1}


def escalar_pieza(patron: CortePattern, pieza_key: str, factor: float) -> CortePattern:
    pieza = patron.piece(pieza_key)
    pts = pieza.outline.closed().points(n=8)
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)

    def mv(p: tuple[float, float]) -> tuple[float, float]:
        return (cx + (p[0] - cx) * factor, cy + (p[1] - cy) * factor)

    segs = []
    for s in pieza.outline.segments:
        if isinstance(s, Line):
            segs.append(Line(mv(s.a), mv(s.b)))
        else:
            segs.append(Cubic(mv(s.a), mv(s.c1), mv(s.c2), mv(s.b)))
    nueva = replace(pieza, outline=Outline(segs))
    piezas = tuple(nueva if p.key == pieza_key else p for p in patron.pieces)
    return replace(patron, pieces=piezas)


def _nombres_de(patron: CortePattern, comp: frozenset[tuple[str, int]]) -> list[str]:
    """Que costuras declaradas caen dentro de esta componente."""
    nombres = []
    for c in patron.seams:
        a = {(pieza, s) for pieza, (i, j) in c.lado_a for s in range(i, j)}
        b = {(pieza, s) for pieza, (i, j) in c.lado_b for s in range(i, j)}
        if (a | b) <= set(comp):
            nombres.append(c.name)
    return nombres


def _medir(
    patron: CortePattern,
    oculto: CortePattern,
    roto: CortePattern,
    comp_decl: set[frozenset[tuple[str, int]]],
    nodos_decl: dict[tuple[str, int], frozenset[tuple[str, int]]],
    rec: tuple[SeamPair, ...],
    params: object,
) -> dict[str, object]:
    """Mide un mapa recuperado contra el declarado, por componente y por molde."""
    comp_rec = componentes(rec)
    # Una componente declarada queda cubierta si el recuperador cosio todos
    # sus segmentos sin sacarlos de ella (vale partirla en pedazos: es la
    # misma costura, comparada mas fina).
    cubiertas = set()
    for d in comp_decl:
        dentro = [g for g in comp_rec if g <= d]
        if dentro and set().union(*dentro) == set(d):
            cubiertas.add(d)
    faltan = comp_decl - cubiertas
    fusiones = [g for g in comp_rec if len({nodos_decl[n] for n in g if n in nodos_decl}) > 1]
    extras = [g for g in comp_rec if not any(n in nodos_decl for n in g)]
    recall = len(cubiertas) / len(comp_decl) if comp_decl else 1.0
    # El mapa recuperado no declara bordes libres ni pasa el control de
    # forma: se mide solo con los controles que existian antes de este
    # carril, para comparar contra el mapa declarado.
    verif = verificar(
        replace(oculto, seams=rec), params=params, cobertura=False, forma=False  # type: ignore[arg-type]
    )
    det_rec = not verificar(
        replace(roto, seams=rec), params=params, cobertura=False, forma=False  # type: ignore[arg-type]
    ).ok
    if fusiones or not verif.ok:
        clase = "falla"
    elif recall == 1.0 and not extras:
        clase = "completo"
    elif recall == 1.0:
        clase = "completo_con_ruido"
    elif recall == 0.0:
        clase = "no_recupera"
    else:
        clase = "parcial"
    return {
        "costuras_recuperadas": len(rec),
        "componentes_recuperadas": len(comp_rec),
        "cubiertas": len(cubiertas),
        "faltan": len(faltan),
        "extras": len(extras),
        "fusiones": len(fusiones),
        "recall": round(recall, 3),
        "clase": clase,
        "verifica": verif.ok,
        "issues": [i.code for i in verif.issues][:4],
        "detecta_roto": det_rec,
        "faltan_nombres": sorted({n for f in faltan for n in _nombres_de(patron, f)}),
    }


def evaluar(caso: Caso, params: object) -> dict[str, object]:
    assert caso.patron is not None
    patron = caso.patron
    oculto = ciego(patron)
    comp_decl = componentes(patron.seams)
    nodos_decl: dict[tuple[str, int], frozenset[tuple[str, int]]] = {}
    for d in comp_decl:
        for n in d:
            nodos_decl[n] = d
    fila: dict[str, object] = {
        "caso": caso.id,
        "familia": caso.id.split("/")[0],
        "piezas": [p.key for p in patron.pieces],
        "segmentos": sum(len(p.outline.closed().segments) for p in patron.pieces),
        "costuras_declaradas": [c.name for c in patron.seams],
        "componentes_declaradas": len(comp_decl),
        "configs": {},
    }
    roto = escalar_pieza(patron, patron.pieces[0].key, 1.03)
    fila["detecta_declarado"] = not verificar(roto, params=params).ok  # type: ignore[arg-type]
    for nombre, clases in CONFIGS.items():
        rec = recuperar(oculto, clases)
        fila["configs"][nombre] = _medir(  # type: ignore[index]
            patron, oculto, roto, comp_decl, nodos_decl, rec, params
        )
    # Con el mapa declarado disponible (molde propio) las costuras con ease se
    # consultan, no se buscan: el par lo dice el mapa y solo se comprueba que sus
    # largos entren en la ease declarada.
    DESCARTES.clear()
    rec_decl = recuperar(oculto, CONFIGS["fruncido"], declaradas=patron.seams)
    fila["declaradas_descartes"] = dict(DESCARTES)
    fila["configs"][CON_DECLARACION] = _medir(  # type: ignore[index]
        patron, oculto, roto, comp_decl, nodos_decl, rec_decl, params
    )
    return fila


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


def main() -> None:
    filas = []
    errores = []
    for caso in casos_corpus():
        if caso.patron is None:
            errores.append({"caso": caso.id, "error": caso.error})
            continue
        _, params = armar_corte(_pedido(caso.id))
        filas.append(evaluar(caso, params))

    resumen: dict[str, object] = {
        "casos": len(filas),
        "errores": errores,
        "detecta_declarado": sum(1 for f in filas if f["detecta_declarado"]),
        "por_config": {},
    }
    for nombre in (*CONFIGS, CON_DECLARACION):
        declaradas = sum(f["componentes_declaradas"] for f in filas)  # type: ignore[misc]
        cubiertas = sum(f["configs"][nombre]["cubiertas"] for f in filas)  # type: ignore[index]
        clases = Counter(f["configs"][nombre]["clase"] for f in filas)  # type: ignore[index]
        por_familia: dict[str, Counter[str]] = defaultdict(Counter)
        for f in filas:
            por_familia[f["familia"]][f["configs"][nombre]["clase"]] += 1  # type: ignore[index]
        # Cobertura por componente: cuantas de las declaradas se reconstruyeron exactas
        # y de que costura es cada una que falta (por el nombre declarado). No dice nada
        # sobre si el molde entero quedo completo: eso va abajo, por molde.
        faltan_por_nombre = Counter(
            n for f in filas for n in f["configs"][nombre]["faltan_nombres"]  # type: ignore[index]
        )
        # Estado por molde con motivo: un molde al 65 % de sus componentes no es un
        # molde roto, y "parcial" y "falla" no son lo mismo.
        no_completos = [
            {
                "caso": f["caso"],
                "clase": f["configs"][nombre]["clase"],  # type: ignore[index]
                "cubiertas": f["configs"][nombre]["cubiertas"],  # type: ignore[index]
                "declaradas": f["componentes_declaradas"],
                "faltan": f["configs"][nombre]["faltan_nombres"],  # type: ignore[index]
                "fusiones": f["configs"][nombre]["fusiones"],  # type: ignore[index]
                "verifica": f["configs"][nombre]["verifica"],  # type: ignore[index]
            }
            for f in filas
            if f["configs"][nombre]["clase"] != "completo"  # type: ignore[index]
        ]
        resumen["por_config"][nombre] = {
            "componentes": {
                "declaradas": declaradas,
                "cubiertas": cubiertas,
                "recall": round(cubiertas / declaradas, 3) if declaradas else 1.0,
                "faltan_por_nombre": dict(faltan_por_nombre.most_common()),
            },
            "por_molde": {
                "clases": dict(clases),
                "por_familia": {k: dict(v) for k, v in por_familia.items()},
                "verifican": sum(1 for f in filas if f["configs"][nombre]["verifica"]),  # type: ignore[index]
                "detectan_roto": sum(1 for f in filas if f["configs"][nombre]["detecta_roto"]),  # type: ignore[index]
                "no_completos": no_completos,
            },
            "extras": sum(f["configs"][nombre]["extras"] for f in filas),  # type: ignore[index]
            "fusiones": sum(f["configs"][nombre]["fusiones"] for f in filas),  # type: ignore[index]
            # Por que se cayo una declarada: no cierra contra lo medido, o el tramo
            # no existe con esos indices. Se cuentan por separado.
            "declaradas_descartes": dict(
                sum(
                    (Counter(f.get("declaradas_descartes", {})) for f in filas),  # type: ignore[arg-type]
                    Counter(),
                )
            ),
        }

    salida = pathlib.Path(__file__).resolve().parent / "resultados.json"
    salida.write_text(
        json.dumps({"resumen": resumen, "filas": filas}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(json.dumps(resumen, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
