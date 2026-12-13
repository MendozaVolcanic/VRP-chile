# Métodos satelitales para detectar anomalías térmicas volcánicas y medir su potencia: estudio comparativo para Chile

Estudio S223, 2026-12-13. Pregunta: ¿es el método de MIROVA el mejor para los volcanes chilenos, o hay otros igual de
aceptables, y dónde convendría complementarlo en el perfil experimental de VRP Chile?

## 0. Respuesta corta

1. **Para lo que hoy publica VRP Chile (calor de alta temperatura, de noche, cada pocas horas, con potencia en MW),
   MIROVA sigue siendo la mejor opción disponible y la que tiene la comparación publicada más amplia en los Andes
   (contra ASTER en decenas de volcanes latinoamericanos; Reath et al. 2019a y b).** Su detector
   híbrido (índice espectral NTI más contraste espacial con los vecinos) ve fuentes más débiles que el umbral fijo de
   MODVOLC y que los productos de fuego de NASA, sin necesitar el archivo histórico que pide un método temporal
   (§3.1 a §3.5), y su potencia (VRP MIR de Wooster) es la misma física que la FRP de NASA, con los mismos
   coeficientes (§4.1, §4.2). Lo usan entre 15 (Pritchard et al. 2022, p. PDF 28) y 17 observatorios o instituciones
   (Coppola et al. 2020, p. 2 y 6) y, contra la tabla de
   MIROVA, nuestra réplica acierta entre 94 y 98 % de sus alertas según el sensor, sin perder ninguna protegida (§6).
2. **MIROVA no ve, por física, el calor bajo unos 600 K** (lagos de cráter, fumarolas, domos tibios, coladas
   viejas) y de día ve mucho menos (en VIIRS, alertas en 20 % de las pasadas diurnas contra 51 % de las
   nocturnas; Campus et al. 2022, p. 17). Eso no es un defecto del port: es el límite declarado del método MIR
   (§4.1). En Latinoamérica, 46 de 88 volcanes con calor visible para ASTER nunca alcanzan una temperatura detectable
   por sensores de clase MODIS (Reath et al. 2019a, p. PDF 1). Ahí está el espacio para el perfil experimental.
3. **Vale la pena agregar en experimental**, por orden: (a) TIRVolcH y la VRP TIR sobre VIIRS I5 nocturno, del mismo
   grupo MIROVA, para el calor de baja temperatura; (b) la capa SWIR diurna ya iniciada (Sentinel-2 y Landsat) como
   localizador y vara independiente de lo caliente; (c) una medición del ruido de la Anomalía Magnética del Atlántico
   Sur sobre VIIRS I4 nocturno, que cubre Chile y que ningún documento del proyecto ha medido. Con menor prioridad:
   (d) una referencia temporal por píxel tipo RST sobre la historia que ya tenemos y (e) la tendencia de largo plazo
   de Girona et al. (2021) para unrest lento.
4. **No vale la pena** como detector propio: el NTI de umbral fijo (MODVOLC), los productos de fuego (FIRMS) como
   fuente de alertas, el NHI como compuerta, el método de dos componentes de Dozier como medida operacional y el
   aprendizaje automático publicado hasta hoy (validación débil y no independiente por volcán). Algunos sirven como
   contraste (FRP de NASA para la magnitud, NHI como panel), no como detector.
5. **SIN DATO** en puntos que pesan: ningún método alternativo fue validado en volcanes chilenos con cifras de
   omisión y comisión salvo Massimetti et al. (2020) en Villarrica y Láscar; TIRVolcH y la VRP TIR no tienen casos
   chilenos; el costo en dinero de operar cualquiera de estos sistemas no aparece en ninguna fuente leída; HOTVOLC,
   Dozier 1981 y los artículos fundadores de RST (Pergola et al. 2004; Marchese et al. 2011) no se pudieron leer
   (acceso cerrado).

## 1. Alcance, fuentes y cómo leer las citas

- **Sólo fuentes leídas.** Cada afirmación lleva autor, año y página. Las notas de lectura con la cita textual en
  inglés de cada página, la verificación de DOI contra Crossref (2026-12-13) y los informes de verificación quedan
  fuera del repo, en la carpeta de trabajo de S223 (`estudio_metodos\notas\`, `doi_crossref.txt`), porque copian
  pasajes de artículos con derechos de terceros. Dos
  verificadores independientes (Sonnet, contexto limpio) cotejaron 346 afirmaciones contra las fuentes
  (informes `VERIFICACION_PARTE1.md` y `VERIFICACION_PARTE2.md`, fuera del repo); este texto ya incorpora sus
  correcciones.
- **Páginas.** «p. PDF N» es la hoja del archivo (1 = primera hoja). Para el capítulo de Coppola (2025) se usa la
  página del libro (325 a 364); para Coppola et al. (2016) se da hoja y página de revista (p. PDF 9 / 189); para los
  artículos MDPI y Frontiers la hoja coincide con la página del artículo. Giglio et al. (2016) se leyó como manuscrito
  de autor sin paginación y se cita por sección (§).
- **Lo que no se leyó** se dice: Dozier (1981), Pergola et al. (2004), Marchese et al. (2011), Pergola et al. (2015)
  y Gouhier et al. (2016, HOTVOLC) son de acceso cerrado; de HOTVOLC sólo se leyó el resumen que trae Crossref. Lo que
  se dice de ellos sale de fuentes secundarias leídas, y se marca así.
- **Escuelas.** MIROVA es Torino, Firenze y Sapienza. INGV Catania (Di Bella, Corradino, Cariello, Torrisi, Amato) y
  CNR-IMAA Potenza con la Universidad de Basilicata (Pergola, Marchese, Genzano, Filizzola, Falconieri, Lacava) son
  otras escuelas: sus resultados se
  citan como comparación, no como autoridad sobre MIROVA (regla A9 del proyecto).
- **Evidencia local.** Donde VRP Chile ya midió algo, se cita el documento del repo con su línea (rama `origin/main`
  salvo `tasks/`, que vive en `origin/loop/activo`). Algunas cifras recientes sólo tienen respaldo en carpetas fuera
  del repo (`D:\vrp-trabajo\temporales\`), y se marcan así.

## 2. El fenómeno: qué ve un satélite de una fuente caliente

**Un foco volcánico casi siempre es mucho más chico que el píxel.** Lo que el satélite mide es la radiancia
promediada sobre el píxel: una mezcla de un poco de superficie muy caliente y mucho fondo frío. Esa mezcla responde
muy distinto según la longitud de onda, porque la emisión de un cuerpo caliente se corre a longitudes de onda cortas
(ley de Wien: el máximo de emisión está en 2,28 µm a 1.000 °C, 3,75 µm a 500 °C y 9,89 µm a 20 °C; Steffke y Harris
2011, p. PDF 2). El ejemplo clásico: lava a 850 K en el 0,05 % de un píxel de 1 km sube la emisión a 11 µm sólo en
1 %, pero a 4 µm en más de 200 % (Wright et al. 2002, p. PDF 2). Por eso el infrarrojo medio (MIR, 3,7 a 4 µm) es la
banda clásica para detectar y el infrarrojo térmico (TIR, 11 a 12 µm) sirve de referencia del fondo.

**La banda elegida decide qué temperatura se ve.** Tras emplazarse una colada, su radiancia en el infrarrojo de onda
corta (SWIR, 1,6 a 2,2 µm) cae a 0,1 a 1 % en menos de una hora, la del MIR en 6 a 24 horas y la del TIR en 200 a 600
horas, según un modelo de enfriamiento de coladas pahoehoe; la temperatura mínima detectable baja del SWIR al TIR
(Coppola 2025, p. 332 y 333). Consecuencia práctica:

- **SWIR** (Sentinel-2, Landsat, 20 a 30 m): sólo ve lo muy caliente (cientos de grados), pero con mucho detalle
  espacial; de día está contaminado por el reflejo del sol (Marchese et al. 2019, p. 6).
- **MIR** (MODIS, VIIRS, 375 m a 1 km): ve lo caliente (sobre unos 600 K) aunque ocupe una fracción mínima del píxel;
  es la base de MIROVA, MODVOLC y los productos de fuego.
- **TIR** (VIIRS I5, ASTER, Landsat TIRS): ve lo tibio (fumarolas, lagos, domos que se enfrían), con sensibilidad de
  fracciones de grado (0,5 K sobre el fondo en TIRVolcH), pero de día lo contamina el sol y de noche los bordes
  de nube son su principal fuente de falsas alarmas (Aveni et al. 2024, p. 1, 3 y 12).

**Tres errores sistemáticos que comparten todos los métodos:** las nubes y las plumas (atenúan o tapan la señal); la
geometría de observación (a ángulo cenital alto el píxel crece y los cráteres profundos quedan ocultos); y la
saturación del detector sobre fuentes intensas (el sensor llega a su cuenta máxima y la radiancia real queda sin
medir). Se tratan en §5.

## 3. Métodos de detección

La clasificación aceptada agrupa los algoritmos por cómo fijan el umbral: fijo (espectral), contextual (espacial),
temporal e híbrido (Steffke y Harris 2011, p. PDF 1, 4 y 8; Coppola 2025, p. 335). A eso se suman los algoritmos de fuego
de NASA, los de alta resolución SWIR y los de aprendizaje automático.

### 3.1 Umbral fijo: MODVOLC y el NTI

- **Principio físico.** El NTI normaliza la diferencia entre radiancia MIR y TIR por su suma:
  NTI = (L22 − L32)/(L22 + L32), con la banda 21 si la 22 satura (Wright et al. 2002, p. PDF 6 y 12). Un foco
  sub-píxel sube mucho el MIR y poco el TIR, y el índice crece. Normalizar evita confundir lava con nube fría, que la
  resta simple no separa (p. PDF 4). Umbral global nocturno: −0,80 (p. PDF 10).
- **Por qué es tan simple.** Se diseñó como operación píxel a píxel con no más de ocho operaciones matemáticas y cinco
  bandas, para correr dentro del sistema de NASA (p. PDF 3).
- **Ventajas.** Global, barato, casi sin falsas alarmas: en Augustine, menos de 0,1 % de falsas sobre 528 imágenes
  MODIS (Steffke y Harris 2011, p. PDF 14); sus falsas fueron errores de geolocalización (p. PDF 18).
- **Desventajas.** Pierde lo débil, por diseño: los autores renuncian explícitamente a los focos de baja intensidad
  para eliminar falsas alarmas (Wright et al. 2002, p. PDF 20). Un umbral de −0,84 que habría visto los dos lagos de
  lava del Erebus daría más de 100.000 alertas en Erta Ale (p. PDF 7 y 10). Un respiradero de 4 m a 950 °C da NTI
  −0,92, bajo el umbral (Steffke y Harris 2011, p. PDF 20). El NTI depende del fondo (geografía, estación), y una
  variación del fondo puede cambiar 50 % el NTI de un mismo lago de lava, así que no sirve para cuantificar
  (Wright et al. 2002, p. PDF 10 y 11).
- **Validación publicada.** En la comparación de Steffke y Harris (2011, Tablas 4 a 7, p. PDF 18 a 20), MODVOLC sobre
  MODIS detectó 94 % de las imágenes con anomalía en Etna 2004 a 2005 pero sólo 59 % de los píxeles anómalos, 15 % de
  las imágenes en Stromboli 2006 (actividad estromboliana débil) y 60 % en el domo de Augustine 2006. Promedio: 64 %
  de detecciones correctas y 3 % de falsas (Tabla 11, p. PDF 24).
- **Uso operacional.** Operativo desde febrero de 2000 en NASA (Steffke y Harris 2011, p. PDF 5). Latencia: 24 a 48 h
  en 2002 (Wright et al. 2002, p. PDF 20), «unas 20 h» según Lacava et al. (2011, p. PDF 4) y «pocas horas» según
  Genzano et al. (2020, p. 2): las fuentes no coinciden y se refieren a fechas distintas.
- **En Latinoamérica.** Las alertas de MODVOLC se limitan en general a erupciones (Reath et al. 2019b, p. PDF 13).

### 3.2 Contextual: VAST y la idea de comparar con los vecinos

- **Principio.** En vez de un umbral global, se compara cada píxel con su entorno, típicamente exigiendo ΔT de al
  menos 5 °C (Coppola 2025, p. 335). Adapta el umbral al fondo local, de modo que la estación y la geografía pesan
  menos (Wright et al. 2002, p. PDF 4, sobre Flasse y Ceccato 1996). VAST fue el primero para volcanes.
- **Validación.** VAST detectó más que nadie (73 % de correctas en promedio) pero con 21 % de falsas (Steffke y
  Harris 2011, Tabla 11, p. PDF 24). Ojo: VAST se probó sólo con AVHRR, no con MODIS (Tablas 4 a 7), así que la
  comparación con MODVOLC y RST sobre MODIS mezcla sensores.
- **Falsas alarmas instructivas para los Andes.** VAST marcó como anómalos los flancos bajos de volcanes con cumbre
  nevada, porque son más tibios que la cumbre fría vecina, y en islas chicas detectó la isla misma contra el mar
  (Steffke y Harris 2011, p. PDF 16 y 17). Reintroducir el contraste MIR menos TIR eliminaría esas falsas (p. PDF 24).
  Es exactamente el riesgo de un detector contextual puro en un estratovolcán nevado.

### 3.3 Híbrido espectral y contextual: MIROVA

- **Principio físico.** MIROVA combina el NTI (sobre MODIS con la banda 22, o la 21 donde la 22 satura) con dos
  pruebas espaciales: dNTI y dETI, que son el NTI (y el NTI corregido por un fondo modelado, ETI) menos la media de
  los 8 vecinos (Coppola et al. 2016, p. PDF 3 y 5 / 183 y 185). Un píxel alerta si su contraste con los vecinos
  supera un piso fijo C1 o la media de la escena más C2 desviaciones (Tabla 1, p. PDF 7 / 187). Una segunda pasada
  repite el análisis quitando los píxeles ya alertados (p. PDF 7 y 8).
- **Por qué esta combinación.** Los autores la justifican frente a las otras familias: el umbral fijo global «no
  detecta anomalías térmicas pequeñas», los umbrales locales no son exportables y los temporales necesitan archivos
  históricos grandes; MIROVA buscaba la calidad de un umbral calibrado sin archivo histórico (Coppola et al. 2016,
  p. PDF 2 / 182).
- **Ventajas.** Rango de 1 MW a más de 10 GW (p. PDF 1 / 181); umbrales que se adaptan a cada escena; el filtro
  espacial atenúa el gradiente térmico cumbre a valle (Ubinas, p. PDF 20 / 200) y el lago tibio de Villarrica casi
  desaparece en el mapa ETI mientras la anomalía chica del cráter se detecta (p. PDF 21 / 201). Es más sensible que
  MODVOLC a costa de más cómputo (Coppola et al. 2023, p. 2).
- **Desventajas.** No ve el calor bajo unos 600 K (§4.1). No trata las nubes: usa los 8 vecinos aunque estén nublados
  (Coppola et al. 2016, p. PDF 5 / 185), y en cráteres altos puede descartar una anomalía real porque el entorno está
  nublado (Coppola et al. 2020, p. 15). No separa incendios de volcanes (Coppola et al. 2016, p. PDF 17 / 197). No es
  global: 216 volcanes en 2020, limitado por hardware y por unos 25 GB diarios de descarga (Coppola et al. 2020,
  p. 3).
- **Validación publicada.** Sobre más de 20.000 imágenes de Stromboli y Etna, los umbrales elegidos dan el mejor
  compromiso entre omisiones (cerca de 10 %) y falsas (cerca de 5 %); con C2 ≥ 10 se pierde más de 25 % de las alertas
  chicas (menos de 10 MW) y con C2 ≤ 3 sólo 7 %, pero con más falsas (Coppola et al. 2016, p. PDF 9 / 189). Falsas de
  0 a 3 % por pasada según clima, altura, topografía y cobertura (Coppola et al. 2020, p. 13); son sobre todo
  diurnas, en bordes de agua y nubes dispersas, y casi siempre bajo 5 MW (Coppola et al. 2016, p. PDF 16 y 17).
- **En los Andes.** Reath et al. (2019a, p. PDF 2) eligieron MIROVA por sobre MODVOLC por su mayor sensibilidad. Contra
  ASTER, MIROVA no detecta nada bajo unos 20 °C sobre el fondo, sólo 42 de los 88 volcanes latinoamericanos con calor
  ASTER alcanzan ese nivel, y no hubo ninguna detección de MIROVA que ASTER no confirmara (p. PDF 8). En Láscar la
  correlación ASTER contra MIROVA fue r² 0,87, la mejor del estudio (p. PDF 7), pero el 11 de junio de 2009 MIROVA
  descartó una anomalía real de 57 °C por incendios lejanos en la misma escena (p. PDF 8). En Copahue la correlación
  es baja porque el lago del cráter se llena y se vacía (p. PDF 8).
- **Uso operacional.** Productos en 1 a 4 h tras la pasada (Coppola et al. 2016, p. PDF 16 / 196); unos 220 volcanes
  en 2022 (Campus et al. 2022, p. 7); 15 observatorios lo usan (Pritchard et al. 2022, p. PDF 28). Ninguno de los
  observatorios consultados en 2020 tenía sistema propio (Coppola et al. 2020, p. 8), y los autores proponen 5 o 6
  clones regionales alojados por los observatorios (p. 18): VRP Chile es uno de ellos.

### 3.4 Temporal: RST y RSTVOLC (CNR-IMAA, no MIROVA)

- **Principio.** Para cada píxel se construye una referencia con media y desviación de años de escenas despejadas del
  mismo mes y la misma hora, y se alerta cuando la observación se aparta más de unas 3 desviaciones (índice ALICE;
  Lacava et al. 2011, p. PDF 2; Pergola et al. 2008, p. PDF 3). En RSTVOLC sobre MODIS se exige que el índice MIR y el
  de MIR menos TIR superen 3 a la vez, con una probabilidad conjunta de 0,0225 % (Lacava et al. 2011, p. PDF 3).
- **Ventajas.** Es independiente del sitio y de la estación: suelos poco vegetados muy reflectantes, cambios de
  emisividad y calentamiento natural de la roca (Lacava et al. 2011, p. PDF 1). Funciona de día y de noche, en verano
  y en invierno (Pergola et al. 2008, p. PDF 4). Steffke y Harris concluyen que RST «probablemente rindió mejor»
  que todos salvo en Stromboli 2007 (p. PDF 26), y fue el mejor en Augustine, que atribuyen al fondo invernal frío
  (p. PDF 22): un argumento a su favor en volcanes de altura, aunque descansa en un solo caso. Su propia tabla
  resumen, sin embargo, deja a MODVOLC sobre MODIS arriba de RST (64 contra 59 % de correctas; Tabla 11, p. PDF 24).
- **Desventajas.** Exige geolocalización sub-píxel, registro excelente entre imágenes y un archivo largo (Steffke y
  Harris 2011, p. PDF 6 y 26). Un año de MODIS para un solo lugar ocupa unos 150 GB, y una puesta en marcha de 18 a
  72 h (p. PDF 23). La referencia se contamina si incluye períodos activos (p. PDF 24). Lacava et al. (2011, p. PDF 3)
  usaron 1.237 imágenes de diez meses de julio para referenciar un solo mes.
- **Validación publicada.** En Steffke y Harris (Tabla 11, p. PDF 24): 59 % de correctas y 6 % de falsas en promedio.
  Lacava et al. (2011) no dan tasas de omisión ni comisión; muestran un caso en que RSTVOLC vio el Etna y MODVOLC no
  (p. PDF 5), pero fue una pasada diurna de Aqua con bandeado de la banda 6, no un efecto del umbral; aparte,
  atribuyen las diferencias nocturnas al umbral fijo global de MODVOLC (p. PDF 6). Comparación con MIROVA:
  no encontrada en las fuentes leídas.
- **Uso operacional.** Cadena automática para volcanes italianos (Lacava et al. 2011, p. PDF 1). Los artículos
  fundadores (Pergola et al. 2004; Marchese et al. 2011) no se leyeron.

### 3.5 Algoritmos de fuego de NASA: MOD14 y VNP14IMG

- **Principio.** Pruebas absolutas y contextuales sobre la temperatura de brillo a 4 y 11 µm. MOD14 Colección 6:
  prueba absoluta T4 > 360 K (320 K de noche) y cinco pruebas contextuales contra media y desviación del fondo en una
  ventana de hasta 21 × 21 píxeles; de día, pruebas de rechazo por reflejo solar, bordes de desierto, costas y claros
  de bosque (Giglio et al. 2016, §3.3 a §3.6). VNP14IMG (VIIRS 375 m) usa I4 e I5; de noche, candidato si BT4 > 295 K
  o ΔBT45 > 10 K y pruebas contextuales en ventanas de 11 × 11 a 31 × 31 (Schroeder et al. 2014, p. PDF 5 y 6).
- **Ventajas.** Global, abierto, con latencia de unas 3 h vía LANCE (Torrisi et al. 2023, p. 7). Comisión muy baja:
  MOD14 C6, 1,2 % de día y sin falsas de noche en la muestra (Giglio et al. 2016, §5.1); VNP14IMG, menos de 1,2 % en
  la clase nominal (Schroeder et al. 2014, p. PDF 1). La guía de MOD14 declara que también identifica «otras anomalías
  térmicas, como volcanes» y su lista de puntos trae un tipo «volcán activo» (Guía MODIS C6, p. PDF 22 y 39).
- **Desventajas para volcanes.** Está afinado para incendios: no busca cambios sutiles y su mínimo rutinario es un
  fuego de unos 1.000 m² (Guía MODIS C6, p. PDF 48 y 49). Las pruebas de rechazo (costa, desierto, reflejo) no se
  pensaron para cráteres. En Láscar, FIRMS VIIRS detecta poco bajo 5 MW y alertó en 15 % de las pasadas nocturnas
  contra 30 % de MIROVA VIIRS (Campus et al. 2022, p. 8 y 10). MODVOLC y FIRMS son globales pero menos eficientes con
  lo débil «por la simplicidad del algoritmo» (Coppola et al. 2020, p. 18). En volcanes intensos (Erta Ale) rinden igual
  y la potencia correlaciona (r de unos 0,94 en Erta Ale y 0,87 en Láscar; Campus et al. 2022, p. 19).
- **Un punto que afecta directamente a Chile: la Anomalía Magnética del Atlántico Sur (SAMA).** Sobre ella, píxeles
  aislados de I4 se apartan del fondo 15 a 30 K de noche, imitando un fuego (Schroeder et al. 2014, p. PDF 4); la
  región va de 110° O a 11° E y de 7° N a 55° S (ATBD VIIRS 375 m, p. PDF 6), es decir, cubre los volcanes chilenos.
  NASA la filtra exigiendo señal en M13; el filtro produce omisiones en fuentes chicas sin señal en M13 (Schroeder et
  al. 2014, p. PDF 7). **MIROVA no describe un filtro equivalente en las fuentes leídas, y VRP Chile no ha medido
  cuántas de sus alertas nocturnas de un solo píxel en VIIRS 375 podrían ser este ruido: SIN DATO.**
- **Filtrado no documentado.** Un preprint sin revisión por pares (Dhage 2025, p. 1 y 6) encontró cero detecciones
  nocturnas de baja confianza en un año de FIRMS y sugiere un corte cerca de 295 K; parte de ese comportamiento parece
  estar descrito en el ATBD (corte de candidato a 295 K y reasignación de los «low» de la SAMA), según el lector de
  este estudio. Lección: un producto de fuego no es un insumo neutro para volcanes.

### 3.6 Alta resolución SWIR de día: Sentinel-2, Landsat, NHI y VOLCANOMS

- **Principio.** De día, en el SWIR, una superficie a cientos de grados emite más de lo que refleja; se separa del
  reflejo solar comparando bandas (la NIR predice cuánto sol refleja el SWIR). Massimetti et al. (2020) usan razones
  entre las bandas 8a, 11 y 12 de Sentinel-2 a 20 m más un análisis de cúmulos (p. 1 y 7); el NHI usa dos índices
  normalizados NIR/SWIR con umbral 0 (Marchese et al. 2019, p. 6 y 9); VOLCANOMS usa Landsat con selección de píxeles
  manual (Layana et al. 2020, p. 5 y 10).
- **Ventajas.** Ve focos chicos con detalle de 20 a 30 m y los localiza dentro del cráter. Sentinel-2 vio la señal al
  menos dos años antes que la primera detección de MIROVA en Merapi y casi dos en Ol Doinyo Lengai (Massimetti et
  al. 2020, p. 25). El número de píxeles calientes correlaciona con la VRP de MIROVA (R² > 0,8, sobre todo en coladas fluidas;
  p. 23).
- **Desventajas.** Sólo de día; revisita de 5 días en el ecuador y 2 a 3 en latitudes medias con los dos Sentinel-2
  (p. 5), 16 días por Landsat (Layana et al. 2020, p. 3); las nubes dominan omisiones y falsas (Massimetti et al. 2020,
  p. 13). No mide potencia confiable porque el SWIR de alta resolución satura con frecuencia (p. 4) y las bandas 11 y
  12 de Sentinel-2 en particular (p. 7), y pierde
  eventos cortos e intensos (p. 17). El TIR de Landsat 8 no sirve para análisis cuantitativo por remuestreo de 100 a
  30 m (Pritchard et al. 2022, p. PDF 54).
- **Validación publicada.** La más sólida del bloque: Massimetti et al. (2020, Tabla 2, p. 14), 2.211 imágenes
  revisadas a mano en ocho volcanes, con detección por imagen de 98,38 % en Villarrica (183 de 186) y 96,66 % en Láscar
  (116 de 120), con 0 falsas en ambos. Ojo: el resumen del mismo artículo dice «1 % y 94 %» de omisión y comisión,
  frase que no calza con su tabla (p. 1). NHI: sin cifras en Marchese et al. (2019); Genzano et al. (2020, p. 11) dan
  falsas por imagen de 0 a 1,7 % con Landsat y hasta 19,2 % con Sentinel-2 en una versión, y omisión de 44 a 52 % en
  Ol Doinyo Lengai. VOLCANOMS: validación cualitativa, sin tasas (Layana et al. 2020, p. 1 y 27).
- **Uso operacional.** El algoritmo de Massimetti es el módulo térmico de MOUNTS desde 2018 y la capa OLI/MSI de
  MIROVA (Massimetti et al. 2020, p. 4 y 26; Coppola 2025, p. 340). La herramienta NHI en Google Earth Engine emite
  avisos automáticos de 48 h (Falconieri et al. 2025, p. 5).

### 3.7 Aprendizaje automático

- **Principio.** El umbral lo aprende un modelo a partir de ejemplos etiquetados a mano: random forest por píxel sobre
  Sentinel-2 (Corradino et al. 2022), redes convolucionales que clasifican la escena (Amato et al. 2023) o segmentan
  la imagen VIIRS (HotLINK; Saunders-Shultz et al. 2024), o detección de anomalías no supervisada sobre temperatura
  de superficie MODIS (Corradino et al. 2024).
- **Lo más cercano a una comparación con MIROVA: HotLINK.** Declara detectar 22 % más focos con 12 % menos falsas que
  MIROVA (Saunders-Shultz et al. 2024, p. 1). Pero el «MIROVA» comparado es una reimplementación propia sobre VIIRS
  bandas I con C1 y C2 reoptimizados sobre el mismo conjunto de entrenamiento (p. 9 y 10), la prueba se hizo en
  1.275 imágenes de los mismos dos volcanes del entrenamiento (Tabla 4, p. 11), y el cálculo de los porcentajes no
  aparece en el texto. En seis volcanes nuevos el F1 baja a 0,667 (Tabla 3, p. 11). La ventaja está sobre todo de día
  (F1 0,916 contra 0,765) y fuera de erupción; durante las erupciones ambos detectan parecido (p. 16).
- **El resto.** Conjuntos chicos y divisiones al azar dentro de los mismos volcanes: 6 escenas de entrenamiento
  (Corradino et al. 2022, p. 5), 200 imágenes (Amato et al. 2023, p. 7), unas 1.700 con tamaños de muestra
  contradictorios en el mismo artículo (Cariello et al. 2024, p. 5 a 10). V-STAR y el isolation forest no reportan
  valores de exactitud, precisión ni recall: V-STAR define esas métricas pero no publica sus valores (Cariello et al.
  2025, p. 3 y 7), y el isolation forest sólo muestra concordancia con cronologías (Corradino et al. 2024). La revisión del propio grupo
  reconoce que las redes no son interpretables y que falta garantía de consistencia física (Corradino 2025, p. 11 y
  18). El capítulo de Coppola (2025, p. 336) los menciona sin cifras de desempeño.
- **Juicio.** La literatura no muestra todavía una validación independiente por volcán que justifique reemplazar o
  complementar en producción un detector físico. HotLINK tiene código público y una vara (revisión manual tipo AVO)
  replicable: es lo único que valdría la pena probar más adelante, y sólo para falsas alarmas diurnas.

### 3.8 Fusión multisensor y geoestacionarios

- **RSDF (INGV Catania).** NTI, filtros espaciales y de Gabor sobre MODIS, SLSTR, VIIRS y SEVIRI. La mejora del
  resumen (omisión de 75,5 a 3,7 %) es contra productos en línea (SLSTR L2 y fuego MODIS), no contra MIROVA (Di Bella et
  al. 2024, p. 1 y 2; filtros de Gabor en p. 5). Contra MIROVA dan 3,7 % frente a 10 % de omisión y 4,3 % frente a 5 % de falsas, pero los
  propios autores advierten que las cifras de MIROVA vienen de otros datos (Coppola et al. 2016) (p. 11). No es una
  comparación pareada.
- **Geoestacionarios (SEVIRI, FCI; HOTVOLC).** Imagen cada 5 a 15 min; pierden los precursores débiles pero siguen
  el inicio y la evolución de una erupción (Coppola et al. 2020, p. 16). Píxel MIR de kilómetros: 3 km en SEVIRI
  (Coppola 2025, Tabla 1, p. 331), 1 km en FCI en modo de alta resolución (Filizzola et al. 2025, p. 3).
  En el Etna, el 16 de febrero de 2021, MODIS y VIIRS perdieron el inicio y la fase de máximo del paroxismo que SEVIRI
  siguió cada 15 min, aunque SEVIRI no vio el estado previo (Coppola 2025, p. 343 y 344). RST sobre SEVIRI marcó
  focos unas 2 h tras el inicio (Pergola et al. 2008, p. PDF 8). HOTVOLC usa un NTI modificado y VAST sobre SEVIRI,
  MTSAT y GOES (resumen de Gouhier et al. 2016 en Crossref; artículo no leído). Para Chile el equivalente sería GOES
  (ABI, píxel de 1 a 2 km y saturación MIR de 400 K según Coppola 2025, Tabla 1, p. 331); ninguna fuente leída lo
  evalúa en los Andes:
  SIN DATO.

### 3.9 Unrest térmico de largo plazo (Girona et al. 2021)

- **Principio.** No busca un foco: sigue durante años la radiancia espectral de la banda 31 de MODIS (unos 11 µm) de
  los píxeles más fríos de los flancos contra la mediana regional, en decenas de km² (p. 1 y 5).
- **Por qué importa en Chile.** Calbuco 2015, una erupción no anticipada por otros métodos, estuvo precedida por una
  subida lenta de 0,32 ± 0,13 °C entre 2008 y 2012 (p. 1 y 2). El método requiere topografía marcada (la cumbre más
  fría que el entorno), lo que los Andes cumplen (p. 1).
- **Límites.** No ve cambios de menos de un año (p. 1); usa más de 300.000 archivos MODIS (p. 5); Calbuco tuvo 55 %
  de días sin dato (p. 5). Es complementario de cualquier detector de focos, no un reemplazo.

## 4. Métodos para medir la potencia

### 4.1 VRP MIR (Wooster et al. 2003), la de MIROVA y VRP Chile

- **Principio físico.** Entre unos 600 y 1.500 K, la radiancia espectral cerca de 4 µm crece casi como T⁴, igual que
  la potencia total de Stefan-Boltzmann. Por eso la razón entre potencia radiada y radiancia MIR en exceso es casi
  constante (19,68 µm·sr ± 30 % en ese rango) y la potencia se obtiene de una sola banda sin conocer la temperatura ni
  el área de la fuente (Wooster et al. 2003, p. PDF 5). Forma operativa para MODIS: 1,89 × 10⁷ (L_MIR − L_fondo), con
  a = 3,0 × 10⁻⁹ para la banda 21 (p. PDF 6), es decir el coeficiente 18,9 que usa VRP Chile. Para VIIRS M13, el ATBD
  de NASA usa a = 2,88 × 10⁻⁹ (ATBD VIIRS 375 m, p. PDF 13), que da 19,7; Campus et al. (2022, p. 7) usan 1,97 × 10⁷
  por A_pix en M13. El archivo v2.5 de MIROVA usa 18,9 (MODIS), 19,7 (VIIRS 750 m) y 18 (VIIRS 375 m) (Coppola et al.
  2026, Tabla 1, p. 8).
- **Ventajas.** Independiente de la temperatura y del área de la fuente; poco sensible al fondo (5 K de error en el
  fondo dan unos 10 % en la potencia; Wooster et al. 2003, p. PDF 14); permite unir series de distintos sensores
  (Coppola 2025, p. 337 y 338). VRP de VIIRS y de MODIS concuerdan con pendiente 0,87 (Campus et al. 2022, p. 17).
- **Desventajas.** Mide sólo la fracción caliente: la VRP «no representa la potencia radiante total» del rasgo térmico
  (Coppola et al. 2023, p. 4). Si dominan componentes fríos, subestima hasta 8 veces (Wooster et al. 2003, p. PDF 14);
  en domos fríos es sólo un valor mínimo (Coppola et al. 2016, p. PDF 17). Es insensible al calor difuso de un cráter
  pocos grados sobre el fondo (Coppola et al. 2023, p. 4). **El límite inferior se declara distinto según el artículo
  del mismo grupo:** 600 a 1.500 K (Coppola 2025, p. 338), 600 a 1.600 K (Campus et al. 2022, p. 7), más de 500 K
  (Coppola et al. 2020, p. 3) y más de 200 °C (Coppola et al. 2022, p. 5). No conviene citar una sola cifra sin decir
  de dónde sale.
- **Saturación.** Sobre fuentes intensas la radiancia queda topada y la VRP sale baja; MIROVA prefiere VIIRS 750 m
  sobre 375 m en detecciones coincidentes justamente por la saturación del I4 (Coppola et al. 2026, p. 7). Ver §5.1 y
  D38 en §6.

### 4.2 FRP de NASA (MOD14, VNP14IMG)

- **Es la misma física.** MOD14 Colección 6 reemplazó la fórmula empírica de Kaufman por la de Wooster (Giglio et al.
  2016, §3.8), y el FRP de VIIRS se calcula con M13 y a = 2,88 × 10⁻⁹ (ATBD VIIRS 375 m, p. PDF 13); Campus et al.
  (2022, p. 7) lo dicen explícitamente: FRP y VRP de VIIRS se calculan esencialmente igual. Lo que cambia es qué
  píxeles entran (el detector) y cómo se trata el fondo.
- **Diferencias que importan.** Si M13 satura, el fuego puede seguir detectándose pero la FRP se pone en cero
  (ATBD, p. PDF 13); la FRP
  de un píxel de 750 m se reparte en partes iguales entre sus píxeles de 375 m (p. PDF 13). La FRP mínima por detección
  crece con el ángulo: de 1,8 a 3,6 MW en VIIRS y de 2,5 a 17,0 MW en MODIS entre nadir y 60° (Li et al. 2018,
  p. PDF 9). La FRP de MODIS no se validó con ASTER porque ASTER satura (Giglio et al. 2016, §4).
- **Uso para VRP Chile.** Como contraste de magnitud, no de detección: en D38 el FRP M13 de NASA dio 27,6 a 53,5 MW
  para Chillán, que el catálogo trata como «una indicación, no un árbitro» (§6).

### 4.3 Método de dos componentes (Dozier 1981)

- **Principio.** El píxel es una mezcla de una fracción p a temperatura caliente y el resto a temperatura de fondo:
  R = p·Rh + (1 − p)·Rb (Steffke y Harris 2011, Ec. 3, p. PDF 3). Con dos bandas se puede resolver fracción y
  temperatura.
- **Por qué no se usa en operación.** En la práctica se asume un rango de temperaturas calientes y se calcula una
  cota del área; la solución depende de las longitudes de onda, de tener canales sin saturar y de suponer alguna
  incógnita (Coppola 2025, p. 337). El artículo original no se leyó (acceso cerrado). Para un sistema NRT de potencia
  no aporta frente a la VRP MIR, que no necesita la temperatura.

### 4.4 VRP TIR (Aveni et al. 2025) y Stefan-Boltzmann por píxel

- **Principio.** Bajo unos 600 K la relación MIR se rompe (Aveni et al. 2025, p. 3); en el TIR, entre unos 300 y
  600 K, la radiancia en exceso vuelve a ser proporcional a la potencia real por una constante k_TIR (p. 4), obtenida
  de 10 millones de mezclas simuladas (p. 3). Para VIIRS I5 (11,45 µm), k_TIR = 60,17 µm·sr (p. 5), con emisividad 1.
- **Por qué no basta Stefan-Boltzmann con la temperatura del píxel.** Suponer un píxel homogéneo (la Ec. 5 que usa
  TIRVolcH) subestima la potencia hasta unos 50 % bajo 600 K y más de 90 % si una componente caliente ocupa una
  fracción chica del píxel (Aveni et al. 2025, p. 3).
- **Validación.** Incertidumbre ±35 % (p. 1); serie continua sólo en Ruapehu, con R² 0,87 (p. 6); casos Ruapehu, El
  Chichón, Taal, Vulcano, Puracé, Poás y White Island, ninguno chileno. El método se invalida si respiraderos de
  900 K ocupan más de 0,0025 % de la anomalía (p. 5), y la potencia puede incluir calor no volcánico (sol, inercia
  térmica) (p. 9).

### 4.5 Medidas en radiancia o en número de píxeles

- **No se encontró en las fuentes un método llamado «radiancia espectral total».** Lo que existe son métricas en
  radiancia o en conteo: ΔL_MIR (MODVOLC, HOTVOLC), número de píxeles (FIRMS, MOUNTS), índice TI de Sentinel-2
  (Coppola 2025, Tabla 3, p. 339 a 341; Massimetti et al. 2020, p. 7), la potencia por T⁸ de Kaufman (Steffke y
  Harris 2011, p. PDF 26) y la radiancia espectral de la banda 31 de Girona et al. (2021). Todas dependen del tamaño
  del píxel, la longitud de onda y la saturación, así que no se pueden fundir entre sensores (Coppola 2025, p. 337).
  Sirven para tendencias dentro de un mismo sensor, no como potencia física.

## 5. Lo que cambia el resultado

### 5.1 Resolución y saturación por sensor

| Sensor y banda MIR | Píxel | Saturación MIR (según la fuente) | Nota |
|---|---|---|---|
| MODIS banda 22 | 1 km | 331 K (Campus et al. 2022, Tabla 1, p. 6); 330 K (Lacava et al. 2011); 328 K (Torrisi et al. 2026); 335 K (Wooster et al. 2003) | sensible, satura pronto |
| MODIS banda 21 | 1 km | 500 K (Campus 2022; Coppola 2025, Tabla 1, p. 331); unos 450 K (Wooster 2003, p. PDF 3) | canal de fuego, ruidoso (NEdT 0,183 K según Campus 2022; 2 K según Wooster 2003) |
| VIIRS M13 | 750 m | 634 K (Campus 2022; Schroeder 2014); unos 659 K efectiva (ATBD, p. PDF 6) | doble ganancia, NEdT 0,04 K |
| VIIRS I4 | 375 m | 367 K (Schroeder 2014, p. PDF 3 y 4); unos 358 K efectiva (ATBD); 353 K (Coppola 2025, Tabla 1) | ganancia única; 3 modos de saturación |
| SEVIRI 3,9 µm | 3 km | 335 K (Coppola 2025, Tabla 1) | cada 15 min |
| GOES ABI | 1 a 2 km (Coppola 2025, Tabla 1) | 400 K (Coppola 2025, Tabla 1) | no evaluado en Chile |
| Sentinel-2 / Landsat SWIR | 20 / 30 m | el SWIR de alta resolución satura a menudo (Massimetti 2020, p. 4 y 7) | sólo de día |

Las cifras de saturación difieren entre fuentes y no se resolvieron aquí. Consecuencia física: VIIRS 375 m ve
anomalías de menos de 1 MW pero satura sobre unos 10 MW por píxel (Coppola et al. 2022, p. 5). En Sabancaya, VIIRS
375 m detectó desde enero de 2012 y MODIS recién desde agosto de 2014, cuando la VRP pasó de 1 MW (Coppola et al. 2022,
p. 7). El I4 tiene tres modos de saturación: valor fijo en 367 K, plegado del conteo a 208 K y mezcla en la agregación a
bordo marcada como «buena calidad» (Schroeder et al. 2014, p. PDF 3 y 4). Un píxel saturado que entra con menos
radiancia que la real rebaja la VRP justo en los episodios más energéticos (D38, §6).

### 5.2 Día contra noche

De día, el sol calienta la roca desnuda hasta 60 a 70 °C y su reflejo entra al MIR (Steffke y Harris 2011, p. PDF 4;
Wright et al. 2002, p. PDF 4); el I4 de VIIRS recibe unas tres veces más reflejo solar que M13 (Schroeder et al. 2014,
p. PDF 3). Por eso MIROVA sube sus umbrales de día (Coppola et al. 2016, Tabla 1, p. PDF 7) y la frecuencia de alertas
cae de 51 a 20 % en VIIRS y de 43 a 16 % en MODIS, más en volcanes de baja emisión (Campus et al. 2022, p. 17). La base
MIROVA v1 es sólo nocturna (Coppola et al. 2023, p. 4). HotLINK recomienda usar sólo la noche si se quiere bajar las
falsas (Saunders-Shultz et al. 2024, p. 14). El SWIR es lo único que gana de día.

### 5.3 Nubes

Ningún sistema operativo corrige la atenuación por nubes; la revisión visual sigue siendo lo mejor (Coppola et al.
2016, p. PDF 17; Coppola et al. 2020, p. 15). MIROVA publica la radiación que llega al sensor sin corregir (Coppola et
al. 2020, p. 4) y su archivo v2.5 trata la atenuación como incertidumbre conocida (Coppola et al. 2026, p. 6 y 7); la
ausencia de registro no distingue nube, geometría o nada bajo umbral (p. 9). En Piton de la Fournaise 2015 la
supervisión descartó 57 % de los datos por nubes o geometría (Coppola 2025, p. 351). En el TIR los bordes de nube son
la causa de unas 85 % de las falsas de TIRVolcH (Aveni et al. 2024, p. 12). **Los Andes Centrales tienen ventaja:**
cerca de 60 % de escenas ASTER útiles contra unos 22 % en Centroamérica y Andes del Norte (Reath et al. 2019b,
p. PDF 13).

### 5.4 Nieve, altitud y topografía (lo andino)

- El filtro espacial de MIROVA reduce el gradiente cumbre a valle (Ubinas, más de 5.600 m) y conserva la anomalía chica
  del cráter nevado de Villarrica (Coppola et al. 2016, p. PDF 20 y 21). MIROVA declara umbrales independientes de
  clima, temperatura y topografía, con validación global pendiente en 2016 (p. PDF 9).
- Un contextual puro marca flancos tibios junto a cumbres nevadas (VAST; Steffke y Harris 2011, p. PDF 16).
- A ángulo cenital alto (unos 69 % de las pasadas MODIS superan 30°) se pierden focos en cráteres profundos o al pie de
  paredes empinadas (Coppola et al. 2016, p. PDF 17). TIRVolcH descarta escenas con cenit sobre 50° (Aveni et al.
  2024, p. 14) y cita a otros autores que sugieren rechazar más de 30° en montaña escarpada (p. 20).
- HotLINK identifica como fuente de falsas diurnas la roca expuesta tras el derretimiento de la nieve calentada por el
  sol (Saunders-Shultz et al. 2024, p. 14). La máscara de nubes de FCI sobreestima nube gruesa, posiblemente por nieve
  (Filizzola et al. 2025, p. 11).
- El fondo frío de altura favorece la detección temporal (RST en Augustine; Steffke y Harris 2011, p. PDF 22) y permite
  el método de Girona (§3.9).
- Ninguna fuente leída trata la nieve de forma explícita dentro de TIRVolcH ni de MODVOLC.

### 5.5 Detección sub-píxel débil y falsas alarmas

La regla general: la sensibilidad a lo chico va en sentido opuesto al número de falsas alarmas (Coppola 2025, p. 349;
Steffke y Harris 2011, p. PDF 1). Falsas publicadas: VAST unos 21 %, MODVOLC unos 3 %, RST unos 6 % (Steffke y Harris,
citados por Coppola 2025, p. 349); MIROVA unos 5 % (y de 0 a 3 % de las pasadas MODIS según el volcán; Coppola et
al. 2020, p. 13); Sentinel-2 de 2 a 14 % y NHI unos 15 % incluyendo incendios
(Coppola 2025, p. 349). MIROVA a 1 km ve sobre aproximadamente 1 MW (Coppola et al. 2023, p. 4); la resolución
moderada explica que sólo 6 a 8 % de los volcanes desarrollaran unrest térmico visible para MIROVA antes de una
erupción VEI 3 (Coppola et al. 2020, p. 11 y 13). La alta resolución lo adelanta días a meses (p. 15). En Láscar,
ASTER midió un aumento sutil del calor en datos de 12 días antes de la erupción del 18 de abril de 2006 (Reath et
al. 2019b, p. PDF 16).

### 5.6 Latencia y costo operacional

| Sistema | Latencia publicada | Costo o requisito publicado |
|---|---|---|
| MIROVA | 1 a 4 h (Coppola et al. 2016, p. PDF 16) | unos 25 GB por día; número de volcanes limitado por hardware (Coppola et al. 2020, p. 3) |
| MODVOLC | 24 a 48 h en 2002; unas 20 h según Lacava 2011; pocas horas según Genzano 2020 | corre en NASA; casi sin cómputo |
| FIRMS / LANCE | dentro de 3 h (Torrisi et al. 2023, p. 7) | gratuito; el NRT no se recomienda para series (Guía MODIS C6, p. PDF 21) |
| RST / RSTVOLC | 18 a 72 h de puesta en marcha; luego tan rápido como los demás (Steffke y Harris 2011, p. PDF 23) | unos 150 GB por año de MODIS por sitio (p. PDF 23) |
| MOUNTS (Sentinel-2) | menos de 1 a 6 h tras el Hub; Sentinel-2 L1C llega 2 a 12 h después (Valade et al. 2019, p. 7) | prueba de concepto en un solo computador (p. 24 y 25) |
| TIRVolcH | SIN DATO | 12 escenas de referencia por volcán; unas 10.000 escenas nocturnas por volcán en el archivo (Aveni et al. 2024, p. 6 y 20) |
| Girona 2021 | no aplica (años) | más de 300.000 archivos MODIS (p. 5) |

El costo en dinero de operar cualquiera de estos sistemas no aparece en ninguna fuente leída: **SIN DATO**.

## 6. Lo que VRP Chile ya midió (evidencia local)

| Pregunta | Resultado medido | Documento |
|---|---|---|
| ¿Reproduce la vía el resultado de MIROVA? | Historia contra la tabla de MIROVA: MODIS recall 97,2 % y precisión 95,4 %; VIIRS 375 98,2 % y 91,4 %; VIIRS 750 93,7 % y 91,9 %; 0 alertas protegidas perdidas; mediana nuestra/MIROVA 1,00. El detector anterior (K) daba 86,9 % / 67,9 % en MODIS y mediana 0,49. | `experiments/_s183_comparacion/RESUMEN_TABLAS.md:8-13` |
| ¿Sirve un detector integrado propio más sensible? | El Test 1 integrado (propio, no del paper) publicaba en 88,2 % y 85,4 % de las noches negativas limpias de VIIRS 375; apagado, 2,5 y 3,7 %, a costo de 21 de 260 y 26 de 426 alertas casi todas bajo 1 MW. | `docs/MIROVA_DIVERGENCES.md` D30, l. 3278 a 3286 |
| ¿Banda 22 o 21 en MODIS? | Con el paquete del detector K (banda 22 primaria como Coppola et al. 2016, conectiva `max` y sin Test 1 integrado), MODIS publica en 0,8 % y 0,9 % de negativos limpios (antes 12,3 y 10,8 %); la cifra no aísla el efecto de la banda sola. | `docs/MIROVA_DIVERGENCES.md` D21, l. 2905 a 2908 |
| ¿Saturación de I4 subestima la VRP? | Chillán 2026-12-03: 43,663 MW con el valor del archivo, 116,736 con el techo, contra 113,55 de MIROVA; FRP M13 de NASA 27,6 a 53,5 MW. Corregido detrás de flag. | `docs/MIROVA_DIVERGENCES.md` D38, l. 3946 en adelante |
| ¿Un umbral más bajo anticipa a MIROVA? | No demostrado: en el mejor caso una noche antes en un episodio; el laboratorio (zona A) publica en 24,77 % de las noches sin MIROVA (381 de 1.538) contra 8,26 % de producción; el cambio de fase llega como un salto, no como una rampa. | `experiments/_s221_anticipacion/INFORME.md`, §0 y §1 |
| ¿Confirma el SWIR lo extra del laboratorio? | Vía rápida no informativa: Villarrica 1 confirmada de 10 juzgadas (6 sin fuente SWIR visible), Chillán no evaluable; la prospectiva corre hasta el 2027-04-30. El SWIR sólo ve fuentes de cientos de grados: Láscar, con 27 de 31 noches con calor publicado, nunca. | `experiments/_s220_lab_swir/RESULTADO_VIA_RAPIDA.md:1-45`; `tasks/BLOQUE_ARRANQUE_S221.md:52-54` (rama `loop/activo`) |
| ¿Sirve el NHI como compuerta? | No: tasa basal del NHI de 12 a 49 % según volcán en la tabla por volcán (la auditoría lo resume como 20 a 49 %); sí como panel de contexto. | `docs/AUDIT_S131.md:74-76`; `docs/s131/agentes/OTRO_SENSOR.md:76-80` |
| ¿Hay calor bajo el umbral que MIROVA no publica? | Las Sopas: exceso persistente I04 menos I05 de +1,03 K en verano (0 de 476 placebos; el apilado del informe S221 da +0,81 K, IC +0,66 a +0,98) y +0,31 K en M13 menos M15; producción no lo publica (piso NTI 0,02 contra un exceso de unos 0,004); la guardia K lo ve en 10 noches. | `tasks/BLOQUE_ARRANQUE_S221.md:62-64`; `experiments/_s221_anticipacion/INFORME.md` §1 (cifras de la guardia con respaldo fuera del repo) |
| ¿Conviene detectar de día en los 34 volcanes sin NRT? | Dos A/B preregistrados: cercanas 4, 0 confirmadas; lejanas 77, 0 volcánicas. | `tasks/BLOQUE_ARRANQUE_S221.md:81-82` |
| ¿Filtra nubes MIROVA? | No; D14 (máscara BT < 260 K) cerrada por eso. | `docs/MIROVA_DIVERGENCES.md` D14, l. 2067 a 2071 |
| Latencia contra MIROVA (2026-11-29 a 12-12) | VIIRS de noche 2,8 contra 3,2 h, porque MIROVA se atrasó en ese tramo; MODIS de noche empate; MODIS de día 3,96 contra 1,94 h. | `tasks/BLOQUE_ARRANQUE_S223.md:40`; respaldo fuera del repo (`D:\vrp-trabajo\temporales\s222\latencia\INFORME.md`) |

Lectura geológica: lo que el proyecto ya midió coincide con la literatura. Bajar umbrales en el MIR compra calor
débil a costo de falsas alarmas (D30, laboratorio), igual que en Steffke y Harris (2011); el SWIR confirma lo muy
caliente pero no lo tibio, igual que en Coppola (2025, p. 333); y existe calor persistente bajo el umbral (Las Sopas)
que ningún método MIR publicado detectaría por pasada. Lo que falta medir localmente es el TIR de baja temperatura y
el ruido de la SAMA.

## 7. Tabla comparativa

| Método | Física | Ve de noche / de día | Mínimo que ve | Falsas publicadas | Mide potencia | Validación publicada | Operación | Escuela | Para Chile |
|---|---|---|---|---|---|---|---|---|---|
| NTI fijo (MODVOLC) | MIR contra TIR, umbral global | sólo noche | alto; pierde lo débil por diseño | unos 3 % | ΔL, no física | Steffke y Harris 2011; 33 volcanes 2000-01 | global, NASA | Hawái (HIGP) | no como detector |
| Contextual (VAST) | contraste con vecinos | ambas | bajo | unos 21 % | no | Steffke y Harris 2011 (sólo AVHRR) | local | Harris | no |
| **MIROVA (NTI + dNTI)** | MIR contra TIR + contraste espacial | noche fuerte, día débil | unos 1 MW en MODIS, menos en VIIRS 375 | unos 5 % (Etna, Stromboli); 0 a 3 % de las pasadas MODIS (Coppola et al. 2020, p. 13) | sí, VRP MIR | más de 20.000 imágenes; ASTER en 47 volcanes latinoamericanos; local: recall 93,7 a 98,2 % | NRT, unos 220 volcanes, 15 a 17 observatorios | MIROVA | **mantener** |
| RST / RSTVOLC | anomalía contra referencia temporal por píxel | ambas | bajo con fondo frío (un caso) | unos 6 % | no | Steffke y Harris 2011; casos Etna | Italia, NRT | CNR-IMAA | experimental, baja prioridad |
| Fuego (MOD14, VNP14IMG) | absolutas + contextuales | ambas | unos 1.000 m² de fuego en MODIS | 1,2 % de día | FRP (= VRP MIR) | miles de escenas ASTER, incendios | global, FIRMS, 3 h | NASA | contraste de magnitud, no detector |
| SWIR alta resolución (Sentinel-2) | emisión SWIR contra reflejo | sólo día | focos chicos de cientos de grados | 0 a 3,45 % por algoritmo | no (número de píxeles) | 2.211 imágenes, 8 volcanes; Villarrica 98,38 %, Láscar 96,66 % | MOUNTS, capa de MIROVA | MIROVA | **experimental (en curso)** |
| NHI | índices NIR/SWIR | sólo día | cientos de grados | hasta 19,2 % (S2); unos 15 % con incendios | no | Genzano 2020, 7 volcanes | GEE, avisos 48 h | CNR-IMAA | panel, no compuerta (basal local 12 a 49 %) |
| TIRVolcH | TIR nocturno contra referencia mensual | sólo noche | 0,5 K sobre fondo | 1,8 % bruto, 0,47 % filtrado | con VRP TIR | 22.918 escenas, 3 volcanes; omisión 16,37 % | no NRT público | MIROVA | **experimental, prioridad 1** |
| VRP TIR | k_TIR sobre ΔL_TIR | noche | unos 300 a 600 K | no aplica | sí, ±35 % | 7 sistemas hidrotermales y lagos | no | MIROVA | con TIRVolcH |
| Dozier | mezcla de dos temperaturas | ambas | no aplica | no aplica | temperatura y área con supuestos | no leído | no | Dozier | no |
| ML (HotLINK y otros) | umbral aprendido | ambas | depende | HotLINK FP 0,016 de las imágenes | HotLINK sí (Wooster) | mismos volcanes; F1 0,667 en volcanes nuevos | no operativo | AVO; INGV Catania | no por ahora |
| RSDF | NTI + filtros + fusión | ambas | no publicado | 4,3 % | sí | Etna y Stromboli; no pareada con MIROVA | GEE | INGV Catania | no |
| Geoestacionario (SEVIRI, FCI, GOES) | MIR cada 10 a 15 min | ambas | alto (píxel de km) | SIN DATO | sí | Etna | Europa | varios | experimental sólo para seguir erupciones; SIN DATO en Chile |
| Tendencia de largo plazo (Girona) | radiancia TIR de flancos | ambas | 0,3 °C en años | no aplica | no | 5 volcanes, incluye Calbuco | no | JPL | experimental, baja prioridad |

## 8. Recomendación

### 8.1 Mantener en producción: la vía MIROVA en los tres sensores, con la VRP MIR

**Por qué.** Es el método con más validación publicada en volcanes como los nuestros (Reath et al. 2019a y b; Campus
et al. 2022 en Láscar), usado por 15 a 17 observatorios, físicamente coherente con la FRP de NASA, y VRP Chile ya lo
reproduce con recall de 93,7 a 98,2 % y sin perder alertas protegidas (§6). Los intentos locales de hacerlo más
sensible por umbral (Test 1 integrado, laboratorio) compraron sensibilidad con falsas alarmas sin demostrar
anticipación, igual que predice la literatura (§5.5). Ninguna alternativa leída mostró una ventaja pareada y
reproducible sobre MIROVA en el MIR nocturno: la de RSDF no es pareada y la de HotLINK es contra una reimplementación
reoptimizada (§3.7, §3.8).

**Qué vigilar dentro de producción, sin cambiar el método:** la saturación de I4 (D38) y la proporción de pasadas a
cenit alto en cráteres profundos (§5.4), que la literatura señala como fuente de omisión.

### 8.2 Agregar en el perfil experimental

1. **TIRVolcH y VRP TIR sobre VIIRS I5 nocturno (prioridad 1).** Apunta a lo que MIROVA no ve (bajo unos 600 K):
   lagos de cráter (Copahue, Planchón-Peteroa), fumarolas, domos tibios; si lo cubre en volcanes chilenos está por
   medirse. Es del mismo grupo MIROVA y trabaja sobre escenas I5 nocturnas como las que procesa MIROVA (Aveni et al.
   2024, p. 5); VRP Chile ya baja las bandas I de VIIRS para su detector. Validación: omisión 16,37 % y falsas 1,82 %
   brutas en 22.918 escenas (Tabla 2, p. 14); potencia validada contra terreno en Vulcano (1,07 ± 0,37 MW contra
   1,22 ± 0,39 MW; p. 13). Costo: 12 escenas de referencia mensuales por volcán (p. 6) y la serie nocturna I5. **SIN
   DATO:** ningún caso chileno, ni tratamiento explícito de la nieve; el criterio de éxito local habría que
   preregistrarlo (por ejemplo, Las Sopas y los lagos del Peteroa como positivos, puntos de control como nulo). No
   publicar en el tablero operacional hasta validarlo.
2. **Capa SWIR diurna (ya en curso, piso A Massimetti/MOUNTS).** Como localizador del foco dentro del cráter y como
   vara independiente de lo muy caliente, no como detector de alerta. Validación publicada en Villarrica y Láscar
   (§3.6). Lo local ya mostró su límite: no ve el calor débil persistente (§6). Mantener la prospectiva preregistrada
   hasta el 2027-04-30 antes de juzgar.
3. **Medir el ruido de la SAMA en VIIRS I4 nocturno (estudio corto, sin cambio de detector).** Contar alertas
   nocturnas de VIIRS 375 m de un solo píxel sin señal coincidente en M13, como hace el filtro de NASA (Schroeder et
   al. 2014, p. PDF 7), y compararlas con MIROVA. Si MIROVA las publica igual, es paridad y sólo se documenta; si son
   ruido, es un candidato a filtro en experimental. **SIN DATO hoy.**
4. **Referencia temporal por píxel tipo RST (prioridad baja).** Rindió mejor que los demás con fondo frío en un solo
   caso (Augustine; Steffke y Harris 2011), y VRP Chile ya tiene historia larga en grilla fija, lo que abarata el requisito de archivo. Pero la
   ganancia esperada se solapa con la referencia mensual de TIRVolcH y con el laboratorio de umbrales, que no demostró
   anticipación. Abrirla sólo si TIRVolcH no cubre el caso.
5. **Tendencia de largo plazo de Girona et al. (2021) (prioridad baja).** Para unrest lento de años (tipo Calbuco),
   que ningún detector de focos ve. Complementa, no alerta.

### 8.3 No vale la pena (como detector o medida propia)

- **NTI de umbral fijo (MODVOLC):** pierde lo débil por diseño (Wright et al. 2002, p. PDF 20); en Latinoamérica sólo
  ve erupciones (Reath et al. 2019b, p. PDF 13).
- **Productos de fuego (FIRMS) como fuente de alertas:** en Láscar ven la mitad que MIROVA y detectan poco bajo 5 MW
  (Campus et al. 2022, p. 8 y 10); tienen filtros pensados para incendios (§3.5). Sí sirven como contraste de magnitud.
- **NHI como compuerta:** tasa basal local de 12 a 49 % según volcán (S131) y omisión publicada de 44 a 52 % en un volcán (Genzano
  et al. 2020). Sí como panel de contexto.
- **Dozier como medida operacional:** necesita supuestos de temperatura y canales sin saturar (Coppola 2025, p. 337);
  la VRP MIR no los necesita.
- **Aprendizaje automático publicado:** validaciones dentro de los mismos volcanes y comparaciones no pareadas con
  MIROVA (§3.7). Revisar si aparece una validación independiente por volcán; HotLINK sería el candidato, sólo para el
  día.
- **RSDF:** no aporta una comparación pareada con MIROVA y es de otra escuela (§3.8).

### 8.4 Lo que queda SIN DATO

- Desempeño de TIRVolcH, VRP TIR, RST y Girona en volcanes chilenos.
- Ruido de la SAMA en las alertas nocturnas de VIIRS 375 m de VRP Chile y de MIROVA.
- Geoestacionario GOES ABI para seguir erupciones en los Andes.
- Costo en dinero de operar cualquiera de los sistemas.
- Contenido de los artículos cerrados: Dozier (1981), Pergola et al. (2004), Marchese et al. (2011), Pergola et al.
  (2015), Gouhier et al. (2016).
- El cálculo detrás del «22 % más y 12 % menos» de HotLINK.
- La temperatura mínima de validez de la VRP MIR, que el grupo MIROVA da como 200 °C, 500 K o 600 K según el
  artículo.

## 9. Bibliografía verificada (DOI cotejados en Crossref el 2026-12-13)

Leídas:

- Amato E, Corradino C, Torrisi F, Del Negro C (2023) A deep convolutional neural network for detecting volcanic
  thermal anomalies from satellite images. Remote Sensing 15:3718. https://doi.org/10.3390/rs15153718
- Aveni S, Laiolo M, Campus A, Massimetti F, Coppola D (2024) TIRVolcH: Thermal Infrared Recognition of Volcanic
  Hotspots. Remote Sensing of Environment 315:114388. https://doi.org/10.1016/j.rse.2024.114388
- Aveni S, Pailot-Bonnétat S, Rouwet D, Harris AJL, Coppola D (2025) Volcanic radiative power retrieval from
  moderate-to-low-temperature features using a single TIR band. Geophysical Research Letters 52:e2024GL113324.
  https://doi.org/10.1029/2024GL113324
- Blackett M (2014) Early analysis of Landsat-8 Thermal Infrared Sensor imagery of volcanic activity. Remote Sensing
  6:2282-2295. https://doi.org/10.3390/rs6032282
- Campus A, Laiolo M, Massimetti F, Coppola D (2022) The transition from MODIS to VIIRS for global volcano thermal
  monitoring. Sensors 22:1713. https://doi.org/10.3390/s22051713
- Cariello S, Corradino C, Torrisi F, Del Negro C (2024) Cascading machine learning to monitor volcanic thermal
  activity using orbital infrared data. Remote Sensing 16:171. https://doi.org/10.3390/rs16010171 (Crossref la fecha
  en 2023, publicación en línea)
- Cariello S, Malaguti AB, Corradino C, Del Negro C (2025) V-STAR: a cloud-based tool for satellite detection and
  mapping of volcanic thermal anomalies. GeoHazards 6:24. https://doi.org/10.3390/geohazards6020024
- Coppola D (2025) Thermal monitoring of volcanoes from space. En: Spica Z, Caudron C (eds) Modern Volcano Monitoring,
  Advances in Volcanology, Springer, pp. 325-364. https://doi.org/10.1007/978-3-031-86841-2_11
- Coppola D, Laiolo M, Piscopo D, Cigolini C (2013) Rheological control on the radiant density of active lava flows
  and domes. Journal of Volcanology and Geothermal Research 249:39-48. https://doi.org/10.1016/j.jvolgeores.2012.09.005
- Coppola D, Laiolo M, Cigolini C, Delle Donne D, Ripepe M (2016) Enhanced volcanic hot-spot detection using MODIS IR
  data: results from the MIROVA system. Geological Society, London, Special Publications 426:181-205.
  https://doi.org/10.1144/SP426.5 (Crossref la fecha en 2015, publicación en línea)
- Coppola D, Laiolo M, Cigolini C, Massimetti F, Delle Donne D, Ripepe M, et al. (2020) Thermal remote sensing for
  global volcano monitoring: experiences from the MIROVA system. Frontiers in Earth Science 7:362.
  https://doi.org/10.3389/feart.2019.00362
- Coppola D, Valade S, Masias P, Laiolo M, Massimetti F, Campus A, et al. (2022) Shallow magma convection evidenced by
  excess degassing and thermal radiation during the dome-forming Sabancaya eruption (2012-2020). Bulletin of
  Volcanology 84:16. https://doi.org/10.1007/s00445-022-01523-1
- Coppola D, Cardone D, Laiolo M, Aveni S, Campus A, Massimetti F (2023) Global radiant flux from active volcanoes: the
  2000-2019 MIROVA database. Frontiers in Earth Science 11:1240107. https://doi.org/10.3389/feart.2023.1240107
- Coppola D, Laiolo M, Aveni S, Campus A, Massimetti F (2026) The Global Volcanic Radiative Power (VRP) Dataset:
  twenty-five years of Middle InfraRed satellite observations (2000-2025). Scientific Data 13:1760 (leído como
  versión «article in press»; Crossref la da publicada el 2026-08-18). https://doi.org/10.1038/s41597-026-08100-7
- Corradino C, Amato E, Torrisi F, Del Negro C (2022) Data-driven random forest models for detecting volcanic hot spots
  in Sentinel-2 MSI images. Remote Sensing 14:4370. https://doi.org/10.3390/rs14174370
- Corradino C, Malaguti AB, Ramsey MS, Del Negro C (2024) Quantitative assessment of volcanic thermal activity from
  space using an isolation forest machine learning algorithm. Remote Sensing 16:2001. https://doi.org/10.3390/rs16112001
- Corradino C (2025) How artificial intelligence and Earth observation satellites are re-shaping volcano monitoring.
  Annals of Geophysics 68(2):V228. https://doi.org/10.4401/ag-9216
- Dhage RR (2025) Systematic absence of low-confidence nighttime fire detections in VIIRS active fire product. arXiv
  preprint 2510.26816 (sin revisión por pares).
- Di Bella GS, Corradino C, Cariello S, Torrisi F, Del Negro C (2024) Advancing volcanic activity monitoring: a
  near-real-time approach with remote sensing data fusion for radiative power estimation. Remote Sensing 16:2879.
  https://doi.org/10.3390/rs16162879
- Falconieri A, Marchese F, Ciancia E, Genzano N, Mazzeo G, Pietrapertosa C, Pergola N, Plank S, Filizzola C (2025)
  Exploring the potential of a Normalized Hotspot Index in supporting the monitoring of active volcanoes through SLSTR
  SWIR data. Sensors 25:1658. https://doi.org/10.3390/s25061658
- Filizzola C, Mazzeo G, Marchese F, Pietrapertosa C, Pergola N (2025) The contribution of MTG-FCI observations to the
  monitoring of thermal volcanic activity: the Mount Etna February-March 2025 eruption. Remote Sensing 17:2102.
  https://doi.org/10.3390/rs17122102
- Genzano N, Pergola N, Marchese F (2020) A Google Earth Engine tool to investigate, map and monitor volcanic thermal
  anomalies at global scale by means of mid-high spatial resolution satellite data. Remote Sensing 12:3232.
  https://doi.org/10.3390/rs12193232
- Giglio L, Schroeder W, Justice CO (2016) The collection 6 MODIS active fire detection algorithm and fire products.
  Remote Sensing of Environment 178:31-41. https://doi.org/10.1016/j.rse.2016.02.054 (leído como manuscrito de autor,
  PMC6110110)
- Giglio L, Schroeder W, Hall JV, Justice CO (2021) MODIS Collection 6 and Collection 6.1 Active Fire Product User's
  Guide, version 1.0. University of Maryland (sin DOI).
- Girona T, Realmuto V, Lundgren P (2021) Large-scale thermal unrest of volcanoes for years prior to eruption. Nature
  Geoscience 14:238-241. https://doi.org/10.1038/s41561-021-00705-4
- Lacava T, Marchese F, Pergola N, Tramutoli V, Coviello I, Faruolo M, Paciello R, Mazzeo G (2011) RSTVOLC
  implementation on MODIS data for monitoring of thermal volcanic activity. Annals of Geophysics 54(5):536-542.
  https://doi.org/10.4401/ag-5337
- Layana S, Aguilera F, Rojo G, Vergara Á, Salazar P, Quispe J, Urra P, Urrutia D (2020) Volcanic Anomalies Monitoring
  System (VOLCANOMS), a low-cost volcanic monitoring system based on Landsat images. Remote Sensing 12:1589.
  https://doi.org/10.3390/rs12101589
- Li F, Zhang X, Kondragunta S, Csiszar I (2018) Comparison of fire radiative power estimates from VIIRS and MODIS
  observations. Journal of Geophysical Research: Atmospheres 123:4545-4563. https://doi.org/10.1029/2017JD027823
- Marchese F, Genzano N, Neri M, Falconieri A, Mazzeo G, Pergola N (2019) A multi-channel algorithm for mapping volcanic
  thermal anomalies by means of Sentinel-2 MSI and Landsat-8 OLI data. Remote Sensing 11:2876.
  https://doi.org/10.3390/rs11232876
- Massimetti F, Coppola D, Laiolo M, Valade S, Cigolini C, Ripepe M (2020) Volcanic hot-spot detection using
  SENTINEL-2: a comparison with MODIS-MIROVA thermal data series. Remote Sensing 12:820.
  https://doi.org/10.3390/rs12050820
- Pergola N, Marchese F, Tramutoli V, Filizzola C, Ciampa M (2008) Advanced satellite technique for volcanic activity
  monitoring and early warning. Annals of Geophysics 51(1):287-301. https://doi.org/10.4401/ag-3049
- Pritchard ME, Poland M, Reath K, et al. (2022) Optimizing satellite resources for the global assessment and
  mitigation of volcanic hazards: suggestions from the USGS Powell Center Volcano Remote Sensing Working Group. USGS
  Scientific Investigations Report 2022-5116. https://doi.org/10.3133/sir20225116
- Reath K, Pritchard ME, Moruzzi S, Alcott A, Coppola D, Pieri D (2019a) The AVTOD (ASTER Volcanic Thermal Output
  Database) Latin America archive. Journal of Volcanology and Geothermal Research 376:62-74.
  https://doi.org/10.1016/j.jvolgeores.2019.03.019
- Reath K, Pritchard M, Poland M, Delgado F, Carn S, Coppola D, et al. (2019b) Thermal, deformation, and degassing
  remote sensing time series (CE 2000-2017) at the 47 most active volcanoes in Latin America. Journal of Geophysical
  Research: Solid Earth 124:195-218. https://doi.org/10.1029/2018JB016199
- Saunders-Shultz P, Lopez T, Dietterich H, Girona T (2024) Automatic identification and quantification of volcanic
  hotspots in Alaska using HotLINK. Frontiers in Earth Science 12:1345104. https://doi.org/10.3389/feart.2024.1345104
- Schroeder W, Oliva P, Giglio L, Csiszar IA (2014) The new VIIRS 375 m active fire detection data product: algorithm
  description and initial assessment. Remote Sensing of Environment 143:85-96. https://doi.org/10.1016/j.rse.2013.12.008
- NASA (2016) VIIRS 375 m Active Fire Detection and Characterization, Algorithm Theoretical Basis Document 1.0,
  diciembre de 2016 (sin DOI; autoría no cotejada en esta lectura); y VIIRS 375 m & 750 m Active Fire Detection Data
  Sets, Product User's Guide v1.3, diciembre de 2017 (PI W. Schroeder; sin DOI).
- Steffke AM, Harris AJL (2011) A review of algorithms for detecting volcanic hot spots in satellite infrared data.
  Bulletin of Volcanology 73:1109-1137. https://doi.org/10.1007/s00445-011-0487-7
- Torrisi F, Amato E, Corradino C, Del Negro C (2023) The FastVRP automatic platform for the thermal monitoring of
  volcanic activity using VIIRS and SLSTR sensors. Annals of Geophysics 65(6):RS642. https://doi.org/10.4401/ag-8823
  (el PDF dice 2022; Crossref, 2023)
- Torrisi F, Di Bella GS, Corradino C, Cariello S, Malaguti AB, Del Negro C (2026) From MSG-SEVIRI to MTG-FCI:
  advancing volcanic thermal monitoring from geostationary satellites. Remote Sensing 18:6.
  https://doi.org/10.3390/rs18010006 (Crossref la fecha en 2025, publicación en línea)
- Valade S, Ley A, Massimetti F, D'Hondt O, Laiolo M, Coppola D, et al. (2019) Towards global volcano monitoring using
  multisensor Sentinel missions and artificial intelligence: the MOUNTS monitoring system. Remote Sensing 11:1528.
  https://doi.org/10.3390/rs11131528
- Wooster MJ, Zhukov B, Oertel D (2003) Fire radiative energy for quantitative study of biomass burning: derivation
  from the BIRD experimental satellite and comparison to MODIS fire products. Remote Sensing of Environment 86:83-107.
  https://doi.org/10.1016/S0034-4257(03)00070-1
- Wright R, Flynn L, Garbeil H, Harris A, Pilger E (2002) Automated volcanic eruption detection using MODIS. Remote
  Sensing of Environment 82:135-155. https://doi.org/10.1016/S0034-4257(02)00030-5

Citadas pero NO leídas (acceso cerrado; DOI verificado en Crossref):

- Dozier J (1981) A method for satellite identification of surface temperature fields of subpixel resolution. Remote
  Sensing of Environment 11:221-229. https://doi.org/10.1016/0034-4257(81)90021-3
- Gouhier M, Guéhenneux Y, Labazuy P, Cacault P, Decriem J, Rivet S (2016) HOTVOLC: a web-based monitoring system for
  volcanic hot spots. Geological Society, London, Special Publications 426:223-241. https://doi.org/10.1144/sp426.31
- Marchese F, Filizzola C, Genzano N, Mazzeo G, Pergola N, Tramutoli V (2011) Assessment and improvement of a robust
  satellite technique (RST) for thermal monitoring of volcanoes. Remote Sensing of Environment 115:1556-1563.
  https://doi.org/10.1016/j.rse.2011.02.014
- Pergola N, Marchese F, Tramutoli V (2004) Automated detection of thermal features of active volcanoes by means of
  infrared AVHRR records. Remote Sensing of Environment 93:311-327. https://doi.org/10.1016/j.rse.2004.07.010
- Pergola N, Coviello I, Filizzola C, et al. (2015) A review of RSTVOLC, an original algorithm for automatic detection
  and near-real-time monitoring of volcanic hotspots from space. Geological Society, London, Special Publications
  426:55-72. https://doi.org/10.1144/sp426.1
- Wright R, Flynn LP, Garbeil H, Harris AJL, Pilger E (2004) MODVOLC: near-real-time thermal monitoring of global
  volcanism. Journal of Volcanology and Geothermal Research 135:29-49. https://doi.org/10.1016/j.jvolgeores.2003.12.008
