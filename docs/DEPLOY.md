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
