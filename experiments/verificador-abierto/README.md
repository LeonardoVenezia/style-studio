## Cierre del carril (19-dic-2026)

**Estado:** mergeado en `main` (`2cdc436` es ancestro de `origin/main`). El carril queda cerrado en
lo que era suyo; no hay trabajo abierto acá.

**Reabierto el 21-dic-2026, solo para dos cosas puntuales:** el medidor no corría en main (el
control de forma de la remera reventaba con el mapa oculto; arreglado en `1605c6e`, se declara no
aplicable como límite conocido) y `resultados.json` no se reproducía en el head. Ver
"Actualización 21-dic-2026" más abajo. Después de eso vuelve a estar cerrado.

**Qué quedó cerrado, con el número al lado:**

- **Cobertura** (cada borde cosido o declarado libre): una costura menos pasaba 225 de 225 veces;
  ahora 0 de 225. 54/54 moldes buenos verifican.
- **Forma en costuras simples**: una sustitución de igual largo que preserva la cobertura pasaba 28
  de 38 veces; ahora 0 de 38. Margen medido: la peor costura buena da forma 0,61 y dirección 0,70
  contra umbral 0,50.
- **Forma en costuras compuestas** (asignación tramo contra tramo): las 6 comparables se atajan
  todas; la peor costura buena da 0,70 contra umbral 0,50.
- **Controles por prenda fuera del núcleo**: `metricas_remera` y el control de fruncido viven en
  `engine/corte/prendas/`; `controles.py` despacha por registro.
- **La premisa del carril se probó sola**: el buzo entró como prenda nueva declarando sus costuras
  y sus bordes libres (`engine/corte/costuras/buzo.py`), y verifica con la cobertura prendida sin
  tocar el núcleo.

**Dónde está el porqué:**

- `DECISIONS.md` D070: las dos invariantes, el alcance del control de forma y la asignación.
- Docstrings de `engine/corte/verificar.py`: `_cobertura`, `_forma`, `_asignar`,
  `_forma_por_tramo`, `orden_de_costura`.
- Este README: método, mediciones y los casos que fallan.

**Qué falta probar (no es de este carril):**

1. ~~Que el carril de simulación consuma `orden_de_costura`.~~ **Cerrado (21-dic-2026): lo consume.**
   `scripts/ffbrc.py`, el exportador al motor de 3D (`.ffbrc`), importa `orden_de_costura_con_sentido`
   (línea 30) y lo usa para las costuras del costado (línea 285), escribiendo el sentido de cada
   costura como `reversed` en el archivo (línea 221); entró en `9d62ef8` (el `.ffbrc` de la pollera
   S). Lo consumen también `scripts/mapa_costuras.py` (líneas 102 y 114) y `api/corte.py` (línea
   298). Alcance verificado: el exportador lo usa **solo para el costado**; pinzas, centros y
   cinturilla los arma por su cuenta. Si el método analítico nuevo del 3D sigue leyendo ese archivo
   es una pregunta del carril 3D, no de este.
2. **Límite conocido:** las costuras con embebido declarado mayor a 0,5 cm (42 de 225) se aceptan
   con largo y cobertura, sin comparar forma, porque la forma cambia a propósito.
3. El orden de los tramos dentro de una sisa no se puede atajar por geometría (las mitades son casi
   iguales): lo tiene que atrapar la declaración.

---

# Verificador abierto: núcleo geométrico + mapa de costuras por prenda

Carril abierto el 2026-12-19 (pedido de Leo por Telegram, 13:23: "cerrado para
modificación, abierto para extensión"). Rama propia, sin merge a `main`.

**Objetivo.** Separar el verificador en dos piezas:

1. un **núcleo** de invariantes geométricos que no sepa nada de prendas (dos
   bordes cosidos miden lo mismo y se parecen; las piezas no se cruzan; las
   líneas no se salen de la pieza; cada borde está cosido o declarado libre);
2. una **declaración por prenda**: costuras, bordes libres y etiquetas de borde.

Agregar una prenda nueva tiene que ser agregar una declaración, no tocar el
núcleo.

**Reglas del carril:** CPU, sin gasto, sin tocar producción ni `main`, rama
propia, cada sesión documentada acá.

---

## Estado de los tres pasos

| paso | estado | número antes | número después |
|---|---|---|---|
| 1. Cobertura: todo borde cosido o declarado libre | hecho | 225/225 propuestas con una costura menos pasaban | **0/225** |
| 2. Forma: perfil de curvatura + dirección | hecho | 28/38 sustituciones de igual largo pasaban | **0/38** |
| 3. Sacar los controles por prenda del núcleo | hecho | `controles.py` decidía por `familia` y pedía piezas por nombre | núcleo genérico + `engine/corte/prendas/` por registro |
| 4. Forma en costuras compuestas (asignación tramo contra tramo) | hecho | 42/60 sustituciones compuestas pasaban | 36/60 (las 6 comparables, todas atajadas; las otras 36 tienen embebido declarado) |

Los moldes buenos siguen verificando: **54/54** con cobertura y forma prendidas
(eran 54/54 antes). Los rotos se siguen detectando: **54/54** (una pieza
escalada 3 %). Los 379 tests del motor de corte en verde y `ruff` limpio.

### Paso 1 — Cobertura

Cada prenda declara sus **bordes libres** con el mismo vocabulario del contrato
de costuras (`Borde`), en `engine/corte/costuras/<prenda>.py`, y
`resolver_libres()` los traduce a rangos. `verificar()` exige que cada segmento
esté cosido una vez o declarado libre:

- `borde_sin_declarar`: un borde que no está ni cosido ni libre (una costura
  que falta).
- `borde_dos_veces`: un borde cosido y además declarado libre.

Antes, sacar una costura del mapa no generaba ningún error: menos costuras son
menos controles. Medido sobre los 54 moldes, quitando una costura por vez (225
propuestas): **225/225 pasaban antes, 0/225 ahora**.

Qué quedó declarado libre en cada prenda (para no pisarlo):

- **remera**: bajos de espalda, delantera y manga; centros al doblez; el borde
  alto del rib (`Borde("cuello", "rib", 2)`).
- **pollera**: cintura y pinzas de cada panel, bajos, centros y la cinturilla
  entera.
- **pantalón**: cintura y pinzas, bajos, tiro, bragueta (delantera) y centro
  (espalda).
- **vestido**: pinzas de cuerpo y falda, centros al doblez, bajos de falda y
  manga, borde alto del rib.
- **volados**: borde de arriba del primer volado, bajo del último, cinturilla.

### Paso 2 — Forma

Además del largo, cada costura simple (un tramo de cada lado) tiene que cumplir:

- **forma**: el perfil de curvatura de los dos bordes, comparado en valor
  absoluto y en las dos orientaciones (las piezas espejadas invierten el signo),
  con coseno ≥ 0,50; recto contra curvo no se parece.
- **dirección**: las cuerdas de los dos bordes tienen que ir en la misma
  dirección (|cos| ≥ 0,50). Un borde vertical no se cose con uno horizontal.

Calibrado contra las 225 costuras declaradas: la peor da forma 0,61 y dirección
0,70, así que el umbral 0,50 deja margen y no rechaza nada bueno.

**Costuras compuestas: asignación tramo contra tramo.** Cuando un lado tiene
varios tramos (la sisa son dos piezas, la cintura cinco) el verificador resuelve
**qué tramo va con cuál** — recorre un lado y asigna cada tramo a un grupo de 1 o
2 tramos del otro, exigiendo que los largos coincidan y quedándose con la
asignación de mejor forma. Si no hay forma de cubrir el otro lado entero, no hay
asignación y la costura no cierra.

Medido sobre las 60 sustituciones compuestas de igual largo:

- 18 las ataja la cobertura.
- de las 42 restantes, **36 tienen embebido declarado** (rib, fruncidos, pinza
  de codo): ahí la forma cambia a propósito y el control no aplica. Siguen
  aceptándose con largo y cobertura.
- las **6 comparables se atajan todas** (0,70 la peor costura buena contra un
  umbral de 0,50).
- Dar vuelta el orden de los tramos de la sisa no se nota (54/54 pasan): las dos
  mitades de la copa y de la sisa son geométricamente casi iguales, así que
  cualquier orden asigna parecido. Ese caso lo tiene que atrapar la declaración,
  no la geometría.

**Salida nueva del verificador: el orden de costura.** La asignación no se tira:
`orden_de_costura(patron, costura)` devuelve qué tramo se cose contra qué tramo
(por ejemplo, la copa entera contra las dos sisas, en orden). Es lo que necesita
el carril de simulación para ubicar las piezas antes de vestir, y sale del mismo
cálculo que usa el verificador.

**Límite que queda (explícito, no "cubierto"):** las costuras con **embebido
declarado mayor a 0,5 cm** (rib al 85 %, fruncidos al 150 %, pinza de codo) se
aceptan con largo y cobertura, **sin comparar forma**, porque la forma cambia a
propósito. Son 42 de las 225 costuras declaradas. Ahí el portón mira largo y
cobertura, nada más.

### Paso 3 — Controles por prenda fuera del núcleo

`engine/corte/controles.py` queda con lo genérico (piezas cerradas, líneas que
no se cruzan ni se salen, márgenes, piezas que no se pisan en la hoja) y
despacha por registro. Lo que depende de la prenda vive en
`engine/corte/prendas/`:

- `remera.py`: `metricas_remera`, `RANGOS_REMERA` y el control de proporciones
  (antes pedía las piezas por nombre y los segmentos por índice).
- `volados.py`: el control de fruncido.

Agregar una prenda con controles propios = un módulo con `aplica(patron)` y
`controlar(patron, report)` sumado a `MODULOS`. El núcleo no cambia.

---

## Experimento 1 (cerrado): ¿se recupera el mapa mirando solo la geometría?

**Método.** 54 moldes generados por el camino de la web (`api.corte.armar_corte`):
4 familias, todas las opciones de catálogo (manga corta/codo/tres cuartos/larga,
vuelo recta→campana, volados 2-4 niveles, boca pitillo/recto/ancho) y 3 talles.
A cada molde se le esconde el mapa (sin `SeamPair`, sin objetivos, sin etiquetas
de borde) y `recuperar.py` intenta reconstruirlo con largo, perfil de curvatura,
dirección y mejor mutuo. La comparación es por *componente* (conjunto de
segmentos cosidos entre sí), independiente de cómo se agrupe en costuras.

**Resultado (configuración estricta):**

| familia | casos | componentes declaradas | recuperadas | % | fusiones |
|---|---|---|---|---|---|
| remera | 12 | 72 | 60 | 83 % | 0 |
| pollera | 15 | 15 | 15 | 100 % | 0 |
| pollera de volados | 9 | 45 | 27 | 60 % | 9 |
| pantalón | 9 | 18 | 11 | 61 % | 6 |
| vestido | 9 | 75 | 41 | 55 % | 15 |
| **total** | **54** | **225** | **154** | **68 %** | **30** |

20 moldes quedan completos pero con costuras extra (centros, patas de pinza: el
mapa declarado no es todo el cosido real), 16 recuperan una parte y 18 cosen
algo mal. Con el mapa recuperado, 52/54 moldes buenos verifican y 54/54 rotos se
detectan.

**Por qué falla, con el caso concreto:**

1. **Costuras 1:N**: el escote se cose contra dos tramos (7,80 + 14,43 cm) contra
   un solo borde del rib (18,90). Es la costura que falta en las 12 remeras.
2. **Simetría exacta**: el rib tiene dos bordes largos iguales y la geometría los
   cose entre sí antes que coser uno al escote; el volado de arriba se cose con
   su propio bajo y fusiona los dos fruncidos.
3. **Piezas con muchos bordes rectos parecidos**: el pantalón repite 42,67 y
   10,05; el vestido repite 6,80 / 6,13 / 5,80 entre cuerpo y falda.

Permitir embebido y fruncido no sube la cobertura (154/225 igual): las fallas son
estructurales, no de largo.

### Actualización 21-dic-2026: el mapa creció y la métrica se parte en dos

La tabla de arriba se midió en `e3d5047` (antes del merge del carril). En el head
actual (`81925f5`) el mismo corpus declara **270** componentes en vez de 225: los
hitos posteriores sumaron 45 costuras (escotes con tipo, copa de manga mitad por
mitad, cinturas elásticas, centros contra el espejo, cadera y largos como
objetivos declarados). Con el mismo medidor, el número se lee en dos niveles,
porque mezclarlos hacía parecer una regresión lo que fue un mapa más grande:

**1. Cobertura por componente (comparable entre versiones).** 176 de 270
recuperadas exactas = **65,2 %** (antes 154/225 = 68 %). Las 94 que faltan, por
costura declarada:

| costura | faltan |
|---|---|
| cintura_cinturilla | 24 |
| cuello_escote | 21 |
| fruncido_1_2 | 9 |
| cintura | 9 |
| fruncido_2_3 / hombro | 6 cada una |
| costado / entrepierna | 4 cada una |
| fruncido_3_4 / manga_tubo / pinza_manga | 3 cada una |
| costado_cuerpo | 2 |

**2. Estado por molde, con motivo.** 0 completos, 37 parciales, 17 fallan. Con el
mapa recuperado **54/54** moldes buenos verifican y **54/54** rotos se detectan
(eran 52/54 antes de arreglar el control del contorno de corte, ver la
actualización del 28-dic). Por familia: remera 12 parciales, pollera 15 parciales,
pollera de volados 3 parciales + 6 fallan, pantalón 5 parciales + 4 fallan,
vestido 2 parciales + 7 fallan.

Un molde parcial no es un molde roto: recupera parte de su mapa, verifica y
detecta el roto, pero no está completo. El caso típico es la remera, 6 de 7
componentes: le falta `cuello_escote` y nada más. El motivo de cada molde no
completo está en `resultados.json` →
`resumen.por_config.<config>.por_molde.no_completos` (componentes que le faltan,
fusiones y si verifica).

Por qué "0 completos" no es una regresión: la clasificación por molde es
todo-o-nada, así que con 45 componentes más casi ningún molde puede quedar
completo aunque el recuperador acierte lo mismo por componente. Lo que se compara
entre versiones es el 65 % por componente; el estado por molde sirve para ver qué
le falta a cada uno, no como serie histórica.

Los números de esta sección son los del head `81925f5`. La corrida anterior (175
de 270, 35 parciales y 19 fallan) era de `24912c8`; el cambio lo trajo `444059e`
(cadera y largos como objetivos declarados), que movió contra qué compara el
medidor: un componente más recuperado y dos moldes que pasan de falla a parcial.

El medidor no corría en main entre `a042bcd` y `1605c6e`: con el mapa oculto, el
control de forma de la remera buscaba el escote por nombre y tiraba IndexError en
12 de los 54 moldes. Ese commit lo declara no aplicable (límite conocido) y desde
ahí el medidor vuelve a correr.

### Actualización 28-dic-2026: la ease de la copa y los dos números

D115 hace que cada mitad de la copa mida su sisa + 1 cm de ease. Eso rompe la
igualdad exacta de largos, que era la única señal que hacía único el
emparejamiento copa-sisa. Los dos números, medidos en `782b14f`:

| | componentes | % | moldes que verifican | detectan el roto | fusiones |
|---|---|---|---|---|---|
| **sin declaración** (prenda ajena) | 122/270 | **45,2 %** | 54/54 | 54/54 | 50 |
| **con el mapa declarado** (molde propio) | 176/270 | **65,2 %** | 54/54 | 54/54 | 27 |

El 45,2 % es el piso para prendas ajenas. El 65,2 % es el número de nuestros
moldes: con el mapa disponible, emparejar no es una búsqueda, es una consulta.
`recuperar(..., declaradas=...)` toma el par que el mapa declara, comprueba que
sus largos entren en la ease declarada (|a − b − ease| ≤ 0,5 cm) y sigue con
geometría para el resto. Si el par declarado no cierra, no se toma: no se
reemplaza por el mejor candidato.

**Qué sale por declaración y qué por geometría.** De las 270 componentes, las 42
de `copa_sisa` (21 de espalda + 21 de delantera) salen por declaración y ninguna
por puntaje: los pares forzados se llaman `d*_declarada` y los 42 son de esos, uno
a uno, sin un segmento repetido. Los otros 134 componentes que sí se recuperan
siguen saliendo de `emparejar`, por geometría. El mapa no se volvió declarativo:
sólo la ease se consulta.

**Las declaradas que no se consultan, contadas por motivo** (`resumen.por_config
.<cfg>.declaradas_descartes`): 42 con `varios_tramos` (el rib contra el escote, los
fruncidos, la manga: no son pares de tramo contra tramo), 0 con `no_cierra`
(los largos no entran en la ease declarada) y 0 con `tramo_inexistente` (el borde
no aparece con esos índices). Antes las tres se veían igual, como "la geometría no
la encontró".

**El molde que cambió de veredicto.** `vestido/XL/manga=42.0` marcaba
`linea_cruzada` en la pieza `manga` con el mapa recuperado, y bajaba el conteo a
51/54. No era un defecto del molde ni de la costura forzada
(`d00_declarada`: manga (0,1) contra cuerpo_espalda (2,3), ease 1,0;
`d01_declarada`: manga (1,2) contra cuerpo_delantera (2,3), ease 1,0): era el
verificador leyendo un molde **sin etiquetas de borde**. El contorno de corte se
calcula con esas etiquetas; sin ellas el control inventaba un contorno que se
cruzaba solo. Aislado: el molde ciego sin ninguna costura ya marcaba el mismo
cruce, y el molde declarado con el mismo mapa recuperado verificaba. Ahora
`controles.py` declara ese control no aplicable cuando la pieza no trae etiquetas,
y los 54 moldes verifican con el mapa recuperado, en las dos configuraciones.

**La clase `ease` geométrica queda apagada.** Con la ventana de 1 cm y sin
declaración, el par cruzado (copa de la espalda contra sisa delantera, diferencia
0,553) puntúa 0,893 y el par bueno (diferencia 1,000) 0,882: la geometría no tiene
con qué separarlos. Prendida, la cobertura sube de 122 a 130 de 270 (48,1 %, con
27 fallan y 27 parciales en el head `cba5f0d`; era 123 antes de D116, que cambió
los largos de manga) y mete pares que no existen en el mapa. No es la vía buena:
sigue sin recuperar `copa_sisa`. La ventana es de una sola mano (`TOL < a − b ≤
EASE_MAX`, con el lado que sobra en `a`): una copa más corta que su sisa no se
puede declarar. El medidor la corre aparte (configuración `ease`) para que el
número quede a la vista.

---

## Experimento 2: que el mapa lo proponga una IA y el verificador lo confirme

`proponer.py` deja el pedido (`PROMPT`, esquema JSON: costuras + bordes libres) y
el validador (`cargar_propuesta`). No se corrió con modelo: el carril no gasta.
Lo que se mide es el portón, con propuestas equivocadas pero plausibles — la
tabla de "Paso 2" arriba. La conclusión del experimento: sin cobertura ni forma,
el verificador no confirmaba nada (la mitad de las sustituciones de igual largo
pasaban, y una costura menos pasaba siempre). Con las dos invariantes, 0 de 263
propuestas equivocadas pasan.

---

## Lo que ya estaba mal antes de este carril

- `controles_geometricos()` decidía por `pattern.familia == "remera"` y por
  `"niveles" in pattern.meta`; `metricas_remera()` pedía piezas por nombre y
  segmentos por índice. Una prenda nueva obligaba a editar el núcleo.
- Las piezas se dibujan superpuestas (mismo origen) hasta el plano A4: la
  "posición relativa de las piezas" no aporta nada hoy.
- Las etiquetas de borde son parte del mapa: definen el margen de costura. Al
  esconderlas, 2 de 54 moldes pasan a fallar el control de línea cruzada.

---

## Próximos pasos (si el carril sigue)

1. **Costo de la cobertura**: hoy las piezas cortadas al doblez y las que se
   cortan dos veces se declaran una sola vez (el mapa vale en espejo). Cuando
   entre una prenda con piezas que no son simétricas, la cobertura va a tener que
   distinguir copias.
3. **Declaración de libres en la web**: el formulario no muestra los bordes
   libres; si se quiere que el usuario los vea, sale de la misma declaración.
4. **Forma en costuras compuestas**: el único hueco que queda del portón (72 de
   225 costuras). El enfoque posicional no alcanza; el camino es una asignación
   tramo contra tramo (qué tramo de un lado va con cuál del otro), que además
   permite comparar la forma de cada par por separado.

## Cómo correrlo

Necesita Python 3.12 y `pydantic` (el motor de corte los pide):

```bash
python3.12 -m venv /tmp/venv312 && /tmp/venv312/bin/pip install pydantic pytest ruff
cd experiments/verificador-abierto
/tmp/venv312/bin/python medir.py      # -> resultados.json (mapa recuperado vs declarado)
/tmp/venv312/bin/python proponer.py   # -> propuestas.json (portón del verificador, 3 configuraciones)
/tmp/venv312/bin/python diagnostico.py "remera/M/manga=20.0"   # mapa declarado vs recuperado
```

Tests del carril: `tests/test_corte_verificador_abierto.py` (cobertura y forma).
Archivos: `corpus.py` (54 moldes), `recuperar.py` (recuperador geométrico),
`medir.py` (experimento 1), `proponer.py` (experimento 2), `calibrar_forma.py`
(margen de las costuras reales), `diagnostico.py` (inspección caso por caso).
