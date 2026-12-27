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
| Nevados de Chillán | noche | **no pasa** (44 de 86), los controles se mueven con el cráter (0,59) | las mismas noches | 2,7 °C |
| Villarrica | día | **no pasa** (31 de 84) | **pasa** (118 de 368) | 9,4 °C |
| Villarrica | noche | **pasa** (42 de 85), ruido 2,5 °C | **pasa** (125 de 214) | 2,7 °C |

**Qué cambió con las 118 noches que faltaban del último año** (tanda 1, corrida de Actions 52154966634, 118 de 118 leídas):
- **Nevados de Chillán pasó de «pasa» a «no pasa».** Con sólo 12 noches parecía firme; aquí se había escrito que las que faltaban no
  cambiarían el veredicto, y no fue así. De enero a septiembre de 2026 el cráter subió de unos 5 a unos 15 °C sobre su entorno, y los
  controles tendieron a subir y bajar con él, aunque mucho menos (casi todas las noches entre 0 y 3,5 °C). Esa subida lenta no se
  puede atribuir al volcán con esta serie.
- **Villarrica pasó de «no se puede decir» a «pasa»**, con todas las noches del año y no sólo las elegidas por frías. El resultado se
  mantiene al quitar cualquier noche y en 996 de 1000 remuestreos (semilla 0; `comparacion.json` lo redondea a 1,0).

**La lava de Chillán se ve igual:** el 18 de octubre el cráter estaba 90 °C sobre los controles, que esa noche estaban a 1,5 °C de su entorno. Es una
lectura posterior y no cambia el veredicto: el criterio mira si suben y bajan juntos, no cuánto.

### Cuánto cambia el cráter por su cuenta
Diferencia entre dos tomas despejadas separadas por 9 días o menos; se da el valor que no supera el 95 % de los pares. **Calma medida:** hay VRP
publicado a 3 días o menos y todo es menor que 1 MW. **Sin dato:** no hay ninguna fila de VRP a 3 días o menos, y no se sabe si había calma.

| Volcán | Momento | Tomas en calma medida | Tomas sin dato | Cambio, sólo calma medida | Cambio, calma medida y sin dato |
|---|---|---|---|---|---|
| Láscar | día | 38 | 0 | hasta 6,4 °C (12 pares) | igual |
| Nevados de Chillán | día | 4 | 39 | sin pares: **no medido** | hasta 4,6 °C (20 pares) |
| Nevados de Chillán | noche | 17 | 7 | hasta 8,2 °C (10 pares) | hasta 7,4 °C (15 pares) |
| Villarrica | día | 45 | 18 | hasta 11,7 °C (28 pares) | hasta 13,0 °C (36 pares) |
| Villarrica | noche | 32 | 18 | hasta 9,0 °C (21 pares) | hasta 7,8 °C (35 pares) |

Nevados de Chillán no está en el archivo histórico de MIROVA: por eso casi todas sus tomas de día quedan sin dato. Donde hay calma medida
suficiente, el cráter cambia más que el ruido de los controles, también de noche.

Con el volcán activo varía mucho más de una noche a la siguiente. En Villarrica, entre 2022 y 2024, la mediana fue 13,0 °C y el máximo 47,3
(22 pares de noches despejadas seguidas); en 2025 y 2026, 2,6 y 10,9 °C (16 pares). En Chillán con lava, 14 y 15 °C en 2 de los 3 pares de
octubre y noviembre. Un solo salto de ese tamaño no es una tendencia.

- **De noche el cráter resalta.** Sin sol, el terreno queda parejo: en los últimos 12 meses, en Chillán superó a los ocho controles en las 44
  noches despejadas y en Villarrica, en 39 de 42 (93 %; desde 2022, en 119 de 125). Que resalte no basta para afirmar que cambió.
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
| Nevados de Chillán | noche | 0,47 (44) | 0,68 (18) |
| Nevados de Chillán | día | -0,24 (53) | -0,52 (10) |
| Villarrica | noche | 0,88 (125) | 0,87 (84) |
| Villarrica | día | 0,65 (118) | 0,72 (87) |

## Límites
- **El criterio dice «el cambio mínimo creíble es el ruido» y esa lectura no se sostiene:** el ruido es el de los controles, y el cráter varía
  por su cuenta. No se edita el texto sellado; se corrige aquí.
- **Lo que el criterio no fijó y se decidió al programar:** cuál de los dos períodos manda (van ambos; se amplió a 2022 antes de ver
  resultados), sacar del ajuste del entorno lo que se aparta más de 3 desvíos, y exigir al menos 6 controles despejados.
- **Villarrica, muestra:** el último año está completo. Las noches de 2022 a 2025 se eligieron en S232 por tener calor o por estar frías y
  faltan las intermedias.
- **Villarrica, controles:** no hay terreno sin calor a la altura del cráter (2829 m); están entre 2112 y 2278 m. A fines del verano
  (27 tomas de febrero y marzo) los controles 1, 2, 3, 4 y 8 tienen 84 a 100 % de nieve y el cráter, nada. Con los menos nevados (5, 6 y 7: 38, 23
  y 7 %) los resultados del criterio no cambian; el ruido de día sube de 9,4 a 10,3 °C y la señal mediana baja de 21,1 a 16,7 °C.
- **Chillán, noche:** sólo hay noches de 2026 y un solo episodio de lava. Al remuestrear, el criterio pasa en cerca de 20 % de los casos. Una noche (3 de mayo) tiene los
  controles 8,5 °C bajo su entorno y se deja como está.
- Temperatura de brillo, píxel nativo de 100 m: un foco chico se ve más tibio de lo que es. No es potencia.
- Cuatro pasadas de día de 2022 no se pudieron leer (`dias_sin_leer`). Una noche sin bajar no es una noche sin calor.

## Noches sin bajar
Del último año no falta ninguna. De antes faltan 332: Nevados de Chillán 230 y Villarrica 102. En Chillán dirían si la subida de enero a septiembre se
repite cada año, que es lo que falta para saber si es de la estación o del volcán. En Villarrica emparejan la muestra de 2022 a 2025.

**Flujo para bajarlas: `.github/workflows/termico-noches.yml`** (`swir/termico_noches.py`), sólo a mano, una sesión de USGS y una carga a
la vez. No escribe en el repo: deja las series como archivo de la corrida y entran por PR. La tanda 1 tardó unos 5 segundos por noche: las 332
caben en una sola corrida (2022-09-01 a 2025-12-27, `previa` vacío si estas series ya están en main). Se juzgan con el mismo `CRITERIO.md`.

## Datos y fuentes
- Día: Landsat C2 nivel 2, banda ST_TRAD, desde Planetary Computer, sin cuenta. Factor 0,001 y relleno -9999: USGS, «Landsat 8-9
  Collection 2 Level 2 Science Product Guide» (LSDS-1619 v6.0), Tabla 6-1, p. 12. Comprobado rehaciendo la radiancia con la
  temperatura de superficie, la emisividad y la atmósfera del mismo producto: 0,17 °C de diferencia (Láscar, 2026-01-02).
- K1 y K2: MTL de cada escena. Fórmula y bits de calidad: cita en `swir/lector_landsat.py`.
- Noche: nivel 1. Villarrica, recortes de S232 (USGS M2M). Chillán, visor Chillan-Landsat-Termico. USGS no produce temperatura de
  superficie de noche (misma guía).
- Relieve: Copernicus GLO-30.

Guiones en orden: `s01_relieve.py`, `s02_dia.py [segundos]` (se reanuda), `s03_serie.py`, `s06_comparar.py`, `s04_figuras.py`,
`s05_maqueta.py <salida.html>`. Lo bajado va a la carpeta de la variable `S244_TMP` (si falta, una temporal del sistema), con los datos
del visor de Chillán en `chillan_visor/datos.json`; `S232_RECORTES` apunta a los recortes nocturnos de Villarrica.
