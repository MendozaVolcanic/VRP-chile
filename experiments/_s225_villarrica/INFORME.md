# Villarrica: ¿la medida continua del laboratorio ve el lago de lava las noches en que MIROVA no publica nada? (VIIRS 375, 14-sep a 13-dic de 2026)

Sesión de laboratorio de S225 (perfil experimental de VRP Chile). Preregistro sellado a las 13:20:29 UTC del
2026-12-14 (`PREREGISTRO.md`, `PREREGISTRO.sha256.txt`), antes de abrir ningún recorte de Villarrica. Todo número de
este informe sale de una salida guardada en `salidas\` o `medir\salidas\`.

## En una pantalla

1. **No.** En las 78 noches en que MIROVA no publica nada para Villarrica, la suma del círculo de 0,41 km sobre el lago
   de lava no supera el ruido ni una vez (0 de 78; p calibrado 1,0). La mejor de las cuatro lecturas (el píxel más
   caliente, segunda medida) lo supera 3 de 78 noches, lo mismo que un disco de control cualquiera (p 0,73). El
   verificador limpio reproduce la cifra con código propio (0 de 78, piso 0,2074 MW).
2. **Sí ve el lago cuando MIROVA también lo ve.** En las 11 noches con alerta de MIROVA el píxel más caliente del
   círculo queda sobre el ruido 8 veces, más que en los 651 controles (p 0,0015); en las 6 noches con alerta de MIROVA
   en el cráter (a 5 km o menos), 6 de 6. La suma, en cambio, sólo 4 de 11: la cumbre nevada es más fría que el anillo
   y la suma de 2 o más píxeles fríos se come el calor de uno solo.
3. **El círculo chico sí baja el ruido**: el piso de la suma pasa de 24,0 MW con el círculo de 5 km de la cumbre a
   0,207 MW con el de 0,41 km (116 veces). Pero el piso que queda es más alto que la mitad de las alertas que MIROVA
   publica (5 de 11 noches con alerta están bajo 0,207 MW). Para una fuente de un solo píxel, el detector por píxel de
   MIROVA ya es la prueba más sensible; la suma de un área gana cuando el calor se reparte en varios píxeles (Chillán).

Decisión con la regla sellada: **sin señal** en las noches en que MIROVA calla; **pista** en el total de noches (el
píxel más caliente, segunda medida, p 0,0046 < 0,0125 en las 91 noches, pero no en las que MIROVA calla).

## 1. El fenómeno y por qué un círculo chico

Villarrica tiene un lago de lava abierto en el fondo del cráter. Visto por Sentinel-2 y Landsat (20 y 30 m), el calor
cabe en 2 a 6 píxeles, de 1.200 a 3.600 m² (`salidas\swir_resumen_salida.txt`). En un píxel VIIRS de 375 m (unos
140.000 m² en el nadir) es una fracción de 1 a 3 %, pero a 3,74 µm la lava es tan brillante que el píxel sube igual. Un
círculo grande suma además nieve, relieve y nubes finas, cuyo ruido crece con el área; uno chico, sólo el píxel con el
lago y sus vecinos.

## 2. Centro y radio sin VIIRS

* **SWIR (capa del repo, detector de Massimetti et al. 2020)**: 19 escenas del 10-nov al 13-dic de 2026; 6 con píxeles
  calientes (Landsat 8 y 9, Sentinel-2A, 2B y 2C). Mediana de los centroides -39.42020, -71.93970; todos los píxeles
  calientes de las 6 escenas a 0,034 km o menos. Está a 15 m del `vent` de `volcanoes.yaml` y a 0,77 km del centro de
  la grilla de MIROVA (`pipeline/grillas_mirova.yaml`).
* **Bibliografía**: no hay en disco un dato publicado del diámetro del cráter ni del lago (sólo notas internas sin
  fuente, que no coinciden entre sí: 100 m de radio, 150 m, 250 m de diámetro). El radio sale sólo de la imagen.
* **Radio** = 0,034 + 0,375 = 0,41 km (principal); sensibilidad 0,78 km (dos píxeles de margen); comparación, el
  círculo de 5 km de la cumbre (`inner_radius_km`, KML de MIROVA).
* ASTER nocturno no se usó (pide token; no hizo falta para el centro).

Mapa: `figuras\mapa_Villarrica.png` (Sentinel-2 del 27-nov, la lava en rojo dentro del círculo).

## 3. Datos: VIIRS 375 desde NODD y prueba de identidad

* 271 pasadas nocturnas de NOAA-20 y NOAA-21 (todas las de la vía en esas 91 noches, 2 a 4 por noche;
  `salidas\lista_pasadas_salida.txt`), leídas de los SDR de NOAA en NODD (AWS, anónimo) en GitHub Actions, rama
  `s225-villarrica-nodd` (run 49293189577): 271 de 271, 0 errores, 11 s por pasada; 24 pasadas juntan dos gránulos.
  Recorte: el cuadrado de 51 x 51 km de la grilla de MIROVA.
* **Identidad contra el L1B del laboratorio** (6 pasadas de Chillán con recorte L1B; `salidas\identidad_salida.txt`):
  la radiometría es la misma (cociente de radiancia I04 1,0002; I04 0,004 K; I05 0,02 K); la geolocalización de NOAA
  queda 20 m (NOAA-21) a 76 m (NOAA-20) al E-NE de la de NASA. Eso cambia qué píxeles del borde entran a un círculo:
  con el criterio fijado antes de correrla, la suma no pasó por poco (P95 de la diferencia 0,116 MW contra 0,108; la
  decisión sobre o bajo el piso coincidió en 99,7 % de las filas); las otras tres lecturas pasaron. Restando el
  corrimiento mediano por satélite las cuatro pasan (suma 0,067 MW, estimado y probado en las mismas 6 pasadas).
* Se siguió con NODD tal como se selló y se repitió todo con la geolocalización corregida (cambio declarado 1): la
  respuesta no cambia (0 de 78; `medir\salidas\Villarrica_v1_geoloc_nasa\analisis_salida.txt`). Esa corrida es
  secundaria: el corrimiento se estimó y se probó en las mismas 6 pasadas.
* Suma del cráter de Chillán (círculo de 0,9 km) por pasada, L1B contra NODD (`salidas\identidad_salida.txt`):
  26-nov 05:30 4,12 contra 4,67 MW (la única que difiere: pasada de NOAA-20, la del corrimiento mayor); 01-dic 8,80
  contra 8,81; 10-dic 6,04 contra 6,03; 07-nov 10,92 contra 10,92; 12-nov 7,88 contra 7,88; 14-nov 11,96 contra
  11,97. Con la geolocalización corregida, la del 26-nov da 4,12 contra 4,13.
* Decisión de la coordinadora S225: seguir con NODD, declarado, porque el área y sus controles salen de la misma
  fuente (la prueba calibrada es válida por dentro), la radiometría es idéntica y la decisión sobre o bajo el piso
  coincide en el 99,7 % de las filas. Por la misma razón **no se comparan decimales de la suma de Villarrica (NODD)
  con los de Chillán ni Cordón Caulle (L1B)**; sólo conclusiones.
* El margen del círculo es de 0,375 km, unas 5 veces el corrimiento mayor (0,076 km, NOAA-20) y 20 veces el menor
  (0,019 km, NOAA-21): el corrimiento no saca al lago de lava del círculo, sólo cambia qué píxeles del borde entran.

## 4. Resultado (círculo principal, 0,41 km; `medir\salidas\Villarrica_v1\analisis_salida.txt`)

MIROVA por noche (tabla publicada, D-9): 11 noches con alerta, 78 en que calla, 2 sin dato. 651 controles, todos
independientes con la separación de 2R. Sin pasadas saturadas en el cráter (el verificador tampoco encontró ninguna).

| Lectura | Piso P95 (MW) | Noches que MIROVA calla: sobre el piso | p | Noches con alerta de MIROVA: sobre el piso | p | Todas las noches | p |
|---|---|---|---|---|---|---|---|
| Suma, medida total (primaria) | 0,207 | 0 de 78 | 1,000 | 4 de 11 | 0,023 | 4 de 91 | 0,5675 |
| Suma, segunda medida | 0,078 | 2 de 78 | 0,873 | 8 de 11 | 0,0015 | 10 de 91 | 0,020 |
| Píxel más caliente, medida total | 0,091 | 1 de 78 | 0,937 | 8 de 11 | 0,0015 | 9 de 91 | 0,107 |
| Píxel más caliente, segunda medida | 0,038 | 3 de 78 | 0,727 | 8 de 11 | 0,0015 | 11 de 91 | 0,0046 |

Alfa por prueba 0,0125 (0,05 entre cuatro lecturas). Noches despejadas en que MIROVA calla (45): 0 de 45 en la suma.

**Misma pasada** (9 pasadas con alerta de MIROVA): la suma del laboratorio es una mediana de 0,29 veces la VRP de
MIROVA (Spearman 0,49). Es esperable: la suma descuenta el anillo y la cumbre nevada lo deja más frío que el fondo
(mediana de la suma en todas las noches -0,015 MW, contra +0,029 en los controles).

### Análisis posterior (declarado): alertas de MIROVA lejos del cráter

5 de las 11 noches con alerta de MIROVA tienen su alerta a 15 a 30 km del cráter según su `Distancia_km`
(`salidas\mirova_distancia_salida.txt`): no son el lago de lava. En las 6 noches con alerta en el cráter, el píxel más
caliente del laboratorio está sobre el ruido 6 de 6 y la suma 2 de 6. Dos de las noches con alerta lejana (16-sep y
13-nov) el laboratorio sí ve el cráter (suma 0,57 y 0,33 MW); la tabla de MIROVA no permite saber si su suma de esa
pasada incluía el cráter (la VRP de MIROVA suma todos los alertados y la distancia es la del píxel más radiante, D32),
así que no se cuentan como «el laboratorio ve lo que MIROVA no».

### Sensibilidad de radio (sólo se informa)

| Círculo | Píxeles VIIRS (mediana) | Piso de la suma (MW) | Noches que MIROVA calla: suma sobre el piso |
|---|---|---|---|
| 0,41 km (principal) | 2 | 0,207 | 0 de 78 |
| 0,78 km | 9 | 0,688 | 0 de 78 |
| 5 km (cumbre; controles hasta 25 km, cambio declarado 2) | 392 | 23,96 | 1 de 78 (6 controles independientes, sin potencia) |

## 5. Para la charla

* **Mapa** (`figuras\mapa_Villarrica.png`): «El lago de lava de Villarrica ocupa unos pocos píxeles de 20 m; el círculo
  del laboratorio se dibuja sobre él con un píxel VIIRS de margen.»
* **Serie** (`figuras\serie_Villarrica.png`): «En Villarrica el círculo chico baja el ruido 116 veces, pero el lago de
  lava aparece sobre el ruido las mismas noches en que MIROVA ya publica: para una fuente de un solo píxel, la alerta
  por píxel ya es lo más sensible.»

## 6. Límites

* El círculo principal tiene una mediana de 2 píxeles VIIRS; la regla del laboratorio (`MIN_PIX_RESUELVE`) pide 3 para
  decir que el sensor resuelve el área. No estaba en el preregistro como condición. El círculo de 0,78 km (9 píxeles)
  da la misma respuesta.
* Cenit: mediana 46,7° en el cráter, 157 pasadas sobre 45° (verificador); el píxel crece fuera del nadir y el área por
  píxel se toma fija (como la vía). No se estratificó por cenit.
* Los controles de la malla de 1 km tienen anillos que se traslapan; contarlos como 651 independientes hace la p
  optimista (verificador). No cambia nada aquí: las pruebas de las noches que MIROVA calla dan p de 0,7 a 1,0.
* La traducción de la saturación desde QF1 no se ejercitó: ningún píxel saturado en las 271 pasadas (verificador).
* 91 días; MIROVA leída de su tabla consolidada congelada (huella en el sello).

## 7. Cambios declarados

1. Después del sello, por la prueba de identidad: corrida repetida con la geolocalización de NODD llevada a la de NASA
   (`scripts\geoloc_corr.py`; carpeta `recortes_nodd\v375_geoloc_nasa`). Mismo resultado.
2. El círculo de 5 km quedó sin controles con el límite de 18 km (necesita controles a más de 11,5 km del cráter); se
   midió con controles hasta 25 km (`VRP_LIM_KM=25`; los recortes cubren 25,5 km). Sólo sirve para el piso.
3. Análisis posterior por distancia de las alertas de MIROVA (`scripts\mirova_distancia.py`), no preregistrado.
4. El preregistro dice «hacia las 13:30 UTC»; el sello es de las 13:20:29.
5. Condiciones de la coordinadora S225 para usar NODD, recibidas DESPUÉS de medir y de entregar el resultado (no se
   pudieron sellar antes de mirar Villarrica; se cumplen así): (1) la diferencia de geolocalización ya estaba en el
   preregistro sellado; que no se comparan decimales con Chillán ni Cordón Caulle se agrega aquí y en la sección 3,
   y el informe no lo hace; (2) el margen de 0,375 km frente al corrimiento, con la cifra, en la sección 3; (3) la
   comparación con MIROVA que decide es por noche y por categoría (alerta sí o no contra sobre el piso sí o no), como
   estaba sellado; la de MW en la misma pasada es descriptiva y no decide nada; (4) la salida de identidad, la
   decisión y la línea de 4,12 contra 4,67 MW, en la sección 3.

## 8. Verificador limpio

Subagente Sonnet de contexto limpio, sin acceso a las salidas ni al código de medida, con el método en prosa
(`verificador\verif.py`, `verificador\salida.txt`, `verificador\salida_extra.txt`): 651 controles, piso 0,2074 MW,
mediana del área -0,0149 MW, MIROVA 11 / 78 / 2; noches que MIROVA calla 0 de 78 (p 1,0); todas 4 de 91 (p 0,567);
con alerta 4 de 11 (p 0,023). Coincide en todas las cifras. No encontró errores en el lector NODD; sus observaciones
están en «Límites».

## Rutas

* Carpeta: `C:\vrp-trabajo\temporales\s225\villarrica\`
* Preregistro y sello: `PREREGISTRO.md`, `PREREGISTRO.sha256.txt`
* Lector y listas: `scripts\leer_nodd_v375.py`, `scripts\lista_pasadas.py`, `insumos\lista_villarrica.json`
* Medida: `medir\correr.sh`, `medir\scripts\` (medir_r.py y comun_r.py de S224 sin cambios; analisis_v.py),
  `medir\geom\villarrica.json`, salidas en `medir\salidas\<juego>\`
* Figuras: `figuras\mapa_Villarrica.png`, `figuras\serie_Villarrica.png`
* Rama de corrida (no va a main): `s225-villarrica-nodd`
