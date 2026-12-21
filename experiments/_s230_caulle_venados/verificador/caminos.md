# Caminos por los que el estudio podria equivocarse sobre Los Venados (escrito antes de leer resultados)

1. Geometria: coordenadas de las areas desplazadas (geolocalizacion NOAA 20-76 m), radio 0,6 km de Los Venados contra pixel de 375 m (pocos pixeles, efecto de borde); disco que se solapa con otra area o con el cráter; correccion de geolocalizacion que mueve pixeles hacia un area.
2. Cobertura: pasadas con disco parcialmente fuera del recorte, borde de franja (cenit alto, pixeles agrandados), pasadas desiguales entre areas (comparar solo en pasadas comunes), nubes.
3. Fondo: anillo (mediana) contaminado por otra area caliente (Azufral/Sopas cerca), nieve/altitud (gradiente topografico), anillo que cae fuera del recorte.
4. Controles: discos de control no independientes (solapados), control que incluye calor real, controles en el flanco con altitud distinta (sesgo), numero de controles por radio distinto, el radio de las areas (2,2 / 0,6 / 0,3) cambia el nulo.
5. Estadistica: fraccion de controles bajo la media del area es un percentil, no un p valor; multiples comparaciones; autocorrelacion entre pasadas; media dominada por pocas pasadas; vrp_mw puede ser negativo; diferencia de medias en pasadas comunes vs todas.
6. Producto de datos: I4 saturacion, desfase I4-I5, geolocalizacion corregida vs sin corregir, NODD vs L1B, destellos SAA, calibracion.
7. Preregistro: reglas escritas despues de ver datos, commit posterior a la medida, cambios de CRLF, criterios aplicados distinto, decisiones post hoc no declaradas.
8. Interpretacion: no detectar != no hay calor; VRP radiada != temperatura de fumarola; potencia de 0,3-0,6 km vs resolucion de 375 m; control positivo (inyeccion) sensibilidad.
