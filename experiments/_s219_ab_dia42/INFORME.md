# Informe S219: A/B del día en 12 de los 42 volcanes preliminares (2026-11-26 a 2026-12-02)

Fecha: 2026-12-11. Preregistro: `D:\vrp-trabajo\temporales\s219\ab_dia42\PREREGISTRO.md`, commit 064859c68 de la rama
`s219-ab-dia42` (05:33:27 UTC), anterior a los dos despachos (05:34:11 y 05:34:21 UTC) y al barrido SWIR. No se
cambió después de ver resultados. Cada número sale de un script de esta carpeta con su salida al lado (tabla del
final).

## En una pantalla

1. **Recomendación (regla R4 del preregistro): no encender el día en los 42 por ahora.** En la semana, el día agregó
   **17 alertas diurnas** en 7 de los 12 volcanes (4 de 1 MW o más). Contra Sentinel-2: **0 confirmadas, 2 falsas,
   15 SIN DATO**. Con más de la mitad SIN DATO y ninguna confirmada no hay evidencia de que el día sume calor real.
2. **14 de las 17 alertas diurnas están a más de 7 km del centro del volcán** (casi todas entre 18 y 30 km), fuera de
   la caja SWIR y lejos del edificio. Las 3 cercanas (a 1,7; 3,9 y 5,0 km) dan 2 FALSAS (San Pedro 11-27 18:18,
   0,79 MW; Callaqui 11-27 18:18, 0,90 MW, ambas con escena despejada y 0 píxeles calientes) y 1 SIN DATO (San Pedro
   11-30 19:06, 3,42 MW, sin pasada de Sentinel-2 esos dos días).
3. **El instrumento está sano.** Chillán (control): el brazo B reproduce el día publicado (53 de 53 pasadas pareadas,
   51 de 51 con el mismo estado, mediana de razón 1,0000; las 2 que difieren son las del reproceso de saturación de
   S218, declaradas antes). La noche de los 12 no cambia: 632 de 632 pasadas iguales a `data/sombra_34`. C-vía 100 %
   en los 13 trozos.
4. **La vara SWIR ve el calor cuando existe:** de las 28 alertas diurnas publicadas de Chillán, 24 confirmadas, 0
   falsas, 4 SIN DATO (sensibilidad 24 de 24).
5. **Costo real:** 209,5 minutos de runner para 12 volcanes y una semana (17,5 por volcán), 43 min de pared.

## 1. Por qué

Producción procesa el día de VIIRS y MODIS en los 11 Tier A y lo mide contra MIROVA. Los 42 preliminares corren sólo
de noche y MIROVA no monitorea ninguno (S218), así que no hay vara MIROVA. De día el infrarrojo medio suma luz solar
reflejada y suelo calentado por el sol: abrir el día puede traer calor volcánico real o sólo alertas espurias. El A/B
lo juzga con otra fuente, el SWIR de Sentinel-2 (20 m), que ve fuentes de cientos de grados.

## 2. Qué se corrió

- Volcanes (criterio de la sección 2 del preregistro, fijado antes): Guallatiri, Irruputuncu, Ollague, SanPedro,
  SanJose, LagunaDelMaule, NevadoDeLongavi, Callaqui, CarranLosVenados, MacaCay (los 10 con records nocturnos de
  1 MW o más en 30 días según S218), Osorno y Hudson (negativos), y NevadosDeChillan de control.
- Brazo B: perfil `_s172_retro_s219dia42` (rama `s219-ab-dia42-corrida`, 99cea3023, NO se mergea): copia de
  `sombra_34.yaml` con `enable_daytime_modis` y `enable_daytime_viirs` en true. Las constantes resueltas difieren de
  `sombra_34` sólo en nombre, carpeta y esos dos flags (comparación de los 160 atributos de `pipeline.profile`).
- Corridas: `reproc-historia-via.yml`, runs 48721652728 (12 volcanes) y 48721672937 (Chillán), ambas verdes; sin
  push, sólo `EARTHDATA_TOKEN`. Nada escrito en `data/` de producción ni de la sombra.
- Brazo A: los records nocturnos de la misma corrida, controlados contra lo publicado (sección 3.2).
- SWIR: Sentinel-2 L1C del 2026-11-26 al 2026-12-03 con el lector y el piso A del repo sin cambios, caja de 10 km de
  semilado: 43 escenas en los 13 volcanes, 0 fallas de lectura (`t1_swir_s2.out`).

## 3. Controles

### 3.1 Chillán (preregistro 6.1): PASA

| Criterio | Valor | Umbral |
|---|---|---|
| Records diurnos publicados con par en B | 53 de 53 | 95 % |
| Mismo estado de alerta (sin los 2 de saturación S218) | 51 de 51 | 95 % |
| Mediana razón B/publicado, 26 pares con alerta en los dos | 1,0000 | 0,99 a 1,01 |

Los 2 pares excluidos, declarados antes: 2026-11-26 19:30 VIIRS NOAA-20 (publicado 21,54 MW, B 15,16) y 2026-11-29
19:18 VIIRS NOAA-21 (publicado 11,58, B 0). Es la corrección de I04 saturadas de S218, que la sombra no lleva.

### 3.2 La noche no cambia (6.2)

632 pasadas nocturnas publicadas en `data/sombra_34` de los 12, 632 en B, 632 pares, 632 con el mismo estado y el mismo
`vrp_mw`.

### 3.3 C-vía (6.3)

Los 13 trozos con 100 % de pasadas por la vía en MODIS, VIIRS 375 y VIIRS 750.

## 4. Resultado contra la vara

### 4.1 Las 17 alertas diurnas de los 12 (`t3_juzgar.out`, `t4_distancias_costo.out`)

| Volcán | Alertas diurnas | CONFIRMADA | FALSA | SIN DATO |
|---|---|---|---|---|
| Guallatiri | 2 | 0 | 0 | 2 |
| Irruputuncu | 4 | 0 | 0 | 4 |
| Ollague | 1 | 0 | 0 | 1 |
| SanPedro | 3 | 0 | 1 | 2 |
| SanJose | 1 | 0 | 0 | 1 |
| Callaqui | 5 | 0 | 1 | 4 |
| Osorno | 1 | 0 | 0 | 1 |
| LagunaDelMaule, NevadoDeLongavi, CarranLosVenados, MacaCay, Hudson | 0 | 0 | 0 | 0 |
| **Total** | **17** | **0** | **2** | **15** |

Todas son VIIRS (375 m las 17); ninguna MODIS. VRP de 0,03 a 3,42 MW; las 4 de 1 MW o más quedan SIN DATO.

Por qué 15 SIN DATO: 8 no tienen pasada de Sentinel-2 el día de la alerta ni el siguiente; 7 tienen escena pero la
alerta cae a más de 7 km del centro, con el disco de 3 km fuera de la caja de 10 km (por eso la escena no las cubre).
En total 14 de las 17 están a más de 7 km del centro del volcán: entre 7,8 y 30,3 km. Qué calor es ese (otro centro
volcánico, salar, incendio, suelo al sol) es SIN DATO: no se miró en imagen.

### 4.2 Sensibilidad de la vara en Chillán (5.2)

28 alertas diurnas publicadas de Chillán en la semana: 24 CONFIRMADAS (escenas del 11-27, 11-28, 11-30 y 12-03 con 10,
21, 4 y 22 píxeles calientes en el cráter), 0 FALSAS, 4 SIN DATO (12-01, sin pasada de Sentinel-2 ese día ni el
siguiente). Sensibilidad 24 de 24: la vara no es insensible y R1b no aplica.

### 4.3 OVDAS (5.1)

SIN DATO. No encontré en línea los RAV de noviembre ni diciembre de 2026 de las regiones de los 12 (la búsqueda sólo
devolvió RAV de 2025 y notas de prensa sobre Chillán; la carpeta de reportes del sitio RNVV no es listable). Ninguna
etiqueta sale de OVDAS.

### 4.4 Reglas del preregistro (sección 7)

C = 0, F = 2, S = 15 (N = 17); control 6.1 pasa; sensibilidad 1,0. R0, R1 y R1b no aplican; R2 no (F menor que 3); R3
no (C = 0 y S mayor que la mitad). **Decide R4: no encender por ahora, por falta de evidencia.**

## 5. Desviación declarada del preregistro

El preregistro dice que una alerta a más de 9 km del centro tiene «el disco fuera de la caja»; con caja de 10 km de
semilado y disco de 3 km, el disco empieza a salirse a 7 km. La regla que aplica el script es la otra que fija el
preregistro (95 % del disco completo con dato válido para que una escena esté limpia). Las dos alertas entre 7 y 9 km
(Ollague 7,83 km y Callaqui 9,04 km) no tienen escena de Sentinel-2 en su fecha: quedan SIN DATO con cualquiera de
las dos lecturas. La desviación no cambia ninguna etiqueta.

## 6. Costo (`t4_distancias_costo.out`)

| Corrida | Jobs | Minutos de runner | Pared |
|---|---|---|---|
| 12 volcanes, 7 días (noche y día) | 13 | 209,5 | 42,9 min |
| Chillán, 7 días | 2 | 23,2 | 23,3 min |
| Total | 15 | 232,8 | |

Es un reproceso de la semana entera, noche incluida; no mide cuánto sumaría el día a la corrida diaria de la sombra
(S218 lo estimó en +9 a +52 minutos por corrida). Lo medido aquí: unos 17,5 minutos de runner por volcán y semana con
día y noche.

## 7. Qué haría falta para decidir distinto

Con la vara fijada, el día en los 42 sólo se podría recomendar con alertas cercanas al edificio confirmadas en SWIR.
En esta semana hubo 3 alertas a 5 km o menos y ninguna se confirmó. Para juntar más casos juzgables: más semanas,
Landsat 8/9 (exige las credenciales USGS que sólo viven en Actions) o separar las alertas lejanas (más de 7 km) antes
de juzgar. Cualquiera de esas es un preregistro nuevo, no un cambio de éste.

## 8. Lo SIN DATO

- OVDAS (sección 4.3).
- Landsat 8/9 (declarado antes).
- Qué son las 14 alertas lejanas y las 2 FALSAS (sol, salar, nieve, otra fuente).
- Las 4 alertas de 1 MW o más (Irruputuncu 2,54; San Pedro 3,42; Callaqui 2,21; Osorno 2,84 MW): ninguna juzgable.
- Costo incremental del día en la corrida diaria de los 42.

## 9. Scripts y salidas (cwd `D:\vrp-trabajo\temporales\s219\ab_dia42\`, `python -I`)

| Script | Qué hace | Salida |
|---|---|---|
| `t1_swir_s2.py <worktree> swir_s2` | escenas Sentinel-2 y piso A, máscaras por escena | `t1_swir_s2.out`, `swir_s2\indice.json` |
| `t2_leer_corrida.py <worktree> art12 artch ref` | brazo B, controles 6.1 y 6.2, lista de alertas | `t2_leer_corrida.out`, `alertas_diurnas.json` |
| `t3_juzgar.py` | vara, sensibilidad en Chillán, reglas R0 a R4 | `t3_juzgar.out`, `juicio.json` |
| `t4_distancias_costo.py <worktree>` | distancia de cada alerta al centro, costo de las corridas | `t4_distancias_costo.out` |

Entradas: artefactos de los runs 48721652728 y 48721672937 (`art12\`, `artch\`); `ref\` con los JSON publicados de
`origin/main` 0dadc46ed (`ref\ORIGEN_MAIN_SHA.txt`); `ovdas.json` vacío (sección 4.3).
