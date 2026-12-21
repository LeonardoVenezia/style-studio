#!/usr/bin/env bash
# Despliega la API del corte al proyecto de siempre, en un solo paso.
#
# Por que existe: el build borra `dist/corte-api`, y con el link borrado un
# `vercel deploy --yes` deja que Vercel cree un proyecto nuevo con el nombre de
# la carpeta (paso: creo `corte-api` en la cuenta del usuario). Aca el link se
# fija por nombre antes de cada deploy, asi que el deploy siempre va al proyecto
# existente. Ademas verifica /health al final: si la app no arranca, el comando
# falla y se ve.
#
# Uso:  VERCEL_TOKEN=... bash scripts/deploy_corte_api.sh
set -euo pipefail
PROYECTO=style-studio-corte-api
ALCANCE=leonardo-venezias-projects
URL=https://style-studio-corte-api.vercel.app
cd "$(dirname "$0")/.."

if [ -z "${VERCEL_TOKEN:-}" ]; then
  echo "falta VERCEL_TOKEN (token de Vercel del vault)" >&2
  exit 1
fi

bash scripts/build_corte_api.sh

cd dist/corte-api
# El proyecto se nombra siempre: nunca se deja que Vercel elija.
npx vercel link --yes --project "$PROYECTO" --scope "$ALCANCE" --token "$VERCEL_TOKEN" > /dev/null
npx vercel deploy --prod --yes --token "$VERCEL_TOKEN" | tail -3

for intento in 1 2 3 4 5 6; do
  if curl -fsS "$URL/health" > /dev/null 2>&1; then
    echo "health ok: $URL/health"
    exit 0
  fi
  sleep 5
done
echo "la API no responde /health despues del deploy" >&2
exit 1
