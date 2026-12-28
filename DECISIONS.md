# Decisiones

Bitacora de decisiones tomadas por el agente. Formato: decision, alternativas,
motivo. Las marcadas **ASUNCION** son convenciones no respaldadas por una
fuente publica verificada.

## D001 — Formato de API de Refuseless (2026-11-09)

- **Decision:** adaptador compatible con OpenAI Chat Completions.
- **Evidencia:** documentacion oficial de Refuseless
  (`https://docs.refuseless.com/api/chat-completions`): `POST
  https://api.refuseless.com/v1/chat/completions`, mensajes OpenAI,
  `response_format` pasado tal cual, `Authorization: Bearer`. La pagina del
  modelo confirma el id `deepseek-v4.1-flash-fast`.
- **Alternativas:** SDK de Anthropic (`/v1/messages`), SDK OpenAI. Se eligio
  HTTP directo para no agregar una dependencia pesada y controlar timeouts,
  cache y reintentos.
- **Nota:** la documentacion no afirma explicitamente que
  `deepseek-v4.1-flash-fast` acepte imagenes. Por eso el sondeo
  (`ai/probe.py`) lo verifica con una imagen sintetica y el sistema falla con
  un mensaje claro si no las acepta. No se asume vision.

## D002 — Python 3.12 con uv

- **Decision:** `uv` administra Python 3.12 y el entorno virtual.
- **Motivo:** el stack fijado lo pide. `uv` no estaba instalado; se instalo con
  el instalador oficial en `~/.local/bin`.

## D003 — IR como salida final estructurada

- **Decision:** el simulador consume `engine.ir.Pattern`, la misma estructura
  que alimenta texto, SVG y PDF. No existen dos representaciones.
- **Alternativa:** serializar el patron a un formato aparte solo para el
  simulador. Se descarto por duplicacion y riesgo de divergencia.
- **Consecuencia:** la IR debe declarar el conteo final de cada vuelta y los
  objetivos de medida; el simulador los verifica de forma independiente.

## D004 — Redondeos

- **Decision:** redondeo half-up explicito (`engine.rounding.round_half_up`).
- **Motivo:** el redondeo bancario de Python sorprende y no es el esperado en
  tejido. Toda conversion puntos<->cm documenta su redondeo.

## D005 — Medidas y holguras

- **ASUNCION:** los valores de la tabla de talles son puntos medios de los
  rangos de Craft Yarn Council; los largos, contornos de brazo/cuello/espalda
  y las holguras por ajuste (entallado -2 cm, regular +6, holgado +12, muy
  holgado +20) son valores de trabajo de este motor, no una tabla publicada.
- **Motivo:** se necesitaba una base determinista para generar patrones. Se
  documentan en `docs/fuentes.md` y son editables via medidas propias.

## D006 — Raglan sin hileras cortas

- **ASUNCION:** la version inicial del raglan top-down no incluye hileras
  cortas para el escote. Se genera un escote circular parejo y se advierte en
  el patron. Las variantes V, barco y cuello alto se manejan cambiando el
  contorno de montado y el borde, no la geometria del canesu.
- **Motivo:** las hileras cortas agregan una complejidad de verificacion alta
  para el primer hito de prenda. Se declara la limitacion en `PROGRESS.md`.

## D007 — FAKE_AI deterministico

- **Decision:** con `FAKE_AI=1` el extractor usa muestras sinteticas
  deterministas derivadas del hash de la imagen, con ruido controlado, para
  poder testear votacion y reparacion sin red.
- **Motivo:** los tests deben correr sin costo y sin depender del proveedor.
  La evaluacion con `FAKE_AI=1` mide el efecto de la votacion sobre ese ruido
  simulado y se informa como tal; no es una medicion del modelo real.

## D008 — PDF con ReportLab

- **Decision:** PDF con ReportLab; SVG propio.
- **Alternativas:** WeasyPrint (depende de librerias nativas del sistema).
  ReportLab es mas portable y suficiente para el diseno del patron.

## D009 — Semantica de efectos del simulador

- **Decision:** el simulador usa la tabla de `engine/stitches/kinds.py` como
  unica fuente de verdad. `m1l`/`m1r`/`yo`/`ch` consumen 0 y producen 1;
  `kfb` y `crochet_inc` consumen 1 y producen 2; las disminuciones consumen 2 y
  producen 1; el anillo magico produce 6 puntos.
- **Motivo:** modela como se teje realmente: un aumento levantado o una lazada
  no consumen un punto existente, se intercalan entre puntos. Los generadores
  deben incluir los puntos tejidos de la vuelta ademas de los aumentos.
- **Consecuencia:** `build_step` falla si la suma de consumos no coincide con
  los puntos disponibles; el simulador vuelve a comprobarlo sobre la IR final.
- **Conteos declarados:** una seccion puede declarar
  `meta.expected_increases` y `meta.expected_decreases`; el simulador suma los
  aumentos/disminuciones reales (no el delta neto) y los compara.

## D010 — Supuestos del raglan top-down

- **Decision:** el primer generador de prenda usa raglan compuesto: los
  aumentos de cuerpo y de manga pueden ocurrir en la misma vuelta o en
  vueltas separadas; la axila se monta al separar las mangas.
- **ASUNCION:** canesu, cuerpo y mangas en jersey. Si se pide otro punto base
  se advierte y se usa jersey; las texturas y el colorwork se integraran en
  hitos posteriores.
- **ASUNCION:** 4 cm de axila, 4 cm de holgura de brazo, 4 cm de ruedo y puño,
  3 cm de cuello (8 cm en cuello alto/embudo). Tolerancia de medidas 2.5 cm
  (1 cm en largos).
- **ASUNCION:** si el canesu estandar (aumentos en vueltas alternas) no deja
  lugar para el largo de manga pedido, se aumenta en cada vuelta y se advierte.
  Esto permite mangas cortas y tres cuartos sin hileras cortas.
- **ASUNCION:** escotes V, barco, cuadrado y cuello alto cambian el contorno
  de montado y el borde, no la geometria del canesu. Sin mangas se rechaza:
  pertenece a la familia chaleco.
- **Motivo:** mantener el primer generador verificable y explicito; toda
  limitacion se declara en el patron y en `PROGRESS.md`.
- **ASUNCION:** una manga larga que no alcanza el contorno de muneca dentro de
  la tolerancia se rechaza con `ImpossibleProportionsError`; en mangas corta y
  tres cuartos el contorno de puno no se compara contra la muneca (el largo
  termina antes) y se advierte si las disminuciones no alcanzan.

## D011 — Extractor con votacion y evaluacion fake

- **Decision:** el extractor ejecuta N=3 muestras con temperatura 0.4, valida
  cada salida con `GarmentSpec`, repara como maximo 2 veces devolviendo el error
  y consolida por mayoria campo por campo. La confianza es el acuerdo entre
  muestras; los desacuerdos se agregan a `incertidumbres`.
- **Decision:** si una muestra sigue invalida se descarta y se usan las demas;
  si ninguna es valida, falla con `ExtractionError`.
- **Decision:** se intenta `response_format` JSON schema; si el endpoint lo
  rechaza, se reintenta sin el y se valida igual contra Pydantic.
- **Decision:** con `FAKE_AI=1` las respuestas son deterministas y la eval mide
  el flujo/votacion, no la vision real. Se informa como tal en el reporte.
- **Motivo:** el modelo es barato pero poco fiable; la redundancia y la
  validacion son la garantia, no la confianza en una sola respuesta.

## D012 — Umbrales de vision clasica

- **ASUNCION:** cuantizacion k-means en Lab con `random_state=0`, muestreo
  deterministico de hasta 20 000 pixeles y filtro de mediana 3x3 para limpiar
  etiquetas aisladas.
- **ASUNCION:** deteccion de repeticion por diferencia media de la imagen
  desplazada; el periodo de mayor score entre `min_period` y un tercio del
  lado. Es una aproximacion, no un detector de motivos de tejido.
- **ASUNCION:** segmentacion por color de borde con umbral 42 y componente
  conexa mas grande; rembg/SAM quedan detrás de la misma interfaz.
- **ASUNCION:** la eval usa imagenes sinteticas hasta incorporar fotos reales
  con derechos claros.

## D013 — API, persistencia y flujo web

- **Decision:** la API usa SQLite para patrones e imagenes. Cada patron se
  guarda serializado en JSON junto con el texto es/en; las imagenes tienen
  vencimiento configurable (`IMAGE_TTL_HOURS`) y se guardan solo para trazabilidad
  y posibles reprocesos, no se sirven publicamente.
- **Decision:** `engine/serialization.py` es la unica conversion IR <-> JSON;
  la API, la web y el almacenamiento consumen ese formato. Al deserializar se
  reconstruyen los tipos del motor (`YarnWeight`, `Op`, `Step`, etc.), no se
  trabaja con diccionarios sueltos.
- **Decision:** `POST /pattern` vuelve a pasar el patron por el simulador antes
  de guardarlo; si falla, responde 422 y no persiste nada. El texto se genera
  deterministicamente en es/en desde la IR.
- **Decision:** limite de tasa en memoria por IP (`RATE_LIMIT_PER_MINUTE`),
  subida maxima configurable (`MAX_UPLOAD_MB`) y validacion de imagen con el
  mismo preprocesado de vision. Para produccion con varias instancias habria
  que mover el limite a un almacenamiento compartido.
- **Decision:** la web es Next.js + TypeScript + Tailwind, mobile-first, con
  confirmacion editable de atributos y confianza visible. La API se configura
  con `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`).
- **Motivo:** cerrar el flujo foto -> confirmacion -> PDF sin agregar
  infraestructura; SQLite y el limite en memoria son suficientes para el
  desarrollo y se pueden reemplazar por Postgres/Redis sin cambiar el contrato
  de la API.
- **Limitacion:** el flujo se probo con `FAKE_AI=1`; no habia clave para la
  vision real. La web se verifico con `npm run build`, no con automatizacion de
  navegador.

## D014 — Redactor y critico con validacion de numeros

- **Decision:** el redactor recibe el texto canonico completo (ya calculado y
  verificado) y solo puede reescribirlo. La validacion extrae todos los numeros
  de la respuesta y rechaza cualquiera que no aparezca en el texto canonico o
  en la IR (medidas, conteos, material, densidad, etc.).
- **Decision:** si tras 3 intentos la respuesta sigue con numeros no permitidos,
  se devuelve la plantilla determinista. El texto del patron siempre existe,
  aunque la IA falle.
- **Decision:** el critico recibe la foto, el `GarmentSpec` y un resumen del
  patron; devuelve `observaciones` y `riesgos` en JSON validado. Sus salidas son
  solo informativas y nunca se aplican automaticamente al patron.
- **Decision:** ambos roles usan el mismo modelo configurable, pero llamadas y
  prompts separados; `AI_MODEL_WRITER` y `AI_MODEL_CRITIC` permiten asignar
  modelos distintos sin tocar codigo.
- **Limitacion:** la validacion por conjunto no detecta un numero permitido
  usado en el contexto equivocado. La red de seguridad fuerte es la plantilla
  determinista y el simulador. Se documenta en `PROGRESS.md`.
- **Motivo:** cumplir "la IA interpreta; el codigo calcula" incluso en la
  redaccion, sin bloquear la entrega del patron si el modelo se porta mal.

## D015 — Familias planas, canesú circular y manga encajada

- **Decisión:** hombro caído, cardigan y chaleco se generan como piezas planas
  rectangulares en `engine/garments/flat.py`. No se modelan sisas, escotes ni
  ojales en esta versión; las limitaciones se declaran con advertencias
  (`warning.flat_panels`, `warning.no_neck_shaping`, `warning.no_buttonholes`,
  `warning.vest_armhole`). El cardigan usa espalda de medio contorno y dos
  delanteros de un cuarto cada uno, para que la costura lateral cierre.
- **Decisión:** el canesú circular se genera con aumentos uniformes repartidos
  (`engine/distribution.py`), sin líneas de raglán; la profundidad objetivo es
  la sisa de la tabla + 4 cm y se acorta para mangas cortas. El jacquard no se
  convierte en gráfico en esta versión: se conserva la paleta y se advierte
  (`warning.colorwork_not_charted`).
- **Decisión:** la manga encajada se simplifica con disminuciones parejas en
  los bordes de la sisa y de la copa, usando las mismas vueltas de sisa en
  cuerpo y manga. Se declara `warning.set_in_simplified`; no se modela una
  curva completa de copa ni hileras cortas.
- **Decisión:** el texto detecta el montaje inicial de una sección plana y el
  render tiene un despachador genérico (`render_schematic_svg`); el PDF elige
  el dibujo según `meta.family`.
- **Motivo:** ampliar familias sin inventar números ni prometer construcciones
  que el motor todavía no verifica. El simulador valida conteos, consumos,
  largos y uniones de costura; las limitaciones quedan visibles para la
  persona tejedora.

## D016 — Accesorios y dimensiones propias

- **Decisión:** `PatternParams` incorpora `dimensiones_cm` para medidas que no
  pertenecen a la tabla de talles corporal (`head`, `width`, `length`, `palm`,
  `foot_length`, `thumb`, etc.). Si una clave no se informa, se usa un default
  documentado como ASUNCIÓN.
- **Decisión:** gorro, bufanda, cuello, mitones, medias, chal y manta viven en
  `engine/garments/accessories.py`. Las piezas planas usan el mismo esquema
  genérico de SVG/PDF que las familias planas.
- **Decisión:** el gorro se genera en redondo con corona de 4 disminuciones por
  vuelta hasta 4 puntos; las medias son tubulares, sin talón; los mitones son
  cuatro piezas planas (mano y pulgar delantero/trasero) que se cosen; el chal
  y la manta son rectangulares. (Actualizado por D019: dos secciones
  reutilizables, mano y pulgar, con nota de armado).
- **Motivo:** cubrir accesorios con números deterministas y verificables sin
  prometer construcciones que todavía no están modeladas. Las limitaciones se
  declaran con advertencias visibles en el patrón.
- **Limitación:** no se implementaron guantes con dedos, talón de media,
  mitones tubulares ni chal triangular/modular. Quedan para una iteración
  posterior.

## D017 — Crochet: amigurumi y piezas planas

- **Decisión:** la técnica `crochet` se despacha antes que las familias de dos
  agujas. Amigurumi usa anillo mágico y aumentos/disminuciones de 6 puntos por
  vuelta; la forma se deriva de `spec.forma` (`straight` = esfera, `boxy` =
  cilindro, `a_line`/`curved` = cono).
- **Decisión:** el granny square se genera como un cuadrado sólido en punto
  alto, no como el motivo clásico de grupos; se declara con
  `warning.granny_simplified`. Una bufanda en crochet se genera como panel
  plano rectangular.
- **Decisión:** las medidas de crochet se toman de `dimensiones_cm` (`diameter`,
  `height`, `size`, `width`, `length`) y la densidad de la tabla de referencia
  por grosor de hilo, editable con `densidad`; se advierte que es una
  referencia de dos agujas (`warning.crochet_gauge`).
- **Motivo:** entregar amigurumi y piezas planas verificables sin prometer
  cambios de color, módulos unidos ni el motivo clásico de granny square.
- **Limitación:** no hay patrones de prendas en crochet, cambios de color,
  ensamblaje de módulos ni relleno/detalles de amigurumi.

## D018 — Persistencia de proyectos, contador y despliegue

- **Decisión:** el proyecto del usuario se guarda en `localStorage` del
  navegador (patrón serializado, texto y posición del contador). El patrón
  también queda en SQLite por id para PDF/SVG. No se agregan cuentas ni
  autenticación en esta entrega.
- **Decisión:** el contador de vueltas es una herramienta de lectura: recorre
  los pasos ya verificados y no altera la IR ni los números. Wake Lock es
  opcional y best-effort.
- **Decisión:** la API expone CORS configurable, cabeceras de seguridad,
  compresión y límite de tasa en `/pattern`; la web se construye en modo
  standalone y se despliega con Docker Compose.
- **Motivo:** cerrar el flujo de uso real sin introducir autenticación ni
  sincronización que no estaban en el alcance.
- **Limitación:** los proyectos no se comparten entre dispositivos; SQLite no
  escala a varias réplicas; el e2e de Playwright no se ejecutó por falta de
  navegadores instalados.

## D019 — Medidas por categoría, bolso/pieza plana y mitones

- **Decisión:** la UI de medidas muestra talle y holgura solo para prendas
  (pullover, cardigan, chaleco). Para accesorios, crochet y piezas del hogar
  muestra únicamente las medidas de esa categoría. La confirmación también
  oculta escote, largos y ajuste cuando no aplican.
- **Decisión:** las técnicas ofrecidas se limitan por categoría
  (`supportedTechniques`) y se normalizan al cambiar de categoría. Las
  categorías sin familia se bloquean antes de llamar al motor.
- **Decisión:** bolso y `otra prenda` se generan como paneles rectangulares
  (en dos agujas/circular y en crochet) con una advertencia que declara que no
  se modelan asas, forro, cierre ni unión de módulos. La pieza plana es el
  fallback honesto para una foto no reconocida. El esquema del bolso es un
  dibujo técnico (cuerpo, textura, doblez y asas punteadas opcionales), no un
  rectángulo vacío; las asas se marcan como no incluidas.
- **Decisión:** los mitones se generan como dos secciones reutilizables (mano y
  pulgar), con una nota que indica hacer dos piezas de cada una y coserlas. El
  SVG/PDF dibuja una silueta de mitón con el pulgar, en lugar del rectángulo
  genérico. Esto reemplaza las cuatro secciones repetidas de D016.
- **Motivo:** evitar errores 422 evitables, no pedir talles a quien teje un
  cuadrado y que el PDF represente la prenda que se va a tejer.
- **Limitación:** el bolso no tiene asas/forro/cierre; la pieza plana no infiere
  una prenda; los mitones siguen siendo piezas planas cosidas, no tejidos en
  redondo con pulgar integrado.


## D020 — Cuadrado de crochet vs bolso y prompt extractor v2

- **Problema:** una foto de un cuadrado de crochet con motivo radial se
  clasificaba como `bag` con confianza 1.0. El modelo justificaba la elección
  por la forma cuadrada, aunque no había asas, abertura ni volumen.
- **Decisión:** agregar la categoría `granny_square` para cuadrados/módulos de
  crochet y hacer explícita la diferencia en el prompt `extractor-v2`: un
  bolso requiere abertura, volumen y asas/correas; un panel cuadrado plano es
  `granny_square` (crochet), `other` (panel plano) o `blanket` (manta), nunca
  `bag` solo por su forma.
- **Decisión:** la UI ofrece `Cuadrado / granny square`, limitado a crochet, con
  la medida del lado; el motor lo despacha a la familia `granny_square`.
- **Decisión:** el SVG/PDF del granny square muestra un cuadrado técnico con
  textura, rondas, borde y medidas, rotulado como motivo simplificado.
- **Motivo:** evitar que un cuadrado se convierta en un bolso con asas y que el
  PDF muestre una pieza que la foto no respalda.
- **Limitación:** el generador produce un cuadrado sólido simplificado; no
  reproduce el motivo floral de la foto. La advertencia se muestra en el texto
  y el esquema se rotula como simplificado.

## D021 — Presentación determinista: instrucciones comerciales y diagramas de piezas (2026-11-10)

- **Problema:** las instrucciones listaban cada vuelta sin comprimir (poco
  legible) y el esquema era una silueta geométrica genérica de poca utilidad.
- **Decisión (sin IA en el dibujo):** el esquema se genera por código a partir
  de la IR verificada, no con un modelo generativo ni con un LLM que “dibuje”.
  Motivo: los números/forma deben ser verificables y coherentes con el
  simulador; un modelo de imagen inventa y un LLM que emite SVG no garantiza
  geometría correcta. La IA ya cumplió su rol al interpretar la foto (extractor);
  mejorar el dibujo es un problema de render determinista, no de prompt/modelo
  de imagen.
- **Decisión:** `engine/blocks.py` introduce bloques tipados compartidos por
  texto y PDF. La compresión de vueltas es **solo presentacional** (no altera
  la IR ni los conteos): rangos de vueltas idénticas y ciclos con progresión
  (repeticiones de relleno enmascaradas, nota que se repite), anclados en la
  vuelta con nota y declarando siempre el conteo final. Se emiten abreviaturas
  con glosario automático de las usadas. `render_pattern_text` conserva su
  firma y la validación de números del redactor IA sigue comparando contra la
  IR/texto canónico.
- **Decisión:** `render/schematic.py` dibuja **diagramas de piezas paramétricos**
  derivados del perfil de puntos por sección (`step.stitch_count_end`/gauge) y
  de las medidas: contorno según la progresión de puntos, cotas y conteos
  `inicio → fin`, por familia. Un único SVG sirve a web y PDF.
- **Decisión:** `render/pdf.py` compone un PDF estilo patrón comercial (portada,
  esquema embebido, tablas, glosario, instrucciones) desde los mismos bloques.
  El esquema se embebe con `svglib` (`pyproject.toml`); si no está instalado,
  el PDF se genera sin el dibujo embebido (fallback explícito, no falla).
- **Limitaciones:** el contorno de prendas es una representación simplificada
  por sección/familia (no deriva curvas finas de escote/sisa/copa donde la IR
  no expone esa geometría); la web no maquetó aún con la jerarquía de
  bloques/PDF. Afinar contornos y cartas de punto es trabajo determinista
  posterior.
- **Verificación:** 2136 tests, `ruff` y `mypy engine` en verde; demo
  regenerada. Commits `daf4489`, `daa06d9`, `184fe90`, `cd0fe4d`.

## D022 — Diagnóstico de calidad y rumbo: estándar de mercado primero (2026-11-11)

- **Diagnóstico:** el resultado decepcionaba por causas de concepto y de motor,
  no por la IA. (1) El motor usa solo categoría y medidas: lo que la IA ve
  (`texturas`, motivo) no se usa en ningún generador, así que mejorar el
  modelo o el prompt no cambia el PDF. (2) Había errores de corrección que los
  tests no veían: elástico como `40 d, 40 r`, densidad de dos agujas en
  crochet (medidas falsas), separación de mangas incompleta, claves i18n
  crudas en el PDF, granny "square" tejido como rectángulo de hileras.
  (3) El PDF está lejos de la especificación de mercado (un talle, faltan
  secciones). (4) No hay evaluación de calidad de salida, solo coherencia.
- **Decisión de producto:** el objetivo de esta etapa es un **patrón base de
  calidad comercial inspirado en la foto**, que declara con claridad lo que no
  reproduce. Reproducir motivos complejos (pétalos, puffs, relieves) requiere
  una capa de diseño (IA describe estructura con vocabulario cerrado, el
  código calcula y verifica); queda como etapa posterior, después de que el
  estándar de salida esté resuelto.
- **Orden:** correcciones (hecho, commits `4a170ff`..`6810406`) → todos los
  talles en un solo patrón con notación `a (b, c)` → PDF con las 14 secciones
  de la especificación → evaluación de salida → capa de diseño.
- **Alternativas descartadas:** cambiar de modelo de visión primero (no
  cambia la salida mientras el motor ignore los atributos); generar texto o
  números con LLM (viola "la IA interpreta, el código calcula").

## D023 — Patrón de mercado: todos los talles, documento de 14 secciones y PDF (2026-11-11)

- **Todos los talles en un patrón (`engine/multisize.py`):** cada talle se
  genera y pasa por el simulador por separado. Solo la presentación se
  combina: se alinean las líneas por su forma (texto sin números) y los
  números se escriben `a (b, c)`. Las líneas que existen solo en algunos
  talles van como "Solo talles L, XL: ... 7 (14) ...". Garantía testeada en
  las 6 familias de prenda: proyectar el texto combinado a un talle
  reproduce exactamente el texto de ese talle.
  *Alternativa descartada:* un motor "multi-talle" que calcule todos los
  talles a la vez; duplicaba la lógica y debilitaba el simulador.
- **Comparar talles reveló errores de escalado que el simulador no podía
  ver** (verifica contra objetivos que calcula el mismo generador): sisa del
  raglán de 25 → 14 cm entre M y L, y disminuciones de manga con intervalos
  irregulares. Se corrigieron en el motor (esquema estándar de raglán con
  F/S/P vueltas; intervalo único de manga) y hay tests de propiedades.
- **Notación comercial:** etiquetas relativas en dos agujas ("Vuelta
  siguiente", "Repetir las últimas 5 vueltas 13 veces más"), "todos los pts
  al der", aumentos de raglán con marcadores, "der hasta quedar 3 pts",
  puntos de control de medida; crochet mantiene las vueltas numeradas.
  Abreviaturas ES alineadas con la especificación (der, rev, 2pjd, laz,
  desl, pts, mc), tildes y modo infinitivo.
- **Documento (`engine/document.py`) y PDF (`render/pdf.py`):** las 14
  secciones de la especificación, nivel CYC derivado de las técnicas
  usadas, tabla de talles con letras A, B, C... iguales a las del esquema,
  aguja/ganchillo en mm y US (tablas CYC verificadas), página X de Y,
  marcadores del PDF, A4/Carta, versión para imprimir y talle resaltado.
- **Portada sin foto:** la foto de entrada suele ser de un tercero
  (Instagram), así que no se publica en el PDF; la portada usa el esquema.
  Si más adelante la persona sube la foto de su propia prenda terminada,
  puede ir en la portada.
- **CLI:** `scripts/generar_patron.py` (`make patron`) toma un YAML/JSON con
  `spec` + `params`, no el YAML de diseño libre de la especificación. Motivo:
  el producto parte de una foto y el motor necesita `GarmentSpec`, no texto
  de instrucciones escrito a mano. Ver próximos pasos en `HANDOFF.md`.

## D024 — Las texturas de la foto llegan al patrón; correcciones en prendas en piezas (2026-11-11)

- **Panel de textura (`engine/garments/panels.py`):** trenzas, calados,
  bodoques y nido de abeja se tejen como un panel centrado (2 rev de borde)
  en espalda y delantero: raglán y canesú circular en redondo; hombro caído,
  cárdigan y chaleco en plano. Los motivos no cambian el conteo, así que el
  simulador verifica cada vuelta igual; en la IR el panel es un `Repeat`.
  El texto usa marcadores y remite al gráfico (sección Gráficos del PDF).
  *Alternativa descartada:* textura en toda la prenda, que obliga a ajustar
  todos los conteos al múltiplo del motivo y rompe aumentos y disminuciones.
  *Pendiente:* manga encajada (la sisa corta el panel) y compensar el ancho
  que las trenzas quitan (hoy se avisa: muestra sobre el panel).
- **Revisar familias en piezas encontró errores de tela y de forma**, no de
  presentación: jersey plano tejido todo al derecho (santa clara), elásticos
  planos que tejían arroz o damero, y manga encajada con sisa de raglán (sin
  hombros). Se corrigieron en el motor y en el catálogo, con tests que
  verifican la tela (columnas del elástico, revés al revés) y la forma (ancho
  de espalda y sisa de la tabla).
- **Web:** las texturas detectadas se muestran en español y se pueden quitar
  antes de generar, porque ahora cambian el patrón y la visión fina es el
  punto débil de la IA.

## D025 — Pendientes de texturas, escote y evaluación (2026-11-11)

- **Panel en manga encajada:** `FlatRows` lleva los pts lisos a cada lado del
  panel, así la sisa cierra y disminuye en los bordes sin moverlo. El texto
  resume los tramos lisos y escribe las hileras con forma con marcadores.
- **Escote redondo** en manga encajada, hombro caído y chaleco: cierre
  central y cada hombro por separado, con uniones verificadas contra la
  espalda. El cárdigan sigue con escote recto (aviso).
- **Compensación de trenzas con dato medido**, no con una regla inventada:
  `panel_motivo_cm` (ancho de una repetición en la muestra). Los pts se
  agregan junto al panel y se quitan antes del borde, la sisa final o el
  escote, para no tocar la forma ni las uniones.
- **Evaluación con fotos (`make eval-fotos`):** mide por separado la IA
  (precisión por campo) y el patrón que sale de lo que vio (rúbrica
  determinista). Probado una vez con la IA real sobre la imagen de prueba:
  categoría y técnica correctas; el modelo describió los pétalos como
  bodoques y los huecos como calado, lo que es razonable. Falta el conjunto
  de fotos con derechos claros para medir de verdad.

## D026 — Cualquier tejido, fotos imperfectas y varias fotos (2026-11-11)

- **Ninguna combinación sin patrón.** De 62 combinaciones de categoría ×
  técnica × construcción que la IA puede devolver, todas fallaban con
  "no soportado". Ahora `engine/garments/routing.py` lleva cada una a la
  familia verificada más cercana y lo declara como advertencia `approx_*`:
  máquina → dos agujas; guantes → mitones; crochet de mitones o medias →
  dos agujas; amigurumi a dos agujas → crochet; construcciones de pullover
  sin familia → la más parecida (de abajo hacia arriba → manga encajada,
  piezas → hombro caído, resto → raglán). *Alternativa descartada:* rechazar,
  porque deja a la persona sin nada y la aproximación es honesta si se avisa.
  El PDF conserva esas advertencias al regenerar los talles.
- **Crochet de prendas:** pullover, cárdigan y chaleco en rectángulos (la
  construcción de crochet más común para principiantes), gorro (círculo
  plano + tubo), cuello y chal. Textura no identificada y jacquard sin
  gráfico se avisan siempre.
- **Varias fotos (hasta 4) y calidad medida.** `/analyze` acepta `files`.
  `vision/quality.py` mide desenfoque, resolución y exposición sin IA; el
  aviso va al prompt (para que el modelo sea prudente) y a la web (para
  pedir otra foto). Prompt `extractor-v3`: combina fotos, clasifica aunque
  la foto sea mala bajando la confianza, y elige lo más cercano para piezas
  fuera de catálogo. La web dejó de reescribir técnica y construcción en
  silencio.

## D027 — Escote del cárdigan (2026-11-11)

- En V por defecto; redondo si la foto muestra cuello redondo, alto o
  chimenea. Cada delantero pierde la mitad del escote de la espalda, así el
  hombro coincide (JoinCheck). V: disminuciones en dos ritmos regulares
  desde la altura de la sisa (ASUNCIÓN). El panel de textura se centra en la
  zona del hombro para que el escote no lo alcance.

## D028 — Capa de diseño: motivos radiales de crochet (2026-11-11)

- **Problema:** la IA veía un mandala y el motor entregaba un granny clásico.
- **Decisión:** la IA describe la *estructura* con vocabulario cerrado
  (`MotifDesign`: forma, simetría, bandas con punto, color y grosor
  relativo) y el motor calcula vueltas por banda, puntos por vuelta
  (círculo plano: 2π·r / ancho de punto, redondeado a la simetría), vueltas
  caladas, la vuelta que cuadra y las esquinas. El simulador verifica cada
  vuelta. Es coherente con "la IA interpreta; el código calcula": el modelo
  no da ningún conteo; la simetría y el orden de bandas son observaciones,
  como la paleta.
- *Alternativas descartadas:* que la IA escriba las vueltas (viola la regla
  y no cierra); un catálogo cerrado de mandalas (no generaliza).
- Si las bandas no entran en la medida pedida, se entrega más grande y se
  avisa (no se falla). 2000 diseños al azar: todos verificados.
- Probado con la IA real sobre `patron.jpeg`: cuadrado, simetría 8, 8
  bandas con 4 colores, 3 muestras coincidentes.
- *Límite:* no reproduce la forma exacta de cada pétalo (picos, arcos de
  cadenas); reproduce bandas, punto, color y simetría.

## D029 — Formato contra PDFs comerciales de referencia (2026-11-12)

- **Contexto:** se compararon nuestros PDFs con 20 patrones gratuitos de
  marcas (crochet y dos agujas, en `patrones-crochet/` y
  `patrones-dos-agujas/`, solo como referencia de formato: no se copian
  diseños ni se commitean).
- **Decisiones:**
  - Gráfico de símbolos de crochet (convención Craft Yarn Council) para
    motivos y granny square, siempre con leyenda propia. Se dibuja desde la
    IR verificada: un símbolo por punto producido. Motivos con más de 170
    pts en la vuelta mayor: se dibuja ampliado un sector de la simetría
    (≥ 1/4), como hacen los impresos.
  - Esquema por letras (sirve para todos los talles) también para cárdigan
    (V o redondo, abertura con tapa) y chaleco.
  - Texto: ciclos de forma ("Repetir las últimas 4 hileras N veces"),
    "*2 der, 2 rev; rep desde * hasta quedar 3 pts, ..." y unidades repetidas
    agrupadas "(cl, cad, saltar 1) 9 veces".
  - Elástico plano 2x2 para cualquier cantidad de puntos (antes 1x1 o santa
    clara según el talle: un talle salía sin elástico).
- *ASUNCIÓN:* proporciones de altura de los símbolos (pb 1, mpa 1,4,
  pa 1,9, pad 2,5) son de dibujo, no de tejido.
- *Pendiente:* retícula de colores para jacquard/fair isle (familia 2 de los
  gráficos de referencia).

## D030 — Principios del dibujo de crochet y pistas antes del análisis (2026-11-13)

Revisión de una tejedora con experiencia sobre un motivo generado: los puntos
del borde no mostraban dónde se tejían y los bordes del cuadrado se veían
desparejos.

- **Principios del gráfico** (`render/crochet_chart.py`):
  1. Cada símbolo sale del punto de la vuelta anterior donde se teje
     (`_anchors`, a partir de lo que consume cada operación de la IR). Si la
     cabeza queda lejos (vuelta que cuadra), el símbolo va en tamaño normal en
     el borde y una guía punteada lo une con su base: nada se calcula a ojo.
  2. En un lado recto los puntos van de pie, perpendiculares al lado, no
     apuntando al centro.
  3. Las vueltas redondas se giran para que la esquina caiga sobre el punto
     donde se teje (las redondas son simétricas; girarlas no cambia el tejido).
  Test: `test_every_chart_symbol_is_anchored_on_the_stitch_it_is_worked_into`.
- **Pistas previas**: en la subida, dos preguntas opcionales ("¿con qué está
  tejido?", "¿qué es?"), con "No sé" por defecto. Se le dicen al modelo y
  además mandan sobre su respuesta (confianza 1). Alternativa descartada:
  pedir más datos antes; la mayoría se los salta y la foto ya los da.
- **Defaults**: medida del motivo según las vueltas de la foto y el hilo;
  grosor preseleccionado con el estimado de la foto (commit 993a164).

## D031 — Comparación con patrones publicados: canesú legible, gorro real, foto, descripción libre y guía humana (2026-11-16)

Contexto: se compararon tres resultados nuestros (gorro de elástico, osito, pullover con canesú de jacquard) con patrones que circulan en internet. Los nuestros perdían en tres frentes: técnica mal detectada (agujas → crochet), texto ilegible (canesú con una línea "Solo talles…" por vuelta) y ausencia de voz humana y de imagen de la pieza.

Decisiones:
- **Canesú circular**: 6 vueltas de aumento repartido (`YOKE_INCREASE_ROUNDS`) con crecimiento geométrico y vueltas lisas entre medio, iguales en todos los talles. Cada vuelta se escribe "(5 der, m1l) 4 veces, (4 der, m1l) 14 veces"; ninguna vuelta reparte exacto, así siempre tiene la misma forma y el texto multitalle no se parte. ASUNCIÓN: sistema de porcentajes de E. Zimmermann (3 vueltas) y patrones comerciales (4-8). Alternativa descartada: aumentar en casi todas las vueltas (lo que había), ilegible.
- **Repeticiones** entre paréntesis: "(ops) N veces" en vez de "Repetir N veces: ops", que no dejaba ver dónde terminaba la repetición.
- **Gorro de dos agujas**: respeta el punto de la foto. En elástico, el gorro entero va en 2x2 y la corona disminuye dentro del elástico (primero los reveses, después los derechos). En los demás puntos, la corona va en gajos (4-10, el que mejor ajusta la medida), cada 2 vueltas y el final en todas si no entra en ~1/3 del alto (`CROWN_SHARE`, ASUNCIÓN). Se une en redondo sin cerrar entre partes y se termina pasando la hebra por los puntos (`meta["gather"]`).
- **Extractor v4**: reglas para distinguir agujas de crochet por la superficie (columnas de V, elástico, nudos) y la descripción libre de la persona como dato.
- **Descripción libre** antes de analizar (hasta 600 caracteres), en lugar de dos desplegables; la API sigue aceptando `tejido`/`categoria`.
- **Foto en la portada** del PDF (`?foto=<image_id>`), reprocesada (sin EXIF, achicada). Vive lo que dura la imagen guardada (`IMAGE_TTL_HOURS`).
- **Guía (IA, segunda pasada)**: notas de una tejedora experta por sección, intro y cierre (`ai/guide.py`, `guide-v1`). No puede tener ningún número (ni cifras ni palabras); se valida y repara hasta 2 veces y, si no cumple, el PDF sale sin guía. Así la IA aporta la voz humana sin poder contradecir el cálculo. El PDF la pide al descargarse (con caché del cliente de IA); `?guia=false` la omite.

## D032 — Guardas de jacquard en el canesú circular (2026-11-16)

- **Decisión:** si la foto muestra fair isle, el canesú circular
  (`engine/garments/yoke.py`) lleva guardas horizontales con un gráfico cada
  una, en lugar de advertir "no incluye un gráfico de jacquard".
- **Motivos** (`engine/colorwork.py`): biblioteca chica de motivos
  geométricos ORIGINALES generados por reglas (damero, puntitos, crucecitas,
  zigzag, rombos, abetos, estrellas por simetría octogonal). Un "cortador de
  flotes" garantiza flotes de 5 pts como máximo (vuelta circular); hay test
  para todos los motivos y alturas. La IA no elige celdas ni números: solo la
  paleta (ya existente). El primer color es el fondo (**ASUNCIÓN**: la paleta
  viene ordenada por dominancia); si faltan colores se completan con unos por
  defecto.
- **Ubicación:** guardas en los tramos de vueltas lisas entre aumentos, con
  una vuelta lisa antes y al menos una después: borde (damero, repetición de
  2) después del último aumento, porque el conteo final es fijo y siempre
  múltiplo de 4; guarda principal en el tramo anterior; mediana y chica más
  arriba (tramos 6, 5, 3 y 1 con 6 aumentos). La altura sale del tramo más
  corto entre el talle pedido y todos los de la tabla, así el gráfico es el
  mismo en el patrón multitalle (test).
- **Conteos:** los conteos intermedios del crecimiento geométrico se ajustan
  al múltiplo más cercano de la repetición de la guarda de su tramo, sin
  repartos exactos (el texto multitalle sigue sin "Solo talles"). El
  conteo final no cambia. El simulador verifica en cada vuelta de gráfico que
  la repetición entre justa y que la vuelta no cambie el conteo
  (`chart_repeat`).
- **Documento:** texto "tejer las vueltas 1 a N del gráfico K, repitiendo R
  veces los W pts del gráfico"; gráfico SVG (`render/colorwork.py`) con
  cuadros de color, símbolo por color para B/N, vueltas a la derecha, llave
  de repetición y referencias con nombre de color aproximado; versión en
  texto con letras. Si el cuerpo tiene panel de textura, ese es el gráfico 1
  y los de jacquard siguen. El esquema pinta las guardas en el canesú.
- **Metraje:** `Materials.color_meters` (A = total; contrastes = puntos de
  contraste + 1/3 por punto de flote, **ASUNCIÓN**).
- **Alternativas descartadas:** un gráfico único de todo el canesú con las
  disminuciones dentro de las guardas (como varios patrones publicados): más
  fiel, pero mezcla forma y color y rompe el texto multitalle; dejar que la
  IA dibuje el motivo: viola "la IA interpreta, el código calcula".
- **Límites:** no reproduce el dibujo de la foto; las guardas son de 2
  colores por vuelta; en hilos muy gruesos solo entran dameros; intarsia y
  mosaico siguen sin gráfico; la IA no elige "estilo" de motivo todavía.

## D033 — Amigurumi en piezas (crochet y dos agujas) con plantillas de figura (2026-11-16)

**Decisión.** El amigurumi se genera como un juguete en piezas, como los
patrones publicados: cada pieza es una sección de la IR (cabeza, cuerpo,
brazos y piernas "tejer 2", y según la figura orejas, hocico y cola), con su
cierre, su relleno y un armado con números calculados (`Pattern.finishing`,
nuevo; `Section.end_note_keys`, nuevo). La IA solo elige la plantilla
(`GarmentSpec.figura`: `bear`, `bunny`, `cat`, `generic`); las proporciones
están en `engine/garments/toy.py` y escalan con una sola medida, la altura
del muñeco sentado. Sin figura: muñeco sin orejas y una nota.

- **Geometría.** Cada pieza crece desde su extremo cerrado; su forma es una
  lista de tramos (contorno objetivo, largo sobre el tejido; "lo más rápido"
  o "lo que falte"). Los cambios se reparten parejo y van de a un sector
  (6 pts en crochet, 8 en agujas) por vuelta o por hilera del derecho, así
  cada vuelta se escribe "*n pb, aum; rep". El simulador verifica conteos y
  el largo de cada pieza (tolerancia 20 %); el generador rechaza con
  `too_small_for_yarn` una altura que no entra en el hilo.
- **Dos agujas: en plano, no en redondo.** Alternativas: en redondo con
  agujas de doble punta (sin costura) o en plano. Se eligió en plano y en
  jersey, desde pocos puntos montados, con kfb/2pjd en las hileras del
  derecho, fruncido de los extremos y costura con punto colchonero, porque
  montar 6-8 puntos en redondo es lo más difícil para una principiante y es
  la construcción clásica de juguetes de dos agujas. El texto escribe solo
  las hileras del derecho ("Hileras pares: rev") como los patrones impresos.
  Se quitó el ruteo que forzaba el amigurumi de agujas a crochet.
- **ASUNCIONES** (docs/fuentes.md): proporciones de las plantillas (cabeza
  0,52 x altura, cuerpo 0,38 de diámetro y 0,58 de costado, brazos 0,12 x
  0,34, piernas 0,16 x 0,28, orejas, hocico y cola); altura por defecto por
  grosor (10 a 40 cm); tejido apretado (pb CYC x 1,25, jersey CYC x 1,15,
  con ganchillo/agujas más finos: DK 3 mm / 3,25 mm); 8 aumentos por hilera
  del derecho en agujas; altura sentado = 0,9 x cabeza + 0,9 x costado del
  cuerpo; ojos al 56 % de la cabeza separados 18 % del contorno, ojos de
  seguridad de ~1 mm por cm de cabeza.
- **Esquema.** `render/toy.py` dibuja el muñeco armado de frente con formas
  simples a escala de la IR, rótulos en una columna con líneas guía y la
  cota de altura afuera del dibujo (antes la cota "Ancho" pisaba el borde).
- **Descartado:** formas sueltas (esfera, cilindro, cono con `spec.forma`):
  no eran un patrón de juguete.

## D034 — Exactitud geométrica, no solo aritmética (2026-11-16)

Pedido: "si vas a hacer un cuadrado, no puede tener 10 puntos de un lado y 11 del otro". El simulador ya garantizaba que cada vuelta consume y produce lo declarado, pero una vuelta puede cerrar la cuenta y ser incoherente.

Decisiones:
- **Simulador, en cada patrón antes de entregarlo**: (1) toda vuelta con 4 esquinas tiene los 4 lados iguales (`square_sides`); (2) mangas, puños y tapas izquierda/derecha tienen el mismo conteo en cada vuelta (`pair_mismatch`); (3) delanteros y lados del escote en espejo pueden ir como mucho UNA hilera corridos (los cierres van al principio de una hilera de su lado, como en los patrones publicados) y terminan con los mismos puntos.
- **Texto multitalle** (`tests/test_exactness.py`): se proyecta el texto fusionado a cada talle y los conteos `[N pts]` tienen que ser, en orden, los de la IR de ese talle. 7 familias × 3 grosores.
- **Redactor de IA**: la versión reescrita tiene que tener exactamente la misma secuencia de números que el patrón calculado (antes alcanzaba con que cada número existiera en el patrón: "12 vueltas" cambiado por "8 vueltas" pasaba). Si no, se repara o se entrega la plantilla.
- Comprobado además por muestreo: 3108 vueltas cuadradas de 400 motivos al azar, todos con lados iguales; todas las piezas pares de 8 familias × 7 talles × 3 grosores, iguales.

## D035 — Idiomas, PDF ajustable al final y dibujo de puntos coherente (2026-11-16)

Contexto: la persona vende para el mercado hispano e internacional (sobre todo en inglés). Pidió elegir cosas al descargar el PDF, todas sus fotos en la portada, gráficos arriba, nada de "créditos y legales" (lo consultó con un abogado) y poder firmarse como creadora.

Decisiones:
- **Cinco idiomas del patrón**: es, en, fr, de, it (`engine/i18n/`, mismas claves y mismos `{parámetros}` en todos; test). El idioma se elige al descargar: el patrón guardado se regenera con ese idioma y vuelve a pasar por el simulador (los números no dependen del idioma, pero algunos textos se fijan al generar).
- **Costo de IA**: la guía humana se pide solo para el idioma que se descarga, una vez, y queda en caché por (patrón, idioma). Alternativa descartada: pedir los cinco idiomas en una sola consulta (paga cinco veces la salida aunque se use uno, y una respuesta larga falla más la validación). Los números escritos en palabras se prohíben por idioma ("dos" es número en es y "la espalda" en fr).
- **Último paso**: idioma, talle resaltado y grosor del hilo se cambian ahí (talle e hilo recalculan y verifican al instante), más papel, guía sí/no, fotos de portada y "Diseñado por" (opcional, máx. 80 caracteres; va en portada, pie y metadatos del PDF).
- **PDF**: portada con todas las fotos elegidas (una grande o grilla de 2); el esquema y los gráficos van primero; sin sección de créditos/legales ni la nota "diseño propio"; sin salto de página forzado antes de las instrucciones.
- **Interfaz web** en los cinco idiomas, inglés por defecto (o el del navegador).
- **Cuándo hay dibujo con cada punto** (regla de coherencia): se dibuja punto por punto donde la posición de cada punto no es obvia por el texto: motivos y cuadrados de crochet, texturas y trenzas, jacquard y, nuevo, las vueltas de aumento del amigurumi al crochet (`render/toy.py::render_round_chart_svg`). El dibujo lista solo las piezas que se tejen exactamente igual, vuelta por vuelta (`engine/document.py::_round_chart_pieces`). No se dibuja punto por punto el jersey liso (todas las casillas serían iguales: los patrones comerciales dan esquema y medidas) ni el amigurumi a dos agujas (sus vueltas son "tejer todo" o aumentos repartidos que el texto ya ubica).

## D036 — Amigurumi "bolita": cabeza y cuerpo en una sola pieza (2026-11-17)

Contexto: un gatito bolita (prueba de la persona en `pruebas/`) salía con cabeza, cuello, cuerpo sentado, brazos, piernas y cola larga, y 41 cm de alto; el de la foto es una esfera de unos 18 cm.

Decisiones:
- Nuevo campo `GarmentSpec.cuerpo_juguete` (`pieces` | `ball`), que la IA elige por la forma (prompt `extractor-v5`, campo votado) y la persona puede corregir en la confirmación.
- `ball`: una esfera (`BALL_D` = 0,9 del alto), 4 patitas cortas, orejas según el animal (punta, redondas o largas) y cola corta (gato) o pompón (oso, conejo). Armado propio: ojos, orejas, patitas y cola en vueltas calculadas de la esfera.
- ASUNCIÓN: alto por defecto = la mitad del muñeco sentado del mismo hilo (`BALL_HEIGHT_FACTOR`); proporciones de orejas, patitas y cola medidas a ojo sobre juguetes bolita publicados. Con super bulky da 18 cm, como la foto.
- Verificado con la IA real: el gatito sale `cat` + `ball` con confianza 1,0; el osito de las comparaciones sigue `bear` + `pieces`.

## D037 — Catálogo ampliado al ~95 % (2026-11-17)

Base: `docs/investigacion-2026-11.md`.

Decisiones:
- **Vocabulario primero, motor después.** Todas las opciones comunes entran ya en `engine/spec.py`; la IA las reconoce con el prompt `extractor-v6`, que genera sus listas desde los enums. Mientras una opción no tenga cálculo propio, `engine/garments/routing.py` la manda a la familia verificada más parecida y el patrón lo avisa (`warning.approx.*`). Implementar una opción = borrarla de esas tablas. Un test garantiza que toda categoría da un patrón verificado o un rechazo honesto.
- **Subtipos en lugar de multiplicar categorías:** `estilo_gorro`, `objeto_plano` + `forma_plana`, `objeto_funda`, `estilo_manga`, `estilo_manta` y `motivo.estilo_granny`. La IA elige primero qué es y después de qué tipo.
- **No se separa `construccion` en tres ejes** (hombro / dirección / armado), aunque la investigación lo sugiere: la dirección y el armado los decide el motor, y la foto solo informa el hombro. Se suman los hombros que faltaban.
- **Seed/moss:** se mantienen los valores (`seed` = punto arroz, `moss` = punto arroz doble) y el prompt explica cómo distinguirlos; las etiquetas por idioma dicen el nombre local.
- **Textos por área** (`engine/i18n/areas/*.py`): cada línea de trabajo suma sus claves en su propio módulo, en los cinco idiomas, sin tocar los catálogos base.
- **Bugs viejos que expuso el barrido**, sin entregar nada mal porque el simulador los frena: mitones con punto arroz (múltiplo); cárdigan con cuello alto + largo corto (delanteros distintos).

## D038 — Hogar con cálculo propio (2026-11-17)

Las cinco categorías de hogar de D037 (`flat_item`, `cozy`, `basket`, `pillow`,
`rug`) dejan de aproximarse: `engine/garments/home.py` (+ `home_shapes.py`), en
crochet y dos agujas, con esquema propio (`render/home.py`) y textos en
`engine/i18n/areas/home.py`.

- **Tres geometrías** (investigación 2026-11): disco/rectángulo, base + tubo,
  base + paredes. El óvalo es solo de crochet (cadena por los dos lados); en
  agujas se entrega un rectángulo con aviso (`warning.home.knit_oval`):
  alternativa descartada, óvalo con aumentos en hileras cortas, porque no es
  una construcción común ni simple.
- **Una densidad por patrón** (el simulador usa una sola): en agujas las piezas
  rectangulares van enteras en punto bobo (densidad propia, el documento lo
  dice) y las redondas en jersey; no se mezclan bobo y jersey en una pieza
  salvo bordes de pocas hileras.
- **Funda redonda** = base cerrada (círculo) + paredes con holgura negativa;
  mate con cierre hacia la boca; termo con correa. **Bolsita**: crochet sin
  costuras desde una cadena trabajada por los dos lados; agujas, tira doblada
  (montar 6-8 pts en redondo en un fondo rectangular es difícil para
  principiantes).
- **Dos puntos nuevos** (`StitchKind.CROCHET_EDGE`, `PICK_UP`): puntos tejidos
  sobre un borde que suman un punto sin consumir uno vivo (otro lado de la
  cadena base, extremos de hileras, levantar puntos). Sin ellos el óvalo, la
  bolsita sin costura y el canasto rectangular no se podían escribir en la IR.
- **Cambios compartidos chicos:** `Section.meta["continue"]` (la sección sigue
  de la anterior, sin "Con N puntos en la aguja"), `meta["explicit_rounds"]`
  (el óvalo no se comprime en "repetir las vueltas 5-6": cada vuelta crece
  distinto), `meta["garter_gauge"]` (la muestra se mide en punto bobo) y
  `doc.weave_ends_toy`/`technique.toy_assembly` solo para amigurumi (antes
  dependían de que el patrón tuviera armado).
- Carpetita o posavasos al crochet con un motivo visible: motor de motivos.
- ASUNCIONES en docs/fuentes.md, "Hogar".
## D039 — Prendas: top, vestido, saco, bolero, poncho/ruana, escotes, largos y mangas (2026-11-17)

- Tablas comunes en `engine/garments/options.py` (largos cintura -10 cm, codo 0,6; vestido +20/+37/+55 cm; saco +15/+35; escotes; holgura y alto de tira). ASUNCIONES.
- Sin mangas (top por defecto) → manga encajada con sisa formada y tiras de sisa (`warning.approx.sleeveless` si se pidió otra construcción). Cardigan/crochet sin mangas: sin piezas de manga.
- Vestido/línea A: borde = max(pecho, cadera)+holgura; línea A ×1,25 (ASUNCIÓN). Aumentos en los costados (raglan, canesú) o disminuciones en los bordes (piezas). Con panel de textura el cuerpo va recto.
- Escotes: mock/scoop/cowl en todas las familias de agujas; henley/polo (tapa de 2,5 cm, abertura 8 cm, 3 ojales) en hombro caído, manga encajada y chaleco; cuello chal en cardigan/saco. En raglan/canesú henley/polo/chal siguen aproximados; en crochet todos los escotes nuevos siguen aproximados.
- Mangas globo (+40 %), campana (×1,5, borde santa clara) y casquillo (tira de 2 cm) en raglan, canesú y manga encajada; en hombro caído, cardigan y crochet se tejen rectas con aviso.
- Hombro caído modificado (escalón de 4 cm) implementado; T = hombro caído sin aviso. Saddle, dolman y side-to-side siguen aproximados.
- Bolero de un rectángulo (agujas y crochet), poncho de dos rectángulos y ruana (`GarmentSpec.estilo_poncho`, campo nuevo), talles adulto XS-3XL y niño 2-12.
- Bugs: delanteros de cardigan corridos 2 hileras (primera disminución ≥2 hileras después del comienzo del escote); contorno de crochet con doble redondeo.

## D040 — Rama principal `main`, higiene de artefactos y remoto (2026-11-19)

- La rama de trabajo `build/main-agent` pasa a ser `main`: era la única rama con historia y el remoto estaba vacío. Se fusionaron los commits pendientes de i18n de accesorios antes de publicar.
- No se versionan: `.claude/` ni `.commandcode/` (configuración local de agentes), `*.tsbuildinfo` y `.hypothesis/` (artefactos), `pruebas/`, `comparaciones/`, `prueba*.pdf`, `patron*.pdf` y `patron.jpeg` (material de la usuaria).
- Tampoco se versionan `patrones-crochet/` ni `patrones-dos-agujas/`: son PDFs de terceros descargados como referencia de formato; su propia guía prohíbe redistribuirlos. Quedan solo en local.
- El remoto `origin` apunta a `github.com/LeonardoVenezia/beauty-pattern` y la rama publicada es `main`.

## D041 — Devolución de la tejedora: gráfico completo del canesú y maquetación (2026-11-21)

Fuente: `MEJORAS.md`, resumen del feedback de Marcela (tejedora experimentada)
sobre el PDF "Pullover con canesú circular". Deficiencia principal: los
gráficos de jacquard se mostraban sueltos, sin unirse nunca.

Decisiones:
- **Gráfico completo del canesú** (`render/yoke_chart.py`, página propia del
  PDF): todas las guardas apiladas en su orden real con las vueltas lisas
  (franja gris clara) y las de aumentos (gris oscuro con triángulo) entre
  medio, sobre un sector de 2-3 repeticiones por guarda. Numeración continua
  de vueltas a la derecha (la misma del texto), columnas numeradas al pie de
  cada guarda, llave roja del rapport y etiqueta por guarda con la cuenta
  "repetir N veces ... hasta completar los X pts", el alto en cm y una sola
  leyenda general. Los datos salen de `YokeOverview`
  (`engine/document.py`, motor, determinista): vueltas, tipo y
  repeticiones por talle. *Alternativa descartada:* un gráfico con los
  aumentos dentro de las guardas (ya descartada en D032: mezcla forma y
  color).
- **Se dibuja el talle del esquema** y se avisa: los otros talles cambian solo
  el número de vueltas lisas, no el dibujo. *Alternativa descartada:* un
  gráfico por talle (multiplica páginas sin información nueva).
- **Tabla de repeticiones y medidas por guarda** (rapport, repeticiones por
  talle en notación `a (b, c)`, puntos de la vuelta, alto y ancho de una
  repetición) + "cuenta de control" exacta en puntos
  (`rapport x repeticiones = puntos de la vuelta`), como pidió Marcela.
- **Gráficos individuales de a dos por fila** en el PDF, sin leyenda propia
  (la general está en el gráfico del canesú) y con "Va en las vueltas a-b del
  canesú" bajo cada uno. *Alternativa descartada:* una leyenda por gráfico
  (repetía media página, como en el PDF viejo).
- **Esquema**: las franjas de guarda del canesú llevan la etiqueta G1, G2...
  (el número del gráfico) al costado.
- **Textos**: dirección top-down explicada (la prenda crece hacia abajo
  mientras el gráfico se lee hacia arriba); vocabulario de tejedora definido
  una vez (jacquard/Fair Isle, rapport, flotes); "Dos agujas, en redondo" ->
  "Aguja circular, en redondo".
- **Puños con encabezado propio** ("Puño izquierdo"/"Puño derecho") en yoke,
  raglán, manga encajada y piezas planas: la guía humana (IA) ya no repite la
  nota de un puño en el otro, que era el origen del "Estás tejiendo el puño
  derecho" en el puño izquierdo.
- **Advertencias del patrón arriba** (después de la ficha técnica), no en
  Notas al final.
- **Coherencia de medidas explicitada**: nota bajo la tabla de talles — B y C
  se miden desde el cuello e incluyen el canesú; los "Control" miden solo lo
  que se teje en esa sección (desde la axila). Los números no cambian.
- Tests: división exacta por guarda en los 7 talles, overview consistente
  (rapport x repeticiones = puntos, rangos de guarda), SVG con numeración y
  llaves, texto con tabla/cuenta/vocabulario, proyección multitalle con
  jacquard.

Fuera de alcance (MEJORAS §7): reemplazar las guardas aisladas por un motivo
continuo más parecido a la foto (decisión de diseño: requiere confirmación de
Leo). El test `test_every_home_piece_simulates` (funda de botella, super
bulky) estaba en rojo **antes** de este cambio; se verificó con `git stash`
y queda como está.

## D042 — Correcciones de render del gráfico completo (devolución 21-11-2026, MEJORAS §4)

Leo revisó el gráfico unificado con un zoom y encontró tres defectos
(`image-024b7d51.jpg`): el corchete del rapport y su etiqueta pisaban las
celdas, los números de columna se superponían con esa etiqueta, y las vueltas
lisas se dibujaban una por vuelta (el gráfico era mayormente espacio muerto).

Causa raíz: la zona de anotación de cada guarda se reservaba en el lugar
equivocado (arriba del bloque) y el corchete se dibujaba hacia abajo, sobre
las filas ya dibujadas. Se reescribió el layout de `render/yoke_chart.py`
por segmentos:

- **`yoke_segments`**: particiona las vueltas en segmentos de abajo hacia
  arriba — tramos de vueltas lisas, vueltas de aumento y guardas. Es la
  unidad de dibujo y de test.
- **Vueltas lisas comprimidas**: cada tramo consecutivo es una sola franja
  etiquetada ("vueltas 19 a 26: 8 vueltas lisas"; "vuelta 13: 1 vuelta
  lisa" si es una sola), con el rango también en los números del costado
  (primera abajo, última arriba). El gráfico queda mayormente motivo, como
  las referencias de Marcela.
- **Vuelta de aumentos**: fila única rotulada ("vuelta de aumentos", con el
  triángulo), no una celda más.
- **Zona de anotación debajo de las celdas, reservada en la altura del
  segmento**: primero los números de columna pegados a la cuadrícula, luego
  el corchete rojo del rapport con su etiqueta en un nivel inferior. Nada
  se dibuja sobre las celdas.
- **Etiquetas de guarda atadas a su guarda**: la columna de etiquetas se
  pegó al borde izquierdo de la cuadrícula y cada guarda angosta (cuyo
  sector arranca más a la derecha) recibe una línea guía con punto final
  hasta el borde de sus celdas; además ahora indica "vueltas a a b". En el
  intento anterior flotaban a mitad de página, lejos de su guarda.
- Celdas más grandes (18 px) y lienzo más angosto (760): imprime más grande
  en la página.

Verificación (MEJORAS §4.3): PDF renderizado a imagen y revisado a zoom
alto con visión — corchete y etiqueta en blanco, sin tocar celdas; números
de columna en su línea; franjas comprimidas con rango y cantidad correctos;
guías terminando en las celdas; sin textos cortados ni superpuestos. Tests:
los segmentos particionan las vueltas sin huecos y cada tipo de segmento
aparece en el SVG con su numeración/rango.

## D043 — Render único HTML → PDF con WeasyPrint (2026-12-01)

Contexto: pivote a agente conversacional (`PLAN-AGENTE.md`). La vista previa
y el PDF tienen que ser lo mismo.

Decisión: el documento se arma como HTML+CSS; la vista previa lo muestra y el
PDF es ese HTML impreso con **WeasyPrint** (ya permitido por el stack).
Alternativa descartada: Chromium headless (más pesado; queda como plan B).
ReportLab queda como camino legacy hasta probar paridad.

Spike H0 (raglán de canesú con fair isle, talle M, 10 páginas): WeasyPrint
0,32 s vs ReportLab 0,26 s. Los SVG existentes (gráfico completo del canesú,
esquema) se incrustan inline sin svglib y salen nítidos: texto, corchetes,
franjas comprimidas y leyenda correctos al revisarlos como imagen.

Requisitos: en macOS `brew install pango` (`render_pdf` agrega
`/opt/homebrew/lib` a la busqueda dentro del proceso: `uv` descarta `DYLD_*`
del entorno de sus hijos, asi que exportarla no sirve); en Docker
`libpango-1.0-0` y `libpangoft2-1.0-0` (agregados al Dockerfile, sin probar
el build aquí).

## D044 — Receta de presentación (H1 del agente) (2026-12-01)

El agente edita una `Receta` cerrada (`engine/recipe.py`), no un documento nuevo
por componentes. Se aplica sobre el `PatternDocument` existente: los bloques se
agrupan por encabezado (`Block.label` lleva la clave i18n, campo antes sin uso en
`DOC_HEADING`) y se reordenan u ocultan. El contenido numérico sale siempre de
`build_document`; con la receta por defecto el documento es idéntico (test de
paridad). Reglas: no se ocultan materiales, muestra, instrucciones ni
abreviaturas; el acento exige contraste WCAG AA (4,5) sobre blanco; el título no
admite dígitos. `PatternDocument.schematic_letters` permite elegir esquema con
letras o con valores.

También: `render/html.py` genera el HTML único de vista previa y PDF (D043);
`_highlight` de `render/pdf.py` acepta el formato de marcado para reutilizarse.
Corrección menor: la guarda de jacquard sin leyenda tenía el rótulo de la llave
pisado por la nota de lectura (`render/colorwork.py`, alto del SVG +18).

## D045 — Proyectos con versiones y acciones cerradas (H2 del agente) (2026-12-01)

`engine/proyecto.py` define `Estado(spec, params, receta)` y nueve acciones con
esquema cerrado (`extra="forbid"`, unión discriminada). `aplicar` las ejecuta
todas o ninguna: regenera el patrón (cada talle por el simulador) y valida la
receta contra el documento resultante; si algo falla se rechaza el turno entero.
Los patrones no se guardan: se regeneran desde `(spec, params)` (caché LRU en
proceso). Persistencia SQLite: `proyectos` + `versiones` (50 por proyecto,
historial lineal). Alternativa descartada: guardar el IR del patrón (ocupa más y
puede quedar desfasado del motor). Idiomas: se regenera el patrón con
`params.idioma` pedido, como ya hacía `_in_language`.

## D046 — Agente de un solo JSON por turno (H3 del agente) (2026-12-01)

Cambia D-J del plan: en vez de tool calling nativo (loop de varias llamadas),
cada turno es una llamada que devuelve `{mensaje, acciones, pedidos}`, validada
con Pydantic y aplicada como transaccion (`engine/proyecto.aplicar`). Motivos:
un modelo barato es mas fiable con una salida estructurada unica y reparacion
acotada (2) que con un loop de herramientas; el estado cabe en el prompt; menos
codigo. Invariante de numeros: parches solo con numeros escritos por la persona;
el mensaje no inventa numeros (`ai/agent._check_numbers`). Pedidos imposibles o
reportes de error de contenido se registran en `pedidos` y el agente lo dice
(no finge arreglar). Sin IA: interprete basico (`ai/agent_basic.py`).
Evaluacion real (deepseek-v4.1-flash-fast via Refuseless): 15/15 casos de
`evals/agente/casos.yaml`, todos al primer intento.

## D047 — Prosa reescrita por IA, validada por cifras (H4 del agente) (2026-12-01)

Los tonos `desarrollado` y `principiante` y las explicaciones "mas simples" se
logran reescribiendo pasajes con IA (`ai/prose.py`), no por sustitucion
determinista del glosario (daba frases torpes y dependia del idioma; descartado).
Invariante: un pasaje reescrito solo se acepta si `engine.prosa.mismas_cifras`
(mismas cifras, mismo orden; los digitos del glosario como `m1l` o `2pjd` no
cuentan). Se verifica al aceptar (accion `aplicar_prosa`, tambien desde la API) y
otra vez al mostrar. Un pasaje que falla conserva su texto original (degradacion
por pasaje, no todo-o-nada); una pasada y un reintento solo con los fallidos;
10 pasajes por llamada. Clave de cada reescritura = hash del texto original: si
cambian talle, hilo o idioma la clave no coincide y vuelve el texto determinista
(nunca prosa con cifras viejas). Prosa guardada por idioma en `Receta.prosa`.
`reescribir_texto` (pedido del modelo) se resuelve en `ai/agent.py` a
`aplicar_prosa` con los textos ya validados, antes de aplicar: la version guarda
una accion reproducible y el undo es exacto. Limite conocido: las descargas con
otros talles usan el texto estandar. Evaluacion real: 19/19 casos.

## D048 — Cierre del taller (H5/H6)

- **Decisión:** `/` es el taller (`web/app/page.tsx`); el wizard y su i18n de 3000 líneas se
  quitan de `main` y se conservan en la rama `version-vieja-wizard`. La vista previa es un iframe
  con `src` al API (`frame-ancestors` desde `CORS_ORIGINS`; `X-Frame-Options` solo se omite ahí).
  Textos del taller solo en español. Temas nuevos `calido` y `editorial` (acentos con contraste ≥ 4,5).
  `GET /pedidos` existe solo con `ADMIN_TOKEN` (el backlog puede tener pedidos de personas).
- **Alternativas:** `srcdoc` (obliga a bajar el HTML y a permitir scripts/estilos inline en la web);
  borrar también ReportLab y `/pattern*` (arrastra decenas de tests y no aporta al taller);
  `/pedidos` abierto (expone texto de usuarias).
- **Motivo:** mínimo cambio que deja un solo camino de producto sin perder el anterior.

## D049 — Talles por defecto y persistencia (Leo, 2026-12-01)

- **Decisión:** el PDF sale con todos los talles por defecto (la usuaria elige en *Descargar*).
  No se hacen cuentas ni proyectos entre dispositivos por ahora; la persistencia migrará a
  PostgreSQL en el futuro, mientras tanto SQLite detrás de `ProjectStore`.
- **Motivo:** decisión del dueño; no requiere cambios de código hoy.

## D050 — Fotos del proyecto y portada editable

- **Decisión:** las fotos subidas se copian al proyecto (tabla `fotos`, sin EXIF, ids `foto-N`);
  la portada es parte de la receta (`Receta.portada`, esquema cerrado) y se edita con la acción
  `cambiar_portada`. Por defecto la portada muestra las fotos y el esquema solo si no hay ninguna.
  El desenfoque y el velo se aplican con Pillow, no con CSS (WeasyPrint no soporta `filter` de
  forma fiable). Las fuentes del título son una lista cerrada de pilas del sistema.
- **Alternativas:** referenciar `image_ids` temporales (vencen y llevan EXIF); CSS `filter: blur`;
  permitir subir fuentes o URLs de imágenes (superficie de ataque y copyright).
- **Motivo:** el agente solo puede combinar lo que la persona subió; mantiene "la IA no dibuja"
  y hace el PDF idéntico a la vista previa.

## D051 — Motor de patrones de corte: geometria, pollera, pantalon y remera (2026-12-06)

**Contexto.** Style Studio amplia el alcance de patronaje (tejido) a
patrones para todo tipo de tejidos. Leo pidio arrancar por el motor de
patrones de corte (remera, pollera, pantalon) y dejar afuera el 3D (el
visor), que otro agente itera en paralelo.

**Decision.** Nuevo paquete `engine/corte/` separado del motor de tejido,
con el mismo principio rector (la IA interpreta; el codigo calcula) y la
misma idea de verificacion obligatoria antes de entregar:

- `geometry.py`: puntos, rectas y Beziers cubicas, contornos encadenados,
  largo de curva por subdivision, interseccion circulo-linea y offset de
  margen. Las operaciones del trazado a regla se vuelven calculos exactos.
- `patron.py`: modelo de patron de corte: piezas cerradas con pinzas,
  piques e hilo de tela; pares de costuras a coser con embebido declarado;
  medidas objetivo con tolerancia.
- `medidas.py`: medidas del cuerpo derivadas de `BODY_SIZES` con las
  formulas de estimacion de gedwoods/Aldrich (citadas en docs/fuentes.md);
  todo campo editable por medida real.
- `pollera.py`, `pantalon.py`: trazados de la fuente, paso a paso.
- `remera.py`: bloque de punto sin pinzas derivado del corpino base;
  decisiones propias marcadas ASUNCION; la copa de manga se calcula por
  biseccion para igualar la suma de sisas.
- `verificar.py`: piezas cerradas con area positiva, costuras que se cosen
  entre si dentro de 0,5 cm (o del embebido declarado) y medidas objetivo
  dentro de tolerancia, descontando pinzas.
- `svg.py`: dibujo de piezas con pinzas, piques, hilo de tela y etiquetas
  es/en.

**Alternativas consideradas.** (a) Usar GarmentCode como motor: queda para
el frente 3D; para el patron 2D imprimible las formulas de trazado
clasicas son directas, auditables y sin dependencias. (b) Parametrizar por
medidas de GarmentCodeData: postergado hasta integrar percepcion.

**Limitaciones declaradas.** Curvas "a regla francesa" aproximadas con
Bezier por puntos de paso (sin tangentes garantizadas en el tiro);
cintura-suelo y cintura-cadera con valores de trabajo editables; remera
con varias ASUNCIONES propias; sin margenes de costura en el SVG (el
offset existe pero no se dibuja todavia); sin integracion con la API ni
con la web.

## D052 - Margenes por tipo de borde y PDF imprimible stdlib (2026-12-06)

**Decision.** (a) Los margenes se calculan por tipo de borde etiquetado
en cada pieza (`Piece.edges`) y no como offset uniforme: 1,5 cm costuras,
1 cm curvas reforzadas (sisa/cuello/copa/rib), 3 cm dobladillos, 0 en el
borde al hilo, siguiendo la regla practica de BurdaStyle (fuentes.md).
El valor `margen_costura` de D051 queda en 1,5 (antes 1,0 sin fuente).
(b) El contorno de corte se calcula por interseccion de las rectas
offset de cada borde (exacto en rectos, polilinea de 16 subdivisiones en
curvas), con miter limitado a 4x en vertices convexos y SIN limite en
concavos (punta de pinza: el margen cierra en pico por debajo de la
punta, como en papel). (c) El PDF se genera con un writer propio stdlib
(PDF 1.4, Helvetica base 14, streams sin comprimir, sin fechas ni IDs
aleatorios): salida determinista y cero dependencias nuevas en `engine/`.
(d) Armado A4 estilo Jalie: tiles de 19 x 27,7 cm, recortar margen
superior e izquierdo y solapar; cuadrado de control de 5 cm en la
primera pagina. (e) Empaquetado shelf con giro de bandas largas y
eleccion de columnas por minimo de paginas.

**Alternativas consideradas.** ReportLab/WeasyPrint: quedan como opcion
de render si el PDF crece (capas por talle, A0), pero sumar dependencia
de sistema para texto + vectores simples no se justificaba. Offset
uniforme con `offset_closed`: incorrecto en esquinas de margenes
distintos (costado 1,5 vs dobladillo 3 quedaba con escalon).

**Limitaciones.** Empaquetado mejorable (paginas con poco contenido);
sin capas por talle ni salida A0.

## D053 — Chat de diseno de moldes con herramienta de criterios (6-dic-2026)
Decision: el diseno de moldes se pide por chat; el interprete (reglas hoy,
modelo despues) produce un `Brief` de vocabulario cerrado y la herramienta
`disenar` aplica tablas de criterios verificadas (largos, holguras, mangas).
Razon: Leo prefiere un chatbot a un formulario y que la herramienta garantice
calidad; pedidos que no existen se contestan con alternativa en vez de fallar.
Alternativas descartadas: un LLM que escribe parametros libres (rompe "la IA
interpreta; el codigo calcula"); formulario con mas campos (no escala a pedidos
nuevos). Ver docs/DISENO-CHAT-CORTE.md.

## D054 — Variantes (vuelo, pierna) e instrucciones de armado (6-dic-2026)
Decision: el `Brief` suma `vuelo` (pollera: recta 0 / leve 6 / marcado 14 /
campana 22 cm por costado) y `pierna` (pantalon: pitillo -3 / recto 0 / ancho +8
cm sobre la boca de la formula). Rango probado en los 7 talles; el pitillo
angosto sube al minimo viable por talle y avisa. Cada molde sale con pasos de
armado, materiales y metraje estimado, generados por codigo (`armado.py`) y una
hoja final en el PDF. Razon: pedidos de Leo (mas prendas/variantes y como
armarlas) a costo cero. Limite: la "campana" es un trapecio fuerte, no un circulo.

## D055 — Interprete del chat con SubQ Savant y reglas de respaldo (6-dic-2026)
Decision: si hay `SUBQ_API_KEY`, un modelo (subq-savant-1.4, API compatible con
OpenAI) traduce el mensaje a un `Brief`; si no hay clave o falla (red, 25 s de
timeout, JSON o vocabulario invalido) se usan las reglas. El modelo solo
produce vocabulario cerrado: los numeros se aceptan si la persona los escribio
en el mensaje, y los avisos de lo no soportado siguen saliendo de las reglas.
Razon: Leo pidio SubQ (22:43) para entender frases libres; "la IA interpreta, el
codigo calcula". La clave vive en variables de entorno de Vercel, no en el repo.
Costo: ASUNCION de US$0,10/M tokens de entrada y US$0,50/M de salida (precios
publicados); ver PROGRESS.md.

## D056 — Geometria de la remera y presentacion (6-dic-2026)
Revision visual del molde de remera con Leo: escote en curva redonda (sale horizontal del
doblez, llega a 90 grados al hombro), copa de manga en S, mas alta (0,58 x sisa) y mas
profunda en la delantera; rotulos de piezas angostas debajo del contorno; encabezado del PDF en
columna izquierda sin pisar el cuadrado de control; rotulos centrados; las pinzas no suman picos
al contorno de corte (se cosen antes de cortar). Remera: 14 a 12 hojas en talle M.

## D057 — Controles geometricos objetivos en el verificador (6-dic-2026)
`engine/corte/controles.py`, corre dentro de `verificar` (la API no entrega un molde que falle):
contorno de costura y de corte sin cruces; costura dentro del corte; pinzas, flecha de hilo
dentro de la pieza; piezas sin pisarse en la hoja y rotulos chicos sin pisar a otra pieza;
en la remera, proporciones estandar (escote, hombro, angulo escote-hombro, profundidad y
curvatura de sisa, copa/sisa, simetria espalda-delantera). Encontro tres fallas reales:
lazo en la esquina escote-hombro del corte (ahora `_quitar_lazos`), flecha de hilo de la
delantera sobre el escote, y manga corta menor que su copa (ahora se sube al minimo y se avisa).
`diseno` usa `geometria=False` en su busqueda para no pagar el costo en cada iteracion.

## D058 — Extremos de holgura/boca se ajustan y avisan (7-dic-2026)
`armar_corte` ya no da 422 en pollera/pantalon si la holgura de cadera o la boca extrema no
cierran: las acerca de a 1 cm al valor neutro hasta el maximo viable y agrega un aviso.
La remera sigue fallando con mensaje (sus extremos ya se corrigen en el motor).

## D059 — Pollera de volados (7-dic-2026)
`engine/corte/volados.py`: 2 a 4 niveles rectangulares fruncidos 1,5 veces entre si, primero del
ancho de la cadera, mas cinturilla. Piezas: `volado_1`..`volado_4`, `cinturilla` (nombres estables).
Se pide con `volados` (API) o "pollera con volados / de 4 volados" (chat). Control de fruncido
1,3 a 2,0 entre niveles y 1,0 a 2,0 en cintura. Vestido con volados sigue sin existir.

## D060 — Molde sobre un cuerpo medido y pollera de cintura definida (17-dic-2026)

**Contexto.** Leo eligio la variante C del catalogo de cuerpos: la forma `f_bal` pasa a
168,4 cm de alto / 87,5 de pecho / 61,2 de cintura / 93,2 de cadera. Las prendas de muestra
del carril 3D estan hechas sobre el maniqui procedural Basic Form (169,87 / 90,16 / 71,53 /
96,90), asi que hay que rehacer el molde de remera y pollera.

**Decision (a): `MedidasCuerpo.con_medidas`.** Las medidas de arriba (cuello, hombro,
espalda, sisa, nuca a cintura) salen por formula del contorno de busto y el tiro de la
cintura (ver docs/fuentes.md). Con `.con(**medidas)` quedaban las del talle: una persona con
busto 87,5 recibia el escote y el hombro del talle M (busto 94). `con_medidas` las re-deriva
del busto y la cintura reales; una medida que la persona escribio siempre gana. Lo usan la
API (`_armar_exacto`) y `diseno` (viabilidad de pantalon).

**Decision (b): el regimen de cadera-cintura grande de la pollera.** Con 93,2 - 61,2 = 32 cm
la pollera entra en el regimen que la fuente define para mas de 30 cm: pinzas de 2,5 cm y
bordes de cintura de 5,25 / 2,75 cm (pasos 7, 10, 12, 15 y 18). El motor sumaba +1,0 y +0,5
encima del ensanche de las pinzas, o sea contaba dos veces el mismo ensanche: la cintura
salia 65,76 contra un objetivo de 62,20 (tolerancia 0,75) y el molde no cerraba. Ningun talle
de la tabla llega a 30 cm de diferencia (24 a 26), asi que la rama nunca se habia ejercitado.
Ahora el borde de cintura es cintura/4 + las pinzas + la parte de holgura, como en la fuente.
Efecto lateral: una pollera con cadera 130 y cintura 76 (54 cm de diferencia) ahora cierra en
vez de dar 422; el test de medidas incoherentes usa cadera 150, que sigue sin cerrar.

**Alternativas descartadas.** (i) Dejar la cintura mas larga y subir la tolerancia:
contradice el objetivo de la prenda y la fuente. (ii) Llevar la diferencia a la costura
lateral: la fuente no lo pide y cambiaria el trazado del costado.

**Molde nuevo sobre f_bal (talle M, holguras del motor: remera 8 cm de busto, pollera 3 de
cadera y 1 de cintura).** Contra el molde de muestra (Basic Form, camino viejo):

| medida | muestra | f_bal | delta |
| --- | --- | --- | --- |
| remera: busto de la prenda | 98,16 | 95,50 | -2,66 |
| remera: media espalda / delantera | 24,54 | 23,88 | -0,66 |
| remera: contorno de cuello | 38,50 | 36,88 | -1,63 |
| remera: escote (borde) | 22,23 | 21,43 | -0,80 |
| remera: rib (pieza de cuello) | 18,90 | 18,21 | -0,69 |
| remera: sisa espalda / delantera | 21,06 / 21,51 | 20,58 / 21,03 | -0,48 |
| remera: copa de manga | 42,57 | 41,61 | -0,96 |
| remera: biceps / ancho de manga | 15,43 / 30,86 | 15,17 / 30,34 | -0,26 / -0,53 |
| remera: largo / largo de manga | 62,00 / 20,00 | 62,00 / 20,00 | 0 |
| pollera: cintura de la prenda | 72,53 | 62,20 | -10,33 |
| pollera: cinturilla (tira) | 75,53 | 65,20 | -10,33 |
| pollera: cadera de la prenda | 99,90 | 96,20 | -3,70 |
| pollera: ancho trasera / delantera | 25,73 / 24,23 | 24,80 / 23,30 | -0,93 |
| pollera: ancho de pinza / largo | 2,00 / 13,92 | 2,50 / 13,90 | +0,50 / -0,02 |
| pollera: largo | 61,25 | 61,25 | 0 |

**Banda de +-1 cm.** La pollera no entra: la cintura se corre 10,33 cm (14 %) y la cadera
3,70. La remera entra en las piezas (el mayor cambio de ancho es la copa, 0,96 cm) pero no en
los contornos: busto -2,66 y cuello -1,63. Consecuencia: las prendas de muestra hay que
rehacerlas y la calibracion del carril 3D (p99, lazos, correcciones) no se traslada sola.
Si se dejaran las muestras viejas sobre el cuerpo nuevo, la remera tendria 2,66 cm de holgura
de mas en el busto y la pollera 10,33 cm de mas en la cintura (se cae).

**Lo que el motor todavia no puede hacer.** El alto no entra en ninguna formula: las
verticales son ASUNCION fija (cintura-cadera 20 cm, cintura-suelo 104 cm) y el largo del
pantalon no se escala con la altura. Para remera y pollera no cambia nada (los largos son
parametros de la prenda); para el pantalon, con 168,4 cm de alto, cintura-suelo estimada
seria 103,1 cm y hoy se usa 104.

**Script de reproduccion.** `scripts/molde_cuerpo.py` arma el cuerpo, traza la prenda, la
verifica e imprime las medidas de cada pieza; con `--json` devuelve los contornos exactos
(segmentos y pinzas en cm) para que otro programa use el molde.

## D061 — Mapa de costuras completo y en datos (18-dic-2026)

**Contexto.** El carril de simulacion arma la prenda nueva a partir del molde y necesita
saber, tramo por tramo, que borde de que pieza se cose con cual. Sus tres primeros intentos
salian mal por eso: dibujaba una espalda y una delantera sueltas (las piezas son medias
piezas cortadas al doblez, o sea cada una da el panel entero) y le faltaban costuras.

**Decision.** El mapa ya vive en el motor: `Piece.edges` nombra cada tramo del contorno y
`CortePattern.seams` declara que tramo se cose con cual, con el embebido permitido. Faltaban
tres uniones de la remera, que se agregaron a `draft_remera` y ahora verifica el verificador:
`manga_tubo` (los dos bordes bajo la copa, 8,10 cm cada uno: cierra el tubo de la manga),
`cuello_anillo` (los dos extremos cortos del rib, 3,50 cm) y `cuello_escote` (el rib contra el
escote, con ease negativo de 0,15 x escote: el rib mide el 85 % y se estira al coser).
La copa se declara entera contra la sisa completa; por largo, el tramo 0 de la copa (21,04 cm)
corresponde a la sisa delantera (21,03) y el tramo 1 (20,57) a la de espalda (20,58).

Las uniones que no son costura entre dos tramos distintos (centros de la pollera contra su
espejo, cinturilla contra la cintura con los 3 cm de extension del cierre, dobladillos
doblados, borde al doblez de la remera) no se declaran como `SeamPair` porque el verificador
no tendria nada que medir; se listan en `scripts/mapa_costuras.py`.

**Alternativas descartadas.** Declarar los centros como `SeamPair` de un tramo consigo mismo:
compara un largo con si mismo y siempre pasa, ruido en el verificador.

**Herramienta.** `scripts/mapa_costuras.py remera|pollera --busto .. --cintura .. --cadera ..`
imprime piezas, tramos con nombre y largo, costuras con sus dos lados, uniones no verificadas
y el orden de armado; con `--json` lo devuelve como dato para otro programa.

## D062 — Vestido: cuerpo de remera y falda recta unidos en la cintura (18-dic-2026)

**Decision.** Nueva familia `vestido` (`engine/corte/vestido.py`). El cuerpo reusa el bloque
de la remera (escote, hombro, sisa y copa salen de `remera.py`) y la falda es la pollera recta
tal cual (`draft_pollera`, con las piezas renombradas). Lo propio del vestido es la cintura:
el cuerpo baja del sobaco a la cintura y su borde de cintura es el **espejo** del de la falda,
con las mismas pinzas, asi la costura de cintura cierra exacto y la pinza queda continua (sube
en el cuerpo, baja en la falda).

**Nombres de pieza (estables, para el carril 3D):** `cuerpo_espalda`, `cuerpo_delantera`,
`falda_trasera`, `falda_delantera`, `manga`, `cuello`.

**Costuras (8):** hombro, costado_cuerpo, cintura, costado_falda, copa_sisa, manga_tubo,
cuello_anillo, cuello_escote. La costura de cintura compara solo los tramos entre pinzas
(las pinzas son la misma de los dos lados, no se comparan contra si mismas).

**ASUNCIONES (docs/fuentes.md):** la cintura queda a `nuca_a_cintura` del hombro (la misma
estimacion del bloque de corpiño que usa el pantalon para el tiro); las pinzas de cintura del
cuerpo tienen el mismo ancho y largo que las de la falda; el costado del cuerpo va del sobaco
a la cintura con desvio 0,5 cm; largos de vestido de la cintura al bajo (35 / 45 / 55 / 65 / 80
para mini, corto, rodilla, midi y maxi); holguras 8 de busto, 1 de cintura, 3 de cadera.
El costado delantero del cuerpo queda hasta ~0,65 cm mas largo que el trasero (el trasero
lleva dos pinzas y el delantero una): se declara como embebido del par `costado_cuerpo` y se
embebe al coser. Por eso ese par no discrimina errores de largo; los objetivos de cintura y
los controles geometricos son los que verifican.

**Alternativas descartadas.** (i) Un solo cuerpo con falda de una pieza (sin costura de
cintura): mas simple, pero el carril 3D necesita la costura para colocar la prenda y no es el
vestido que se pidio. (ii) Falda fruncida contra un cuerpo recto: no necesita pinzas pero
cambia la silueta y el fruncido tapa la cintura.

## D063 — La altura entra en las formulas verticales (18-dic-2026)

**Contexto.** Las verticales del cuerpo eran supuestos fijos: cintura-cadera 20 cm y
cintura-suelo 104 cm para todos los talles, y nuca-cintura salia del busto. Eso bloquea el
pantalon con cuerpos de otra altura (el largo de cintura al piso es justo lo que cambia).

**Decision.** `MedidasCuerpo` tiene un campo opcional `alto` (cm). Si viene, las tres
verticales estimadas se escalan por `alto / ALTO_REFERENCIA` y el tiro no se toca (sale de la
cintura por la formula de la fuente). Una medida que la persona escribio siempre gana sobre el
escalado.

**El ancla no es un numero nuevo.** `ALTO_REFERENCIA = 168` sale de las cuentas que el motor ya
hacia: 41 de nuca a cintura + 104 de cintura al piso + 23 de cabeza y cuello dan 168. O sea
que el motor ya estaba calibrado para 1,68 m y ahora se puede correr de ahi. Con 1,80 m:
nuca-cintura 44,6, cintura-cadera 21,4 y cintura-suelo 111,4.

**Como llega.** La API ya acepta cualquier campo de `MedidasCuerpo` en `medidas`, asi que
`{"alto": 175}` funciona sin tocar el endpoint; el chat lo entiende por reglas ("mido 1,70",
"170 cm de alto", "alto 175") y por el modelo (se agrego `alto` a la lista de medidas que
puede extraer).

**Alternativas descartadas.** (i) Poner una altura por talle en `BODY_SIZES`: la tabla de la
Craft Yarn Council que usa el motor no publica alturas, seria inventarlas. (ii) Escalar tambien
el tiro: el tiro tiene formula propia de la fuente (0,175 x cintura + 15,4) y escalarlo la
rompe.

**Efecto.** Pollera: la linea de cadera se corre con la altura. Vestido: la cintura (que esta a
nuca-cintura) se corre con la altura. Pantalon: el largo de cintura al piso ahora puede
acompañar el cuerpo (con f_bal, 168,4 cm, da 104,2 en vez de 104 clavado). Remera: sin cambios,
sus verticales son largos de prenda.

## D064 — Vestido con vuelo y manga larga propia (18-dic-2026)

**Decision.** El vestido toma dos parametros que antes no tenia:

- **Vuelo:** se pasa tal cual a `draft_pollera` (el mismo parametro de la pollera: cm que se abre
  el bajo por costado de cada pieza). `vuelo=0` es la falda recta de antes; 6 / 14 / 22 son los
  tres niveles que ya usa el diseno (leve, marcado, campana). La costura de cintura no cambia.
- **Manga larga:** con `largo_manga` de 40 cm o mas (hombro a puno), la manga se traza larga:
  los lados bajan del biceps angostando hasta el puno en vez de seguir rectos. El puno por
  defecto es la muneca + 2 cm (ASUNCION: holgura de punto para que pase la mano), o lo que se
  pase en `boca_manga`. La manga corta no cambia: sigue con el puno clasico (biceps - 4 cm).

Para eso `_draft_sleeve` acepta `boca` (ancho total del puno). La copa se sigue resolviendo
por biseccion contra la sisa, asi que la manga larga entra en la misma sisa que la corta.

**Por que el vestido y no la remera.** La remera conserva su manga tubular: es una camiseta de
punto y el tubo recto es lo correcto ahi. El vestido con manga larga tubular se veia como una
remera pegada a una falda; la manga propia es lo que cambia la silueta.

**Verificado.** Siete talles x dos cuerpos (tabla y f_bal), con vuelo, con manga larga y con
los dos juntos. El vuelo se comprueba por medida (el bajo de cada pieza de falda se abre
exactamente el valor pedido) y la manga por dos cosas: el alto de la pieza es el largo pedido y
el puno es la muneca + 2.

## D065 — Curva de codo en la manga larga (19-dic-2026)

**Decision.** La manga larga del vestido no baja recta del biceps al puno: los dos lados pasan
por un punto corrido `CODO_CM` (1,5 cm) hacia adelante en la linea del codo, que cae a 0,45 del
tramo sobaco-puno (unos 33 cm del hombro en un brazo de 58). El corrimiento va en los dos lados
con el mismo sentido, asi el tubo sigue cerrando: los largos de los dos lados se mantienen
iguales y la costura `manga_tubo` sigue verificando.

**Que da y que no.** Da holgura en el codo, que es lo que le faltaba a una manga larga recta.
No es el bloque de manga con codo doblado de la sastreria: ese pide una pinza de codo y dos
tramos con angulo, y no lo hice. La manga corta queda igual (codo 0).

**Verificado.** Siete talles x dos cuerpos con manga larga y con manga larga + vuelo; el test
comprueba el alto de la pieza, el puno y que la costura del tubo siga cerrando.

## D066 — Medidas para marcar en la tela sin imprimir (19-dic-2026)

**Contexto.** Un molde son 20 a 60 hojas A4 para recortar y pegar, y las piezas rectangulares
(los volados, la cinturilla, la tira de cuello) no necesitan papel: se marcan con regla y
escuadra sobre la tela con dos medidas.

**Decision.** `engine/corte/marcado.py` reconoce las piezas cuyo contorno de corte es
exactamente el rectangulo de su caja (cuatro esquinas y ningun vertice adentro: si hay un pico,
una pinza o una curva, no es marcable) y devuelve, por pieza, la medida de corte (ya con los
margenes por borde de `margenes.py`) y la de costura, mas cuantas veces se corta. No hay numeros
nuevos: todo sale del contorno y de los margenes.

Se muestra en tres lugares: la hoja de instrucciones del PDF ("Para marcar en la tela (sin
imprimir)"), el resumen de la API (`marcables`, con las dos medidas y el corte) y el chat, que
lo dice en una linea cuando el molde tiene piezas asi.

**Que queda afuera.** Solo rectangulos. Un trapecio recto (por ejemplo una falda evase sin
curvas) tambien se podria marcar con tres medidas, pero ninguna pieza del motor es un trapecio
puro hoy, asi que no lo implemente.

**Efecto medido (talle M).** Pollera de tres volados: los tres volados (55 x 22,1 / 81 x 25 /
120 x 29,4 cm, dos cada uno) y la cinturilla (84 x 11) se marcan sin imprimir. Remera y vestido:
la tira de cuello (20,9 x 5,5). Pollera recta y pantalon: la cinturilla.

## D067 — Pinza de codo en la manga larga (19-dic-2026)

**Contexto.** La manga larga del vestido tenia curva de codo (D065) pero no la pinza que pide el
bloque de manga larga: sin ella el codo no tiene por donde doblar y la manga tira del lado de la
espalda al flexionar. Leo pidio el bloque "con codo doblado y pinza".

**Decision.** `_draft_sleeve(..., pinza_codo=PINZA_CODO_ANCHO, largo_pinza=PINZA_CODO_LARGO)`
abre una pinza de 2,5 cm de boca y 8 cm de largo sobre el lado de la espalda, centrada en la
linea del codo que ya usa la curva (0,45 del tramo sobaco-puno). El lado se parte con de
Casteljau en las dos bocas: la curva original no se mueve, solo se intercala la pinza. La punta
cae sobre la perpendicular al tramo entre las bocas, hacia adentro de la manga.

**Como se representa.** La pinza es un hueco en V del contorno con las dos patas etiquetadas
`pinza` (el mismo mecanismo que las pinzas de cintura de pollera y vestido: el contorno de corte
pasa recto por encima de la boca). Se declara tambien como `Dart` de la pieza, asi el PDF la
dibuja y el mapa de costuras la publica con ancho y largo.

**Lo que cambio en el mapa de costuras.** Con la pinza el lado izquierdo de la manga pasa de un
tramo a cuatro, asi que los indices escritos a mano en las costuras ya no servian. `_draft_sleeve`
devuelve ahora un `MangaTrazo` con el indice de la copa, el lado derecho, la boca, los tramos del
lado izquierdo y las patas de la pinza; remera y vestido declaran sus costuras con esos indices.
Se agrega la costura `pinza_manga` (las dos patas, mismo largo) y `manga_tubo` declara como
embebido la boca de la pinza, porque la pinza se cierra antes de coser el tubo.

**Verificado.** Siete talles x dos cuerpos con manga larga: `verificar` en verde, la boca mide
2,5 cm, la punta cae a 8 cm y a la altura del codo, las dos patas miden lo mismo (8,1 cm de
curva) y la manga corta sigue sin pinza.

## D068 — Márgenes de costura configurables de punta a punta (19-dic-2026)

**Contexto.** El trazado ya distinguía tres márgenes (costura 1,5 cm, curvas 1 cm, dobladillo
3 cm, fuente BurdaStyle, ver docs/fuentes.md) y `ParametrosCorte` los tenía como campos, pero el
pedido solo dejaba cambiar dos: el de curvas quedaba siempre en 1 cm. Nadie podía pedir una
prenda con 2 cm en las costuras desde el chat ni desde la web.

**Decision.** Los tres márgenes son parte del pedido, con el mismo camino que las holguras:
`CorteRequest` (API) -> `Brief` (chat) -> `Diseno` -> `pedido_desde_diseno` -> `ParametrosCorte`.
Los límites son 0 a 5 cm para costuras y curvas y 0 a 10 cm para el dobladillo: por debajo de 0
no existe y por arriba de esos valores el molde deja de ser cosible a mano.

**Como se piden.** En la web, tres campos con el valor de la fuente como pista (vacío = el
valor de la fuente). En el chat, en castellano: "margen de costura de 2", "2,5 cm de margen de
costura", "dobladillo de 4 cm", "margen de curvas 1,2" o "margen 1,5" (sin apellido, se toma como
margen de costura). El intérprete mira solo las palabras de margen, así que "sisa 20" sigue
siendo una medida y no un margen; un valor fuera de rango se ignora en vez de romper el pedido.

**Que se ve.** El encabezado del PDF ya imprimía los tres márgenes usados y la hoja de armado usa
el de costura en el texto; la respuesta del chat agrega una línea "Márgenes: ..." cuando la
persona los cambió.

**Verificado.** El ancho de corte de la pollera crece exactamente el doble de la diferencia de
margen (1,5 -> 2,5 cm suma 3 cm de ancho en una pieza con dos costados); el margen de curva
alarga el contorno de corte de la espalda; el chat devuelve el pedido con los márgenes y la
respuesta los nombra; "remera con sisa 20" no toca ningún margen. Tests en
tests/test_corte_margenes.py.

## D069 — La declaración de costuras sale del trazado (19-dic-2026)

**Contexto.** Cada `draft_*` declaraba sus costuras adentro, con índices de segmento escritos a
mano (`("espalda", (3, 4))`). Eso funciona mientras nadie toque la pieza, pero se rompe en
silencio cuando una prenda suma un tramo: con la pinza de codo hubo que recalcular los índices de
la manga a mano. Además el carril nuevo del verificador necesita leer qué se cose con qué sin
depender del trazado.

**Decisión.** La declaración vive en `engine/corte/costuras/`, un módulo por prenda, y se escribe
con nombres: `Borde(pieza, borde)` toma todos los segmentos de ese borde, `Borde(pieza, borde,
ocurrencia)` toma una ocurrencia (o varias) cuando el borde se repite, y `Tramo(pieza, desde,
hasta)` queda como escape por índice para lo que no se puede nombrar. `resolver()` traduce la
declaración a `SeamPair` contra el patrón ya trazado; el verificador no cambia. El embebido puede
ser un número o una función del patrón, para los casos que salen de la geometría (costados, rib,
boca de la pinza).

**Qué gana cada prenda.** La cintura del vestido ya no escanea índices: declara los bordes
`cintura` de las cuatro piezas y las pinzas quedan afuera solas, porque están etiquetadas
`pinza`. La manga larga declara su `pinza_manga` como la primera ocurrencia del borde `pinza`
contra la segunda, y la costura aparece solo si esa manga tiene pinza. Los volados declaran una
costura por nivel y una por fruncido, según cuántos niveles se pidan.

**Verificado.** Las costuras resueltas son las mismas de antes en las cuatro prendas y en los
volados de 2, 3 y 4 niveles; todas las prendas siguen verificando. Tests en
tests/test_corte_declaracion_costuras.py.

## D070 — Tipo de pinza en la pollera, y por qué la ubicación todavía no (19-dic-2026)

**Contexto.** La pollera salía siempre con las pinzas de la fuente: dos atrás y una adelante. Leo
pidió poder elegir tipo y ubicación de pinza.

**Decisión (tipo).** `draft_pollera(pinzas=...)` acepta "cintura" (lo de siempre) o "ninguna".
Sin pinzas, la cintura de cada pieza es solo su cuarto más la holgura y la diferencia con la
cadera la toma la curva del costado: es la pollera que se resuelve con elástico o fruncido. En
ese caso la holgura de cadera se reparte por igual entre espalda y delantera; con pinzas va toda
atrás como dice la fuente. El motivo es concreto: sin pinzas, la asimetría de la fuente dejaba el
costado trasero 0,56 cm más largo que el delantero y la costura no cerraba (el verificador la
marcaba, y no hay que tapar eso con un embebido declarado).

**Por qué la ubicación no se ofrece todavía.** Está implementada y probada internamente
(`FRACCIONES_PINZAS`), pero correr las pinzas sobre el borde de cintura cambia el largo del borde
curvo: con las pinzas al centro la cintura mide 0,82 cm de más (la tolerancia es 0,75) porque la
curva se reparte en tramos más largos, y con las pinzas al costado la flecha del hilo cae dentro
de una pinza y el verificador la marca fuera de la pieza. Las dos cosas tienen arreglo, pero
piden compensar el largo del borde y mover el hilo; se hace cuando se abra esa opción, no antes.
Hoy la única ubicación aceptada es "repartidas" (la de la fuente) y cualquier otra tira un error
claro.

**Verificado.** Siete talles × dos cuerpos con y sin pinzas: todas las polleras verifican, la
cintura sigue cerrando contra el objetivo y la costura del costado cierra. El chat entiende "sin
pinzas" y "con pinzas", lo dice en la respuesta, y en una prenda que no elige tipo de pinza avisa
en vez de cambiar algo. Tests en tests/test_corte_prendas.py.

## D071 — Cuatro formas de escote, declaradas por borde (19-dic-2026)

- **Decision:** `escote` acepta `redondo` (la fuente), `en_v`, `cuadrado` y `barco`, con
  profundidad opcional en cm. La espalda solo cambia en el barco, y ahi cambia junto con el
  delantero para que la costura de hombro siga cerrando.
- **Alternativas:** (a) dejar solo el redondo hasta tener fuente para las otras formas; (b)
  ofrecer el escote como "mas profundo / menos profundo" sin forma; (c) relajar los rangos del
  verificador para que entren todas las formas.
- **Motivo:** (a) deja afuera un pedido muy comun y barato de resolver; (b) no dice lo que la
  persona quiere (un V y un cuadrado no son la misma prenda); (c) es exactamente lo que no se
  quiere: la vara se mueve del lado del molde, no del verificador. El verificador deduce la
  forma y ajusta los rangos que dependen de ella; el unico limite nuevo (medio ancho de barco
  con tope en 10,5 cm) es una decision de molde para que en 2XL y 3XL el escote no se escape
  del rango que el propio verificador considera razonable.
- **Consecuencia:** el contrato de costuras no cambio: el cuello se sigue declarando con
  `Borde(pieza, "cuello", ocurrencia)`, y el cuadrado, que tiene dos tramos, entra en la misma
  costura sin formato nuevo.

## D072 — Cobertura y forma: dos invariantes nuevas del verificador (19-dic-2026)

**Contexto.** El experimento del verificador abierto (rama `verificador-abierto`) midió el portón
antes de tocar nada: de 225 propuestas con una costura menos, el verificador aceptaba las 225; de
38 sustituciones de un borde por otro del mismo largo, aceptaba 28. O sea: no confirmaba el mapa,
solo medía largos. El mapa declarado tampoco dice qué bordes no se cosen, así que "falta una
costura" era indistinguible de "esa costura no existe".

**Decisión.**

1. **Cobertura.** Cada prenda declara sus bordes libres con el mismo vocabulario del contrato:
   `LIBRES = (Borde("espalda", "dobladillo"), ...)` en `engine/corte/costuras/<prenda>.py`, y
   `resolver_libres()` los traduce a rangos (reusa `_lado`/`_rangos`). `CortePattern.libres` lleva
   la lista resuelta. `verificar()` exige que cada segmento esté cosido una vez o declarado libre:
   `borde_sin_declarar` y `borde_dos_veces`.
2. **Forma.** Para costuras simples (un tramo de cada lado) y sin embebido declarado mayor a 0,5
   cm, los dos bordes tienen que parecerse (perfil de curvatura, coseno ≥ 0,50, comparado en valor
   absoluto y en las dos orientaciones porque las piezas espejadas invierten el signo) e ir en la
   misma dirección (|cos| de las cuerdas ≥ 0,50). Códigos: `costura_forma` y `costura_direccion`.
3. **Controles por prenda fuera del núcleo.** `metricas_remera`, `RANGOS_REMERA` y el control de
   fruncido de los volados se mudan a `engine/corte/prendas/`, un módulo por prenda con
   `aplica(patron)` y `controlar(patron, report)`; `controles.py` despacha por registro y no sabe
   qué prendas existen.

**Alcance del control de forma (no es un pendiente).** Con un lado compuesto (sisa de dos piezas,
cintura de cinco tramos, fruncido de dos) el control de forma no se aplica: la cuerda y el perfil
del conjunto no describen el borde, y aplicarlo rechazaría costuras buenas. Son 72 de las 225
costuras declaradas. Cubrirlas pide comparar tramo contra tramo.

**Verificado.** Los 54 moldes del catálogo (4 familias, todas las opciones, talles S/M/XL)
verifican con cobertura y forma prendidas; una pieza escalada 3 % se sigue detectando en los 54.
Las 225 propuestas con una costura menos pasan de 225 aceptadas a 0; las 38 sustituciones que
preservan cobertura y largo pasan de 28 a 0. Margen del umbral medido sobre las costuras reales:
la peor da forma 0,61 y dirección 0,70. Tests en tests/test_corte_verificador_abierto.py; la
medición completa y los números en `experiments/verificador-abierto/README.md`.

## D073 — Cinturilla del pantalon y el tiro como copia espejada (19-dic-2026)

- **Decision:** el pantalon trae pieza `cinturilla` (como la pollera) y su cintura se declara
  cosida a ella con `factor=2` y el cruce del cierre como embebido (-3 cm). El `tiro` de cada
  pieza se declara contra su propia copia espejada, con dos costuras (`tiro_delantero`,
  `tiro_espalda`).
- **Alternativas:** (a) dejar la cintura del pantalon sin declarar y que la cobertura la
  nombrara en cada molde; (b) declarar el tiro delantero contra el de la espalda con una
  holgura; (c) dejar el tiro como borde libre.
- **Motivo:** (a) deja el molde incompleto para quien corta (sin cinturilla no hay que coser a
  la cintura) y el pantalon no verifica; (b) seria declarar una costura que no existe: medido en
  el talle M, el tiro delantero mide 11,35 cm y el de la espalda 22,20 cm porque son tramos
  distintos (el delantero va del punto de entrepierna al vertice de la bragueta; la espalda es
  la curva del asiento), y la diferencia por diseno entre los dos tiros es 7,3 cm: una holgura
  que los una no verifica nada; (c) blanquea un borde que si se cose.
- **Consecuencia:** la cintura y el tiro dejan de ser agujeros. La hoja de armado se ajusto para
  describir la misma costura que declara el verificador. El campo `factor` de la declaracion
  (2 = el lado va dibujado como media prenda) es el mismo concepto que `MedidaObjetivo.factor`.

**Forma en costuras compuestas: asignación tramo contra tramo (mismo día).** Con un lado compuesto
(sisa de dos piezas, cintura de cinco tramos) comparar el borde entero no sirve: la cuerda atraviesa
el cuerpo y el promedio de tangentes diluye el tramo que no va. La solución es resolver **qué tramo
va con cuál**: se recorre un lado y se asigna cada tramo a un grupo de 1 o 2 tramos del otro,
exigiendo largos compatibles y eligiendo la asignación de mejor forma; si no se puede cubrir el otro
lado entero, la costura no cierra. Medido sobre 60 sustituciones compuestas de igual largo: 18 las
ataja la cobertura, 36 de las 42 restantes tienen embebido declarado (rib, fruncidos, pinza de codo,
donde la forma cambia a propósito) y **las 6 comparables se atajan todas**, con la peor costura buena
en 0,70 contra un umbral de 0,50. Dar vuelta el orden de los tramos de la sisa no se nota (54/54
pasan): las mitades son casi iguales y eso lo tiene que atrapar la declaración, no la geometría.

**Salida nueva: el orden de costura.** `orden_de_costura(patron, costura)` devuelve qué tramo se
cose contra qué tramo, con la misma asignación que usa el verificador. Es lo que necesita el carril
de simulación para ubicar las piezas antes de vestir.

**Límite que queda.** Las costuras con embebido declarado mayor a 0,5 cm (42 de 225) se aceptan con
largo y cobertura, sin comparar forma, porque la forma cambia a propósito. El portón arregló el
agujero grande (una costura menos: 225 de 225 propuestas pasaban) y deja uno chico y medido (forma en
costuras con embebido: 42 de 225), cada uno con su número al lado.

## D074 — La copa se cose mitad por mitad, y por que la direccion no se compara ahi (19-dic-2026)

- **Decision:** la copa de la manga se declara en dos costuras, una por mitad, cada una contra su
  sisa; la forma de cada mitad se resuelve para medir exactamente su sisa. Esas dos costuras se
  declaran con `compara_direccion=False`.
- **Alternativas:** (a) dejar la copa entera contra las dos sisas (lo de antes); (b) relajar el
  umbral de direccion para que pase la copa; (c) no partir la costura y conformarse con que el
  total cierre.
- **Motivo:** (a) y (c) dejan pasar medio centimetro cruzado, que es lo que torcia la manga: el
  total cierra igual. (b) mueve la vara del verificador, que es lo que no se quiere. La direccion
  no se compara porque la manga se dibuja en su propio marco (grano vertical): comparar cuerdas
  entre marcos distintos no dice nada, y eso es un limite del control, no un permiso.
- **Consecuencia:** el verificador mide cada mitad y el carril de simulacion recibe el orden real
  (copa 0 = espalda, copa 1 = delantera). El permiso es un dato de la costura, `sin_direccion`, con
  el motivo escrito adentro ("marcos distintos: el grano de la manga no es el del cuerpo"): no es un
  booleano que se apaga sin explicar, y un test exige motivo y que la costura toque la manga.
- **Camino mejor, anotado para despues:** llevar la manga al marco del cuerpo (rotarla por su
  grano) y comparar ahi. Si eso sale, el permiso deja de hacer falta y se puede borrar.

## D075 — Ubicacion de las pinzas: compensar el borde y mover el hilo (19-dic-2026)

- **Decision:** se ofrecen tres ubicaciones (`repartidas`, `al_centro`, `al_costado`). La
  cintura se compensa sola escalando el desvio de la curva con el largo de cada tramo, y el hilo
  se corre solo cuando cae dentro de una pinza.
- **Alternativas:** (a) subir la tolerancia de la cintura de 0,75 a 1,0 cm; (b) no ofrecer la
  ubicacion (lo que quedo en D070); (c) compensar moviendo el costado de la pieza.
- **Motivo:** (a) es bajar la vara para que pase, justo lo que no se quiere; (b) deja afuera una
  opcion razonable cuando el arreglo es chico; (c) cambia el ancho de cintura, que es una medida de
  la persona y no se toca. El desvio de la curva es una decision de forma: escalarlo con el tramo
  arregla la causa (un tramo corto se arqueaba lo mismo que uno largo) y no el sintoma.
- **Consecuencia:** las tres ubicaciones verifican en los siete talles, con el mismo ancho de
  cintura y el mismo costado; los tests lo fijan. El residuo de ~0,08 cm queda anotado.

## D076 — Buzo sin capucha, y el orden de costura en la respuesta (19-dic-2026)

- **Decision:** el buzo es cuerpo de remera con punos y cinturilla de punto. La capucha no entra
  al catalogo. El orden de costura tramo-contra-tramo sale en la respuesta del molde.
- **Alternativas:** (a) buzo con capucha; (b) no exponer el orden y que el carril de simulacion
  reconstruya el mapa por su cuenta; (c) copiar la logica del verificador a un script aparte.
- **Motivo:** (a) la capucha no tiene fuente ni control de forma posible con lo que hay: seria la
  primera pieza que "verifica" sin que nada la controle, y el catalogo se sostiene en que lo que
  se ofrece se verifica. (b) y (c) crean dos verdades sobre que tramo se cose con cual: el orden
  sale de `orden_de_costura`, la misma funcion que usa el verificador, y viaja como campo nuevo
  (`costuras` en la respuesta, `orden` por costura en el mapa). El campo es aditivo: no cambia
  nada de lo que ya devolvia la API.
- **Consecuencia:** un molde guardado antes de este cambio (o del arreglo de la copa) esta viejo:
  hay que regenerarlo con el motor actual. El orden es `None` en las costuras con embebido
  declarado, y eso tambien se informa.

## D077 — Cintura elastica: el fruncido va declarado (19-dic-2026)

- **Decision:** la pollera acepta cintura rigida (la de siempre, con cinturilla y cierre) o
  elastica (banda con elastico adentro, cuerpo fruncido). Con elastica no se dibujan pinzas y la
  medida objetivo de cintura pasa a ser la banda.
- **Alternativas:** (a) dejar la cintura elastica como "cinturilla mas ancha"; (b) hacerla sin
  verificar la union; (c) subir la tolerancia de la cintura para que el cuerpo fruncido pase.
- **Motivo:** (a) no es la construccion real (la banda no da la vuelta entera: mide la cintura y
  el cuerpo se frunce sobre ella); (b) deja la union mas importante de una pollera elastica sin
  control; (c) es bajar la vara. El fruncido se declara como embebido de la costura (12 cm) y la
  costura verifica largo, igual que el punto del buzo: la diferencia es una decision, no un
  parecido.
- **Consecuencia:** el objetivo de cintura mide la banda; el cuerpo se controla por la costura.
  Falta llevar la misma regla al pantalon y al short.

## D078 — Cintura elastica en el pantalon, y el costado que se declara (19-dic-2026)

- **Decision:** el pantalon acepta cintura elastica con la misma regla que la pollera. Con elastico
  no hay pinzas, la banda mide la cintura, el cuerpo se frunce sobre ella (embebido declarado) y la
  medida objetivo pasa a ser la banda. El costado declara 0,3 cm de diferencia (la espalda es mas
  larga por la cadera trasera).
- **Alternativas:** (a) dejar el pantalon solo con cintura rigida; (b) con elastico, dejar la
  formula de la espalda como esta y subir la tolerancia del costado en 3XL; (c) mantener el ancho de
  cintura de la espalda con la raiz de la fuente.
- **Motivo:** (a) deja media coleccion afuera; (b) es bajar la vara por 0,05 cm; (c) la raiz
  compensa una bajada de 2 cm que con elastico ya no existe, y dejaba el punto del costado corrido
  respecto del de la delantera. La diferencia del costado es de diseno y esta documentada: va
  declarada como embebido, que es lo que el contrato ofrece para eso, en vez de esconderse en la
  tolerancia.
- **Consecuencia:** el short se arma sobre este pantalon con cintura elastica. Falta darle tiro y
  boca propios.

## D079 — El short tiene tiro y boca propios, no es el pantalon acortado (19-dic-2026)

- **Decision:** `draft_short` es una familia propia. Toma el bloque del pantalon (tiro, cadera,
  entrepierna) pero con tres cosas propias: el tiro se apoya 2 cm mas abajo, la boca sale del muslo
  (55 % de la cadera, media circunferencia con holgura) en vez de la cintura, y la cintura va
  elastica siempre. Largo propio, de cintura al bajo.
- **Alternativas:** (a) `draft_pantalon(largo=45)`, el "pantalon con largo 45"; (b) acortar el
  pantalon y ensanchar la boca con `boca_extra`; (c) subir la tolerancia de entrepierna y costado
  para que cierre con la pierna corta.
- **Motivo:** (a) y (b) dejan la prenda sin tiro propio: el short se apoya mas abajo y la boca del
  tobillo no sirve para el muslo. Con la pierna corta y la boca del tobillo, la entrepierna y el
  costado no cierran (1,3 a 2,5 cm segun el talle), y (c) seria bajar la vara. El short se traza
  desde el cuerpo, no desde el largo.
- **Consecuencia:** el short declara `centro` en el borde delantero (no lleva cierre) y su hoja de
  armado no menciona cierre. La boca no se elige por tipo de pierna: sale del muslo y el chat lo
  dice. Si alguna vez se pide un short de tiro alto o una bermuda larga, son parametros nuevos
  (`largo` ya lo es; el tiro necesitaria su propio campo).

## D080 — Bolsillo de parche: pieza aparte, bordes libres y marca dibujada (19-dic-2026)

- **Decision:** el bolsillo de parche es una pieza propia (14 x 16 por defecto, elegible) que se
  aplica sobre la prenda. Sus cuatro bordes se declaran libres: no hay costura de union que el
  verificador pueda medir. La ubicacion va en dos ejes (altura bajo la cintura y distancia al
  costado) y se dibuja como rectangulo punteado sobre la pieza del cuerpo.
- **Alternativas:** (a) meter el bolsillo como una costura contra el cuerpo, para que el verificador
  lo cuente; (b) dejarlo solo como texto en la hoja de armado; (c) usar los piques del molde para
  marcar la ubicacion.
- **Motivo:** (a) obliga a inventar una costura que no existe en la prenda; (b) deja la pieza
  cortada y sin referencia, y quien corta mide a mano; (c) no sirve: `margenes.piques_corte`
  proyecta cada pique al borde mas cercano, asi que un punto interior se dibuja en otro lado. La
  marca propia se mide igual que todo lo demas y el test la compara contra el costado.
- **Consecuencia:** el test mide la marca contra el tramo "costado" a la altura del bolsillo y
  exige la distancia que dice la hoja (6 cm adelante, 8 atras), en la trasera y la delantera de la
  pollera y en la delantera y la espalda del pantalon. Si el signo "hacia adentro" se invierte, el
  test falla. Falta el bolsillo de vivo, y mas adelante la boca reforzada y la trabilla.

## D081 — Bolsillo de vivo: la boca es una linea marcada, no un rectangulo (19-dic-2026)

- **Decision:** el bolsillo de vivo trae tres piezas propias (el vivo, con 3 cm de extension por
  punta, y la bolsa) y marca la boca sobre la pieza del cuerpo como una linea. La boca se puede
  pedir (13 cm por defecto) y la ubicacion sigue los mismos dos ejes que el bolsillo de parche.
  El tipo de bolsillo (parche o vivo) es un campo propio en API, chat y web, no una variante del
  nombre.
- **Alternativas:** (a) marcar la boca con un rectangulo, como el de parche; (b) no marcar nada y
  dejar la boca solo en la hoja de armado; (c) derivar el tipo del texto libre del pedido.
- **Motivo:** (a) miente sobre la costura: el vivo se cose sobre una linea, y un rectangulo sugiere
  un contorno que hay que cortar; (b) obliga a medir a mano justo el eje que mas se corre; (c) la
  web manda campos, y un booleano disfrazado de texto se rompe en cuanto alguien escribe "de
  ribete".
- **Consecuencia:** el test mide la boca (largo, distancia al costado a la altura del bolsillo y
  altura bajo la cintura) y exige que caiga dentro de la pieza. La hoja de armado dice sobre que
  pieza va la marca ("sobre el trasero" o "sobre el delantero"), que antes decia siempre
  "delantero". Falta la boca reforzada y la trabilla del cinco bolsillos.

## D082 — El bolsillo de vivo va de a uno, y lo dice (19-dic-2026)

- **Decision:** el vivo se pide adelante o atras, no en las dos a la vez. Con "Los dos" la API
  devuelve un aviso ("va de a uno por vez; el molde trae el delantero") y la web no ofrece esa
  opcion cuando el tipo es vivo.
- **Alternativas:** (a) hacer dos vivos en el mismo molde, con piezas `vivo_delantero` y
  `vivo_trasero` y dos marcas; (b) dejar que el molde traiga uno sin decirlo.
- **Motivo:** (b) es lo que pasaba y miente: el formulario ofrecia "Los dos" y la hoja de armado
  hablaba de un bolsillo como si fueran dos. (a) es la solucion buena, pero agrega dos nombres de
  pieza que consume la lane de 3D y duplica los pasos de la hoja; se hace cuando se pida de verdad.
- **Consecuencia:** pedir "ambos" con vivo ya no es silencioso. El dia que se sume (a), el aviso y
  la opcion oculta se sacan y el test que los exige cambia con ellos.

## D083 — El orden de costura viaja con su sentido (19-dic-2026)

- **Decision:** `orden_de_costura_con_sentido(patron, costura)` devuelve los pares tramo-contra-tramo
  y ademas `invertido`: si el lado B hay que recorrerlo desde su final hacia su principio para
  emparejar los tramos. `orden_de_costura` queda igual (devuelve solo los pares) y se apoya en la
  nueva. El mapa de costuras y la respuesta de la API exponen `invertido` por costura.
- **Alternativas:** (a) que el carril de 3D dedujera el sentido comparando alturas; (b) devolver
  solo los pares y que emparejara por posicion.
- **Motivo:** (a) es justo lo que no funciona: el tramo de un costado no se puede emparejar por
  altura cuando el molde y el cuerpo no coinciden en talle. (b) obliga a repetir en el otro carril
  una cuenta que el motor ya hizo para verificar la costura.
- **Consecuencia:** la funcion que verifica y la que informa son la misma; no hay dos verdades. Hoy
  `invertido` sale `False` en todas las costuras de las seis prendas, que quiere decir que los
  tramos ya vienen en el orden de costura. Si alguna prenda futura se dibuja al reves, el dato
  cambia solo.

## D084 — El `.ffbrc` se escribe desde el molde (19-dic-2026)

- **Decision:** `scripts/ffbrc.py` arma el archivo que lee el motor de 3D (ZIP con `manifest.json` y
  `garment.json`, unidades en mm) a partir del molde: un panel por pieza (la pieza cortada dos veces
  va como original y espejo), contorno punto a punto con los manejadores de las curvas y las
  costuras resueltas por el mismo motor que verifica el molde.
- **Alternativas:** (a) que el carril de 3D arme la geometria a mano desde el mapa de costuras; (b)
  exportar solo los largos y dejar que el otro carril dibuje los contornos.
- **Motivo:** (a) fue lo que paso con el archivo de la M: los contornos salieron redondeados (248 mm
  donde el molde mide 247,2) y las piezas no coinciden con lo que se corta; (b) repite en el otro
  carril una geometria que el motor ya tiene exacta.
- **Consecuencia:** el `.ffbrc` de la S sale de la misma fuente que el PDF y el mapa, asi que los
  tres dicen lo mismo. Queda por validar en el motor de 3D el campo `reversed` de los costados: el
  molde dice que los tramos emparejan sin invertir y el archivo de la M lo trae en `true`; si el
  motor espera el otro sentido, es una linea en `_costura` y se cambia ahi.

## D085 — La cinturilla se corta con el cruce del cierre y se cose hasta la cintura (19-dic-2026)

- **Decision:** la cinturilla se corta igual a la cintura del molde mas 3 cm de cruce del cierre, y
  la costura que la une a la prenda va 1 a 1, con `t0 = 0` y `t1 = 1` en los dos lados, igual que en
  el archivo de la M. Los 30 mm del cruce quedan como desbalance declarado: `cinturilla_mm` 684,6,
  `cintura_paneles_mm` 654,6, `cruce_cierre_mm` 30,0, escritos en el `.ffbrc` y en el mapa con la
  aclaracion de que la costura va 1 a 1.
- **Alternativas:** (a) achicar la banda a la cintura y perder el cruce; (b) fraccion parcial en el
  lado de la banda (`t1 = 0,9562`) para que la costura cubra solo la cintura.
- **Motivo:** el cruce del cierre es real: el boton necesita 3 cm de tela encima, y (a) deja la
  prenda sin donde abrochar. (b) se probo y el motor mide el lado completo de todos modos (680,7 mm
  con la fraccion puesta, contra 684,6 del lado): el formato no tiene ningun caso probado con
  fraccion parcial, asi que no se usa una funcion que nadie ejercito. El desbalance aparece igual en
  el archivo de la M (-24,17 mm), o sea que es propio de la banda con cruce, no de este molde.
- **Consecuencia:** si el motor marca alrededor de -30 mm en la costura 13, es el cruce del cierre.
  La banda no lleva holgura propia: va igual a la cintura del molde, que ya trae 1 cm sobre el
  cuerpo.

## D086 — El short lleva los mismos bolsillos que el pantalon (19-dic-2026)

- **Decision:** el short acepta `bolsillos`, `bolsillo_tipo` y las medidas del bolsillo, y los pasa
  al pantalon del que se traza. El chat lo dice en "lo que decidi", el formulario lo ofrece y la
  hoja de armado lo explica con los mismos pasos.
- **Alternativas:** (a) avisar que el short no lleva bolsillos; (b) hacer un bolsillo propio del
  short, con otras alturas.
- **Motivo:** (a) es lo que pasaba y miente: el pedido se aceptaba y el molde salia sin bolsillo, sin
  decirlo. (b) no tiene fuente: un short se traza sobre el pantalon y el bolsillo no cambia de lugar
  porque la pierna sea mas corta; el bolsillo queda muy por encima del bajo.
- **Consecuencia:** el short declara sus bolsillos con las mismas alturas que el pantalon (6 u 8 cm
  del costado, 4 o 7 cm bajo la cintura) y el test exige las piezas del parche y las del vivo. Lo que
  el short no lleva sigue siendo el cierre: eso no cambio.

## D087 — Lo que el molde no hace, se dice (20-dic-2026)

- **Decision:** todo pedido que el motor no puede cumplir sale como aviso en la respuesta del chat,
  con la alternativa que si se hace. Se agregaron avisos para short con cintura rigida, cierre al
  costado, forro, abertura en el bajo y bolsillo cargo / plastron / con solapa, y un test que recorre
  once frases y exige el aviso.
- **Alternativas:** (a) dejarlo como estaba, con el molde saliendo sin lo pedido y la respuesta
  diciendo "listo"; (b) implementar cada pedido.
- **Motivo:** (a) es lo que pasaba y es lo peor que puede hacer el motor: el usuario se entera al
  cortar la tela. (b) son capacidades nuevas (forro, abertura, fuelle) que no estan pedidas ni tienen
  fuente todavia.
- **Consecuencia:** el chat ya no puede contestar "listo" sobre algo que no hizo. El caso que lo
  destapo fue el short con bolsillo: se aceptaba, se contestaba "listo" y el molde salia sin
  bolsillo. La tabla del test es el lugar donde se agrega el proximo pedido no soportado.

## D088 — El alto de la prenda armada se mide sobre el molde (20-dic-2026)

- **Decision:** el mapa de costuras escribe `alto_armado_mm` con el alto de la prenda ya armada
  medido sobre el molde: alto del panel (del punto mas alto de la cintura al dobladillo), alto de la
  cinturilla terminada (la mitad del alto de la pieza, porque va doblada) y el total en el centro y
  en el costado.
- **Alternativas:** (a) tomar el alto de la malla del simulador; (b) dar un solo numero.
- **Motivo:** (a) mezcla dos cosas: si la malla esta mal armada, la expectativa se mueve con el
  error. (b) la pollera no tiene un solo alto: la cintura sube 12,5 mm hacia el costado, asi que en
  el centro mide 640 mm y en el costado 652,5 mm.
- **Consecuencia:** el carril de 3D tiene un numero del molde contra el que comparar su malla. Si la
  malla mide 612,5 + 80 = 692,5, esta contando la cinturilla entera (cortada) en vez de doblada al
  medio; el molde espera 652,5 en el costado.

## D089 — Segunda tanda de pedidos silenciosos (20-dic-2026)

- **Decision:** se agregaron avisos para cinturilla ancha, sin cinturilla, dobladillo ancho sin
  numero, cierre invisible, cordon, trabillas o pasadores, pliegues y tablas, y bolsillo metido en
  la costura. El aviso del fruncido solo sale con cintura rigida.
- **Alternativas:** (a) implementar cada uno; (b) dejarlos pasar porque "no los pidio nadie".
- **Motivo:** (b) es exactamente el problema que destapo el caso del cargo: el pedido entra, el molde
  sale sin eso y la respuesta dice "listo". (a) son capacidades nuevas que no estan pedidas y varias
  no tienen fuente (pliegues, jareta, cierre invisible).
- **Consecuencia:** el fruncido se trata distinto segun la cintura: con elastica es lo que se pide
  (no avisa), con rigida es lo que falta (avisa). El short, que siempre va elastico, tampoco avisa.
  La tabla de tests/test_corte_chat.py es el registro de todo lo que el molde no hace.

## D090 — Tercera tanda: prendas y piezas que el molde no tiene (20-dic-2026)

- **Decision:** avisos nuevos para capucha, bolsillo canguro, cintura baja, puños fuera del buzo,
  cuello alto, manga ranglan, canesú, vista, doble tela, bajo deshilachado, plisado, jogger y jean. Y
  se corrige que "ribete" suelto marcaba el bolsillo como de vivo: ahora solo lo marca "de ribete" o
  "de vivo".
- **Alternativas:** (a) implementar capucha y canguro, que son lo que mas se pide de un buzo; (b)
  dejar los avisos y esperar que Leo los pida.
- **Motivo:** (a) son piezas nuevas (capucha con su curva y su vista, canguro con su boca) que no
  estan pedidas ni tienen fuente cargada; (b) es lo honesto mientras tanto, y el aviso dice
  exactamente que falta. El error del ribete era peor que un aviso faltante: metia un dato falso en
  el pedido.
- **Consecuencia:** el buzo se presenta como lo que es (cuello redondo de punto, sin capucha). Si Leo
  quiere capucha o canguro, es una pieza nueva por cada uno y se define con el. Ojo con los acentos:
  `plano()` los saca antes de comparar, asi que las claves de `_NO_SOPORTADO` van sin acento.

## D091 — Cuarta tanda: sinonimos que se perdian y un numero que caia en otro lado (21-dic-2026)

- **Decision:** "goma", "cintura de elastico", "elastico en la cintura" y "cintura elastizada"
  piden cintura elastica. "boca de X cm" es la boca de la pierna salvo que el pedido hable de un
  bolsillo o el brief ya traiga un vivo. "Al tobillo" es largo maxi en pollera y vestido, y largo
  normal en pantalon y short. Avisan "tiros altos", "pretina ancha" y "tiras".
- **Alternativas:** (a) dejar "boca de X" como boca del bolsillo; (b) mapear "al tobillo" siempre a
  largo maxi.
- **Motivo:** (a) metia un numero en el campo equivocado y el bolsillo salia con una boca que nadie
  pidio; (b) en un pantalon el tobillo es el bajo normal, no el piso, y el molde habria quedado 15 cm
  mas largo. Lo de "goma" es el habla de aca: sin eso, pedir cintura elastica devolvia una prenda
  rigida sin decirlo.
- **Consecuencia:** el test cubre los dos lados de "boca" (pierna y bolsillo) y los dos de "al
  tobillo" (pollera y pantalon). Queda pendiente la boca de la pierna con numero: la API la acepta
  (`boca_extra`), el chat todavia no la pide y por eso avisa.

## D092 — La boca de la pierna se pide en cm (21-dic-2026)

- **Decision:** la boca de la pierna es un parametro propio (`boca_cm`, boca terminada en cm) en el
  brief, el diseno, la API, el formulario y el chat. Pisa a `pierna` cuando vienen las dos. El short
  y el pantalon la aceptan; el resto de las prendas la ignora.
- **Alternativas:** (a) dejar solo `pierna` (pitillo, recto, ancho) y avisar cuando piden un numero;
  (b) exponer `boca_extra` (cm sobre la formula) en vez de la boca terminada.
- **Motivo:** (a) era lo que habia y dejaba el numero tirado; la gente mide la boca, no la
  diferencia con una formula. (b) obliga a saber cual es la boca de la formula para pedir 20 cm.
- **Consecuencia:** si el numero no entra (fuera de +-8 cm de la formula, o el trazado no cierra), el
  molde sale con la boca posible y el aviso dice el numero pedido, en cuanto quedo y por que. El
  short no pasa por el control de cierre del pantalon: su trazado es propio y verifica con bocas
  angostas (24 y 26 cm) que el control del pantalon rechazaba.
- **Limite conocido (resuelto en D093):** en pantalon, "al tobillo" daba el largo de la fuente
  (104 cm, cintura al piso), no un largo de tobillo, y lo daba en silencio.

## D093 — "Al tobillo" en pantalon aplica un despeje y lo avisa (21-dic-2026)

- **Decision:** en pantalon, "al tobillo" toma el largo base menos 4 cm
  (`TOBILLO_DESPECE_CM = 4`, cintura al piso 104 - 4 = 100 cm) y el molde lo avisa siempre, como
  estimacion propia, con la salida de pedirlo en cm. Pollera y vestido no cambian: ahi el tobillo es
  el largo maximo (90 y 80 cm).
- **Alternativas:** (a) dejar el largo al piso y solo avisar que "al tobillo" no se puede, sin
  despeje; (b) ofrecer un largo de tobillo en cm a mano; (c) seguir como estaba, en silencio.
- **Motivo:** (c) entregaba un pantalon al piso creyendo que era al tobillo. (a) avisa pero no
  resuelve el pedido: la persona queda con el largo equivocado en la mano. (b) pide un dato que casi
  nadie tiene medido. El despeje de 4 cm es lo que hace un pantalon de vestir comun y el aviso deja
  claro que es una estimacion, no una medida de la fuente.
- **Consecuencia:** el brief queda con `largo="largo"` y `largo_cm=100`; como el numero no lo
  escribio la persona, el ajuste dice "Largo al tobillo: 100 cm de cintura al piso" y no "el que
  pediste" (esa frase queda solo para los cm que si se pidieron). El despeje se aplica despues del
  `update` que limpia `largo_cm`, y la referencia sale de `LARGOS["pantalon"]["largo"]`, no de un
  104 duplicado. Test: `test_el_pantalon_al_tobillo_avisa_el_despeje` (pantalon con aviso, pollera
  sin el).

## D094 — El ancho de la cinturilla se pide en cm (21-dic-2026)

- **Decision:** el ancho de cinturilla terminada es un parametro (`cinturilla_cm`, 2 a 8
  cm) en el brief, el diseno, la API, el formulario y el chat. La pieza se corta del
  doble y se dobla al medio, asi que su alto es 2 x el ancho. La traza un solo lugar
  (`banda_cinturilla` en `pollera.py`) que usan pollera, pantalon y pollera de volados.
- **Alternativas:** (a) dejar el ancho fijo en 4 cm y avisar que otro no se hace (era lo
  que habia); (b) exponer el alto de la pieza en vez del ancho terminado.
- **Motivo:** (a) obligaba a decir que no a un pedido que el molde sabe hacer: es un
  rectangulo. (b) hace que la persona tenga que saber que la banda va doblada; el ancho
  terminado es lo que se mide en una prenda.
- **Consecuencia:** fuera de 2 a 8 cm el molde no traza y el chat lo deja en el limite
  diciendo por que (menos no deja lugar al doblez ni a la entretela; mas de 8 es un
  canesu). Si el ancho tapa el cierre, el aviso dice cuantos cm quedan a la vista y que
  no se alarga solo: con 8 cm en el pantalon quedan 7 del cierre de 15. Con cintura
  elastica, menos de 3 cm no deja lugar para la elastica. En la pollera de volados el
  ancho se descuenta del alto de los niveles, asi que el largo total no cambia.
- **Limite conocido:** el largo del cierre (18 y 15 cm) sigue siendo ASUNCION del armado
  y no se puede pedir todavia; el aviso dice cuando la banda lo deja corto.

## D095 - Juguetes: las unidades vecinas se prueban y manda el alto medido (21-dic-2026)

- **Contexto:** `tests/test_toy.py::test_any_reasonable_size_closes` fallaba en un caso
  real (oso sin costura, dos agujas, super bulky, 21,5625 cm): el molde medía 24,35 cm.
  El largo de la pieza estaba bien (28,26 contra 27,73 pedidos); lo que no subía parejo era
  el alto medido: las unidades se redondean y cada tramo se reparte en bloques de `sectors`
  puntos, así que el alto salta de a un par de unidades y no siempre sube con el tamaño
  pedido (20,00→21,45, 21,00→22,90, 21,5625→24,35, 22,00→22,90). Dos tolerancias que no se
  hablaban: la pieza se guarda con 20 % de su largo y el tamaño del molde se mide con 12 %.
- **Decision:** cuando el alto medido queda fuera de su tolerancia, se prueban las cuentas
  vecinas de unidades (n-1, n+1, n-2, n+2) de la pieza que manda el tamaño y se queda la que
  da el alto medido más cercano. La tolerancia no se toca y el test queda como está.
- **Alternativas:** (a) aflojar la tolerancia del test (prohibido: esconde el molde mal
  medido); (b) ensanchar el 20 % de la pieza (no cambia el alto medido); (c) elegir la cuenta
  por el largo de la pieza (no sirve: el largo ya estaba bien y el alto no).
- **Consecuencia:** solo cambia el molde cuando el tamaño ya estaba fuera de tolerancia: en
  el barrido de 1 % (83.628 casos) ningún caso se movió; en el barrido fino de 15 a 25 cm
  (583 casos) 7 casos estaban fuera y quedan 0, ninguno empeoró. La tolerancia del tamaño
  ahora tiene una sola dueña (`SIZE_TOLERANCE`, `_size_target`) y la usan la medida y la
  búsqueda.
- **Limite conocido:** la búsqueda corre sobre la pieza que manda el tamaño (`_SIZE_PIECES`);
  si un molde sale mal por otra pieza, la búsqueda no lo ve.

## D096 - El molde declara lo que decide: tela, boca y cintura (21-dic-2026)

- **Contexto:** un recorrido de diez pedidos reales encontró cuatro cosas que el usuario ve en
  el primer uso. (1) "un vestido largo de lino" salía con hoja de armado de jersey y sin aviso:
  el vestido estaba en `_PRENDAS_PLANAS` y su trazado es el de la remera (puntada elástica,
  aguja de punto). (2) "boca angosta" y "puños anchos" se caían en silencio. (3) El short salía
  con cintura elástica sin decirlo, y la hoja pedía "marcá las puntas de las pinzas" en un molde
  sin pinzas. (4) "un vestido largo con manga larga" perdía el largo: el "manga larga" apagaba
  la lectura del largo de la prenda.
- **Decisión:** el vestido pasa a `_PRENDAS_DE_PUNTO` (su molde pide jersey). Una palabra
  cualitativa se convierte en un número con la suposición declarada en los ajustes ("Boca
  angosta: la tomé como 18 cm"); si el molde no hace la variante, el aviso dice que no la hace.
  La cintura elástica del short se nombra y, si no la pidieron, se avisa. El paso de corte de la
  hoja pide pinzas solo si el molde tiene pinzas. El largo de la prenda se lee sin la frase de
  la manga.
- **Alternativas:** (a) preguntar cuántos cm en vez de suponer (una pregunta más por cada
  palabra cualitativa); (b) dejar el vestido como tela plana y cambiar la hoja a tela plana
  (el trazado es de punto: la hoja mentiría sobre el calce).
- **Consecuencia:** los cuatro casos ahora se explican solos. Test nuevo: las seis prendas con
  una tela que no corresponde avisan; la boca angosta queda en 18 cm declarados; los puños
  anchos avisan; el short nombra el elástico y avisa; la hoja sin pinzas no pide marcar pinzas.

## D097 - Cintura mayor que cadera: se pregunta antes de armar (21-dic-2026)

- **Contexto:** una cintura mayor que la cadera casi siempre es un error de tipeo (200 cm en vez
  de 70), pero antes el molde salía igual con un aviso chico. Un PDF que sale se imprime y se
  corta: el aviso no alcanza.
- **Decisión:** si la cintura efectiva es mayor o igual que la cadera y la persona no lo
  confirmó, el chat no arma: pregunta una vez ("La cintura (150 cm) es mayor que la cadera
  (100 cm): casi siempre es un error de tipeo. ¿Está bien así?"). Si responde que sí, se arma
  con la medida tal cual, el ajuste dice "Cintura: 150 cm, la que confirmaste" y no se vuelve
  a preguntar (`Brief.cintura_confirmada`).
- **Alternativas:** (a) dejar el aviso y armar (lo que había): el artefacto parece bueno y no
  lo es; (b) rechazar siempre: hay cuerpos reales con esa forma (embarazo, algunas siluetas).
- **Consecuencia:** el test que fijaba el aviso se actualizó al comportamiento nuevo. El chat
  queda a un turno de armar cualquier medida confirmada.

## D098 - Tope de uso del modo IA del chat (21-dic-2026)

- **Contexto:** el limitador vivia en la memoria de cada instancia, asi que no contaba nada
  entre instancias y el saldo del proveedor podia irse sin techo.
- **Decision:** se cuenta cada interpretacion con IA (no cada mensaje) en un contador con
  periodo mensual (`IA_TOPE_MENSUAL`, 20000 por defecto, por variable de entorno). Al llegar
  al tope el chat no se rompe: sigue con las reglas y avisa "Se alcanzo el limite mensual del
  modo IA: el chat sigue funcionando en modo basico". Si el contador falla, el chat sigue con
  IA: la red es el tope por proceso que ya tenia el cliente del modelo (`SUBQ_MAX_CALLS`).
- **Alternativas:** (a) rechazar con 429 al llegar al tope: rompe el producto por una decision
  de costo; (b) contar mensajes: un pedido puede necesitar dos llamadas y el numero mentiria.
- **Limite conocido:** en un servidor sin disco compartido (Vercel) el contador es por
  instancia (`IA_CONTADOR=memoria`), asi que el tope real es por instancia y no global. Una
  cuenta global necesita un almacen compartido (Vercel KV/Upstash o similar), que es un
  recurso nuevo y lo decide el usuario.

## D100 - La prenda dice "medidas propias" cuando no sale de un talle (21-dic-2026)

- **Contexto:** una pollera generada desde medidas (cintura 64, cadera 92,9) salía con
  "Pollera recta - talle M" en el PDF y en el SVG, y el chat decía "en talle M". El talle es
  solo la etiqueta por defecto cuando el molde sale de medidas.
- **Decision:** `CortePattern.etiqueta` guarda como se nombra la prenda cuando no sale de un
  talle (`"medidas propias (cintura 64, cadera 92,9)"`); `nombre_talle` devuelve eso o
  `"talle M"`. Lo usan el PDF, el SVG, el resumen (`etiqueta_talle`) y el chat.
- **Consecuencia:** las prendas por talle no cambian (etiqueta vacía). Test nuevo en
  `tests/test_corte_etiqueta.py`.

## D101 - La cuenta global del tope de IA va en Vercel Blob, con respaldo local (22-dic-2026)

- **Contexto:** D098 dejo el tope global pendiente: en Vercel no hay disco compartido, asi que
  el contador quedaba por instancia. Se busco una cuenta compartida sin sumarle al usuario una
  cuenta nueva en otro servicio. Vercel KV ya no existe (se retiro en diciembre de 2024): hoy
  "KV" es Upstash instalado desde el Marketplace, que si crea una cuenta nueva.
- **Decision:** tercer contador, `IA_CONTADOR=blob`, sobre un store privado de Vercel Blob del
  propio proyecto. Una lectura con `?cache=0` (el CDN devolveria el valor viejo) y una escritura
  con overwrite por interpretacion, en `ia/uso-<periodo>.json`. Blob es de Vercel, entra en el
  plan Hobby (1 GB, 10.000 lecturas y 2.000 escrituras por mes) y no crea ninguna cuenta.
- **Si el store no responde:** el turno no se corta y no se le muestra un error a la persona.
  La cuenta pasa a un contador local por instancia con su propio tope, `IA_TOPE_LOCAL` (2000 por
  defecto). Es la condicion que el usuario aprobo el 21-dic-2026 ("si el contador no responde, el
  chat sigue andando con un tope local por instancia, alto y cambiable por variable de entorno, y
  nunca le tira un error al usuario"), no un criterio tecnico nuestro. Por eso `permitir()` nunca
  lanza, y `ContadorMemoria` y `ContadorSQLite` quedan igual que antes.
- **Alternativas:** (a) Upstash Redis desde el Marketplace: 500.000 comandos por mes y contador
  atomico, pero crea una cuenta nueva en otro servicio (Vercel la provisiona sola, sin registro
  ni tarjeta); queda como camino si el volumen pasa las 2.000 escrituras por mes. (b) Neon, que
  el usuario ya tiene instalado: contador atomico con SQL, pero suma un driver Postgres y
  arranque en frio. (c) Global Config (ex Edge Config): 250 escrituras por mes en Hobby, no
  alcanza para una escritura por turno. (d) Fail closed (si el contador no cuenta, no se gasta):
  descartada por el usuario, contradice lo aprobado el 21-dic.
- **Consecuencia:** el codigo queda probado con el store simulado, pero la cuenta no es global
  hasta que exista el store privado y este conectado al proyecto con `BLOB_READ_WRITE_TOKEN`
  (lo activa el usuario). Sin token, `IA_CONTADOR=blob` cae a memoria, como antes. Limite
  conocido: lectura y escritura no son atomicas entre dos instancias simultaneas, asi que dos
  turnos en el mismo segundo pueden perder un incremento; con un usuario y un tope de 20.000 es
  aceptable, y es la razon por la que Upstash queda anotado como camino de migracion.

## D102 - El `.ffbrc` sale tambien para remera, buzo y vestido (23-dic-2026)

- **Contexto:** el exportador `.ffbrc` solo aceptaba pollera y pantalon, asi que el carril 3D no
  podia simular ninguno de nuestros moldes de punto: lo que probo era un archivo de FormFabric
  armado por otra herramienta. Sin eso, el circulo molde -> 3D no se cierra.
- **Decision:** `scripts/ffbrc.py` acepta remera, buzo y vestido ademas de pollera y pantalon. Las
  piezas al doblez se exportan enteras (media pieza mas su espejo sobre el borde del doblez), que
  es lo que sale al cortar la tela doblada: el formato no tiene una nocion de doblez por panel, y
  exportar dos medias piezas dejaria la prenda abierta al medio. Las piezas de a dos siguen yendo
  como dos paneles, el derecho y su espejo. Las costuras salen de la declaracion del molde, cada
  una con el largo de sus dos lados (`largo_a_mm`, `largo_b_mm`) y el `ratio` entre ellos, mas el
  `reversed` que ya calculaba el verificador. Las bandas que dan la vuelta al cuerpo (el rib, la
  cinturilla) se reparten entre las dos mitades; las bandas por pieza (el puno) se repiten enteras
  en cada manga. Pollera y pantalon no cambian: su archivo sale igual que antes.
- **Alternativas:** (a) exportar las medias piezas y marcar `mirror: true` en el panel: el formato
  tiene el campo pero no dice que pasa con las costuras que llegan a ese panel, y no lo ibamos a
  inventar; (b) esperar a tener la respuesta del carril 3D antes de exportar: deja el producto sin
  cerrar el circulo.
- **Consecuencia:** la ida y vuelta esta probada (`tests/test_ffbrc_remera.py`): los largos de
  costura del archivo son los mismos que `docs/costuras-referencia.md` para el talle M, y la remera
  sale en los seis talles. Queda a la vista un problema del molde, no del exportador: el rib y la
  cinturilla del buzo se declaran contra medias piezas sin el x2 que la pollera si declara
  (`factor=2.0`), asi que la tira de cuello mide 189 mm para un escote de 444,6 mm (42,5 %) y la
  cinturilla del buzo 486 mm para un bajo de 1.080 mm (45 %). El verificador no lo ve porque compara
  mitad contra mitad. Arreglarlo cambia el largo de las piezas: va con banco antes/despues y lo
  decide el usuario.

## D103 - Las bandas que dan la vuelta al cuerpo se miden sobre la prenda entera (23-dic-2026)

- **Contexto:** el molde dibuja media prenda (espalda y delantera van al doblez), asi que un
  escote o un bajo dibujado es medio contorno. La tira de cuello y la cinturilla del buzo se
  calculaban sobre esa media pieza sin el x2 que la pollera si declara (`factor=2.0`), y el
  verificador no lo veia porque comparaba mitad contra mitad: la costura cerraba con las dos
  mitades equivocadas. En talle M la tira medía 189 mm para un escote de 444,6 mm (42,5 %) y la
  cinturilla 486 mm para un bajo de 1.080 mm (45 %). Un taller lo descubre cortando tela.
- **Decision:** la tira de cuello mide el 85 % y la cinturilla el 90 % del perimetro entero (2 x
  lo dibujado), y las dos costuras declaran el lado del cuerpo con `factor=2.0`, igual que la
  cinturilla de la pollera. El puno no cambia: la manga va de a dos, asi que su boca ya es una
  manga entera. El banco antes/despues queda en `docs/banco-bandas-2026-12-23.md`.
- **Alternativas:** (a) declarar la banda contra media pieza y dejar el ease tapando la
  diferencia: es el bug, con otro nombre; (b) cortar la banda de a dos: la hoja de armado dice
  una sola tira y una banda de cuello es una.
- **Consecuencia:** cambia el largo de la tira de cuello y de la cinturilla del buzo en remera,
  buzo y vestido, en todos los talles, y con ellas la tela y la hoja de armado. La geometria de
  los paneles del cuerpo no se toca. Tests nuevos en `tests/test_corte_bandas.py`: la banda mide
  el factor sobre la vuelta entera en los seis talles, la costura declara `factor=2.0` y los
  moldes siguen verificando. Los tres tests viejos que fijaban la comparacion contra media pieza
  se actualizaron a la regla nueva.

## D104 - El puno del buzo se corta de a dos (23-dic-2026)

- **Contexto:** la pieza del puno se declaraba `cut=1`, asi que la hoja de armado pedia un puno
  y la tela se calculaba por uno, pero un buzo lleva dos mangas. Es el mismo patron que D103 (una
  pieza que va de a dos declarada una sola vez) y el exportador lo dejaba ver: un solo panel de
  puno para dos costuras.
- **Decision:** `cut=2` para el puno. La cinturilla sigue en `cut=1` porque da una vuelta sola. Se
  agrega el parametro `cut` a `_banda` para no repetir el rectangulo.
- **Consecuencia:** la hoja de armado dice "Puno x2" y la tela estimada sube lo que mide el segundo
  puno. El `.ffbrc` del buzo pasa a 8 paneles (Puno L y Puno R) y 20 costuras. Test nuevo en
  `tests/test_corte_buzo.py`; el del exportador se actualizo a los paneles nuevos.

## D105 - Salida de plotter: una hoja, escala 1:1, tamano sacado del molde (23-dic-2026)

- **Contexto:** el PDF A4 es para imprimir en casa y pegar hojas; un taller corta sobre una hoja
  grande. Leo eligio plotter como segunda salida. El A4 no se toca.
- **Decision:** `engine/corte/plotter.py` arma una sola hoja con las piezas con su margen de
  costura, en filas, sin partir ninguna. El tamano sale del contenido: el ancho que usan las
  piezas mas 1 cm de margen por lado, y el alto que ocupan mas lo mismo, con una franja de 6,5 cm
  arriba para el cuadro de control de 5 x 5 y el titulo. Se prueba primero el rollo de 610 mm
  (24 pulgadas, el mas comun y barato en un taller chico) y solo si no entra se usa el de 914
  (36 pulgadas); si no entra en ninguno, la hoja se genera igual y se informa el ancho necesario,
  sin escalar. Una pieza se gira solo cuando girarla la deja mas angosta, porque el ancho es lo
  que decide si entra en el rollo. La hoja de armado no va: sigue en el A4, que se imprime en
  cualquier impresora.
- **Alternativas:** (a) A0 fijo: obliga a recortar y no dice cuanto se desperdicia; (b) escalar
  para que entre: un molde escalado no se puede cortar; (c) meter la hoja de armado como franja
  del rollo: ensucia una hoja que se usa para cortar.
- **Consecuencia:** `POST /corte/pdf?formato=plotter` devuelve el PDF de una pagina con el tamano
  de la hoja; `formato=a4` sigue igual. El resumen de `/corte` trae un bloque `plotter`
  (ancho, alto, rollo, entra, ancho necesario, piezas giradas) y la pantalla muestra las dos
  salidas, con la de plotter deshabilitada y el motivo cuando no entra. Tests en
  `tests/test_corte_plotter.py`: entra en 610 en XS/M/3XL, ninguna pieza se parte ni se sale de
  la hoja, el ancho es el que usan las piezas, una prenda enorme avisa sin encogerse y la pagina
  del PDF mide la hoja.
  El acomodo es en columnas balanceadas (cada pieza a la columna mas baja) y los nombres van a
  16 pt, 5,6 mm impresos: el que corta tiene que leer la pieza sin adivinar.


## D106 - La boca de la pierna pedida se acerca al maximo que el trazado cierra (24-dic-2026)

- **Contexto:** el formulario ofrece la boca de la pierna como numero libre (10 a 60 cm) y el chat
  puede pedir "pierna ancha". Con la boca lejos de la de la formula, el pantalon no cierra: la
  entrepierna de la espalda sale hasta 1,35 cm mas larga que la de la delantera (y el costado
  hasta 1,2 cm), el verificador rechaza el molde y la pantalla devolvia el mensaje interno
  `costura_desigual`. Medido en el talle M: el pantalon cierra hasta 31 cm de boca (38 en el 3XL)
  y el short desde 19 cm.
- **Decision:** `armar_corte` acerca la boca pedida de a 1 cm hacia la de la formula hasta que el
  molde cierra, y lo dice con el mismo aviso que ya se usaba para la holgura de cadera: "Con lo
  que pediste el molde no cierra; lo acerque al maximo posible: boca de la pierna 48 a 31 (cm)".
- **Por que:** el trazado solo esta resuelto en una ventana angosta alrededor de la boca de la
  formula; fuera de ahi las dos piezas no se pueden coser. Aflojar la tolerancia del verificador
  dejaria pasar un molde que no se corta, y devolver un error interno deja al usuario sin molde.
- **Alternativas:** (a) resolver el trazado para cualquier boca, que es lo correcto pero es
  trabajo de trazado con banco en los siete talles y cambia la forma de todos los pantalones;
  (b) recortar el rango del formulario, que no arregla el chat ni la API; (c) escalar la boca en
  silencio, que miente.
- **Consecuencia:** tests en `tests/test_corte_boca.py`: el pantalon ancho se acerca, sale
  cortable y lo avisa; la boca que ya cierra no se toca; el short estrecho tambien se acerca; el
  pantalon sin boca pedida no cambia. El maximo viable queda como deuda de trazado (D107 lo deja
  medido en la matriz).


## D107 - La matriz de cortabilidad es el gate de los moldes (24-dic-2026)

- **Contexto:** el producto genera seis familias por siete talles con decenas de variantes y nada
  garantizaba que todo lo que genera se pueda cortar. Los bugs de la semana fueron de ese tipo:
  el cuello a la mitad, el puno de a uno, la boca que no cerraba.
- **Decision:** `engine/corte/matriz.py` recorre 90 combinaciones (42 base, 44 variantes que el
  chat puede pedir, 4 cuerpos de medidas propias) y controla estructura, cantidades, bandas y
  medidas objetivo; `tests/test_matriz_cortabilidad.py` falla si alguna deja de ser cortable y
  `scripts/matriz_cortabilidad.py` imprime la tabla de `docs/matriz-cortabilidad.md`.
- **Por que:** un taller descubre un molde roto con la tela ya cortada. Y un control que corre
  sobre todas las combinaciones caza solo lo que ya paso (la cantidad mal declarada) sin que
  alguien tenga que acordarse de mirarlo.
- **Alternativas:** (a) probar solo los talles del medio de cada familia, que deja afuera justo
  los extremos, donde se rompe el empaquetado; (b) revisar el PDF en vez de la estructura, mas
  lento y mas fragil, y el PDF no dice la cantidad declarada.
- **Consecuencia:** tres hallazgos en la primera corrida: la boca que no cerraba (D106), el
  `.ffbrc` del pantalon y del short que tiraba `KeyError` al exportar (arreglado: las piezas
  salen del patron y se exportan las costuras de entrepierna), y el volado 4 que se exporta
  incompleto (`cut=4`, una copia por pieza: queda como `xfail`). Lo que la matriz todavia no
  controla: la cadera y los largos, porque ningun molde los declara como objetivo.

## D108 - La pierna ancha se resuelve en el trazado: la rodilla de la espalda se abre (24-dic-2026)

- **Contexto:** D106 dejo la boca pedida con un tope en 31 cm (talle M) porque el molde no
  cerraba mas alla. Leo pidio la pierna ancha de verdad: boca 40 a 60 en los siete talles. La
  causa medida: con la boca lejos de la de la formula, la entrepierna y el costado de la espalda
  quedaban hasta 1,35 cm mas largos que los de la delantera, porque la espalda se traza con la
  rodilla 1 cm afuera y su tiro cae mas cerca del centro; el desvio crece con la boca.
- **Decision:** la rodilla de la espalda pasa a ser un parametro del trazado
  (`rodilla_espalda_cm`, por defecto 1 cm) y `armar_corte` prueba valores crecientes
  (1, 2, 2.5, 3, 3.5, 4) hasta que el molde cierra. Si ninguna rodilla alcanza, recien ahi se
  acerca la boca (D106 queda como red de seguridad). El molde de la boca de la formula no cambia:
  con 1 cm ya cierra y no se prueba nada mas.
- **Por que:** el problema es de trazado, no del pedido. Abrir la rodilla de la espalda es lo que
  hace un molde real cuando la pierna se ensancha: la espalda necesita mas tela en la rodilla para
  que las dos costuras midan lo mismo. Acercar la boca (D106) dejaba al usuario sin la prenda que
  pidio, y aflojar la tolerancia del verificador dejaria pasar un molde que no se cose.
- **Alternativas:** (a) resolver la rodilla por minimos cuadrados dentro del trazador: elegia un
  valor donde las dos costuras median casi igual pero la forma de la entrepierna no se parecia y
  el verificador la rechazaba (forma 0.09 contra umbral 0.5), asi que se descarto; (b) mover el
  tiro de la espalda: cambia la calzada de la prenda, es decision de producto; (c) dejar el tope
  de D106: no era el producto.
- **Consecuencia:** boca 40 a 60 cierra en los siete talles para pantalon y short, sin acercar lo
  pedido; banco antes/despues en `docs/banco-pantalon-ancho-2026-12-24.md` (generado con
  `scripts/banco_pantalon_ancho.py`) con los largos de entrepierna y costado de los dos lados en
  cada talle, y 34 combinaciones nuevas en la matriz de cortabilidad. Tests en
  `tests/test_pantalon_ancho.py` y `tests/test_corte_boca.py`.
- **Afinado (mismo dia):** la busqueda va con el paso grueso de la tabla y despues afina entre la
  ultima rodilla que fallo y la que cerro, de a 0.1 cm, quedandose con la mas chica que cierra.
  Asi dos bocas parecidas dan moldes parecidos: en el talle M la rodilla va 1,0 con la boca de la
  formula, 1,8 con boca 32, 2,8 con 40, 3,1 con 50 y 3,2 con 60, en vez de saltar de 1 a 3.

## D109 - La cadera y los largos se declaran como objetivos y se miden sobre el molde (24-dic-2026)

- **Contexto:** D107 dejo anotado lo que la matriz no controlaba: la cadera de pollera, pantalon y
  short y los largos de prenda, "porque ningun molde los declara como objetivo". La cadera vivia en
  `meta`, que no controla nadie, y el largo no existia. Un molde con la cadera mal trazada o con el
  bajo en otro lado se entregaba igual.
- **Decision:** `MedidaObjetivo` gana tres modos de medir, todos sobre la geometria dibujada y no
  sobre la formula que la trazo (`engine/corte/objetivos.py`, una sola medicion para el verificador y
  la matriz): `tramo` (lo que ya habia), `ancho` (a la altura de la cadera, de la linea central de
  cada pieza a su costado, por el factor de media prenda) y `largo` (de la cintura al bajo sobre el
  centro). Pollera, pantalon, short y vestido declaran cintura, cadera y largo; la pollera de volados
  declara ademas cintura y largo. `matriz.OBJETIVOS_OBLIGATORIOS` hace que la matriz falle si una
  familia deja de declararlos, y las columnas `cadera` y `largo` de la tabla son lo que mide cada
  molde. Banco antes/despues en `docs/banco-cadera-largos-2026-12-24.md`: los 121 casos de la matriz
  miden lo que declaran, desvio 0,00.
- **Por que la cadera se mide desde la linea central y no desde el borde mas salido:** la curva del
  tiro de la espalda del pantalon sobresale hacia adentro de la pieza a la altura de la cadera; el
  contorno entero de la espalda mide 27,8 cm en el talle M contra los 26,5 que le tocan, y sumarlo
  daba 106,6 cm de cadera en vez de 104. La tela que da la vuelta al cuerpo se mide del centro al
  costado, que es como se traza el bloque.
- **Hallazgo que el objetivo dejo a la vista (short):** el short dibuja el bajo a `tiro + largo`, no
  a `largo`. Un short pedido con largo 45 mide 71,7 cm de cintura al bajo en el talle M, cuando el
  chat dice "45 cm de cintura al bajo" (D079 dice lo mismo). No se arregla moviendo el bajo: con el
  bajo a 45 el bloque del pantalon no cierra en ninguno de los siete talles (la entrepierna queda
  hasta 3,3 cm mas larga atras y el costado hasta 1,2, y ninguna rodilla de espalda lo arregla,
  probado con rodilla de espalda de -4 a +4 y con la linea de rodilla de 1 a 10 cm bajo el tiro). El
  short necesita su propio trazado de pierna corta; queda como deuda, con el numero medido en el
  banco y el objetivo declarando lo que el molde dibuja, no lo que el chat promete.
- **Hallazgo del pantalon:** el `largo` del pedido se ignoraba en la API (solo lo usaba el chat,
  convirtiendolo en `cintura_al_suelo`), asi que un pedido de 95 cm devolvia el largo del talle. Ahora
  manda sobre la medida del cuerpo, y el caso "pantalon largo 95" de la matriz cambia el molde de
  verdad.
- **Alternativas:** (a) medir el contorno entero de cada pieza a la altura de la cadera: cuenta la
  curva del tiro y da 2,6 cm de mas; (b) dejar la cadera en `meta` y controlarla solo en un test por
  familia: no cubre las 121 combinaciones y no dice nada de los moldes que arma el chat; (c) mover el
  bajo del short a `largo` sin tocar el trazado: deja los siete talles sin molde cortable.
- **El aviso del vestido decia un numero que no se sostiene:** "Largo midi: 65 cm" cuando los 65 son
  de la falda y el vestido entero mide 106,6 cm en el talle M. Ahora dice "Falda midi: 65 cm de
  cintura al bajo", y lo mismo el largo pedido en cm. La pollera conserva "Largo", que ahi si es la
  prenda entera.
- **Consecuencia:** tests en `tests/test_corte_objetivos.py` (los tres modos, los siete talles por
  familia, el pantalon con largo pedido, el short declarando lo que dibuja, la matriz exigiendo los
  objetivos) y el del chat del vestido actualizado. La tabla de `docs/matriz-cortabilidad.md` suma las
  dos columnas. Nada cambia de forma: los objetivos no tocan la geometria, solo la miden; el unico
  molde que cambia es el pantalon cuando se le pide un largo, que antes se ignoraba.

## D110 - Cada borde cosido lleva un pique en su medio (25-dic-2026)

- **Contexto:** el molde traia dos piques (la cadera de la pollera, la rodilla del pantalon) y
  nada mas. Un taller que corta y cose no tiene donde casar las dos piezas de una costura: el
  hombro, la sisa, la cintura y el bajo se cosen adivinando y la costura se corre. Una ficha
  tecnica sin piques tampoco se puede usar.
- **Decision:** `engine/corte/piques.py` agrega, en cada pieza, un pique en el medio de cada borde
  cosido (agrupando los segmentos consecutivos con el mismo borde y el mismo estado, cosido o
  libre). Como el borde de una pieza y el de su companera se cosen enteros, los dos medios se
  encuentran al coser. Ademas, cada pieza con dobladillo lleva un pique en el medio del bajo. Los
  piques del trazado (cadera, rodilla) se conservan y no se duplican a menos de 0,3 cm. Las
  costuras de una pieza contra su espejo no llevan pique: los dos lados son el mismo borde.
- **Por que en el medio del borde y no en fracciones de la costura:** la costura de la cintura, por
  ejemplo, tiene dos tramos (trasera y delantera) y el medio de la costura cae justo en el borde
  entre los dos, que es un vertice y no una marca util. El medio de cada borde es lo que se marca en
  un molde real y lo que el que cose usa para repartir el largo.
- **Alternativas:** (a) piques por fraccion del recorrido de cada costura (1/4, 1/2, 3/4): en las
  costuras de dos tramos la marca cae en el vertice; (b) piques solo en los extremos: los extremos
  son esquinas y ya se ven; (c) dejarlo para la ficha tecnica: el molde se imprime y se corta sin
  ficha a mano.
- **Consecuencia:** la pollera pasa de 2 piques a 14 (7 por panel mas la cinturilla), el pantalon a
  17, la remera a 16, el vestido a 32 y el buzo a 16; el dibujo (SVG, PDF y plotter) los traza como
  marcas que cruzan el margen. Tests en `tests/test_corte_piques.py`: cada pique cae sobre el
  contorno, cada borde cosido tiene el suyo en el medio (medido desde las dos puntas del borde, sin
  repetir la cuenta del motor), las dos piezas de cada costura llevan marca y el bajo tiene la suya.
  El test de margenes se actualizo: ahora hay un pique dibujado por cada pique del molde.

## D111 - La curva de talles pasa a ser comercial y va como dato (25-dic-2026)

- **Contexto:** la tabla del motor subia 10 cm de busto por talle (Craft Yarn Council: 74 a 134 en
  siete talles, 60 cm de recorrido). Una curva comercial sube 4 a 6. Leo eligio la comercial: siete
  etiquetas, XS a 3XL, con una ventana mas angosta.
- **Decision:** la curva vive en un archivo de datos, `engine/curvas/talles-en-13402-3-mujer.json`
  (etiqueta, medidas del cuerpo en cm, incrementos y fuente), y `CURVA_TALLES` elige cual se usa:
  vacio o `comercial` = el archivo por defecto, `motor` = la tabla vieja intacta
  (`BODY_SIZES_MOTOR`, para las fichas y los moldes ya generados), cualquier otra cosa = la ruta de
  un archivo propio de la marca. `cargar_curva` valida que las etiquetas sean las del motor y que
  busto, cintura y cadera crezcan: un archivo con un talle salteado no carga.
- **La tabla:** siete tallas consecutivas de la EN 13402-3 (mujer, drop -16) desde busto 84: XS 84,
  S 88, M 92, L 96, XL 100, 2XL 104, 3XL 110, con cintura 68 a 94 y cadera 92 a 117 (paso 4 hasta
  104 de busto y 6 en el ultimo salto, como la norma lo define). OJO: la tabla se leyo de una
  transcripcion secundaria que cita la norma (la entrada de Wikipedia sobre la EN 13402, consultada
  el 25-dic-2026), no del texto publicado, que es de pago. Queda escrito al lado de la tabla.
- **Que cambia en la M:** busto 94 a 92, cintura 76 y cadera 100 iguales. O sea que en la M cambian
  remera, buzo y vestido (el ancho de pecho, la sisa y el hombro bajan con el busto) y no cambian
  pollera ni pantalon. En los extremos cambia todo: la XS pasa de busto 74 a 84 y la 3XL de 134 a
  110.
- **Alternativas:** (a) la ventana desde 80 (M en 88): movia la M 6 cm sin ganar rango comercial;
  (b) mantener el rango 74-134 con la curva de la norma: hacen falta 13 a 16 etiquetas y cambia el
  vocabulario de talles de la web y del chat; (c) cambiar solo el paso dejando el rango: la norma
  fija las dos cosas juntas.
- **Consecuencia:** los moldes por talle salen con otro cuerpo y los golden que fijan numeros de la
  M del motor hay que actualizarlos con banco. Pendiente en esta rama: `test_remera_golden_m`,
  `test_la_remera_con_mapa_mide_lo_mismo` y los dos de `test_ffbrc_remera` que comparan contra
  `docs/costuras-referencia.md` (esa tabla tambien hay que regenerarla con la curva nueva).

## D112 - Los piques cubren las dos caras de cada costura y viajan al `.ffbrc` (27-dic-2026)

- **Contexto:** D110 dejo un pique en el medio de cada borde cosido, pero agrupando por
  etiqueta de borde. En las bandas (cinturilla, rib, puno) el lado largo que se cose a la
  cintura y la punta de 8 cm que se cose al otro extremo de la misma banda son el mismo
  borde con dos costuras distintas: el medio del grupo caia sobre la punta y el lado largo
  quedaba sin marca. La ficha tecnica lo detecto como costura sin pique de un lado. Ademas
  el `.ffbrc` escribia `notches: []` en todos los paneles aunque el molde los tuviera.
- **Decision:** ademas de la regla de D110, cada tramo que una costura declara lleva su
  pique en el medio (`piques_de_costuras`), y `con_piques` se aplica al final del armado
  del molde en `_armar_corte`, cuando ya estan todas las costuras (el short agrega el centro
  despues de trazar sobre el pantalon). El `.ffbrc` ubica cada pique en el panel leyendo su
  tramo y fraccion en el molde y evaluando el contorno del panel en ese punto, asi vale igual
  para el panel espejado que para el al pieza al doblez.
- **Por que:** una costura con pique de un solo lado se sigue casando a ojo, que es lo que el
  pique viene a evitar. Y un molde que marca piques que el archivo no lleva deja al taller en
  la misma situacion.
- **Alternativas:** (a) poner los piques a mano por familia: se desincroniza en cuanto cambia
  un trazado; (b) exportar los piques en el marco de la pieza sin mirar el panel: en el panel
  espejado y en el del doblez caen fuera del contorno (medido: hasta 318 mm de error).
- **Consecuencia:** las seis familias quedan con pique en los dos lados de cada costura (lo
  verifica `tests/test_piques_ffbrc.py`, el mismo criterio que usa la ficha) y el archivo
  lleva los piques en el marco de cada panel (remera 26, buzo 38, vestido 55, pollera 27,
  pantalon 33, short 32 en el talle M). En el PDF se ven como marcas que cruzan el margen.

## D113 - Los piques y las costuras del `.ffbrc` van 1-based y el archivo lo declara (27-dic-2026)

- **Contexto:** el motor de 3D pide los piques anclados por tramo y fraccion para poder
  casar los dos lados de una costura, con un `id` comun. La muestra del formato traia un
  desacuerdo de base: la lectura geometrica de la muestra (los dos lados de una costura
  tienen que medir lo mismo) da 2,3 mm de diferencia mediana leyendola 0-based y 274 mm
  leyendola 1-based. La muestra, entonces, es 0-based, y no sirve como referencia de 1-based.
- **Decision:** el motor escribe **1-based** sobre los tramos entre nodos consecutivos del
  contorno del panel, para las costuras y para los piques, y lo declara en `garment.json`
  con `segment_base: 1`. La ausencia del campo significa 0: los archivos viejos (la muestra y
  los `vestido_v1..v8` del carril 3D) se leen asi y `leer()` los convierte al entrar, sin
  tocarlos. Una base que no sea 0 ni 1 se rechaza (`FormatoDesconocido`), no se adivina.
- **Por que:** un corrimiento de una arista no falla nada: el pique o la costura caen al lado
  y el motor lo cose igual. El campo es lo unico que hace visible la diferencia.
- **Alternativas:** (a) seguir en 0-based como la muestra: el carril 3D ya escribio su malla
  0-based, pero su docstring dice 1-based, asi que el desacuerdo seguiria; (b) que el lector
  adivine por rango de indices: hay archivos donde los dos rangos son validos.
- **Consecuencia:** `id` por costura empareja los dos lados; los piques que no vienen de una
  costura (cadera, rodilla, medio del bajo) llevan id desde 1000, asi un pique suelto se
  distingue de uno de costura. Los dos tests de `.ffbrc` que asumian tramos 0-based pasan a
  la convencion nueva con el comentario del por que.

## D114 - El ancho de espalda sale de la formula, y la marca puede pisarlo (28-dic-2026)

- **Contexto:** D111 cambio la curva de talles y con ella el ancho de espalda de la M paso de
  40 a 35,4 cm. La revision pregunto de donde salia cada numero. El 40 era un valor de trabajo
  puesto a mano en `BODY_SIZES_MOTOR`, sin fuente publicada; el 35,4 sale de la formula de
  estimacion de gedwoods que ya estaba en `docs/fuentes.md`: `espalda = 34,4 + 0,25*(busto-88)`,
  con busto 92. La EN 13402-3 solo fija busto, cintura y cadera.
- **Decision:** va la formula. Un valor con origen citable le gana a un valor sin origen en una
  herramienta que vende moldes. El ancho de espalda, el cuello y la sisa no se guardan como
  numeros sueltos en la curva por defecto: se derivan del busto. Si una marca quiere su propia
  medida, la pone en su archivo de curva y esa manda.
- **Por que:** dos copias del mismo numero (una en la tabla, otra en la formula) se separan con
  el tiempo, y la que queda escondida es la que nadie puede explicar. Con la formula sola, el
  dia que alguien pregunte por que la M tiene 35,4 la respuesta esta escrita.
- **Alternativas:** (a) dejar el 40: no hay con que defenderlo; (b) guardar los tres valores en
  la curva y no derivar nunca: la marca no puede pisar uno sin editar siete filas a mano.
- **Consecuencia:** las formulas viven en `engine/estimaciones.py`, sin dependencias, y las usan
  el motor de corte y el de tejido. La curva por defecto ya no trae `cuello`, `espalda` ni
  `sisa`. Los valores de la M no se movieron con este cambio (35,4 / 38 / 21,4): es la misma
  cuenta, ahora en un solo lugar.

## D115 - La copa de la manga va mas larga que la sisa (28-dic-2026)

- **Contexto:** medido sobre los moldes, la copa de la manga medía exactamente lo mismo que la
  sisa de la espalda mas la delantera, en los tres moldes con manga encajada (remera, buzo,
  vestido) y en todos los talles: diferencia 0,00 cm. En una prenda real es al reves: la copa
  va mas larga y esa diferencia es la holgura que se reparte al coser. Con la copa igual a la
  sisa, la manga no cubre la sisa sin estirar la tela.
- **Decision:** la copa se traza 2 cm mas larga que la sisa entera (1 cm por lado) en tejido
  de punto, repartidos mitad y mitad entre la mitad de espalda y la de delantera. En tejido
  plano serian 3 a 4 cm.
- **Por que:** la holgura de copa no es un adorno: es lo que permite coser una copa curva en
  una sisa curva sin fruncir ni estirar. Ponerla en cero deja la manga corta por construccion.
- **Alternativas:** (a) dejar la copa igual a la sisa y compensar estirando al coser: la tela
  no da 2 cm en una sisa; (b) dar la holgura solo al total y no por lado: la mitad de la
  espalda se iba a la sisa delantera (el problema que arreglo D074).
- **Consecuencia:** `cap_con_holgura` reparte la holgura y la usan los tres moldes. El
  verificador controla `copa_menos_sisa` entre 1,5 y 3 cm, y un test lo fija por familia y
  talle.

## D116 - El ancho de la manga sale del brazo, no del largo de copa (28-dic-2026)

- **Contexto:** al agregar la holgura de copa (D115), el ancho del tubo se movio 1,24 cm por
  mitad. La causa: `_draft_sleeve` resolvia el ancho por biseccion sobre el largo de copa, o
  sea que la manga se medía contra la copa y no contra el brazo. Ademas `MedidasCuerpo` no
  llevaba el contorno de brazo, asi que el trazado no podia verlo.
- **Decision:** el contorno del tubo es el contorno de brazo mas 3 cm de holgura. El largo de
  copa lo resuelve la altura de copa: se mantiene 0,58 de la sisa mientras alcance y, si el
  tubo es ancho, la altura baja lo justo para que la copa entre en la sisa con su holgura.
- **Por que:** una manga se mide contra el brazo. Si el ancho sale de la copa, cualquier
  cambio en la sisa o en la holgura de copa ensancha la manga sin que nadie lo haya pedido, y
  el error crece con el talle (daba 3,98 cm de holgura en la XS y 2,37 en la 3XL).
- **Alternativas:** (a) dejar el ancho derivado de la copa: la manga cambia de ancho por un
  motivo que no es el brazo; (b) bajar la altura de copa para disimular el ensanche: es tapar
  el numero en vez de arreglar la construccion.
- **Consecuencia:** `MedidasCuerpo` lleva `brazo` (tabla o medida real) y, si la persona da
  su busto, se deriva del busto con la recta de la tabla. La holgura de copa queda en 2 cm
  exactos en todos los talles y la manga mide brazo + 3 cm. Un test fija las dos cosas por
  familia y talle.

## D117 - El lazo del margen cero se mide por largo y se saca (28-dic-2026)

- **Contexto:** un pedido con `margen_costura=0.0` (remera M) se caia con
  `linea_cruzada: manga: el contorno de corte se cruza consigo mismo`. No era el control
  leyendo mal un contorno coincidente: el contorno de corte no coincide con el de costura
  (desvio medio 1,04 cm, maximo 3,0 del dobladillo), y tenia un cruce real de 0,07 cm en la
  axila, donde el borde de la copa lleva margen de curva y el costado de la manga va a cero.
- **Decision:** `_quitar_lazos` decide que tramo es el lazo por LARGO de arco y no por
  distancia de indices, y cuando el lazo cruza el cierre del poligono saca el tramo que pasa
  por el indice 0. Antes, con el lazo en la axila, los dos indices estaban a media vuelta del
  poligono (18 y 1279) y el lazo quedaba.
- **Por que:** el defecto era del motor, no del control: un contorno de corte con un lazo de
  0,07 cm es un contorno que se cruza consigo mismo, y el control hacia bien en rechazarlo.
- **Alternativas:** (a) tolerar cruces menores a 1 mm en el control: tapa el sintoma y deja
  el lazo en el PDF y en el corte; (b) no permitir margen 0 en los bordes de costura: le saca
  al usuario un pedido razonable (cortar sin margen en un costado).
- **Consecuencia:** las seis familias por XS, M y 3XL arman con margen 0 sin error, el
  contorno conserva sus puntos (no se colapsa) y el margen sigue donde corresponde (3 cm de
  dobladillo en la manga). Test en `tests/test_corte_margenes.py`.
