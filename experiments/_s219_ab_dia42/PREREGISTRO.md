# Preregistro S219: A/B del día en 12 de los 42 volcanes preliminares, con Nevados de Chillán de control

Escrito el 2026-12-11 (hora del servidor GitHub 05:30 UTC) **antes de despachar ningún reproceso y antes de mirar
ninguna escena SWIR de la semana**. Se commitea en la rama `s219-ab-dia42` antes del primer despacho; el orden se
comprueba con la hora del commit contra la hora de creación de las corridas de Actions. Decisión 6 del bloque S219
(Nicolás, 2026-12-11): A/B de una semana, juzgado contra SWIR y, si existe, contra OVDAS, con la vara y el umbral
fijados antes. Antecedente: `D:\vrp-trabajo\temporales\s218\dia_42\INFORME.md` (S218).

## 1. Por qué

Desde S216 producción procesa el día de VIIRS (y desde S193 el de MODIS) en los 11 Tier A, y allí se mide contra
MIROVA. Los 42 volcanes preliminares corren sólo de noche (`pipeline/profiles/sombra_34.yaml`,
`enable_daytime_modis: false`, `enable_daytime_viirs: false`). S218 midió que MIROVA no monitorea ninguno de los 42:
no hay vara MIROVA. De día el infrarrojo medio (3,7 a 4 micrones) suma la luz solar reflejada y el suelo calentado
por el sol, así que abrir el día puede agregar calor volcánico real (domos, fumarolas muy calientes, lagos de lava) o
sólo alertas espurias (laderas y salares al sol, nieve, bordes de nube). La pregunta es cuál de las dos domina en una
semana real, juzgada con otra fuente: el infrarrojo de onda corta (SWIR, 1,6 y 2,2 micrones, 20 m) de Sentinel-2,
que ve fuentes calientes de cientos de grados sin confundirse con suelo tibio.

## 2. Volcanes (elegidos sin mirar ningún resultado diurno)

**Criterio**: el que S218 propuso en su sección 5 el 2026-12-10, antes de que existiera ningún record diurno de los
42: (a) los 10 de los 42 con al menos un record nocturno publicado de 1 MW o más en los 30 días al 2026-12-10
(`t3_nuestros_42.out` de S218; son los volcanes donde la sombra ya ve algo y donde, si hay calor real, el día tiene
más chance de verlo, y donde el altiplano soleado pone a prueba las falsas); (b) 2 volcanes sin ningún record con
VRP mayor que 0 en esos 30 días, como negativos (Hudson y Osorno). Cubren de 18,4 a 45,9 grados sur, el altiplano
norte, la zona central y el sur. Los 12 tienen historia de dos años en `data/historia_34` (ninguno es de los 10
agregados en S212).

| Volcán | Región (volcanoes.yaml) | Lat | Records nocturnos 1 MW o más, 30 d (S218) | Papel |
|---|---|---|---|---|
| Guallatiri | Arica y Parinacota | -18,42 | 5 | activo de noche |
| Irruputuncu | Tarapacá | -20,73 | 3 | activo de noche |
| Ollague | Antofagasta | -21,30 | 2 | activo de noche |
| SanPedro | Antofagasta | -21,89 | 4 | activo de noche |
| SanJose | Metropolitana | -33,79 | 4 | activo de noche |
| LagunaDelMaule | Maule | -36,06 | 1 | activo de noche |
| NevadoDeLongavi | Maule | -36,19 | 1 | activo de noche |
| Callaqui | Biobío | -37,93 | 1 | activo de noche |
| CarranLosVenados | Los Ríos | -40,35 | 1 | activo de noche |
| MacaCay | Aysén | -45,11 | 1 | activo de noche |
| Osorno | Los Lagos | -41,10 | 0 | negativo |
| Hudson | Aysén | -45,90 | 0 | negativo |
| NevadosDeChillan | Ñuble | -36,86 | (Tier A) | control del instrumento |

## 3. Brazos y semana

- **Semana**: 2026-11-26 a 2026-12-02, ambos días enteros (UTC). Producto Standard ya cerrado. Terra MODIS cesó el
  2026-12-01: la semana tiene Terra hasta esa fecha.
- **Brazo A (como hoy)**: sólo noche. Se toma de los records nocturnos de la misma corrida del brazo B (la rama
  diurna no toca la noche; S217 lo comprobó en 784 de 784 pasadas de los Tier A) y se controla contra lo publicado
  en `data/sombra_34/` (sección 6.2).
- **Brazo B (noche + día)**: perfil nuevo `_s172_retro_s219dia42` en una rama de corrida que NO se mergea
  (`s219-ab-dia42-corrida`): copia de `sombra_34.yaml` (la misma vía «código MIROVA» en los tres sensores, mismos
  flags) con sólo tres cambios: nombre, carpeta (`data_subdir: _s172_retro_s219dia42`, A47) y
  `enable_daytime_modis: true` más `enable_daytime_viirs: true`. La rama diurna es la de producción: el dayflag por
  cenit y la tabla diurna del `.m` de MIROVA dentro de la vía (`pipeline/mirova_v750_codigo.py`), que se activan solos
  en una pasada diurna cuando el flag del sensor abre el gránulo. Diferencias declaradas contra el perfil de
  producción de los Tier A: `enable_via_clase_desde_centro_grilla: false` (sin efecto en los 42, que no tienen
  `inner_radius_km`) y `enable_v375_saturadas_al_techo: false` (como la sombra hoy). Es el día que tendría la sombra si
  se encendiera mañana.
- **Corrida**: `.github/workflows/reproc-historia-via.yml` despachado con `--ref s219-ab-dia42-corrida` (sin push,
  sólo `EARTHDATA_TOKEN`, artefactos). Dos despachos, porque el planificador no mezcla Tier A con los demás: los 12
  juntos y Chillán aparte. Grupo de concurrencia propio (`reproc-historia-via-_s172_retro_s219dia42`); un despacho
  a la vez (A47). Nada se escribe en `data/mirova_equivalent/`, `data/sombra_34/` ni `data/historia_34/`.

## 4. Definiciones

- **Pasada diurna**: elevación solar mayor que 0 en el centro del volcán (lat, lon de `volcanoes.yaml`) a la hora
  `datetime_utc` del record, con `pipeline/store.py::_solar_elevation` (la regla de `pipeline/diurno.py`).
- **Alerta diurna**: record diurno del brazo B con `vrp_mw` mayor que 0 (lo que el tablero mostraría como alerta).
  Unidad: el record (volcán, sensor, `datetime_utc`). Se informa aparte el subconjunto de 1 MW o más, que no decide.
- **Posición de la alerta**: `final_hotspot_lat`, `final_hotspot_lon` (si faltan, `hotspot_lat`, `hotspot_lon`).
- **Escena SWIR que cuenta**: Sentinel-2 L1C (Earth Search, `swir/lector_s2.py`) cuya fecha UTC es la de la alerta o
  la del día siguiente. Detector: piso A de la capa (`swir/detector_piso_a.py`, réplica de Massimetti et al. 2020),
  sin cambios, sobre una caja centrada en el volcán de **10 km de semilado** (no 5): las alertas de la vía pueden caer
  a más de 5 km del centro, y el piso A decide píxel a píxel y cúmulo a cúmulo, sin depender del tamaño de la caja.
- **Disco de juicio**: círculo de **3 km** de radio en torno a la posición de la alerta (un píxel MODIS de 1 km más
  su crecimiento fuera del nadir y el error de posición de VIIRS caben holgados).
- **Escena limpia en el disco**: en los píxeles de 20 m del disco, al menos 95 % con dato válido y como máximo 10 %
  con nube (máscara de nube del lector: `nube_rotulo` o `nube`, MSK_CLASSI de ESA, opaca o cirro). Una escena sin
  máscara de nube (baseline anterior a 04.00) no es limpia.

## 5. Vara (fijada antes)

Cada alerta diurna de los 12 recibe exactamente una etiqueta:

- **CONFIRMADA**: alguna escena que cuenta tiene al menos 1 píxel caliente del piso A dentro del disco de 3 km
  (limpia o no: un píxel caliente bajo nube parcial igual es calor), **o** OVDAS reporta calor en ese volcán para esa
  fecha (sección 5.1).
- **FALSA**: no confirmada, y al menos una escena que cuenta está limpia en el disco y tiene 0 píxeles calientes en
  él.
- **SIN DATO**: ni confirmada ni con escena limpia (sin pasada de Sentinel-2 esos dos días, nube, fuera de franja,
  escena ilegible, alerta a más de 9 km del centro, es decir con el disco fuera de la caja). No cuenta a favor.

Limitación declarada: el SWIR de 20 m no ve suelo tibio (decenas de grados) ni fuentes muy chicas; una anomalía
volcánica real de baja temperatura quedará como FALSA. La vara es conservadora a propósito: lo que el tablero
publique de día tiene que verse en otra fuente.

### 5.1 OVDAS

Fuente: Reportes de Actividad Volcánica (RAV) y reportes especiales públicos de SERNAGEOMIN que cubran la semana,
si están en línea. Cuenta como confirmación sólo si el reporte nombra calor (anomalía térmica, incandescencia) en ese
volcán en esa fecha o en un período que la incluya explícitamente. Se consultan para todos los volcanes con alertas
diurnas, no sólo para las no confirmadas por SWIR. Si no se encuentran o no son públicos: OVDAS SIN DATO y la
etiqueta sale sólo del SWIR.

### 5.2 Control de la vara en Chillán (sensibilidad del SWIR)

Las alertas diurnas publicadas de Chillán en la semana (todas en el cráter, 2 a 76 MW según #1278) se juzgan con la
misma vara. Sensibilidad = CONFIRMADAS / (CONFIRMADAS + FALSAS) en Chillán. Si es menor que 50 %, la vara se declara
insensible: las FALSAS de los 12 pasan a llamarse «no confirmadas» y la recomendación no puede apoyarse en ellas
(regla R1b).

## 6. Controles del instrumento

### 6.1 Chillán (el brazo B ve el día que producción ya ve)

Se compara el brazo B de Chillán con los records diurnos publicados en `data/mirova_equivalent/NevadosDeChillan.json`
de `origin/main` (sha en `ref/ORIGEN_MAIN_SHA.txt`) en la semana, pareando por (`sensor`, `datetime_utc`). Pasa si:

1. al menos 95 % de los records diurnos publicados tienen par en el brazo B;
2. en los pares, el estado de alerta (`vrp_mw` mayor que 0 o no) coincide en al menos 95 %;
3. en los pares con alerta en los dos, la mediana de la razón B/publicado está entre 0,99 y 1,01.

Diferencias esperadas y declaradas: records cuyo `regimen.perfil` publicado es el del reproceso de saturación de S218
(`_s172_retro_s218sat`), porque el brazo B no lleva las I04 saturadas al techo; se informan aparte y se excluyen de 2
y 3. Las diferencias de `distance_class` no cuentan (el brazo B no usa el origen nuevo de la clase).

### 6.2 La noche no cambia

Records nocturnos del brazo B de los 12 contra los publicados en `data/sombra_34/` (pareo por sensor y
`datetime_utc`): se informa la fracción con el mismo estado de alerta y el mismo `vrp_mw` (con 0,1 % de tolerancia).
Si baja de 95 % se informa y se busca la causa (la sombra es NRT de LANCE y el reproceso es Standard), pero no cambia
la vara.

### 6.3 C-vía

El paso C-vía del workflow por trozo, como en S217: un trozo en rojo se relanza una vez; si sigue en rojo, los
records de ese volcán y sensor quedan SIN DATO.

## 7. Umbral y recomendación (reglas en orden; la primera que aplique decide)

Sean C, F y S las alertas diurnas CONFIRMADAS, FALSAS y SIN DATO de los 12 en la semana.

- **R0**: si el control 6.1 no pasa, **no recomendar** (el brazo B no reproduce el día de producción; primero
  entender por qué).
- **R1**: si no hay ninguna alerta diurna en los 12, **no encender por ahora**: el día sólo agregaría costo (S218
  estimó de +2,5 a +14 % de minutos de runner) sin nada medido a cambio.
- **R1b**: si la vara es insensible (5.2), **no recomendar con esta vara** (SIN DATO de la decisión).
- **R2**: si F es 3 o más (umbral: 3 falsas por semana en 12 volcanes son unas 10 por semana en los 42, más de una
  alerta falsa diaria en el tablero): **no encender en los 42**. Si las F están todas en 2 volcanes o menos y hay
  algún volcán con C de 1 o más y F en 0, la recomendación es **encender sólo en esos** (los de C mayor o igual a 1 y
  F igual a 0).
- **R3**: si F es 2 o menos, C es 1 o más, F no supera a C y S no supera la mitad de las alertas: **encender en los
  42**, nombrando los volcanes con F mayor que 0.
- **R4**: en cualquier otro caso (sólo falsas, o más de la mitad SIN DATO): **no encender por ahora**, por falta de
  evidencia.

Un volcán con alguna FALSA nunca entra en una lista de «encender en algunos». Una semana no basta para conocer la
tasa de falsas de un volcán: el informe lo dice con el número.

## 8. Lo que no se mide (SIN DATO declarado antes)

- Landsat 8/9: su lector exige las credenciales USGS M2M, que viven sólo en los secrets de Actions; no se usan.
  Sentinel-2 es la única fuente SWIR.
- MIROVA: no monitorea los 42 (S218).
- Causa física de una FALSA (sol, nieve, nube): se describe si salta a la vista, sin afirmarla.
- Costo: se mide en minutos de runner y de pared de las corridas (`gh api .../jobs`); el de producción diaria sólo se
  estima.

## 9. Archivos

Scripts y salidas en `D:\vrp-trabajo\temporales\s219\ab_dia42\` y en `experiments/_s219_ab_dia42/` del PR. Cada
número del informe sale de un script con su salida al lado.
