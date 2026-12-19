"""Diagnostico: compara el mapa declarado con el recuperado, tramo por tramo."""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from corpus import casos, ciego
from recuperar import recuperar

from engine.corte.geometry import seg_length


def largo_rango(p, pieza, i, j):
    pc = p.piece(pieza)
    return pc.outline.closed().sub_outline(i, j).length()

def main(cuales):
    for caso in casos():
        if caso.patron is None or caso.id not in cuales:
            continue
        p = caso.patron
        print("=" * 78)
        print(caso.id)
        for pc in p.pieces:
            segs = pc.outline.closed().segments
            print(f"  {pc.key} cut={pc.cut} fold={pc.fold}: " + " ".join(
                f"[{i}]{'L' if segs[i].__class__.__name__=='Line' else 'C'}{seg_length(segs[i]):.1f}" for i in range(len(segs))))
        print("  DECLARADO:")
        for s in p.seams:
            la = sum(largo_rango(p, k, i, j) for k, (i, j) in s.lado_a)
            lb = sum(largo_rango(p, k, i, j) for k, (i, j) in s.lado_b)
            print(f"    {s.name:16s} {s.lado_a} {la:7.2f}  <->  {s.lado_b} {lb:7.2f}  ease={s.ease_cm:+.2f}")
        oc = ciego(p)
        print("  RECUPERADO:")
        for s in recuperar(oc):
            la = sum(largo_rango(p, k, i, j) for k, (i, j) in s.lado_a)
            lb = sum(largo_rango(p, k, i, j) for k, (i, j) in s.lado_b)
            print(f"    {s.name:16s} {s.lado_a} {la:7.2f}  <->  {s.lado_b} {lb:7.2f}  ease={s.ease_cm:+.2f}")

if __name__ == "__main__":
    main(set(sys.argv[1:]))
