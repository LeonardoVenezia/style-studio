"""Genera los PDF imprimibles (y SVG) de las tres familias de corte.

Uso:  uv run python scripts/corte_pdf.py [directorio_salida] [talle]

Escribe corte_<familia>.pdf (A4 apilable, escala 1:1, con margenes) y
corte_<familia>.svg (vista previa) para pollera, pantalon, short y remera.
"""

from __future__ import annotations

import sys
from pathlib import Path

from engine.corte import (
    MedidasCuerpo,
    draft_pantalon,
    draft_pollera,
    draft_remera,
    draft_short,
)
from engine.corte.medidas import ParametrosCorte
from engine.corte.pdf import armar_plano, pattern_pdf
from engine.corte.svg import pattern_svg


def main() -> None:
    salida = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/corte_pdf")
    talle = sys.argv[2] if len(sys.argv) > 2 else "M"
    salida.mkdir(parents=True, exist_ok=True)
    medidas = MedidasCuerpo.desde_talle(talle)
    params = ParametrosCorte()
    for draft, nombre in (
        (draft_pollera, "pollera"),
        (draft_pantalon, "pantalon"),
        (draft_short, "short"),
        (draft_remera, "remera"),
    ):
        patron = draft(medidas, talle=talle)
        pdf = pattern_pdf(patron, params)
        plano = armar_plano(patron, params)
        (salida / f"corte_{nombre}.pdf").write_bytes(pdf)
        (salida / f"corte_{nombre}.svg").write_text(pattern_svg(patron, params=params))
        print(f"{nombre}: {plano.paginas} paginas A4 -> {salida}/corte_{nombre}.pdf")


if __name__ == "__main__":
    main()
