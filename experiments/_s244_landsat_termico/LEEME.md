# Serie térmica de Landsat 8/9 en Láscar, Nevados de Chillán y Villarrica (S244, 2026-12-27)

Laboratorio. No toca la detección ni la vista operacional y no está publicado. Criterio escrito antes de medir los cráteres:
`CRITERIO.md` (huella en `CRITERIO.sha256`). Medida y veredicto: `swir/termico_landsat.py`. Series: `data/laboratorio_termico/<área>/serie.json`.

## Qué salió

«Pasa» quiere decir que el cráter se separa del terreno según el criterio. **No dice desde cuántos grados creerle a un cambio:** eso
lo limita la variación propia del cráter, que es mayor que el ruido de los controles.

| Volcán | Momento | Últimos 12 meses | Desde septiembre de 2022 | Ruido de los controles | Cambio del cráter en calma |
|---|---|---|---|---|---|
| Láscar | día | **no pasa** (16 despejadas de 42) | **pasa** (89 de 185) | 4,2 °C | hasta 6,4 °C (12 pares) |
| Láscar | noche | sin tomas | sin tomas | | |
| Nevados de Chillán | día | **no pasa** (10 de 42) | **no pasa** (53 de 186), los controles se mueven con el cráter (0,84) | 7,3 °C | hasta 4,6 °C (20 pares) |
| Nevados de Chillán | noche | **pasa** (12 de 25, sólo septiembre a diciembre de 2026) | las mismas noches | 1,4 °C | hasta 1,8 °C (3 pares, muy pocos) |
| Villarrica | día | **no pasa** (31 de 84) | **pasa** (118 de 368) | 9,4 °C | hasta 13,0 °C (36 pares) |
| Villarrica | noche | **no se puede decir** (10 de 28) | **pasa** (93 de 157) | 2,7 °C | hasta 4,4 °C (13 pares) |

El cambio en calma es la diferencia entre dos tomas despejadas separadas por 9 días o menos, sin VRP de 1 MW o más a 3 días de
ninguna de las dos; se da el valor que no supera el 95 % de los pares. Con el volcán activo el cráter varía mucho más de una noche a
la siguiente: en Villarrica, mediana 9,5 °C y hasta 47 (27 pares); en Chillán con lava, 14 y 15 °C en 2 de los 3 pares de octubre y
noviembre. Un solo salto de ese tamaño no es una tendencia.

- **De noche el cráter resalta.** Sin sol, el terreno queda parejo. En Chillán estaba 12 a 14 °C sobre los controles en septiembre de
  2026, 20 °C el 10 de octubre y 90 °C el 18 de octubre, con la lava.
- **De día mandan el sol y la nieve.** La serie larga de Láscar separa dos períodos calientes (noviembre de 2022 a enero de 2023 y
  marzo de 2025 a mayo de 2026) de dos años en calma. Con un solo año no se podría afirmar.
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
| Nevados de Chillán | noche | 0,62 (12) | -0,21 (8): separa con lava de sin lava, no ordena la intensidad |
| Nevados de Chillán | día | -0,24 (53) | -0,52 (10) |
| Villarrica | noche | 0,89 (93) | 0,83 (68) |
| Villarrica | día | 0,65 (118) | 0,72 (87) |

## Límites
- **El criterio dice «el cambio mínimo creíble es el ruido» y esa lectura no se sostiene:** el ruido es el de los controles, y el cráter varía
  más. No se edita el texto sellado; se corrige aquí.
- **Lo que el criterio no fijó y se decidió al programar:** cuál de los dos períodos manda (van ambos; se amplió a 2022 antes de ver
  resultados), sacar del ajuste del entorno lo que se aparta más de 3 desvíos, y exigir al menos 6 controles despejados.
- **Villarrica, noche, 12 meses:** el criterio da «pasa», pero no se afirma. Las 10 tomas se eligieron en S232 por estar frías, son justo el
  mínimo, y sin una de ellas (dejando de lado ese mínimo) sólo se mantiene en 6 de 10 casos; al remuestrear, en 55 %. Queda en
  «no se puede decir» hasta bajar las que faltan (`reservas` en la serie).
- **Villarrica, muestra:** también las noches anteriores se eligieron por tener calor o por estar frías; faltan las intermedias.
- **Villarrica, controles:** no hay terreno sin calor a la altura del cráter (2829 m); están entre 2112 y 2278 m. A fines del verano
  (27 tomas de febrero y marzo) los controles 1, 2, 3, 4 y 8 tienen 84 a 100 % de nieve y el cráter, nada. Con los menos nevados (5, 6 y 7: 38, 23
  y 7 %) los resultados del criterio no cambian; el ruido de día sube de 9,4 a 10,3 °C y la señal mediana baja de 21,1 a 16,7 °C.
- **Chillán, noche:** 12 noches de cuatro meses y un solo episodio de lava. Al remuestrear, pasa en 78 %.
- Temperatura de brillo, píxel nativo de 100 m: un foco chico se ve más tibio de lo que es. No es potencia.
- Cuatro pasadas de día de 2022 no se pudieron leer (`dias_sin_leer`). Una noche sin bajar no es una noche sin calor.

## Noches sin bajar
Nevados de Chillán 291 (61 de los últimos 12 meses, enero a agosto de 2026) y Villarrica 159 (57 de los últimos 12 meses, repartidas en
el año). En Chillán darían la línea base previa a la lava. En Villarrica pueden cambiar el juicio de 12 meses.

**Flujo para bajarlas: `.github/workflows/termico-noches.yml`** (`swir/termico_noches.py`), sólo a mano, una sesión de USGS y una carga a
la vez. No escribe en el repo: deja las series como archivo de la corrida y entran por PR. Tandas: desde 2025-12-28 (118 noches),
2025-01-01 a 2025-12-27 (137) y 2022-09-01 a 2024-12-31 (195), cada una con `previa` igual al número de la corrida anterior. A
unos 15 segundos por toma, cada tanda cabe en su tope de 60 minutos. En Villarrica entran todas las que faltan, para corregir la
selección no pareja. Se juzgan con el mismo `CRITERIO.md`; si el veredicto de Villarrica cambia, se dice.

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
