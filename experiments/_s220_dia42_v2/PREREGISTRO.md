# Preregistro S220: el día en los 42 volcanes preliminares, segunda prueba (tres semanas, los 42, vara centrada en la alerta)

Escrito el 2026-12-11 (hora del servidor GitHub cerca de las 13:50 UTC) **antes de despachar ningún reproceso, antes
de crear la rama de corrida y antes de mirar ninguna escena SWIR de las semanas nuevas**. Se commitea en la rama
`s220-dia42-v2` antes del primer despacho; el orden se comprueba con la hora del commit contra la hora de creación de
las corridas de Actions. Encargo: juntar la evidencia que falta para decidir sobre el día en los 42 (decisión 9 del bloque
S219; aprobado por Nicolás el 2026-12-11).
Antecedente directo: el A/B de S219 (`experiments/_s219_ab_dia42/`, PR #1299), cuyo resultado se conoce (17 alertas
diurnas, 0 CONFIRMADAS, 2 FALSAS, 15 SIN DATO; regla R4, no encender por ahora). Su sección 7 dice qué falta: casos
cercanos al edificio que se puedan juzgar.

## 1. Por qué una segunda prueba y qué corrige

Producción procesa el día en los 11 Tier A y lo mide contra MIROVA. Los 42 preliminares (los 32 activos de los 34
fuera del NRT más los 10 de la etapa 1 de S212) corren sólo de noche (`pipeline/profiles/sombra_34.yaml`) y MIROVA no
monitorea ninguno. De día el infrarrojo medio (3,7 a 4 micrones) suma la luz solar reflejada y el suelo calentado por
el sol: abrir el día puede agregar calor volcánico real (domos, fumarolas de alta temperatura, lava) o sólo alertas
espurias (laderas y salares al sol, bordes de nube, nieve). La vara es otra fuente: el infrarrojo de onda corta
(SWIR) de Sentinel-2 y, nuevo aquí, de Landsat 8/9, que ve fuentes de cientos de grados.

Faltas del primer A/B que esta prueba corrige, y cómo:

| Falta en S219 | Corrección en S220 |
|---|---|
| Una semana (2026-11-26 a 12-02), sólo verano | Tres semanas nuevas, sin solape con la de S219: fin de primavera, solsticio de invierno y equinoccio de otoño (sección 3) |
| 12 de los 42 | Los 42 en la semana W1; los 12 activos de S219 en las tres (sección 2) |
| Caja SWIR de 10 km centrada en el volcán: 7 alertas lejanas quedaron fuera de la caja (SIN DATO) | Caja de 4 km de semilado **centrada en cada alerta**: ninguna alerta queda fuera de la caja por su distancia |
| Cercanas y lejanas juzgadas juntas | Estratos fijados antes: CERCANA (a 5 km o menos del centro) y LEJANA (más de 5 km), con reglas propias |
| Sólo Sentinel-2 | Sentinel-2 más Landsat 8/9 (las credenciales USGS existen en Actions, comprobado, sección 5.3) |
| Una confirmación lejana no decía si el calor era volcánico | Una CONFIRMADA lejana se atribuye a un volcán sólo si cae a 3 km o menos del centro de alguno del catálogo |
| Una sola opción (encender o no) | Tres brazos: A (sólo noche), B (noche y día), C (noche y día sólo a 5 km o menos del centro) |

## 2. Volcanes (elegidos sin mirar ningún resultado diurno nuevo)

- **Grupo activo (12)**: los mismos de S219 y por el mismo criterio de S218 (los 10 de los 42 con al menos un record
  nocturno de 1 MW o más en los 30 días al 2026-12-10, más Osorno y Hudson como negativos): Guallatiri, Irruputuncu,
  Ollague, SanPedro, SanJose, LagunaDelMaule, NevadoDeLongavi, Callaqui, CarranLosVenados, MacaCay, Osorno, Hudson.
  Por qué tres semanas en ellos: son los volcanes donde la sombra ya ve calor de noche, y por lo tanto donde el día
  tiene más chance de ver calor cercano al edificio que se pueda juzgar (lo que S219 no alcanzó a juntar).
- **Resto de los 42 (30)**: AntillancaCasablanca, Antuco, ApagadoHualaihue, Calbuco, CerroAzulQuizapu,
  CorcovadoYanteles, DescabezadoGrande, Fui, Hornopiren, Huequi, Lanin, Lautaro, Lonquimay, Maipo, Melimoyu,
  Mentolat, Michinmahuida, MochoChoshuenco, MonteBurney, Parinacota, PuntiagudoCordonCenizos, Quetrupillan, Reclus,
  Socompa, Sollipulli, Taapaca, Tinguiririca, Tolhuaca, Yanteles, YateHornopiren (la lista de `data/sombra_34/` menos
  los 12). Por qué: la decisión es para los 42, y la carga de alertas falsas que traería el día se mide en todos, no
  sólo en los que ya muestran calor. Una semana cada uno por costo (sección 8).
- **Control (1)**: NevadosDeChillan, Tier A con el día ya publicado.

## 3. Semanas (fijadas por regla, no por resultado)

Ambos días enteros, UTC. Producto Standard cerrado en las tres.

| Semana | Fechas | Por qué | Volcanes |
|---|---|---|---|
| W1 | 2026-11-19 a 2026-11-25 | la semana anterior a la de S219: sol alto de fin de primavera, la peor época para el reflejo solar | los 42 |
| W2 | 2026-06-18 a 2026-06-24 | la semana del solsticio de invierno: sol bajo, nieve | los 12 |
| W3 | 2026-03-17 a 2026-03-23 | la semana del equinoccio de otoño | los 12 |
| Control | 2026-11-26 a 2026-12-02 | la semana de S219, donde el día de Chillán ya está publicado (53 pasadas) | Chillán |

Terra MODIS cesó el 2026-12-01: está en las tres semanas, pero no existirá cuando se encienda el día. **Los records
de `MODIS_TERRA` se informan aparte y no entran en las reglas.**

## 4. Brazos y corrida

- **Brazo B (noche y día)**: perfil `_s172_retro_s220dia42` en la rama de corrida `s220-dia42-v2-corrida`, que NO se
  mergea: copia de `sombra_34.yaml` con sólo tres cambios (nombre, carpeta `data_subdir: _s172_retro_s220dia42` y
  `enable_daytime_modis: true` más `enable_daytime_viirs: true`), igual que el perfil de S219. Se comprueba antes del
  despacho que las constantes resueltas de `pipeline.profile` difieren de `sombra_34` sólo en esos atributos.
- **Brazo A (sólo noche)**: los records nocturnos de la misma corrida, controlados contra lo publicado (6.2).
- **Brazo C (día con corte de 5 km)**: el brazo B sin las alertas diurnas a más de 5 km del centro del volcán. Es un
  filtro sobre los records de B, no otra corrida. Por qué 5 km: es el radio de los 34 en `volcanoes.yaml`, el corte de
  5 km de MODIS y VIIRS 375 en la vía y la frontera rojo y negro de los gráficos de MIROVA. Llevarlo a producción
  exigiría un cambio de código o de perfil que no existe hoy (pendiente, sección 9).
- **Corrida**: `reproc-historia-via.yml` despachado con `--ref s220-dia42-v2-corrida`, un solo despacho con los 42 y
  Chillán (el planificador de la rama de corrida acepta este perfil y deja entrar a Chillán con los 42, sin otro
  cambio), `max-parallel: 6`, sin push, sólo `EARTHDATA_TOKEN`, artefactos. Nada se escribe en
  `data/mirova_equivalent/`, `data/sombra_34/` ni `data/historia_34/`.

## 5. Definiciones y vara

### 5.1 Alerta y estratos

- **Pasada diurna**: elevación solar mayor que 0 en el centro del volcán (`volcanoes.yaml`) a la hora del record, con
  `pipeline/store.py::_solar_elevation` (como S219).
- **Alerta diurna**: record diurno del brazo B con `vrp_mw` mayor que 0. Unidad: el record (volcán, sensor,
  `datetime_utc`). El subconjunto de 1 MW o más se informa, no decide.
- **Posición**: `final_hotspot_lat`, `final_hotspot_lon` (si faltan, `hotspot_lat`, `hotspot_lon`).
- **Distancia d**: gran círculo entre la posición y el centro del volcán en `volcanoes.yaml`.
- **CERCANA**: d de 5 km o menos. **LEJANA**: d mayor que 5 km. Las cercanas son las que importan para encender: lo
  que el tablero mostraría como calor del edificio.
- **Conjunto que decide**: alertas diurnas de W1, W2 y W3 de los 42, sin `MODIS_TERRA`.

### 5.2 Escenas que cuentan

Sentinel-2 L1C (Earth Search, `swir/lector_s2.py`) y Landsat 8/9 Colección 2 L1 diurnas (USGS M2M,
`swir/lector_landsat.py`), ambos lectores del repo sin cambios, cuya fecha UTC de adquisición es la de la alerta o la
del día siguiente. Caja de **4 km de semilado centrada en la posición de la alerta** (el disco de 3 km cabe entero).
Detector: piso A de la capa SWIR (`swir/detector_piso_a.py`, réplica de Massimetti et al. 2020) sin cambios. La
búsqueda y la lectura corren en Actions en la rama de corrida (el job de Landsat con `USGS_USERNAME` y
`USGS_M2M_TOKEN`, el de Sentinel-2 sin credencial), y suben las máscaras como artefactos.

- **Disco de juicio**: círculo de 3 km de radio en torno a la posición de la alerta (como S219).
- **Disco limpio**: al menos 95 % del área del disco con dato válido y, de los píxeles válidos, como máximo 10 % con
  nube (Sentinel-2: `nube_rotulo` o `nube`; Landsat: `nube_rotulo`, nube o cirro del QA_PIXEL). Sin máscara de nube no
  hay disco limpio. El área del disco se cuenta con el tamaño de píxel de cada escena (20 m o 30 m).

### 5.3 Credenciales de Landsat (comprobado antes)

`gh secret list` del repo muestra `USGS_USERNAME` y `USGS_M2M_TOKEN` (actualizados el 2026-12-09), y la corrida
48771638769 de `swir-diario.yml` (2026-12-11) terminó con el paso «Landsat 8/9 (USGS M2M)» en success. Si el job de
Landsat falla en la corrida, Landsat queda SIN DATO y la vara sigue sólo con Sentinel-2 (no se reintenta en bucle:
A71).

### 5.4 Etiquetas (exactamente una por alerta)

- **CONFIRMADA**: alguna escena que cuenta tiene al menos 1 píxel caliente del piso A dentro del disco (limpia o no).
- **FALSA**: no confirmada, y alguna escena que cuenta tiene el disco limpio con 0 píxeles calientes.
- **SIN DATO**, con su causa: `sin_escena` (ninguna escena esos dos días), `nube_o_borde` (hay escena pero ningún
  disco limpio) o `error` (escena ilegible).

Para las LEJANAS, la CONFIRMADA se parte en **CONF_VOLC** (la posición cae a 3 km o menos del centro de algún volcán
de `volcanoes.yaml`, el propio u otro) y **CONF_OTRA** (calor real que no se atribuye a ningún volcán del catálogo:
incendio, faena, otro). Publicar una CONF_OTRA como VRP del volcán es una alerta equivocada aunque el calor exista.

Limitación declarada: el SWIR de 20 a 30 m no ve suelo tibio ni fuentes muy chicas; una anomalía volcánica real de
baja temperatura queda FALSA. La vara es conservadora a propósito.

### 5.5 OVDAS

No se usa: S219 no encontró en línea los reportes de 2026 de estas regiones. SIN DATO declarado antes.

## 6. Controles del instrumento

### 6.1 Chillán (el brazo B ve el día que producción ya ve)

Semana de control, con el script y los criterios de S219 sin cambio: brazo B de Chillán contra los records diurnos
publicados en `data/mirova_equivalent/NevadosDeChillan.json` de `origin/main` (sha en `ref/ORIGEN_MAIN_SHA.txt`),
pareo por (`sensor`, `datetime_utc`). Pasa si (1) al menos 95 % de los diurnos publicados tienen par, (2) el estado de
alerta coincide en al menos 95 % de los pares, sin los records publicados con `regimen.perfil` del reproceso de
saturación de S218 (`_s172_retro_s218sat`), que el brazo B no lleva, y (3) la mediana de la razón B/publicado en los
pares con alerta en los dos está entre 0,99 y 1,01.

### 6.2 La noche no cambia (informativo)

Records nocturnos del brazo B contra lo publicado, pareo por sensor y `datetime_utc`, mismo estado y `vrp_mw` con 0,1 %
de tolerancia: W1 contra `data/sombra_34/` (los 32 con sombra desde el 2026-11-03; los 10 de S212 no tienen sombra
antes del 2026-11-29: sin control de noche); W2 y W3 de los 12 contra `data/historia_34/`. Bajo 95 % se informa y se
busca la causa (NRT contra Standard, código distinto en la historia), sin cambiar la vara.

### 6.3 C-vía

El paso C-vía de cada trozo. Un trozo en rojo se relanza una vez; si sigue en rojo, sus records quedan SIN DATO.

### 6.4 Sensibilidad de la vara

Las alertas diurnas publicadas de Chillán del 2026-11-19 al 2026-12-02 (W1 más la semana de control) se juzgan con la
misma vara (caja centrada en cada alerta, Sentinel-2 y Landsat). J_ch = CONFIRMADAS + FALSAS; sensibilidad =
CONFIRMADAS / J_ch.

## 7. Reglas de decisión (en orden; la primera que aplica decide)

Con el conjunto que decide (5.1): en las CERCANAS, Cn, Fn, Sn, Jn = Cn + Fn y pn = Cn / Jn; en las LEJANAS, Cv
(CONF_VOLC), Co (CONF_OTRA), Ff, Sf, Jf = Cv + Co + Ff y pf = Cv / Jf.

- **R0**: el control 6.1 no pasa: **no recomendar** (el brazo B no reproduce el día de producción).
- **R1**: J_ch menor que 5 o sensibilidad menor que 0,5: **no recomendar con esta vara**.
- **R2**: ninguna alerta diurna en el conjunto que decide: **no encender** (costo sin nada medido a cambio).
- **R3**: Jn menor que 5: **no encender por ahora, falta evidencia cercana** (la decisión queda SIN DATO; las lejanas
  se informan pero solas no pueden justificar encender).
- **R4**: pn menor que 0,5: **no encender el día en los 42, tampoco con corte**. Excepción: los volcanes con Cn de 2 o
  más y sin ninguna FALSA ni CONF_OTRA en ningún estrato se nombran como candidatos a encender uno por uno con el
  corte de 5 km.
- **R5**: pn de 0,5 o más, Jf de 5 o más y pf de 0,5 o más: **encender el día en los 42** (brazo B), nombrando los
  volcanes con alguna FALSA o CONF_OTRA.
- **R6**: pn de 0,5 o más en cualquier otro caso (lejanas que fallan o no alcanzan a juzgarse): **encender el día sólo
  con el corte de 5 km** (brazo C), que exige implementar el corte (pendiente, sección 9).

Por qué estos umbrales: 5 alertas juzgadas es lo mínimo para que una proporción no la decida un solo caso; 0,5 porque
la vara es conservadora (una anomalía real de baja temperatura cuenta FALSA), así que pedir más de la mitad
confirmada en SWIR es exigente sin ser imposible. Un volcán con alguna FALSA nunca entra en una lista de encender
uno por uno.

**Fragilidad (fijada antes)**: se repite la regla contando las SIN DATO por `nube_o_borde` como FALSAS (el peor caso:
la nube que tapa el SWIR también puede producir la alerta del infrarrojo medio). Si la regla que decide cambia, la
recomendación se informa como **frágil**, con las dos.

Se informan también, sin decidir: el subconjunto de 1 MW o más, la tabla por sensor y por semana, las alertas por
volcán y semana extrapoladas a los 42, el intervalo de Wilson al 90 % de pn y pf, y los records de `MODIS_TERRA`.

## 8. Costo previsto

S219 midió 17,5 minutos de runner por volcán y semana (noche y día). Aquí: 12 por 3 semanas más 30 por 1, más Chillán
1, son 67 volcán-semana, unos 1.170 minutos de runner; con `max-parallel: 6`, unas 3,3 horas de pared si no hay cola.
Las búsquedas SWIR son aparte y más baratas. Si la corrida no termina en 6 horas de pared, los trozos que falten
quedan SIN DATO y se informa.

## 9. Fuera de alcance (pendientes declarados)

- Implementar el corte de 5 km del brazo C (si R6 lo recomienda): cambio de código o de perfil de producción, sujeto
  a A45 y a decisión de Nicolás.
- Causa física de una FALSA o de una CONF_OTRA: se describe si salta a la vista, sin afirmarla.
- Costo del día en la corrida diaria de los 42: sólo estimado.

## 10. Archivos

Scripts y salidas en la carpeta de trabajo de S220 y en `experiments/_s220_dia42_v2/` del PR. Cada
número del informe sale de un script con su salida al lado.

## 11. Anexo del 2026-12-11, agregado con la corrida en curso y antes de ver ningún record ni escena nueva

Las 17 alertas diurnas del A/B de S219 (`experiments/_s219_ab_dia42/juicio.json`) se vuelven a juzgar con la vara de
esta prueba (caja centrada en la alerta, Sentinel-2 y Landsat), con el mismo estrato por distancia. Es **informativo**:
no entra en las reglas de la sección 7 (su resultado con la vara vieja ya se conocía), se informa en una tabla aparte.

Editado después de los resultados sólo para quitar una ruta local; reglas sin cambio.
