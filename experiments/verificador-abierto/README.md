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
| 4. Forma en costuras compuestas (tramo contra tramo) | **medido: no discrimina con este enfoque** | 42/60 sustituciones compuestas pasaban | 42/60: el control no ataja ninguna |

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

**Límite conocido (explícito, no "cubierto"):** con un lado compuesto (la sisa
son dos tramos de dos piezas, la cintura cinco, el fruncido dos) el verificador
**acepta la costura sin comparar forma**. Solo mira largo y cobertura. Son 72 de
las 225 costuras: 30 compuestas sin embebido declarado y 42 que además tienen
embebido (rib, fruncidos, pinza de codo), donde la forma cambia a propósito.

Se intentó cubrirlas comparando el campo de tangentes punto a punto (muestreado
por largo de arco, en las dos orientaciones, con `_forma_compuesta`). **Medido y
no discrimina:**

- 60 sustituciones de igual largo en un lado compuesto: con cobertura pasan 42;
  con el control de forma compuesta siguen pasando **42 de 42**. Ataja 0.
- Dar vuelta el orden de los tramos de la sisa (la mitad delantera de la copa
  contra la sisa trasera): pasan **54 de 54**, en todas las configuraciones.
- Una variante por tramo (mínimo en vez de promedio) ataja 24 de 42, pero las
  costuras buenas bajan hasta 0,48 y el umbral tendría que ser 0,45: margen
  0,03. No sirve para producción.

Por eso `_forma_compuesta` queda implementada pero **apagada por defecto**
(`forma_compuesta=False`), con el resultado medido escrito en su docstring para
que nadie la prenda creyendo que cubre algo. Cubrirlo de verdad pide resolver qué
tramo va con cuál (una asignación entre tramos), no un umbral.

Medición del portón, con las tres configuraciones del verificador:

| propuesta equivocada | original | + cobertura | + forma |
|---|---|---|---|
| una costura menos (225) | 225 pasan | **0** | **0** |
| un borde de igual largo en lugar del correcto (38) | 28 pasan | **0** | **0** |
| lo mismo, pero declarando libre el borde que sacó (38) | 28 pasan | 28 pasan | **0** |

La tercera fila es la que dice si el control de forma sirve: es el único caso
que la cobertura no puede ver (el mapa sigue completo y los largos coinciden) y
el control de forma lo ataja entero.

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
