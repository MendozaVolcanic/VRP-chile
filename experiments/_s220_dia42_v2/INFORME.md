# Informe S220: el día en los 42 volcanes preliminares, segunda prueba (tres semanas, los 42, vara centrada en la alerta)

Fecha: 2026-12-11. Preregistro: `experiments/_s220_dia42_v2/PREREGISTRO.md`, commit 12067b597 de la rama
`s220-dia42-v2` (13:41:26 UTC), anterior al despacho del reproceso (13:42:33 UTC) y a todo record o escena nueva. El
anexo 11 (re-juzgar las 17 alertas de S219, informativo) entró en el commit 296c9357e (13:49:13 UTC), con el reproceso
en curso y antes de que existiera ningún record. No se cambió ninguna regla después. Cada número sale de un script de
esta carpeta con su salida al lado (tabla del final).

**Estado: pregunta cerrada por ahora, aprobado por Nicolás el 2026-12-11.** El día en los 42 queda apagado; no se
siguen juntando semanas para esta regla.

En este informe FALSA tiene el sentido del preregistro (5.4): el SWIR de 20 a 30 m no vio calor de alta temperatura
en el disco con escena despejada. No prueba que no haya calor volcánico: una anomalía real de baja temperatura o muy
chica también sale FALSA.

## En una pantalla

1. **Recomendación (regla R3 del preregistro): no encender el día en los 42 por ahora, falta evidencia cercana.**
   En 66 volcán-semana el día agregó **81 alertas diurnas** (45 de 1 MW o más). Sólo **4 caen a 5 km o menos del
   centro del volcán**: 3 FALSAS y 1 SIN DATO, ninguna confirmada; 3 juzgadas, menos de las 5 que pide la regla. La
   recomendación es **robusta**: contando como FALSAS las SIN DATO por nube o borde, la regla no cambia.
2. **Las otras 77 son lejanas** (más de 5 km del centro). De las 31 juzgables, **ninguna tiene calor SWIR atribuible
   a un volcán**: 30 FALSAS (sin calor visible en SWIR) y 1 con calor SWIR que no está en ningún volcán del catálogo
   (Taapaca, 22 km del centro, 7 píxeles calientes en Sentinel-2). Proporción de lejanas con calor volcánico visible
   0 de 31 (intervalo de Wilson al 90 %: 0 a 0,08). Encender el día completo (brazo B) llevaría al tablero, como VRP
   de cada volcán, alertas lejanas que el SWIR no respalda.
3. **El brazo C (día con corte de 5 km) casi no tiene de qué alimentarse**: 4 alertas cercanas en 66 volcán-semana,
   unas 2,5 por semana en los 42, y ninguna confirmada.
4. **El instrumento está sano.** Chillán (control): 53 de 53 pasadas diurnas publicadas con par, 51 de 51 con el
   mismo estado, mediana de razón 1,0000. La noche no cambia: 1.798 de 1.798 pasadas iguales a `data/sombra_34` y
   1.791 de 1.791 a `data/historia_34`. C-vía 100 % en los 55 trozos y los tres sensores.
5. **La vara ve el calor fuerte cuando existe:** 27 de 27 alertas diurnas juzgables de Chillán confirmadas (4 SIN
   DATO, sin escena). Pero esas alertas van de 2,05 a 76,08 MW, ninguna bajo 2 MW, y las 4 cercanas de los 42 van de
   0,23 a 1,04 MW (`t7_rango_vrp.out`): **la sensibilidad de la vara no está medida para alertas débiles**, que son
   justo las cercanas. Landsat funcionó (credenciales USGS de Actions) y pasó 4 SIN DATO a FALSA.
6. **Costo real:** 1.348 minutos de runner y 232 minutos de pared el reproceso (55 trozos, `max-parallel` 6); 30
   minutos de runner la vara SWIR.

## 1. Por qué

Los 42 preliminares corren sólo de noche y MIROVA no monitorea ninguno, así que no hay vara MIROVA para su día. De
día el infrarrojo medio suma luz solar reflejada y suelo calentado por el sol: abrir el día puede traer calor
volcánico real o sólo alertas espurias. S219 (PR #1299) juzgó una semana en 12 volcanes y quedó en R4 (0
CONFIRMADAS, 2 FALSAS, 15 SIN DATO), con dos faltas: pocas alertas cercanas al edificio y alertas lejanas fuera de la
caja SWIR. Esta prueba corrige esas faltas (preregistro, sección 1).

## 2. Qué se corrió

- **Volcanes y semanas** (preregistro 2 y 3): los 12 activos de S219 en W1 (2026-11-19 a 11-25), W2 (2026-06-18 a
  06-24, solsticio) y W3 (2026-03-17 a 03-23, equinoccio); los otros 30 de los 42 en W1; Chillán en la semana de
  control (2026-11-26 a 12-02). 66 volcán-semana que deciden más el control.
- **Brazo B**: perfil `_s172_retro_s220dia42` (rama `s220-dia42-v2-corrida`, NO se mergea), copia de
  `sombra_34.yaml` con el día de MODIS y VIIRS abierto. De los 159 atributos resueltos de `pipeline.profile`, difieren
  sólo `PROFILE_NAME`, `DATA_SUBDIR`, `ENABLE_DAYTIME_MODIS` y `ENABLE_DAYTIME_VIIRS` (`comparar_perfiles.out`).
- **Corrida**: `reproc-historia-via.yml`, run 48794698728, un despacho con los 42 y Chillán (55 trozos, todos verdes),
  sin push, sólo `EARTHDATA_TOKEN`. Nada escrito en `data/` de producción ni de la sombra.
- **Vara**: `swir-diario.yml` de la rama de corrida (reemplazado allí por la vara; sin cron, sin push, grupo de
  concurrencia propio): runs 48821683508 (parte 1: los 12, Chillán y las 17 de S219) y 48838362912 (parte 2: los
  otros 30), ambos verdes. Sentinel-2 sin credencial; Landsat con `USGS_USERNAME` y `USGS_M2M_TOKEN`. 129 puntos, 0
  búsquedas fallidas en los dos sensores. Una corrida previa de validación (48795963566, 6 puntos de S219) comprobó
  Landsat antes de usarlo.

## 3. Controles

### 3.1 Chillán (6.1): PASA

| Criterio | Valor | Umbral |
|---|---|---|
| Records diurnos publicados con par en B | 53 de 53 | 95 % |
| Mismo estado de alerta (sin los 2 de saturación S218) | 51 de 51 | 95 % |
| Mediana razón B/publicado, 26 pares con alerta en los dos | 1,0000 | 0,99 a 1,01 |

Los 2 excluidos son los mismos de S219 (corrección de I04 saturadas, declarada antes).

### 3.2 La noche no cambia (6.2, informativo)

W1 contra `data/sombra_34`: 1.798 pares, todos con el mismo estado y el mismo `vrp_mw`. W2 y W3 de los 12 contra
`data/historia_34`: 1.791 pares, todos iguales. Los 10 volcanes de S212 no tienen sombra antes del 2026-11-29: sin
control de noche en W1 (declarado antes).

### 3.3 C-vía (6.3)

55 de 55 trozos con 100 % de pasadas por la vía en MODIS, VIIRS 375 y VIIRS 750 (`c_via.out`).

### 3.4 Sensibilidad de la vara (6.4)

31 alertas diurnas publicadas de Chillán del 2026-11-19 al 2026-12-02: 27 CONFIRMADAS, 0 FALSAS, 4 SIN DATO (las 4
del 2026-12-01, sin escena ese día ni el siguiente). Sensibilidad 27 de 27; J_ch = 27. Las 27 juzgadas van de 2,05 a
76,08 MW (mediana 14,39), ninguna bajo 2 MW: la vara está probada con calor fuerte, no con alertas de 1 MW o menos
como las cercanas de los 42 (`t7_rango_vrp.out`). Las 33 FALSAS de los 42 tienen mediana 0,88 MW y 28 están bajo
2 MW.

## 4. Resultado contra la vara (`t3_juzgar.out`)

### 4.1 Por estrato (conjunto que decide; no hubo alertas diurnas de Terra)

| Estrato | Alertas | CONFIRMADA o CONF_VOLC | CONF_OTRA | FALSA | SIN DATO (sin escena / nube o borde) |
|---|---|---|---|---|---|
| CERCANA (5 km o menos) | 4 | 0 | | 3 | 1 (1 / 0) |
| LEJANA (más de 5 km) | 77 | 0 | 1 | 30 | 46 (13 / 33) |
| **Total** | **81** | **0** | **1** | **33** | **47 (14 / 33)** |

Las 4 cercanas: Guallatiri 2026-11-23 (0,64 km, 1,03 MW, sin escena), San José 2026-03-17 (2,66 km, 1,04 MW, FALSA,
Sentinel-2 despejado), Laguna del Maule 2026-06-19 (4,00 km, 0,23 MW, FALSA por Landsat del día siguiente) y Socompa
2026-11-22 (2,39 km, 0,55 MW, FALSA, Sentinel-2 despejado).

Por semana: W1 44 alertas (2 cercanas), W2 19 (1), W3 18 (1). Por sensor: VIIRS 375 m 75 (NOAA-20 28, NOAA-21 37,
Suomi NPP 10), VIIRS 750 m 4, MODIS Aqua 2. Subconjunto de 1 MW o más: 45, ninguna confirmada (14 FALSAS, 1
CONF_OTRA, 30 SIN DATO). Por volcán, la mayor carga es Irruputuncu (16 lejanas: 7 FALSAS, 9 SIN DATO).

### 4.2 Reglas (sección 7)

Control 6.1 pasa (R0 no aplica); J_ch 27 y sensibilidad 1,0 (R1 no); hay alertas (R2 no); **Jn = 3, menor que 5:
decide R3, no encender por ahora por falta de evidencia cercana**. Fragilidad: con las 33 SIN DATO por nube o borde
contadas como FALSAS, Jn sigue en 3 y la regla sigue en R3: **recomendación robusta**.

Informativo (no decide): pn = 0 de 3 (Wilson 90 %: 0 a 0,47); pf = 0 de 31 (0 a 0,08).

### 4.3 Carga que traería el día (`t4_costo.out`, informativo)

Con la tasa medida (0,061 alertas cercanas y 1,167 lejanas por volcán-semana), en los 42 serían unas 2,5 cercanas y
49 lejanas por semana; de esas lejanas, unas 20 por semana sin calor visible en SWIR o con calor fuera de todo
volcán (FALSA o CONF_OTRA). La tasa mezcla
los 12 activos (tres semanas cada uno) con los 30 restantes (una), así que es aproximada.

### 4.4 Aporte de Landsat (`t6_aporte_landsat.out`)

Sólo Sentinel-2 da 51 SIN DATO y 29 FALSAS; con Landsat, 47 y 33: Landsat pasó 4 SIN DATO a FALSA (una de ellas, la
cercana de Laguna del Maule). No cambió ninguna etiqueta de Chillán ni de S219, ni la regla
(`t3_juzgar_solo_s2.out`).

### 4.5 Anexo 11: las 17 alertas de S219 con la vara nueva (informativo)

Con la caja centrada en la alerta y Landsat: 8 FALSAS y 9 SIN DATO (con la vara de S219: 2 FALSAS y 15 SIN DATO);
siguen sin ninguna confirmada. Las 2 cercanas quedan igual (San Pedro 5,03 km FALSA; San Pedro 1,65 km SIN DATO, sin
escena).

## 5. Desviaciones y hallazgos no previstos (declarados)

- **Suomi NPP**: el preregistro aparta sólo a Terra. Suomi NPP aparece en W2 y W3, pero ya no está en
  `data/sombra_34` (0 records del 2026-11-03 al 12-11) y en la historia de los 12 cae de unos mil records al mes a 35
  en noviembre de 2026 (`snpp.out`): tampoco existirá si se enciende el día. Sus 10 alertas son todas lejanas (4 FALSAS, 6 SIN DATO);
  apartarlas no cambia la regla (Jn sigue en 3).
- **Dos despachos SWIR** en vez de uno, para adelantar la vara mientras corrían los 30: mismo código, ids estables
  por volcán, sensor y minuto (commit 848496fea, sin efecto en las reglas); los puntos de la parte 1 coinciden con los
  del juicio final (`puntos_partes.out`).
- **Pared**: 232 minutos el reproceso (preregistro: unos 200 si no había cola), bajo el tope de 6 horas.
- **Anexo 11** agregado con el reproceso en curso y antes de cualquier record (ver encabezado).
- **Hora del preregistro**: su texto dice «hora del servidor GitHub cerca de las 13:50 UTC»; el servidor registra la
  creación de la rama con el preregistro a las 13:41:28 UTC (verificador de #1306). La hora escrita estaba mal por
  unos 9 minutos; el orden (preregistro antes del despacho de las 13:42:33) no cambia. El texto del preregistro no se
  corrigió porque es anterior a los resultados.
- **Ruta local quitada del preregistro**: la sección 10 nombraba una carpeta del computador; después de los
  resultados se reemplazó por una descripción en texto, con una línea final que lo declara. Ninguna regla cambió.
- **La más fuerte de las 81**: 578,36 MW a 17 km de Lautaro (2026-11-25), SIN DATO por nube; no se sabe qué es.

## 6. Qué haría falta para decidir distinto

Con la vara fijada, R3 sólo cambia con 5 o más cercanas juzgadas. A la tasa medida (4 cercanas en 66 volcán-semana,
3 juzgables) juntar 5 pide otra campaña de un tamaño parecido a ésta, y aun así el día aportaría unas 2,5 alertas
cercanas por semana en los 42. Lo medido apunta a que el día agrega sobre todo alertas lejanas sin calor SWIR que
las respalde. Además, para juzgar las cercanas (todas de 1 MW o menos) haría falta medir antes la sensibilidad de la
vara con alertas débiles de calor conocido. La pregunta quedó cerrada por ahora (aprobado por Nicolás el
2026-12-11). Se propone reabrirla si alguno de los 42 entra en una fase con una fuente caliente que el SWIR pueda
confirmar (domo, lava, fumarola de alta temperatura): entonces el día tendría calor cercano que juzgar.

## 7. Lo SIN DATO

- OVDAS (declarado antes).
- Qué son las 30 FALSAS lejanas y el calor de Taapaca a 22 km (incendio, faena, otra fuente): no se miró en imagen.
- Noche de los 10 de S212 en W1 (sin sombra publicada antes del 2026-11-29).
- Costo del día en la corrida diaria de los 42: sólo la carga de alertas, no los minutos.

## 8. Scripts y salidas (cwd: la carpeta de trabajo de S220 con las entradas de abajo; `python -I`)

| Script | Qué hace | Salida |
|---|---|---|
| `t2_leer_corrida.py <worktree> art ref juicio_s219.json` | brazo B, controles 6.1 y 6.2, alertas, estratos, puntos | `t2_leer_corrida.out`, `alertas_diurnas.json`, `puntos.json` |
| `t5_swir_puntos.py <raiz> puntos salida --sensor s2\|landsat` (en Actions) | escenas en torno a cada alerta, piso A, máscaras | artefactos de los runs 48821683508 y 48838362912 |
| `t3_juzgar.py <worktree>` | vara, sensibilidad, reglas R0 a R6, fragilidad, anexo 11 | `t3_juzgar.out`, `juicio.json` |
| `t4_costo.py <runs>` | minutos de runner y pared, carga extrapolada | `t4_costo.out` |
| `t6_aporte_landsat.py` | etiquetas con y sin Landsat | `t6_aporte_landsat.out`, `t3_juzgar_solo_s2.out` |
| `t7_rango_vrp.py` | rango de VRP de Chillán (sensibilidad) y de los 42 | `t7_rango_vrp.out` |
| `test_vara_s220.py` | prueba sintética de la vara y de R0, R1, R3, R4, R5, R6 y la fragilidad (10 de 10 mutaciones muertas; la primera es la lógica de S219, las 5 últimas las que sobrevivían al verificador) | `mutaciones.out` |

Entradas: artefactos del run 48794698728; `ref/` con los JSON publicados de `origin/main` 38e93ce50
(`ORIGEN_MAIN_SHA.txt`); C-vía en `c_via.out`; perfiles en `comparar_perfiles.out`; Suomi NPP en `snpp.out`.
