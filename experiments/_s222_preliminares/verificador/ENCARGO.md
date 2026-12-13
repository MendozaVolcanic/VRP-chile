# Encargo del verificador limpio (S222, preliminares)

## La pregunta (del dueño, geólogo de SERNAGEOMIN)

¿Qué tan factible es que las anomalías térmicas que el tablero publica en los 42 volcanes «preliminares» (volcanes
chilenos que MIROVA no vigila, procesados una vez al día de noche con un port del detector operacional de MIROVA sobre
VIIRS 375 m, VIIRS 750 m y MODIS) sean anomalías volcánicas reales y no artefactos? No hay referencia externa directa
(MIROVA no los cubre).

## Por qué un verificador

Quien hizo el análisis puede haberse equivocado en el código o haber leído los datos a favor de una hipótesis. Tú no ves
sus conclusiones a propósito: recalcula lo central con tu propio código y forma tu propia lectura. Después se comparan.

## Material (todo en `experiments/_s222_preliminares/` y su copia de datos)

- `datos/data/historia_34/*.json` (32 volcanes, 2025-02-15 a 2026-11-02) y `datos/data/sombra_34/*.json` (42 volcanes,
  desde 2026-11-03; 10 de ellos sólo desde fines de noviembre de 2026). Cada archivo: `{"records": [...]}`, un record
  por pasada de satélite. Campos útiles: `sensor`, `datetime_utc`, `vrp_mw`, `n_anomalous_pixels`, `anomaly_pixels`
  (lat, lon, bt_k), `primary_cluster` (vrp_mw, n_pixels, centroid_lat/lon, centroid_dist_km), `t_bg_k`,
  `sensor_zenith_deg`, `diag_codigo_mirova` (dayflag, motivo_vacio: null = escena procesable, n_abs, celdas_sin_dato,
  L_bk).
- `datos/volcanoes.yaml` (coordenadas de cada volcán), `datos/frontend/agua/<Volcan>.geojson` (capa de agua JRC
  >= 50 % de ocurrencia que usa el tablero, con su lógica en `datos/frontend/agua.js`).
- `datos/control_tierA/{Lascar,Villarrica,Llaima,Lastarria}.json`: 4 volcanes que sí vigila MIROVA, como controles
  (Láscar: domo/cráter activo; Villarrica: lago de lava; Lastarria: campo fumarólico; Llaima: sin actividad térmica
  persistente conocida en el periodo, hasta donde se sabe).
- `datos/index.html` (tablero; la función `mirovaEqVrp` y `RADIO_CUMBRE_SOMBRA_KM` deciden qué se publica).
- `datos/experiments/_s220_dia42_v2/juicio.json`: juicio SWIR (Sentinel-2/Landsat) de 81 alertas diurnas de una prueba
  de tres semanas (el día no se publica en los 42).
- `documentacion` externa local: `C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile/documentacion/AVTOD_Reath_2019_SupplementaryS1.md`
  (tabla S1: rasgos térmicos ASTER 2000-2017 por volcán, columna «Apparent VTF»).
- Los scripts del análisis: `s01_extraer.py`, `s02_metricas.py`, `s03_fuentes.py`, `s04_clasificar.py`,
  `s05_aisladas.py`, `s06_totales.py`, y sus salidas en `salidas/`. Sus cabeceras declaran las reglas.

## Qué hacer

1. **Recalcula con tu propio código**, leyendo los JSON crudos (no `salidas/*.csv`), al menos: cuántas pasadas
   nocturnas válidas y cuántas detecciones publicadas hay por volcán (publicada = lo que hace `mirovaEqVrp` para un
   volcán preliminar); qué volcanes tienen una fuente fija (muchas noches distintas con el píxel más caliente a ~1 km
   del mismo punto) y dónde está; cuántas publicadas caen sobre agua; y la tasa de detección según el cenit del sensor
   en las fuentes fijas principales y en el resto. Compara con `salidas/` y anota cada diferencia.
2. **Revisa los scripts** buscando errores que cambien números o conclusiones (predicado de publicación, noche, pareo
   de réplicas, nulo Monte Carlo, porte de la fracción de agua, membresía a fuentes, uso de `dayflag`).
3. **Forma tu propia lectura**: para cada volcán con publicadas, ¿real volcánica (a), real no volcánica (b), artefacto
   (c) o indeterminado (d)?, con la evidencia que la sostiene. ¿Qué fracción de lo publicado es probablemente real?
   ¿Qué falta para decidir el resto? Puedes buscar en línea la actividad o las fumarolas de los volcanes que lo
   necesiten (Global Volcanism Program bloquea lectores automáticos; prueba otras fuentes), citando la URL.
4. Escribe `verificador/VEREDICTO.md`: números recalculados contra los del análisis, errores encontrados (con
   archivo:línea), tu clasificación por volcán y tu respuesta a la pregunta. Tus scripts van en `verificador/`.

## Reglas

- No modifiques nada fuera de `verificador/` (ni los scripts del análisis ni el repo
  `C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile`). No despaches workflows, no uses credenciales.
- Nunca adivines un valor físico: si no lo sabes, dilo. Cada número de tu veredicto sale de un script tuyo con su
  salida guardada al lado.
- Si D: baja de 3 GB, para (`df -h /d`).
- Español de Chile (tú, no vos), sin guiones largos ni medios.
