# Preregistro: destellos de la SAA en las alertas nocturnas VIIRS 375 de la vía (S223)

Escrito el 2026-12-14 hacia las 04:00 UTC, ANTES de leer ningún dato crudo de la muestra (sólo se leyó una pasada de
prueba de Láscar, 2026-12-13 05:48 NOAA-21, que no está en la muestra). Su sha256 queda en `SELLO.txt` antes de
correr `c6_medir_crudo.py`.

## Fenómeno y criterio (fuente)

- Sobre la Anomalía Magnética del Atlántico Sur (SAMA o SAA; de 110° O a 11° E y de 7° N a 55° S, cubre Chile) píxeles
  aislados de I4 se apartan del fondo 15 a 30 K de noche, con calidad «nominal», imitando un fuego; I5 no se ve
  afectado (Schroeder et al. 2014, RSE 143:85-96, p. PDF 4, §2.1).
- El efecto suele ser de un solo píxel disperso en regiones grandes; NASA aplica el filtro sólo a píxeles nocturnos
  aislados (p. PDF 6 y 7, §3.5).
- Filtro de NASA: en un anillo de 3 x 3 de M13 centrado en el píxel de 750 m que corresponde al de 375 m, si el M13 del
  centro no supera en 1 K a TODOS sus vecinos, el píxel baja a «baja confianza» (p. PDF 7, §3.5). En el ATBD v1.0 la
  cota es 2 K y el píxel que falla pasa a «sin fuego» (ATBD, p. PDF 12). Omisión conocida: fuentes chicas sin señal en
  M13, como antorchas de gas (p. PDF 7, §4.2).

## Lo medido antes del crudo (sólo records, scripts c1, c2, c3 y c5)

Aisladas (c2): alerta nocturna V375 de la vía con un solo píxel alertado, sin alerta en el V750 del mismo satélite a
menos de 5 min, ni en otra pasada (otro satélite) de 20 a 180 min. 2.257 en 43 volcanes desde 2025-02-15. Con lugar
único (ninguna otra alerta a una celda o menos): 1.524, mediana a 19,45 km del cráter.

## Qué se mide en el crudo (c6_medir_crudo.py)

Datos: SDR de NOAA en NODD (AWS, anónimo; SVI04, SVI05, SVM13, GITCO), no el L1B de NASA que usa la vía. Misma
cuenta digital del instrumento, otra calibración; para un contraste local de unos K no cambia el resultado. Se elige
NODD para no cargar LAADS con el token de producción mientras otras dos tandas leen de ahí.

Por píxel de la muestra (`muestra.json`, de `c5_clases_y_muestra.py`, semilla 20261214):
1. Píxel objetivo: en la ventana de 5 x 5 píxeles I alrededor del más cercano a la celda alertada (±750 m, porque la
   interpolación a la grilla corre el máximo), el de mayor dT4 = I4 - mediana de sus 8 vecinos.
2. dT4min = I4 - máximo de sus 8 vecinos (positivo: máximo local aislado).
3. dT5 = I5 - mediana de sus 8 vecinos.
4. dM13 = M13 del píxel M que lo contiene (fila // 2, columna // 2) - máximo de los 8 vecinos M13.
   Falla Schroeder si dM13 < 1 K; falla ATBD si dM13 < 2 K.
5. Nulo del filtro (A110): en el mismo recorte, 20 puntos al azar a 1,5 km o más del objetivo, con la misma selección
   del paso 1; tasa con que «pasan» el filtro donde no hay calor que buscar.

Estratos: U (aisladas de lugar único, 120: 60 de los 11 y 60 de los 32), R (aisladas de lugar recurrente, 40),
S (un píxel con par, 40), D (dos píxeles, 30), P (control positivo: 3 píxeles o más y 1 MW o más, en el píxel más
caliente, 40), X (todas las aisladas de 1 MW o más: 7).

## Predicciones y lectura (fijas antes de mirar)

- Si U son destellos: dT4 de 5 a 30 K en un píxel (dT4min > 0), dT5 cerca de 0 (menos de 0,5 K) y tasa de paso del
  filtro M13 parecida a la del nulo. Si U son calor débil o terreno: dT5 > 0,5 K y paso M13 mayor que el nulo.
- P debe pasar el filtro en su mayoría; la fracción de P que falla es la omisión del filtro sobre calor conocido.
- «Destello» (clase física) = falla Schroeder Y |dT5| < 0,5 K Y dT4min > 0.
- Fracción que el filtro quitaría: por estrato, extrapolada a su población con intervalo de Wilson al 95 %. Alertas
  protegidas tocadas: las X que fallan (conteo directo, no extrapolado).
- Si el nulo da más de 20 % de paso, el filtro M13 no discrimina en este terreno y se dice así.

## Enmienda 1 (2026-12-14, antes de medir ningún recorte)

La primera corrida en Actions (run 49208231967) leyó 38 de las 277 pasadas de `muestra.json`: NODD conserva GMTCO y M13
sólo 91 días (desde 2026-09-14 en los buckets de SNPP, NOAA-20 y NOAA-21; probado con listados de S3). De esas 38 sólo
se vio la línea «ok» del registro; ninguna se midió. Se reemplaza la muestra por el **censo** de la ventana
2026-09-15 00:00 UTC a 2026-12-13 (`scripts/c5b_censo_ventana.py` → `censo/muestra.json`): todas las alertas U, R, S
y D (uno y dos píxeles) y 60 controles positivos P al azar (semilla 20261214) de las 276 con 3 píxeles o más y 1 MW o
más. Mismas medidas, umbrales y lectura; `c6_medir_crudo.py` sin cambios. Consecuencia: las fracciones valen para
esos tres meses (primavera austral de 2026); la extrapolación a los dos años supone que la tasa de destellos no
cambió, y se dice así.

## Enmienda 2 (2026-12-14 ~04:15 UTC): regla post hoc y su validación en datos no vistos

**Qué se vio en el censo (exploración).** El filtro de NASA (1 K sobre todos los vecinos M13) falla igual en las
aisladas de lugar único (99 %) que en el calor débil que se repite junto al cráter (80 a 86 %): no discrimina con focos
débiles. Lo que sí separa es la consistencia física (`scripts/c10_consistencia_m13.py`): el píxel M13 contiene al I4,
así que el calor real le entrega al menos k dL4 / 4 (k = 0,9). Cociente r = dL13 observado / esperado: mediana -0,01 en
U contra ~1 en R, S, D y P. En P, los 12 de 51 con r < 0,15 son destellos lejos del cráter (12 a 32 km) que la
interpolación convirtió en alertas de 3 a 10 píxeles y 1,0 a 4,3 MW.

**Regla fijada ahora, antes de leer el resto:** destello = dT4 >= 5 K Y dT4min > 0 Y r < 0,3.

**Validación en datos no vistos:** las 497 alertas de 3 píxeles o más de la ventana que no entraron al estrato P
(`scripts/c5c_resto_ventana.py` → `validacion/muestra.json`). Predicciones: (1) de las que la regla llame destello, 90 %
o más están a más de 3 km del cráter y sin alerta en pasadas vecinas; (2) de las que están a 1 km o menos del cráter y
con alerta en pasadas vecinas (calor persistente), 10 % o menos son destello. Si falla cualquiera de las dos, la regla
no se recomienda.
