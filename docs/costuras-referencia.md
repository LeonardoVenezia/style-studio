# Largos de costura de referencia

Largos de cada costura declarada, por talle, medidos con el mismo motor que
verifica el molde. Es la tabla contra la que se compara cualquier molde nuevo:
el del PDF, el de un `.ffbrc`, o el que mida otro carril. No fija nada; los
tests fijan la forma, esto imprime los números para mirarlos.

Se regenera con:

```
python scripts/tabla_costuras.py remera
python scripts/tabla_costuras.py buzo --talles XS,M,3XL
```

Cada costura se resuelve contra las piezas trazadas y se suma el largo de sus
tramos, descontando el embebido declarado (`ease_cm`). Milímetros, molde sin
márgenes de corte. Medición al commit b83a1a7.

## Remera (punto), talles XS a 3XL




| talle | costura | lado A (mm) | lado B (mm) | dif (mm) | dif % |
|---|---|---|---|---|---|
| XS | hombro | 113.8 | 113.8 | +0.0 | +0.0% |
| XS | costado | 404.0 | 404.0 | +0.0 | +0.0% |
| XS | copa_sisa_espalda | 191.8 | 191.8 | +0.0 | +0.0% |
| XS | copa_sisa_delantera | 197.4 | 197.4 | +0.0 | +0.0% |
| XS | manga_tubo | 88.6 | 88.6 | +0.0 | +0.0% |
| XS | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| XS | cuello_escote | 395.1 | 335.9 | +0.0 | +17.6% |
| S | hombro | 120.0 | 120.0 | +0.0 | +0.0% |
| S | costado | 394.0 | 394.0 | +0.0 | +0.0% |
| S | copa_sisa_espalda | 202.0 | 202.0 | +0.0 | +0.0% |
| S | copa_sisa_delantera | 206.8 | 206.8 | +0.0 | +0.0% |
| S | manga_tubo | 83.0 | 83.0 | +0.0 | +0.0% |
| S | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| S | cuello_escote | 419.9 | 356.9 | +0.0 | +17.6% |
| M | hombro | 126.2 | 126.2 | +0.0 | +0.0% |
| M | costado | 384.0 | 384.0 | +0.0 | +0.0% |
| M | copa_sisa_espalda | 213.0 | 213.0 | +0.0 | +0.0% |
| M | copa_sisa_delantera | 217.0 | 217.0 | +0.0 | +0.0% |
| M | manga_tubo | 77.4 | 77.4 | +0.0 | +0.0% |
| M | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| M | cuello_escote | 444.6 | 377.9 | +0.0 | +17.6% |
| L | hombro | 132.5 | 132.5 | +0.0 | +0.0% |
| L | costado | 374.0 | 374.0 | +0.0 | +0.0% |
| L | copa_sisa_espalda | 224.6 | 224.6 | +0.0 | +0.0% |
| L | copa_sisa_delantera | 227.8 | 227.8 | +0.0 | +0.0% |
| L | manga_tubo | 71.8 | 71.8 | +0.0 | +0.0% |
| L | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| L | cuello_escote | 469.5 | 399.0 | +0.0 | +17.6% |
| XL | hombro | 138.8 | 138.8 | +0.0 | +0.0% |
| XL | costado | 364.0 | 364.0 | +0.0 | +0.0% |
| XL | copa_sisa_espalda | 236.7 | 236.7 | +0.0 | +0.0% |
| XL | copa_sisa_delantera | 239.2 | 239.2 | +0.0 | +0.0% |
| XL | manga_tubo | 66.2 | 66.2 | +0.0 | +0.0% |
| XL | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| XL | cuello_escote | 494.3 | 420.2 | +0.0 | +17.6% |
| 3XL | hombro | 151.2 | 151.2 | +0.0 | +0.0% |
| 3XL | costado | 344.0 | 344.0 | +0.0 | +0.0% |
| 3XL | copa_sisa_espalda | 262.2 | 262.2 | +0.0 | +0.0% |
| 3XL | copa_sisa_delantera | 263.5 | 263.5 | +0.0 | +0.0% |
| 3XL | manga_tubo | 55.3 | 55.3 | +0.0 | +0.0% |
| 3XL | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| 3XL | cuello_escote | 544.1 | 462.5 | +0.0 | +17.6% |

Lo que la tabla dice del diseño:

- Copa contra sisa: cada mitad de la copa mide exactamente su sisa, diferencia
  0,0 mm en todos los talles. No es tolerancia: el ancho de bíceps y la forma de
  cada mitad se resuelven por bisección para que dé igual (D074). La copa no
  lleva holgura declarada.
- La única holgura de la remera es el rib, al 85 % del escote entero: la costura
  declara el lado del escote con `factor=2.0` y el embebido es el 15 % restante (D103).
- Hombro, costado y tubo de manga: los dos lados iguales por construcción.
- La altura de copa es 0,58 × la profundidad de sisa (tejido de punto, copa
  baja), así que la copa se acorta en proporción a la sisa.

## Buzo




| talle | costura | lado A (mm) | lado B (mm) | dif (mm) | dif % |
|---|---|---|---|---|---|
| XS | hombro | 113.8 | 113.8 | +0.0 | +0.0% |
| XS | costado | 444.0 | 444.0 | +0.0 | +0.0% |
| XS | copa_sisa_espalda | 194.6 | 194.6 | +0.0 | +0.0% |
| XS | copa_sisa_delantera | 199.6 | 199.6 | +0.0 | +0.0% |
| XS | manga_tubo | 468.0 | 468.0 | +0.0 | +0.0% |
| XS | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| XS | cuello_escote | 395.1 | 335.9 | +0.0 | +17.6% |
| XS | puno_manga | 189.0 | 210.0 | +0.0 | -10.0% |
| XS | puno_anillo | 70.0 | 70.0 | +0.0 | +0.0% |
| XS | cinturilla_anillo | 80.0 | 80.0 | +0.0 | +0.0% |
| XS | cinturilla_cuerpo | 880.0 | 792.0 | +0.0 | +11.1% |
| S | hombro | 120.0 | 120.0 | +0.0 | +0.0% |
| S | costado | 434.0 | 434.0 | +0.0 | +0.0% |
| S | copa_sisa_espalda | 205.7 | 205.7 | +0.0 | +0.0% |
| S | copa_sisa_delantera | 209.8 | 209.8 | +0.0 | +0.0% |
| S | manga_tubo | 462.5 | 462.5 | +0.0 | +0.0% |
| S | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| S | cuello_escote | 419.9 | 356.9 | +0.0 | +17.6% |
| S | puno_manga | 198.0 | 220.0 | +0.0 | -10.0% |
| S | puno_anillo | 70.0 | 70.0 | +0.0 | +0.0% |
| S | cinturilla_anillo | 80.0 | 80.0 | +0.0 | +0.0% |
| S | cinturilla_cuerpo | 980.0 | 882.0 | +0.0 | +11.1% |
| M | hombro | 126.2 | 126.2 | +0.0 | +0.0% |
| M | costado | 424.0 | 424.0 | +0.0 | +0.0% |
| M | copa_sisa_espalda | 217.4 | 217.4 | +0.0 | +0.0% |
| M | copa_sisa_delantera | 220.7 | 220.7 | +0.0 | +0.0% |
| M | manga_tubo | 457.4 | 457.4 | +0.0 | +0.0% |
| M | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| M | cuello_escote | 444.6 | 377.9 | +0.0 | +17.6% |
| M | puno_manga | 202.5 | 225.0 | +0.0 | -10.0% |
| M | puno_anillo | 70.0 | 70.0 | +0.0 | +0.0% |
| M | cinturilla_anillo | 80.0 | 80.0 | +0.0 | +0.0% |
| M | cinturilla_cuerpo | 1080.0 | 972.0 | +0.0 | +11.1% |
| L | hombro | 132.5 | 132.5 | +0.0 | +0.0% |
| L | costado | 414.0 | 414.0 | +0.0 | +0.0% |
| L | copa_sisa_espalda | 229.7 | 229.7 | +0.0 | +0.0% |
| L | copa_sisa_delantera | 232.3 | 232.3 | +0.0 | +0.0% |
| L | manga_tubo | 452.5 | 452.5 | +0.0 | +0.0% |
| L | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| L | cuello_escote | 469.5 | 399.0 | +0.0 | +17.6% |
| L | puno_manga | 207.0 | 230.0 | +0.0 | -10.0% |
| L | puno_anillo | 70.0 | 70.0 | +0.0 | +0.0% |
| L | cinturilla_anillo | 80.0 | 80.0 | +0.0 | +0.0% |
| L | cinturilla_cuerpo | 1180.0 | 1062.0 | +0.0 | +11.1% |
| XL | hombro | 138.8 | 138.8 | +0.0 | +0.0% |
| XL | costado | 404.0 | 404.0 | +0.0 | +0.0% |
| XL | copa_sisa_espalda | 242.4 | 242.4 | +0.0 | +0.0% |
| XL | copa_sisa_delantera | 244.3 | 244.3 | +0.0 | +0.0% |
| XL | manga_tubo | 447.4 | 447.4 | +0.0 | +0.0% |
| XL | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| XL | cuello_escote | 494.3 | 420.2 | +0.0 | +17.6% |
| XL | puno_manga | 216.0 | 240.0 | +0.0 | -10.0% |
| XL | puno_anillo | 70.0 | 70.0 | +0.0 | +0.0% |
| XL | cinturilla_anillo | 80.0 | 80.0 | +0.0 | +0.0% |
| XL | cinturilla_cuerpo | 1280.0 | 1152.0 | +0.0 | +11.1% |
| 3XL | hombro | 151.2 | 151.2 | +0.0 | +0.0% |
| 3XL | costado | 384.0 | 384.0 | +0.0 | +0.0% |
| 3XL | copa_sisa_espalda | 269.0 | 269.0 | +0.0 | +0.0% |
| 3XL | copa_sisa_delantera | 269.7 | 269.7 | +0.0 | +0.0% |
| 3XL | manga_tubo | 437.8 | 437.8 | +0.0 | +0.0% |
| 3XL | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| 3XL | cuello_escote | 544.1 | 462.5 | +0.0 | +17.6% |
| 3XL | puno_manga | 234.0 | 260.0 | +0.0 | -10.0% |
| 3XL | puno_anillo | 70.0 | 70.0 | +0.0 | +0.0% |
| 3XL | cinturilla_anillo | 80.0 | 80.0 | +0.0 | +0.0% |
| 3XL | cinturilla_cuerpo | 1480.0 | 1332.0 | +0.0 | +11.1% |

## Medición del carril 3D (23-dic-2026)

Tabla medida por el carril 3D sobre un `.ffbrc` cuyo origen está a confirmar:
el exportador del repo, en este commit, solo emite pollera y pantalón
(`scripts/ffbrc.py`), así que ese archivo no salió de nuestra herramienta tal
como está.

| costura | lado A (mm) | lado B (mm) | dif |
|---|---|---|---|
| 7 (copa contra sisa) | 197,0 | 194,7 | +1,2 % |
| 8 (copa contra sisa) | 196,6 | 186,9 | +5,2 % |
| 9 (copa contra sisa) | 196,6 | 189,8 | +3,6 % |
| 10 (copa contra sisa) | 197,0 | 191,6 | +2,8 % |
| 4 (hombro) | 115,1 | 115,5 | -0,4 % |

No coincide con ningún talle de este motor: la sisa más chica que sale es
191,8 mm (XS espalda) y ninguna da 195 mm, y los hombros de la tabla de arriba
salen iguales entre sí. La diferencia de 2,3 a 9,6 mm de copa de más que se ve
ahí no aparece en el generador: o el archivo es de otra herramienta, o la
medición incluye margen de costura.
