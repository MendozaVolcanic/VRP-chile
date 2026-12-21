# Las 69 alertas de MIROVA que no publicamos (D1), caso a caso, y Tupungatito 2026-07-31 (sesión hija de S230)

- Hora del servidor: preregistro sellado 2026-12-20 12:04:09 UTC (encabezado `Date` de la API de GitHub), sha256
  `0fc1b8d36d614f9345b075e8c21171c84a78b402fbc4d15571834ad2ce42dd48`; agregado de Tupungatito escrito antes de abrir el
  gránulo, 12:18:19 UTC, sha256 `bce1e4db...` (`C:\vrp-trabajo\temporales\s230\fn69\PREREGISTRO.sha256`; copias
  `PREREGISTRO_sellado.md` y `PREREGISTRO_con_tupu.md`).
- Insumos: los mismos del estudio S230 (`origin/main` `b66b3d78`, en
  `C:\vrp-trabajo\temporales\s230\discrepancias\main\`; tabla de MIROVA bajada el 2026-12-20 06:35 UTC). Control: los 69
  records son idénticos en `origin/main` de hoy `487a6e1e` (0 de 69 cambian, `salidas\control_hoy_salida.txt`).
- Autor: sesión Claude Opus 5.5 (esfuerzo fijado por la sesión que me lanzó; no lo declaro). Verificador: subagente
  Sonnet con `effort: high` fijado al lanzarlo, contexto limpio.
- Sólo lectura: sin commits, PR ni workflows. Únicos movimientos de git: `git fetch` de `origin` y de
  `pull/1378/head` (sin tocar rama ni árbol). Crudo VIIRS de NODD (AWS, anónimo) en
  `D:\vrp-trabajo\temporales\s230\fn69\nodd\` (15 archivos).
- **Qué NO miré**: el M13 y el M15 de Tupungatito 07-31 (ya no están en NODD; el L1B pide el token del laboratorio, que
  sólo vive en Actions); las imágenes Latest10NTI de MIROVA de cada caso; los píxeles lejanos de las 8 K2 contra el
  filtro de destellos SAA de S223; las listas `sin_pixel_46` y `sin_publicar_114` de S220 (no están en el repo ni en
  los temporales); las D4.

## En una pantalla

1. **Ninguna de las 69 es un error demostrado del detector.** De las 5 de 1 MW o más, las 4 de MODIS de día en Nevados
   de Chillán (3,46 a 10,26 MW) son borde de umbral con respaldo: nuestra celda del mismo anillo de distancia llegó al 88 a
   97 % del umbral. La quinta, Chaitén MODIS 2026-11-19 (1,07 MW), ya aceptada en #1109, **no tiene respaldo en el
   record**: la celda que más se acercó (84 %) no está a la distancia de la alerta de MIROVA (verificador, V2).
2. Reparto (categorías preregistradas): **40 borde de umbral** (K5, celda del cráter entre 84 y 99,9 % del umbral; en 39
   la celda está a la misma distancia del centro que la alerta de MIROVA), **10 D-9** (K1, VIIRS 375 de 0,05 MW o
   menos), **10 con calor nuestro publicado como lejano** (K2: 8 porque un píxel lejano nuestro, que MIROVA no alertó,
   es el más radiante; 2 por el origen de la distancia de antes del 9-dic, que hoy se publicarían), **5 con el píxel de
   MIROVA fuera del cuadro del cráter** (K4, SIN DATO del record, hasta 0,65 MW), **3 calor débil** (K6, 72 a 73 %) y
   **1 sin calor visto en la mitad medida** (K7, Villarrica 2026-09-25, 0,90 MW: el volcán quedó partido entre dos
   gránulos y el cuadro tiene la mitad sin dato; mejor leerlo SIN DATO, verificador V3). Salvedad del verificador (V1): en
   60 de los 69 records no existen las marcas de cráter no medido (son anteriores a S193), así que K3 no se pudo evaluar;
   por la tasa en los records que sí las traen se esperan 1 a 3 escondidos dentro de K5 a K7.
3. Ninguna es fila del gránulo vecino (las 69 filas de MIROVA están a 0 a 2 s de nuestra pasada). Las pasadas de día
   que no procesábamos no están en las 69: son 119 alertas de MIROVA, 102 de 1 MW o más. De esas 102: 73 caen en el
   tramo del PR #1378 (quedan 3 sin publicar, borde 76 a 98,5 %), 21 entre el 26-nov y el 2-dic que el banco excluye
   (publicamos 20; la otra, Chillán VIIRS 375 2026-11-28 18:54, 3,58 MW, es borde al 96 %) y **8 antes del 1-sep sin
   ningún record nuestro** (hasta 1,96 MW: SIN DATO, no pérdida del detector).
4. **Tupungatito VIIRS 750 2026-07-31 06:24 no es calor volcánico** (certeza ALTA para mí, MEDIA para el verificador
   porque la causa no se cierra sin el M13). Los 8 píxeles caen sobre el macizo
   del Tupungato, a 4.949 a 6.488 m (SRTM), no en el Tupungatito. En la banda I4 de 375 m del mismo barrido no hay nada
   tibio (37,6 % de círculos al azar de la escena son más tibios), y 42 minutos antes, visto casi desde arriba, ese
   lugar era de lo más frío de la escena. Mecanismo más probable (certeza MEDIA): contraste de una cumbre de 6.500 m
   vista de canto (cenit 59°) en el M13 remuestreado, que pasa el piso muy bajo (0,003) de la caja sensible entera de
   Tupungatito. Una nube no aparece (I5 sin frío, banda día-noche sin cambio). Es un falso positivo nuestro, aislado; con la caja `def`
   sólo 1 de los 8 píxeles pasaría (verificador, V7).
5. Lo que necesita decisión del dueño: los 2 records K2 de origen (y la historia anterior al 9-dic que comparte esa
   regla), las 8 K2 de posición radiante, el día antes del 1-sep y qué hacer con el record de Tupungatito 07-31.

## Cómo se clasificó (lo físico primero)

MIROVA y nosotros miramos el mismo píxel con el mismo satélite. Cada detector compara el contraste del píxel contra su
fondo con un umbral; cerca de ese umbral, una diferencia chica de insumo (versión del gránulo, geolocalización, dónde
cae el foco en la grilla) decide si uno alerta y el otro no. Para separar «no vimos nada» de «lo vimos y nos faltó poco»
el record de la vía guarda, aunque no publique, la **celda decisiva**: entre las 49 celdas del cuadro de 7 × 7
alrededor del cráter, la que quedó más cerca de alertar, con su margen (contraste dividido por umbral, en NTI y en ETI a
la vez; sobre 1 alerta; `pipeline/mirova_v750_codigo.py`, `celda_decisiva`). Si el píxel de MIROVA cae en ese cuadro,
su margen en nuestra grilla es igual o menor. La distancia de la tabla de MIROVA se mide desde el centro de su grilla
(X0, Y0); una distancia escalar sirve para descartar, no para identificar (A107).

Categorías en orden (preregistro): K1 D-9; K2 calor nuestro con un píxel a ±1 paso de la distancia de MIROVA, publicado
como lejano; K3 cráter no medido (ninguno: 0 casos); K4 distancia de MIROVA fuera del rango del 7 × 7; K5 margen ≥ 0,75;
K6 0,40 a 0,75; K7 < 0,40. Guion: `C:\vrp-trabajo\temporales\s230\fn69\scripts\clasificar.py` → `salidas\d1_clasificadas.csv`,
`salidas\clasificar_salida.txt`. La separación de las K2 en «posición radiante» y «origen» es post hoc
(`scripts\posthoc_k2.py` → `salidas\posthoc_k2_salida.txt`). Tabla: `scripts\tabla_md.py` → `salidas\tabla69.md`.

## 1. Las 69, de mayor a menor potencia de MIROVA

| # | Volcán | Satélite y sensor | Hora UTC | MIROVA (MW) | Dist. MIROVA (km) | Píx. nuestros | Causa | Certeza | Grilla incompleta | Cenit (°) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Nevados de Chillán | Terra MODIS | 2026-11-13 12:55 | 10,26 | 1,0 | 0 | K5 borde de umbral: de día, vimos la celda al 97,2 % del umbral | SOSPECHA fuerte | no | 3 |
| 2 | Nevados de Chillán | Aqua MODIS | 2026-11-30 20:50 | 8,17 | 1,41 | 0 | K5 borde de umbral: de día, vimos la celda al 88,3 % del umbral | SOSPECHA fuerte | no | 23 |
| 3 | Nevados de Chillán | Aqua MODIS | 2026-12-06 21:20 | 8,14 | 1,41 | 0 | K5 borde de umbral: de día, vimos la celda al 91,9 % del umbral | SOSPECHA fuerte | no | 32 |
| 4 | Nevados de Chillán | Aqua MODIS | 2026-11-29 21:50 | 3,46 | 2,24 | 0 | K5 borde de umbral: de día, vimos la celda al 91,3 % del umbral | SOSPECHA fuerte | no | 62 |
| 5 | Chaitén | Terra MODIS | 2026-11-19 02:30 | 1,07 | 3,61 | 0 | K5 borde de umbral: cota del 84 %; la celda no está a la distancia de MIROVA | SOSPECHA sin respaldo del record (verificador V2) | no | 52 |
| 6 | Villarrica | Aqua MODIS | 2026-09-25 08:05 | 0,9 | 0,0 | 0 | K7 nada en la mitad medida (celda al 20 %); grilla partida entre dos gránulos, 1299 celdas sin dato | SIN DATO (verificador V3) | sí (1299) | 6 |
| 7 | Cordón Caulle | NOAA-21 V750 | 2026-08-22 06:18 | 0,65 | 2,25 | 0 | K4 píxel de MIROVA fuera del 7 x 7 del cráter (rango 5,01-10,62 km); el record no lo mide | SIN DATO (pide el gránulo) | sí (1162) | 45 |
| 8 | Cordón Caulle | NOAA-20 V750 | 2026-09-13 05:18 | 0,63 | 7,83 | 0 | K5 borde de umbral: vimos la celda al 91,1 % del umbral | SOSPECHA fuerte | no | 39 |
| 9 | Cordón Caulle | NOAA-21 V750 | 2026-12-15 05:18 | 0,51 | 7,65 | 0 | K5 borde de umbral: vimos la celda al 89,0 % del umbral | SOSPECHA fuerte | no | 32 |
| 10 | Cordón Caulle | Suomi NPP V750 | 2026-09-11 05:36 | 0,49 | 7,83 | 0 | K5 borde de umbral: vimos la celda al 97,2 % del umbral | SOSPECHA fuerte | no | 24 |
| 11 | Isluga | NOAA-20 V375 | 2026-03-05 05:06 | 0,48 | 1,06 | 6 | K2 posición radiante: un píxel lejano nuestro (18,18 km desde X0,Y0) que MIROVA no alertó es el más radiante | CONFIRMADO (compatible, A107) | no | 57 |
| 12 | Cordón Caulle | NOAA-20 V750 | 2026-10-14 05:36 | 0,48 | 7,65 | 0 | K5 borde de umbral: vimos la celda al 98,4 % del umbral | SOSPECHA fuerte | no | 15 |
| 13 | Cordón Caulle | NOAA-20 V750 | 2026-10-27 04:54 | 0,46 | 8,55 | 0 | K5 borde de umbral: vimos la celda al 98,3 % del umbral | SOSPECHA fuerte | no | 59 |
| 14 | Nevados de Chillán | Terra MODIS | 2026-11-12 01:15 | 0,44 | 1,41 | 0 | K5 borde de umbral: vimos la celda al 98,5 % del umbral | SOSPECHA fuerte | no | 44 |
| 15 | Cordón Caulle | NOAA-20 V750 | 2026-09-17 05:42 | 0,42 | 7,65 | 0 | K5 borde de umbral: vimos la celda al 95,8 % del umbral | SOSPECHA fuerte | no | 5 |
| 16 | Cordón Caulle | NOAA-20 V750 | 2026-04-30 06:06 | 0,41 | 7,83 | 0 | K5 borde de umbral: vimos la celda al 99,1 % del umbral | SOSPECHA fuerte | no | 31 |
| 17 | Cordón Caulle | NOAA-20 V750 | 2026-09-28 05:36 | 0,38 | 7,65 | 0 | K5 borde de umbral: vimos la celda al 86,7 % del umbral | SOSPECHA fuerte | no | 15 |
| 18 | Láscar | NOAA-20 V750 | 2026-08-26 05:48 | 0,37 | 1,5 | 2 | K2 posición radiante: un píxel lejano nuestro (17,2 km desde X0,Y0) que MIROVA no alertó es el más radiante | CONFIRMADO (compatible, A107) | no | 14 |
| 19 | Láscar | NOAA-21 V375 | 2026-09-04 05:24 | 0,36 | 4,24 | 3 | K2 origen de la distancia: el cúmulo es cumbre desde (X0, Y0) y lejano desde el cráter; record anterior al 9-dic | CONFIRMADO (compatible, A107) | no | 23 |
| 20 | Cordón Caulle | NOAA-20 V375 | 2026-11-07 06:30 | 0,36 | 8,19 | 0 | K5 borde de umbral: vimos la celda al 95,8 % del umbral | SOSPECHA fuerte | no | 51 |
| 21 | Isluga | NOAA-20 V750 | 2026-03-03 05:48 | 0,35 | 0,75 | 0 | K6 calor débil bajo umbral (73 %) | SOSPECHA | no | 3 |
| 22 | Isluga | NOAA-21 V750 | 2026-08-07 05:48 | 0,31 | 1,06 | 0 | K5 borde de umbral: vimos la celda al 95,8 % del umbral | SOSPECHA fuerte | no | 8 |
| 23 | Láscar | NOAA-21 V375 | 2026-06-28 05:00 | 0,3 | 1,19 | 5 | K2 posición radiante: un píxel lejano nuestro (22,39 km desde X0,Y0) que MIROVA no alertó es el más radiante | CONFIRMADO (compatible, A107) | no | 55 |
| 24 | Láscar | NOAA-21 V375 | 2026-08-29 05:36 | 0,28 | 1,19 | 4 | K2 posición radiante: un píxel lejano nuestro (8,28 km desde X0,Y0) que MIROVA no alertó es el más radiante | CONFIRMADO (compatible, A107) | no | 1 |
| 25 | Láscar | Aqua MODIS | 2026-07-09 07:40 | 0,27 | 1,0 | 0 | K5 borde de umbral: vimos la celda al 93,0 % del umbral | SOSPECHA fuerte | no | 10 |
| 26 | Tupungatito | NOAA-20 V750 | 2026-03-25 05:36 | 0,25 | 4,37 | 0 | K5 borde de umbral: vimos la celda al 92,0 % del umbral | SOSPECHA fuerte | no | 6 |
| 27 | Láscar | Aqua MODIS | 2026-06-26 07:40 | 0,24 | 1,0 | 0 | K5 borde de umbral: vimos la celda al 99,9 % del umbral | SOSPECHA fuerte | no | 12 |
| 28 | Isluga | NOAA-21 V375 | 2026-08-02 05:42 | 0,24 | 0,84 | 3 | K2 posición radiante: un píxel lejano nuestro (25,55 km desde X0,Y0) que MIROVA no alertó es el más radiante | CONFIRMADO (compatible, A107) | no | 4 |
| 29 | Tupungatito | Suomi NPP V750 | 2026-05-27 05:36 | 0,24 | 4,37 | 0 | K6 calor débil bajo umbral (72 %) | SOSPECHA | no | 16 |
| 30 | Chaitén | NOAA-21 V375 | 2026-08-02 05:48 | 0,22 | 3,69 | 0 | K4 píxel de MIROVA fuera del 7 x 7 del cráter (rango 0,18-2,23 km); el record no lo mide | SIN DATO (pide el gránulo) | no | 15 |
| 31 | Tupungatito | NOAA-21 V750 | 2026-06-21 05:36 | 0,21 | 4,37 | 0 | K5 borde de umbral: vimos la celda al 93,0 % del umbral | SOSPECHA fuerte | no | 8 |
| 32 | Láscar | NOAA-20 V375 | 2026-08-17 05:18 | 0,19 | 3,23 | 0 | K4 píxel de MIROVA fuera del 7 x 7 del cráter (rango 0,18-2,43 km); el record no lo mide | SIN DATO (pide el gránulo) | no | 41 |
| 33 | Tupungatito | NOAA-20 V750 | 2026-05-24 05:12 | 0,19 | 4,37 | 0 | K5 borde de umbral: vimos la celda al 85,0 % del umbral | SOSPECHA fuerte | no | 43 |
| 34 | Tupungatito | NOAA-20 V375 | 2026-12-03 05:00 | 0,18 | 5,93 | 0 | K5 borde de umbral: vimos la celda al 93,5 % del umbral | SOSPECHA fuerte | no | 59 |
| 35 | Tupungatito | NOAA-20 V750 | 2026-03-04 05:30 | 0,17 | 4,37 | 0 | K5 borde de umbral: vimos la celda al 91,4 % del umbral | SOSPECHA fuerte | no | 16 |
| 36 | Chaitén | NOAA-20 V375 | 2026-10-11 06:36 | 0,16 | 3,86 | 0 | K4 píxel de MIROVA fuera del 7 x 7 del cráter (rango 0,18-2,23 km); el record no lo mide | SIN DATO (pide el gránulo) | no | 55 |
| 37 | Isluga | NOAA-21 V750 | 2026-05-15 05:24 | 0,15 | 1,06 | 0 | K5 borde de umbral: vimos la celda al 89,4 % del umbral | SOSPECHA fuerte | no | 38 |
| 38 | Chaitén | NOAA-20 V375 | 2026-04-08 04:36 | 0,15 | 1,06 | 0 | K5 borde de umbral: vimos la celda al 90,7 % del umbral | SOSPECHA fuerte | no | 64 |
| 39 | Lastarria | NOAA-20 V375 | 2026-08-21 05:42 | 0,11 | 2,4 | 5 | K2 posición radiante: un píxel lejano nuestro (12,37 km desde X0,Y0) que MIROVA no alertó es el más radiante | CONFIRMADO (compatible, A107) | no | 1 |
| 40 | Tupungatito | NOAA-21 V750 | 2026-11-07 05:30 | 0,11 | 4,37 | 0 | K5 borde de umbral: vimos la celda al 85,8 % del umbral | SOSPECHA fuerte | no | 16 |
| 41 | Cordón Caulle | NOAA-21 V375 | 2026-04-10 04:48 | 0,11 | 7,83 | 0 | K5 borde de umbral: vimos la celda al 97,3 % del umbral | SOSPECHA fuerte | no | 59 |
| 42 | Cordón Caulle | NOAA-21 V375 | 2026-05-22 06:42 | 0,11 | 7,28 | 0 | K5 borde de umbral: vimos la celda al 99,8 % del umbral | SOSPECHA fuerte | no | 63 |
| 43 | Cordón Caulle | Suomi NPP V375 | 2026-06-14 06:42 | 0,1 | 7,65 | 0 | K5 borde de umbral: vimos la celda al 95,8 % del umbral | SOSPECHA fuerte | no | 60 |
| 44 | Planchón-Peteroa | NOAA-21 V750 | 2026-08-15 05:06 | 0,09 | 2,25 | 1 | K2 origen de la distancia: el cúmulo es cumbre desde (X0, Y0) y lejano desde el cráter; record anterior al 9-dic | CONFIRMADO (compatible, A107) | no | 49 |
| 45 | Cordón Caulle | NOAA-20 V375 | 2026-11-04 05:42 | 0,09 | 7,73 | 0 | K5 borde de umbral: vimos la celda al 92,1 % del umbral | SOSPECHA fuerte | no | 6 |
| 46 | Lastarria | NOAA-20 V375 | 2026-08-09 06:12 | 0,08 | 2,4 | 2 | K2 posición radiante: un píxel lejano nuestro (10,61 km desde X0,Y0) que MIROVA no alertó es el más radiante | CONFIRMADO (compatible, A107) | sí (2336) | 41 |
| 47 | Cordón Caulle | NOAA-21 V375 | 2026-05-02 04:36 | 0,08 | 8,19 | 0 | K5 borde de umbral: vimos la celda al 96,8 % del umbral | SOSPECHA fuerte | no | 66 |
| 48 | Lastarria | Suomi NPP V375 | 2026-05-13 06:36 | 0,07 | 1,19 | 0 | K5 borde de umbral: vimos la celda al 97,6 % del umbral | SOSPECHA fuerte | no | 64 |
| 49 | Planchón-Peteroa | NOAA-20 V375 | 2026-06-25 05:12 | 0,07 | 1,55 | 0 | K5 borde de umbral: vimos la celda al 87,2 % del umbral | SOSPECHA fuerte | no | 43 |
| 50 | Planchón-Peteroa | NOAA-20 V375 | 2026-10-15 05:18 | 0,07 | 1,91 | 0 | K5 borde de umbral: vimos la celda al 91,7 % del umbral | SOSPECHA fuerte | no | 42 |
| 51 | Planchón-Peteroa | NOAA-20 V375 | 2026-12-07 05:24 | 0,07 | 1,68 | 0 | K5 borde de umbral: vimos la celda al 86,2 % del umbral | SOSPECHA fuerte | no | 36 |
| 52 | Cordón Caulle | NOAA-20 V375 | 2026-04-08 06:18 | 0,07 | 2,25 | 0 | K4 píxel de MIROVA fuera del 7 x 7 del cráter (rango 6,21-8,98 km); el record no lo mide | SIN DATO (pide el gránulo) | no | 45 |
| 53 | Chaitén | NOAA-20 V375 | 2026-05-19 05:06 | 0,07 | 0,38 | 0 | K5 borde de umbral: vimos la celda al 99,7 % del umbral | SOSPECHA fuerte | no | 44 |
| 54 | Isluga | NOAA-21 V375 | 2026-09-19 05:42 | 0,06 | 0,53 | 3 | K2 posición radiante: un píxel lejano nuestro (7,98 km desde X0,Y0) que MIROVA no alertó es el más radiante | CONFIRMADO (compatible, A107) | no | 3 |
| 55 | Tupungatito | Suomi NPP V375 | 2026-09-05 05:48 | 0,06 | 5,21 | 0 | K5 borde de umbral: vimos la celda al 94,4 % del umbral | SOSPECHA fuerte | no | 6 |
| 56 | Planchón-Peteroa | NOAA-20 V375 | 2026-04-08 06:18 | 0,06 | 2,02 | 0 | K5 borde de umbral: vimos la celda al 96,8 % del umbral | SOSPECHA fuerte | no | 47 |
| 57 | Planchón-Peteroa | NOAA-20 V375 | 2026-11-05 05:24 | 0,06 | 1,55 | 0 | K6 calor débil bajo umbral (72 %) | SOSPECHA | no | 35 |
| 58 | Cordón Caulle | NOAA-21 V375 | 2026-07-21 04:36 | 0,06 | 8,3 | 0 | K5 borde de umbral: vimos la celda al 99,9 % del umbral | SOSPECHA fuerte | no | 66 |
| 59 | Chaitén | Suomi NPP V375 | 2026-10-08 05:30 | 0,06 | 0,0 | 0 | K5 borde de umbral: vimos la celda al 98,3 % del umbral | SOSPECHA fuerte | no | 31 |
| 60 | Chaitén | NOAA-20 V375 | 2026-08-23 06:54 | 0,05 | 0,0 | 0 | K1 D-9 (VIIRS 375 de 0,05 MW o menos) | CONFIRMADO (regla) | no | 66 |
| 61 | Lastarria | Suomi NPP V375 | 2026-09-13 06:36 | 0,04 | 1,55 | 0 | K1 D-9 (VIIRS 375 de 0,05 MW o menos) | CONFIRMADO (regla) | no | 59 |
| 62 | Tupungatito | NOAA-20 V375 | 2026-09-29 05:18 | 0,04 | 5,41 | 0 | K1 D-9 (VIIRS 375 de 0,05 MW o menos) | CONFIRMADO (regla) | no | 42 |
| 63 | Planchón-Peteroa | NOAA-20 V375 | 2026-12-11 05:48 | 0,04 | 1,68 | 0 | K1 D-9 (VIIRS 375 de 0,05 MW o menos) | CONFIRMADO (regla) | no | 3 |
| 64 | Cordón Caulle | NOAA-20 V375 | 2026-04-17 05:06 | 0,04 | 8,66 | 0 | K1 D-9 (VIIRS 375 de 0,05 MW o menos) | CONFIRMADO (regla) | no | 46 |
| 65 | Lastarria | Suomi NPP V375 | 2026-09-23 06:48 | 0,03 | 2,25 | 0 | K1 D-9 (VIIRS 375 de 0,05 MW o menos) | CONFIRMADO (regla) | no | 67 |
| 66 | Tupungatito | NOAA-20 V375 | 2026-11-07 04:48 | 0,03 | 5,86 | 0 | K1 D-9 (VIIRS 375 de 0,05 MW o menos) | CONFIRMADO (regla) | no | 66 |
| 67 | Nevados de Chillán | NOAA-20 V375 | 2026-04-17 06:48 | 0,02 | 2,7 | 0 | K1 D-9 (VIIRS 375 de 0,05 MW o menos) | CONFIRMADO (regla) | no | 67 |
| 68 | Copahue | NOAA-20 V375 | 2026-09-20 04:48 | 0,02 | 2,93 | 0 | K1 D-9 (VIIRS 375 de 0,05 MW o menos) | CONFIRMADO (regla) | no | 63 |
| 69 | Llaima | Suomi NPP V375 | 2026-10-03 07:06 | 0,01 | 2,93 | 0 | K1 D-9 (VIIRS 375 de 0,05 MW o menos) | CONFIRMADO (regla) | no | 70 |

Conteo: K1 10, K2 origen 2, K2 posición radiante 8, K4 5, K5 40, K6 3, K7 1 (total 69)

Contexto común (`salidas\clasificar_salida.txt`): las 69 son de gránulo Standard; 22 tienen cenit sobre 50°; 3 tienen
la grilla incompleta (Villarrica 09-25, Cordón Caulle V750 08-22, Lastarria 08-09); ninguna fila de MIROVA está a más
de 120 s de nuestra pasada.

## 2. Qué dice cada grupo

**K5, borde de umbral (40; hasta 10,26 MW).** Es lo esperable de dos detectores que aplican el mismo umbral a insumos
casi iguales: el foco está ahí, MIROVA lo pasa por poco y a nosotros nos falta poco (mediana 94 % del umbral). En 39 de
40 la celda que más se acercó está a la misma distancia del centro que el píxel que alertó MIROVA (±1 paso de grilla);
la excepción es Chaitén MODIS 2026-11-19 02:30 (2,24 contra 3,61 km), ya diagnosticada en #1107 y aceptada en #1109:
  ahí el 84 % es sólo una cota, y la mayor parte del anillo de MIROVA cae en nuestra zona conservadora (verificador V2). Las
cuatro de más potencia son MODIS de día en Nevados de Chillán: de día el umbral sube porque el fondo del infrarrojo medio
es ruidoso, y un foco chico frente al píxel de 1 km queda cerca del corte (mecanismo de S206 y S208). Por volcán (`salidas\k5_volcan_salida.txt`): 15 de
Cordón Caulle, 7 de Tupungatito (todas con el píxel de MIROVA a 4,4 a 5,9 km de su centro, dentro de nuestra caja), 5 de
Chillán, 4 de Chaitén, 4 de Planchón-Peteroa y 5 más. Borde parejo en las dos direcciones, como ya midió S230 (`posthoc_simetria`).

**K1, D-9 (10; hasta 0,05 MW).** Alertas VIIRS 375 de MIROVA de 0,05 MW o menos: la regla D-9 las cuenta como «MIROVA no
vio nada». Nuestra celda decisiva queda entre el 29 y el 99 % del umbral.

**K2, calor nuestro publicado como lejano (10; hasta 0,48 MW).** Las 10 tienen píxeles nuestros en el cráter que calzan
con la distancia de MIROVA, y aun así la pasada no se publica porque la clase sale del cúmulo más radiante (regla de
posición radiante, D8'). Separación post hoc (`salidas\posthoc_k2_salida.txt`):

- **8 por un píxel lejano nuestro**: Isluga 03-05, 08-02 y 09-19; Láscar 06-28, 08-26 y 08-29; Lastarria 08-09 y 08-21.
  El cúmulo más radiante es un píxel (o dos) a 7,9 a 25,6 km del centro, y MIROVA no lo alertó: su tabla da la distancia
  del píxel alertado más lejano, y esa distancia es la del cráter (0,5 a 2,4 km). Si MIROVA hubiera alertado el mismo
  píxel lejano, también habría rotulado la pasada lejana. La pérdida la causa ese píxel lejano extra. Qué es ese píxel
  no lo miré: los destellos de la Anomalía del Atlántico Sur (S223) son el primer sospechoso (un píxel aislado, más al
  norte), SIN DATO.
- **2 por el origen de la distancia**: Láscar VIIRS 375 2026-09-04 05:24 (cúmulo a 5,10 km del cráter y 4,60 km de
  (X0, Y0), inner 5) y Planchón-Peteroa VIIRS 750 2026-08-15 05:06 (4,02 y 2,02 km, inner 3). MIROVA alertó ese mismo
  píxel (distancia compatible). Los records se procesaron el 10-nov, antes de la regla de clase desde (X0, Y0) del
  2026-12-09, que sólo rige hacia adelante; con la regla de hoy las dos serían cumbre y se publicarían.

**K4, píxel de MIROVA fuera del cuadro del cráter (5; hasta 0,65 MW).** El record no trae margen para ese píxel, así que
desde el record es SIN DATO. Tres son VIIRS 375 con el píxel de MIROVA a 3,2 a 3,9 km de su centro (Chaitén 08-02 y 10-11,
Láscar 08-17), fuera de la caja sensible C13 que nosotros centramos en el cráter: ahí nuestro umbral es el conservador.
Las dos de Cordón Caulle (VIIRS 750 08-22, 0,65 MW, y VIIRS 375 04-08, 0,07 MW) tienen el píxel de MIROVA a 2,25 km de su
centro, que en ese volcán queda a unos 7,6 km del cráter: nuestra caja sensible está en el cráter (`roi_v750: crater`),
así que ese punto lo miramos con umbral conservador (NTI 0,02 contra 0,003). El verificador lo confirma con la geometría
en Cordón Caulle V750: 0 de 37 celdas del anillo de MIROVA caen en nuestra caja sensible, y 31 de 37 caerían en la caja
`def` central (V4). Es una diferencia de caja (ROI); cuál usa MIROVA no está publicado.

**K6, calor débil (3; hasta 0,35 MW)**: Isluga V750 03-03, Tupungatito V750 05-27 y Planchón-Peteroa V375 11-05, las tres
al 72 a 73 % del umbral, con la celda a la distancia de MIROVA. Borde ancho, SOSPECHA.

**K7, sin calor visto (1): Villarrica Aqua MODIS 2026-09-25 08:05, 0,90 MW a 0,0 km.** El volcán quedó justo en el corte
entre dos gránulos: el de 08:00 tiene 1.353 de 2.601 celdas sin dato (escena inválida) y el de 08:05, 1.299. MIROVA midió
en el de 08:05 y vio 0,90 MW en el centro; nosotros, en ese mismo gránulo, la mejor celda del cuadro del cráter llegó al
20 % y está a 2,24 km, no en el centro. Lo más probable es que la celda del cráter quede justo en el borde del dato y que
nuestra interpolación y la de MIROVA traten distinto ese borde (SOSPECHA; el record es anterior a los contadores de cráter
de S193, así que no dice si la celda central quedó vacía). Bajo 1 MW.

## 3. Las de 1 MW o más

| Conjunto | De 1 MW o más | Explicación |
|---|---|---|
| Las 69 D1 | 5 | Las 5 en K5, borde: Chillán MODIS de día 2026-11-13 12:55 (10,26 MW, 97 %), 11-30 20:50 (8,17, 88 %), 12-06 21:20 (8,14, 92 %), 11-29 21:50 (3,46, 91 %) y Chaitén MODIS 2026-11-19 02:30 (1,07, 84 %, aceptada en #1109) |
| Día del 1-sep al 25-nov (PR #1378, records de su rama `100dc644`) | 73 alertas, 3 sin publicar | Las 3, Chillán y borde: V750 2026-10-24 18:12 (8,41 MW, 98,5 %), V375 11-04 18:48 (4,40, 76 %), V750 11-18 18:42 (3,36, 94 %) |
| Día del 26-nov al 2-dic (records en main, fuera de la frontera del banco) | 21 alertas, 1 sin publicar | Chillán V375 2026-11-28 18:54 (3,58 MW): borde al 96 %, de día |
| Día antes del 1-sep | 8 alertas (12 contando febrero, fuera de la ventana; verificador V6) | Sin record nuestro (el pipeline no procesaba el día y ningún reproceso lo cubre): Láscar 5, Villarrica 2, Chillán 1; hasta 1,96 MW (3,17 MW con febrero). SIN DATO |

Salidas: `salidas\dia_fuera_salida.txt`, `salidas\pr1378_no_pub_salida.txt`, `salidas\dia_26nov_salida.txt`,
`salidas\extra\clasificar_salida.txt`. **Quedan sin explicar desde el record: 0 de 1 MW o más con un
mecanismo distinto del borde; 1 (Chaitén 11-19) con el borde sin respaldo propio, ya aceptada en #1109.** Las 8 anteriores al 1-sep
no se pueden evaluar sin procesar esas pasadas.

Nota del instrumento: el banco de paridad (`scripts/auto_audit_weekly.py`, `inicio_dia_viirs` con el piso de
R13FAA-102) fija la frontera del día de VIIRS el 2026-12-02 17:36, pero main ya tiene records VIIRS diurnos de Chillán
desde el 26-nov. Por eso las 21 alertas de ese tramo no entran en ninguna cuenta de paridad, aunque publicamos 20.

## 4. Tupungatito VIIRS 750 NOAA-21 2026-07-31 06:24: veredicto

Lo físico. Un foco volcánico de 1,4 MW, visto en el infrarrojo medio, es un píxel claramente más caliente que todo lo
que lo rodea, y lo es todavía más en el píxel chico de 375 m de la banda I4, porque el calor ocupa más fracción del
píxel. Una nube fina de hielo, en cambio, de noche sube la banda de 3,7 µm respecto de la de 11 µm sin calentar la de
11 µm. Y un contraste de superficie calienta las dos bandas. Con esas tres firmas se leyó el crudo (criterio escrito
antes de abrirlo, `PREREGISTRO_con_tupu.md`).

Qué hay (crudo SDR de NOAA en NODD; el M13 ya no está, se usaron I4, I5, la banda día-noche y la geolocalización de
375 m; guiones `scripts\tupu_bandas.py`, `tupu_azar.py`, `tupu_huecos.py`, `tupu_dem.py`, `gring.py`):

1. **Dónde cae.** Los 8 píxeles publicados están entre 4.949 y 6.488 m de altura (SRTM 90 m, OpenTopoData,
   `salidas\tupu_dem_salida.txt`): el macizo del Tupungato, la cumbre más alta del entorno, a 5,4 a 7,5 km al NE del
   cráter del Tupungatito (5.217 m en el mismo modelo). No es el cráter.
2. **NOAA-21 06:27, el mismo barrido (cenit 59°).** En un círculo de 1,5 km sobre el parche: I4 233,5 K, I5 232,4 K,
   I4 - I5 1,24 K; en el anillo de 3 a 8 km, 232,8, 232,6 y 0,13 K (`salidas\tupu_n21_0627.txt`). Contra 2.000 círculos al
   azar de la misma escena (`salidas\tupu_azar_salida.txt`): el I4 del parche es ordinario (37,6 % de los círculos es más
   tibio), el I5 también (58,8 %), y sólo la diferencia I4 - I5 es alta (3,9 % de los círculos la iguala o supera). El
   M13 de 750 m daba 234,7 a 244,3 K en esos píxeles; el I4, a 3,74 µm y 375 m, no pasa de 236,5 K en el parche. Un foco
   real se vería más en el I4, no menos. Además, 79 de los 245 píxeles I a menos de 4 km son descartes de bow-tie
   (relleno 65533, normal a ese cenit): el barrido de canto deja la zona mal muestreada.
3. **NOAA-20 05:42, 42 minutos antes, casi desde arriba (cenit 5°).** El mismo lugar es de lo más frío de la escena (I4
   más frío que el 99,8 % de los círculos al azar, I5 que el 98,4 %) y su I4 - I5 es normal (0,57 K, 67,8 % de los
   círculos la iguala o supera). Nuestro propio record VIIRS 750 de esa pasada, con la misma caja, tiene 0 píxeles.
4. **Banda día-noche con luna al 97 % (cenit lunar 22°).** El parche es 5 a 7 % más brillante que su entorno en las dos
   pasadas por igual: un rasgo fijo de superficie (nieve de la cumbre), no una nube que llega a las 06:27.
5. **Sin nube visible**: el I5 del parche no es más frío que el entorno y no hay estructuras frías encima (figuras
   `C:\vrp-trabajo\temporales\s230\fn69\tupu\n21_0627.png` y `n20_0541.png`).

Veredicto:

- **No es calor volcánico: certeza ALTA en mi lectura; el verificador la deja en MEDIA** (no discute el lugar ni el
  I4, pero pesa que sin el M13 la causa queda abierta). Tres líneas independientes: el lugar (cumbre de 6.000 m, no el cráter), el I4
  de 375 m del mismo barrido (nada tibio) y la pasada de 42 minutos antes (frío, y nuestro detector no alertó). Más lo ya
  sabido: 234 a 244 K, ninguna alerta de MIROVA en ±12 h.
- **Mecanismo: contraste de la cumbre alta vista de canto, en el M13 remuestreado (certeza MEDIA).** La cumbre sólo se
  separa del entorno en la diferencia entre bandas y sólo cuando se la ve a 59°: con píxeles nativos de unos 1,6 km
  interpolados a 750 m, un par de píxeles de la cumbre se reparten en 8 celdas, y la caja de Tupungatito (`sens`,
  sensible en todo el 21 × 21) tiene el umbral en el piso de 0,003 en NTI (el σ de la escena es 0,0005 a 0,0006, record), y este
  contraste lo supera. El verificador midió la cota: con la caja `def`, esas celdas tendrían el umbral conservador de 0,02
  y sólo la más caliente (244,3 K) pasaría; además es la única alerta de 8 píxeles o más en 2.628 pasadas nocturnas V750
  del volcán (V7). Nube fina: no la apoya ninguna línea (BAJA). Artefacto del detector M13 (franja de un
  detector o borde de barrido): no se puede descartar sin el M13.
- Qué no se puede saber sin el M13: si el exceso está en uno o dos píxeles nativos o en un detector entero. Se resuelve
  con el L1B `VJ202MOD.A2026212.0624` en Actions con el token del laboratorio, o con el GeoTIFF de MIROVA (no existe para
  esa fecha).

Consecuencia: es un falso positivo publicado (1,36 MW en el tablero de Tupungatito el 2026-07-31). Es el único parche
así en 9,5 meses (S230, `posthoc_parches_frios`).

## 5. Verificador limpio

Subagente Sonnet (`effort: high` fijado al lanzarlo), sin mi razonamiento: recibió el preregistro, las rutas de los
insumos y cuatro preguntas. Escribió sus caminos de ruptura antes de abrir nada mío
(`verificador\CAMINOS.md`, sellado 12:24:38 UTC, sha256 `97775f98...`), reimplementó la clasificación con código propio
(`verificador\scripts\`, `verificador\salidas_mias\`) y leyó el crudo de Tupungatito por su cuenta (1.259 s, 354.536
tokens, 75 llamadas). Veredicto completo: `C:\vrp-trabajo\temporales\s230\fn69\verificador\VEREDICTO.md`.

- **Reproduce la clasificación de las 69**, con los mismos márgenes y rangos. Agrega controles que yo no corrí: en
  65.538 records sin alerta el margen nunca llega a 1 (la regla no se contradice); con el nulo de 19.887 pasadas sin
  alerta de MIROVA, por azar se esperaban 0,64 casos K5 o K6 y hay 43; la celda decisiva cae en el anillo de MIROVA en
  42 de 44 casos, contra 14 por azar. La semántica «distancia de MIROVA = píxel alertado más lejano» se cumple en 98,7 %
  de 1.601 pasadas. K2 confirmado tal cual (8 y 2).
- **Matices que acepto e incorporé arriba:** V1 (K3 no evaluable en 60 de 69, se esperan 1 a 3 escondidos), V2 (Chaitén
  1,07 MW sin respaldo del record), V3 (Villarrica es SIN DATO, no SIN EXPLICACIÓN), V4 (en Cordón Caulle el píxel de
  MIROVA cae fuera de nuestra caja sensible: causa de ROI), V6 (12 alertas de 1 MW o más antes del 1-sep si se cuenta
  febrero) y V7 (cota con la caja `def` en Tupungatito).
- **V5, sin incorporar a la tabla:** 14 de las 69 tienen además fila OCR de MIROVA, y en 5 la distancia del OCR difiere de
  la tabla en 1,6 a 4,4 km y cambiaría la categoría (Láscar V375 08-17, Lastarria V375 08-09, Cordón Caulle V375 06-14 y
  11-07, Chaitén V375 04-08). El preregistro fija la tabla como vara; cuál distancia es la correcta es SIN DATO. Ninguna
  de las 5 pasa de 0,19 MW.
- **Desacuerdo:** Tupungatito. Los dos decimos que no hay calor volcánico respaldado y que la causa más probable es un
  exceso propio del M13 en escena muy fría y vista de canto, ayudado por la caja `sens`. Yo pongo certeza ALTA en «no es
  volcánico» (tres líneas: lugar, I4 del mismo barrido, pasada anterior); el verificador pone MEDIA a la lectura completa
  porque la pasada anterior tiene otra geometría y la causa no se cierra sin el M13. Queda dicho así.

## 6. Lo que necesita decisión del dueño

Ordenado por lo que afecta; nada es urgente y nada cambia la mediana.

1. **Las 8 K2 de posición radiante (hasta 0,48 MW).** En 8 pasadas MIROVA alertó el cráter, nosotros también, y no
   publicamos porque un píxel lejano nuestro, que MIROVA no alertó, era más radiante (regla de 2026-11-15, D8'). Opciones:
   (a) dejar la regla y medir primero qué son esos píxeles lejanos (filtro de destellos SAA de S223; un estudio corto
   sobre records, sin tocar `pipeline/`); (b) revisar la regla. Recomiendo (a): si son destellos, el arreglo es otro.
2. **Las 2 K2 de origen de la distancia.** Láscar V375 2026-09-04 y Planchón-Peteroa V750 2026-08-15 se publicarían con la
   regla del 9-dic, que rige sólo hacia adelante. Es el mismo asunto que las 6 pasadas del criterio C2 de #1378: la
   historia nocturna anterior al 9-dic sigue clasificada desde el cráter. Decidir si se reclasifica la historia (es tocar
   records publicados) o se deja la serie con las dos reglas, declarado.
3. **Tupungatito 2026-07-31 06:24 (1,36 MW publicados en falso).** Opciones: (a) dejarlo como artefacto aislado y anotado;
   (b) mirar el M13 en Actions con el token del laboratorio (un gránulo); (c) estudiar si la caja `sens` de Tupungatito,
   con piso 0,003 en todo el 21 × 21, deja pasar la cumbre del Tupungato en otras pasadas rasantes. Recomiendo (a), y (c)
   sólo si vuelve a aparecer: es la única alerta de 8 píxeles o más en 2.628 pasadas nocturnas V750 del volcán.
4. **El día antes del 1-sep (8 alertas de 1 MW o más en la ventana, 12 con febrero; hasta 3,17 MW, sobre todo Láscar
   VIIRS 375).** No hay records: reprocesar ese día en la máquina o dejar declarado que la paridad diurna empieza el
   1-sep.
5. **Frontera del día de VIIRS en el banco** (instrumento, no detector): el banco cuenta el día de VIIRS desde el
   2026-12-02 17:36 y deja fuera 21 alertas de 1 MW o más del 26-nov al 2-dic que main sí procesa (publicamos 20). Si se
   quiere que la paridad las vea, hay que mover el piso (`scripts/auto_audit_weekly.py`, `_piso_dia`), que es una regla
   de R13FAA-102.

## Seguimientos (vistos fuera del eje, no perseguidos)

- V5: la distancia del OCR de MIROVA difiere de la de su tabla en 5 de 14 filas de estas 69; no lo medí en general.
- Los K4 de VIIRS 375 (Chaitén y Láscar, píxel de MIROVA a 3,2 a 3,9 km de su centro): igual que en Cordón Caulle,
  la caja C13 de VIIRS 375 deja ese punto en zona conservadora; no lo medí con la geometría.

## Archivos

Todo en `C:\vrp-trabajo\temporales\s230\fn69\`:

- `PREREGISTRO_sellado.md`, `PREREGISTRO_con_tupu.md`, `PREREGISTRO.sha256`
- `scripts\clasificar.py` → `salidas\d1_clasificadas.csv`, `salidas\clasificar_salida.txt`
- `scripts\control_hoy.py` → `salidas\control_hoy_salida.txt`; `scripts\posthoc_k2.py` → `salidas\posthoc_k2_salida.txt`
- `scripts\k5_volcan.py` → `salidas\k5_volcan_salida.txt`; `scripts\tabla_md.py` → `salidas\tabla69.md`
- `scripts\dia_fuera.py` → `salidas\dia_fuera_salida.txt`; `scripts\dia_26nov.py` → `salidas\dia_26nov_salida.txt`
- `scripts\pr1378_no_pub.py` → `salidas\pr1378_no_pub_salida.txt` (records de la rama de #1378 `100dc644` en `pr1378\`)
- `salidas\extra\clasificar_salida.txt` (Chillán V375 2026-11-28 18:54 con la misma regla)
- Tupungatito: `scripts\gring.py`, `gring_n20.py`, `tupu_bandas.py`, `tupu_azar.py`, `tupu_huecos.py`, `tupu_dem.py` →
  `salidas\tupu_*`, figuras `tupu\n21_0627.png` y `tupu\n20_0541.png`; crudo en `D:\vrp-trabajo\temporales\s230\fn69\nodd\`
- `verificador\` (del verificador)
