# Verificador abierto: núcleo geométrico + mapa de costuras por prenda

Carril de exploración abierto el 2026-12-19 (pedido de Leo por Telegram, 13:23:
"cerrado para modificación, abierto para extensión"). Rama propia, sin merge a
`main` mientras `main` sigue con el catálogo y los parámetros.

**Objetivo.** Separar el verificador en dos piezas:

1. un **núcleo** de invariantes geométricos que no sepa nada de prendas (dos
   bordes cosidos miden lo mismo; las piezas no se cruzan; las líneas no se
   salen de la pieza; el contorno cierra);
2. un **mapa de costuras** declarado por prenda (qué tramo de qué pieza va con
   cuál).

Agregar una prenda nueva tiene que ser agregar una declaración, no tocar el
núcleo.

**Reglas del carril:** CPU, sin gasto, sin tocar producción ni `main`, rama
propia, cada sesión documentada acá.

---

## Qué hay hoy (medido, no supuesto)

`engine/corte/controles.py` ya tiene código por prenda dentro del verificador:

- `controles_geometricos()` decide por `pattern.familia == "remera"` y por
  `"niveles" in pattern.meta`;
- `metricas_remera()` pide las piezas **por nombre** (`"espalda"`,
  `"delantera"`, `"manga"`) y los segmentos **por índice** (`esp[0]`, `del_[2]`,
  `manga[0:2]`).

O sea: hoy el verificador está cerrado a modificación. Una prenda nueva obliga
a editar el núcleo. Eso es lo que este carril quiere separar.

Dos acoplamientos más que aparecieron midiendo:

- **Las piezas se dibujan superpuestas** (misma coordenada de origen) hasta que
  el plano las reparte en hojas A4. Por eso "posición relativa de las piezas"
  hoy no aporta nada: espalda y delantera comparten coordenadas exactas.
- **Las etiquetas de borde (`edges`) también son mapa.** Definen el margen de
  costura por tipo de borde (`margenes.py`). Al esconderlas para el experimento,
  el contorno de corte cambia: 2 de 54 moldes (vestido, manga 42) pasan a fallar
  el control de línea cruzada. El margen no es geometría del molde, es
  declaración.

---

## Experimento 1: ¿se recupera el mapa mirando solo la geometría?

**Método.** Se generan los moldes que el motor entrega hoy por el mismo camino
que usa la web (`api.corte.armar_corte`): 4 familias, todas las opciones de
catálogo (manga corta/codo/tres cuartos/larga, vuelo recta→campana, volados
2-4 niveles, boca pitillo/recto/ancho) y 3 talles (S, M, XL). **54 moldes.**

A cada molde se le esconde el mapa (`corpus.ciego`): sin `SeamPair`, sin
`MedidaObjetivo` y sin etiquetas de borde. Queda solo la geometría: piezas,
contornos, pinzas, piques, hilo.

`recuperar.py` reconstruye el mapa con tres señales: largo de borde, forma
(perfil de curvatura muestreado y comparado con el borde recorrido al revés) y
dirección. Empareja por "mejor mutuo" (un par se acepta solo si cada lado es el
mejor candidato del otro entre los que quedan libres), con dos clases de costura
que admiten diferencia de largo: embebido (rib ≈ 85 % del escote) y fruncido
(volado ≈ 150 % del tramo de arriba).

**Vara.** Se compara por *componente*: el conjunto de segmentos que quedan
cosidos entre sí formando una unidad (un costado, una sisa con su copa, la
cintura con la falda). No importa cómo se agrupe en costuras: una costura 1:2 y
dos 1:1 que unen los mismos bordes cuentan igual.

**Resultado (configuración estricta, solo largos iguales):**

| familia | casos | componentes declaradas | recuperadas | % | fusiones | casos |
|---|---|---|---|---|---|---|
| remera | 12 | 72 | 60 | 83 % | 0 | 12 parciales (falta siempre `cuello_escote`) |
| pollera | 15 | 15 | 15 | 100 % | 0 | 15 completos con ruido |
| pollera de volados | 9 | 45 | 27 | 60 % | 9 | 3 parciales, 6 fallas |
| pantalón | 9 | 18 | 11 | 61 % | 6 | 5 completos con ruido, 1 parcial, 3 fallas |
| vestido | 9 | 75 | 41 | 55 % | 15 | 9 fallas |
| **total** | **54** | **225** | **154** | **68 %** | **30** | 20 completos con ruido, 16 parciales, 18 fallas |

- **Ningún molde queda perfecto**: 20 de 54 recuperan todas las costuras
  declaradas pero agregan costuras que el mapa no declara (centros, patas de
  pinza), 16 recuperan una parte, 18 cosen algo mal (fusionan dos costuras
  distintas).
- **El mapa declarado no es todo el cosido real.** Las "extras" (156
  componentes) incluyen costuras que existen: centro espalda contra centro
  delantera, las dos patas de una pinza. El mapa declara lo que quiere
  *verificar*, no todo lo que se cose.
- **La verificación sobrevive**: con el mapa recuperado, 52 de 54 moldes buenos
  pasan el verificador (los 2 que fallan fallan por las etiquetas de borde
  escondidas, no por el mapa) y 54 de 54 moldes rotos (una pieza escalada 3 %)
  se siguen detectando.
- **Las clases de costura no mejoran la cobertura**: permitir embebido y
  fruncido deja los mismos 154/225 y solo agrega ruido (182 y 186 extras). Las
  fallas no son por diferencia de largo; son estructurales.

**Dónde falla, con el caso concreto:**

1. **Costuras 1:N.** El escote se cose contra dos tramos (espalda 7,80 cm +
   delantera 14,43 cm = 22,23 cm) contra un solo borde del rib (18,90 cm). Un
   emparejamiento 1:1 no lo puede armar. Es la única costura que falta en las 12
   remeras.
2. **Simetría exacta.** El rib es un rectángulo con dos bordes largos iguales
   (18,90 cm): la geometría prefiere coserlos entre sí (quedaría un anillo
   cerrado) antes que coser uno al escote. Sin saber que el rib es una banda que
   va al escote, la respuesta geométrica es la equivocada. Lo mismo con el
   volado: su borde de arriba (78 cm) se cose contra el de abajo de su propia
   pieza (78 cm) en vez de contra el nivel de arriba (52 cm), y eso fusiona
   `fruncido_1_2` con `fruncido_2_3`.
3. **Piezas con muchos bordes rectos parecidos.** El pantalón tiene cuatro
   tramos de 42,67 cm y cuatro de 10,05 cm; el vestido repite 6,80 / 6,13 / 5,80
   en el cuerpo y en la falda. Ahí la geometría confunde costado con
   entrepierna.

---

## Experimento 2: que el mapa lo proponga una IA y el verificador lo confirme

**Método.** `proponer.py` deja el pedido listo (`PROMPT`, esquema JSON: costuras
+ bordes libres) y el validador (`cargar_propuesta`). No se corrió con modelo:
este carril no gasta. Lo que sí se midió es el **portón**, que es lo que decide
si el camino sirve: se le dan al verificador propuestas equivocadas pero
plausibles (un borde de largo parecido en lugar del correcto; una costura de
menos) y se cuenta cuántas deja pasar.

**Resultado:**

| propuesta | propuestas | aceptadas por el verificador |
|---|---|---|
| un borde parecido en lugar del correcto (mismo largo ± 0,5 cm) | 156 | **78 (50 %)** |
| una costura menos | 225 | **225 (100 %)** |

- El verificador **no confirma el mapa**: solo mide largos. Cualquier
  emparejamiento de bordes iguales pasa, incluido uno equivocado. La mitad de
  las sustituciones plausibles pasan sin ruido.
- Una propuesta **incompleta no se detecta nunca**: menos costuras son menos
  controles.
- Datos de apoyo: en los 54 moldes hay 1.434 segmentos, 690 cosidos por el mapa
  y **744 libres** (52 %). Los libres incluyen dobladillos y centros, pero
  también las patas de las pinzas, que en la realidad se cosen.

---

## Conclusión

- **La recuperación geométrica sola no alcanza**: 68 % de las costuras
  declaradas, ningún molde perfecto, y los errores son sistemáticos
  (1:N, simetría exacta, bordes rectos repetidos). No es un problema de ajuste
  fino: son ambigüedades que la geometría no puede resolver.
- **El mapa tiene que estar declarado.** El experimento lo confirma desde el
  otro lado: el verificador no puede confirmar una propuesta, porque dos mapas
  distintos con los mismos largos le pasan igual. Si el mapa viniera de una IA,
  el verificador no sería un portón: sería un medidor de largos.
- **Lo que sí se sostiene del planteo de Leo:** el núcleo de invariantes
  geométricos funciona y es barato (el mapa recuperado verifica 52/54 y detecta
  54/54 roturas). Lo que hay que sacar del núcleo es el código por prenda
  (`metricas_remera`, `_controles_volados`), y la declaración por prenda tiene
  que incluir las etiquetas de borde (márgenes), no solo las costuras.
- **La geometría sirve como control de la declaración, no como su reemplazo.**
  Con el mapa declarado, el núcleo puede chequear cosas que hoy no chequea:
  que todo borde esté cosido o declarado libre (hoy el 52 % de los segmentos
  queda libre y nadie lo nota), que la costura tenga la forma correcta (perfil
  de curvatura, no solo largo) y que la orientación sea la que cierra.

## Próximos pasos (si el carril sigue)

1. **Invariante de cobertura**: exigir que cada borde esté cosido o declarado
   libre en el mapa. Es lo único que convierte "una costura menos" en un error
   detectable, y es geometría pura (no sabe de prendas).
2. **Invariante de forma**: además del largo, comparar el perfil de curvatura y
   la orientación de los dos lados de cada costura. El recuperador ya lo calcula;
   como control del mapa declarado, cortaría las sustituciones de igual largo.
3. **Sacar `metricas_remera` y `_controles_volados` del núcleo** a un módulo por
   prenda, con la misma vara: el núcleo recibe piezas + mapa y no sabe qué
   prenda es.
4. Si se quiere el camino IA: correr `proponer.py` con clave sobre las 54
   prendas, y recién ahí decidir. Sin los invariantes 1 y 2 el portón no filtra.

## Cómo correrlo

Necesita Python 3.12 y `pydantic` (el motor de corte los pide):

```bash
python3.12 -m venv /tmp/venv312 && /tmp/venv312/bin/pip install pydantic
cd experiments/verificador-abierto
/tmp/venv312/bin/python medir.py      # -> resultados.json (mapa recuperado vs declarado)
/tmp/venv312/bin/python proponer.py   # -> propuestas.json (portón del verificador)
/tmp/venv312/bin/python diagnostico.py "remera/M/manga=20.0"   # mapa declarado vs recuperado, tramo por tramo
```

Archivos: `corpus.py` (54 moldes), `recuperar.py` (recuperador geométrico),
`medir.py` (experimento 1), `proponer.py` (experimento 2), `diagnostico.py`
(inspección caso por caso).
