# Elegido con los meses impares, antes de abrir los pares (S248)
Grilla: `lat_g` (filas repetidas fuera por latitud, conserva el barrido anterior; triángulos en grados). Regla: `propio 3`, cada alertada resta la media de sus
vecinas no alertadas en la ventana de 3 x 3; se probaron 90 reglas por 2 bandas en 3 grillas. Si alguna alertada no tiene vecina libre, la pasada cuenta como no igualada.
Contra «hoy»: `vrp_mirova` de producción (halo e interpolación) en la misma grilla y con las mismas celdas.
2026-12-28T17:16Z
Extension fijada con los impares antes de mirar los pares con N>=5: ventana k = 3 si n<=4, 5 si n<=30, 7 si mas (cortes de MIROVA_VIIRS750_VRP.m). 2026-12-28T17:21Z
