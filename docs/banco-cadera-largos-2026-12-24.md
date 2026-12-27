# Banco: cadera y largos como objetivos declarados (24-dic-2026)

Antes de D109 ningun molde declaraba la cadera ni el largo como objetivo: la
cadera vivia en `meta`, que no controla nadie, y el largo no existia. Un molde
con la cadera mal trazada se entregaba igual.

Despues, pollera, pantalon, short y vestido declaran los tres objetivos y la
matriz de cortabilidad falla si alguno deja de cerrar. La cadera se mide sobre
la geometria dibujada: de la linea central de cada pieza a su costado, a la
altura de la cadera, por dos (los paneles van a la mitad). El largo, de la
cintura al bajo sobre el centro de la prenda.

La columna `desvio` es la diferencia entre lo que el molde mide y lo que
declara. Todo cero quiere decir que la geometria cumple lo que promete.

Se regenera con `python scripts/banco_cadera_largos.py`.

| caso | cadera pedida | cadera medida | desvio | largo pedido | largo declarado | largo medido | desvio |
|---|---|---|---|---|---|---|---|
| pollera XS | 87.0 | 87.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| pollera S | 95.0 | 95.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| pollera M | 103.0 | 103.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| pollera L | 111.0 | 111.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| pollera XL | 119.0 | 119.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| pollera 2XL | 127.0 | 127.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| pollera 3XL | 135.0 | 135.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| pantalon XS | 88.0 | 88.0 | +0.00 | - | 104.0 | 104.0 | +0.00 |
| pantalon S | 96.0 | 96.0 | +0.00 | - | 104.0 | 104.0 | +0.00 |
| pantalon M | 104.0 | 104.0 | +0.00 | - | 104.0 | 104.0 | +0.00 |
| pantalon L | 112.0 | 112.0 | +0.00 | - | 104.0 | 104.0 | +0.00 |
| pantalon XL | 120.0 | 120.0 | +0.00 | - | 104.0 | 104.0 | +0.00 |
| pantalon 2XL | 128.0 | 128.0 | +0.00 | - | 104.0 | 104.0 | +0.00 |
| pantalon 3XL | 136.0 | 136.0 | +0.00 | - | 104.0 | 104.0 | +0.00 |
| short XS | 88.0 | 88.0 | +0.00 | - | 68.5 | 68.5 | +0.00 |
| short S | 96.0 | 96.0 | +0.00 | - | 70.3 | 70.3 | +0.00 |
| short M | 104.0 | 104.0 | +0.00 | - | 71.7 | 71.7 | +0.00 |
| short L | 112.0 | 112.0 | +0.00 | - | 73.1 | 73.1 | +0.00 |
| short XL | 120.0 | 120.0 | +0.00 | - | 74.5 | 74.5 | +0.00 |
| short 2XL | 128.0 | 128.0 | +0.00 | - | 75.9 | 75.9 | +0.00 |
| short 3XL | 136.0 | 136.0 | +0.00 | - | 77.3 | 77.3 | +0.00 |
| vestido XS | 87.0 | 87.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| vestido S | 95.0 | 95.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| vestido M | 103.0 | 103.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| vestido L | 111.0 | 111.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| vestido XL | 119.0 | 119.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| vestido 2XL | 127.0 | 127.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| vestido 3XL | 135.0 | 135.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| pollera largo=35.0 | 103.0 | 103.0 | +0.00 | 35.0 | 35.0 | 35.0 | +0.00 |
| pollera largo=100.0 | 103.0 | 103.0 | +0.00 | 100.0 | 100.0 | 100.0 | +0.00 |
| pollera vuelo=20.0 | 103.0 | 103.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| pollera cintura=elastica | 103.0 | 103.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| pollera pinzas=ninguna | 103.0 | 103.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| pollera volados=2 | 104.0 | 104.0 | +0.00 | - | 70.0 | 70.0 | +0.00 |
| pollera volados=4 largo=95.0 | 104.0 | 104.0 | +0.00 | 95.0 | 95.0 | 95.0 | -0.00 |
| pantalon largo=95.0 | 104.0 | 104.0 | +0.00 | 95.0 | 95.0 | 95.0 | +0.00 |
| pantalon boca_cm=56.0 | 104.0 | 104.0 | +0.00 | - | 104.0 | 104.0 | +0.00 |
| pantalon cintura=elastica | 104.0 | 104.0 | +0.00 | - | 104.0 | 104.0 | +0.00 |
| pantalon boca_cm=60.0 | 136.0 | 136.0 | +0.00 | - | 104.0 | 104.0 | +0.00 |
| short largo=32.0 | 104.0 | 104.0 | +0.00 | 32.0 | 58.7 | 58.7 | +0.00 |
| short largo=58.0 | 104.0 | 104.0 | +0.00 | 58.0 | 84.7 | 84.7 | +0.00 |
| vestido largo=40.0 | 103.0 | 103.0 | +0.00 | 40.0 | 40.0 | 40.0 | +0.00 |
| vestido largo=110.0 | 103.0 | 103.0 | +0.00 | 110.0 | 110.0 | 110.0 | +0.00 |
| vestido vuelo=10.0 | 103.0 | 103.0 | +0.00 | - | 60.0 | 60.0 | +0.00 |
| pollera medidas={'cintura': 104.0, 'cadera': 128.0} largo=100.0 | 131.0 | 131.0 | +0.00 | 100.0 | 100.0 | 100.0 | +0.00 |
| pantalon medidas={'tiro': 33.0, 'cadera': 106.0} | 110.0 | 110.0 | +0.00 | - | 104.0 | 104.0 | +0.00 |

Cadera pedida: la del talle o la medida propia, mas la holgura de la prenda.
Largo pedido: el del molde. En el short es el del pedido mas el tiro, que el
trazado suma para poder cerrar la pierna (deuda declarada en D109).
Medidas del talle M: busto 94, cintura 76, cadera 100
