# Fuentes de convenciones de tejido

Cada convencion usada por el motor se documenta aca. Lo que no tiene fuente
publica verificada se marca **ASUNCION**.

## Densidad por grosor de hilo

- **Fuente:** Craft Yarn Council, *Standard Yarn Weight System* (rangos de
  muestra por categoria de hilo).
- **Uso:** `engine/gauge.py` toma el punto medio de cada rango, expresado en
  puntos y vueltas por 10 cm. Son valores de referencia editables por la
  persona; no reemplazan la muestra real.
- **Valores:** lace 36/48, fingering 30/40, sport 24/32, dk 22/30,
  worsted 18/24, bulky 14/18, super bulky 9/12.

## Densidad de crochet, agujas y ganchillos

- **Fuente:** Craft Yarn Council, *Standard Yarn Weight System*
  (<https://www.craftyarncouncil.com/standards/yarn-weight-system>,
  verificado el 2026-11-11). Rangos de punto bajo por 4 in y tamanos de aguja
  y ganchillo por categoria.
- **Uso:** `engine/gauge.py` (`CROCHET_SC_PER_10CM`, punto medio del rango) y
  `engine/materials.py` (aguja/ganchillo cerca del punto medio del rango).
  Los patrones de crochet sin muestra medida usan esta referencia y no la de
  dos agujas.
- **ASUNCION:** CYC no publica vueltas. Alto y ancho relativos al punto bajo:
  pb 1,0 x 1,1; pma 0,95 x 0,75; pa 0,9 x 0,55. Lace (publicado en pa) se
  toma como 32 pb.

## Tabla de talles

- **Fuente de los rangos:** Craft Yarn Council, *Standard Body Measurements*
  (contornos de pecho/cintura/cadera por talle).
- **Uso:** `engine/sizes.py` usa puntos medios redondeados de esos rangos.
- **ASUNCION:** largos de cuerpo, largo de manga, contorno de brazo, cuello y
  espalda son valores intermedios de trabajo, no una tabla publicada.

## Holgura (ease)

- **ASUNCION:** entallado -2 cm, regular +6 cm, holgado +12 cm, muy holgado
  +20 cm sobre el contorno de pecho.
- **Motivo:** son valores habituales en patronaje de punto, pero no se
  verificaron contra una fuente unica. La persona puede sobrescribirlos con
  `PatternParams.ease_cm`.

## Abreviaturas y nombres de puntos

- **Fuente:** convenciones habituales de tejido a dos agujas y crochet en
  espanol e ingles (der/rev, k/p, pb/sc, pa/dc, etc.).
- **Uso:** `engine/i18n/es.py` y `engine/i18n/en.py`, con variante
  principiante (nombres completos) y experta (abreviaturas).

## Formulas de reparto de aumentos y disminuciones

- **ASUNCION documentada:** `engine/distribution.py`. Grupos lo mas parejos
  posible (diferencia maxima 1), resto repartido desde el centro hacia afuera,
  aumentos simetricos M1L/M1R. Es un algoritmo propio, deterministico y
  testeado, no una formula publicada.

## Construcciones

- Raglan top-down: reparto de canesu en 30 % espalda, 30 % delantero, 20 % por
  manga (ASUNCION), linea de raglan de 1 punto, 8 aumentos cada dos vueltas.
  **ASUNCION:** canesu compuesto (aumentos de cuerpo y manga pueden separarse),
  4 cm de axila, 4 cm de holgura de brazo, 4 cm de ruedo/puno, 3 cm de cuello
  (8 cm en cuello alto), mangas corta/tres cuartos/larga; si el canesu estandar
  no deja lugar para la manga pedida, se aumenta en cada vuelta. Sin mangas se
  rechaza (familia chaleco). Ver `DECISIONS.md` D010.
- Hombro caido: mangas rectangulares, sisa recta, sin copa (ASUNCION de
  proporcion: largo de sisa = 18-24 % del contorno de pecho).
- Canesu circular: profundidad objetivo = sisa de la tabla + 4 cm; para manga
  corta se reduce para que entren copa y puno (ASUNCION).
- Manga encajada (construccion clasica de abajo hacia arriba): la sisa quita
  por lado la diferencia entre el medio contorno y el ancho de espalda de la
  tabla; **ASUNCION:** 40 % se cierra al inicio de las 2 hileras siguientes y
  el resto con 1 disminucion por lado en hileras del LD; luego recto hasta la
  profundidad de sisa. Copa: mismo cierre, disminuciones en hileras del LD,
  2 pts cerrados al inicio de 4 hileras y cierre del resto; alto de copa =
  65 % de la sisa (**ASUNCION**). Escote recto (los pts centrales quedan
  libres al coser los hombros).
- Piezas planas: cuerpo, mangas, cuello y tapas de botones rectangulares; sin
  forma de sisa, escote ni ojales en esta version (ASUNCION).
- Gorro: 10 % de holgura negativa sobre el contorno de cabeza y corona con
  4 disminuciones por vuelta hasta 4 puntos (ASUNCION). El contorno de cabeza
  por talle es una ASUNCION.
- Bufanda, chal y manta: dimensiones rectangulares por defecto (25x180,
  60x180 y 100x120 cm) editables por `dimensiones_cm` (ASUNCION).
- Mitones: piezas planas de mano y pulgar, sin dedos individuales (ASUNCION).
- Medias: tubo con puno, pierna, pie y puntera; sin talon en esta version
  (ASUNCION).
- Amigurumi (juguete en piezas, `engine/garments/toy.py`): en crochet, anillo
  magico de 6 pb, espiral sin punto enano y +/-6 pts por vuelta (la
  convencion amigurumi: un circulo plano de pb crece 6 pts por vuelta). Con
  dos agujas, cada pieza en plano y en jersey desde 8 pts montados, +/-8 pts
  por hilera del derecho con kfb y 2pjd, extremos fruncidos y costura con
  punto colchonero. ASUNCIONES (D033): proporciones de las plantillas (cabeza
  0,52 x la altura sentado, cuerpo 0,38, etc.), altura por defecto segun el
  grosor (10-40 cm), tejido apretado (pb x 1,25 y jersey x 1,15 sobre la tabla
  CYC, con ganchillo/agujas mas finos: DK 3 mm / 3,25 mm), 8 aumentos por
  hilera en agujas (cerca del circulo plano en jersey: 2 pi x pts/cm /
  hileras/cm x 2 ~ 9), posicion de ojos (56 % del alto de la cabeza),
  orejas, brazos y piernas, y tamano de ojos de seguridad (~1 mm por cm de
  cabeza).

Todas las ASUNCIONES estan registradas tambien en `DECISIONS.md`.

## Granny square clasico

- **Construccion:** granny square tradicional en redondo: vuelta 1 con
  4 grupos de 3 pa separados por 2 cad en un anillo; cada vuelta siguiente
  teje (3 pa, 2 cad, 3 pa) en cada esquina y 3 pa en cada espacio de 1 cad.
  Es la construccion de dominio publico mas difundida en crochet.
- **Conteo:** vuelta n = 4n grupos (12n pa) y 4n + 4 cad. El simulador lo
  verifica como 16n + 4 puntos.
- **ASUNCION:** cada vuelta agrega el alto de una vuelta de pa a cada lado del
  cuadrado (lado = 2 x vueltas x alto de pa). El anillo se considera absorbido
  en la primera vuelta.

## Paneles de textura en el cuerpo

- **Uso:** `engine/garments/panels.py`. Trenzas, calados, bodoques y nido de
  abeja vistos en la foto se tejen como un panel centrado en la espalda y el
  delantero del cuerpo (raglán y canesú circular), con 2 pts rev de borde y,
  en trenzas, 2 rev entre columnas. El panel ocupa cerca del 40 % del ancho
  de cada parte.
- **Redondo:** las hileras del revés de la versión plana se tejen con el
  punto contrario y en orden inverso (convención estándar).
- **Compensación del ancho:** no se usa una regla genérica (no hay una fuente
  confiable de cuánto cierra cada trenza). Si la persona mide el ancho de
  una repetición del gráfico en su muestra (`params.panel_motivo_cm`), el
  panel de W pts equivale a E pts de jersey y se agregan W − E pts junto al
  panel al empezar, que se quitan antes del borde, la sisa recta final o el
  escote. Sin ese dato no se compensa y el patrón lo avisa. Si el motivo no
  cierra (calados), no se compensa.
- El canesú y las mangas quedan en jersey.

## Elasticos y jersey en plano

- La hilera del reves se teje "como se presentan los puntos": vista desde el
  LD (invertida y con der <-> rev) coincide con la del LD. Test:
  `tests/test_catalog.py::test_flat_ribs_keep_their_columns`. Antes los
  elasticos 1x1, 2x2 y 3x1 en plano tejian arroz o damero.

## Escote redondo en piezas planas

- **Uso:** `engine/garments/rows.py` (`plan_crew_neck`, `neck_sections`) en
  manga encajada, hombro caído y chaleco. Se cierran los pts centrales del
  delantero y cada hombro se teje por separado, disminuyendo 1 pt del lado
  del escote en las hileras del LD hasta los pts de hombro de la espalda (el
  simulador verifica la unión).
- **ASUNCION:** 7 cm de profundidad; 20 % del ancho del escote se disminuye
  por lado; la tira levanta todos los pts cerrados y 3 de cada 4 hileras de
  los costados del escote. La espalda termina recta. Si hay panel de
  textura, termina en el escote (los pts centrales se cierran).

## Calidad de la foto (vision/quality.py)

- **ASUNCION:** umbrales a ojo sobre fotos de celular: lado menor < 480 px
  (poca resolución), varianza del laplaciano < 40 a 512 px (desenfocada),
  brillo medio < 55 (oscura) o > 215 (muy clara). Solo avisan; no deciden.

## Prendas de crochet en rectángulos

- **ASUNCION:** punto base medio punto alto si la foto no muestra otro;
  abertura de cuello barco = 65 % del contorno de cuello (mínimo 24 cm);
  mangas rectas con 6 cm de holgura sobre el brazo. Gorro: 92 % del
  contorno de cabeza; coronilla plana con aumentos por vuelta =
  2π × alto de vuelta × pts/cm (da 6 en pb, 8 en mpa, 12 en pa, valores
  clásicos de círculo plano).

## Escote del cárdigan

- **ASUNCION:** la V empieza a la altura de la sisa del talle y baja la
  mitad del escote de la espalda por delantero; el redondo usa los mismos
  7 cm y 20 % del escote redondo en piezas.

## Guardas de jacquard del canesú (engine/colorwork.py)

- Motivos geométricos originales definidos por reglas en código (damero,
  puntitos, crucecitas, zigzag, rombos, abetos, estrellas de 8 puntas por
  simetría); no se copió ningún gráfico publicado.
- **ASUNCION:** flote máximo de 5 puntos (límite habitual recomendado para
  jacquard en prendas); los tramos más largos se cortan con un punto del otro
  color en el medio.
- **ASUNCION:** disposición de las guardas (borde después del último aumento,
  guarda principal en el tramo anterior, guardas chicas más arriba) y una
  vuelta lisa antes y después de cada guarda.
- **ASUNCION:** metraje del contraste = puntos de contraste + un tercio de
  punto por cada punto de flote.

## Motivos radiales de crochet (engine/garments/motif.py)

- Círculo plano: puntos por vuelta = 2π × radio / ancho de punto, la misma
  regla que da los aumentos clásicos (6 por vuelta en pb).
- **ASUNCION:** alto relativo al pb de referencia: pad 0,40, puff 0,65 (pb,
  mpa y pa como en `engine/gauge.py`). Vuelta que cuadra: esquina de
  (2 pad, 2 cad, 2 pad) en un pt y lados escalonados pad/pa/mpa/pb (12 %
  de cada uno); después, esquinas de 2 cad. En la parte cuadrada, los puntos
  calados se tejen como pa.

## Terminología en francés, alemán e italiano (engine/i18n/fr.py, de.py, it.py)

Abreviaturas y términos tal como aparecen en patrones publicados en cada idioma. ASUNCIÓN: las traducciones las hizo un agente a partir de convenciones conocidas; falta revisión de una tejedora nativa de cada idioma.
- DROPS Design (patrones y glosarios en fr/de/it): https://www.garnstudio.com/
- Wikipedia FR, "Glossaire du tricot": https://fr.wikipedia.org/wiki/Glossaire_du_tricot
- Wikipedia IT, "Lavoro a maglia" y "Uncinetto": https://it.wikipedia.org/wiki/Lavoro_a_maglia
- Craft Yarn Council, abreviaturas internacionales que se conservan (ssk, m1l/m1r, kfb): https://www.craftyarncouncil.com/standards/knitting-abbreviations
- DROPS, diccionario de tejido alemán: https://www.garnstudio.com/dictionary.php?lang=de
- für Sie, "Strickschrift lesen" (símbolos y abreviaturas en alemán): https://www.fuersie.de/stricken/strickschrift-lesen-das-bedeuten-die-zeichen-122.html

## Hogar (engine/garments/home.py)

Construcciones habituales de patrones publicados de hogar (posavasos,
individuales, agarraderas, fundas, canastos): círculo plano desde un anillo,
óvalo alrededor de una cadena, rectángulo en hileras, base + paredes con una
vuelta por la hebra de atrás (crochet) o una vuelta al revés (agujas). Las
fundas de mate y termo son muy comunes en Argentina y Uruguay (catálogo de
Mendoza en docs/investigacion-2026-11.md). No se copió ningún patrón.

- Círculo plano de crochet: aumentos por vuelta = 2π × alto de vuelta ×
  pts/cm (la regla de los motivos: 6 en pb, 8 en mpa, 12 en pa). **ASUNCION:**
  en las vueltas pares los aumentos se corren medio tramo (convención habitual
  para que el círculo no quede hexagonal; sin fuente verificada en esta sesión).
- Círculo de agujas desde el centro: 8 gajos, aumentos repartidos parejo en las
  vueltas (como el círculo de los juguetes); 2 vueltas finales en punto bobo.
- Óvalo de crochet: cadena = largo − ancho (en pts) + 2; en la primera vuelta
  cada cadena de los extremos recibe la mitad de los aumentos de un círculo
  (3 en pb, 4 en mpa, 6 en pa) y después cada extremo suma esos mismos
  aumentos por vuelta (medio círculo); los lados rectos van sin aumentos.
- **ASUNCION:** punto bobo con 2 hileras (un lomo) por cada punto de ancho
  (el lomo es casi cuadrado; es lo que hace funcionar los cuadrados en
  inglete). Se usa para piezas planas, alfombras rectangulares y la correa.
- **ASUNCION:** canasto y agarradera se tejen apretados como los juguetes
  (pb × 1,25 o jersey × 1,15, ganchillo/agujas de `engine/garments/toy.py`).
- **ASUNCION:** medidas por defecto. Posavasos 10 cm; individual 45 × 32 cm
  (35 cm redondo); agarradera 20 cm (doble capa + presilla de 6 cm); paño 25 cm;
  carpetita 30 cm; alfombra 60 cm redonda o 90 × 60 cm; almohadón de 40 × 40 cm
  (50 × 30 rectangular), funda 2 cm más chica que el relleno y espalda en sobre
  de dos mitades del 60 % del alto (se superponen 20 %) con 3 cm de elástico
  1x1; canasto de 20 cm de diámetro (25 × 18 cm rectangular) y 15 cm de alto,
  asas de 8 cm a 2,5 cm del borde desde 12 cm de alto.
- **ASUNCION:** objetos de las fundas. Mate de calabaza o camionero: 8 cm de
  panza, 9 cm a cubrir, boca de 6,5 cm (el tercio de arriba se cierra hacia la
  boca); termo de 1 l: 9 cm × 25 cm de cuerpo, correa de 100 cm × 2,5 cm;
  vaso: 8 × 9,5 cm; botella: 7 × 18 cm; celular 7,5 × 15,5 × 1 cm; anteojos
  6,5 × 15,5 × 4 cm; cartuchera 20 × 9 × 3 cm; notebook de 13" 30,5 × 21,5 ×
  1,6 cm con solapa del 40 % del alto.
- **ASUNCION:** holgura de las fundas redondas: −5 % del contorno al crochet y
  −10 % en agujas (el punto estira más); bolsitas: +1 cm de ancho y de alto
  (notebook +2 cm de ancho), cartuchera sin holgura (sus medidas son las de la
  cartuchera).

# Fuentes de convenciones de corte y confeccion (tela plana)

Seccion agregada el 2026-12-06 con el motor de corte (`engine/corte/`).

## Bloques base de trazado

- **Fuente:** serie de trazados de gedwoods en BurdaStyle, adaptada de
  Winifred Aldrich, *Metric Pattern Cutting for Women's Wear*, 5a ed.,
  Blackwell, 2008:
  - Pollera: <http://www.burdastyle.com/techniques/drafting-the-basic-skirt>
    (PDF: <http://assets.burdastyle.com/pdf_files/assets/000/091/366/drafting-the-basic-skirt_original.pdf>, leido el 2026-12-06).
  - Pantalon: <http://www.burdastyle.com/techniques/constructing-the-basic-trouser-block>
    (PDF: <https://assets.burdastyle.com/pdf_files/assets/000/101/886/constructing-the-basic-trouser-block_original.pdf>, leido el 2026-12-06).
  - Corpino y manga (base de la remera): <http://www.burdastyle.com/techniques/constructing-the-basic-bodice-block>
    (PDF: <https://assets.burdastyle.com/pdf_files/assets/000/103/587/constructing-the-basic-bodice-block_original.pdf>)
    y <https://assets.burdastyle.com/pdf_files/assets/000/103/585/drafting-sleeve-for-basic-bodice-block_original.pdf>, leidos el 2026-12-06.
- **Uso:** las formulas de cada paso estan implementadas en
  `engine/corte/pollera.py`, `pantalon.py` y `remera.py` con la cita del
  paso en comentarios. Las operaciones manuales ("medir sobre la curva",
  "pivotar la regla") se computan de forma exacta (longitud de Bezier por
  subdivision, interseccion circulo-linea).

## Estimaciones de medidas (corte)

- **Fuente:** las tablas de estimacion del propio gedwoods: sisa =
  19,8 + 0,1*(busto - 76); nuca a cintura = 41 + 0,1*(busto - 88);
  cuello = 37 + 0,25*(busto - 88); hombro = 12,25 + 0,0625*(busto - 88);
  espalda = 34,4 + 0,25*(busto - 88); tiro = 0,175*cintura + 15,4;
  boca de pierna = 0,125*cintura + 13.
- **DECISION (D114, 28-dic-2026):** el ancho de espalda sale de la formula, no de un
  valor puesto a mano. La M de la curva comercial (busto 92) da **35,4 cm**:
  `34,4 + 0,25 * (92 - 88)`. Antes la tabla del motor traia 40 cm para la M, un numero de
  trabajo sin fuente; entre un valor sin origen y una formula citable, en una herramienta
  que vende moldes va la formula. La curva de una marca puede traer su propia `espalda`
  (y `cuello` y `sisa`) en su archivo: si el campo esta, se usa; si no, se deriva del
  busto. Lo mismo vale para el motor de tejido, que antes leia los tres valores de la
  tabla y ahora los deriva con las mismas formulas (`engine/estimaciones.py`).
- **ASUNCION:** cintura-cadera = 20 cm y cintura-suelo = 104 cm en todos
  los talles (gedwoods no publica estimacion; el PDF del pantalon dice
  explicitamente que cintura-suelo no conviene estimarla). Editables por
  la usuaria en `MedidasCuerpo`.

## Holguras de prenda (corte)

- Pollera: +3 cm en cadera (toda al panel trasero) y +1 cm en cintura,
  segun la fuente (pasos 1, 6, 7 y 15).
- Pantalon: +4 cm en cadera (+0,5 delantero, +1,5 espalda por lado) y
  +1 cm en cintura, segun la fuente (pasos 9, 12, 17 y 20).
- **Ancho de manga (D116):** el contorno del tubo es el contorno de brazo de la tabla
  mas 3 cm de holgura (2 a 4 cm es lo habitual en manga encajada de punto). El ancho
  sale del brazo y no del largo de copa: si saliera de la copa, una copa mas larga
  ensancharia la manga. Cuando la persona da su busto y no su brazo, el brazo se deriva
  del busto con la recta que pasa por los dos extremos de la tabla
  (`brazo = 28,3 + 0,2346 * (busto - 84)`), que reproduce los siete talles dentro de
  0,1 cm. El largo de copa lo resuelve la altura de copa: se mantiene 0,58 de la sisa
  mientras alcance y, si el tubo es ancho, baja lo justo para que la copa entre.
- **Holgura de copa (D115):** la copa de la manga va 2 cm mas larga que la sisa
  entera, 1 cm por lado, para tejido de punto; en tejido plano serian 3 a 4 cm. Esa
  diferencia es la que se reparte al coser. Si la copa mide igual que la sisa, la manga
  no cubre la sisa sin estirar la tela. Se controla con `copa_menos_sisa` en el
  verificador (rango 1,5 a 3 cm).
- **ASUNCION:** remera de punto: +8 cm en busto (horma clasica de
  camiseta); la fuente del corpino es para tela plana con pinzas y la
  remera las elimina.

## Decisiones propias de la remera (sin fuente directa)

Todas marcadas ASUNCION en `engine/corte/remera.py`: caida del escote
delantero (cuello/5 + 3), ancho extra de escote (+0,5), huecos de sisa
(2 cm espalda, 3 cm delantera), altura de copa 0,58*sisa, boca de manga
corta = biceps - 2, cuello de rib al 85 % del escote. La copa se ajusta
por calculo: su largo iguala la suma de sisas (biseccion determinista).

## Copa de la manga: cada mitad contra su sisa

- **Fuente:** la manga se traza con la copa resuelta por calculo contra la sisa
  (Aldrich: la copa mide la sisa mas el embebido; gedwoods: la copa se ajusta al
  contorno de sisa). La fuente no dice como repartir el embebido entre la mitad
  de la espalda y la de la delantera.
- **ASUNCION:** sin embebido (copa = sisa, tejido de punto), cada mitad de la
  copa mide exactamente su sisa: la de la espalda contra la sisa de la espalda y
  la de la delantera contra la de la delantera. El alto de copa (0,58 x sisa) y
  el biceps no cambian: cambia la forma de cada mitad (un parametro de
  "cuadradez" resuelto por biseccion), que es lo que hacia falta para que las
  dos mitades cerraran a la vez.
- Antes de esto la copa se ajustaba solo al total, y las mitades quedaban
  cruzadas ~0,5 cm: la mitad de la espalda se cosia a la sisa delantera. El
  total cerraba y el molde se veia bien, pero la manga se torcia al coser.
- **Nota de alcance:** la manga se dibuja con su grano vertical, en otro marco
  que el cuerpo, asi que la direccion de las cuerdas de la copa y de la sisa no
  es comparable; esas dos costuras se declaran con `compara_direccion=False` y se
  siguen controlando por largo y por forma.

## Formas de escote (remera y vestido)

La fuente (Aldrich, paso 8; gedwoods) traza **un solo** escote: redondo, con
caida cuello/5 + 3 en el delantero y cuello/5 + 0,5 de ancho extra. Las otras
tres formas son convenciones propias, marcadas ASUNCION en
`engine/corte/remera.py`:

- **en V:** el delantero baja en recta desde el punto de hombro hasta el
  centro, a la profundidad pedida (por defecto, la misma caida del redondo).
  Es un unico tramo recto entre los dos puntos de hombro.
- **cuadrado:** el delantero baja recto por el costado del escote hasta la
  profundidad y cruza recto hasta el centro: dos tramos (vertical y
  horizontal) y un vertice vivo. El ancho no cambia respecto del redondo.
- **barco:** se ensancha 2 cm por mitad sobre el ancho del redondo y la caida
  se reduce a 2 cm, en la espalda **y** en el delantero (si solo cambiara el
  delantero, la costura de hombro no cerraria). El ensanche tiene tope en
  10,5 cm de medio ancho para que en los talles grandes no se escape del
  rango de escote que acepta el verificador (5,5 a 11 cm).
- **redondo:** el de la fuente, sin cambios.

La profundidad se puede pedir en cm (`escote_cm`); si no se pide, cada forma
usa su valor por defecto. El rib del cuello mide el 85 % del contorno de escote
entero (2 x lo dibujado, que es media prenda), sea cual sea la forma, y el
escote se declara por borde
(`Borde(pieza, "cuello", ocurrencia)`), asi que el cuadrado entra en la misma
costura con sus dos tramos.

## Ubicacion de las pinzas de cintura (pollera)

- **Fuente:** gedwoods/BurdaStyle pone dos pinzas atras y una adelante en
  posiciones fijas (a 1/3 y 2/3 de la cintura trasera, y a 1/3 de la delantera).
  La fuente no plantea moverlas.
- **ASUNCION:** se ofrecen tres ubicaciones: `repartidas` (la fuente),
  `al_centro` (junto al centro de cada pieza) y `al_costado` (junto al costado).
  Las fracciones de cada una estan en `FRACCIONES_PINZAS`.
- **Compensacion del borde:** la cintura se dibuja con una curva que se arquea
  `DESVIO_CINTURA` cm en el punto medio de cada tramo. Con un desvio fijo, juntar
  las pinzas acorta los tramos y el mismo arqueo los alarga relativamente: la
  cintura sumaba hasta 0,8 cm de mas y se pasaba de la tolerancia (0,75). Ahora
  el desvio se escala con el largo del tramo (tope en `SPAN_DESVIO_CINTURA`), asi
  la cintura mide lo mismo con las pinzas donde sea (residuo medido ~0,08 cm).
- **Hilo:** la flecha va en el medio de la cintura, salvo que ese punto caiga
  dentro de una pinza; ahi se corre al medio del tramo libre mas ancho. No se
  mueve si no hace falta.

## Buzo de cuello redondo (corte)

- **Fuente:** el cuerpo es el mismo bloque de remera de punto de Aldrich/gedwoods
  (sin fuente nueva). Lo propio del buzo son las piezas de punto.
- **ASUNCION:** holgura de busto 14 cm (buzo holgado), largo 66 cm, manga 58 cm,
  alto de puno 7 cm (3,5 terminado, doblado), alto de cinturilla 8 cm (4
  terminada). La boca de la manga llega 6 cm mas ancha que la muneca y el puno la
  toma.
- **ASUNCION (estiramiento declarado):** el puno mide el 90 % de la boca de la
  manga y la cinturilla el 90 % del bajo del cuerpo. La diferencia no es un
  parecido: va declarada como embebido de la costura, que es lo que el verificador
  mide (`puno_manga`, `cinturilla_cuerpo`).
- **Sin capucha, a proposito:** una capucha no tiene fuente ni control de forma
  posible con lo que hay; seria la primera pieza que "verifica" sin que nada la
  controle (D076).

## Cintura elastica (pollera y pantalon)

- **ASUNCION:** el cuerpo se corta 12 cm mas ancho que la banda (fruncido 1,2) y
  se frunce sobre ella al coser. La banda mide la cintura de la persona (el
  elastico va adentro), se cierra en anillo y no lleva cruce de cierre.
- **Sin pinzas:** con elastico el fruncido reemplaza a las pinzas; el motor no
  las dibuja (forzar `pinzas="ninguna"`).
- **Pantalon:** la misma construccion. Ademas, con elastico el ancho de cintura de
  la espalda va derecho (sin la raiz que compensa la bajada de 2 cm de la fuente):
  asi el punto del costado cae donde el de la delantera y la costura cierra con el
  cuerpo fruncido.
- **Costado del pantalon (ASUNCION):** la espalda queda 0,3 cm mas larga por la
  cadera trasera; esa diferencia va declarada como embebido de la costura en vez
  de quedar tapada por la tolerancia.
- **Verificacion:** la medida objetivo pasa a ser la banda (el elastico manda en
  el calce) y la union cuerpo-banda se verifica como costura con el fruncido
  declarado como embebido (12 cm), igual que el punto del buzo. No se relajo
  ninguna tolerancia.

## Cinturilla (pollera y pantalon)

- **ASUNCION:** la cinturilla es un rectangulo de 8 cm (4 cm terminada,
  doblada al medio) con 3 cm de extension para el cruce del cierre. El largo
  sale de la cintura DIBUJADA de los paneles (que van a la mitad), no de la
  formula de la cintura: la cintura dibujada es curva y queda ~0,5 cm mas
  larga que el recto de la formula, y si la pieza se corta con la formula la
  union no cierra (D072). La pollera la traia desde el principio; el pantalon
  no la tenia y se agrego como pieza propia.
- **ASUNCION (ancho pedible):** el ancho terminado es un parametro de 2 a 8 cm
  (`cinturilla_cm`; la pieza se corta del doble y se dobla al medio, asi que su alto
  es 2 x el ancho). Por debajo de 2 cm no queda lugar para el doblez ni para la
  entretela; por encima de 8 deja de ser cinturilla y pasa a ser canesu. Fuera de
  ese rango el molde no lo traza: el chat lo deja en el limite y lo dice.
- **ASUNCION (cierre):** el cierre es de 18 cm en la pollera y 15 cm en el pantalon
  (`engine/corte/armado.py`). La cinturilla lo tapa desde la cintura hacia abajo: si
  del cierre quedan menos de 8 cm a la vista, el molde lo avisa y no alarga el cierre
  por su cuenta. Con 8 cm de banda en el pantalon quedan 7 cm: ahi avisa.
- **ASUNCION (elastica):** con cintura elastica la banda lleva la elastica adentro y
  no lleva cruce; menos de 3 cm terminada no deja lugar para la elastica y las dos
  costuras, y el molde lo avisa.
- La union se declara y se verifica (`cintura_cinturilla`): la cintura de los
  dos paneles contra el lado largo de la cinturilla, con `factor=2` (los
  paneles van a la mitad) y el cruce del cierre declarado como embebido
  (-3 cm). El borde alto de la cinturilla va al doblez y sus dos puntas son
  libres: el cierre se cruza con boton, no se cose borde contra borde.

## Aproximaciones de curva (corte)

- **ASUNCION:** donde la fuente dice "curvar levemente" o "desviar como
  maximo X cm", se usa una Bezier cubica que pasa por el desvio indicado
  (`curve_bulge` / `curve_through` en `engine/corte/trazado.py`). Las
  curvas de tiro pasan por el extremo de la diagonal de construccion, como
  indica la fuente, pero sin garantizar las tangentes exactas del trazado
  a mano.
- **ASUNCION:** tolerancias del verificador: costuras 0,5 cm; cintura de
  la pollera 0,75 cm (la cintura curva queda ~0,5 cm mas larga que el
  recto de la formula y se ajusta al coser).
- La espalda del pantalon queda construida con las holguras de la fuente
  (1 cm extra en rodilla y bajo); la verificacion midio diferencias
  delantera-espalda dentro de 0,5 cm en todos los talles, asi que no se
  declara embebido (D051).

## Margenes de costura y dobladillo (corte)

- **Fuente:** BurdaStyle, "All you need to know about seam allowances"
  (<https://www.burdastyle.com/seam-allowances>, leido el 2026-12-06):
  1,5 a 2 cm en costuras (costados, hombros, cintura, centro, mangas);
  1 a 1,5 cm en sisas, escotes, copas, vistas y cuellos; 2 a 5 cm en
  dobladillos. Valores elegidos: 1,5 / 1 / 3 cm
  (`ParametrosCorte.margen_costura/margen_curva/margen_dobladillo`).
  El borde cortado con la tela doblada (al hilo) no lleva margen.
- Los bloques de gedwoods se trazan SIN margen ("seam allowances must be
  added before this is a workable pattern", PDF de la pollera): por eso
  el margen se agrega al exportar y no al trazar.
- **ASUNCION:** los picos del margen de pinza siguen la geometria exacta
  de interseccion de offsets (cierran por debajo de la punta) y se
  recortan al coser; no se recortan en el patron.

## Impresion de patrones PDF a escala (corte)

- **Fuente:** Jalie, "How to assemble your print-at-home pattern"
  (<https://jalie.com/pages/how-to-print-and-assemble-a-pdf-pattern>,
  leido el 2026-12-06): verificar la escala midiendo el rectangulo de
  control antes de armar; imprimir al 100 % / tamano real; numerar las
  paginas segun el plano de armado; recortar los margenes superior e
  izquierdo y solapar los otros dos; armar por filas.
- **ASUNCION:** tile de 19 x 27,7 cm (A4 menos 1 cm de margen fisico por
  lado) y cuadrado de control de 5 x 5 cm (convencion habitual de
  patrones PDF caseros).

## Instrucciones de armado (engine/corte/armado.py)

- Orden de costura habitual (pinzas, costuras de centro y costados, cinturilla,
  dobladillo; en punto: hombros, cuello, mangas, costados) segun guias de
  costura basica; margenes de costura segun https://www.burdastyle.com/seam-allowances.
- **ASUNCION:** tela de 140 cm de ancho, doblada al medio, +10 cm de sobrante;
  cierre de 18 cm (pollera) y 15 cm (pantalon). El metraje es una estimacion.

## Controles de forma (remera)
- ASUNCION: altura de copa 0,58 x sisa; escote delantero sale horizontal del doblez y llega a
  90 grados al hombro; rangos de control (caida delantera 6-14 cm, trasera 1-3, ancho 5,5-11,
  pendiente de hombro 8-25 grados, flecha de sisa 1,5-4,5 cm, copa/sisa 0,45-0,70,
  profundidad de sisa 16-26 cm), tomados de bloques de remera estandar (Aldrich; BurdaStyle).

## Pollera de volados
- ASUNCION: fruncido 1,5 entre niveles (rango de control 1,3 a 2,0), alturas de nivel crecientes
  (1; 1,15; 1,3; 1,45), primer nivel del ancho de cadera + holgura, piezas partidas si pasan 135 cm.

## Pollera: regimen de cadera-cintura grande (agregado el 17-dic-2026)

- **Fuente:** gedwoods, *Drafting the Basic Skirt* (PDF citado arriba, leido
  el 17-dic-2026). Paso 7: la cintura trasera es cintura/4 + 4,25 cm, y
  **5,25 cm si la cintura es mas de 30 cm menor que la cadera**. Paso 15: la
  delantera es cintura/4 + 2,25 cm, y **2,75 cm** en el mismo caso. Pasos 10,
  12 y 18: las pinzas son de 2 cm de ancho y **pasan a 2,5 cm** con esa
  diferencia.
- **Lectura:** 5,25 = 2 x 2,5 (las dos pinzas traseras) + 0,25 (la parte de la
  holgura de cintura); 2,75 = 2,5 (la pinza delantera) + 0,25. O sea que el
  borde de cintura ya incluye las pinzas mas anchas: no se le suma nada aparte.
  El motor sumaba +1 cm (trasera) y +0,5 (delantera) ademas del ensanche de las
  pinzas, contando dos veces el mismo ensanche; la cintura salia 3,56 cm mas
  larga que el objetivo y el molde no cerraba en ningun cuerpo con cintura
  definida (ningun talle de la tabla llega a 30 cm de diferencia, por eso la
  rama no se habia visto). Corregido en D060.

## Altura y verticales (agregado el 18-dic-2026)

- **ASUNCION:** el motor estaba calibrado para una persona de 168 cm: nuca a cintura 41
  (formula de la fuente con busto 88) + cintura al piso 104 (supuesto propio) + 23 de cabeza y
  cuello. Con la altura de la persona, esas tres verticales se escalan por alto/168; el tiro
  conserva su formula (0,175 x cintura + 15,4) y no se escala. Si la persona da una vertical
  medida, esa gana.

## Manga larga del vestido (agregado el 18-dic-2026)

- **Fuente:** la copa y el ancho de biceps son los mismos del bloque de manga del corpiño
  (gedwoods/BurdaStyle, citado arriba): la copa se resuelve por calculo contra la sisa.
- **ASUNCION:** el puno de la manga larga mide la muneca del talle + 2 cm de holgura (tela de
  punto, para que pase la mano). Los lados bajan rectos del biceps al puno: sin curva de
  codo, que pide un trazado aparte.

- **ASUNCION (manga larga):** la curva de codo adelanta los lados 1,5 cm en la linea del codo,
  a 0,45 del tramo sobaco-puno (unos 33 cm del hombro en un brazo de 58).

## Pinza de codo de la manga larga (agregado el 19-dic-2026)

- **Fuente:** el recurso de manga de BurdaStyle citado arriba pide, para manga larga de tejido
  plano, una pinza en la linea del codo sobre el lado de la espalda. Es la misma pinza que usan
  los bloques de sastreria: cierra el excedente para que la manga doble sin tirar.
- **ASUNCION:** la boca mide 2,5 cm sobre el borde y el largo 8 cm desde el borde hasta la punta.
  Es la medida clasica de pinza de codo (2 a 3 cm de boca, 7 a 9 cm de largo); el motor usa el
  punto medio. La pinza se abre sobre el lado de la espalda (el izquierdo del trazo), a la altura
  del codo que ya usa la curva (`FRACCION_CODO` = 0,45 del tramo sobaco-puno).
- **Como se traza:** el lado se parte en la linea del codo con de Casteljau, asi el borde no se
  mueve; las dos patas van del borde a la punta, que cae adentro de la manga en la perpendicular
  al tramo entre las dos bocas. La pinza se declara como `Dart` de la pieza y sus dos patas se
  cosen entre si (costura `pinza_manga`), que es lo que da la forma del codo.
- **Margenes:** las patas se etiquetan como borde `pinza`, igual que las pinzas de cintura: el
  contorno de corte pasa recto por encima de la boca y la pinza se cose antes de cortar el margen
  (ver `margenes.py`).
- **Cuando se abre:** solo con manga larga (largo hombro-puno de 40 cm o mas). La manga corta de
  la remera y la del vestido no llevan pinza.

## Short (agregado el 19-dic-2026)

- **Fuente:** el mismo bloque de pantalon (gedwoods/BurdaStyle, "Constructing the Basic Trouser
  Block", adaptado de Aldrich, *Metric Pattern Cutting for Women's Wear*, 5a ed.). El short se traza
  sobre ese bloque; lo que cambia son tres parametros, no las formulas del tiro ni de la cadera.
- **ASUNCION (tiro):** el short se apoya 2 cm mas abajo que el pantalon (`TIRO_MAS_BAJO = 2`), que
  es lo habitual en un tiro bajo o al talle. La fuente no trae un bloque de short; el alto de tiro
  del pantalon menos 2 cm es la practica comun.
- **ASUNCION (boca):** la boca del short mide media circunferencia de muslo con 1,5 cm de holgura, y
  el muslo se aproxima como el 55 % del contorno de cadera (`MUSLO_SOBRE_CADERA = 0.55`). La fuente
  da la boca del pantalon desde la cintura porque termina en el tobillo; el short termina en el
  muslo, asi que la referencia es el muslo. Para el talle M da 29 cm de boca (58 cm de contorno).
- **ASUNCION (largo):** 45 cm de cintura al bajo por defecto (medio muslo). El largo es parametro
  (`largo`), de 32 a 58 cm en las etiquetas de catalogo.
- **Sin cierre:** con cintura elastica el short no lleva cierre; el borde delantero se declara como
  borde `centro` y no `bragueta`.

## Bolsillo de parche (agregado el 19-dic-2026)

- **Fuente:** construccion clasica de bolsillo de parche aplicado (Aldrich, *Metric Pattern Cutting
  for Women's Wear*, y el bloque de pantalon de BurdaStyle ya citado). El bolsillo no lleva costura
  de union: se aplica sobre la prenda y se pespuntea por tres lados, asi que el molde lo traza como
  pieza aparte y el verificador lo declara libre en vez de contarlo como costura.
- **ASUNCION (tamano):** 14 x 16 cm terminado. Es el bolsillo de parche habitual de pantalon y
  pollera; se puede pedir otro tamano por API, chat o web.
- **ASUNCION (borde de arriba):** se dobla 3 cm hacia el reves y se pespuntaa; los otros tres lados
  llevan el margen de costura comun.
- **ASUNCION (ubicacion):** delantero a 6 cm del costado y con el borde de arriba a 4 cm bajo la
  cintura; trasero a 8 cm del costado y 7 cm bajo la cintura. La distancia al costado se mide sobre
  el borde etiquetado "costado" a la altura del bolsillo (el costado es una curva: a la altura del
  bolsillo, no en el promedio de la pieza).
- **Marca en la pieza:** el rectangulo de ubicacion se dibuja punteado sobre la pieza del cuerpo
  (`Piece.marks`), con la misma medida que dice la hoja de armado, para no tener que medir a mano.

## Bolsillo de vivo (agregado el 19-dic-2026)

- **Fuente:** bolsillo de vivo o de ribete, la construccion de sastreria para el bolsillo de
  delantero del pantalon y el de ojal en la pollera (Aldrich, *Metric Pattern Cutting for Women's
  Wear*, seccion de bolsillos; Cabrera y Meyers, *Classic Tailoring Techniques*). El vivo es una
  tira que se cose al borde de la boca y se vuelve al reves; la bolsa queda por dentro.
- **ASUNCION (boca):** 13 cm de ancho, elegible por API, chat y web. Es la boca de bolsillo de
  pantalon de caballero mas comun; en la pollera suele ser algo menor y se pide por parametro.
- **ASUNCION (vivo):** 2 cm de ancho antes de doblar (queda 1 cm a la vista) y 3 cm de extension por
  punta, que es lo que entra bajo el pespunte de los extremos.
- **ASUNCION (bolsa):** 14 cm de profundidad por 16 cm de ancho (la boca mas 3 cm por lado); la mano
  entra sin tirar. La bolsa va en tela de forreria, no en la tela de la prenda.
- **ASUNCION (ubicacion):** igual que el de parche: delantero a 6 cm del costado y 4 cm bajo la
  cintura; trasero a 8 cm y 7 cm. Se mide sobre el borde "costado" a la altura del bolsillo.
- **Marca en la pieza:** la boca se dibuja como LINEA sobre la pieza del cuerpo (no como
  rectangulo): es el eje donde se cose el vivo, y el test la mide (largo, distancia al costado y
  altura bajo la cintura) contra lo que dice la hoja de armado.
- **ASUNCION (short):** el short lleva los mismos bolsillos que el pantalon, en las mismas piezas
  (delantera y espalda) y con las mismas alturas bajo la cintura. Se traza sobre las piezas del
  pantalon, asi que la ubicacion no cambia; lo que cambia es el largo de la pierna, que queda por
  debajo del bolsillo.

## Largo al tobillo en pantalon (agregado el 21-dic-2026)

- **Fuente:** el bloque de pantalon de gedwoods mide el largo de cintura al piso; el molde del
  pantalon largo usa 104 cm (ver "Estimaciones de medidas"). La fuente no trae una medida de
  despeje del piso, que es lo que distingue un largo al tobillo de un largo al piso.
- **ASUNCION (despeje):** "al tobillo" en pantalon se toma 4 cm mas corto que el largo al piso
  (`TOBILLO_DESPECE_CM = 4`, cintura al piso 104 - 4 = 100 cm). Es la practica habitual de un
  pantalon de vestir comun, no sale de la fuente. El molde lo dice siempre en "Ojo:" y ofrece
  pedirlo en cm si se quiere otro largo.
- **Por que 4 y no otro numero:** con el talle M y la boca de la formula, 4 cm es lo que deja el
  bajo sobre el tobillo sin arrastrar; mas despeje pide el largo "corto" (82 cm) y menos se acerca
  al piso. Si se cambia, se cambia aca y en `engine/corte/interprete.py`, y el test del chat lo
  vuelve a fijar.
- **Pollera y vestido:** el tobillo ahi es el largo maximo (90 y 80 cm), no lleva despeje: la
  pollera no toca el piso con esa medida.

## Rangos razonables de las medidas (agregado el 21-dic-2026)

- **ASUNCION:** cada medida que la persona escribe tiene un rango razonable, y fuera de el el
  molde no la toma a ciegas: la acota al borde y lo dice. Cintura 50 a 150 cm, cadera y busto
  60 a 160, tiro 15 a 45, sisa 10 a 40, hombro 8 a 25, cuello 25 a 55, largo de manga 20 a 75,
  cintura al piso 85 a 125, nuca a cintura 30 a 50. Los numeros salen de la tabla de talles
  del motor (gedwoods) con margen a los dos lados; no son una regla de la fuente.
- **Cintura mayor que cadera:** se avisa y no se corrige sola. Un cuerpo asi existe, pero es
  mas probable que sea un error de carga, y el molde no adivina cual de las dos esta mal.
