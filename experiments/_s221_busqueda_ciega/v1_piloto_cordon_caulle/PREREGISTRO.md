# Búsqueda ciega de exceso térmico persistente bajo el umbral: preregistro (S221, pieza 4)

Escrito antes de calcular ningún resultado por celda. Pieza aprobada por Nicolás el 2026-12-12 (vía la coordinadora
S221). Cualquier cambio posterior a estas reglas se anota abajo con fecha y motivo, y la lectura lo dice.

## Pregunta

¿Qué celdas de 375 m de la grilla de un volcán muestran, apilando muchas noches, un exceso persistente de la diferencia
BT(I04) menos BT(I05) frente a celdas de su misma altura, que no se explique por el azar ni por artefactos conocidos?
Una celda así es candidata a campo geotermal (foco chico y caliente dentro del píxel: sube mucho más la radiancia a
3,7 µm que a 11 µm; INFORME_SOPAS_VIIRS.md §0).

## Datos del piloto (Cordón Caulle)

- Recortes VIIRS 375 nocturnos (NOAA-20 y NOAA-21) de la sesión «Señal térmica persistente»:
  `D:\vrp-trabajo\temporales\s220\senal_persistente\sopas_viirs\recortes\*.npz`, del 2025-12-15 al 2026-11-30,
  caja de ±12 km alrededor de Las Sopas. Sólo lectura.
- Grilla VIIRS 375 de la vía para Cordón Caulle y funciones de producción `remuestrear_grilla` y
  `radiancia_a_temperatura` (copia de `pipeline/mirova_v750_codigo.py` en `...\senal_persistente\datos\`), igual que
  `v3_apilar.py`.
- Altura media por celda: DEM Copernicus GLO-30 ya calculado (`dem_grilla375.npz`).
- **Ventana principal: verano y otoño, del 2025-12-15 al 2026-05-31** (la de más contraste según la etapa 2b; en julio
  y agosto la señal de Las Sopas cae al ruido). Invierno y primavera se informan aparte, sin decidir nada con ellos.

## Estadístico

- Por pasada y por celda c: d(c) = X(c) menos la mediana de X en los controles válidos de c, con X = BT(I04) menos
  BT(I05).
- Controles de c: celdas con altura media a ±100 m de la de c, a 4 a 12 km de c, y a 1,5 km o más de los campos
  conocidos (los cinco de Dorsch 2003 y los dos focos persistentes) y a 4 km o más del cráter 2011 (como v3). Se
  excluyen los conocidos de los controles porque son calor conocido; no se excluye nada más.
- Nube (como v3): un control vale si su BT(I05) no está más de 8 K bajo la mediana de BT(I05) de los controles de c;
  la celda c vale en esa pasada si su BT(I05) cumple lo mismo y vale la mitad o más de sus controles.
- Apilado: m(c) = media de d(c) en las pasadas válidas de la ventana. Además m_A(c) y m_B(c): la misma media sólo en
  las noches pares y sólo en las impares (día juliano de la noche local), que son dos muestras independientes de las
  mismas estaciones; y f(c) = fracción de pasadas válidas con d(c) > 0.
- Una celda entra al análisis si tiene 40 o más pasadas válidas en cada mitad.

## Conjunto nulo (A110)

Celdas a 3 km o más de todo calor conocido (cráter 2011, cinco campos de Dorsch, dos focos persistentes), fuera del
agua (polígonos JRC de `frontend/agua/` más 375 m de margen) y a 1 km o más del borde del recorte. Se usa para fijar
los umbrales y para medir cuántas candidatas da el método donde no esperamos nada.

## Criterio de candidata (primario)

Una celda es candidata si cumple las tres:

1. **Replicación en mitades independientes:** m_A(c) mayor que el percentil 99,5 de m_A en el conjunto nulo, y m_B(c)
   mayor que el percentil 99,5 de m_B en el nulo. Si las mitades fueran independientes, el azar daría
   0,005 × 0,005 = 2,5 × 10⁻⁵ por celda, unas 0,1 candidatas falsas en ~4.000 celdas. Éste es el control de
   comparaciones múltiples.
2. **Persistencia:** f(c) ≥ 0,6.
3. **No es agua** (centro fuera de los polígonos JRC).

Celdas candidatas vecinas (8-conexas) forman un sitio; el sitio se ubica en su celda de mayor m.

## Control secundario de comparaciones múltiples

p(c) = fracción de celdas nulas con m mayor o igual que m(c) (ventana completa); Benjamini-Hochberg con q = 0,05 sobre
todas las celdas analizadas. Se informa la coincidencia con el criterio primario; no decide.

## Artefactos: se marcan, no se excluyen

Por sitio se informa: si cae en bosque (polígonos de la pieza 2, `frontend/experimental/vegetacion/`), a menos de
375 m del agua, pendiente media mayor que 25° o ladera con orientación norte (más sol de día en el hemisferio sur, A69),
y si el exceso se sostiene con cenit del sensor ≤ 40° y > 40°, y en NOAA-20 y NOAA-21 por separado.

## Qué decide el piloto

- **Sensibilidad (control positivo):** el método funciona si el cráter 2011, El Azufral y Las Sopas salen como
  candidatos (la celda del punto o una de sus 8 vecinas). Si alguno no sale, el método no está listo para ir a
  ciegas y se informa así, sin cambiar las reglas para que salga.
- **Especificidad (nulo):** el número de sitios candidatos dentro del conjunto nulo. Esperado por azar: menos de 1. Si
  salen varios, o son campos desconocidos o el método tiene un sesgo de terreno; lo juzga el geólogo con el mapa, y
  la lectura lo dice tal cual.
- Los Venados y Trahuilco (campos de Dorsch sin alertas publicadas) no son control: se informa si salen.
- **Costo** para escalar: bytes leídos por pasada, tiempo, disco, medidos; y proyección a la grilla completa de
  51 × 51 km de los 11 Tier A.

## Quién lee

La lectura del resultado contra este preregistro la revisa un verificador limpio en otro modelo, que ve el código, el
preregistro y las salidas, y no mi conclusión.

## Cambios posteriores

(ninguno)

## Lectura del piloto (2026-12-13, después del verificador limpio)

- Control positivo: salen el cráter 2011, Las Sopas y El Azufral; sólo el cráter supera todo el nulo. Las Sopas y El
  Azufral caen dentro de la cola del nulo.
- El supuesto de independencia entre noches pares e impares es falso (corr 0,87 en el nulo): 7 celdas nulas pasan el
  criterio, contra 0,06 esperadas. Los dos sitios del flanco del Puyehue son la tasa de falsos del método, no
  candidatos.
- Desviaciones de código no preregistradas: mínimo de 20 controles por celda (ciega.py:123) y piso de p en el control
  secundario (ciega.py:157).
- Conclusión: el método v1 no está listo para ir a ciegas. No se escala. Veredicto: verificador\VEREDICTO.md.
