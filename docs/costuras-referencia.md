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
márgenes de corte. Medición con la curva de talles comercial (EN 13402-3, D111), al commit e02c8ba.

## Remera (punto), talles XS a 3XL


| talle | costura | lado A (mm) | lado B (mm) | dif (mm) | dif % |
|---|---|---|---|---|---|
| XS | hombro | 120.0 | 120.0 | +0.0 | +0.0% |
| XS | costado | 394.0 | 394.0 | +0.0 | +0.0% |
| XS | copa_sisa_espalda | 202.0 | 202.0 | +0.0 | +0.0% |
| XS | copa_sisa_delantera | 206.8 | 206.8 | +0.0 | +0.0% |
| XS | manga_tubo | 83.0 | 83.0 | +0.0 | +0.0% |
| XS | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| XS | cuello_escote | 419.9 | 356.9 | +0.0 | +17.6% |
| S | hombro | 122.5 | 122.5 | +0.0 | +0.0% |
| S | costado | 390.0 | 390.0 | +0.0 | +0.0% |
| S | copa_sisa_espalda | 206.3 | 206.3 | +0.0 | +0.0% |
| S | copa_sisa_delantera | 210.8 | 210.8 | +0.0 | +0.0% |
| S | manga_tubo | 80.7 | 80.7 | +0.0 | +0.0% |
| S | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| S | cuello_escote | 429.8 | 365.3 | +0.0 | +17.6% |
| M | hombro | 125.0 | 125.0 | +0.0 | +0.0% |
| M | costado | 386.0 | 386.0 | +0.0 | +0.0% |
| M | copa_sisa_espalda | 220.7 | 210.7 | +10.0 | +4.7% |
| M | copa_sisa_delantera | 224.9 | 214.9 | +10.0 | +4.7% |
| M | manga_tubo | 78.5 | 78.5 | +0.0 | +0.0% |
| M | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| M | cuello_escote | 439.7 | 373.7 | +0.0 | +17.6% |
| L | hombro | 127.5 | 127.5 | +0.0 | +0.0% |
| L | costado | 382.0 | 382.0 | +0.0 | +0.0% |
| L | copa_sisa_espalda | 215.3 | 215.3 | +0.0 | +0.0% |
| L | copa_sisa_delantera | 219.1 | 219.1 | +0.0 | +0.0% |
| L | manga_tubo | 76.2 | 76.2 | +0.0 | +0.0% |
| L | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| L | cuello_escote | 449.6 | 382.2 | +0.0 | +17.6% |
| XL | hombro | 130.0 | 130.0 | +0.0 | +0.0% |
| XL | costado | 378.0 | 378.0 | +0.0 | +0.0% |
| XL | copa_sisa_espalda | 219.9 | 219.9 | +0.0 | +0.0% |
| XL | copa_sisa_delantera | 223.4 | 223.4 | +0.0 | +0.0% |
| XL | manga_tubo | 74.0 | 74.0 | +0.0 | +0.0% |
| XL | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| XL | cuello_escote | 459.5 | 390.6 | +0.0 | +17.6% |
| 3XL | hombro | 136.2 | 136.3 | +0.0 | +0.0% |
| 3XL | costado | 368.0 | 368.0 | +0.0 | +0.0% |
| 3XL | copa_sisa_espalda | 231.8 | 231.8 | +0.0 | +0.0% |
| 3XL | copa_sisa_delantera | 234.6 | 234.6 | +0.0 | +0.0% |
| 3XL | manga_tubo | 68.4 | 68.4 | +0.0 | +0.0% |
| 3XL | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| 3XL | cuello_escote | 484.4 | 411.7 | +0.0 | +17.6% |

## Buzo


| talle | costura | lado A (mm) | lado B (mm) | dif (mm) | dif % |
|---|---|---|---|---|---|
| XS | hombro | 120.0 | 120.0 | +0.0 | +0.0% |
| XS | costado | 434.0 | 434.0 | +0.0 | +0.0% |
| XS | copa_sisa_espalda | 205.7 | 205.7 | +0.0 | +0.0% |
| XS | copa_sisa_delantera | 209.8 | 209.8 | +0.0 | +0.0% |
| XS | manga_tubo | 462.6 | 462.6 | +0.0 | +0.0% |
| XS | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| XS | cuello_escote | 419.9 | 356.9 | +0.0 | +17.6% |
| XS | puno_manga | 196.2 | 218.0 | +0.0 | -10.0% |
| XS | puno_anillo | 70.0 | 70.0 | +0.0 | +0.0% |
| XS | cinturilla_anillo | 80.0 | 80.0 | +0.0 | +0.0% |
| XS | cinturilla_cuerpo | 980.0 | 882.0 | +0.0 | +11.1% |
| S | hombro | 122.5 | 122.5 | +0.0 | +0.0% |
| S | costado | 430.0 | 430.0 | +0.0 | +0.0% |
| S | copa_sisa_espalda | 210.3 | 210.3 | +0.0 | +0.0% |
| S | copa_sisa_delantera | 214.1 | 214.1 | +0.0 | +0.0% |
| S | manga_tubo | 460.5 | 460.5 | +0.0 | +0.0% |
| S | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| S | cuello_escote | 429.8 | 365.3 | +0.0 | +17.6% |
| S | puno_manga | 199.8 | 222.0 | +0.0 | -10.0% |
| S | puno_anillo | 70.0 | 70.0 | +0.0 | +0.0% |
| S | cinturilla_anillo | 80.0 | 80.0 | +0.0 | +0.0% |
| S | cinturilla_cuerpo | 1020.0 | 918.0 | +0.0 | +11.1% |
| M | hombro | 125.0 | 125.0 | +0.0 | +0.0% |
| M | costado | 426.0 | 426.0 | +0.0 | +0.0% |
| M | copa_sisa_espalda | 215.1 | 215.1 | +0.0 | +0.0% |
| M | copa_sisa_delantera | 218.5 | 218.5 | +0.0 | +0.0% |
| M | manga_tubo | 458.4 | 458.4 | +0.0 | +0.0% |
| M | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| M | cuello_escote | 439.7 | 373.7 | +0.0 | +17.6% |
| M | puno_manga | 202.5 | 225.0 | +0.0 | -10.0% |
| M | puno_anillo | 70.0 | 70.0 | +0.0 | +0.0% |
| M | cinturilla_anillo | 80.0 | 80.0 | +0.0 | +0.0% |
| M | cinturilla_cuerpo | 1060.0 | 954.0 | +0.0 | +11.1% |
| L | hombro | 127.5 | 127.5 | +0.0 | +0.0% |
| L | costado | 422.0 | 422.0 | +0.0 | +0.0% |
| L | copa_sisa_espalda | 219.9 | 219.9 | +0.0 | +0.0% |
| L | copa_sisa_delantera | 223.0 | 223.0 | +0.0 | +0.0% |
| L | manga_tubo | 456.3 | 456.3 | +0.0 | +0.0% |
| L | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| L | cuello_escote | 449.6 | 382.2 | +0.0 | +17.6% |
| L | puno_manga | 205.2 | 228.0 | +0.0 | -10.0% |
| L | puno_anillo | 70.0 | 70.0 | +0.0 | +0.0% |
| L | cinturilla_anillo | 80.0 | 80.0 | +0.0 | +0.0% |
| L | cinturilla_cuerpo | 1100.0 | 990.0 | +0.0 | +11.1% |
| XL | hombro | 130.0 | 130.0 | +0.0 | +0.0% |
| XL | costado | 418.0 | 418.0 | +0.0 | +0.0% |
| XL | copa_sisa_espalda | 224.7 | 224.7 | +0.0 | +0.0% |
| XL | copa_sisa_delantera | 227.6 | 227.6 | +0.0 | +0.0% |
| XL | manga_tubo | 454.2 | 454.2 | +0.0 | +0.0% |
| XL | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| XL | cuello_escote | 459.5 | 390.6 | +0.0 | +17.6% |
| XL | puno_manga | 208.8 | 232.0 | +0.0 | -10.0% |
| XL | puno_anillo | 70.0 | 70.0 | +0.0 | +0.0% |
| XL | cinturilla_anillo | 80.0 | 80.0 | +0.0 | +0.0% |
| XL | cinturilla_cuerpo | 1140.0 | 1026.0 | +0.0 | +11.1% |
| 3XL | hombro | 136.2 | 136.3 | +0.0 | +0.0% |
| 3XL | costado | 408.0 | 408.0 | +0.0 | +0.0% |
| 3XL | copa_sisa_espalda | 237.3 | 237.3 | +0.0 | +0.0% |
| 3XL | copa_sisa_delantera | 239.4 | 239.4 | +0.0 | +0.0% |
| 3XL | manga_tubo | 449.2 | 449.2 | +0.0 | +0.0% |
| 3XL | cuello_anillo | 35.0 | 35.0 | +0.0 | +0.0% |
| 3XL | cuello_escote | 484.4 | 411.7 | +0.0 | +17.6% |
| 3XL | puno_manga | 216.0 | 240.0 | +0.0 | -10.0% |
| 3XL | puno_anillo | 70.0 | 70.0 | +0.0 | +0.0% |
| 3XL | cinturilla_anillo | 80.0 | 80.0 | +0.0 | +0.0% |
| 3XL | cinturilla_cuerpo | 1240.0 | 1116.0 | +0.0 | +11.1% |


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
