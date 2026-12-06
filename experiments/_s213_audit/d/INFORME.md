# Auditoría S213, frente D: eje exógeno (MIROVA por pasada y otro sensor)

## 1. Encabezado

- Hora del servidor de GitHub al cerrar el informe: Sun, 06 Dec 2026 11:50:36 GMT (header `Date` de `gh api`,
  `d18_gh14_hora_servidor.txt`). Al bajar los insumos: Sun, 06 Dec 2026 09:31:40 GMT
  (`D:\vrp-trabajo\temporales\s213-audit\insumos\HORA_SERVIDOR.txt`).
- Commit medido: código, datos y referencia de main `e956bd92364a2f460b7097304c1cad1003b9fc8d` (ficha v1.160). Código
  leído desde la instantánea `D:\vrp-trabajo\temporales\s213-audit\main\` (comprobé con `diff` contra `git show
  e956bd923:` que `scripts/banco_paridad.py`, `frontend/index.html` y el acta de la ronda 11 son idénticos). Datos de
  los 11 volcanes y referencia extraídos con `git show e956bd923:<ruta>` a `D:\vrp-trabajo\temporales\s213-audit\d\base\`.
  Historia NRT leída con `git rev-list` y `git cat-file` sobre e956bd923 (sólo commits anteriores a la base).
- Referencia: `latest_consolidado.csv` de la base (sha256 a7e85fe45570a43e...0b63, comprobado) como tabla y
  `data/mirova_reference/mirova_v1_snapshot/registro_vrp_ocr.csv` (sha256 eed993688159e88a...bdc6, comprobado) como
  OCR, más la unión histórica y el respaldo 20260408, igual que `banco_paridad.main()`.
- Modelo y esfuerzo: Claude Opus 5.5 (`claude-opus-5-5`), esfuerzo de razonamiento 15 (bajo).
- CARPETA: `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\d\`
- Llamadas a la API de GitHub: 14 de 15 (Landsat-v1 2, NHI-v1 10, mirova-tif-archive 1, hora del servidor 1).
  Disco al cerrar: C: 4,5 GB libres (cerca del umbral de parada de 3 GB), D: 15 GB. Temporal: 187 MB.
- Qué NO miré, para que mi silencio no se lea como «todo bien»:
  - Pasadas de día: el banco y este frente miran sólo pasadas nocturnas (la excepción es el conteo de reflejo de la
    fila 96, que recorre toda la historia).
  - Los volcanes de la sombra diaria: sólo los 11 del NRT.
  - Imágenes y KMZ de MIROVA del periodo: el índice de GeoTIFF de `mirova-tif-archive` no tiene commits desde el
    2026-09-22 11:02 UTC (`d13_gh13_tif_index.txt`), así que la posición sólo se comparó por radios de la tabla.
  - Las PNG de Landsat-v1: usé sólo la serie numérica de NHI-v1. Lastarria y Planchón-Peteroa no tienen serie NHI
    (`d05_gh5_nhi_resumen_global.json`); Llaima, Villarrica y Copahue no las bajé porque no tuvieron casos discordantes.
  - La guardia K, las vigilancias y el tablero como objeto: los uso como vara o los leo, no los audito.
  - Nada de `docs/PLAN_AUDITORIA_S213.md` ni de otras carpetas `experiments/_s213_*` (obstáculo deliberado).

## 2. En una pantalla

1. En los últimos 30 días (2026-11-06 a 2026-12-05) MIROVA tuvo 381 pasadas nocturnas con alerta en los 11 volcanes y
   publicamos 376. Sólo una era protegida (Chaitén, MODIS Terra 2026-11-19 02:30, 1,07 MW), y es dudosa: las otras 7
   pasadas de esa noche, de MIROVA, dicen 0 MW. Ninguna alerta de MIROVA quedó sin pasada nuestra.
2. Lo más serio es de proceso: el producto Standard de NASA reemplaza al NRT y puede borrar una alerta que MIROVA vio y
   el NRT publicó (Cordón Caulle 2026-11-07 06:30, CONFIRMADO). El banco compara nuestro Standard con el NRT que leyó
   MIROVA sin decirlo: 4 de las 60 sobrepublicaciones del mes existen sólo en el Standard.
3. La regla D-9 se aplica a MIROVA y no a nosotros: 7 de las 8 «sobrepublicaciones» de VIIRS 375 en negativos limpios
   son pasadas donde la tabla cruda de MIROVA dice ALERTA_TERMICA de 0,02 a 0,05 MW. Contra la tabla cruda, la tasa
   baja de 8 de 380 a 1 de 380.
4. El límite cráter o lejano se mide desde nuestro vent y MIROVA lo mide desde su centro de grilla: de marzo a diciembre
   eso dio vuelta 14 pasadas, 6 confirmadas por la tabla de MIROVA (4 publicaciones que MIROVA llama fuera del límite,
   una de 3,1 MW en Planchón-Peteroa, y 2 alertas de MIROVA no publicadas). Confirma la SOSPECHA V5-02 de S175.
5. El SWIR de otro sensor (NHI-v1) respalda nuestras publicaciones en Nevados de Chillán (15 de 17 escenas calientes) e
   Isluga (5 de 17); en Tupungatito y Cordón Caulle no ve calor (0 de 20 y 0 de 16), lo que no descarta calor débil.

## 3. Hallazgos

Orden por gravedad, lo peor primero. Todo número se midió sobre e956bd923.

### 601. El Standard borró una alerta que MIROVA vio y que el NRT publicó

- TÍTULO: El reemplazo NRT por Standard borró una anomalía de Cordón Caulle que MIROVA vio y el operador tuvo a la vista.
- SCRIPT:SALIDA: `d04_historia_nrt.py` → `d04_salida_versiones.csv` y `d04b_resumen_nrt_std.csv` (fila 46);
  `d01_salida/records_2026-11-06_2026-12-05.csv`.
- QUÉ PASA: Cordón Caulle tuvo esa noche una anomalía débil (MIROVA: ALERTA_TERMICA 0,36 MW a 8,19 km, en tabla y OCR).
  Nuestro NRT la publicó (0,26 MW, 4 píxeles). Tres días después llegó el Standard: la celda decisiva quedó al 95,8 %
  del umbral (`c_eti` 0,002875 contra 0,003), 0 píxeles, y el record se reemplazó entero; `standard_alternativo` es
  None. Hoy el record dice 0 MW. Es un caso real de R4FA-109 y R8FU-102, que las actas dejaron como posibles.
- CÓMO SE VE EN EL DASHBOARD: quien miró el tablero el 7-nov vio el punto; quien revise la serie hoy ve esa pasada en 0
  y una noche más tranquila que la que vieron MIROVA y nuestro NRT.
- CÓMO REPRODUCIRLO: `python d04_historia_nrt.py` (lee la historia de `data/mirova_equivalent/PuyehueCordonCaulle.json`
  hasta e956bd923); PuyehueCordonCaulle, VIIRS_NOAA20, pasada 2026-11-07 06:30 UTC; granule Standard
  `VJ102IMG.A2026311.0630.021.2026311130202.nc`, processed_utc 2026-11-10T05:21:37Z.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD: 3. Esta vez fueron 0,36 MW, no protegida; el mecanismo no mira la magnitud y puede borrar una protegida
  vista por MIROVA. Explica 1 de las 5 alertas de MIROVA no publicadas del mes.

### 602. El banco compara nuestro Standard con el NRT que leyó MIROVA

- TÍTULO: La vara mezcla productos: 2.468 de 2.497 records nocturnos del mes son Standard y MIROVA publica desde el NRT.
- SCRIPT:SALIDA: `d01_salida/records_2026-11-06_2026-12-05.csv` (columna producto), `d06_log.txt` (producto por mes),
  `d04b_resumen_nrt_std.csv`.
- QUÉ PASA: NASA entrega primero el NRT (lo que MIROVA procesa y lo que el operador ve en vivo) y días después el
  Standard, con otra calibración y geolocalización. El record NRT se reemplaza por el Standard. El banco, la auditoría
  semanal y la comparación vía/K leen el JSON, o sea el Standard. De las 60 pasadas que publicamos sin alerta de MIROVA
  en el mes, 4 existen sólo en el Standard porque el NRT no publicaba: Láscar MODIS Aqua 2026-11-08 08:00 (0,246 MW),
  Láscar VIIRS 750 NOAA-20 2026-11-09 05:48 (0,489 MW), Lastarria VIIRS 375 2026-11-06 06:42 (0,032 MW) y Tupungatito
  VIIRS 375 2026-11-11 05:12 (0,042 MW). La pérdida del hallazgo 601 también existe sólo en el Standard.
- CÓMO SE VE EN EL DASHBOARD: invisible para el operador en vivo; tuerce las métricas de paridad y las vigilancias.
- CÓMO REPRODUCIRLO: `python d04_historia_nrt.py`; filas 8, 12, 19 y 57 de `d04b_resumen_nrt_std.csv`.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD: 2. Un evaluador que decide reversiones o encendidos con estas cifras mide otro producto que MIROVA.

### 603. El límite del cráter se mide desde otro punto que MIROVA y da vuelta la publicación en el borde

- TÍTULO: Origen de la distancia (vent contra centro de grilla de MIROVA): 14 pasadas cambian de lado de marzo a diciembre.
- SCRIPT:SALIDA: `d14_origen_radio.py` → `d14_log_mar_dic.txt`, `d14_log_30d.txt`, `d14b_casos_origen.txt`.
- QUÉ PASA: el tablero decide cráter o lejano con la distancia desde nuestro vent (`distance_class`). MIROVA decide con
  la distancia desde el centro de su grilla. Los dos puntos están a unos 5 km en Tupungatito, 7,6 km en Cordón Caulle y
  2 km en Planchón-Peteroa (`docs/MIROVA_DIVERGENCES.md` l. 1259 a 1261, TEXTO). Un foco cerca del borde del radio
  queda adentro para uno y afuera para el otro. En la ventana larga, 14 pasadas con cúmulo de energía cambian de lado.
  En 6 la tabla de MIROVA trae la distancia y coincide con nuestro punto medido desde su centro (diferencia de 0,16 a
  0,41 km): el foco es el mismo y sólo cambia el origen.
  - Publicamos y MIROVA dice FALSO_POSITIVO (fuera del límite): Tupungatito 2026-11-17 06:36 (0,513 MW; MIROVA 8,05 km,
    nosotros 7,887 km desde su centro y 4,659 km desde el vent; límite 7), Planchón-Peteroa 2026-09-16 06:00 (3,105 MW;
    3,46 contra 3,216 km; límite 3), Cordón Caulle 2026-06-21 06:30 (0,897 MW; 24,38 contra 23,97 km; límite 20) y
    2026-09-17 04:48 (0,235 MW; 23,05 contra 22,82 km).
  - MIROVA alerta y no publicamos: Láscar 2026-09-04 05:24 (MIROVA 0,36 MW a 4,24 km; nuestro punto a 4,498 km de su
    centro y 5,096 km del vent; límite 5) y Planchón-Peteroa VIIRS 750 2026-08-15 05:06 (0,09 MW a 2,25 km; 2,031
    contra 4,019 km; límite 3).
  Ninguna es protegida. S175 lo dejó como SOSPECHA V5-02 de gravedad 2 (`docs/AUDIT_S175.md` l. 165, TEXTO: «el origen
  de 303 también torna dudosa la clase summit/far de Tupungatito y Puyehue»). Hoy está medido y alcanza también a Láscar
  y Planchón-Peteroa.
- CÓMO SE VE EN EL DASHBOARD: el operador ve como anomalía de cráter un foco que MIROVA marca fuera del límite (hasta
  3,1 MW en Planchón-Peteroa), y no ve dos alertas débiles que MIROVA sí marca.
- CÓMO REPRODUCIRLO: `python d01_banco_30d.py 2026-03-01 2026-12-05` y luego `python d14_origen_radio.py
  d01_salida/records_2026-03-01_2026-12-05.csv`; pasadas UTC listadas arriba.
- CONFIANZA: CONFIRMADO para las 6 con distancia de tabla; SOSPECHA para las otras 8 (sin distancia de tabla).
- GRAVEDAD: 2.

### 604. La regla D-9 vale para MIROVA y no para nosotros

- TÍTULO: La sobrepublicación de VIIRS 375 en negativos limpios es casi entera D-9 contando un acuerdo como desacuerdo.
- ARCHIVO:LÍNEA y SCRIPT:SALIDA: `scripts/clase_mirova.py:107` a `:111` (umbral 0,05, regla SN); `frontend/index.html:918`
  (nivel «Muy Bajo» para todo valor entre 0 y 1 MW); `d17_d9_en_sobrepublicadas.py` → `d17_log.txt`;
  `d11_umbral_y_borde.py` → `d11_log.txt`.
- QUÉ PASA: D-9 dice que una alerta VIIRS 375 de MIROVA de 0,05 MW o menos cuenta como «MIROVA no vio nada»
  (`docs/S151_CRITERIO_CLASE_MIROVA.md` l. 13 a 14, TEXTO: «es una pasada que el banner de MIROVA llama NONE: no es
  alerta "Muy Bajo"»). No dice qué pasa con lo nuestro del mismo tamaño, y el tablero lo publica como «Muy Bajo». En el
  mes, de las 41 pasadas VIIRS 375 que publicamos sin alerta de MIROVA, 16 tienen en la tabla cruda de MIROVA una
  ALERTA_TERMICA de 0,02 a 0,05 MW en la misma pasada (Lastarria 6, Tupungatito 3, Chaitén 2, Planchón-Peteroa 2,
  Láscar 1, Isluga 1, Cordón Caulle 1). Entre los negativos limpios son 7 de 8: la tasa de publicación en negativos
  limpios de VIIRS 375 (8 de 380, 2,1 %) baja a 1 de 380 contra la tabla cruda.
- CÓMO SE VE EN EL DASHBOARD: el operador ve «Muy Bajo» con 0,02 a 0,05 MW; MIROVA lo lista como ALERTA_TERMICA en su
  tabla y como NONE en su banner. Las métricas de paridad lo cuentan contra nosotros.
- CÓMO REPRODUCIRLO: `python d17_d9_en_sobrepublicadas.py`; por ejemplo Lastarria VIIRS 375 2026-11-12 05:30 UTC
  (publicamos 0,040 MW; MIROVA ALERTA_TERMICA 0,04 MW en tabla y OCR).
- CONFIANZA: CONFIRMADO.
- GRAVEDAD: 2. Tuerce la vara con que se juzga la sobrepublicación de VIIRS 375 y cualquier regla que la use; no tuerce
  una alerta protegida.

### 605. Única alerta protegida del mes no publicada: Chaitén, MODIS Terra

- TÍTULO: Chaitén 2026-11-19 02:30 MODIS Terra, MIROVA 1,07 MW a 3,61 km; la vía no alerta ni en NRT ni en Standard.
- SCRIPT:SALIDA: `d01_salida/records_2026-11-06_2026-12-05.csv`; `d04b_resumen_nrt_std.csv` fila 0;
  `d12_chaiten_20261119.txt`; `d12b_chaiten_noche_1119.txt`; `d05_salida_nhi_escenas_oct25_dic06.csv`.
- QUÉ PASA: MIROVA vio un solo píxel MODIS de 1 km con 1,07 MW a 3,61 km de su centro (su OCR anota «VRP truncado por
  MIROVA en MODIS: real ∈ [1, 2) MW»). Nuestra vía no alertó: la celda decisiva quedó al 84 % del umbral (`c_nti`
  0,004864 contra 0,0058), igual en el NRT y en el Standard. Las otras 7 pasadas de esa noche en la tabla de MIROVA
  (VIIRS 375 y 750 a las 05:06, 06:06 y 06:48, MODIS Aqua a las 08:25) dicen RUTINA 0 MW, y las alertas de MIROVA en
  Chaitén del mes son de 0,04 a 0,26 MW a 0 a 0,75 km. NHI no ve calor SWIR en Chaitén entre el 10 y el 28 de noviembre
  (8 escenas, 0 píxeles calientes). Lo más probable es un píxel aislado del lado de MIROVA, pero no lo puedo probar.
- CÓMO SE VE EN EL DASHBOARD: esa pasada sale en 0; el gráfico de MIROVA muestra un palito de 1 MW.
- CÓMO REPRODUCIRLO: `python d01_banco_30d.py 2026-11-06 2026-12-05`; Chaiten, MODIS_TERRA, 2026-11-19 02:30 UTC,
  granule `MOD021KM.A2026323.0230.061.2026323131906.hdf`.
- CONFIANZA: CONFIRMADO que no publicamos; SOSPECHA que la alerta de MIROVA sea un artefacto.
- GRAVEDAD: 2.

### 606. Borde de gránulo: MIROVA lista con 0 MW el gránulo donde el volcán apenas aparece

- TÍTULO: En 3 pasadas del mes MIROVA lista el gránulo semivacío con 0 MW y nosotros publicamos el gránulo vecino completo.
- SCRIPT:SALIDA: `d03_vecino_referencia.py` → `d03_log.txt`; `d11_umbral_y_borde.py` → `d11_log.txt`, bloque (B).
- QUÉ PASA: cuando el volcán cae en el borde entre dos gránulos VIIRS consecutivos de 6 minutos, MIROVA lista el
  segundo con RUTINA 0 MW y no lista el primero. A nosotros el segundo nos sale como escena inválida (la vía no lo puede
  medir) y el primero mide el volcán entero y publica: Nevados de Chillán NOAA-21 2026-11-14 06:36 (25,3 MW en VIIRS
  375, 26,5 MW en VIIRS 750), NOAA-20 2026-11-23 06:24 (22,9 y 31,1 MW) y Láscar NOAA-21 2026-11-11 05:48 (0,40 y 0,33
  MW). Nevados de Chillán estaba en erupción y NHI ve calor SWIR el 2026-11-13 y el 2026-11-23. Aquí el que pierde
  calor es MIROVA. El banco deja estas pasadas en `sin_info` (bien), así que no entran a ninguna métrica y nadie las ve.
- CÓMO SE VE EN EL DASHBOARD: nuestro tablero muestra la anomalía; el gráfico de MIROVA muestra 0 a esa hora.
- CÓMO REPRODUCIRLO: `python d11_umbral_y_borde.py`; NevadosDeChillan VIIRS_NOAA21 2026-11-14 06:36 y 06:42 UTC.
- CONFIANZA: CONFIRMADO que ocurre; SOSPECHA que la fila de 0 MW de MIROVA sea el NaN de una escena semivacía (el
  código lo deja SIN DATO, `scripts/banco_paridad.py:309` a `:316`).
- GRAVEDAD: 1. No tuerce nuestra alerta; tuerce cualquier lectura de paridad que use esas filas.

### 607. El Standard triplicó la magnitud del NRT en Nevados de Chillán

- TÍTULO: Misma pasada, NRT 10,95 MW y Standard 27,21 MW.
- SCRIPT:SALIDA: `d04b_resumen_nrt_std.csv` filas 29 y 32.
- QUÉ PASA: Nevados de Chillán NOAA-20 2026-11-07 06:24: VIIRS 375 pasa de 10,95 MW (5 píxeles) en el NRT a 27,21 MW
  (18 píxeles) en el Standard; VIIRS 750 de 10,97 MW (2 píxeles) a 32,23 MW. No sé si el NRT traía el gránulo recortado
  o con otra geolocalización. MIROVA no lista esa pasada.
- CÓMO SE VE EN EL DASHBOARD: el valor de esa pasada cambió de unos 11 MW a casi el triple días después.
- CÓMO REPRODUCIRLO: `python d04_historia_nrt.py`; NevadosDeChillan VIIRS_NOAA20 2026-11-07 06:24 UTC.
- CONFIANZA: CONFIRMADO el cambio; SOSPECHA la causa.
- GRAVEDAD: 1.

### 608. Nevados de Chillán MODIS: nuestro foco y el de MIROVA difieren 1,7 km en radio

- TÍTULO: Diferencia de radio mediana 1,73 km (n 44) en MODIS de Nevados de Chillán, contra 0,02 a 0,49 km en VIIRS
  de casi todos los volcanes.
- SCRIPT:SALIDA: `d09_posicion_radios.py` → `d09_log.txt`; `d09b_ndc_modis_pico.py` → `d09b_log.txt`.
- QUÉ PASA: en las 44 alertas MODIS pareadas y publicadas de Nevados de Chillán del mes, la distancia de MIROVA y la
  nuestra (las dos desde el centro de MIROVA) difieren 1,73 km en la mediana y más de 2 km en el 22,7 %. Con el píxel
  pico en vez del centroide baja a 1,39 km. Las distancias de MIROVA son de celda (1,0; 1,41; 2,0; 2,24; 2,83; 4,12
  km), lo que confirma la cuantización de D15. La causa puede ser la geolocalización MODIS de D35 (interpolamos la
  grilla de 5 km; MIROVA usa MOD03), pero no lo probé. No cambia ninguna publicación (límite 5 km).
- CÓMO SE VE EN EL DASHBOARD: el punto MODIS en el mapa queda a 1 a 2 km del que muestra MIROVA.
- CÓMO REPRODUCIRLO: `python d09b_ndc_modis_pico.py`.
- CONFIANZA: CONFIRMADO la diferencia; SOSPECHA la causa (D35 o D15).
- GRAVEDAD: 1.

### 609. Las «protegidas perdidas» de marzo a diciembre son calor lejano con el VRP igual al de MIROVA

- TÍTULO: 20 de las 21 protegidas no publicadas de marzo a diciembre son filas sólo OCR cuyo calor está a 9 a 29 km.
- SCRIPT:SALIDA: `d15_ventana_larga.py` → `d15_log.txt`, `d15_salida_protegidas_no_publicadas.csv`;
  `d15b_protegidas_dist_ocr.txt`; `d15c_pixeles_crater.txt`.
- QUÉ PASA: de 594 pasadas protegidas publicamos 573. De las 21 restantes, 20 son VIIRS 375 sólo OCR (15 de Suomi NPP,
  5 de NOAA-20 y NOAA-21) en Láscar, Lastarria, Isluga, Tupungatito y Cordón Caulle. En todas, nuestro cúmulo radiante
  tiene casi el mismo VRP que MIROVA (por ejemplo Isluga 2026-04-07: 4,125 contra 4,12 MW) pero está a 9 a 29 km,
  mientras el OCR lee la distancia a 0,8 a 10,5 km. En 12 hay píxeles nuestros alertados dentro del radio, todos con 0
  MW. Es la forma conocida de D32 y de la regla «radiante»: MIROVA suma todo el calor y lo dibuja cerca del cráter. Las
  15 de Suomi NPP caen además antes del hito del OCR del 2026-10-09 (`scripts/calidad_referencia_mirova.py:34`). La
  número 21 es la de Chaitén (605). Ya estaba aceptado (`docs/ACTA_CIERRE_AUDITORIA_CODEX_2026-11-24.md` l. 31); lo
  nuevo es que el número de hoy es casi todo referencia.
- CÓMO SE VE EN EL DASHBOARD: invisible; infla la cuenta de pérdidas.
- CÓMO REPRODUCIRLO: `python d01_banco_30d.py 2026-03-01 2026-12-05` y luego `python d15_ventana_larga.py`.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD: 1.

## 4. Pendientes heredados (puerta de entrada)

Filas con mi letra como frente sugerido (13) y las secundarias o SIN_FRENTE que mi medición toca.

| Fila | Pendiente | Veredicto | Evidencia de hoy |
|---|---|---|---|
| 7 y 14 | S179-2.6 y 5.5: #981, encendido por fecha explícita, nulo de guardias, lectura fuera de muestra | EN PARTE | #981 se mergeó como documento (`tasks/LOOP_OBJETIVOS.md` l. 1057 a 1058, rama loop). La historia de los 11 sí se reemplazó: 73.005 records con perfil `_s172_retro_paquete` y 3.073 de producción (`d10_log.txt`). La fecha que deduce la vigilancia cae después de cada merge (MODIS 2026-11-02T20:11:43Z, VIIRS 750 2026-11-11T13:39:30Z, VIIRS 375 2026-11-11T13:45:35Z), porque `scripts/vigilancia_guardia_modis.py:153` a `:155` descarta lo reprocesado por perfil. No es «fecha explícita», pero el riesgo que la motivó no ocurre. Nulo de guardias y lectura fuera de muestra: SIN DATO aquí. |
| 15 | S179-5.6: lector de la retrospectiva | SIN DATO | El lector vivía en experimentos de S174 a S179; no hay script en `scripts/` ni una próxima lectura programada. Lo que medía (protegidas sólo OCR perdidas por «radiante») está medido hoy en 609. |
| 18 | R3 F7-318, D-9 en una sola lectura | YA CORREGIDO | Regla SN en `scripts/banco_paridad.py:601`, `scripts/auto_audit_weekly.py:232`, `:248` y `:710`, `scripts/comparacion_via_k.py:572` y `:581`, `scripts/clasificacion_referencia.py:156`, `scripts/vigilancia_guardia_viirs.py:170`, `scripts/vigilancia_sombra.py:533`. `scripts/vigilancia_guardia_modis.py:597` usa la regla original, pero D-9 sólo toca VIIRS 375 (`scripts/clase_mirova.py:109`). Ver 604 por la asimetría. |
| 19 | R3 F8-107 y F3-102, escena sin ángulo solar | VIGENTE como límite, 0 casos | 0 de 76.078 records sin `solar_zenith_deg` (`d06_log.txt`). |
| 22 | R3, tres protegidas sin record | VIGENTE | Siguen las 3, todas sólo OCR: Láscar VIIRS 375 y 750 2026-03-11 06:18 (4,35 y 2,0 MW) e Isluga VIIRS 375 2026-03-10 04:54 (1,45 MW); no hay record nuestro, ni siquiera inválido, a ±120 s. En total hay 16 alertas sin record, todas del 10 al 12 de marzo (`d15_log.txt`, bloque d). El barrido no las recuperó. |
| 35 | R10FX-109, guardia y semanal resuelven distinto tabla contra OCR | SIN DATO | No audité la guardia. |
| 49 | R11FY-109, el insumo histórico no guarda la posición | SIN DATO | El acta no nombra el insumo y no lo identifiqué. |
| 66 | R5FA-106 a 110, controles del evaluador | SIN DATO | Fuera de mi medición; los controles del banco que usé responden (sección 6). |
| 71 | R5FCD-101, pareo a 120 s | VIGENTE como límite, 0 casos | 0 pares del mismo volcán y sensor a 120 s o menos en 76.078 records; control a 600 s: 1.229 pares (`d06_log.txt`). |
| 96 | R8FV-V202, MIROVA publica calor que la vía anula por reflejo | VIGENTE como límite, 0 casos | 85 records anulados por reflejo en toda la historia de los 11: MIROVA dijo RUTINA en 78 y FALSO_POSITIVO en 7; ninguna alerta (`d16_reflejo_dia.txt`). |
| 119 | D12, MODIS Láscar pierde 70 de 79 alertas | YA CORREGIDO con la vía | Láscar MODIS de marzo a octubre: 79 de 81 alertas de MIROVA publicadas y 40 de 40 protegidas (`d15_log.txt`, bloque b). El encabezado de D12 sigue «congelado» (seguimiento documental). |
| 139 | D34, el código de MIROVA para VIIRS 750 difiere de producción en 10 de 13 puntos | YA CORREGIDO en producción | `pipeline/profiles/mirova_equivalent.yaml:38`, `:58` y `:88` encienden la vía en los tres sensores; la marca S186 de D34 (`docs/MIROVA_DIVERGENCES.md` l. 3565 a 3570) dice que el título describe K. El encabezado sigue diciendo ABIERTA (seguimiento documental). |
| 52, 87, 88 y 99 | R4FA-109, R8FU-102, R8FU-103: el Standard cambia lo que MIROVA vio en el NRT | VIGENTE, ahora con casos | 601 (un Standard borra una alerta vista) y 602 (4 alertas nacen con el Standard donde MIROVA dice RUTINA). |
| 24 | R3, 24 de 517 protegidas no publicadas, todas nombradas | VIGENTE, explicado | Hoy 21 de 594 (marzo a diciembre): 20 son calor lejano con el mismo VRP (609) y 1 es Chaitén (605). |
| 2 | S179-2.1, posición radiante o cercana en VIIRS 375 | Resuelta antes; dato de hoy | Diferencia de radio contra la tabla en VIIRS 375: mediana 0,08 a 0,43 km en 8 volcanes y 0,84 km en Nevados de Chillán (`d09_log.txt`). |
| 122 | D15, `Distancia_km` cuantizada | VIGENTE | Valores de MIROVA en MODIS de Nevados de Chillán: 1,0; 1,41; 2,0; 2,24; 2,83; 4,12 km (`d09b_log.txt`). |
| 140 | D35, geolocalización MODIS | Sin veredicto; dato nuevo | Ver 608 (SOSPECHA de relación). |
| 50 | R11FY-V202, NRT medido sin alerta reemplazado por Standard no medido | SIN DATO | En las 66 pasadas que recorrí en la historia no hubo ningún Standard inválido sobre un NRT válido (`d04b_resumen_nrt_std.csv`); no medí el resto. |

Descarto con una línea, por no ser de mi eje: filas 3, 4 y 6 (reversión y reglas selladas: E); 8 y 13 (vigilante
diario: C; el caso 605 le sirve de ejemplo); 12 (rebase: C); 16 (sin verificar: A); 17, 25, 27 a 31, 34, 36 a 39, 55,
72, 90 a 92, 98, 103, 110, 112, 142 a 144 y 149 (vigilancias, NRT, Standard y CI: C); 20, 93, 95, 97, 101, 102, 118,
123, 127 y 137 (física, umbrales y magnitud: G o E); 21 y 141 (documental: B); 48, 61, 62, 65, 73, 100, 104, 106 y 120
(pruebas o higiene sin relación con MIROVA por pasada); 56 y 67 (sombra: A o F).

## 5. SEGUIMIENTOS (fuera de mi eje)

- Encabezados de `docs/MIROVA_DIVERGENCES.md` desactualizados: D34 (l. 3563) dice ABIERTA aunque el texto describe K, y
  D12 (l. 1855) sigue «congelada» aunque la vía publica 40 de 40 protegidas de Láscar MODIS. Documental (frente B).
  CONFIRMADO.
- Pedido recibido de otra sesión (frente E, 2026-12-06): subir a git y quitar los worktrees que ya no se usen. NO lo
  hice: este encargo prohíbe commit, push y tocar worktrees. Queda para quien orquesta. Espacio liberado: 0.
- C: quedó con 4,5 GB libres al cerrar (umbral de parada 3 GB). Mi carpeta en C: pesa poco; lo pesado está en D:.

## 6. VERIFICADO LIMPIO

Cada línea dice la vara contra la que se verificó.

- El banco corre sobre la base y sus controles responden (vara: el propio banco). Identidad del predicado verdadera;
  «todo publica» da 1 y «nada publica» da 0 en los tres sensores; AUC del barajado por volcán 0,475 a 0,523; oráculo 1;
  `cambio_detector.js` cargó sin aviso. Control positivo mío: marcar como alerta una pasada no publicada baja el recall
  MODIS de 44 de 46 a 0,9362 (`d01_log_2026-11-06_2026-12-05.txt`, `d01_salida/resumen_2026-11-06_2026-12-05.json`).
- Recall contra MIROVA en 30 días (vara: etiqueta del banco con D-9 y predicado del tablero ejecutado con node): MODIS
  44 de 46, VIIRS 375 243 de 245, VIIRS 750 89 de 90 pasadas; 0 alertas de MIROVA sin record. La ventana no pisa ningún
  hito de calidad de la referencia (el aviso A119 no se imprimió).
- Cobertura inversa (vara: filas de MIROVA de cualquier tipo): de 2.435 filas nocturnas, 36 sin record nuestro, todas
  RUTINA (`d08_log.txt`).
- Ningún cúmulo con energía dentro del límite medido desde el centro de MIROVA quedó sin publicar en 30 días (consulta
  sobre `d01_salida/records_2026-11-06_2026-12-05.csv`: 0 filas).
- Fin de Suomi NPP (vara: los datos): último record el 2026-11-01 06:24; las pasadas nocturnas VIIRS 375 nuestras bajan
  de 1.376 (octubre) a 933 (noviembre) y las de MIROVA de 961 a 822 (`d07_log.txt`, `d07b_por_satelite.txt`). Está
  declarado en `pipeline/fetch.py:29` a `:30` (`scripts/ceses_esperados.json`). No se perdió ninguna alerta.
- Escenas inválidas nocturnas de marzo a diciembre (vara: filas de MIROVA pareadas): 805, ninguna con alerta de MIROVA
  (`d15_log.txt`, bloque c).
- Posición VIIRS contra la tabla (vara: `Distancia_km` de la tabla, mismo origen): mediana de la diferencia 0,02 a 0,49
  km en 12 de 14 combinaciones de volcán y sensor VIIRS (Nevados de Chillán 0,84 y 1,08 km); ninguna diferencia mayor
  que 2 km en VIIRS (`d09_log.txt`). Es diferencia de radios (A93): no prueba el mismo punto.
- Lector del NRT en la historia: el control (Láscar VIIRS 750 NOAA-21 2026-12-06 06:24, NRT en la base) apareció; 0
  pasadas sin historia (`d04_log.txt`).
- Lector NHI: control positivo Nevados de Chillán con 15 de 17 escenas calientes (`d05_log.txt`).

## 7. SIN DATO

- Imágenes y KMZ de MIROVA del periodo: sin GeoTIFF nuevos desde el 2026-09-22 (`d13_gh13_tif_index.txt`).
- Contraste SWIR de Lastarria y Planchón-Peteroa: NHI-v1 no los tiene; Landsat-v1 no tiene carpeta de Lastarria.
- Si la fila de 0 MW de MIROVA en un gránulo semivacío es medición o NaN (606).
- Si MIROVA sigue procesando Suomi NPP: el CSV no trae el satélite.
- Pendientes 35, 49, 66 y 50 (sección 4).

## 8. Clasificación A54 de lo que publicamos sin alerta de MIROVA (30 días)

60 pasadas nocturnas válidas publicadas sin alerta de MIROVA en la pasada (`d02_publicadas_sin_alerta.txt`).
Categorías de A54 (`docs/CLAUDE_HISTORIA.md` l. 850 a 867, TEXTO): (a) MIROVA sí lo vio y el cruce falla, (b) rasgo
volcánico real que MIROVA no publica, (c) geotermal o lacustre no volcánico, (d) artefacto real. Los grupos no se
solapan y suman 60.

| Grupo | Pasadas | Categoría | Evidencia |
|---|---|---|---|
| Tabla cruda de MIROVA con ALERTA de 0,02 a 0,05 MW en la misma pasada (D-9) | 16 | (a) | `d17_log.txt` (604) |
| MIROVA vio calor sin ubicarlo (ALERTA_SIN_GEOMETRIA_OCR) | 10 | (a) | etiqueta `sin_geometria` |
| Nevados de Chillán, gránulos que MIROVA no lista o lista en el borde, 1,8 a 32 MW | 11 | (a) o (b) | NHI 15 de 17 escenas calientes; 606 |
| Origen de la distancia (Tupungatito 2026-11-17 06:36) | 1 | (a) | 603 |
| Isluga, Láscar y Chaitén, débiles, sin alerta cruda | 11 | (b) probable | NHI: Isluga 5 escenas calientes, Láscar 1 (2026-11-02), Chaitén 1 (2026-11-03) |
| Tupungatito y Cordón Caulle, débiles, sin alerta cruda | 9 | (b) o (d), SIN DATO | NHI 0 de 20 y 0 de 16; A54 nombra el anillo glaciar de Tupungatito y el cirro de Cordón Caulle como artefactos |
| Lastarria 2026-11-17 05:36 (0,16 MW), sin alerta cruda | 1 | (b) o SIN DATO | sin serie NHI |
| Láscar MODIS Aqua 2026-11-08 08:00, existe sólo en el Standard | 1 | sin clasificar | 602 |

## 9. FORMAS DE MEJORAR (cada una atada a un hallazgo)

1. (601, 602) Conservar el NRT cuando el Standard cambia lo publicado (la decisión 1 de la ronda 11 ya lo propone
   para el cráter; extenderlo a «el NRT publicaba y el Standard no»), y que el banco pueda medir contra la versión NRT
   de cada pasada, que es la que leyó MIROVA.
2. (603) Calcular cráter o lejano también desde el centro de grilla de MIROVA, al menos como campo de comparación, y
   que el banco cuente las pasadas donde los dos orígenes discrepan. Qué se publica lo decide Nicolás.
3. (604) Declarar qué hace D-9 con lo nuestro: marcar en el tablero «bajo 0,05 MW, MIROVA lo llama NONE», o contar
   como acuerdo la pasada donde la tabla cruda de MIROVA trae la misma alerta mínima.
4. (606) Que el banco reconozca el par de borde (gránulo inválido con fila de MIROVA y gránulo vecino válido a 6
   minutos) y lo informe como estrato aparte.
5. (609) Que el conteo de protegidas perdidas separe «calor lejano con el mismo VRP» de «pérdida en el cráter».

## 10. COSAS QUE FALTAN

- Una vigilancia que compare la versión NRT y la Standard de cada pasada con alerta: hoy nadie ve que el Standard borra
  una alerta vista (601). Lo sufre quien revisa la historia de un volcán.
- Contraste SWIR sistemático: Landsat-v1 y NHI-v1 existen, pero ninguna métrica de paridad los usa para clasificar
  las sobrepublicaciones (A54 se hace a mano). Lo sufre la decisión de qué es falso positivo.
- Serie NHI de Lastarria (no está en NHI-v1 ni en Landsat-v1); Lastarria aporta 7 de las 60 sobrepublicaciones del mes.
- Una fuente de posición de MIROVA posterior al 2026-09-22 (sin GeoTIFF ni KMZ nuevos): la posición sólo se compara
  por radios cuantizados.

## 11. PRUEBAS DE CAMPO

- Mirar en las PNG de MIROVA de Planchón-Peteroa 2026-09-16 06:00 dónde está el foco de 3,1 MW que publicamos y MIROVA
  llama fuera del límite. Decide si 603 cambia qué se publica; desbloquea la forma de mejorar 2.
- Mirar la imagen de MIROVA de Chaitén 2026-11-19 02:30 (MODIS). Decide si 605 es pérdida o artefacto de MIROVA.
- Mirar en el tablero publicado la pasada de Cordón Caulle 2026-11-07 06:30: hoy debe salir 0 MW. Confirma 601 en el
  sistema real.
- Preguntar a un geólogo del OVDAS si las publicaciones de 0,02 a 0,05 MW («Muy Bajo») le sirven o le meten ruido.
  Decide 604.

## 12. FUERA DE ALCANCE

Pasadas diurnas, la sombra diaria, la guardia K como objeto, el código del pipeline (auditado por Codex) y el tablero
como objeto.

## 13. Instrumentos (en CARPETA, con su salida al lado)

`d01_banco_30d.py` (banco del repo importado sin tocar), `d03_vecino_referencia.py`, `d04_historia_nrt.py`,
`d05_nhi_contraste.py`, `d06_conteos_heredados.py`, `d07_cobertura_mensual.py`, `d08_mirova_sin_nuestro.py`,
`d09_posicion_radios.py`, `d09b_ndc_modis_pico.py`, `d10_encendido.py`, `d11_umbral_y_borde.py`, `d14_origen_radio.py`,
`d15_ventana_larga.py`, `d17_d9_en_sobrepublicadas.py`; consultas cortas guardadas como `d02_*.txt`, `d07b_*.txt`,
`d12*.txt`, `d15b_*.txt`, `d15c_*.txt`, `d16_*.txt`. Cada script lleva en su cabecera las dos preguntas del
instrumento. Los CSV grandes de records están en `d01_salida\`.
