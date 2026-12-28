# MODIS con las tres piezas de MIROVA: ¿enciende falsas? Preregistro, S248, 2026-12-28

Escrito antes de correr ninguna de estas pasadas con el método nuevo. No cambia producción (A45).

**Método nuevo:** filas repetidas fuera (por columna, la fila cuya latitud no pasa la última del barrido anterior), triángulos en grados y fondo por celda (media de
las vecinas no alertadas en una ventana de 3, 5 o 7 celdas según haya hasta 4, hasta 30 o más alertadas). Cada pieza salió de lo que publica MIROVA, no de esta prueba.

**Por qué falta esto.** Las pasadas ya medidas son las que alertó MIROVA o alertamos nosotros. Ahí el método nuevo no pierde alertas y quita 7 de 14 falsas, pero esas falsas
se eligieron porque hoy alertan. Falta saber si se encienden otras.

**Cohorte.** Noche: los 413 recortes de S162 de pasadas en que MIROVA no alertó (sin los de tarde). Sin ángulos del Sol guardados: se fijan de noche. Día:
`objetivos.json`, del 1-sep al 27-dic, pasadas en que los dos callamos: todas las de Nevados de Chillán y 120 al azar (semilla 248) de los otros diez.

**Regla.** De noche y de día por separado, contando alertas de cumbre con MIROVA en 0. En estas pasadas nuevas más las falsas ya conocidas de la cohorte de S247
del mismo turno, el método nuevo no publica más que el de hoy. Si se enciende alguna, va con nombre y hora. CUMPLE si los dos turnos pasan.
