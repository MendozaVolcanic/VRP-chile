# Perfil experimental: energía radiada y procesos volcánicos (plan para el futuro)

> **Qué es.** Seis preguntas desarrolladas para estudiarlas más adelante. **No se ejecutó el estudio.** No toca
> `pipeline/`, perfiles ni flujos, y no cambia ningún valor publicado. Escrito en S254 (2026-12-30).
>
> **Cómo leer las etiquetas.** **[Publicado]** = lo leí en la página citada. **[Medido]** = sale de nuestros datos o de
> un archivo en disco. **[Hipótesis]** = no está respaldado; hay que probarlo. Las citas van como `[ID, p. N]` de la
> Biblioteca local de PDF (comando `leer ID N`). Son paráfrasis mías
> de la página leída y **no pasaron por el verificador de citas**.

## 1. Resumen en palabras de geólogo

1. **La potencia (MW) es cuánto calor sale en el instante de la pasada. La energía (J) es cuánto salió en total
   durante un período.** La potencia sirve para decir "hoy está más caliente". La energía sirve para hablar de cuánto
   magma hizo falta.
2. **Antes de estudiar la energía hay que definir cómo se calcula.** Con los mismos datos de 2026, tres formas
   razonables de sumar dan resultados que en Villarrica difieren unas 12 veces (§3.1). Es el primer trabajo.
3. **Lo que vemos es la parte caliente y expuesta.** El método del infrarrojo medio no ve el calor difuso de unos pocos
   grados sobre el entorno. Un sistema puede estar ganando calor en profundidad sin que nuestra serie se mueva.
4. **Hay literatura buena para partir**, sobre todo del grupo de MIROVA, y ya nombra a volcanes nuestros: Villarrica,
   Nevados de Chillán, Llaima, Láscar, Puyehue-Cordón Caulle, Chaitén y Planchón-Peteroa.
5. **El riesgo principal es ver patrones que son del satélite y no del volcán**: cambia el número de sensores, el ángulo
   de vista, la nubosidad y la estación.

## 2. Preguntas afinadas

| N° | Tema | Pregunta que se puede contestar |
|---|---|---|
| P1 | Energía y potencia | ¿En qué períodos y volcanes la energía radiada cuenta una historia distinta que la potencia máxima, y cuánto depende eso de cómo se integra? |
| P2 | Patrones | ¿Hay tendencias, escalones o repeticiones en la serie que sobrevivan a descontar pasadas, ángulo, nubes y estación? |
| P3 | Profundidad de la fuente | ¿Qué combinación de extensión, temperatura, duración y ubicación distingue magma expuesto, intrusión somera y calentamiento difuso, y cuáles de esas podemos medir? |
| P4 | Antecedentes | ¿Qué está establecido, en qué volcanes, con qué sensor y con qué error? (§3) |
| P5 | Firma de cada proceso | ¿Se pueden separar lago de lava o cráter abierto, domo, colada, campo fumarólico y lago cratérico usando sólo la serie satelital, sin saber de antemano cuál es cuál? |
| P6 | Afinar las preguntas | §6 |

## 3. Qué se sabe

### 3.1 Energía frente a potencia (P1)

- **[Publicado]** La energía radiada (VRE) es la integral de la potencia en el tiempo. La forma clásica es integrar por
  trapecios entre medidas consecutivas, después de descartar escenas con nubes o pluma, y el error estimado es ±50 %
  `[j.jvolgeores.2012.09.005, p. 8]`.
- **[Publicado]** La base MIROVA 2000-2019 no pudo revisar cada imagen y usa dos métodos semanales: el promedio de la
  potencia de la semana por 7 días (tiende a quedar corto) y el mismo quitando antes los mínimos locales (puede quedar
  largo) `[feart-11-1240107, p. 4]`.
- **[Publicado]** Para coladas y domos, energía dividida por volumen emitido (densidad radiante) baja al subir la
  sílice. Ajuste de 2013: básicas 1 a 4 × 10⁸ J/m³, intermedias 1,5 a 9 × 10⁷, ácidas 0,2 a 1 × 10⁷, con ±50 %
  `[j.jvolgeores.2012.09.005, p. 1]`. Dividiendo la potencia por ese factor se estima la tasa de emisión de lava
  `[sp426.5, p. 15]`.
- **[Publicado]** Algunos volcanes de conducto abierto radian mucho más calor que el que explica la lava emitida
  (**radiación en exceso**). Pasa en lagos de lava como Nyiragongo, Erta Ale y Ambrym `[feart-11-1240107, p. 12]` y en
  domos andesíticos como Popocatépetl, Sabancaya, Nevado del Ruiz y **Nevados de Chillán**. En las erupciones ácidas de
  **Puyehue-Cordón Caulle** y **Chaitén** no se ve exceso `[feart-11-1240107, p. 13]`. La causa propuesta es convección
  somera de magma, paso de gases por un conducto permeable, o ambas.
- **[Medido]** El tablero hoy suma **cada pasada nocturna con detección por 6 horas** (`frontend/index.html`, bloque
  «VRE»). En una reproducción aproximada, con hasta 8 pasadas detectadas en una noche en Láscar y en Puyehue-Cordón Caulle, una noche puede quedar
  contada como 48 horas. Y las noches sin detección valen cero.
- **[Medido]** Tres formas de sumar, 2026, cumbre y de noche (script en el anexo; es una aproximación al tablero, que
  aplica más filtros):

| Volcán | Pasadas con detección | A: cada pasada × 6 h | B: promedio semanal × 7 días | C: promedio de la noche × 24 h |
|---|---|---|---|---|
| Láscar | 1.050 | 22.897 GJ | 21.146 GJ | 18.554 GJ |
| Isluga | 597 | 3.124 GJ | 7.274 GJ | 5.843 GJ |
| Puyehue-Cordón Caulle | 678 | 7.404 GJ | 14.286 GJ | 7.246 GJ |
| Villarrica | 60 | 616 GJ | 7.444 GJ | 1.837 GJ |

  Ninguna es "la verdadera". B rellena los días sin detección con el promedio de los días con detección; C los deja en
  cero. La distancia entre ambas mide lo que no sabemos cuando no hay dato (nube o volcán apagado).
- **[Medido]** El número de sensores cambió dentro de nuestra serie: en Láscar la última pasada de VIIRS S-NPP es del
  2026-11-01 y la de MODIS Terra del 2026-12-01. Cualquier suma por pasada cambia sola con eso.

### 3.2 Patrones y procesos (P2 y P5)

- **[Publicado]** Antes de erupciones VEI 3 o mayores, sólo una minoría de volcanes (6 a 8 % en ese análisis preliminar)
  muestra inquietud térmica detectable por MIROVA `[Thermal_Remote_Sensing_for_Global_Volcano_Monitori, p. 11]`.
  Los autores proponen que la posibilidad de ver precursores puede depender de qué tan abierto está el sistema
  somero `[Thermal_Remote_Sensing_for_Global_Volcano_Monitori, p. 13]`.
- **[Publicado]** Cuando sí aparece, la forma cambia con el proceso `[ídem, p. 11 a 13]`:

| Proceso | Cómo se vio en la serie | Caso |
|---|---|---|
| Desarrollo de campo fumarólico | Anomalía muy baja (< 1 MW) que aparece gradualmente, unos 860 días antes | Sabancaya |
| Ruptura del sistema hidrotermal junto a lago ácido | Campo fumarólico que crece unos 376 días antes; puede **bajar** si el sistema se sella | Santa Ana |
| Ascenso de la columna magmática | Aumento claro en el cráter central tras un período de calma | **Llaima** |
| Aumento de la tasa de extrusión de un domo | Semanas de alza antes de explosiones mayores | Bezymianny |
| Apertura brusca del conducto | Una anomalía débil 2 días antes | Tinakula |

- **[Publicado]** En coladas, la tasa de emisión suele decaer en forma exponencial y eso permite proyectar el final de
  la erupción `[Thermal_Remote_Sensing_for_Global_Volcano_Monitori, p. 13]`.
- **[Publicado]** En Stromboli la potencia forma dos poblaciones: actividad estromboliana (promedio cercano a 9 MW,
  98 % bajo 50 MW) y efusiva (promedio cercano a 186 MW). El corte de unos 50 MW es **de Stromboli**, no universal
  `[coppola2012_jvgr_stromboli_10.1016-j.jvolgeores.2011.12.001, p. 7]`.
- **[Publicado]** Lagos de lava: en los chicos, calor y SO₂ suben y bajan juntos a largo plazo; en los grandes parecen
  ir al revés `[feart-11-1040199, p. 1]`. **Villarrica** tiene la variabilidad diaria de potencia más alta del grupo
  estudiado, por nubes y probablemente también por burbujas grandes y costras que se forman y colapsan
  `[feart-11-1040199, p. 8]`.
- **[Publicado]** En **Villarrica**, series de alta frecuencia de SO₂, composición de pluma, térmica y video no mostraron
  una periodicidad estable `[Moussallam_2016_Sustaining_persistent_lava_lakes_VIllarrica, p. 1]`. Es otra escala de
  tiempo que la nuestra (pasadas, no segundos). Los ciclos anuales de calor y gas sí siguen la presencia del lago
  `[JGR_Solid_Earth_-_2018_-_Reath_-_Thermal_Deformation_and_Degassing_Remote_Sensing_Time_Series_CE_2000_2017_at_the_47, p. 12]`.
- **[Publicado]** En **Láscar**, antes de la explosión freática de 2015 hubo SO₂ y anomalías térmicas, con lluvia previa
  como disparador propuesto, y después apareció una fractura caliente en el cráter
  `[Gaete_2020_Lascar_ExplosionFreatica, p. 1]`. La baja térmica de los meses anteriores se interpretó como vía de
  fluidos obstruida `[ídem, p. 16]`.
- **[Publicado]** En **Planchón-Peteroa**, el flujo de calor de los lagos cratéricos (Landsat 1984-2020) responde sobre
  todo a la actividad volcánica, con efecto estacional de corto plazo, y la actividad migra entre lagos
  `[feart-09-722056, p. 1]`.

### 3.3 Fuente superficial y profunda (P3)

- **[Publicado]** El infrarrojo medio (lo que usamos) mide las superficies calientes; la ecuación vale para fuentes de
  600 a 1500 K y es casi insensible al calor difuso de pocos grados sobre el fondo. Con MODIS de 1 km se ve desde
  cerca de 1 MW `[feart-11-1240107, p. 4]`.
- **[Publicado]** Para fumarolas y lagos bajo unos 600 K conviene el infrarrojo térmico; hay un método de una banda
  (VRPTIR) con ±35 %, validado en lagos y campos fumarólicos `[Geophysical_Research_Letters_-_2025_-_Aveni_-_Volcanic_Radiative_Power_Retrieval_From_ModeratetoLowTemperature_Features, p. 1]`.
- **[Publicado]** En Vulcano, el calor difuso del suelo (9 MW) fue mucho mayor que el de las bocas fumarólicas (1 MW),
  medido con terreno y ASTER `[Geophysical_Research_Letters_-_2019_-_Mannini_-_Combining_Ground_and_ASTERBased_Thermal_Measurements_to_Constrain, p. 1]`.
- **[Publicado]** Cinco volcanes, entre ellos Calbuco, mostraron antes de erupcionar un calentamiento sutil (hasta cerca
  de 1 °C de mediana), de años y sobre decenas de km², en la banda térmica de MODIS. Los autores lo atribuyen a más
  actividad hidrotermal subterránea, alimentada por desgasificación difusa `[s41561-021-00705-4, p. 1 y 3]`. El
  método usa la imagen cruda de la banda 31, no el producto de potencia.
- **[Publicado]** En Sabancaya, los dos modelos de desgasificación en exceso se diferencian térmicamente en la
  **profundidad a la que convecta el magma** y, por lo tanto, en el largo del tapón permeable que el gas atraviesa.
  Al subir la convección, crece la celda que desgasifica, se acorta el tapón y aumentan calor y gas
  `[s00445-022-01523-1, p. 14 y 15]`.
- **[Publicado]** En Santa Ana, una intrusión muy somera produjo anomalías en el campo fumarólico sin que llegara magma
  a la superficie `[laiolo2017, p. 1]`; el autosellado puede cortar el paso de calor y gas y acumular presión
  `[laiolo2017, p. 7]`.

**Cómo se vería en superficie** (la columna de la derecha dice si la podemos medir hoy):

| Situación | Extensión y temperatura | Tiempo | ¿La vemos? | Estado |
|---|---|---|---|---|
| Magma expuesto (lago, cráter incandescente, colada, domo activo) | Chica y muy caliente, en el vent | Cambia de un día a otro | Sí | [Publicado] §3.2 |
| Fumarolas calientes sobre intrusión somera | Chica, caliente, en cráter o flanco | Meses; puede bajar por sellado | Parcial, cerca del umbral | [Publicado] Santa Ana |
| Sistema hidrotermal calentado desde abajo | Grande (km²) y tibia | Años | **No** con potencia del infrarrojo medio | [Publicado] Girona; que no la vemos se deduce de `[feart-11-1240107, p. 4]` |
| Fuente profunda sin vía permeable | Puede no tener señal térmica | No se sabe | No | [Hipótesis] |

**[Hipótesis]** La conducción por roca es lenta y el gas que circula es rápido, así que un cambio brusco en superficie
apuntaría a transporte por fluidos o magma cerca, no a calentamiento conductivo desde hondo. No abrí una fuente que dé
los tiempos; para eso falta leer Stevenson (1993), *Physical models of fumarolic flow*, JVGR 57:139-156, DOI
10.1016/0377-0273(93)90009-G (verifiqué la referencia en Crossref; **no leí el artículo**).

**Importante:** de un dato térmico **no se despeja una profundidad**. Lo máximo es decir qué escenarios son
compatibles, y se necesita sismicidad, deformación o gases para separarlos.

### 3.4 Domos y procesos ya vistos con estos sensores (agregado 2026-12-31)

- **[Publicado]** **Nevados de Chillán 2008**: una efusión dacítica de unos 1,4 millones de m³ pasó inadvertida y se
  reconstruyó después con MODIS (inicio 17 de enero, fases de alza y baja, energía 6 ± 1,4 × 10¹³ J, densidad radiante
  4,3 × 10⁷ J/m³) `[Coppola_2016_The_2008_silent_eruption, p. 1 y 6]`.
- **[Publicado]** **Nevados de Chillán 2015-2020**: el domo apareció en superficie el 17 de diciembre de 2017, a tasas
  muy bajas, y sin deformación asociada; las coladas de 2019 sí vinieron con inflación
  `[Cardona_2021_Volcanic_activity_accompanying_the, p. 1 y 15]`.
- **[Medido]** En el archivo MIROVA (de noche, VIIRS 375 m, hasta 5 km) no hay detecciones en octubre ni noviembre de
  2017; aparecen el 5 de diciembre (0,27 MW) y el 14 (0,05 MW), 1,28 MW el 17, y desde el 20 son casi diarias. MODIS
  marca por primera vez ese mes el 21 y sólo 3 veces. **Lectura:** se vio la salida del domo, con un aviso débil de
  unos 12 días que habría sido difícil de distinguir del ruido (fuera de los 5 km hay 1 a 3 detecciones al mes). No
  revisé la nubosidad.
- **[Publicado]** **Láscar 2013-2021**: tres ciclos de unos 2,5 años en que el calor baja lentamente, ocurre una
  explosión menor y el calor reaparece. Se interpreta como sellado y reapertura de la parte somera del conducto. Con
  MODIS no se ve alza previa; con Sentinel-2 hubo un leve aumento de píxeles calientes días antes del evento de
  noviembre de 2018 `[THESIS_MASSIMETTI, p. 144 y 145]`.
- **[Publicado]** En Sabancaya, Shiveluch y Láscar, combinar MODIS y VIIRS con imágenes de 20 a 30 m permitió ubicar
  dónde crece o cambia el domo `[THESIS_MASSIMETTI, p. 156]`.

**Respuesta corta a «¿se puede ver un domo incipiente?»:** se puede ver **cuando el material caliente llega cerca de la
superficie**, y para domos chicos hace falta VIIRS 375 m. No alcanza para anticiparlo por sí solo ni para saber que es un
domo: un lago, una boca incandescente o una fumarola caliente dan la misma señal. Para decir «domo» hace falta una imagen
(SWIR de 20 a 30 m, radar u óptico de alta resolución).

**H8 [Hipótesis].** En nuestros volcanes, la aparición de detecciones VIIRS 375 m repetidas en el cráter, donde antes no
había, marca la llegada de material caliente. **Se refuta** si la misma señal aparece con igual frecuencia en períodos
sin cambios o no aparece en los episodios conocidos. **Datos:** archivo MIROVA 2012-2025 en Chillán; la regla (cuántas
detecciones, en cuántos días) se fija con un período y se prueba en otro.

### 3.5 Alta resolución: pruebas hechas el 2026-12-31 (`experiments/_s254_ideas/RESULTADOS.md`)

- **[Medido]** Chillán a 20 m no mostró calor en los dos meses previos al domo de 2017; el primer píxel marcado es del
  2018-01-01, después de VIIRS. Hubo un punto caliente aislado el 2017-01-06.
- **[Medido]** En Tupungatito el térmico diurno de Landsat **no sirve**: todo el roquerío resalta frente al glaciar.
- **Consecuencia para H8:** en este caso la alta resolución no adelantó a VIIRS; sirve para ubicar y confirmar.

**Utilidad para el monitoreo** (`experiments/_s254_ideas/RESULTADOS_UTILIDAD.md`): con 1 MW o más la alta resolución
suele ubicar el calor en Chillán, Láscar y Villarrica; no adelantó a VIIRS en ninguna de seis reapariciones.

**Propuesta pendiente: la imagen de 20 m junto a cada noche con alerta.** El código está en la rama `s254-alta-res`
(PR #1553, cerrado sin mergear). No va en la vista principal, que se mantiene como réplica de MIROVA; si se retoma, va en
otra página, y mostrando sólo cuando hay calor para que nunca parezca desmentir una alerta.

## 4. Hipótesis y cómo refutarlas

Los umbrales de decisión se fijan **antes** de mirar los resultados.

| N° | Hipótesis | Predicción que se prueba | La refuta | Explicación rival | Datos |
|---|---|---|---|---|---|
| H1 | La energía mensual y la potencia máxima mensual ordenan distinto los períodos | Correlación de rango entre ambas, por volcán, claramente menor que 1 | Correlación alta en todos los volcanes con los tres métodos de §3.1 | Los meses difieren sólo por cuántas pasadas hubo | Serie propia 2025-2026 |
| H2 | Nevados de Chillán sigue con radiación en exceso | Energía / densidad radiante intermedia da mucho más volumen que el observado | Ambos volúmenes compatibles dentro del ±50 % | Volumen emitido subestimado; calor de la ceniza | Serie + volúmenes de informes (no están en el repo) |
| H3 | En Villarrica, calor y SO₂ se mueven juntos (lago chico) | Correlación mensual positiva | Nula o negativa en años con ambos registros | Nubes afectan a los dos a la vez | Serie + SO₂ de DOAS (pedir a OVDAS) |
| H4 | Antes de cambios eruptivos hay alza gradual de potencia o de número de píxeles | Alza detectable en las ventanas previas y no en ventanas de calma | La misma alza aparece en calma con igual frecuencia, o no aparece antes | Estación, cambio de sensor, incendios | Archivo MIROVA 2000-2025 |
| H5 | La estadística de la serie separa procesos (persistencia, distribución de potencia, número de píxeles, posición) | Una clasificación sin etiquetas agrupa volcanes como lo haría un geólogo | Agrupa por altitud, latitud o nubosidad | El ambiente manda sobre el proceso | Archivo MIROVA; serie propia |
| H6 | Hay períodos repetidos de origen volcánico | El período aparece en la potencia y **no** en el número de pasadas, el ángulo ni la temperatura de fondo | El mismo período está en esas variables de control | Ciclo orbital del satélite, estación, nubes | Ambos |
| H7 | Un calentamiento difuso precede a cambios en algún volcán nuestro | Tendencia en banda térmica sobre km² no explicada por el clima | No hay tendencia, o los volcanes de control la tienen igual | Sequía, nieve, deriva del instrumento | **No tenemos**: hay que bajar banda 31 de años. Estudio aparte |

H2 y H3 necesitan datos de fuera. H7 es cara y va al final.

### Datos nuestros que sirven

| Dato | Qué trae | Cuidado |
|---|---|---|
| `data/mirova_equivalent/<volcán>.json`, 11 volcanes, 2025-02-15 a hoy | Potencia por pasada, píxeles, posición, ángulos, temperatura de fondo | Corta para tendencias; los sensores cambian |
| `data/historia_34/` | Volcanes fuera de los 11 | Revisar cobertura antes de usar |
| Archivo MIROVA v2.5 (`D:\claude\vrp-chile\vrp-trabajo\temporales\s230\swir_nhi\osf\VRP_GLOBAL_ARCHIVE_2025.csv`, sha256 `0863c240...`) | **10 de los 11** (falta Tupungatito): de 741 filas (Llaima) a 10.028 (Láscar), hasta diciembre de 2025 | Sin revisión manual en la versión 2.5 y con cortes mínimos por sensor (ver `BIBLIOGRAPHY_SYNTHESIS.md`, entrada SciData). Hay máximos de decenas de miles de MW en Villarrica, Llaima y Lastarria: **revisar qué son antes de usarlos**. Está en una carpeta temporal: conviene guardarlo en un lugar estable |

La primera fila de cada volcán en ese archivo va de 2000 a 2012 según el caso. No sé si antes no hubo detecciones o si
el volcán entró más tarde al sistema: confirmarlo antes de hablar de "calma".

## 5. Límites: lo que un sensor térmico no puede ver

- **Profundidad.** Ve la piel. La profundidad es interpretación.
- **Calor difuso y tibio.** El infrarrojo medio casi no lo registra (§3.3).
- **El total del calor.** La potencia radiada no incluye vapor, convección ni conducción.
- **Lo que tapan las nubes, la pluma o la nieve.** "Sin detección" no es "apagado".
- **Lo que pasa entre pasadas.** Un pulso corto puede perderse entero.
- **Qué parte del píxel está caliente.** En 375 m o 1 km, una boca muy caliente y chica se puede confundir con un área
  mayor más tibia.
- **Composición y volumen** por sí solos: el factor de conversión se elige suponiendo la composición.
- **De día**, el Sol contamina el infrarrojo medio: el estudio va con noches.
- **Origen de la anomalía.** Incendios u otras fuentes calientes pueden entrar en la serie.
- **Señales débiles.** Nuestro perfil de paridad copia el corte de MIROVA; lo que queda bajo él no está.

## 6. Cómo mejorar las preguntas (P6)

1. **Partir por el método.** Antes de P1 a P5: elegir y escribir cómo se integra la energía, con su banda de
   incertidumbre (por ejemplo, el rango entre B y C de §3.1) y con la cobertura de nubes declarada.
2. **Cambiar "¿hay patrones?" por una señal concreta**: "¿sube la potencia nocturna de Villarrica en los meses previos a
   un cambio registrado por OVDAS?". Sin fecha, ventana y umbral no se puede contestar que no.
3. **Cambiar "profunda o superficial" por escenarios** y qué dato extra separa cada par (sismicidad, InSAR, SO₂, CO₂).
4. **Elegir tres volcanes de contraste** en vez de once: Villarrica (conducto abierto), Nevados de Chillán (domo) y
   Lastarria o Láscar (fumarólico).
5. **Agregar controles**: un punto sin volcán a altitud parecida, para saber cuánto "patrón" produce el método solo.
6. **Separar lo que se descubre de lo que se confirma**: explorar en 2000-2019 y confirmar en 2020-2026, sin mirar el
   segundo tramo antes.
7. **Preguntas que faltaban**: ¿qué fracción de las noches no tuvimos dato útil y cómo afecta la energía?, ¿cuánto
   cambia la energía al pasar de MODIS a VIIRS?, ¿qué decisión de alerta cambiaría si tuviéramos la respuesta?

**Lo que le falta a la revisión.** Busqué en la Biblioteca local (586 archivos en la carpeta de PDF) con seis consultas y leí las
páginas citadas; hice dos búsquedas en la web el 2026-12-30. En la segunda pasada (§3.4) apareció la ciclicidad de Láscar; no
encontré un análisis espectral de series de potencia ni uno que dé tiempos de respuesta térmica según la profundidad. Eso **no** significa
que no existan. Sin leer: Stevenson (1993) y el trabajo de Stromboli sobre cambios de régimen más allá de su
introducción `[s00445-025-01932-y, p. 2]`.

**Follow-up visto de paso (no se tocó):** la cifra «Energía emitida en el período (VRE)» del tablero suma por pasada
(§3.1). Merece revisarse aparte del estudio, porque ya está publicada.

## 7. Prompt para la sesión futura

Lanzar en una sesión nueva, con esfuerzo alto. Antes, confirma la pregunta que se va a ejecutar.

```text
Proyecto VRP Chile (repositorio público). Vas a ejecutar la primera etapa de un estudio ya planificado:
docs/IDEAS_EXPERIMENTAL_energia_y_procesos.md. Léelo completo. Esto es trabajo de laboratorio del perfil experimental:
no cambia detección ni nada publicado.

Para qué: saber si la energía radiada aporta algo que la potencia no muestra para vigilar volcanes, antes de invertir en
preguntas más grandes. Lo lee un geólogo de un observatorio volcanológico.

Etapa 1 (sólo esto):
a) Definir cómo se integra la energía. Comparar trapecios con filtro de nubes, promedio semanal y promedio nocturno,
   contando las noches sin dato útil aparte de las noches sin anomalía.
b) Probar H1 en Villarrica, Nevados de Chillán y Láscar.
c) Entregar un informe con la recomendación y lo que no se pudo saber.

Antes de calcular, escribe en el informe el criterio que refuta H1, con sus umbrales, y súbelo en un commit. Después
calcula. Todo número sale de un script guardado en experiments/, ninguno copiado a mano.

Reglas que valen para este encargo, con su razón:
- No edites pipeline/, perfiles, flujos ni frontend/: es laboratorio y el tablero está en uso.
- Los datos crudos y data/mirova_equivalent/ son de sólo lectura: los escribe un proceso automático.
- No descargues nada de NASA: la cuenta la usa el proceso operativo.
- Trabaja en un worktree disperso propio y en una rama nueva: hay otras sesiones en la carpeta principal.
- El repositorio es público: sin citas ni comentarios de personas.
- Puedes leer cualquier archivo, correr y repetir tus scripts y hacer commit y push de tu rama sin preguntar. El PR
  queda en borrador, sin merge.
- No necesitas subagentes.

# Finishing work
Please avoid stopping while you still owe work the user asked for. Be persistent and do not stop unless needed. You may
meet ordinary obstacles like errors, timeouts or empty results. Diagnose them and work through them. If something is
deliberately off limits (a rule above), leave it alone and say plainly what you found.

# Communicating clearly
Write for an intelligent but low-context reader. Put the key points first. Use plain words and full sentences. Do not
use abbreviations you made up during the work.
Escribe en español de Chile, con tú, sin guiones largos ni medios (son marca de texto generado) y con rutas absolutas.
Explica primero el fenómeno físico, después el método y al final los números.
```

## Anexo: script de la tabla de §3.1

Correr desde la raíz del repositorio. Resultados obtenidos sobre `origin/main` en `4400ef3c3`.

```python
import json, collections, datetime as dt
for v in ['Lascar', 'Isluga', 'PuyehueCordonCaulle', 'Villarrica']:
    R = json.load(open(f'data/mirova_equivalent/{v}.json', encoding='utf-8'))['records']
    n = []
    for x in R:
        p = (x.get('primary_cluster') or {}).get('vrp_mw') or 0
        if (x['datetime_utc'][:4] == '2026' and (x.get('solar_zenith_deg') or 0) > 90
                and x.get('distance_class') == 'summit' and p > 0):
            n.append((dt.date.fromisoformat(x['datetime_utc'][:10]), p))
    noche, sem = collections.defaultdict(list), collections.defaultdict(list)
    for d, p in n:
        noche[d].append(p)
        sem[d.isocalendar()[:2]].append(p)
    a = sum(p * 6 for d, p in n) * 3.6                      # MW x h x 3.6 = GJ
    b = sum(sum(l) / len(l) * 168 for l in sem.values()) * 3.6
    c = sum(sum(l) / len(l) * 24 for l in noche.values()) * 3.6
    print(v, len(n), len(noche), len(sem), round(a), round(b), round(c))
```
