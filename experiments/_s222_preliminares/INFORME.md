# ¿Son volcánicas las anomalías que publicamos en los 42 volcanes preliminares? (S222, 2026-12-13)

Carpeta: `experiments/_s222_preliminares/` (los scripts leen una copia de los datos fuera del repo; `s01_extraer.py` la arma; `pasadas.csv`, `pixeles.csv` y `det_publicadas.csv` no se versionan por tamaño y se regeneran con `s01` a `s02`). Datos: `git archive` de `origin/main` en el commit
`713b6df89` (`datos\COMMIT.txt`). Cada número sale de un script de esta carpeta con su salida en `salidas\`; al lado de
cada cifra va el archivo. Verificador limpio (Sonnet, esfuerzo alto, sin ver este informe):
`verificador\VEREDICTO.md`. Bitácora de avance: `NOTAS_AVANCE.md`.

## 1. En una pantalla

- **Calor volcánico verosímil: algo más de un cuarto de lo publicado, y concentrado en dos volcanes.** De las 624
  detecciones nocturnas que el tablero publica en los preliminares (2025-02-15 a 2026-12-13), 167 (27 %) son las
  fuentes fijas de **Irruputuncu** (104) y **Guallatiri** (63): un mismo píxel en la cumbre noche tras noche durante 22
  meses, donde la literatura documenta campos fumarólicos activos de 83 a 265 °C y ASTER vio un rasgo térmico entre 2000
  y 2017. Son clase **a** (real volcánica, campo fumarólico) con confianza media a alta.
- **Agua, no volcán: 72 (12 %)**, en Laguna del Maule (38; el punto del volcán cae dentro del lago) y Carrán-Los Venados
  (34; una fuente fija sobre un lago). Calor real del agua, que de noche queda más tibia que la roca: clase **c**.
- **Indeterminado, indistinguible del ruido del detector: 385 (62 %, `salidas\s06_salida.txt`)**, repartidas en 31 volcanes, 1 a 25 por volcán.
  No forman una fuente fija, no se repiten en otra pasada de la misma noche y aparecen con la misma tasa en cualquier
  posición del barrido, cosa que un foco real chico no hace. Su tasa es la del control Llaima. Clase **d**. Callaqui es
  el único de ellos con una fuente fija pequeña significativa (8 noches en la cumbre), sin posición de fumarolas con qué
  compararla.
- **Lo grande es lo menos creíble.** Las publicadas de clase a son débiles (mediana 0,034 MW, máxima 0,085 MW) y
  ninguna llega a 1 MW. Las 37 publicadas de 1 MW o más son 29 indeterminadas y 8 de agua (`salidas\s06_salida.txt`).
  Lo que más llama la atención en el tablero de un preliminar es, justamente, lo que menos respaldo tiene.
- **De día no se publica nada en los 42** (decisión S220). En la prueba de tres semanas de S220, de 4 alertas diurnas a 5
  km o menos del volcán, 3 resultaron FALSAS en SWIR y 1 SIN DATO.
- **Veredicto del verificador:** recalculó desde los JSON crudos y llegó a la misma partición (167 reales, ~11 % de agua,
  ~60 % ruido de fondo). No encontró errores que cambien cifras; señaló cuatro debilidades de lectura, dos de las cuales
  corregí en la clasificación (sección 8).

## 2. El fenómeno: qué puede encender un píxel en un preliminar

El detector (port del código operacional de MIROVA) no mide calor directamente: busca celdas cuyo índice térmico
normalizado (contraste entre 4 y 11 µm) queda por encima de su entorno y de un umbral. Tres cosas lo hacen de noche en
un volcán tranquilo:

1. **Una fuente caliente pequeña y fija**: fumarolas, suelo hidrotermal, un domo. Ocupa decenas a cientos de metros,
   mucho menos que el píxel. Por eso se ve mejor cuando el satélite pasa encima (píxel VIIRS 375 m) que cuando mira de
   lado (borde del barrido, píxel varias veces mayor, donde el foco se diluye). Esa caída con el ángulo es su firma.
2. **Un cuerpo de agua**: de noche el lago conserva el calor del día y queda más tibio que la roca o la nieve que lo
   rodea. Es contraste térmico real, pero no volcánico; Coppola et al. 2016a (`documentacion/sp426_5.txt`, l. 689 a 694)
   lo reconoce como falsa detección de menos de 5 MW. Un lago es extenso: no depende del ángulo de visión.
3. **Ruido del detector y del terreno**: el umbral contextual deja pasar, con cierta frecuencia, celdas comunes que por
   azar o por contraste de superficie (roca oscura contra nieve, laderas) quedan sobre el umbral. Este ruido no tiene
   posición preferida ni depende del ángulo. En el borde del barrido VIIRS no promedia muestras a lo largo del barrido
   (tabla 21 del ATBD radiométrico VIIRS SDR Rev C, `documentacion/JPSS_VIIRS_SDR_Radiometric_ATBD_RevC.md`), así que
   el píxel es más ruidoso ahí. S221 (búsqueda ciega) ya aprendió que un contraste de superficie persistente imita un
   campo débil: que algo se repita en el mismo lugar no basta para decir que es calor.

Los incendios (real no volcánico, clase b) son otra posibilidad, sobre todo en los volcanes del sur con bosque. No hay
capa de incendios en el proyecto (FIRMS pide clave) y no se pudo aplicar.

## 3. Material y reglas

- **Universo** (`s01_extraer.py`, `salidas\resumen_extraccion.txt`, `salidas\s06_salida.txt`): 227.120 pasadas de los
  42 preliminares, 223.781 nocturnas válidas; 216.141 de `data/historia_34` (32 volcanes, hasta 2026-11-02) y 10.979 de
  `data/sombra_34` (42 volcanes, desde 2026-11-03; los 10 de la etapa 1 sólo desde fines de noviembre). 36 pasadas con
  `dayflag` 1, ninguna con detección. 4.166 detecciones nocturnas; el tablero publica 624 (centroide del cúmulo a 5 km
  o menos, copia de `mirovaEqVrp` con `RADIO_CUMBRE_SOMBRA_KM = 5`, `datos\index.html`) y deja sin publicar 3.542
  lejanas. Este informe clasifica las 624 publicadas.
- **Controles** (Tier A, con MIROVA): Láscar (cráter activo), Villarrica (lago de lava), Lastarria (campo fumarólico) y
  Llaima (sin fuente térmica persistente en el periodo), extraídos de `data/mirova_equivalent/`.
- **Criterios** (cabeceras de `s02_metricas.py` a `s05_aisladas.py`): posición del píxel más caliente; fuente fija (3
  noches o más con el máximo a 1 km) contra un nulo Monte Carlo de posiciones al azar (caja sensible de ±2,625 km, el más
  estricto, y disco de 5 km); réplica en otra pasada válida de la misma noche (A109) y en la otra banda del mismo paso;
  fracción de agua JRC de la celda del máximo (porte de `frontend/agua.js`); vecino; firmas S190 (borde de barrido,
  escena incompleta, nieve); dependencia de la detección con el cenit; evidencia externa.
- **Reglas de clase** (`s04_clasificar.py`, v2): c-agua si la celda del máximo es 50 % o más agua, o si pertenece a una
  fuente fija cuya fracción de agua mediana es 0,5 o más; **a** si pertenece a una fuente fija cuyas noches superan el
  percentil 99 del nulo de su volcán y su centro cae a 1,5 km o menos de un rasgo térmico documentado con posición;
  d-fija si la fuente es significativa sin rasgo documentado; d-aislada todo lo demás.

## 4. La evidencia, criterio por criterio

### 4.1 Posición y fuente fija

Sólo cuatro volcanes tienen una fuente fija que el azar uniforme no explica con el nulo estricto (`salidas\s03_salida.txt`,
`salidas\nulo.csv`; percentil 99 del nulo entre paréntesis): Irruputuncu 104 noches a 1 km (28), Guallatiri 63 (22),
Carrán-Los Venados 29 (14) y Callaqui 8 (6). Con el nulo de disco, más laxo, se suman Ollagüe, Mocho-Choshuenco,
Huequi, Mentolat, Yate-Hornopirén, Tolhuaca, Hudson y Laguna del Maule, con 3 a 8 noches; el verificador nota que, con
nulo de disco y corrección de Bonferroni por 32 pruebas, sobreviven sólo las cuatro de arriba y Laguna del Maule, que es
lago (`verificador\VEREDICTO.md`).

Dónde están (`salidas\s04_salida.txt`, `salidas\fuentes.csv`):

| Volcán | Fuente principal | Distancia al punto del yaml | Distancia al rasgo documentado | Agua |
|---|---|---|---|---|
| Irruputuncu | -20,73566; -68,55959 | 1,18 km | 0,87 km de la cumbre (20°43'55"S 68°33'08"W), hacia el SO, donde está el cráter activo | 0 |
| Guallatiri | -18,42904; -69,09237 | 1,04 km | 0,67 km de la cumbre (18°25'25"S 69°05'23"W), hacia el SSO, donde está un campo fumarólico | 0 |
| Carrán-Los Venados | -40,36582; -72,07226 | 1,77 km | sin rasgo volcánico; fracción de agua mediana 0,80 | 21 de 35 sobre agua |
| Callaqui | -37,92886; -71,45078 | 0,14 km | posición de fumarolas no disponible | 0 |

Las referencias de Irruputuncu y Guallatiri son de Wikipedia, que cita al Global Volcanism Program
(https://en.wikipedia.org/wiki/Irruputuncu: cráter sur de 200 m con fumarolas de 83 a 240 °C;
https://en.wikipedia.org/wiki/Guallatiri: campos al oeste y al sur-suroeste de la cumbre, 83 a 265 °C). GVP respondió
403 al lector automático; la cita es secundaria.

### 4.2 Forma de la detección según el ángulo de visión

La prueba más discriminante resultó ser ésta (descriptiva, post hoc; idea de `experiments/_s221_busqueda_ciega/v2/HIPOTESIS_V3.md`).
Tasa de detección en la fuente principal por pasada VIIRS 375 válida, según el cenit del sensor (`salidas\s04_salida.txt`):

| Fuente | cenit 0 a 20° | 20 a 40° | 40 a 75° | Lectura |
|---|---|---|---|---|
| Irruputuncu | 0,206 | 0,064 | 0,006 | foco chico, como Villarrica |
| Guallatiri | 0,142 | 0,016 | 0,002 | foco chico, como Villarrica |
| Villarrica (control, lago de lava) | 0,105 | 0,046 | 0,001 | foco chico real en cráter |
| Lastarria (control, fumarolas) | 0,747 | 0,517 | 0,287 | campo real más grande |
| Carrán-Los Venados | 0,008 | 0,012 | 0,011 | plana: superficie extensa (lago) |
| Callaqui | 0,006 | 0,003 | 0,003 | plana y baja: no se distingue |

Y para el conjunto, por 1.000 pasadas válidas de todos los preliminares (`salidas\s05_salida.txt`): las de clase a caen
de 3,08 a 0,00 del nadir al borde; las d-aisladas quedan en 1,61, 1,71, 1,32 y 1,94, planas. Un foco real chico no se
comporta así; un ruido sin posición sí. Además, 30 % de las d-aisladas cumplen la firma de borde de barrido (cenit 55° o
más con un solo píxel), contra 0 % de las a.

### 4.3 Persistencia y coherencia

- La fuente de Irruputuncu aparece 54 noches en 2025 y 50 en 2026; la de Guallatiri 33 y 30 (`salidas\fuentes.csv`):
  estable 22 meses, sin estacionalidad que delate nieve.
- **La réplica en otra pasada de la misma noche no sirve aquí para separar real de artefacto.** Es baja en todo lo débil:
  Irruputuncu 4 de 122, Guallatiri 3 de 89 (`salidas\clasificacion_volcan.csv`), pero también el control Villarrica,
  lago de lava real: 0 de 95 (`salidas\s02_salida.txt`). El verificador agrega la razón: el denominador incluye pasadas
  MODIS y VIIRS 750 que no pueden ver 0,03 MW. Sólo las fuentes fuertes y en clima seco se replican (Láscar 2.579 de
  2.645, Lastarria 671 de 840). Por eso la falta de réplica de las d-aisladas (2,4 %) no las condena: sólo dice que no
  hay confirmación.
- Las d-aisladas no tienen estación: entre 1,27 y 2,13 por mil pasadas en cada mes (`salidas\s05_salida.txt`).

### 4.4 Magnitud y forma

(`salidas\s05_salida.txt`, tabla «FORMA Y FIRMAS POR CLASE»)

| Clase | n | VRP mediana (MW) | máx. (MW) | 1 píxel | ΔT máximo mediana (K) | 1 MW o más |
|---|---|---|---|---|---|---|
| a | 167 | 0,034 | 0,085 | 99 % | 2,8 | 0 % |
| c-agua | 72 | 0,192 | 2,300 | 68 % | 4,4 | 11 % |
| d-aislada | 377 | 0,129 | 12,912 | 64 % | 6,1 | 8 % |
| d-fija | 8 | 0,038 | 0,359 | 88 % | 2,2 | 0 % |

Las fumarolas reales son débiles y siempre de un píxel, justo en el umbral (2,8 K sobre el fondo). Que estén en el
umbral no las hace sospechosas aquí: la fuente fija, la caída con el cenit y la fumarola documentada pesan más. Las
d-aisladas de 1 MW o más son 29: 20 vienen de pasadas con cenit de 45° o más, tienen 1 a 11 píxeles y ΔT de 4 a 81 K
sobre el fondo, y sólo 1 se repite en alguna de las 2 a 12 pasadas válidas de esa noche (`salidas\s06_salida.txt`;
lista en `salidas\s05_salida.txt`). Pueden ser
calor real puntual (incendio, quema, evento transitorio) o artefacto de borde; sin una imagen de esa noche no se decide.
La mayor, Irruputuncu 2026-10-09 05:06 UTC, 12,9 MW, 5 píxeles, 3,8 km de la cumbre, cenit 64°, no la vio ninguna de 7
pasadas válidas de esa noche.

### 4.5 Artefactos conocidos

- **Agua**: 57 publicadas con la celda del máximo 50 % o más agua (Laguna del Maule 36, Carrán 21) y 15 más que pertenecen
  a una fuente fija sobre agua aunque su celda tenga menos agua (13 en Carrán, cuya fuente tiene agua mediana 0,80, y 2 en
  Laguna del Maule; `salidas\clasificacion_volcan.csv` contra `salidas\resumen_volcan.csv`). Coincide con S193 (`experiments/_s193_lagos/INFORME.md`): la
  coordenada de Laguna del Maule cae dentro del lago.
- **Vecino**: ninguna publicada tiene el máximo más cerca de otro volcán que del propio salvo 1 en Cerro Azul-Quizapú y 1
  en Descabezado Grande (8,2 km entre sí; `salidas\resumen_volcan.csv`).
- **Escena incompleta**: 7,7 % de las d-aisladas. **Nieve o gradiente** (firma S190): 16 % de las d-aisladas, 0 % de las a.
- **Salares, faenas mineras, campos geotermales no volcánicos**: sin capa en el proyecto; no se aplicó. Ninguna fuente
  fija cae fuera del edificio, así que no hay indicio de una fuente industrial fija dentro del radio publicado.
- **Incendios**: no aplicable sin FIRMS.

### 4.6 Contraste externo

- **ASTER 2000 a 2017** (Reath et al. 2019, tabla S1, `documentacion/AVTOD_Reath_2019_SupplementaryS1.md`, columna
  «Apparent VTF»): rasgo térmico en Irruputuncu (13,54 K), Guallatiri (9,86 K), Callaqui (10,63 K), Ollagüe (24,2 K),
  Parinacota, San Pedro-San Pablo, San José, Lonquimay, Hudson, Calbuco, Cerro Azul y Descabezado Grande; sin rasgo en
  Laguna del Maule, Carrán-Los Venados, Tinguiririca, Mocho-Choshuenco, Osorno, Antuco, Taapaca y los del sur.
  Es una línea base anterior, no prueba que el calor siga hoy, pero sí que en Irruputuncu y Guallatiri hay un campo
  térmico que ASTER, con píxel de 90 m, ya veía.
- **Actividad 2025 a 2026**: no encontré reportes de actividad nueva en Irruputuncu, Guallatiri, Callaqui ni Ollagüe
  (las páginas citadas describen fumarolas persistentes sin eventos recientes). No revisé los reportes RAV de SERNAGEOMIN
  volcán por volcán.
- **SWIR**: la capa SWIR del proyecto no cubre la noche; sólo se usó el juicio diurno de S220 (sección 6).

## 5. Tabla por volcán

Fuente: `salidas\clasificacion_volcan.csv` (columnas a, d-fija, c-agua, d-aislada; tasa = noches con publicada sobre
noches válidas). Confianza: alta, media o baja en la clase dominante.

| Volcán | Publicadas | a | c | d | Tasa de noches | VRP mediana (MW) | Clase | Evidencia | Confianza |
|---|---|---|---|---|---|---|---|---|---|
| Irruputuncu | 122 | 104 | 0 | 18 | 0,180 | 0,038 | **a** (campo fumarólico) | fuente fija 104 noches a 0,87 km del cráter activo; cae con el cenit; ASTER Y | media a alta |
| Guallatiri | 89 | 63 | 0 | 26 | 0,126 | 0,034 | **a** (campo fumarólico) | fuente fija 63 noches a 0,67 km, hacia el campo SSO; cae con el cenit; ASTER Y | media a alta |
| Carrán-Los Venados | 50 | 0 | 34 | 16 | 0,062 | 0,146 | **c** (lago) | fuente fija sobre agua, tasa plana con el cenit; ASTER N | alta |
| Laguna del Maule | 39 | 0 | 38 | 1 | 0,054 | 0,275 | **c** (lago) | el punto del volcán está en el lago (S193) | alta |
| Callaqui | 13 | 0 | 0 | 13 (8 d-fija) | 0,020 | 0,043 | **d**, inclinación a | fuente de 8 noches en la cumbre (0,14 km), supera el nulo; ASTER Y; tasa plana con el cenit | baja |
| Ollagüe | 24 | 0 | 0 | 24 | 0,036 | 0,186 | **d** | 7 noches a 2,9 km (sólo nulo laxo); ASTER Y (24 K) | baja |
| San José, Parinacota, San Pedro, Taapaca, Osorno, Antuco, Cerro Azul-Quizapú, Mentolat, Mocho-Choshuenco, Yate-Hornopirén, Maca-Cay, Nevado de Longaví, Calbuco, Lonquimay, Michinmahuida, Huequi, Antillanca-Casablanca, Descabezado Grande, Hudson, Sollipulli, Quetrupillán, Tinguiririca, Melimoyu, Tolhuaca, Corcovado-Yanteles, Lanín, Apagado-Hualaihué | 1 a 25 cada uno (287 en total, `salidas\s06_salida.txt`) | 0 | 0 | todas | 0,0075 a 0,0375 (Apagado-Hualaihué 1 de 15) | 0,017 a 0,456 | **d** (compatible con ruido) | sin fuente fija significativa, sin réplica, tasa plana con el cenit, misma tasa que Llaima | media (de que no hay señal demostrable) |
| Fui, Hornopirén, Lautaro, Maipo, Monte Burney, Puntiagudo-Cordón Cenizos, Reclus, Socompa, Yanteles | 0 | | | | | | sin publicadas | 9 a 15 noches de datos (etapa 1, desde fines de noviembre); no evaluables | |

Nota sobre los d del norte con ASTER Y (San Pedro, Parinacota, San José, Lonquimay, Hudson, Calbuco, Descabezado
Grande, Cerro Azul): que ASTER haya visto un rasgo térmico no convierte en real una detección dispersa de hoy; ninguno
muestra fuente fija. Pueden tener calor débil bajo el umbral de nuestra vía; no lo podemos afirmar.

## 6. El día

El día está apagado en los 42 (S220, aprobado el 2026-12-11) y en `data/` no hay ninguna detección diurna de un
preliminar (`salidas\s06_salida.txt`: 36 pasadas con `dayflag` 1, ninguna con detección). La prueba de S220 (tres
semanas, `experiments/_s220_dia42_v2/juicio.json`, resumida en `salidas\s04_salida.txt`) dio 81 alertas diurnas: 4
cercanas (5 km o menos; 3 FALSAS en SWIR y 1 SIN DATO, en Guallatiri a 0,64 km, sin escena) y 77 lejanas (30 FALSAS, 46
SIN DATO, 1 con calor SWIR que no es de un volcán, en Taapaca). De día no hay evidencia de calor volcánico en los
preliminares; tampoco se puede descartar el débil, porque la vara SWIR no está calibrada bajo 2 MW (S220, punto 5).

## 7. Lo que no se pudo determinar, y qué haría falta

1. **Si las d son ruido o calor débil real, una por una.** La estadística dice que como conjunto se comportan como ruido
   (tasa de Llaima, plana con el cenit); no permite descartar una en particular. Haría falta una imagen térmica de alta
   resolución de la misma noche (ASTER, Landsat TIRS, ECOSTRESS) o una visita.
2. **Callaqui y Ollagüe**: falta la posición medida de sus fumarolas para comparar con la fuente fija. Es trabajo de
   geólogo (también recomendado en S172, VS34-05: dar un cráter medido a cada preliminar).
3. **Las 29 d-aisladas de 1 MW o más**: revisarlas una a una con imagen (Sentinel-2 o Landsat del día siguiente) para
   separar incendio, quema o artefacto de borde. Sin FIRMS no se pudo cruzar con incendios.
4. **Un nulo que modele el terreno**: el nulo uniforme descarta el azar, no un contraste de superficie persistente.
   Para Irruputuncu y Guallatiri lo suple la fumarola documentada y la caída con el cenit; para Callaqui no.
5. **Los 10 de la etapa 1**: tienen 15 noches; sin historia de dos años no hay qué clasificar.
6. **Reportes RAV de SERNAGEOMIN 2025 a 2026** para los volcanes con fuente fija: no los revisé.

## 8. Verificador limpio y correcciones

El verificador (Sonnet, esfuerzo alto, contexto limpio con los scripts, los datos y la pregunta, sin este informe)
recalculó con su propio código desde los JSON (`verificador\v01` a `v14`, con sus salidas):

- **Coinciden**: 227.120 records, 223.781 pasadas nocturnas válidas, 624 publicadas, 594 noches-volcán; pasadas, noches
  y publicadas por volcán idénticas; 57 sobre agua (Carrán 21, Maule 36) con su propio porte de `fraccionAgua`;
  Guallatiri 63 noches; Irruputuncu 103 (104 aquí, por la forma de agrupar); misma dependencia con el cenit.
- **Sin errores que cambien cifras.** Debilidades señaladas y qué hice:
  1. *La clase a se heredaba a toda fuente de 3 noches de un volcán significativo* (Guallatiri fuente 3, 6 noches,
     salía a). **Corregido** en `s04_clasificar.py` v2: el nulo se aplica a cada fuente (sus noches deben superar el
     percentil 99 del nulo de su volcán). Guallatiri baja de 69 a 63 a.
  2. *La orilla del lago de Carrán quedaba como d-fija.* **Corregido**: una fuente con agua mediana de 0,5 o más pasa
     entera a c-agua (Carrán: 34 c-agua; antes 21 c-agua y 20 d-fija).
  3. *El nulo de caja es más permisivo que el de disco para Ollagüe y Mocho; con corrección múltiple sólo sobreviven
     cuatro.* Lo dejé como estaba (ninguno de los dos cambia de clase) y lo anoto en 4.1.
  4. *El denominador de réplicas incluye sensores que no pueden ver 0,03 MW.* Cierto; por eso la réplica no se usa para
     decidir (4.3).
  Detalles menores sin efecto: cortes de hora en `s05_aisladas.py` y `dayflag` no filtrado en `s01_extraer.py` (se
  filtra después).
- **Su lectura** (sin ver la mía): Irruputuncu y Guallatiri reales (a); Carrán y Laguna del Maule lagos; Callaqui y
  Ollagüe d con inclinación a a; el resto indistinguible del ruido de Llaima (V375: 3,71 por mil pasadas en los
  preliminares contra 3,51 en Llaima, Fisher p = 0,23, `verificador\VEREDICTO.md`). Fracción probablemente real: 167 de
  624 (27 %). Coincide con la clasificación v2 de este informe (167 a).
- Versión 1 de la clasificación, antes de las correcciones: `salidas\s04_salida_v1.txt` (a 173, d-fija 39, c-agua 57,
  d-aislada 355).

## 9. Archivos

| Script | Qué hace | Salida |
|---|---|---|
| `s01_extraer.py` | JSON a CSV de pasadas y píxeles, predicado de publicación | `salidas\pasadas.csv`, `pixeles.csv`, `resumen_extraccion.txt` |
| `s02_metricas.py` | métricas por publicada y por volcán (réplica, agua, firmas) | `salidas\det_publicadas.csv`, `resumen_volcan.csv`, `s02_salida.txt` |
| `s03_fuentes.py` | fuentes fijas y nulo Monte Carlo (semilla 222) | `salidas\fuentes.csv`, `nulo.csv`, `s03_salida.txt` |
| `s04_clasificar.py` | clases a/c/d, cenit de las fuentes, día de S220 | `salidas\det_publicadas_clasificadas.csv`, `clasificacion_volcan.csv`, `s04_salida.txt` |
| `s05_aisladas.py` | tasas por cenit, hora, mes y familia; forma por clase | `salidas\s05_salida.txt` |
| `s06_totales.py` | cifras de conjunto | `salidas\s06_salida.txt` |

Orden de corrida: `python s01_extraer.py && python s02_metricas.py && python s03_fuentes.py && python s04_clasificar.py && python s05_aisladas.py && python s06_totales.py`
(unos 2 minutos). Los datos están en `datos\` (copia de `origin/main` 713b6df89; no se tocó el repo).
