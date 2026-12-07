# Chat de diseno de moldes (corte y confeccion)

Direccion (Leo, 6-dic-2026): en vez de un formulario con prendas fijas, un
chatbot al que se le pide que disene algo. Para disenar usa una herramienta con
criterios ya definidos, asi sale bien y no falla cuando piden algo que no hay.

## Piezas

```
texto de la persona
   -> interprete (reglas hoy; un modelo barato despues)      engine/corte/interprete.py
   -> Brief: vocabulario cerrado + numeros que ESCRIBIO ella   engine/corte/diseno.py
   -> herramienta disenar(brief): aplica criterios             engine/corte/diseno.py
   -> armar_corte: motor de trazado + verificar()              api/corte.py
   -> respuesta escrita por codigo: que decidio, avisos, hojas api/corte.py
```

`POST /corte/chat` es sin estado: recibe `{mensaje, brief}` y devuelve el brief
nuevo, el mensaje, el `pedido` (listo para `/corte/pdf`), el SVG y los avisos.

## Reglas que no se rompen

1. La IA (o las reglas) interpreta; el codigo calcula. El interprete solo puede
   producir un `Brief`. Ningun centimetro sale de un modelo: o lo escribio la
   persona, o sale de las tablas `LARGOS` / `HOLGURAS` / `MANGAS`.
2. Las tablas de criterios estan verificadas: `test_criterios_verifican_en_todos_los_talles`
   genera el molde de cada combinacion largo x ajuste x manga en los 7 talles y
   exige que pase `verificar`. Si el motor no puede (ej. pantalon muy corto en
   3XL), `disenar` sube al minimo que cierra y se lo dice a la persona.
3. Lo que no hacemos (vestido, camisa, volados, pierna ancha, cintura alta...)
   nunca se inventa: queda en `no_soportado` con la alternativa mas cercana.
   "short" cae al pantalon muy corto con aviso.
4. Sin prenda no se genera nada: pregunta cual de las tres.
5. Medidas incoherentes: el verificador las rechaza y el chat lo explica en
   castellano; no entrega un molde mal calzado.

## Como crece
- Prenda nueva: draft_<prenda> + entradas en las tablas + palabras en el
  interprete. Los tests de criterios la cubren sola.
- Modelo de lenguaje: reemplaza solo `interpretar` (texto -> Brief JSON validado
  por pydantic, con reparacion como `ai/agent.py`). Mismo `disenar`, mismos tests.
  Requiere clave y tiene costo: no se activa sin aprobacion de Leo.
