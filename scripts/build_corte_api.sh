#!/usr/bin/env bash
# Arma dist/corte-api: la API liviana de /corte lista para `vercel deploy`.
# Solo FastAPI + pydantic (el motor de corte no usa nada pesado).
set -euo pipefail
cd "$(dirname "$0")/.."
RAIZ="$PWD"
OUT=dist/corte-api
rm -rf "$OUT" && mkdir -p "$OUT/api"
cp -r engine "$OUT/engine"
find "$OUT" -name __pycache__ -type d -prune -exec rm -rf {} +
cp api/__init__.py api/corte.py api/ficha.py api/limites.py "$OUT/api/"
cp -r render "$OUT/render"
find "$OUT" -name __pycache__ -type d -prune -exec rm -rf {} +
cp corte_app/index.py "$OUT/index.py"
# httpx: api/limites.py lo importa para el contador de IA (Vercel Blob). Sin
# el, la funcion no arranca en produccion (ModuleNotFoundError: httpx) y todos
# los endpoints devuelven 500, /health incluido.
printf 'fastapi>=0.115\npydantic>=2.7\nhttpx>=0.27\nreportlab>=4.0\n' > "$OUT/requirements.txt"
echo '3.12' > "$OUT/.python-version"

# La app tiene que poder importarse tal como queda el paquete. Si falta un
# archivo (paso con api/limites.py: produccion devolvio 500), esto falla aca.
# Se importa desde adentro del paquete armado: si se corre desde la raiz del
# repo, Python encuentra `api/` del repo y la comprobacion no prueba nada.
PYBIN="$RAIZ/.venv/bin/python"
if [ ! -x "$PYBIN" ]; then
  PYBIN="$(command -v python3)"
fi
(
  cd "$RAIZ/$OUT"
  PYTHONPATH=. "$PYBIN" - <<'PYCODE'
import api.corte  # noqa: F401
import api.ficha  # noqa: F401
import index  # noqa: F401

print("import ok: api.corte + index")
PYCODE
)

echo "listo: $OUT"
du -sh "$OUT"
