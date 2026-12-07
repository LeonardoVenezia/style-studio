#!/usr/bin/env bash
# Arma dist/corte-api: la API liviana de /corte lista para `vercel deploy`.
# Solo FastAPI + pydantic (el motor de corte no usa nada pesado).
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=dist/corte-api
rm -rf "$OUT" && mkdir -p "$OUT/api"
cp -r engine "$OUT/engine"
find "$OUT" -name __pycache__ -type d -prune -exec rm -rf {} +
cp api/__init__.py api/corte.py "$OUT/api/"
cp corte_app/index.py "$OUT/index.py"
printf 'fastapi>=0.115\npydantic>=2.7\n' > "$OUT/requirements.txt"
echo '3.12' > "$OUT/.python-version"
cat > "$OUT/vercel.json" <<'JSON'
{ "rewrites": [{ "source": "/(.*)", "destination": "/index.py" }] }
JSON
echo "listo: $OUT"; du -sh "$OUT"
