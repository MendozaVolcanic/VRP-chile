# Serie térmica de Landsat 8/9 en Láscar, Nevados de Chillán y Villarrica (S244, 2026-12-27)

Laboratorio. No toca la detección ni la vista operacional y no está publicado. Criterio escrito antes de medir los cráteres:
`CRITERIO.md` (huella en `CRITERIO.sha256`). Medida y veredicto: `swir/termico_landsat.py`. Series: `data/laboratorio_termico/<área>/serie.json`.

## Qué salió

«Pasa» quiere decir que el cráter se separa del terreno según el criterio. **No dice desde cuántos grados creerle a un cambio:** el
cráter varía por su cuenta, y eso no lo mide el ruido de los controles.

| Volcán | Momento | Últimos 12 meses | Desde septiembre de 2022 | Ruido de los controles |
|---|---|---|---|---|
| Láscar | día | **no pasa** (16 despejadas de 42) | **pasa** (89 de 185) | 4,2 °C |
| Láscar | noche | sin tomas | sin tomas | |
| Nevados de Chillán | día | **no pasa** (10 de 42) | **no pasa** (53 de 186), los controles se mueven con el cráter (0,84) | 7,3 °C |
| Nevados de Chillán | noche | **no pasa** (44 de 86), los controles se mueven con el cráter (0,59) | **pasa** (181 de 320), cerca del límite (0,46 de 0,5) | 2,3 °C |
| Villarrica | día | **no pasa** (31 de 84) | **pasa** (118 de 368) | 9,4 °C |
| Villarrica | noche | **pasa** (42 de 85), ruido 2,5 °C | **pasa** (169 de 320) | 2,7 °C |

**Qué cambió al completar las noches.** Tanda 1 (corrida de Actions 52154966634): las 118 del último año. Tanda 2 (52167046441): 340 desde
septiembre de 2022, las 332 que se sabía que faltaban y 8 de Landsat 9 de octubre a diciembre de 2023 que el catálogo web de USGS no lista y su API
sí. Se leyeron todas.
- **Nevados de Chillán, 12 meses: de «pasa» a «no pasa»** con la tanda 1. Se había escrito que esas noches no cambiarían el veredicto, y no fue así.
- **Nevados de Chillán, serie completa: de «no pasa» a «pasa»** con la tanda 2, por poco: al remuestrear se mantiene en 76 % de los casos.
- **Villarrica, 12 meses: de «no se puede decir» a «pasa».** Se mantiene al quitar cualquier noche y en 996 de 1000 remuestreos (semilla 0;
  `comparacion.json` lo redondea a 1,0). La serie completa sigue en «pasa», ahora con todas las noches y sin la selección de S232.

### ¿Se repite cada año la subida lenta de Chillán?
**No se repitió en los dos años comparables, en 2025 por poco**, según un criterio escrito y sellado antes de lanzar la tanda 2 (`estacion/CRITERIO_ESTACION.md`, huellas en `estacion/SELLO.sha256`). Se
compara la mediana del cráter sobre su entorno entre mayo y septiembre con la de enero a mediados de marzo.

| Año | Noches (temprano, tarde) | Temprano | Tarde | Subida (intervalo de 90 %) | Juicio |
|---|---|---|---|---|---|
| 2023 | 10 y 9 | 6,5 °C | 6,6 °C | 0,0 °C (-3,3 a 2,1) | no se repite |
| 2024 | 17 y 3 | | | | no evaluable: hay tomas sólo hasta mayo |
| 2025 | 14 y 15 | 7,3 °C | 8,8 °C | 1,4 °C (-1,1 a 3,7) | no se repite, **por poco** (el límite es 3,8) |
| 2026 | 13 y 16 | 5,4 °C | 13,0 °C | 7,6 °C (5,4 a 8,5) | referencia |

**Qué se puede decir:** en 2026 el cráter se puso más tibio de noche desde mayo, meses antes de la lava de octubre, y en 2023 no pasó algo así.
Entre enero y septiembre hubo 14 noches despejadas con 12 °C o más sobre el entorno en 2026, contra una en 2023, una en 2024 y ninguna en 2025. Este
conteo se hizo después de ver los datos, y 2024 no es comparable: no tiene noches de junio a noviembre.

**Qué no se puede afirmar:**
- Que la subida fuera del volcán. Los controles también subieron en 2026, 1,1 °C, y lo mismo en 2023; pudo influir otra nieve u otro invierno.
- Que sirva para anticipar una erupción: es un solo caso, y se notó mirando hacia atrás.
- Que 2025 sea firme: al quitar una noche a la vez, en 9 a 16 de 29 casos (según el azar del remuestreo) el juicio pasaría a «no se puede decir», y con él la conclusión general.
- Que nunca se repita: son dos años comparables. Las ventanas se eligieron mirando 2026, lo que favorece que 2026 parezca distinto.

**La lava de Chillán se ve igual:** el 18 de octubre de 2026 el cráter estaba 90 °C sobre los controles, que esa noche estaban a 1,5 °C de su entorno. También
aparece un episodio corto el 15 y 16 de octubre de 2022 (40 y 77 °C sobre el entorno), que la serie de día muestra en las mismas semanas.

### Cuánto cambia el cráter por su cuenta
Diferencia entre dos tomas despejadas separadas por 9 días o menos; se da el valor que no supera el 95 % de los pares. **Calma medida:** hay VRP
publicado a 3 días o menos y todo es menor que 1 MW. **Sin dato:** no hay ninguna fila de VRP a 3 días o menos, y no se sabe si había calma.

| Volcán | Momento | Tomas en calma medida | Tomas sin dato | Cambio, sólo calma medida | Cambio, calma medida y sin dato |
|---|---|---|---|---|---|
| Láscar | día | 38 | 0 | hasta 6,4 °C (12 pares) | igual |
| Nevados de Chillán | día | 4 | 39 | sin pares: **no medido** | hasta 4,6 °C (20 pares) |
| Nevados de Chillán | noche | 34 | 120 | hasta 18,4 °C (20 pares; ver abajo) | hasta 9,6 °C (121 pares) |
| Villarrica | día | 45 | 18 | hasta 11,7 °C (28 pares) | hasta 13,0 °C (36 pares) |
| Villarrica | noche | 62 | 20 | hasta 7,0 °C (42 pares) | hasta 7,3 °C (62 pares) |

Nevados de Chillán no está en el archivo histórico de MIROVA: por eso la mayoría de sus tomas queda sin dato. El 18,4 °C de sus
noches viene sobre todo de dos noches (11 de diciembre de 2025 y 3 de mayo de 2026) en que fueron los controles los que se enfriaron, 11,5 y 8,5 °C bajo su
entorno, y no el cráter el que se calentó. Donde hay calma medida
suficiente, el cráter cambia más que el ruido de los controles, también de noche.

Con el volcán activo varía mucho más de una noche a la siguiente. En Villarrica, entre 2022 y 2024, la mediana fue 13,0 °C y el máximo 47,3
(26 pares de noches despejadas seguidas); en 2025 y 2026, 2,0 y 10,9 °C (27 pares). En Chillán con lava, 14 y 15 °C en 2 de los 3 pares de
octubre y noviembre. Un solo salto de ese tamaño no es una tendencia.

- **De noche el cráter resalta.** Sin sol, el terreno queda parejo: en los últimos 12 meses, en Chillán superó a los ocho controles en las 44
  noches despejadas y en Villarrica, en 39 de 42 (93 %). Desde 2022, en 178 de 181 y en 163 de 169. Que resalte no basta para afirmar que cambió.
- **De día mandan el sol y la nieve.** La serie larga de Láscar separa dos períodos calientes (noviembre de 2022 a enero de 2023 y
  marzo de 2025 a mayo de 2026) de dos años en que el cráter casi no resaltó. Con un solo año no se podría afirmar.
- **La máscara de nubes de USGS bota la lava.** En Chillán, las tomas de día del 17 de octubre al 18 de noviembre de 2026 (22 a 89 °C en el
  cráter) salen marcadas con nube o borde de nube y no cuentan. Los gráficos las muestran con círculo vacío.

## Comparación con el VRP (descriptiva, después del criterio)
Correlación de rangos entre la señal y el mayor VRP publicado en la misma fecha UTC (de día, también la noche siguiente) por VRP Chile, la
tabla de MIROVA o su archivo OSF v2.5, tal como están en `data/laboratorio_nhi/<área>/serie.json`. Sin fila publicada se cuenta como 0,
que no es haber medido 0; por eso va también sólo con tomas que tienen VRP. Guion: `s06_comparar.py`; todo en
`data/laboratorio_termico/comparacion.json`.

| Volcán | Momento | Todas las despejadas | Sólo con VRP publicado |
|---|---|---|---|
| Láscar | día | 0,71 (89) | 0,75 (84) |
| Nevados de Chillán | noche | 0,27 (181) | 0,56 (21) |
| Nevados de Chillán | día | -0,24 (53) | -0,52 (10) |
| Villarrica | noche | 0,82 (169) | 0,85 (106) |
| Villarrica | día | 0,65 (118) | 0,72 (87) |

## Límites
- **El criterio dice «el cambio mínimo creíble es el ruido» y esa lectura no se sostiene:** el ruido es el de los controles, y el cráter varía
  por su cuenta. No se edita el texto sellado; se corrige aquí.
- **Lo que el criterio no fijó y se decidió al programar:** cuál de los dos períodos manda (van ambos; se amplió a 2022 antes de ver
  resultados), sacar del ajuste del entorno lo que se aparta más de 3 desvíos, y exigir al menos 6 controles despejados.
- **Villarrica, controles:** no hay terreno sin calor a la altura del cráter (2829 m); están entre 2112 y 2278 m. A fines del verano
  (27 tomas de febrero y marzo) los controles 1, 2, 3, 4 y 8 tienen 84 a 100 % de nieve y el cráter, nada. Con los menos nevados (5, 6 y 7: 38, 23
  y 7 %) los resultados del criterio no cambian; el ruido de día sube de 9,4 a 10,3 °C y la señal mediana baja de 21,1 a 16,7 °C.
- **Chillán, noche:** el veredicto depende del período. En 12 meses, al remuestrear, pasa en cerca de 20 % de los casos; en la serie completa, en 76 %. Las
  noches con los controles muy fríos se dejan como están.
- Temperatura de brillo, píxel nativo de 100 m: un foco chico se ve más tibio de lo que es. No es potencia.
- Cuatro pasadas de día de 2022 no se pudieron leer (`dias_sin_leer`). Una noche sin bajar no es una noche sin calor.

## Noches sin bajar
No falta ninguna de las que USGS lista hasta el 27 de diciembre de 2026. Entre junio y noviembre de 2024 no hay tomas nocturnas de ninguno de los dos.

**Flujo para bajarlas: `.github/workflows/termico-noches.yml`** (`swir/termico_noches.py`), sólo a mano, una sesión de USGS y una carga a
la vez. No escribe en el repo: deja las series como archivo de la corrida y entran por PR. Las 340 de la tanda 2 tardaron
28 minutos. Se juzgan con el mismo `CRITERIO.md`.

## Datos y fuentes
- Día: Landsat C2 nivel 2, banda ST_TRAD, desde Planetary Computer, sin cuenta. Factor 0,001 y relleno -9999: USGS, «Landsat 8-9
  Collection 2 Level 2 Science Product Guide» (LSDS-1619 v6.0), Tabla 6-1, p. 12. Comprobado rehaciendo la radiancia con la
  temperatura de superficie, la emisividad y la atmósfera del mismo producto: 0,17 °C de diferencia (Láscar, 2026-01-02).
- K1 y K2: MTL de cada escena. Fórmula y bits de calidad: cita en `swir/lector_landsat.py`.
- Noche: nivel 1. Lo bajado por el flujo (USGS M2M), los recortes de S232 en Villarrica y el visor Chillan-Landsat-Termico en Chillán desde septiembre de 2026. USGS no produce temperatura de
  superficie de noche (misma guía).
- Relieve: Copernicus GLO-30.

Guiones en orden: `s01_relieve.py`, `s02_dia.py [segundos]` (se reanuda), `s03_serie.py`, `s06_comparar.py`, `s04_figuras.py`,
`s05_maqueta.py <salida.html>`. Lo bajado va a la carpeta de la variable `S244_TMP` (si falta, una temporal del sistema), con los datos
del visor de Chillán en `chillan_visor/datos.json`; `S232_RECORTES` apunta a los recortes nocturnos de Villarrica.
Estacionalidad de Chillán: `estacion/estacion.py <serie.json> <serie.json del NHI>`; la serie del NHI usada es la del commit c283c28d8 y la salida está en
`estacion/salida.txt`.
