# Triángulos en grados o en metros: VIIRS contra MIROVA. Preregistro, S247, 2026-12-28

Escrito antes de bajar un solo gránulo de esta cohorte. No cambia producción (A45).

## Por qué

Para llevar los píxeles del satélite a la grilla, MIROVA y nosotros interpolamos dentro de triángulos que unen píxeles vecinos. A 37 grados sur un grado de
longitud mide 20 % menos que uno de latitud: si los triángulos se trazan en grados, algunos unen otros píxeles que si se trazan en metros. Donde hay un foco chico, eso
cambia cuánto calor recibe la celda del cráter y si pasa el umbral.

Nosotros los trazamos en metros. Dos búsquedas independientes de hoy apuntan a que MIROVA usa grados: sus GeoTIFF de MODIS Terra (celdas idénticas) y 20
recortes diurnos de Chillán (S232), donde aparecen las 6 alertas perdidas con su potencia al centésimo y ninguna de más. Esos 20 y los otros recortes ya
vistos se excluyen de la decisión.

## Cohorte (`objetivos.json`, 1.232 pasadas, 1-mar a 27-dic de noche, 1-sep a 27-dic de día)

Todas las alertas de 1 MW o más de la tabla, todas las diurnas, todas las que no mostramos y todas las que publicamos con MIROVA en 0; más muestras al azar (semilla 247) de
alertas débiles y de pasadas en que los dos callamos, cerca y lejos del umbral.

## Brazos

- `metros`: producción. Tiene que repetir lo publicado (margen 1 %) en 95 % de las pasadas o no se lee nada más.
- `grados`: el Delaunay sobre longitud y latitud. Nada más cambia.
- `inverso`: control. El mismo estiramiento en el sentido contrario. Si también mejora, lo que ayuda es mover los triángulos y no los grados.

## Regla, por banda y por turno (cuatro grupos), sin las pasadas ya vistas (`ya_vistas.json`)

1. **Potencia:** la fracción de alertas que quedan a 1 % o a 0,01 MW de MIROVA sube 10 puntos o más, con prueba de signos pareada p < 0,01.
2. **Alertas:** de las de 1 MW o más, `grados` muestra al menos tantas como `metros`.
3. **De más:** las pasadas con MIROVA en 0 que alertan, cada estrato con su peso, no aumentan.
4. `grados` le gana a `inverso` en 1.

CUMPLE si los cuatro grupos pasan 2, 3 y 4, y al menos tres pasan 1. Se informa cada alerta que se pierda, con nombre y hora.
