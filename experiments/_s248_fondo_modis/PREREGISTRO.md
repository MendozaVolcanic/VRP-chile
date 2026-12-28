# El fondo que MIROVA resta en MODIS. Preregistro, S248, 2026-12-28

Escrito antes de bajar un solo gránulo de esta cohorte. No cambia producción (A45).

## Por qué

La potencia es la radiancia de las celdas calientes menos la del suelo que habría si no hubiera foco. En las pasadas en que alertamos las mismas
celdas, la radiancia caliente de MODIS es la de MIROVA, pero el fondo coincide sólo en 16 de 121 (VIIRS 375: 548 de 639 bajo 45 grados). La vía heredó para MODIS el
fondo del código que MIROVA publicó para VIIRS 750. El artículo de MODIS (Coppola et al. 2016) habla de la media de los píxeles que rodean al grupo.

## Cohorte

`objetivos.json`: las pasadas MODIS de Chile del archivo público de MIROVA v2.5 (OSF) del 15-feb al 31-dic de 2025. Traen número de celdas, radiancia caliente
y fondo. Las de día sólo informan. Explorado antes, en recortes de 2026: el fondo tomado de la banda 21 calza peor y queda descartado (`explora_2026_banda21.py`).

## Pasos

1. **Grilla.** Se elige, en los meses impares y sólo con la radiancia caliente, la forma de armarla (filas repetidas, triángulos) que más
   veces da el mismo valor de MIROVA a 0,1 % con el mismo número de celdas. El fondo no interviene.
2. **Regla del fondo.** En las pasadas de meses impares con radiancia caliente igual (0,5 %), se busca la regla que reproduce el fondo. Se puede probar cualquier
   cantidad de reglas, y se informa cuántas.
3. **Juicio, una sola vez, en los meses pares.** CUMPLE si el fondo coincide a 0,5 % en 70 % o más de las pasadas con radiancia caliente igual, y en más pasadas
   que el fondo de hoy con prueba de signos p < 0,01.
4. Si cumple, se aplica sin ajustar nada a las pasadas de 2026 (recortes de S247) y se informa la fracción a 1 % de la potencia de la tabla, de noche y de día.

Si ninguna regla llega a 50 % en los meses impares, no se abre el juicio: queda SIN DATO y se dice qué se probó.
