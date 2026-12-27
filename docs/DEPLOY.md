# Deploy de prueba (Render, plan free)

`render.yaml` define dos servicios Docker: `style-studio-api` (FastAPI) y
`style-studio-web` (Next.js). `/corte` solo usa el motor de corte: no
necesita claves de IA (`FAKE_AI=1`).

Pasos (una vez, con cuenta de Render conectada al repo):
1. New > Blueprint > repo `LeonardoVenezia/style-studio`.
2. En `style-studio-web`, poner `NEXT_PUBLIC_API_URL` = URL publica de la API
   (se hornea en el build: hay que redeployar la web despues de cambiarla).
3. En `style-studio-api`, poner `CORS_ORIGINS` = URL publica de la web.
4. Abrir `<web>/corte` desde el celular.

Limites del plan free: el servicio duerme tras ~15 min sin uso (el primer
pedido tarda), disco efimero (los proyectos del taller no persisten; el
corte no guarda nada). La API es pesada (opencv, weasyprint), por eso no
entra en funciones serverless de Vercel (limite de tamano): si se usa Vercel,
solo la web, con la API en Render.

## Alternativa: Vercel (web + API liviana de corte)

El motor de corte solo necesita stdlib y pydantic, por eso `/corte` entra en
una funcion serverless sin las dependencias pesadas del resto de la API.
- `scripts/build_corte_api.sh` arma `dist/corte-api` (engine + api/corte.py +
  `corte_app/index.py`, requirements: fastapi y pydantic; ~1,6 MB).
  Probado en un venv limpio solo con esas dos librerias.
- API: proyecto Vercel con `dist/corte-api` como raiz. Web: proyecto Vercel
  con raiz `web/` y `NEXT_PUBLIC_API_URL` = URL de la API. En la API,
  `CORS_ORIGINS` = URL de la web (por defecto `*`).
- Esta API liviana no tiene rate limit propio (lo da la plataforma).

### Deploy hecho (prueba, Vercel hobby, 6-dic-2026)
- API: https://style-studio-corte-api.vercel.app (proyecto `style-studio-corte-api`,
  `cd dist/corte-api && vercel deploy --prod`; sin vercel.json: FastAPI se detecta solo).
- Web: https://style-studio-web-delta.vercel.app/corte (proyecto `style-studio-web`,
  raiz `web/`, build env `NEXT_PUBLIC_API_URL` = URL de la API).
- Aviso: si el proyecto de Vercel se vincula al repo de GitHub, cada push
  dispara un deploy desde la raiz del repo y pisa la API liviana con la
  API completa (rompe CORS). Los dos proyectos quedaron DESCONECTADOS de git
  (`vercel git disconnect`); se deployan a mano.

### Publicar de verdad: el alias no se mueve solo (27-dic-2026)

`vercel deploy --prod` crea el deploy y lo deja READY, pero el dominio
(`style-studio-web-delta.vercel.app`, `style-studio-corte-api.vercel.app`)
sigue apuntando al deploy anterior: los dos proyectos estan sin git, y el
alias queda clavado. Despues de deployar hay que asignarlo a mano:

```
curl -X POST -H "Authorization: Bearer $VERCEL_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"alias":"<dominio>"}' \
  https://api.vercel.com/v2/deployments/<deployment-id>/aliases
```

Sin ese paso la pagina sigue sirviendo el build viejo y parece que el deploy
no anduvo. El deployment id sale de `GET /v6/deployments?projectId=<id>&limit=1`.
