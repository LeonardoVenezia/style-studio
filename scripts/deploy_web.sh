#!/usr/bin/env bash
# Despliega la web y deja el dominio apuntando al deployment nuevo.
#
# Por que existe: el proyecto `style-studio-web` no esta conectado a Git (se
# desconecto a proposito, para que un push no dispare un deploy desde la raiz del
# repo y pise la API liviana). Se deploya a mano, y `vercel deploy --prod` deja el
# deployment READY pero NO mueve el dominio: el alias queda clavado en el deploy
# anterior y el sitio sigue sirviendo el build viejo, como si el deploy no hubiera
# andado. Aca se asigna el alias a mano y se verifica que haya quedado en el
# deployment nuevo: si no quedo, el comando falla y se ve.
#
# Uso:  VERCEL_TOKEN=... bash scripts/deploy_web.sh
set -euo pipefail
PROYECTO=style-studio-web
ALCANCE=leonardo-venezias-projects
DOMINIO=style-studio-web-delta.vercel.app
API=https://api.vercel.com
cd "$(dirname "$0")/.."

if [ -z "${VERCEL_TOKEN:-}" ]; then
  echo "falta VERCEL_TOKEN (token de Vercel del vault)" >&2
  exit 1
fi

if ! command -v jq > /dev/null 2>&1; then
  echo "falta jq (lo usa para leer la API de Vercel)" >&2
  exit 1
fi

api() { curl -fsS -H "Authorization: Bearer ${VERCEL_TOKEN}" "$@"; }

echo "== proyecto"
PROYECTO_ID="$(api "${API}/v9/projects/${PROYECTO}" | jq -r '.id')"
if [ -z "${PROYECTO_ID}" ] || [ "${PROYECTO_ID}" = "null" ]; then
  echo "no encuentro el proyecto ${PROYECTO} en la cuenta" >&2
  exit 1
fi

echo "== deploy desde web/ (main: $(git rev-parse --short HEAD))"
cd web
npx --yes vercel link --yes --project "${PROYECTO}" --scope "${ALCANCE}" --token "${VERCEL_TOKEN}" > /dev/null
npx --yes vercel deploy --prod --yes --token "${VERCEL_TOKEN}" | tail -3
cd ..

echo "== deployment nuevo"
NUEVO="$(api "${API}/v6/deployments?projectId=${PROYECTO_ID}&limit=1&target=production" \
  | jq -r '.deployments[0].uid')"
if [ -z "${NUEVO}" ] || [ "${NUEVO}" = "null" ]; then
  echo "no pude leer el deployment nuevo del proyecto ${PROYECTO}" >&2
  exit 1
fi
ESTADO="$(api "${API}/v6/deployments?projectId=${PROYECTO_ID}&limit=1&target=production" \
  | jq -r '.deployments[0].state')"
echo "${NUEVO} (${ESTADO})"
if [ "${ESTADO}" != "READY" ]; then
  echo "el deployment no quedo READY (${ESTADO}): no toco el alias" >&2
  exit 1
fi

echo "== alias ${DOMINIO}"
api -X POST -H "Content-Type: application/json" \
  -d "{\"alias\":\"${DOMINIO}\"}" \
  "${API}/v2/deployments/${NUEVO}/aliases" > /dev/null

APUNTA="$(api "${API}/v4/aliases?limit=100" \
  | jq -r --arg d "${DOMINIO}" '.aliases[]? | select(.alias == $d) | .deploymentId')"
if [ "${APUNTA}" != "${NUEVO}" ]; then
  echo "el alias quedo en ${APUNTA:-ningun deployment} y el nuevo es ${NUEVO}" >&2
  echo "el sitio sigue sirviendo el build viejo" >&2
  exit 1
fi
echo "${DOMINIO} -> ${NUEVO}"

echo "== la web responde"
for intento in 1 2 3 4 5 6; do
  if curl -fsS -o /dev/null "https://${DOMINIO}/corte"; then
    echo "ok: https://${DOMINIO}/corte"
    exit 0
  fi
  sleep 5
done
echo "la web no responde /corte despues del deploy" >&2
exit 1
