# Matriz de cortabilidad

Todo lo que el producto sabe armar, revisado de una: 6 familias por 7 talles,
las variantes que el chat puede pedir de verdad y cuatro cuerpos de medidas
propias. Noventa moldes.

Se regenera con:

```
python scripts/matriz_cortabilidad.py
```

Y lo corre el test `tests/test_matriz_cortabilidad.py`, que falla si cualquiera
deja de ser cortable. El motor de la revision vive en `engine/corte/matriz.py`.

## Que se controla

- El verificador del molde no reporta nada.
- En el plano A4, cada pieza aparece una vez y entera dentro del lienzo, y hay al
  menos una pagina. Las piezas pueden cruzar de una hoja a otra: el A4 es un
  lienzo de 19 x 27,7 cm por hoja, con borde de armado y etiqueta en cada una
  para pegar, y una espalda de 30 cm ocupa dos hojas por diseno.
- En la hoja del plotter, cada pieza aparece una vez y entera dentro de la hoja,
  y no se escala nada: si entra, el ancho no pasa el rollo; si no entra, se
  informa el ancho necesario y ese ancho es mayor que el rollo mas grande.
- Las cantidades declaradas coinciden: la hoja de armado lista cada pieza con su
  `cut`, y el `.ffbrc` tiene un panel por pieza cortable.
- Las bandas (cuello, puno, cinturilla) miden el perimetro entero por su factor:
  el lado dibujado a la mitad por dos tiene que dar el largo de la banda mas el
  embebido declarado. Es el control que caza una banda con la mitad del largo.
- Cada medida objetivo que el molde declara cierra contra el cuerpo.

## Que NO se controla todavia

- Las dimensiones que ningun molde declara como objetivo: la cadera de pollera,
  pantalon y short, y los largos de prenda. Cada familia declara una sola medida
  (busto en remera y buzo, cintura en las otras cuatro), asi que una cadera mal
  trazada no la ve nadie. Cerrarlo es declarar esos objetivos dentro de cada
  trazador, con banco antes/despues: no se resuelve midiendo el contorno desde
  afuera, porque la linea de cadera no esta rotulada en el molde.
- Los largos de costura contra la tabla de referencia: la tabla se genera con el
  mismo motor que verifica, asi que sirve como snapshot contra deriva, no como
  prueba de correccion.

## La tabla

| caso | piezas | hojas A4 | plotter | entra | paneles .ffbrc | desvio |
|---|---|---|---|---|---|---|
| caso | piezas | hojas A4 | plotter | entra | paneles .ffbrc | desvio |
|---|---|---|---|---|---|---|
| remera XS | 4 | 15 | 51.0 x 113.7 cm | si | 5 | 0.00 cm |
| remera S | 4 | 15 | 54.0 x 115.8 cm | si | 5 | 0.00 cm |
| remera M | 4 | 15 | 59.0 x 117.9 cm | si | 5 | 0.00 cm |
| remera L | 4 | 16 | 31.5 x 228.6 cm | si | 5 | 0.00 cm |
| remera XL | 4 | 16 | 34.0 x 232.6 cm | si | 5 | 0.00 cm |
| remera 2XL | 4 | 20 | 36.5 x 236.7 cm | si | 5 | 0.00 cm |
| remera 3XL | 4 | 21 | 39.0 x 240.9 cm | si | 5 | 0.00 cm |
| buzo XS | 6 | 22 | 33.8 x 366.6 cm | si | 8 | 0.00 cm |
| buzo S | 6 | 24 | 35.4 x 378.5 cm | si | 8 | 0.00 cm |
| buzo M | 6 | 24 | 37.2 x 390.1 cm | si | 8 | 0.00 cm |
| buzo L | 6 | 24 | 39.1 x 401.7 cm | si | 8 | 0.00 cm |
| buzo XL | 6 | 32 | 41.2 x 413.7 cm | si | 8 | 0.00 cm |
| buzo 2XL | 6 | 39 | 43.3 x 425.7 cm | si | 8 | 0.00 cm |
| buzo 3XL | 6 | 39 | 45.6 x 437.7 cm | si | 8 | 0.00 cm |
| vestido XS | 6 | 18 | 54.5 x 159.0 cm | si | 9 | 0.21 cm |
| vestido S | 6 | 18 | 58.5 x 162.1 cm | si | 9 | 0.20 cm |
| vestido M | 6 | 24 | 31.5 x 319.2 cm | si | 9 | 0.18 cm |
| vestido L | 6 | 24 | 33.5 x 325.0 cm | si | 9 | 0.17 cm |
| vestido XL | 6 | 24 | 35.5 x 330.9 cm | si | 9 | 0.16 cm |
| vestido 2XL | 6 | 28 | 37.5 x 337.0 cm | si | 9 | 0.15 cm |
| vestido 3XL | 6 | 33 | 39.5 x 343.2 cm | si | 9 | 0.15 cm |
| pollera XS | 3 | 12 | 54.5 x 143.1 cm | si | 5 | 0.48 cm |
| pollera S | 3 | 12 | 43.5 x 143.8 cm | si | 5 | 0.49 cm |
| pollera M | 3 | 16 | 45.5 x 143.7 cm | si | 5 | 0.47 cm |
| pollera L | 3 | 18 | 33.5 x 238.1 cm | si | 5 | 0.43 cm |
| pollera XL | 3 | 18 | 35.5 x 246.0 cm | si | 5 | 0.40 cm |
| pollera 2XL | 3 | 20 | 37.5 x 253.9 cm | si | 5 | 0.37 cm |
| pollera 3XL | 3 | 20 | 39.5 x 261.8 cm | si | 5 | 0.34 cm |
| pantalon XS | 3 | 22 | 38.4 x 299.6 cm | si | 5 | 0.00 cm |
| pantalon S | 3 | 25 | 41.5 x 309.6 cm | si | 5 | 0.00 cm |
| pantalon M | 3 | 25 | 44.5 x 317.6 cm | si | 5 | 0.00 cm |
| pantalon L | 3 | 30 | 47.4 x 325.6 cm | si | 5 | 0.00 cm |
| pantalon XL | 3 | 30 | 50.4 x 333.6 cm | si | 5 | 0.00 cm |
| pantalon 2XL | 3 | 30 | 53.4 x 341.6 cm | si | 5 | 0.00 cm |
| pantalon 3XL | 3 | 35 | 56.4 x 349.6 cm | si | 5 | 0.00 cm |
| short XS | 3 | 18 | 38.4 x 225.8 cm | si | 5 | 0.00 cm |
| short S | 3 | 18 | 41.3 x 239.2 cm | si | 5 | 0.00 cm |
| short M | 3 | 18 | 44.3 x 250.0 cm | si | 5 | 0.00 cm |
| short L | 3 | 24 | 47.2 x 260.8 cm | si | 5 | 0.00 cm |
| short XL | 3 | 24 | 50.2 x 271.6 cm | si | 5 | 0.00 cm |
| short 2XL | 3 | 30 | 53.1 x 282.4 cm | si | 5 | 0.00 cm |
| short 3XL | 3 | 32 | 56.0 x 293.2 cm | si | 5 | 0.00 cm |
| pollera volados 2 | 3 | 25 | 41.8 x 234.5 cm | si | 5 | 0.00 cm |
| pollera volados 3 | 4 | 40 | 59.4 x 186.5 cm | si | 7 | 0.00 cm |
| pollera volados 4 | 5 | 56 | 49.5 x 244.2 cm | si | 11 | 0.00 cm |
| pollera vuelo 10 | 3 | 18 | 42.3 x 230.2 cm | si | 5 | 0.47 cm |
| pollera vuelo 20 | 3 | 24 | 53.2 x 230.2 cm | si | 5 | 0.47 cm |
| pollera cintura elastica | 3 | 16 | 44.8 x 143.3 cm | si | 5 | 0.00 cm |
| pollera sin pinzas | 3 | 16 | 44.8 x 143.3 cm | si | 5 | 0.21 cm |
| pollera larga 100 | 3 | 20 | 31.5 x 310.2 cm | si | 5 | 0.47 cm |
| pollera corta 35 | 3 | 14 | 45.5 x 93.7 cm | si | 5 | 0.47 cm |
| pollera volados 3 larga | 4 | 40 | 40.8 x 357.5 cm | si | 7 | 0.00 cm |
| pollera volados 4 3XL | 5 | 63 | 47.5 x 282.8 cm | si | 13 | 0.00 cm |
| pantalon boca 40 | 3 | 30 | 52.6 x 317.6 cm | si | 5 | 0.00 cm |
| pantalon boca 48 | 3 | 35 | 61.6 x 317.6 cm | si | 5 | 0.00 cm |
| pantalon boca 56 | 3 | 40 | 69.6 x 317.6 cm | si | 5 | 0.00 cm |
| pantalon boca -4 | 3 | 25 | 44.6 x 317.6 cm | si | 5 | 0.00 cm |
| pantalon cintura elastica | 3 | 25 | 44.4 x 314.6 cm | si | 5 | 0.00 cm |
| pantalon bolsillos delantero | 4 | 30 | 44.5 x 341.1 cm | si | 7 | 0.00 cm |
| pantalon bolsillos trasero | 4 | 30 | 44.5 x 341.1 cm | si | 7 | 0.00 cm |
| pantalon bolsillos ambos | 5 | 30 | 44.5 x 364.6 cm | si | 9 | 0.00 cm |
| pantalon bolsillo vivo | 5 | 30 | 44.5 x 364.6 cm | si | 8 | 0.00 cm |
| pantalon cinturilla 8 | 3 | 30 | 44.5 x 317.6 cm | si | 5 | 0.00 cm |
| pantalon largo 95 | 3 | 25 | 44.5 x 317.6 cm | si | 5 | 0.00 cm |
| pantalon 3XL boca 56 | 3 | 40 | 72.0 x 349.6 cm | si | 5 | 0.00 cm |
| short boca 48 | 3 | 24 | 60.7 x 250.0 cm | si | 5 | 0.00 cm |
| short bolsillos ambos | 5 | 20 | 44.3 x 297.0 cm | si | 9 | 0.00 cm |
| short cintura elastica | 3 | 18 | 44.3 x 250.0 cm | si | 5 | 0.00 cm |
| short largo 45 | 3 | 18 | 44.3 x 250.0 cm | si | 5 | 0.00 cm |
| remera escote en_v | 4 | 16 | 59.3 x 116.3 cm | si | 5 | 0.00 cm |
| remera escote cuadrado | 4 | 15 | 59.0 x 125.5 cm | si | 5 | 0.00 cm |
| remera escote barco | 4 | 15 | 59.0 x 113.7 cm | si | 5 | 0.00 cm |
| remera manga larga | 4 | 15 | 36.3 x 249.7 cm | si | 5 | 0.00 cm |
| remera holgura 20 | 4 | 16 | 32.0 x 227.0 cm | si | 5 | 0.00 cm |
| remera largo 80 | 4 | 15 | 59.0 x 135.9 cm | si | 5 | 0.00 cm |
| remera 3XL escote barco | 4 | 21 | 39.0 x 230.2 cm | si | 5 | 0.00 cm |
| buzo escote en_v | 6 | 24 | 37.2 x 388.3 cm | si | 8 | 0.00 cm |
| buzo cinturilla 8 | 6 | 24 | 37.2 x 390.1 cm | si | 8 | 0.00 cm |
| buzo holgura 16 | 6 | 24 | 37.6 x 391.9 cm | si | 8 | 0.00 cm |
| buzo largo 70 | 6 | 24 | 37.2 x 398.1 cm | si | 8 | 0.00 cm |
| vestido escote barco | 6 | 22 | 31.5 x 314.0 cm | si | 9 | 0.18 cm |
| vestido largo 110 | 6 | 30 | 31.5 x 419.2 cm | si | 9 | 0.18 cm |
| vestido corto 40 | 6 | 20 | 31.5 x 279.2 cm | si | 9 | 0.18 cm |
| vestido 3XL largo 100 | 6 | 40 | 39.5 x 423.2 cm | si | 9 | 0.15 cm |
| remera margen 2 | 4 | 16 | 60.0 x 119.5 cm | si | 5 | 0.00 cm |
| pollera margen dobladillo 5 | 3 | 16 | 45.5 x 147.7 cm | si | 5 | 0.47 cm |
| pantalon XS boca 40 | 3 | 30 | 52.6 x 299.6 cm | si | 5 | 0.00 cm |
| short XS boca 40 | 3 | 24 | 51.6 x 225.8 cm | si | 5 | 0.00 cm |
| pantalon XS boca 60 | 3 | 44 | 73.7 x 299.6 cm | si | 5 | 0.00 cm |
| short XS boca 60 | 3 | 30 | 72.7 x 225.8 cm | si | 5 | 0.00 cm |
| pantalon S boca 40 | 3 | 30 | 52.6 x 309.6 cm | si | 5 | 0.00 cm |
| short S boca 40 | 3 | 24 | 52.6 x 239.2 cm | si | 5 | 0.00 cm |
| pantalon S boca 60 | 3 | 45 | 73.7 x 309.6 cm | si | 5 | 0.00 cm |
| short S boca 60 | 3 | 30 | 72.7 x 239.2 cm | si | 5 | 0.00 cm |
| pantalon M boca 40 | 3 | 30 | 52.6 x 317.6 cm | si | 5 | 0.00 cm |
| short M boca 40 | 3 | 24 | 52.6 x 250.0 cm | si | 5 | 0.00 cm |
| pantalon M boca 60 | 3 | 45 | 73.6 x 317.6 cm | si | 5 | 0.00 cm |
| short M boca 60 | 3 | 30 | 72.7 x 250.0 cm | si | 5 | 0.00 cm |
| pantalon L boca 40 | 3 | 30 | 53.0 x 325.6 cm | si | 5 | 0.00 cm |
| short L boca 40 | 3 | 24 | 53.0 x 260.8 cm | si | 5 | 0.00 cm |
| pantalon L boca 60 | 3 | 45 | 74.0 x 325.6 cm | si | 5 | 0.00 cm |
| short L boca 60 | 3 | 35 | 74.1 x 260.8 cm | si | 5 | 0.00 cm |
| pantalon XL boca 40 | 3 | 30 | 52.6 x 333.6 cm | si | 5 | 0.00 cm |
| short XL boca 40 | 3 | 24 | 52.6 x 271.6 cm | si | 5 | 0.00 cm |
| pantalon XL boca 60 | 3 | 45 | 74.4 x 333.6 cm | si | 5 | 0.00 cm |
| short XL boca 60 | 3 | 35 | 74.5 x 271.6 cm | si | 5 | 0.00 cm |
| pantalon 2XL boca 40 | 3 | 30 | 53.3 x 341.6 cm | si | 5 | 0.00 cm |
| short 2XL boca 40 | 3 | 32 | 53.6 x 282.4 cm | si | 5 | 0.00 cm |
| pantalon 2XL boca 60 | 3 | 45 | 74.4 x 341.6 cm | si | 5 | 0.00 cm |
| short 2XL boca 60 | 3 | 40 | 74.5 x 282.4 cm | si | 5 | 0.00 cm |
| pantalon 3XL boca 40 | 3 | 35 | 55.9 x 349.6 cm | si | 5 | 0.00 cm |
| short 3XL boca 40 | 3 | 32 | 55.9 x 293.2 cm | si | 5 | 0.00 cm |
| pantalon 3XL boca 60 | 3 | 45 | 76.0 x 349.6 cm | si | 5 | 0.00 cm |
| short 3XL boca 60 | 3 | 40 | 76.1 x 293.2 cm | si | 5 | 0.00 cm |
| pantalon boca 45 | 3 | 35 | 57.6 x 317.6 cm | si | 5 | 0.00 cm |
| pantalon boca 50 | 3 | 36 | 63.6 x 317.6 cm | si | 5 | 0.00 cm |
| pantalon boca 55 | 3 | 40 | 68.6 x 317.6 cm | si | 5 | 0.00 cm |
| remera medidas propias amplias | 4 | 20 | 35.0 x 234.2 cm | si | 5 | 0.00 cm |
| pollera cadera ancha y larga | 3 | 25 | 38.5 x 337.9 cm | si | 5 | 0.35 cm |
| pantalon tiro largo | 3 | 30 | 46.7 x 317.6 cm | si | 5 | 0.00 cm |
| vestido cintura marcada | 6 | 24 | 60.5 x 163.3 cm | si | 9 | 0.19 cm |

Casos: 121. Con problemas: 0.

- **La boca de la pierna pedida no se podia usar (arreglado).** Con `boca_cm` por
  encima de 31 cm en el talle M, el pantalon no cerraba: la entrepierna de la
  espalda salia hasta 1,35 cm mas larga que la de la delantera y el verificador
  rechazaba el molde, asi que la pantalla devolvia el error interno. Lo mismo con
  el short por debajo de 19 cm. Ahora `armar_corte` acerca la boca pedida de a
  1 cm a la de la formula y avisa, como ya hacia con la holgura de cadera (D106).
  Maximo viable medido: 31 cm en el talle M del pantalon, 38 cm en el 3XL, 32 cm
  en el short M.
- **El `.ffbrc` del pantalon y del short no se podia exportar (arreglado).** El
  exportador armaba la lista de piezas a mano con los nombres de la pollera
  (`trasera`, `delantera`) y el pantalon tiene `delantera` y `espalda`: tiraba
  `KeyError: pieza desconocida: trasera`. Ahora las piezas salen del patron, asi
  que tambien viajan los bolsillos, y se exportan las costuras de entrepierna
  ademas de las de costado.
- **El volado 4 de la pollera se exportaba incompleto (arreglado).** Esa pieza se
  corta cuatro veces (`cut=4`) y el `.ffbrc` escribia una sola copia: el motor de
  3D simulaba un cuarto del volado. Ahora escribe un panel por copia, en pares
  espejados, y ademas exporta las costuras de los volados entre si y contra el
  costado, que tampoco viajaban: la pollera con volados paso de 1 costura
  exportada a 9. Ya no hay `xfail`.
