# Filas repetidas de MODIS (bow tie, D28) y la potencia contra MIROVA. Preregistro, S247, 2026-12-28

Escrito antes de bajar un solo gránulo de esta cohorte. No cambia producción: adoptar algo exige el sí del dueño (A45).

## Por qué

MODIS barre con diez detectores a la vez. Cuando mira muy de lado, cada barrido ve una franja más ancha y pisa a los vecinos:
el mismo suelo sale dos veces. VIIRS borra esas filas a bordo; MODIS no. MIROVA dice que las identifica y elimina antes de
pasar a su grilla (Coppola et al. 2013, 2023). Nuestra vía interpola con todas.

Lo que ya se vio (S247, `angulo.py`, noche, 1-mar a 27-dic, alertas de 0,5 MW o más de la tabla): VIIRS 375 y 750 dan 1,00 en
todos los ángulos; MODIS da 0,97, 1,04 y 1,00 hasta 50 grados y 1,22 sobre 50 (n 27). S162 (MOD-E) ya probó quitar las
filas: con 4 pasadas que cambiaban, el efecto en la potencia quedó SIN DATO y dependía de qué copia se conserva.

## Cohorte

Todas las pasadas MODIS de los 11 volcanes con alerta en la tabla de MIROVA, de noche (1-mar a 27-dic) y de día (1-sep a
27-dic), publicadas o no por nosotros, más las que publicamos con MIROVA en 0. `objetivos.json`. Producto Standard.

## Métodos (definidos en `experiments/_s162_modis_bowtie/real/comun.py`, salvo el tercero)

- `anterior`: se quita del barrido lo que el anterior ya cubrió.
- `siguiente`: se quita lo que el siguiente cubre.
- `central`: la franja común se corta por la mitad y cada barrido conserva su lado, sin quitar nunca las dos copias. Es
  la poda simétrica que VIIRS hace a bordo.

Se corre el código de producción (`calcular_vrp_granulo`) con los mismos ángulos de la pasada; sólo cambia qué píxeles entran.

## Control del instrumento

Sin quitar nada, la potencia tiene que ser la publicada (margen 1 %) en al menos 95 % de las pasadas Standard. Bajo 15
grados, los tres métodos tienen que cambiar la potencia menos de 2 % en mediana. Si un control falla, no se lee el resto.

## Regla

Medida: valor absoluto del logaritmo de nuestra potencia sobre la de MIROVA, por pasada nocturna de 0,5 MW o más, sobre 35 grados.

1. Mitad A (día del mes impar): se elige el método con menor mediana.
2. Mitad B (día par): el elegido CUMPLE si baja la mediana en 25 % o más contra «todos», gana en más pasadas de las que
   pierde con prueba de signos p < 0,05 (dos colas), y la razón mediana sobre 50 grados queda entre 0,90 y 1,10.
3. Veto, en toda la cohorte: ninguna alerta de 1 MW o más que hoy se publica deja de publicarse.
4. Bajo 35 grados informa y no decide. El día informa y no decide: son 27 alertas y casi todas de un volcán.

Si no CUMPLE, D28 queda descartada como causa de la dispersión y no se prueba otra variante con esta cohorte.

Adenda, antes de tener recortes: se suman 5 pasadas MODIS diurnas de marzo a agosto (D39, S234). Sólo informan.
