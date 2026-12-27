# Progreso

Estado real, verificado ejecutando. No se marca como hecho nada que no haya
pasado tests.

## Hito 1 — Cimientos

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] Repo git, rama `main`, Makefile, `.env.example`.
- [x] Unidades cm/pulgadas, redondeo explicito, densidad (gauge).
- [x] IR de patrones (ops, pasos, secciones, medidas, uniones).
- [x] Especificacion `GarmentSpec` y `PatternParams` con listas cerradas.
- [x] i18n es/en (catalogos con las mismas claves).
- [x] Cliente de IA OpenAI-compatible, cache por hash, reintentos, log de costo.
- [x] `FAKE_AI=1` y cliente falso.
- [x] Sondeo de capacidades y `GET /health/ai`.
- [x] Tests del hito y commit de cierre.

**Documentacion de Refuseless leida (2026-11-09):** API compatible con
OpenAI Chat Completions en `https://api.refuseless.com/v1`, modelo
`deepseek-v4.1-flash-fast`, `response_format` pasado tal cual. La
documentacion no afirma explicitamente entrada de imagenes para este id, asi
que el sondeo las verifica en runtime y falla con mensaje claro si no las
acepta.

**Sondeo real:** no habia `AI_API_KEY` en el entorno al construir el hito. No
se probo contra el endpoint real. Todo quedo verificado con `FAKE_AI=1` y con
un cliente simulado en los tests. Ver `DECISIONS.md` D001.

## Hito 2 — Catalogo de puntos y graficos SVG

Completado y verificado.

- [x] Catalogo declarativo con: jersey, bobo, arroz, musgo, elasticos 1x1/2x2/3x1,
  canale ingles, trenzas 2/2 y 3/3 (frente y atras), ochitos, calado basico,
  bobos, nido de abeja, punto bajo, medio punto alto, punto alto y anillo
  magico.
- [x] Cada punto declara multiplo, vueltas, operaciones y notas; el motor de
  prendas ajusta conteos al multiplo.
- [x] Graficos SVG generados desde las mismas operaciones, con grilla,
  numeros de vuelta, leyenda y accesibilidad (`title`/`desc`).
- [x] Validacion automatica del catalogo y tests de render (XML valido).
- [x] `ruff` y `mypy` en verde.

**ASUNCION:** canale ingles se representa como columnas atomicas
(`brk`/`brp`) para que el simulador pueda contar puntos; el texto explica la
tecnica. El nido de abeja es una representacion simplificada con cruces
alternados. Ver `docs/fuentes.md`.

## Hito 3 — Simulador de puntos

Completado y verificado.

- [x] `engine/simulator/` interpreta la IR final vuelta por vuelta.
- [x] Comprueba consumo exacto, conteo declarado, total de aumentos y
  disminuciones por seccion, medidas objetivo con tolerancia y uniones.
- [x] Errores tipados (`Issue`) y `SimulationReport.raise_if_failed()`.
- [x] Tests unitarios y de propiedades con hypothesis (patrones validos,
  mutaciones que deben fallar y uniones).
- [x] `ruff` y `mypy` en verde; suite completa en verde.

## Hito 4 — Pullover raglan top-down

Completado y verificado.

- [x] Generador `engine/garments/raglan.py`: canesu compuesto (aumentos de
  cuerpo y mangas en la misma vuelta o separados), separacion de mangas con
  montado de axila, cuerpo circular, mangas y puños.
- [x] Planificacion determinista de conteos: busca axila y aumentos que mejor
  cierran el contorno de busto y brazo; ajusta a multiplos de 4/2.
- [x] Variantes: escotes crew, V, barco, cuello alto, embudo y cuadrado;
  largos de cuerpo cropped/hip/tunic/long; mangas corta, tres cuartos y larga.
  Sin mangas se rechaza con error claro (familia de chaleco, hito posterior).
- [x] Canesu con aumentos en vueltas alternas; si el largo de manga o la
  profundidad de sisa no cierran, usa aumentos en cada vuelta y lo advierte.
- [x] Texto determinista es/en, esquema SVG de medidas y PDF con ReportLab.
- [x] Simulador en verde para 224 combinaciones de talle x grosor de hilo x
  ajuste, y para todas las variantes de escote/largo; tests de propiedades con
  densidades y medidas generadas.
- [x] Golden talle M (DK 22 pts/30 vtas): cuello 80, canesu 80->328, cuerpo
  200->220, mangas 74->40, puños 40; profundidad de canesu 25 cm.
- [x] `ruff` y `mypy` en verde; suite completa (400 tests) en verde.

**ASUNCION:** el canesu, cuerpo y mangas se generan en jersey; si se pide otro
punto base se advierte y se teje jersey (el catalogo de texturas se integrara
en un hito posterior). Ver `DECISIONS.md` D010.

## Hito 5 — Percepcion (preprocesado, extractor, color y motivos)

Completado y verificado con tests; la IA real no se probo por falta de clave.

- [x] `vision/preprocess.py`: valida formato/tamano/pixeles, corrige orientacion
  EXIF, elimina metadatos, redimensiona a 1344 px y genera recortes de pecho,
  puno y textura.
- [x] `ai/prompts/extractor_v1.py`: prompt versionado, observaciones antes de
  clasificar, listas cerradas y esquema JSON derivado de `GarmentSpec`.
- [x] `ai/extractor.py`: N muestras (3 por defecto), validacion Pydantic,
  reparacion acotada (2 reintentos), votacion campo por campo, confianza por
  acuerdo, desacuerdos e incertidumbres; tolera muestras invalidas si queda al
  menos una valida.
- [x] Cache por hash de imagen + prompt en el cliente existente; uso de tokens
  y costo agregados por extraccion.
- [x] `vision/color.py`: cuantizacion k-means en Lab, paleta ordenada y
  limpieza de pixeles aislados.
- [x] `vision/repeat.py`: deteccion de periodo por autocorrelacion y ajuste del
  motivo a un divisor del total de puntos.
- [x] `vision/segmentation.py`: interfaz intercambiable, no-op y heuristica por
  color de borde (rembg/SAM quedan como implementaciones futuras).
- [x] `evals/`: 3 casos sinteticos, reporte por campo y por version de prompt;
  `make eval` usa `FAKE_AI=1` si no hay clave. `make demo` genera texto, SVG y
  PDF verificados.
- [x] Tests de preprocesado, color, repeticion, segmentacion, extractor
  (votacion/reparacion/muestras invalidas), eval y schema.
- [x] `ruff` y `mypy` en verde; suite completa en verde.

**Limitacion honesta:** las imagenes de `evals/` son sinteticas, no fotos
reales; con `FAKE_AI=1` la precision de 1.0 mide el flujo y la votacion sobre
respuestas grabadas, no la vision del modelo. No habia `AI_API_KEY` para correr
la evaluacion real. Ver `DECISIONS.md` D011 y D012.

## Hito 6 — API y flujo web completo

Completado y verificado con tests y build de Next.js.

- [x] `engine/serialization.py`: conversion JSON de la IR completa (secciones,
  pasos, ops, medidas, materiales, advertencias y uniones) para API y
  almacenamiento.
- [x] `api/storage.py`: SQLite para patrones e imagenes; vencimiento de imagenes
  configurable con `IMAGE_TTL_HOURS`.
- [x] `api/ratelimit.py`: limite en memoria por IP, configurable con
  `RATE_LIMIT_PER_MINUTE`.
- [x] Endpoints: `POST /analyze` (multipart, preprocesado + extractor),
  `POST /pattern` (motor + simulador + texto), `GET /pattern/{id}`,
  `GET /pattern/{id}/pdf`, `GET /pattern/{id}/svg` y `GET /stitches`.
- [x] Validacion de subida (tipo/tamano), error 413/422/429/503/502 con mensajes
  claros; el patron solo se devuelve si el simulador pasa.
- [x] Web Next.js + TypeScript + Tailwind mobile-first: foto, confirmacion
  editable de atributos con confianza/incertidumbres, talle/hilo/muestra,
  vista de medidas/materiales/advertencias e instrucciones, descarga de PDF y
  esquema SVG.
- [x] Tests de API: flujo completo analyze -> pattern -> PDF/SVG, imagen
  invalida, variante imposible, patron inexistente y limite de tasa.
- [x] `npm run build` de la web en verde; `ruff`, `mypy` y suite completa en
  verde (424 tests).

**Limitacion honesta:** el flujo end-to-end se verifico con `FAKE_AI=1`; no
habia `AI_API_KEY` para probar la vision real. La web no se probo con
automatizacion de navegador (restriccion del entorno); se verifico el build de
produccion y la API por tests.

## Hito 7 — Redactor y crítico (IA #2)

Completado y verificado con tests; la IA real no se probó por falta de clave.

- [x] `ai/prompts/writer_v1.py`: prompt versionado que prohíbe cambiar o
  agregar números y recibe el texto canónico ya calculado.
- [x] `ai/writer.py`: reescritura con validación determinista de todos los
  números contra el texto canónico + la IR; reparación acotada (máx. 3
  intentos) y plantilla determinista como fallback garantizado.
- [x] `ai/prompts/critic_v1.py` y `ai/critic.py`: crítica informativa con foto,
  `GarmentSpec` y resumen del patrón; salida JSON validada con Pydantic,
  reparación acotada y fallback vacío. Nunca modifica el patrón.
- [x] Endpoints `POST /pattern/{id}/rewrite` y `POST /pattern/{id}/critique`;
  el segundo usa la imagen guardada y respeta su vencimiento.
- [x] Web: botones "Mejorar redacción" y "Revisar con IA"; las observaciones
  del crítico se muestran como advertencias separadas del patrón.
- [x] Tests de redactor (texto canónico, número inventado reparado, fallback,
  coma decimal, idioma) y crítico (fake, reparación de JSON, fallback).
- [x] `ruff`, `mypy`, suite completa (434 tests) y build de Next.js en verde.

**Limitación honesta:** la validación de números es por conjunto de valores
permitidos (texto canónico + IR); no detecta un número correcto usado en el
contexto equivocado. La garantía fuerte sigue siendo la plantilla determinista
y el simulador, no la IA. No había `AI_API_KEY` para probar el modelo real.

## Hito 8 — Más familias de prenda

Completado con limitaciones declaradas; tests, `ruff`, `mypy` y suite completa
(1578 tests) en verde.

- [x] `engine/garments/flat.py`: pullover hombro caído, cardigan y chaleco en
  piezas planas rectangulares; piezas de cuerpo, mangas, puños, cuello y tapas
  de botones; uniones de costura declaradas y verificadas por el simulador.
- [x] `engine/garments/yoke.py`: pullover con canesú circular top-down,
  aumentos uniformes sin líneas de raglán, separación de cuerpo/mangas,
  disminuciones de manga y puños; el largo del canesú se acorta para mangas
  cortas.
- [x] `engine/garments/set_in.py`: pullover con manga encajada en piezas
  planas, sisa y copa simplificadas con disminuciones parejas en los bordes.
- [x] Despacho en `engine/garments/__init__.py` para las cinco familias y
  errores claros para técnicas/construcciones no soportadas.
- [x] `engine/text.py` detecta el montaje inicial de las piezas planas y no
  imprime “0 puntos”; los textos de canesú, sisa y copa usan claves i18n es/en.
- [x] `render/schematic.py` y `render/pdf.py` eligen esquema genérico para las
  familias nuevas; la API usa el despachador SVG genérico.
- [x] Tests nuevos: combinaciones de talle/hilo/ajuste, variantes de largo y
  escote, patrones golden, advertencias, texto/SVG/PDF y casos imposibles.

**Limitaciones honestas:** el canesú genera guardas de jacquard (fair isle)
con motivos geométricos originales (ver `DECISIONS.md`, "Guardas de jacquard
en el canesú circular"); intarsia y mosaico siguen sin gráfico
(`warning.colorwork_not_charted`). El cardigan no incluye
ojales ni forma de escote; el chaleco no lleva bandas ni forma de sisa. La
manga encajada usa una copa simplificada (`warning.set_in_simplified`) y no
modela hileras cortas. Las piezas planas se cosen y no son prendas sin
costuras. Ver `DECISIONS.md` D015.

## Hito 9 — Accesorios y piezas del hogar

Completado parcialmente, con limitaciones declaradas; tests, `ruff`, `mypy` y
suite completa (1982 tests) en verde.

- [x] `engine/garments/accessories.py`: gorro, bufanda, cuello circular,
  mitones, medias tubulares, chal rectangular y manta rectangular.
- [x] `PatternParams.dimensiones_cm`: medidas propias para accesorios (por
  ejemplo `head`, `width`, `length`, `palm`, `foot_length`), con defaults
  documentados como ASUNCIÓN.
- [x] Gorro: borde en elástico, cuerpo y corona con disminuciones repartidas
  hasta 4 puntos; bufanda, chal y manta como paneles rectangulares; cuello en
  tubo de elástico 2x2.
- [x] Mitones: piezas planas de mano y pulgar que se cosen; medias: tubo con
  puño, pierna, pie y puntera con disminuciones.
- [x] Render genérico de accesorios en SVG y PDF; textos es/en con secciones y
  advertencias propias.
- [x] Tests de todas las combinaciones talle/hilo, medidas propias,
  advertencias y texto/SVG/PDF.

**Limitaciones honestas:** no hay guantes con dedos; las medias no incluyen
talón (son tubulares); los mitones son piezas planas simplificadas; el chal y
la manta son rectangulares, no triangulares ni modulares. La bufanda en jersey
puede enrollarse. Ver `DECISIONS.md` D016.

## Hito 10 — Crochet

Completado con limitaciones declaradas; tests, `ruff`, `mypy` y suite completa
(2013 tests) en verde.

- [x] `engine/garments/crochet.py`: amigurumi en esfera, cilindro y cono;
  granny square simplificado y bufanda plana en crochet.
- [x] Amigurumi con anillo mágico, aumentos y disminuciones de 6 puntos por
  vuelta; formas elegidas con `spec.forma` (`straight` esfera, `boxy`
  cilindro, `a_line`/`curved` cono).
- [x] Medidas propias `diameter`, `height` y `size` en `dimensiones_cm`.
- [x] Punto base de crochet (`crochet_sc`, `crochet_hdc`, `crochet_dc`) y
  ganchillo por grosor de hilo.
- [x] Texto, SVG y PDF para crochet; apertura con anillo mágico o cadenas y
  remate específico de crochet.
- [x] Tests de todas las formas y grosores de hilo, medidas propias, texto,
  SVG y PDF.

**Limitaciones honestas:** el granny square es un cuadrado sólido simplificado,
no el motivo clásico de grupos; no hay cambios de color ni uniones de módulos;
la densidad de crochet usa la tabla de referencia de dos agujas editable. El
amigurumi no incluye relleno ni detalles de ensamblaje. La categoría **Manta**
en crochet se despacha como un módulo granny square: no calcula una manta
completa ni la unión de módulos. Ver D017.

## Hito 11 — Pulido

Completado con las limitaciones de despliegue indicadas; tests, `ruff`, `mypy`
y build de la web en verde.

- [x] API: cabeceras de seguridad, compresión GZip, CORS configurable por
  `CORS_ORIGINS`, límite de tasa también en `/pattern`, caché privada para
  PDF/SVG.
- [x] Web: contador de vueltas por sección en modo tejiendo, botones
  anterior/siguiente/reiniciar y Wake Lock opcional.
- [x] Web: guardar, cargar y borrar proyectos en localStorage, incluyendo el
  patrón, el texto y la posición del contador.
- [x] Web: medidas propias por categoría, incluyendo accesorios y crochet.
- [x] Accesibilidad: enlace para saltar al contenido, `aria-current` en pasos,
  región de estado `aria-live`, `aria-busy`, foco visible en todos los
  controles, reducción de movimiento y mayor contraste.
- [x] Rendimiento: build standalone de Next, compresión y memoización del
  listado de vueltas.
- [x] Despliegue: `Dockerfile` de API, `web/Dockerfile`, `docker-compose.yml`,
  `.dockerignore` y `docs/despliegue.md`.
- [x] `make examples` ahora funciona con `scripts/generate_examples.py`.
- [x] Tests de cabeceras de seguridad y suite completa.

**Limitaciones:** no hay autenticación ni proyectos compartidos entre
dispositivos; SQLite es para una instancia pequeña; el Wake Lock depende del
navegador; no se ejecutó Playwright e2e en este entorno.

## Correcciones posteriores al hito 11

- [x] La pantalla de medidas distingue prendas de accesorios: el talle solo se
  muestra para pullover, cardigan y chaleco; los accesorios usan únicamente sus
  medidas. Se ocultan escote, largos y ajuste cuando no aplican.
- [x] La pantalla de confirmación limita las técnicas a las soportadas por la
  categoría y normaliza la selección al cambiar de categoría; las categorías
  sin familia se marcan antes de generar.
- [x] Bolso rectangular soportado en dos agujas/circular y crochet; pieza plana
  genérica para fotos no reconocidas. Se declaran las limitaciones (sin asas,
  forro, cierre ni módulos unidos).
- [x] Mitones: de cuatro secciones repetidas a dos piezas reutilizables (mano y
  pulgar), con nota de armado; esquema SVG y PDF con forma de mitón en lugar de
  un rectángulo.
- [x] Los textos de accesorios ya no muestran un talle que no aplica; se
  mantiene el talle solo en prendas.
- [x] Mensajes de error de la web traducidos para técnicas, categorías y
  proporciones no soportadas.
- [x] Tests nuevos de bolso, pieza plana, mitones y crochet; 2136 tests en
  verde, `ruff`/`mypy` limpios y build de la web en verde. El SVG/PDF del mitón
  se verificó visualmente con una silueta y el pulgar adjunto.
- [x] Esquema del bolso reemplazado por un dibujo técnico con cuerpo, textura de
  tejido, línea de doblez, costuras y asas punteadas marcadas como opcionales
  (no incluidas). Verificado en SVG y PDF para dos agujas y crochet.


## Corrección de clasificación: cuadrado de crochet

- [x] La foto de un cuadrado de crochet se clasificaba como bolso. Se agregó
  `granny_square` al esquema y la UI, y el prompt `extractor-v2` prohíbe
  clasificar un panel cuadrado plano como bolso si no hay asas, abertura o
  volumen.
- [x] Verificado con la API real: la misma foto ahora devuelve
  `categoria=granny_square`, `tecnica=crochet`, `construccion=modules`.
- [x] El granny square tiene esquema SVG/PDF propio (cuadrado, textura, rondas,
  borde y medidas) y la UI pide el lado del cuadrado.
- [x] Tests de categoría, prompt, esquema y PDF; suite completa en verde.

## Mejora de presentación: texto comercial y diagramas de piezas (2026-11-10)

Objetivo: que el patrón se lea como uno comprado y que el esquema sea un
diagrama útil (no una silueta decorativa), sin romper la regla “la IA
interpreta; el código calcula” (ningún número ni dibujo generado por IA).

- [x] `engine/blocks.py`: capa de bloques tipados (compartida por texto y PDF)
  que comprime vueltas de forma **solo presentacional** —rangos de vueltas
  idénticas y ciclos con progresión (relleno enmascarado, nota que se repite),
  anclados en la vuelta con nota y con conteo final declarado— sin alterar la
  IR. Glosario automático de las abreviaturas usadas.
- [x] `engine/text.py`: instrucciones siempre abreviadas con glosario (estilo
  patrón comercial), independiente del nivel; firma de `render_pattern_text`
  intacta. Raglán demo: 438 → ~115 líneas.
- [x] `render/draw.py` + `render/schematic.py`: diagramas de **piezas
  paramétricos derivados de la IR** (perfil de puntos por sección, medidas y
  gauge): contorno según la progresión de puntos, cotas y conteos
  `inicio → fin`, por familia (paneles/accesorios y conjunto de piezas en
  prendas). Un único SVG para web y PDF; determinista.
- [x] `render/pdf.py`: formato comercial (portada, esquema embebido vía
  svglib, tablas de materiales/medidas, glosario, secciones) renderizado desde
  los mismos bloques. `pyproject.toml` declara `svglib>=1.5` con fallback si
  no está disponible.
- [x] Commits: `daf4489` (texto/bloques), `daa06d9` (siluetas, sustituido),
  `184fe90` (PDF), `cd0fe4d` (diagramas de piezas). Demo regenerada.
- [x] Verificación: **2136 tests** en verde, `ruff` limpio, `mypy` estricto en
  `engine/` limpio, `make demo` OK. (3 aserciones de dibujo ajustadas en
  `tests/test_accessories.py`, `tests/test_flat.py`, `tests/test_crochet.py`).

**Limitaciones:** contornos de prenda simplificados por familia (sin
escote/sisa/copa finos donde la IR no lo expone); en este entorno `svglib` no
se instaló en el venv, así que el PDF puede generarse sin el esquema embebido
(hay fallback; con `svglib` instalado se incrusta). La web aún no refleja la
misma maquetación jerárquica que el PDF. Ver `DECISIONS.md` D021.

## Calidad de mercado (2026-11-11)

Diagnóstico y rumbo en `DECISIONS.md` D022 y D023.

- [x] Correcciones: elástico como repetición (`*1 der, 1 rev*`), densidad de
  crochet CYC por punto (antes usaba la de dos agujas y las medidas eran
  falsas), claves i18n crudas en el PDF (más un test que lo impide), vuelta de
  separación de mangas explícita, granny square real en redondo.
- [x] Escalado: sisa del raglán con la tabla (antes 25 → 14 cm entre M y L),
  mangas con intervalo único. Tests de propiedades.
- [x] Todos los talles en un patrón con notación `a (b, c)` y prueba de ida y
  vuelta por talle.
- [x] Documento de 14 secciones y PDF comercial (talle resaltado, A4/Carta,
  imprimir, marcadores, página X de Y), esquema de pullover con cotas por
  letra, diagrama de granny por vueltas.
- [x] CLI `make patron ARCHIVO=examples/sueter-raglan.yaml TALLE=M` y 4
  ejemplos.
- [x] Verificación: **2255 tests** (15 omitidos: familias no soportadas por
  técnica), `ruff` y `mypy` en verde, `tsc` de la web en verde.

**Pendiente (no hecho):** reproducir motivos complejos de la foto (capa de
diseño); evaluaciones con fotos reales; gráficos de calado/jacquard en el
PDF; esquemas con letras para cardigan, chaleco y accesorios; la web todavía
muestra el texto de un talle (el PDF ya trae todos).

## Texturas y prendas en piezas (2026-11-11, continuación)

- [x] Paneles de textura (trenzas, calados, bodoques, nido de abeja) en
  raglán, canesú circular, hombro caído, cárdigan y chaleco, con gráfico en
  el PDF (recuadro de repetición y numeración de puntos).
- [x] Manga encajada reescrita con construcción clásica (sisa al ancho de
  espalda, copa estándar, operación "cerrar pts" simulada).
- [x] Jersey plano real (revés al revés) y elástico en el borde inferior de
  las piezas; elásticos planos del catálogo corregidos.
- [x] Web: texturas en español, con botón para quitarlas.
- [x] Verificación: **2305 tests**, `make lint` y `tsc` en verde.

**Pendiente:** panel en manga encajada; escote con forma en piezas planas;
evaluación con fotos reales; capa de diseño para motivos complejos.

## Pendientes resueltos (2026-11-11, continuación 2)

- [x] Panel de textura en manga encajada (sisa con cierre y disminuciones).
- [x] Escote redondo en manga encajada, hombro caído y chaleco.
- [x] Compensación del ancho de las trenzas con la muestra medida (web, CLI).
- [x] `make eval-fotos`: IA por campo + rúbrica del patrón; probado con la IA
  real sobre la imagen de prueba.
- [x] Verificación: **2320 tests**, `make lint` y `tsc` en verde.

**Pendiente (resuelto en la continuación 3, salvo las fotos):** cargar 20–30
fotos con derechos claros en `evals/photos/` y correr `make eval-fotos`.

## Cualquier tejido, varias fotos y capa de diseño (2026-11-11, continuación 3)

- [x] Hasta 4 fotos por análisis y aviso de calidad medido (D026).
- [x] Ninguna combinación de la IA sin patrón: ruteo a la familia más
  cercana con advertencia; prendas, gorro, cuello y chal de crochet (D026).
- [x] Escote del cárdigan en V o redondo (D027).
- [x] Capa de diseño para motivos radiales de crochet (D028); probado con la
  IA real sobre la imagen de prueba.
- [x] Verificación: **2411 tests**, `make lint` y `tsc` en verde.

**Pendiente:** fotos reales para `make eval-fotos`; escote en V de pullover;
guantes con dedos; jacquard como gráfico de color; formas de pétalo
(picos, arcos de cadenas) en los motivos.

## Formato comparado con patrones comerciales (2026-11-12)

- Hecho: gráfico de símbolos de crochet (motivos, granny), esquema por
  letras del cárdigan y del chaleco, texto del escote en V en ciclos,
  elástico 2x2 en todos los talles, tapas de botones izquierda/derecha,
  lectura del gráfico en plano. Ver D029.
- Verificado: suite completa, `make lint` en verde.
- Pendiente: retícula de colores (jacquard), fotos reales para `make eval-fotos`.

## Comparación con patrones de internet (2026-11-16)

- [x] Canesú circular legible en todos los talles (6 vueltas de aumento). D031.
- [x] Gorro de dos agujas: respeta el elástico, corona en el elástico o en
  gajos, cierre pasando la hebra; esquema como silueta con textura. D031.
- [x] Extractor v4 (agujas vs crochet por la superficie) y descripción libre
  antes de analizar. Verificado con la IA real: el gorrito de elástico ahora
  sale de dos agujas; el osito (foto chica, lana peluda) sigue saliendo crochet
  y se corrige con la descripción o en la confirmación.
- [x] Foto de la persona en la portada del PDF.
- [x] Guía humana (segunda pasada de IA, sin números, validada). Probada con
  la IA real sobre el gorro.
- [x] Amigurumi en piezas (agujas y crochet). D033.
- [x] Gráfico de jacquard del canesú. D032.

## Amigurumi en piezas, crochet y dos agujas (2026-11-16)

- Hecho: el amigurumi deja de ser una bola. Ahora es un juguete en piezas
  (cabeza, cuerpo, 2 brazos, 2 piernas y, según la figura, 2 orejas, hocico y
  cola) con relleno y armado calculados: posición de ojos, orejas, brazos,
  piernas y cola en vueltas/hileras reales (`Pattern.finishing`).
- Plantillas `bear`, `bunny`, `cat` y `generic` (`GarmentSpec.figura`, la
  elige la IA; sin figura, muñeco sin orejas). Escalan con la altura
  sentado (`dimensiones_cm["height"]`, o una por defecto según el hilo).
- Crochet: espiral desde anillo mágico, ±6 pts por vuelta. Dos agujas: en
  plano y en jersey desde 8 pts, ±8 por hilera del derecho (kfb, 2pjd),
  extremos fruncidos y costura colchonero. Ya no se fuerza crochet.
- Esquema del muñeco armado (`render/toy.py`) con rótulos por pieza; arregla
  la cota "Ancho" que pisaba el dibujo.
- Verificado: todas las plantillas x grosores x técnicas, alturas de 0,5 a 3
  veces la de referencia (hypothesis), golden de osito en crochet y en dos
  agujas; suite completa y `make lint` en verde. Ver D033.
- Limitaciones: un solo color; sin ropa, pelo ni hocico para gato o conejo;
  las proporciones son de plantilla, no medidas de la foto.

## Idiomas, PDF ajustable y dibujo de aumentos (2026-11-16, D035)

- Hecho: patrones en es/en/fr/de/it (mismos números, test); interfaz web en los cinco idiomas, inglés por defecto; último paso con idioma, talle, hilo, papel, guía, fotos de portada y "Diseñado por"; PDF con todas las fotos, esquema y gráficos primero, sin legales; dibujo de aumentos del amigurumi al crochet.
- Pendiente: revisión de las traducciones por tejedoras nativas (fr/de/it); el extractor de IA sigue devolviendo sus observaciones en español; no se probó la interfaz en un navegador real.

## Hogar con cálculo propio (2026-11-17, D038)

- Hecho: posavasos, individual, agarradera, paño y carpetita (círculo,
  cuadrado, rectángulo, óvalo al crochet); fundas de mate (se cierra hacia la
  boca), termo (con correa), vaso y botella (base cerrada, abrazan); fundas de
  celular, anteojos, cartuchera (cierre) y notebook (solapa y botón); canasto
  (base redonda, ovalada o rectangular, asas); almohadón (dos caras al crochet,
  sobre en agujas) y alfombra. Crochet y dos agujas, esquema en 5 idiomas, PDF.
- Verificado: hypothesis sobre subtipos × técnicas × grosores × medidas
  propias; círculos con aumentos parejos, óvalos con lados rectos y extremos
  iguales, cuadrados con lados iguales, asas opuestas; golden a mano de funda
  de mate y posavasos en DK. Suite y `make lint` en verde.
- Pendiente: óvalo en agujas (se entrega rectángulo, con aviso); taza con
  asa (la funda es para vasos sin asa); el dibujo punto por punto de los
  círculos de crochet (hoy solo esquema); medidas por defecto sin validar con
  una tejedora.

## Catálogo ampliado (2026-11-17, D037–D039)

- Hecho: vocabulario ampliado (31 categorías, 23 figuras, subtipos) con prompt `extractor-v6`; motor propio para hogar (posavasos, funda de mate y termo, canasto, almohadón, alfombra), accesorios (7 gorros, mitones sin dedos, pasamontañas, vincha, polainas, escarpines, pantuflas, pompón), prendas (top, vestido, saco, bolero, poncho y ruana, escotes nuevos, largos cintura y codo, mangas globo, campana y casquillo), amigurumi (23 figuras × 6 formas de cuerpo) y puntos nuevos de agujas y crochet (incluidos tunecino y C2C), hexágonos y variantes del granny. Bugs viejos del barrido arreglados. Suite y lint en verde.
- Pendiente: estilos de manta (granny unido, ondas, C2C, módulos) siguen aproximados; `color_block`/`tapestry` y los aspectos de hilo nuevos solo dan aviso; textos fr/de/it de accesorios están en inglés; esquemas propios de bolero, poncho y ruana; `estilo_poncho` falta en la pantalla de confirmación; la oruga dice "alas" en su descripción; hombros sillín, dolman y de costado siguen aproximados; nada probado todavía con la IA real ni tejido a mano.

## Devolución de la tejedora: gráfico completo del canesú (2026-11-21, D041)

Fuente: `MEJORAS.md` (feedback de Marcela resumido). El PDF de jacquard
mostraba los gráficos sueltos y nunca unidos; ahora el dibujo completo del
canesú se ve en una sola página.

- [x] Gráfico completo del canesú en página propia: guardas apiladas en su
  orden real, vueltas lisas y de aumentos marcadas distinto, numeración
  continua de vueltas y columnas, llave del rapport, cuenta "repetir N veces
  hasta completar los X pts" y leyenda única.
- [x] Tabla de repeticiones y medidas por guarda (rapport, repeticiones por
  talle, puntos de la vuelta, alto, ancho de una repetición) y cuenta de
  control exacta en puntos.
- [x] Gráficos individuales de a dos por fila, sin leyenda repetida, cada uno
  con "Va en las vueltas a-b del canesú".
- [x] Esquema con la ubicación de cada guarda etiquetada (G1, G2, ...).
- [x] Textos: dirección top-down explicada, vocabulario (jacquard/Fair Isle,
  rapport, flotes), "Aguja circular, en redondo", coherencia de B y C con los
  "Control", advertencias arriba (junto a la ficha técnica) y puños
  izquierdo/derecho con encabezado propio (adiós "puño derecho" en el puño
  izquierdo).
- [x] Tests: división exacta por guarda en los 7 talles, consistencia del
  overview, SVG/PDF, texto y proyección multitalle con jacquard.
- Verificado: `ruff` y `mypy` en verde; suite completa en verde salvo
  `tests/test_home.py::test_every_home_piece_simulates` (funda de botella,
  super bulky), que ya estaba en rojo en `main` **antes** de este cambio
  (verificado con `git stash`); quedó sin tocar.

Pendiente: revisión del PDF impreso con Marcela; acortar el texto repetido
de manga/puño derecho (la guía de IA sigue escribiendo una nota por sección);
el motivo continuo en lugar de guardas aisladas requiere decisión de Leo.

## Correcciones de render del gráfico completo (2026-11-21, D042)

Fuente: `MEJORAS.md` §4 (zoom de Leo sobre el gráfico unificado,
`image-024b7d51.jpg`). La estructura estaba bien; el render, no.

- [x] Vueltas lisas comprimidas: cada tramo consecutivo es una franja
  etiquetada ("vueltas 19 a 26: 8 vueltas lisas") con el rango en los
  números del costado; el gráfico es mayormente motivo.
- [x] Vuelta de aumentos: fila única rotulada con su triángulo.
- [x] Corchete del rapport debajo de la cuadrícula, en zona reservada:
  números de columna pegados a las celdas y corchete + etiqueta en un
  nivel inferior. Nada se dibuja sobre las celdas.
- [x] Etiquetas de guarda pegadas a la cuadrícula, con línea guía hasta
  las guardas angostas y su rango de vueltas ("vueltas a a b").
- [x] Verificación visual a zoom alto (PDF renderizado a imagen): sin
  solapamientos ni textos cortados; franjas con rango y cantidad.
- [x] Tests: `yoke_segments` particiona las vueltas sin huecos y cada tipo
  de segmento aparece en el SVG con su numeración/rango; suite, `ruff` y
  `mypy` en verde (mismo rojo preexistente de `test_home`).

## Agente conversacional (PLAN-AGENTE.md)

- H0 (WeasyPrint), H1 (receta + HTML/PDF), H2 (proyectos, versiones, descarga) y
  H3 (agente) y H4 (prosa) hechos el 2026-12-01. Verificado: suite completa en verde salvo un
  test previo ajeno (`test_base_stitch_and_weight_always_simulate`); `make eval-agente`
  con IA real 19/19. Falta la web (H5) y el cierre (H6).

## Hito C1 — Motor de patrones de corte (2026-12-06)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde (suite
completa, incluidos los tests nuevos).

Primer hito de Style Studio como generador para todo tipo de tejidos.
Pedido de Leo: motor de patrones de corte (remera, pollera, pantalon),
sin la parte 3D (el visor lo itera otro agente en paralelo).

- [x] `engine/corte/geometry.py`: contornos de rectas y Beziers, largo de
  curva, interseccion circulo-linea, offset de margen, espejado.
- [x] `engine/corte/patron.py`: piezas con pinzas/piques/hilo de tela,
  pares de costuras con embebido, medidas objetivo.
- [x] `engine/corte/medidas.py`: medidas por talle con estimaciones
  gedwoods/Aldrich documentadas; todo editable por medida real.
- [x] `engine/corte/pollera.py`: pollera recta con 2 pinzas atras, 1
  adelante y cinturilla; verificada en los 7 talles.
- [x] `engine/corte/pantalon.py`: delantera y espalda con tiro, bragueta,
  pinzas y bajo curvado; verificado en los 7 talles.
- [x] `engine/corte/remera.py`: espalda y delantera al hilo, manga con
  copa calculada por biseccion contra la sisa, cuello de rib; verificada
  en los 7 talles.
- [x] `engine/corte/verificar.py`: costuras iguales dentro de 0,5 cm,
  cintura/busto contra objetivo, piezas cerradas con area.
- [x] `engine/corte/svg.py`: SVG de piezas con pinzas, piques, hilo de
  tela y etiquetas es/en; inspeccion visual de las 3 familias en M.
- [x] Tests: geometria, verificacion por familia en todos los talles,
  golden del talle M contra las formulas de la fuente, SVG valido.

**Fuentes:** bloques de gedwoods/BurdaStyle adaptados de Aldrich, Metric
Pattern Cutting 5a ed. (URLs en docs/fuentes.md). ASUNCIONES declaradas
alli y en DECISIONS.md D051 (curvas aproximadas, cintura-suelo/cadera de
trabajo, decisiones propias de la remera).

**Limitaciones:** sin margenes de costura dibujados (el offset existe,
falta el render), sin integracion con API/web/PDF, sin percepcion desde
foto para corte. La espalda del pantalon presenta un pico en la union
tiro/entrepierna (esperable por la construccion; revisar suavidad en un
hito de calidad de curvas).

**Proximos pasos, en orden:**
1. Margenes de costura y dobladillo dibujados + PDF imprimible a escala
   (paginado A4/carta con marcas de empalme).
2. Endpoint `/corte/{familia}.svg|pdf` y entrada en la web.
3. Variantes: pollera evase/media campana, pantalon recto vs. chupin,
   remera manga larga y escote V.
4. Percepcion: GarmentSpec de corte desde foto (familia, largos, ajuste).
5. Suavidad de curvas de tiro y sisa (tangentes continuas).

## Hito C2 - Margenes de costura y PDF imprimible a escala (2026-12-06)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde (suite
completa, incluidos los tests nuevos).

- [x] `engine/corte/patron.py`: cada pieza etiqueta sus bordes
  (`Piece.edges`: cintura, costado, dobladillo, sisa, cuello, copa, tiro,
  centro_doblado, ...), validado contra el largo del contorno.
- [x] `engine/corte/margenes.py`: margen por tipo de borde segun
  BurdaStyle (costura 1,5, curvas reforzadas 1, dobladillo 3, al hilo 0;
  ver docs/fuentes.md). Contorno de corte por interseccion de rectas
  offset por borde: las esquinas entre margenes distintos (p. ej.
  costado/dobladillo) caen en el cruce exacto. Las puntas de pinza
  (vertice concavo) conservan su pico de margen como en un patron de
  papel; los picos convexos se limitan (miter x4). Piques que cruzan el
  margen (`piques_corte`).
- [x] `engine/corte/pdf.py`: PDF A4 imprimible al 100 % con writer
  stdlib puro (PDF 1.4 vectorial, Helvetica base, sin fechas: salida
  determinista byte a byte). Paginado en tiles de 19 x 27,7 cm con borde
  de armado (recortar margen superior e izquierdo y solapar, como la
  guia de Jalie), etiqueta de pagina (n/N, fila, col), banda de
  encabezado con titulo, margenes, instrucciones y cuadrado de control
  de 5 x 5 cm. Empaquetado shelf con giro automatico de bandas largas
  (cinturilla, cuello) y eleccion de columnas que minimiza hojas.
- [x] `engine/corte/svg.py`: la vista previa dibuja el contorno de corte
  (gris, continuo) detras de la linea de costura y los piques cruzando
  el margen.
- [x] `scripts/corte_pdf.py`: genera PDF + SVG de las 3 familias.
- [x] Tests: margenes por borde (valores, contencion, distancias exactas
  en rectos, hilo sin margen, piques, area), PDF (estructura,
  determinismo, MediaBox A4, cuadrado de control exacto en puntos,
  escala cm->pt, tiles contiguos, header y etiquetas, golden de paginas:
  pollera 16, pantalon 25, remera 14 en talle M).

**Verificacion visual y de escala:** paginas renderizadas con pdftoppm e
inspeccionadas; el cuadrado de control mide 119 px a 60 DPI (esperado
118,1: error 0,75 % por redondeo de pixeles). Margenes visibles en el
SVG de las 3 familias, con picos de pinza en cintura.

**Limitaciones:** el empaquetado es shelf simple (quedan paginas con
poco contenido); el pico del margen de pinza sale largo cuando la pinza
es fina (geometria correcta, se recorta al coser); no hay capa A0/copy
shop ni seleccion de talles superpuestos; sin integracion con API/web
(proximo hito).

**Suite completa (C2):** 4793 tests pasan; 1 falla PREEXISTENTE y ajena al
corte: `tests/test_accessories_styles.py::test_base_stitch_and_weight_always_simulate`
(pasamanos tunecino en pasamontanas XS, `tunisian_return`). Falla igual en
el commit base 81b3b85 sin los cambios de C2; queda pendiente de corregir
en el motor de tejido.

## Hito C3: endpoint /corte (API)

- `POST /corte` (JSON: resumen, objetivos, paginas A4, SVG) y `POST /corte/pdf`
  (PDF A4 a escala). Pedido: `familia` (pollera|pantalon|remera), `talle`,
  `medidas` (pisan las estimadas), `largo`, `largo_manga`, holguras, margenes.
- Logica en `api/corte.py`; el patron pasa por `verificar()` y, si las medidas
  son incoherentes (p. ej. cadera 130 con cintura de talle M), responde 422 con
  el motivo en vez de devolver un patron mal calzado. Mismo rate limit que /pattern.
- Tests: tests/test_api_corte.py. Sin cambios en la web todavia.

## Hito C4: pantalla web /corte

- `web/app/corte/page.tsx` + `web/lib/corte.ts`: elegir prenda y talle, medidas
  propias opcionales, "Ver el molde" (SVG con margenes), cantidad de hojas A4,
  aviso de imprimir al 100%, "Descargar PDF". Errores en castellano claro.
- Enlace desde la pantalla de inicio. `next build` y `tsc` limpios.
- Verificado en Chrome (puppeteer): movil y escritorio, error por medidas
  incoherentes, descarga real de PDF (A4, 18 paginas para pollera M con
  cintura 80 / cadera 104).

**C4b (UI):** medidas propias extra por prenda (pollera: cintura, cadera,
cintura-cadera; pantalon: + tiro y cintura-piso; remera: busto, hombro, cuello,
sisa) y holguras editables, largo de manga en remera. Verificado en Chrome
(remera con 7 campos, PDF de 16 paginas). Sin deploy: a la espera de Leo.

## Hito D1-D2: chat de diseno (motor + API)

- `engine/corte/diseno.py` (Brief, tablas de criterios, `disenar`),
  `engine/corte/interprete.py` (reglas en castellano), `POST /corte/chat`
  (en la API completa y en la liviana de Vercel). Diseno en docs/DISENO-CHAT-CORTE.md, D053.
- Tests: tests/test_corte_diseno.py (criterios x 7 talles x 3 prendas pasan
  `verificar`), tests/test_corte_chat.py.
- Hallazgo: pantalon muy corto en talles grandes no cierra con el trazado actual;
  `disenar` sube al minimo viable y avisa.
- Sin IA de pago: el interprete son reglas. Modelo opcional pendiente de OK de Leo.

**D3 (web):** /corte abre en modo chat (con sugerencias), con el formulario como
segunda pestaña. Verificado en Chrome movil emulado: conversacion con cambios
relativos, aviso de pedido no soportado (vestido) y descarga de PDF.

## Hito E: variantes y armado

- Pollera con `vuelo`, pantalon con `boca` (pitillo/recto/ancho), en chat y API
  (`vuelo`, `boca_extra`). Interprete: trapecio, evase, campana, pitillo, chupin,
  skinny, palazzo, recto...
- `engine/corte/armado.py`: pasos de costura por prenda, materiales, metraje
  (ASUNCION: tela de 140 cm, +10 cm de margen) y hoja final en el PDF; el chat
  devuelve `armado` y la web muestra "Cómo armarla".
- Arreglos: la web decia que el pantalon lleva bolsillos (no los tiene); el chat
  ahora avisa tambien en pantalon.
- Tests: tests/test_corte_armado.py (vuelos y piernas x 7 talles pasan `verificar`).

## Hito F: interprete con modelo (SubQ)

- `engine/corte/modelo.py`, enchufado en `chat_turno`; tests/test_corte_modelo.py
  (sin clave, numeros inventados, vocabulario invalido, falla de red, avisos).
- Tope de consultas por proceso (`SUBQ_MAX_CALLS`, 300).

**F2 (acceso):** el modelo solo se usa con la clave de acceso (`CHAT_ACCESS_KEY`
en Vercel, cabecera `X-Acceso-Chat`; en la web, link `?clave=...` o "Ingresar
clave"). Sin clave el chat anda con reglas y no gasta credito.

**F3 (bucles del chat):** una prenda no soportada con parecida cercana (camisa, buzo,
campera, musculosa) ahora arma la remera con defectos razonables y avisa; "improvisá /
lo que quieras / algo fresco" elige y lo dice ("Elegí yo por vos"); los avisos no se
repiten turno a turno; si el pedido da el mismo molde se dice; la pregunta de prenda
cambia si ya se hizo. El modelo parte de lo que entendieron las reglas y un null suyo
no borra el contexto. Tests con la conversacion exacta de Leo (reglas y modelo).

## Hito G — remera y PDF, controles geometricos (6-dic-2026)
Escote redondo, copa en S, rotulos/encabezado PDF, pinzas sin picos; controles automaticos
(D056, D057). Tests: tests/test_corte_controles.py (talles XS-3XL x 3 familias).

## Hito H — pollera de volados (7-dic-2026)
Nueva silueta con 2-4 niveles, instrucciones propias, titulo propio en SVG/PDF. Tests: test_corte_volados.py.

## Hito I — molde sobre un cuerpo medido (17-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] `MedidasCuerpo.con_medidas` (D060): pisa medidas reales y re-deriva cuello, hombro,
  espalda, sisa, nuca-cintura del busto y el tiro de la cintura. Lo usan la API y `diseno`.
- [x] Pollera: el regimen de cadera-cintura > 30 cm usa los valores de la fuente (pinzas de
  2,5 y bordes de 5,25 / 2,75) sin sumar centimetros de mas; antes no cerraba en ningun
  cuerpo con cintura definida.
- [x] `scripts/molde_cuerpo.py`: molde de remera, pollera o pantalon sobre un cuerpo medido,
  con medidas por pieza y export JSON de los contornos.
- [x] Molde nuevo sobre el cuerpo f_bal (87,5 / 61,2 / 93,2): tabla y veredicto de la banda
  de +-1 cm en D060.
- Tests: tests/test_corte_cuerpos.py (derivacion, pollera con cintura definida x 35 cuerpos,
  moldes f_bal como golden) y un caso nuevo en tests/test_api_corte.py.

## Hito I (2) — mapa de costuras en datos (18-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] `draft_remera` declara las tres uniones que faltaban: `manga_tubo`, `cuello_anillo` y
  `cuello_escote` (rib al 85 % del escote, ease negativo). Tests en `tests/test_corte_costuras.py`.
- [x] `scripts/mapa_costuras.py`: piezas con sus tramos (nombre, tipo, largo), costuras con
  los dos lados resueltos, uniones no verificadas (centros, cinturilla, dobladillos) y orden
  de armado. Salida JSON para el carril de simulacion.

## Hito J — vestido como familia (18-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] `engine/corte/vestido.py`: `draft_vestido` con cuerpo de remera + falda recta unidos en
  la cintura, 6 piezas de nombres estables y 8 costuras declaradas (D062).
- [x] Enchufado en la API (`familia: "vestido"`), en el diseno (`prenda: "vestido"`, largos y
  holguras) y en el chat (palabra clave "vestido"; ya no se ofrece como alternativa).
- [x] Titulos en SVG/PDF e instrucciones de armado propias.
- Tests: tests/test_corte_vestido.py (7 talles, nombres de pieza, pinzas compartidas, costura
  de cintura, orden de costuras, largo). El test de chat del vestido pasa a comprobar que se
  arma.

## Hito K — altura en las formulas verticales (18-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] `MedidasCuerpo.alto` (opcional) y `desde_talle(talle, alto=...)`: con altura, las
  verticales estimadas (nuca-cintura, cintura-cadera, cintura-suelo) escalan por alto/168; el
  tiro sigue saliendo de la cintura (D063).
- [x] `con_medidas` reescala desde la altura que ya tenia el cuerpo y respeta las medidas que
  dio la persona; rechaza altura <= 0.
- [x] El chat entiende la altura por reglas ("mido 1,70", "170 cm de alto", "alto 175") y el
  modelo la puede extraer. La API ya la acepta en `medidas`.
- Tests: tests/test_corte_cuerpos.py (escalado, proporcion, altura invalida, las cuatro prendas
  en 150/168/190 cm, y el chat).

## Hito J (2) — vestido con vuelo y manga larga propia (18-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] `draft_vestido(vuelo=..., boca_manga=...)`: el vuelo va a la falda (parametro de la
  pollera) y la manga larga se traza con puno propio (muneca + 2 cm) desde 40 cm de largo.
- [x] `_draft_sleeve` acepta `boca`; la manga corta queda igual (biceps - 4).
- [x] Enchufado en la API (`vuelo` ya estaba en el request) y en el diseno (vuelo tambien para
  vestido; manga larga usa el largo de brazo del talle).
- Tests: tests/test_corte_vestido.py, siete talles x dos cuerpos con vuelo, con manga larga y
  con los dos juntos (D064).

## Hito J (3) — curva de codo en la manga larga (19-dic-2026)

- [x] `_draft_sleeve(..., codo=...)`: los lados de la manga pasan por un punto adelantado en la
  linea del codo; la manga corta no cambia.
- [x] El vestido la usa cuando la manga es larga (`CODO_CM = 1,5`). Tests en
  tests/test_corte_vestido.py (siete talles x dos cuerpos).

## Hito L — piezas para marcar sin imprimir (19-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] `engine/corte/marcado.py`: `piezas_marcables` reconoce las piezas rectangulares y devuelve
  medida de corte (con margenes) y de costura; `lineas_marcado` las escribe en castellano (D066).
- [x] Hoja de instrucciones del PDF con la seccion "Para marcar en la tela (sin imprimir)".
- [x] API: `resumen_corte` devuelve `marcables` y `armado` devuelve `marcado`; el chat lo dice en
  una linea ("Sin imprimir podés marcar Volado 1 55 x 22,1 cm (x2)...").
- Tests: tests/test_corte_marcado.py.

## Hito M — pinza de codo en la manga larga (19-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] `_draft_sleeve(..., pinza_codo=2.5)` abre la pinza de codo sobre el lado de la espalda:
  boca 2,5 cm, largo 8 cm, a la altura del codo de la curva (0,45 del tramo sobaco-puno).
- [x] `MangaTrazo` devuelve contorno, etiquetas de borde y el indice de cada tramo: las costuras
  se declaran por indice y no por numero fijo, asi la pinza no rompe el mapa (D067).
- [x] Nueva costura `pinza_manga` (las dos patas se cosen entre si) y `manga_tubo` con el
  embebido de la boca de la pinza.
- [x] `scripts/mapa_costuras.py`: `--largo-manga` y `--vuelo` para mapear el vestido de manga
  larga (el carril 3D necesita el mapa con la pinza).
- Tests: tests/test_corte_vestido.py (siete talles x dos cuerpos con manga larga, posicion y
  medidas de la pinza, costura de la pinza, y manga corta sin pinza).

- [x] Web: el formulario del vestido ahora manda `largo_manga` (desde 40 cm el motor la traza
  larga, con codo y pinza) y `vuelo`; antes solo la remera podía elegir manga y el vuelo no se
  mandaba nunca. Verificado en la web de producción: vestido M con manga 58 y vuelo 14 devuelve
  el molde con la pinza de codo (7 pinzas en el SVG: 6 de cintura + 1 de codo), 30 hojas A4.
- [x] La hoja de armado del vestido avisa de la pinza de codo cuando la manga es larga ("Pinza
  de codo: ... Va antes que el tubo de la manga"), después de las pinzas de cintura. La manga
  corta no la menciona. Test en tests/test_corte_armado.py.

## Hito N — márgenes de costura configurables (19-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] El motor ya tenía los tres márgenes (1,5 costuras / 1 curvas / 3 dobladillo) pero solo dos
  llegaban por pedido. Ahora `margen_curva` también: `CorteRequest` y `ParametrosCorte`.
- [x] El chat entiende márgenes en castellano: "margen de costura de 2", "2,5 cm de margen de
  costura", "dobladillo de 4 cm", "margen de curvas 1,2", "margen 1,5". No los confunde con
  medidas ("sisa 20" sigue siendo la medida de sisa) y descarta valores fuera de rango.
- [x] `Brief` y `Diseno` llevan los tres márgenes y `pedido_desde_diseno` los pasa al pedido; la
  respuesta del chat dice "Márgenes: costuras 2 cm, dobladillo 4 cm." cuando se cambiaron.
- [x] Web: tres campos de margen en el formulario (vacío = valor de la fuente), para cualquier
  prenda.
- Tests: tests/test_corte_margenes.py (el margen de costura mueve la línea de corte lo que debe,
  el de curva se cambia por pedido, el chat los entiende, y no se confunden con medidas).

## Hito O — declaración de costuras separada del trazado (19-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] Paquete `engine/corte/costuras/`: la costura se declara por **nombre de pieza y de borde**
  (`Borde("espalda", "costado")`, con la ocurrencia cuando el borde se repite), no por índice de
  segmento. `resolver()` la convierte en `SeamPair` contra el patrón ya trazado, así el verificador
  sigue comparando largos y nada más (D069).
- [x] Un módulo por prenda: `costuras/remera.py`, `pollera.py`, `pantalon.py`, `vestido.py`,
  `volados.py` (los volados declaran según niveles y cortes). Los cinco `draft_*` quedaron con el
  trazado y una línea de resolución.
- [x] La cintura del vestido y la manga con pinza de codo se declaran solas: la cintura compara
  los bordes `cintura` de las cuatro piezas (las pinzas quedan afuera por etiqueta) y la pinza de
  codo aparece solo si la manga tiene borde `pinza`.
- [x] El contrato queda probado: tests/test_corte_declaracion_costuras.py verifica que todo
  borde declarado exista, que los nombres de costura sean los mismos de antes, que la pinza de
  codo agregue su costura solo con manga larga y que hoy no haya tramos por índice.

## Hito P — tipo de pinza en la pollera (19-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] `draft_pollera(pinzas="cintura" | "ninguna")`: "ninguna" saca las pinzas y la diferencia
  cadera-cintura la absorbe la curva del costado (D070). En ese caso la holgura se reparte por
  igual entre espalda y delantera: sin pinzas que compensen, el costado trasero quedaba 0,56 cm
  mas largo y la costura no cerraba.
- [x] Se pide por API (`pinzas`), por chat ("sin pinzas", "con pinzas") y la respuesta lo dice.
  En una prenda que todavía no elige tipo de pinza, el chat avisa en vez de cambiar nada.
- [x] La ubicación de las pinzas quedó declarada pero **no ofrecida**: correrlas al costado o al
  centro estira el borde curvo de cintura hasta 0,8 cm (se pasa de la tolerancia de 0,75) y
  además la flecha del hilo puede caer dentro de una pinza. Falta compensar el largo del borde
  antes de abrirlo al público (anotado en D070).
- Tests: tests/test_corte_prendas.py (siete talles × dos cuerpos sin pinzas, la diferencia va al
  costado, tipo desconocido rechazado, y el chat).

## Hito Q — formas de escote en la remera y el vestido (19-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] `draft_remera(escote="redondo" | "en_v" | "cuadrado" | "barco", escote_cm=None)` y lo
  mismo en `draft_vestido`. El escote redondo de la fuente queda igual; las otras tres formas
  se documentan como ASUNCION en `docs/fuentes.md`.
- [x] El cuerpo se arma sobre una media pieza (`BodiceHalf`) que sabe cuantos tramos tiene el
  cuello y donde empieza cada borde. El cuadrado tiene dos tramos de cuello; el resto, uno.
- [x] Nada depende del indice del segmento: la sisa, el escote, el dobladillo y la cintura se
  buscan por nombre (`rangos_borde`), asi que agregar un tramo al escote no corre nada de lugar.
  Era el riesgo que el otro carril encontro roto en la recuperacion (un borde contra dos tramos).
- [x] El verificador deduce la forma por la geometria (curvo o recto, cantidad de tramos y
  caida) y ajusta los rangos que dependen de ella: angulo del hombro, caida del delantero y
  angulo del doblez. No se relajo ninguna tolerancia; el unico limite nuevo es el tope de
  10,5 cm de medio ancho del barco, que es una decision de molde.
- [x] Se pide por API (`escote`, `escote_cm`), por chat ("escote en v", "escote cuadrado",
  "escote barco", "escote de 12 cm") y por la pantalla web (selector de escote y profundidad
  en cm para remera y vestido). En pollera y pantalon el chat avisa en vez de cambiar nada.
- Tests: siete talles × cuatro escotes en la remera, cuatro en el vestido, la cantidad de
  tramos de cuello por forma, el rib atado al escote elegido, la profundidad pedida en cm, la
  costura del cuello resolviendose en las cuatro formas, el chat y el escote desconocido.

## Hito R — verificador abierto mergeado, y la cintura cosida (19-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] Merge de `verificador-abierto` conservando las dos cosas: la cobertura de bordes y el
  control de forma del carril, y el escote por borde y las pinzas de este lado. Las metricas de
  la remera pasaron al nuevo `engine/corte/prendas/remera.py` buscando los bordes por nombre
  (el escote cuadrado tiene dos tramos de cuello y los indices fijos apuntaban a otro segmento).
- [x] La cintura de la pollera y del pantalon se declara cosida a la cinturilla y se verifica.
  El arreglo fue del lado del molde: la cinturilla se cortaba con la formula (`cintura + 3`) y
  la cintura dibujada es curva, asi que la union no cerraba por 2,5 cm. Ahora el largo sale de
  la cintura dibujada (`2 x dibujada + 3`, vuelta entera mas cruce) y cierra exacta en los siete
  talles, con pinzas y sin pinzas.
- [x] El pantalon gano su pieza `cinturilla` (rectangulo, 4 cm terminada, 3 cm de cruce): el
  molde queda completo para cortar y la union entra al verificador.
- [x] El tiro se declara como copia espejada (`tiro_delantero`, `tiro_espalda`): el molde se
  dibuja a la mitad y cada tiro se cose contra su espejo, que es la construccion real. Los dos
  `tiro` no son los dos lados de una misma costura: el delantero y la espalda de un pantalon
  tienen tiros distintos por diseno (7,3 cm de diferencia en el talle M) y no se tocan.
- [x] La hoja de armado dice lo mismo que declara el verificador: el paso del tiro describe el
  cierre del centro delantero y del centro trasero contra su espejo, no el delantero contra la
  espalda. Y el pantalon ya no avisa que no trae cinturilla, porque la trae.
- Tests: la cobertura del carril corre sobre las tres prendas; los siete talles del pantalon y
  de la pollera verifican; el golden de la cinturilla se calcula desde la cintura dibujada.

## Hito S — la copa de la manga se cose a su sisa, mitad por mitad (19-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] Cada mitad de la copa se resuelve contra SU sisa (espalda con espalda, delantera con
  delantera) por biseccion sobre la forma de esa mitad. El alto de copa y el biceps no cambian.
- [x] Antes la copa se ajustaba solo al total y las mitades quedaban cruzadas 0,5 cm en el talle
  M: la mitad de la espalda se cosia a la sisa delantera. El total cerraba, asi que el
  verificador no lo veia.
- [x] La costura se declara partida (`copa_sisa_espalda`, `copa_sisa_delantera`) con la
  ocurrencia del borde `copa` que corresponde: asi el verificador mide cada mitad y el carril
  3D recibe que tramo va con que sisa.
- [x] La manga va dibujada en otro marco que el cuerpo (grano vertical), asi que la direccion de
  las cuerdas no es comparable: esas dos costuras llevan `sin_direccion` con el motivo escrito en
  el dato, y se siguen controlando por largo y forma. Un test exige que el permiso venga con motivo
  y que la costura toque la manga: no se puede apagar en silencio.
- [x] La remera y el vestido verifican en los siete talles y en los cuatro escotes; 392 tests del
  corte en verde; 54/54 moldes buenos verifican y 54/54 rotos se detectan.

## Hito T — ubicacion de las pinzas de cintura, ofrecida (19-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] `draft_pollera(pinzas_ubicacion=...)` acepta `repartidas` (la fuente), `al_centro` y
  `al_costado`. Las tres verifican en los siete talles.
- [x] El borde de cintura se compensa solo: el desvio de la curva se escala con el largo del tramo,
  asi juntar las pinzas ya no alarga la cintura hasta 0,8 cm (residuo medido ~0,08 cm, tolerancia
  0,75). No se toco ninguna tolerancia del verificador.
- [x] El hilo se corre solo si cae dentro de una pinza: se va al medio del tramo libre mas ancho.
- [x] Tests que fijan la forma: mismo ancho de cintura y mismo costado en las tres ubicaciones,
  hilo fuera de las pinzas en los siete talles, y la cintura dibujada midiendo lo mismo.
- [x] Se pide por API (`pinzas_ubicacion`) y por chat ("pinzas al costado", "pinzas cerca del
  centro"). Sin pinzas no hay ubicacion; en otra prenda el chat avisa.

## Hito U — buzo de cuello redondo, con punos y cinturilla (19-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] `draft_buzo`: cuerpo de remera (mismo bodice, sisas y los cuatro escotes) con holgura de
  buzo, manga larga y dos piezas de punto nuevas: `puno` y `cinturilla`. Verifica en los siete
  talles y con los cuatro escotes.
- [x] El estiramiento del punto es una decision declarada, no un parecido: el puno mide el 90 %
  de la boca de la manga y la cinturilla el 90 % del bajo, y las dos costuras (`puno_manga`,
  `cinturilla_cuerpo`) verifican largo con ese embebido. Lo unico que no se controla de una pieza
  de punto es como se comporta la tela al estirarse: eso no esta en el molde.
- [x] Sin capucha: una pieza sin fuente ni control de forma seria la primera que verifica sin
  verificar nada (D076).
- [x] Hoja de armado propia (puños y cinturilla estirados), piezas marcables, API, chat ("un buzo
  de frisa talle L"), web y ya no aparece como alternativa de la remera.
- [x] El mapa de costuras ahora trae el orden tramo-contra-tramo (`orden_de_costura`) por costura,
  tambien en la respuesta del molde de la API: el carril 3D lo lee y no copia logica.

## Hito V — cintura elastica en la pollera (19-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] `draft_pollera(cintura_tipo="rigida" | "elastica")`. Con elastica el cuerpo se corta 12 cm
  mas ancho y se frunce sobre la banda; la banda mide la cintura, se cierra en anillo y no lleva
  cruce. Verifica en los siete talles.
- [x] Sin pinzas cuando hay elastico (el fruncido toma la diferencia), y la medida objetivo pasa a
  ser la banda: el elastico es lo que define el calce.
- [x] El fruncido va declarado como embebido de la costura `cintura_cinturilla` (12 cm), asi que la
  union verifica largo de verdad. Nada de tolerancias tocadas.
- [x] Hoja de armado propia (sin cierre, con elastico), API (`cintura`), chat ("cintura elástica",
  "con elástico") y formulario web (selector de cintura en la pollera).
- [x] El pantalon tambien: misma regla (banda con elastico, cuerpo fruncido, sin pinzas, objetivo de
  cintura = banda). Verifica en los siete talles. Dos ajustes del molde: el ancho de cintura de la
  espalda va derecho con elastico (para que el punto del costado coincida) y el costado declara su
  0,3 cm de diferencia por la cadera trasera en vez de dejarla a la tolerancia.
- [x] El short: se arma sobre el pantalon con cintura elastica, pero con tiro y boca propios (D079).
  Verifica en los siete talles.

## Hito X — short de verdad (19-dic-2026)

Completado y verificado con `pytest`, `ruff` y `mypy` en verde.

- [x] `draft_short(...)`: familia propia, no un pantalon con otro largo. El tiro se apoya 2 cm
  mas abajo y la boca sale del muslo (55 % de la cadera, media circunferencia con holgura), no del
  tobillo como la formula del pantalon largo. Largo propio de cintura al bajo (45 cm al muslo por
  defecto).
- [x] Cintura elastica siempre: banda que mide la cintura, cuerpo fruncido (embebido declarado),
  sin pinzas. La banda es la medida objetivo de cintura.
- [x] Sin cierre: el borde delantero se declara `centro`, no `bragueta`, asi el mapa que lee el
  carril 3D no anuncia una abertura que no existe.
- [x] Por que no alcanza con acortar el pantalon: con la pierna corta, la boca del tobillo deja la
  entrepierna y el costado sin cerrar (1,3 a 2,5 cm segun el talle) y la boca queda angosta para
  el muslo. El arreglo va del lado del molde: tiro y boca propios.
- [x] Hoja de armado propia, API (`familia: "short"`, `largo` de cintura al bajo), chat ("un short",
  "bermuda", "pantalon corto") y formulario web.
- [x] El buzo vuelve al formulario web: se habia quedado sin entrada en la lista de prendas (Hito U
  lo dejo en la API y el chat).

## Pasada de verificacion de punta a punta (19-dic-2026)

Pedida por el padre: probar las seis prendas como lo haria alguien que no sabe nada del motor,
antes de sumar prendas nuevas. Tests, ruff y mypy en verde.

- [x] Tramo molde + hoja de armado, por API y PDF: 28 casos (las seis prendas y sus variantes de
  escote, manga, cintura, pinzas, margenes, volados, vuelo, pierna, talles). El script compara la
  hoja de armado contra el molde: piezas de mas o de menos, materiales que ningun paso usa, pasos
  que piden algo que no esta en los materiales. Queda en `experiments/`-style: /home/sandbox/
  verificacion/barrido.py (fuera del repo, se puede volver a correr).
- [x] Tramo chat: 8 frases sueltas y 6 conversaciones de varios turnos (cambio de largo, de
  ajuste, de cintura, de pinzas, de escote, de talle, y cambio de prenda a mitad de camino).
  Todos los cambios llegan al pedido y la prenda se mantiene.
- [x] Tramo web: las seis prendas con captura del pedido real que manda la pagina (interceptor de
  fetch), mas cintura elastica en pollera y pantalon, escote, manga, vuelo, margenes, medidas
  propias y talle.
- [x] Arreglado en la pasada: la hoja del pantalon rigido listaba boton y entretela y ninguna paso
  cosia la cinturilla; la pollera de volados ofrecia elastico sin trazarlo; el chat decia
  "La pantalon"; la pieza del puno salia "puno"; el saludo del chat no nombraba short ni buzo.
- [x] Selector de pinzas en el formulario de la pollera (de cintura / sin pinzas, y ubicacion
  repartidas / al centro / al costado). Con cintura elastica la fila no aparece: ahi no hay pinzas.
- [x] El chat avisa una sola vez cuando pide pinzas en una prenda que no las elige.

## Hito Y — bolsillo de parche (en curso, 19-dic-2026)

- [x] Motor: `bolsillos="ninguno" | "delantero" | "trasero" | "ambos"` en `draft_pollera` y
  `draft_pantalon`. La pieza del bolsillo va aparte (14 x 16 cm, ASUNCION), con el borde de arriba
  para doblar 3 cm y los otros tres de costura. Declara sus bordes libres: el bolsillo se aplica y
  se pespuntea, no se cose con costura de union, y el verificador de cobertura no lo puede contar.
- [x] La hoja de armado dice donde va (cm desde el costado y bajo la cintura) y como se cose
  (doblar el borde de arriba, pespuntear a 0,2 cm por los tres lados). Un molde que dibuja el
  bolsillo sin explicar donde va no esta terminado.
- [x] Tests: las cuatro opciones en pollera y tres en pantalon verifican, la pieza mide lo que dice,
  la hoja nombra el bolsillo y su ubicacion.
- [x] API (`bolsillos`, tamano y altura), chat ("con bolsillos adelante y atrás", "de 16 x 18",
  "traseros a 9 cm bajo la cintura") y selector en la web, verificado en escritorio y en celular.
- [x] Marca de ubicacion dibujada sobre la pieza del cuerpo (`Piece.marks`), en los dos ejes, en la
  vista previa y en el PDF. Test numerico: mide la marca contra el tramo "costado" a la altura del
  bolsillo y exige 6 cm adelante y 8 atras en las cuatro piezas.
- [x] Bolsillo de vivo, motor: pieza del vivo (13 cm de boca + 3 cm por punta), bolsa de 14 cm de
  profundidad y la boca marcada sobre el cuerpo como una LINEA (no un rectangulo). Verifica en
  pollera y pantalon. La hoja de armado explica los cuatro pasos: marcar la boca, coser el vivo,
  abrir la tela y cerrar la bolsa.
- [x] Bolsillo de vivo, API, chat y web: `bolsillo_tipo` (parche o vivo) y `bolsillo_boca` viajan
  por el pedido; el chat entiende "un pantalon con bolsillo de vivo"; la web tiene el selector de
  tipo y pide la boca en vez del ancho y el alto.
- [x] Bolsillo de vivo verificado en la web y en el celular: el formulario pide tipo y boca, el
  pedido viaja con `bolsillo_tipo` y `bolsillo_boca`, la vista previa muestra las piezas Vivo y
  Bolsa, y el PDF trae la boca como linea verde punteada a la altura y a la distancia que dice la
  hoja de armado. En el chat, "mejor de parche" cambia el tipo en un turno siguiente.
- [x] El vivo avisa que va de a uno: con "Los dos" el molde traia un solo bolsillo y la hoja lo
  decia como si fueran dos. Ahora la API y el chat avisan y la web no ofrece "Los dos" con vivo.
- [x] El short tambien lleva bolsillo, de parche y de vivo: antes el chat aceptaba "un short con
  bolsillo" y devolvia el short sin bolsillo, sin decir nada. Ahora se traza sobre las piezas del
  pantalon con las mismas alturas, el formulario lo ofrece y la hoja de armado lo explica.
- [ ] Mas adelante: boca reforzada y trabilla (lo que pide un cinco bolsillos).

## Lane de 3D (19-dic-2026)

- [x] El mapa de costuras dice, por costura, si el lado B se recorre al reves que el A
  (`invertido`). Sale de la misma asignacion que usa el verificador: antes se probaba sin invertir
  y despues invirtiendo, pero el resultado del intento se descartaba. En las seis prendas de hoy
  sale `False` en todas las costuras verificadas, o sea que los tramos ya emparejan en el orden
  declarado; `None` donde hay embebido declarado y no se resuelve orden.
- [x] El mapa de pollera S para el avatar, sobre las medidas del avatar (cintura 63,97 y cadera
  92,87 cm) y no sobre las de la tabla (68 y 92). El archivo escribe `medidas_cuerpo_cm`,
  `objetivos_molde_cm` y `holguras_cm` para que la medida del molde no se lea como la del cuerpo.
- [x] El contenedor `.ffbrc` que lee el motor de 3D: `scripts/ffbrc.py` lo escribe desde el molde.
  Es un ZIP con `manifest.json` (`format: formfabric`, `schema: 1`) y `garment.json` en milimetros:
  cinco paneles (Trasera L/R, Delantera L/R, Cinturilla) con el contorno punto a punto y los
  manejadores de las curvas, y trece costuras (cuatro de costado, seis de pinza, dos de centro y la
  cinturilla contra los diez tramos de cintura). La geometria sale del molde, no de numeros a mano.
- [x] El motor de 3D abrio el `.ffbrc` sin rechazos y confirmo el `reversed` como estaba: `false` en
  los cuatro costados, `true` en pinzas, centros y cinturilla.
- [x] La costura de la cinturilla va 1 a 1, como en el archivo de la M: el motor mide el lado entero
  de la banda (684,6 mm) y los 30 mm del cruce del cierre aparecen como desbalance declarado, no
  como defecto. Se probo una fraccion parcial (`t1 = 0,9562`) y se descarto: el motor mide el lado
  completo y el formato no tiene ningun caso probado con fraccion. `cinturilla_mm`,
  `cintura_paneles_mm`, `cruce_cierre_mm` y la aclaracion de la costura van en el `.ffbrc` y en el
  mapa.

## Auditoria de pedidos que el chat aceptaba sin hacerlos (20-dic-2026)

- [x] Cuarta tanda (21-dic, 00:10): sinonimos y numeros mal leidos. "goma" y "cintura de
  elastico" no daban cintura elastica (se perdia el pedido y salia rigida); "boca de 20 cm" en un
  pantalon se metia como boca del BOLSILLO; "al tobillo" daba largo a la rodilla; "tiros altos",
  "pretina ancha" y "tiras" no avisaban. Los cuatro corregidos, con test.
- [x] Tercera tanda (20-dic, 05:00): quince pedidos mas, entre ellos los dos que mas se piden de un
  buzo (capucha y bolsillo canguro), cintura baja, puños en una prenda que no es el buzo, cuello
  alto, manga ranglan, canesú, vista, doble tela, bajo deshilachado, plisado, jogger y jean. Tambien
  se corrigio un error de interpretacion: "ribete" suelto marcaba el bolsillo como de vivo aunque no
  se hubiera pedido un bolsillo; ahora solo lo marca "de ribete" o "de vivo".
- [x] Segunda tanda (20-dic, 03:00): ocho pedidos mas que se aceptaban en silencio. Cinturilla
  ancha, sin cinturilla, dobladillo ancho sin numero, cierre invisible, cordon, trabillas o
  pasadores, pliegues y tablas, y bolsillo metido en la costura (interior o de ojal). Todos avisan
  ahora, con el dato de lo que si se hace. El fruncido avisa solo si la cintura es rigida: con
  elastica es lo que se pide, y avisarlo seria contradecir la respuesta.
- [x] Barrido de veinte pedidos contra el chat para encontrar los que se aceptaban en silencio. Se
  arreglaron seis: short con cintura rigida (el short es elastico), cierre al costado, forro,
  abertura en el bajo, bolsillo cargo / plastron / con solapa (se hacia un parche sin decirlo) y el
  caso que lo destapo, el short con bolsillo. Cada uno ahora sale como aviso en "Ojo:" con la
  alternativa que si se hace, y hay test con la tabla de frases.

## Expectativa geometrica del molde para el carril de 3D (20-dic-2026)

- [x] El mapa escribe `alto_armado_mm`, medido sobre el molde y no sobre una malla: panel 612,5 mm
  (del punto mas alto de la cintura al dobladillo), cinturilla cortada 80 mm y terminada 40 mm (va
  doblada al medio), alto armado 640,0 mm en el centro y 652,5 mm en el costado (la cintura sube
  12,5 mm hacia el costado). Con eso el carril de 3D puede comparar su malla contra un numero del
  molde: 612,5 + 80 = 692,5 es la banda contada entera; lo que corresponde es 652,5.

## Boca de la pierna con numero (21-dic-2026)

- [x] `boca_cm` viaja por el brief, el diseno, la API, el formulario y el chat: es la boca terminada
  en cm. Pisa a `pierna` si vienen las dos. El chat entiende "boca de 20 cm" en pantalon y short.
- [x] Si el numero no entra en el trazado, el aviso dice en cuanto quedo y por que ("Pediste 40 cm
  de boca; la dejé en 30,5 cm porque queda fuera de lo que el trazado puede mover").
- [x] El short no pasa por el control de cierre del pantalon (su trazado es propio): con boca 24 y
  26 cm verifica, antes el control lo rechazaba y la dejaba en 29.
- [x] "Al tobillo" en pantalon ya no sale en silencio con el largo al piso: el molde toma el largo
  base menos 4 cm (`TOBILLO_DESPECE_CM`, 104 - 4 = 100 cm de cintura al piso) y lo avisa en "Ojo:"
  como estimacion propia, ofreciendo pedirlo en cm. El mensaje dice "Largo al tobillo: 100 cm de
  cintura al piso", no "el que pediste", porque el numero no lo escribio la persona. En pollera y
  vestido el tobillo sigue siendo el largo maximo (90 y 80 cm), sin despeje.

## Ancho de cinturilla pedible (21-dic-2026)

- [x] El ancho de la cinturilla es un parametro en cm (`cinturilla_cm`, 2 a 8 terminada)
  en el brief, el diseno, la API, el formulario y el chat. La pieza se corta del doble
  (8 cm de tela = 4 terminada, como antes) y la linea de hilo cae por el doblez. El
  chat entiende "cinturilla de 6 cm" y "pretina de 5".
- [x] La banda se traza en un solo lugar (`banda_cinturilla` en `pollera.py`) y lo usan
  la pollera, el pantalon y la pollera de volados; en los volados el ancho pedido se
  descuenta del alto de los niveles.
- [x] Fuera de 2 a 8 cm el chat lo deja en el limite y lo dice ("Pediste 9 cm; la dejé
  en 8 cm porque más de 8 deja de ser cinturilla").
- [x] Si el ancho pedido tapa el cierre, el molde lo avisa y no lo acomoda: con 8 cm en
  el pantalon quedan 7 cm a la vista del cierre de 15. Con elastica, menos de 3 cm no
  deja lugar para la elastica.
- [x] Bench: 140 casos (4 prendas x 7 talles x anchos 2 a 8, mas volados) sin una sola
  falla de verificacion.

## El limite de tasa hacia fallar la suite segun el orden (21-dic-2026)

- [x] Sintoma: `test_endpoint_chat` (y cualquier test de API que corriera despues de
  muchos pedidos) recibia 429 "demasiadas solicitudes" y fallaba con un KeyError, pero
  pasaba aislado. La causa no era el test: `api.main.limiter` es estado del proceso y
  TestClient usa siempre la misma clave, asi que la cuota de 30 pedidos por minuto se
  gastaba entre archivos.
- [x] Arreglo: `tests/conftest.py` reinicia el limitador antes de cada test. Ningun test
  depende de cuantos pedidos hicieron los demas, y el que prueba el limite sigue armando
  su propio limitador. Verificado con el arbol completo en tres tandas, las tres verdes
  (1211 + 1638 + 2246 = 5095 tests).

## Cuarta tanda de pedidos que se aceptan en silencio (21-dic-2026)

- [x] Barrido de 26 pedidos nuevos contra el chat, comparando contra la misma prenda sin
  el pedido extra. Siete se aceptaban en silencio: puntilla o encaje en el bajo, una tabla
  al costado (el plural estaba, el singular no), tiros bajos (igual: estaba "tiro alto"),
  rodillera, cinturón, lazo en la cintura y bolsillo de reloj. Los siete avisan ahora.
- [x] De paso, el velcro en la cinturilla: se aceptaba como cintura rigida sin decir que
  cierra con gancho o botón. Ahora lo dice.
- [x] El metodo queda como test: la tabla de frases en `test_cuarta_tanda_de_pedidos_que_el_molde_no_hace`
  falla si alguno vuelve a pasar en silencio.

## Quinta tanda: prendas fuera del catalogo y botones de mas (21-dic-2026)

- [x] Pedir una prenda que el motor no hace ("un chaleco", "un mono", "una jardinera", "un
  pijama", "una capa", "un body", "una polera", "un conjunto", "una malla", "un saco" y otras)
  volvia a preguntar "¿Qué querés que arme?" sin decir nunca que esa prenda no se hace. Ahora
  el chat lo dice primero, con la lista de lo que si hace, y despues pregunta.
- [x] "Con botones" o "con dos botones" se aceptaba en silencio: la cinturilla cierra con un
  gancho o un boton. Ahora lo avisa. Un solo boton no avisa nada, porque es lo que el molde hace.

## Sexta tanda: la tela no le gana a la prenda, dos prendas se preguntan (21-dic-2026)

- [x] "Una campera de jean" armaba un pantalon: la palabra de tela ("jean") le ganaba a la
  prenda nombrada. Ahora la tela solo elige prenda si el pedido no nombra otra ("un jean" es
  un pantalon), y si nombra una prenda que no se hace, el molde que se ofrece es el de esa
  prenda ("campera de jean" ofrece la remera de la campera, con el aviso de campera).
- [x] "Una pollera y una remera" armaba una pollera sin decir nada de la remera. Ahora no
  elige por orden de aparicion: pregunta cual de las dos. "Pantalon corto" sigue siendo un
  short, no dos prendas.
- [x] Un numero fuera de rango tumbaba el pedido con un error de validacion (el chat no
  contestaba nada): "largo de 200 cm", "manga de 100", "cinturilla de 20", "boca de 80",
  "escote de 60". Ahora se acota al rango del molde y se avisa cuanto quedo.

- [x] El numero acotado no se atribuye: con "largo de 200 cm" el ajuste dice "Largo: 150 cm."
  y no "el que pediste" (el Brief lleva `acotados` para que el molde sepa que lo acoto el).

## Septima tanda: medidas fuera de lo razonable (21-dic-2026)

- [x] Una cintura de 40 cm, un tiro de 10 o una cadera de 60 entraban al molde sin decir
  nada. Ahora cada medida tiene su rango razonable (ASUNCION, en `MEDIDAS_RAZONABLES`): fuera
  de rango se acota al borde y el aviso dice cual se uso ("La medida que pediste (cintura 40
  cm) está fuera de lo razonable (50 a 150 cm): usé 50 cm. Si es a propósito, decímelo y la
  dejo").
- [x] Cintura mayor que cadera: se avisa y no se toca ("revisá las medidas antes de cortar").
- [x] Un talle que no existe ya se decia ("No conozco el talle 60; uso el M").
- [x] La campera (y el tapado, el abrigo) ahora ofrecen el buzo y no la remera: manga larga,
  cuerpo cerrado, cinturilla abajo es lo mas parecido a una campera.

## Repaso de coherencia de la noche (21-dic-2026)

Tres cosas que pasaban cada una su test pero no cerraban entre si:
- [x] "Un pantalon al tobillo de 90 cm" ignoraba el 90 y ponia 100 (el despeje pisaba el
  numero de la persona). Ahora, si el largo viene escrito en cm, ese numero manda y el aviso
  del despeje no aparece.
- [x] "Cinturilla de 20 cm" daba dos avisos encadenados (1 a 15, despues 8). Ahora el chat
  acota en 2 a 8 con un solo aviso; el diseno sigue acotando lo que llega por API, con su
  motivo (mas de 8 es un canesu).
- [x] El aviso de campera decia "te armo una remera suelta como base" mientras el molde
  ofrecia el buzo. Ahora el texto y el molde dicen lo mismo.
- [x] Test de conjunto (`test_coherencia_de_la_noche`): tobillo con y sin numero, cinturilla
  fuera de rango, cinturilla y botones juntos, campera, medidas raras y cinturilla juntas.

## Un numero suelto en cm es el largo (21-dic-2026)

- [x] "Un pantalon de 90 cm" no tomaba el 90 como nada. Ahora, si es el unico numero con
  cm y no tiene dueno (no es cintura, manga, margen, boca ni cinturilla), se toma como largo
  de la prenda y se dice: "Tomé los 90 cm como largo de la prenda; si era otra medida,
  decímelo."
- [x] "Un pantalon de 90 cm de cintura" sigue siendo cintura; "con cintura de 70 y largo de
  90" no se toca.
- [x] Sin "cm" el numero es dudoso: "un pantalon 90" pregunta ("No sé qué son los 90: decime
  si es el largo de la prenda o una medida") en vez de asumir.

## Octava tanda: segundas vueltas del chat (21-dic-2026)

- [x] "Mas corta" sobre un largo escrito en cm saltaba a la etiqueta de abajo (de 90 a 82) y
  perdia el numero. Ahora mueve el numero 5 cm (`PASO_LARGO_CM`, ASUNCION) y lo dice: "Largo:
  85 cm." Sin "el que pediste", porque el numero lo movio el molde.
- [x] "Sin bolsillos" en el turno siguiente no apagaba nada: los bolsillos seguian puestos.
  Ahora los saca (y borra la boca y el tamano que se habian pedido).
- [x] "La otra" no dice cual: se pregunta en vez de contestar como si nada.
- [x] El resto de las segundas vueltas ya estaba bien: mas larga, "esa no, una remera", talle,
  ajuste, manga, vuelo, cinturilla, cintura elastica, tipo de bolsillo.

## Los avisos del chat tambien van impresos en el PDF (21-dic-2026)

- [x] Los avisos vivian solo en la pantalla: el PDF del molde no decia nada del despeje del
  tobillo, ni de una medida acotada, ni de que el molde no cerraba. En la mesa de corte el
  chat no esta. Ahora el pedido lleva los avisos (`CorteRequest.avisos`), el molde los hereda
  y la hoja de armado los imprime arriba de todo, bajo "OJO CON ESTE MOLDE".
- [x] Verificado con el caso del tobillo: el PDF dice "En el pantalón, «al tobillo» lo tomé 4
  cm más corto que el largo al piso: ese despeje es una estimación mía...".

## Talle: "talla" y "en L" (21-dic-2026)

- [x] "Una pollera talla L" y "una pollera en L" se ignoraban: el molde salia en M sin decir
  nada. Ahora las dos formas se leen como talle. "Un buzo en lana" no es un talle.
- [x] Un talle que no existe sigue diciendose ("No conozco el talle UNICO; uso el M").
- [x] El mapa de costuras acepta el ancho de cinturilla (`--cinturilla`, por defecto 4): con 6
  el alto armado da 660,0 / 672,5 mm y la banda 60 mm, igual que el molde y el PDF.

## Repaso final: la hoja de armado con banda pedida (21-dic-2026)

- [x] La hoja de armado no tiene ningun "4 cm" fijo de cinturilla: el renglon de la pieza sale
  del molde (4 cm terminada: 83,5 x 11 cm de corte; 6 cm: 83,5 x 15; 8 cm: 83,5 x 19, con los
  margenes incluidos) y el paso dice "doblala al medio a lo largo", que sirve para cualquier
  ancho.
- [x] Barrido de 28 casos de API y PDF despues de todos los cambios de la noche: 0 fallas.

## Decima tanda: metros, pulgadas y el articulo del error (21-dic-2026)

- [x] "1 metro" y "28 pulgadas" se leian como cm (un pantalon de 1 m salia con largo 11 cm y
  el molde no cerraba). Ahora se pasan a cm antes de interpretar y el aviso dice la cuenta:
  "Tomé 1 m como 100 cm", "Tomé 28 pulgadas como 71,1 cm". Cuando el numero ademas es el largo
  de la prenda, va un solo aviso.
- [x] El error del molde decia "No pude armar la pantalon clasico": ahora dice "el pantalon
  clasico" (articulo por prenda).

## Undecima tanda: decimales, reversible y dos cinturas (21-dic-2026)

- [x] La coma decimal ya estaba bien leida en todos los casos que probe: "90,5 cm", "cintura
  72,5", "70,5 y 95,5", "1,70 m" (170 cm), "1,05 m" (105 cm). El unico que se perdia era
  "un metro y medio": ahora son 150 cm, con el aviso en uno solo ("Tomé los 150 cm como largo
  de la prenda").
- [x] Los avisos escriben los numeros con coma ("90,5 cm", no "90.5 cm"), incluido el de las
  medidas fuera de lo razonable.
- [x] "Reversible" avisa que ese molde no se hace: se arma distinto (sin costuras a la vista y
  el bajo limpio de los dos lados), y este sale con las costuras de un solo lado.
- [x] "Dos cinturas" no se entiende: pregunta si es una cintura mas ancha (y cuantos cm) o
  otra cosa.

## Duodecima tanda: la tela que el molde no asume (21-dic-2026)

- [x] "Una pollera de jersey" o "un pantalon de punto" entraban sin decir que el molde esta
  trazado para tela plana: ahora avisa ("De punto el calce, los margenes y el remate cambian").
  Al reves tambien: "una remera de gabardina" avisa que el molde es de punto.
- [x] Las telas que si sirven no avisan: lino, gabardina, frisa en el buzo, y "algodon" queda
  afuera de la lista porque es tanto jersey como popelina.
- [x] Tope de avisos: un pedido con siete cosas que el molde no hace da seis avisos distintos,
  sin pisarse ni repetirse.

## Arreglo del test de juguetes (21-dic-2026)

- [x] `test_any_reasonable_size_closes` era un bug de verdad, no una expectativa vieja: oso
  sin costura, dos agujas, super bulky, 21,5625 cm pedía 21,56 y medía 24,35.
- [x] El molde ahora prueba las cuentas vecinas de la pieza que manda el tamaño y se queda la
  del alto medido más cercano. Barrido de 1 %: 83.628 casos, idénticos antes y después.
  Barrido fino 15-25 cm: 7 fuera de tolerancia antes, 0 después, ninguno peor.
- [x] El test no se tocó. Tolerancia del tamaño con una sola dueña (`SIZE_TOLERANCE`).
- [x] El barrido fino (15 a 25 cm en pasos de 0,0625, 7 combinaciones) queda como test
  permanente: `test_toy_height_lands_near_the_request_in_fine_steps`. Sin el arreglo se
  caen 7 casos de 583; con el arreglo, ninguno. La razon de la busqueda de vecinos y que
  la reemplazaria quedan escritas al lado del asignador en `toy.py`.
- [x] El arreglo de juguetes esta arreglado y con test, **no expuesto en la API desplegada**:
  el build del corte no trae `/pattern` (responde 404). Para exponerlo hay que sumar la ruta
  al build, decidir limite y cache, y desplegar aparte. Anotado en el README.

## Recorrido de diez pedidos reales (21-dic-2026)

- [x] Diez pedidos de punta a punta contra la API en vivo, mirando la hoja de armado y el PDF.
  Cuatro cosas no cerraban y quedaron arregladas: la tela del vestido, "boca angosta", "puños
  anchos", y el short (cintura elástica sin decirla + hoja que pedía pinzas en un molde sin
  pinzas). También "vestido largo con manga larga", que perdía el largo.
- [x] Cintura mayor que cadera: el chat pregunta antes de armar y, si la persona confirma, arma
  con la medida tal cual (D097). Antes salía el PDF con un aviso chico.
- [x] Cruces de palabras entre partes de la prenda: "manga larga" apagaba el largo de la prenda
  y "manga corta" apagaba el "corta". Los dos arreglados con un test por cada uno. Cuello/escote
  y cintura/cinturilla se probaron y no tienen el problema.

## Tope de uso del modo IA (21-dic-2026)

- [x] Cada interpretacion con IA cuenta contra un tope mensual (`IA_TOPE_MENSUAL`, 20000 por
  defecto, por variable de entorno). Al llegar, el chat sigue en modo basico con el aviso en
  pantalla, nunca con un error. Si el contador no responde, sigue con IA y queda la red del
  tope por proceso (`SUBQ_MAX_CALLS`).
- [x] El contador tiene dos formas: `sqlite` (global si el disco persiste) y `memoria` (por
  instancia). En Vercel no hay disco compartido, asi que hoy el tope es por instancia; la
  cuenta global necesita un almacen compartido y eso se decide aparte (D098).
- [x] El build de la API del corte ahora falla si el paquete armado no puede importar la app
  (comprobacion de import desde adentro del paquete; el 500 en produccion fue por
  `api/limites.py` que el script no copiaba). Despliegue en un solo paso con
  `scripts/deploy_corte_api.sh`, que fija el proyecto por nombre antes de desplegar y verifica
  `/health`: asi un deploy no puede crear un proyecto nuevo en la cuenta del usuario.

## Encabezado por medidas propias (21-dic-2026)

- [x] Cuando el molde sale de medidas propias y no de un talle, la prenda lo dice: el PDF y el
  SVG dicen "medidas propias (cintura 64, cadera 92,9)" en vez de "talle M", el resumen lleva
  `etiqueta_talle` y el chat arma "a tus medidas (...)". Un molde que dice un talle que no es,
  es un dato falso en la prenda que se vende.

## Cuenta global del tope de IA (22-dic-2026)

- [x] Contador `IA_CONTADOR=blob` sobre un store privado de Vercel Blob: una lectura sin cache
  (`?cache=0`) y una escritura con overwrite por interpretacion (`ia/uso-<periodo>.json`).
  `sqlite` y `memoria` quedan igual que estaban. Tests con el store simulado: cuenta, mes nuevo,
  cabeceras del protocolo, error de lectura, error de escritura y contenido que no es un entero
  (`tests/test_limite_blob.py`).
- [x] Si el store no responde, el turno sigue: cuenta local por instancia con `IA_TOPE_LOCAL`
  (2000 por defecto) y nunca un error para la persona (D101, condicion aprobada por el usuario
  el 21-dic).
- [ ] Falta la activacion, que decide el usuario: crear el store privado, conectarlo a
  `style-studio-corte-api` y redesplegar con `scripts/deploy_corte_api.sh`. Antes de prenderlo,
  una prueba real contra el store (leer, sumar, leer) para confirmar la URL privada y las
  cabeceras.
- Investigado y descartado por ahora: Upstash Redis (500.000 comandos por mes y atomico, pero
  cuenta nueva), Neon (ya instalado, pero driver Postgres y arranque en frio), Global Config
  (250 escrituras por mes) y Vercel KV, que ya no existe.

## Tabla de largos de costura de referencia (23-dic-2026)

- [x] `docs/costuras-referencia.md` con el largo de cada costura declarada, por talle (remera
  XS a 3XL y buzo), medido con el mismo motor que verifica el molde. Se regenera con
  `scripts/tabla_costuras.py`.
- [x] Lo que la tabla deja fijado: cada mitad de la copa mide exactamente su sisa (0,0 mm de
  diferencia en todos los talles, resuelto por biseccion), hombro, costado y tubo de manga salen
  iguales, y las unicas holguras declaradas son el rib al 85 % (remera) y el puno y la cinturilla
  del buzo.
- [x] Queda anotada la medicion del carril 3D del 23-dic (copa de 2,3 a 9,6 mm mas larga que su
  sisa) con la salvedad de que el `.ffbrc` que midio no sale del exportador del repo en este
  commit: falta que ese carril diga que lo genero.
- [x] Comentarios corregidos: altura de copa 0,58 x sisa (decia 0,55) y tolerancia de costura
  0,5 cm (decia 0,4), en el docstring de la remera y en `docs/fuentes.md`.

## Exportador `.ffbrc` para las prendas de punto (23-dic-2026)

- [x] `scripts/ffbrc.py` acepta remera, buzo y vestido: piezas al doblez enteras (media pieza mas
  su espejo), piezas de a dos como dos paneles, y las costuras de la declaracion con el largo de
  cada lado y el `ratio` entre los dos (D102). Pollera y pantalon salen igual que antes.
- [x] Ida y vuelta probada: los largos del archivo coinciden con `docs/costuras-referencia.md` en
  el talle M y la remera sale en los seis talles. Buzo: 7 paneles y 19 costuras. Vestido: 9 y 39.
- [ ] Falta que el carril 3D rehaga la comparacion con un molde nuestro, que es la que vale, y diga
  si el doblez exportado como panel entero le sirve.
- Hallazgo abierto, sin tocar: el rib y la cinturilla del buzo estan a la mitad de lo que se cosen
  (42,5 % y 45 %). El verificador no lo ve porque compara mitad contra mitad; arreglarlo cambia el
  molde.

## Bandas a la mitad: rib y cinturilla (23-dic-2026)

- [x] Arreglado (D103): la tira de cuello y la cinturilla del buzo se median sobre media prenda
  y quedaban a la mitad. Ahora miden el factor declarado sobre la vuelta entera y la costura
  declara `factor=2.0`, como la cinturilla de la pollera. Banco antes/despues en
  `docs/banco-bandas-2026-12-23.md`.
- [x] Tests nuevos (`tests/test_corte_bandas.py`): en los seis talles la banda mide el 85 % del
  escote entero y el 90 % del bajo entero, la costura declara el factor y los tres moldes siguen
  verificando. Los tests viejos que fijaban la comparacion contra media pieza quedaron al dia.
- [ ] Pendiente de decision: el puno del buzo se declara `cut=1` y hacen falta dos por prenda.
  No se toco.

## El puno del buzo, de a dos (23-dic-2026)

- [x] El puno se declaraba una sola vez y un buzo lleva dos mangas: ahora `cut=2` (D104). La hoja
  de armado dice "Puno x2" y la tela estimada incluye el segundo. La cinturilla sigue de a una.
- [x] El `.ffbrc` del buzo pasa a 8 paneles y 20 costuras; el test del exportador quedo al dia.

## Salida de plotter (23-dic-2026)

- [x] Una hoja grande a escala 1:1 con el molde entero, sin partir piezas (D105). Tamano sacado
  del contenido, rollo de 610 mm primero y 914 solo si no entra; si no entra en ninguno, se avisa
  el ancho necesario y no se escala. La remera M entra en una hoja de 59 x 118 cm.
- [x] Los mismos elementos que el A4 menos la hoja de armado: cuadro de control de 5 x 5, nombre
  de pieza, hilo, piques y margenes de costura.
- [x] `POST /corte/pdf?formato=plotter` y el bloque `plotter` en el resumen de `/corte`; la
  pantalla ofrece las dos salidas con una linea cada una.
- [ ] La pantalla no se probo en el navegador ni se corrio el build del front en este entorno.
- [ ] No desplegado: lo coordina el padre para no pisar el deploy que corre con el OK del usuario.
- [x] Acomodo en columnas balanceadas: cada pieza va a la columna mas baja, asi el hueco de abajo a
  la derecha desaparece (remera M sigue en 59 cm de ancho y la pollera baja de 154,6 a 143,7 cm de
  alto). Nombres de pieza a 16 pt, que son 5,6 mm impresos.


- [x] Matriz de cortabilidad (D107): `engine/corte/matriz.py` recorre 90 combinaciones (6 familias
  x 7 talles, 44 variantes que el chat puede pedir, 4 cuerpos de medidas propias) y controla
  piezas una vez y enteras en el A4 y en el plotter, cantidades declaradas iguales en la hoja de
  armado y en el `.ffbrc`, bandas al perimetro entero por su factor y medidas objetivo contra el
  cuerpo. `tests/test_matriz_cortabilidad.py` falla si alguna deja de ser cortable; la tabla esta
  en `docs/matriz-cortabilidad.md` y se regenera con `scripts/matriz_cortabilidad.py`.
- [x] Hallazgo de la matriz, arreglado: la boca de la pierna pedida no se podia usar. Con
  `boca_cm` arriba de 31 cm en el talle M el pantalon no cerraba (entrepierna de la espalda hasta
  1,35 cm mas larga) y la pantalla devolvia el error interno; ahora se acerca al maximo viable y
  se avisa (D106). Tests en `tests/test_corte_boca.py`.
- [x] Hallazgo de la matriz, arreglado: el `.ffbrc` del pantalon y del short tiraba
  `KeyError: pieza desconocida: trasera` porque el exportador armaba la lista con los nombres de
  la pollera. Ahora las piezas salen del patron (viajan los bolsillos) y se exportan las costuras
  de entrepierna ademas de las de costado.
- [x] El volado 4 de la pollera se corta cuatro veces (`cut=4`) y el `.ffbrc` escribia una sola
  copia: ahora escribe un panel por copia, en pares espejados, y exporta las costuras de los
  volados entre si y contra el costado (de 1 a 9 costuras en la pollera con volados).
- [x] El campo de la boca de la pierna en la pantalla avisa que el molde la ajusta al maximo que
  puede, en vez de ofrecer 60 cm como si el motor llegara.
- [ ] Abierto: la matriz no controla la cadera ni los largos porque ningun molde los declara como
  objetivo. Cerrarlo es declarar esos objetivos en cada trazador, con banco antes/despues.
- [ ] Abierto: el trazado del pantalon solo cierra en una ventana angosta de boca; resolverlo
  para cualquier ancho es trabajo de trazado con banco en los siete talles.

- [x] Pierna ancha de verdad (D108): la rodilla de la espalda pasa a ser parametro del trazado y
  `armar_corte` la abre hasta que las dos costuras cierran, asi que la boca pedida se respeta de
  10 a 60 cm en los siete talles de pantalon y short, sin acercarla. Banco antes/despues en
  `docs/banco-pantalon-ancho-2026-12-24.md`; 34 combinaciones nuevas en la matriz (121 en total).
- [x] La rodilla se busca con paso fino (0,1 cm) despues del paso grueso, y se queda con la mas
  chica que cierra: en el talle M va 1,0 con la boca de la formula, 1,8 con boca 32, 2,8 con 40,
  3,1 con 50 y 3,2 con 60. Banco regenerado con esos valores.

- [x] Los piques cubren las dos caras de cada costura (D112): ademas de la regla de D110, cada
  tramo que una costura declara lleva su pique en el medio, y `con_piques` corre al final del
  armado del molde. Las seis familias quedan con pique en los dos lados de cada costura.
- [x] El `.ffbrc` lleva los piques: cada uno ubicado sobre el contorno del panel (tramo y fraccion
  leidos del molde), asi vale para el panel espejado y para la pieza al doblez. Tests en
  `tests/test_piques_ffbrc.py`; en el PDF se ven como marcas que cruzan el margen.
- [ ] Ajeno a este carril, ya roto en la punta de la rama: cinco goldens de punto fallan
  (`test_raglan` x2, `test_set_in`, `test_yoke`, `test_flat`) desde D111. Verificado con y sin
  estos cambios.

## Hito 113 — Piques y segmentos 1-based en el `.ffbrc`

Verificado con `pytest` (suite completa, seis tandas), `ruff` y `mypy engine` en verde,
salvo los seis tests rojos que ya venian rojos de D111 (`test_raglan` x2, `test_set_in`,
`test_yoke`, `test_flat`, `test_prosa`).

- [x] `piques_con_id`: un `id` por costura que empareja los dos lados; los piques sueltos
      van desde 1000.
- [x] El `.ffbrc` escribe `{"p", "id", "segment", "t", "kind", "depth", "width", "angle"}`
      por pique, anclado al contorno del panel ya exportado (espejado incluido).
- [x] Costuras y piques en el mismo espacio: 1-based sobre los tramos entre nodos.
- [x] `segment_base: 1` en `garment.json`; `leer()` convierte los archivos viejos (sin el
      campo, 0-based) y rechaza una base desconocida.
- [x] Tests de formato, de ancla y de ids emparejados por costura.
