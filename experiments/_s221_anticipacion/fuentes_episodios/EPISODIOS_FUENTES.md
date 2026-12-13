# Episodios de inicio o aumento de actividad: fechas independientes del satélite térmico

Recopilado el 2026-12-13. Ventana pedida: 2025-02-15 a 2026-12-12 (prioridad 2026-03-17 a 2026-12-12).
11 volcanes: Láscar, Isluga, Lastarria, Tupungatito, Planchón-Peteroa, Nevados de Chillán, Copahue, Llaima,
Villarrica, Puyehue-Cordón Caulle, Chaitén.

## 0. Por qué importa la marca CIRCULAR y cómo se aplicó

Si la fecha de un episodio sale de una anomalía térmica satelital (MIROVA, MODVOLC, FIRMS, VIIRS, MODIS), comparar
contra ella cuándo «vio primero» un detector térmico es circular. Por eso cada fila separa:

- **Fecha del primer indicio independiente**: sismicidad, cámara (incandescencia, columna, cambio de perfil),
  sobrevuelo o terreno. Esa es la fecha utilizable.
- **CIRCULAR**: «Sí» si la fecha misma descansa en satélite térmico; «Parcial» si la fecha es independiente pero el
  documento que la contiene (por ejemplo, el cambio de alerta) también usa anomalías térmicas satelitales como
  fundamento; «No» si nada térmico satelital interviene en la fecha.
- Sentinel-2 (SWIR, alta resolución) se anota aparte: es satélite térmico distinto de MIROVA, pero sigue siendo
  satélite; donde aparece, se marca Parcial.

Las citas textuales son de menos de 15 palabras. Las que vienen de un PDF de SERNAGEOMIN o de un comunicado de
SEGEMAR se copiaron del texto extraído del documento. Las que vienen de prensa se tomaron de la lectura automática
de la nota y se marcan «(prensa)»; donde sólo hay paráfrasis se dice «paráfrasis, no textual».

## 1. Limitaciones de acceso (leer antes de usar la tabla)

1. **SERNAGEOMIN sufrió un ataque informático en diciembre de 2025** (comunicado del 2025-12-18,
   https://www.sernageomin.cl/comunicado-oficial/). El archivo antiguo de RAV mensuales por región
   (`rnvv.sernageomin.cl/rnvv/TI_Santiago_prod/reportes_LB/2025/RAV_*.pdf`) ya no se sirve: la URL devuelve la
   aplicación nueva (HTML de 814 bytes), no el PDF. Los RAV de 2025 sólo se vieron como fragmentos del buscador,
   no verificables.
2. **El sitio RNVV nuevo (desde 2026-10-28) es una aplicación JavaScript** cuyo backend
   (`rnvv-backend.sernageomin.cl:8443/api/...`) exige clave de API. No se usó.
3. **Smithsonian GVP** (volcano.si.edu) responde 403 con una página de verificación anti-bot, tanto a WebFetch
   como al navegador. No se intentó sortearla. Sólo se leyó el RSS semanal vigente (26 nov a 2 dic 2026). Lo que
   se cita de GVP salió de resúmenes del buscador y queda marcado como NO VERIFICADO.
4. **Wayback Machine** estaba «Temporarily Offline» al consultarla.
5. Fuentes que sí funcionaron: REAV en PDF de sernageomin.cl (36 REAV de Nevados de Chillán del 18-sep al
   28-oct-2026, el REAV del 15-jun-2026 y el de Villarrica del 4-sep-2026), noticias institucionales de
   sernageomin.cl (vía su API pública de WordPress, desde ene-2026), comunicados de SEGEMAR/OAVV en
   argentina.gob.ar, el último reporte de OAVV por volcán (oavv.segemar.gob.ar) y prensa chilena y argentina que
   cita REAV.

Consecuencia: 2026 está bien cubierto para Chillán y Villarrica; 2025 y los volcanes sin episodios mediáticos
(Isluga, Lastarria, Llaima, Chaitén) quedan con huecos.

## 2. Tabla de episodios

Columnas: volcán | primer indicio independiente (fecha y tipo) | fecha del reporte | URL | cita corta | CIRCULAR.

### 2.1 Nevados de Chillán (el mejor documentado)

| # | Primer indicio | Reporte | URL | Cita | CIRCULAR |
|---|---|---|---|---|---|
| CH1 | **Fines de febrero de 2026**: aumento sostenido de sismicidad de fluidos (día exacto SIN DATO) | REAV 2026-06-15 17:00 HL | https://www.sernageomin.cl/wp-content/uploads/2026/06/REAV_NevChillan_20260615_1700-1.pdf | «Desde finales de febrero de 2026, las estaciones de monitoreo» | No |
| CH2 | **2026-06-15** mañana: al menos cinco pulsos explosivos de ceniza (cámara/estaciones), columnas bajo 200 m; alerta Verde a Amarilla ese día | REAV 2026-06-15 y noticia institucional 2026-06-15 | https://www.sernageomin.cl/sernageomin-eleva-a-alerta-tecnica-amarilla-al-complejo-volcanico-nevados-de-chillan/ | «se registraron cinco explosiones menores de ceniza y gases» | No |
| CH3 | **2026-09-18** 14:10 HL: pulso eruptivo, columna de 380 m (cámara Andarivel) | REAV 2026-09-18 15:25 HL | https://www.sernageomin.cl/?safm_file=19&mode=view&sig=eed7793baf2e9f520d0bebcb7553b95003f43400aee01ba0939783fb8a9f1ef7 | «se registra un pulso eruptivo con generación de una columna» | No (el mismo REAV dice «Información satelital: Sin actividad destacable») |
| CH4 | **2026-09-22**: cambio del patrón sísmico (más LP y tremor) | REAV 2026-10-01 11:30 HL | https://www.sernageomin.cl/?safm_file=33&mode=view&sig=89e3089859117a95b175c5e8bd0481a742da3143faa397f739a2982b1535fc55 | «Desde el 22 de septiembre se observa un cambio en el patrón de sismicidad» | No |
| CH5 | **2026-09-25** (o días previos): incandescencia recurrente en cámaras, actividad en CE3; radio de exclusión a 2 km | REAV 2026-09-25 15:00 HL | https://www.sernageomin.cl/?safm_file=24&mode=view&sig=11e2d07985c489fcb9a3c8dfd03bd51d43575da56a8342917e1e785bdd91e090 | «por la presencia recurrente de incandescencia» | No |
| CH6 | **2026-09-27** 05:17 HL: explosión con incandescencia y balísticos, columna 900 m | REAV 2026-09-27 06:25 HL | https://www.sernageomin.cl/?safm_file=28&mode=view&sig=2a0d25aa06b351d939e9b615222197ca7bb15a32c0020a177a6bc77e1e5029f5 | «caracterizada por la incandescencia y emisión de material piroclástico» | No |
| CH7 | **2026-09-29**: cámaras muestran cambio del perfil topográfico desde el suroeste (nueva morfología: primer indicio del cuerpo efusivo o domo) | REAV 2026-10-01 11:30 HL | (misma URL de CH4) | «se identifica desde el 29 de septiembre un cambio en el perfil topográfico» | No para la fecha de cámara. Ojo: el mismo día hay anomalía en Sentinel-2 |
| CH8 | **2026-10-01**: SERNAGEOMIN concluye cuerpo efusivo en superficie | REAV 2026-10-01 11:30 HL | (misma URL de CH4) | «indican la presencia en superficie de un cuerpo efusivo» | **Parcial**: la conclusión combina cámaras, Sentinel-2 del 29-sep y «Mirova» VIIRS750/375 hasta 5,7 MW |
| CH9 | **2026-10-01**: escenario comunicado a la comunidad, «Lava o Domo» | Noticia institucional 2026-10-02 | https://www.sernageomin.cl/vecinos-y-autoridades-participaron-en-encuentro-informativo-sobre-nevados-de-chillan/ | «nuevo cuerpo efusivo (Lava o Domo) asociado a la actividad reciente» | No (no explicita base) |
| CH10 | **2026-10-04/05**: incandescencia permanente y balísticos de mayor alcance tras LP de DR 366 cm² | REAV 2026-10-05 04:10 HL | https://www.sernageomin.cl/?safm_file=35&mode=view&sig=a43e4d262195b24f335fe30b258d3fc1c22bc6a45be4da6e3683986e955cf708 | «presencia de incandescencia permanente en la zona de los cráteres activos» | Parcial (el REAV también cita MIROVA MODIS hasta 6 MW) |
| CH11 | **2026-10-27** madrugada: incandescencia y descenso de fragmentos incandescentes por ladera NW | REAV 2026-10-27 06:40 HL | https://www.sernageomin.cl/?safm_file=65&mode=view&sig=298e82ba09c43228ef60d72e67de74a849536047bb1c1bdb6b977bdde0b9fd51 | «descenso de fragmentos incandescentes por la ladera NW» | No |
| CH12 | **Sobrevuelo** con observación de «flujos de lava activos» (fecha del vuelo SIN DATO; nota del 2026-11-05) | Prensa 2026-11-05 | https://www.noticiasnqn.com.ar/noticias/2026/11/05/359592-nevados-de-chillan-especialistas-realizaron-tareas-de-monitoreo-sobre-el-volcan | «observaron la zona del cráter y flujos de lava activos» (prensa) | No |
| CH13 | 16 al 30-nov-2026: flujos piroclásticos proximales hasta 500 m, incandescencia nocturna; columna máx. 2.380 m el 27-nov | Reporte OAVV/SEGEMAR 16-30 nov 2026 | https://oavv.segemar.gob.ar/scripts/show_reporte.php?id_volcan=10&popup=0 | «flujos piroclásticos de alcance proximal de hasta de 500 m» | No para las observaciones de cámara; el mismo reporte cita MIROVA 93 MW el 26-nov |

Notas Chillán:
- Primera incandescencia en los REAV accesibles: 25-sep-2026. No se encontró ningún REAV ni noticia con
  incandescencia entre el 15-jun y el 18-sep. Los REAV del 22, 23 y 26-sep dicen que el mal tiempo impidió ver.
- Nivel: Amarilla desde el 2026-06-15; desde el 2026-10-28 el sistema cambió a Estados de Actividad Volcánica y
  Chillán quedó en **EAV 3** (erupción menor): https://www.sernageomin.cl/sernageomin-refuerza-operatividad-de-estaciones-de-monitoreo-en-nevados-de-chillan/
- SEGEMAR replicó la Amarilla el 2026-06-16:
  https://www.argentina.gob.ar/noticias/se-eleva-alerta-amarilla-el-cv-nevados-de-chillan-en-chile

### 2.2 Villarrica

| # | Primer indicio | Reporte | URL | Cita | CIRCULAR |
|---|---|---|---|---|---|
| VI1 | Feb-mar 2026: sobrevuelo ve reaparecer el lago de lava, más alto que en meses previos (fecha del vuelo SIN DATO en fuente leída; GVP diría 6-mar, NO VERIFICADO) | Prensa 2026-03-10 | https://www.anbariloche.com.ar/noticias/2026/03/10/102890-reportan-un-aumento-de-actividad-en-el-volcan-villarrica | «reapareció el lago de lava» (prensa) | No para el sobrevuelo. Según resumen de GVP (no verificado), el satélite ya mostraba calentamiento en la segunda mitad de febrero: el satélite podría ir adelante |
| VI2 | **2026-06-03**: incandescencia aislada en cámaras, luego más frecuente; alerta Verde | REAV 2026-06-05 22:50 HL (vía prensa 2026-06-06) | https://www.meganoticias.cl/nacional/524001-sernageomin-continua-con-la-vigilancia-en-tiempo-real-del-volcan-villarrica-pequenas-explosiones-superficiales-de-baja-energia-06-06-2026.html | «de forma aislada desde el pasado miércoles 3 de junio» (prensa) | No para la fecha de cámara; Parcial para el reporte (menciona aumento de radiancia térmica satelital) |
| VI3 | **Noche del 2026-08-16**: incandescencia intermitente; persistente el 18-ago a las 01:48 | REAV 2026-08-18 08:10 HL (vía prensa) | https://www.radioagricultura.cl/noticias/nacional/volcan-villarrica-registra-cambio-en-su-actividad-superficial-mantiene-alerta-tecnica-verde_20260818/ | paráfrasis, no textual: intermitente desde la noche del 16 de agosto | Parcial: el REAV cita Mirova VIIRS375 1,86 MW y Sentinel-2 |
| VI4 | **2026-08-22** 12:32: emisión de piroclastos de baja altura (cámara), columna ~60 m; incandescencia nocturna | REAV 2026-08-22 (vía prensa) | https://www.t13.cl/noticia/nacional/mantiene-alerta-verde-sernageomin-detecta-emision-piroclastos-volcan-villarrica-22-8-2026 | «episodios de emisión de piroclastos de baja altura» (prensa) | Parcial (la nota agrega que las plataformas satelitales siguen viendo anomalías) |
| VI5 | **2026-08-29**: episodio sísmico de fluidos con caída brusca del RSAM; luego tremor cíclico | REAV 2026-09-04 18:00 HL | https://www.sernageomin.cl/wp-content/uploads/2026/09/REAV_Villarrica_20260904_1800.pdf | «El día 29 de agosto, un episodio sísmico asociado a la dinámica de fluidos» | No |
| VI6 | **2026-09-04**: alerta Verde a Amarilla (ascenso del lago de lava) | REAV y noticia 2026-09-04 | https://www.sernageomin.cl/sernageomin-eleva-alerta-tecnica-volcanica-del-villarrica-de-verde-a-amarilla/ | «compatible con un ascenso del lago de lava hacia niveles más superficiales» | **Parcial**: fundamenta también con «señales satelitales indicativas de un aumento de la temperatura superficial» |

Nota Villarrica: OAVV 16 al 31-oct-2026 mantiene Amarilla pero «no se detectaron anomalías térmicas» y sin cambios
morfológicos (https://oavv.segemar.gob.ar/scripts/show_reporte.php?id_volcan=11&popup=0). Sirve como tramo
«amarillo y frío».

### 2.3 Láscar

| # | Primer indicio | Reporte | URL | Cita | CIRCULAR |
|---|---|---|---|---|---|
| LA1 | **2025-02-07**: sismo LP armónico DR 4 cm²; **2025-02-11** columna de gases sobre 2 km | SEGEMAR/OAVV 2025-02-13 | https://www.argentina.gob.ar/noticias/se-eleva-alerta-amarilla-el-vn-lascar-en-chile | «una columna de gases la cual superó los 2 km sobre el cráter» | No para las fechas; Parcial para la Amarilla (cita «anomalía térmica con un valor de 1 Mw») |
| LA2 | **2025-02-12/13**: alerta a Amarilla (antes del inicio de la ventana, 15-feb) | idem | idem | «se aumenta el nivel de alerta técnica del Volcán Lascar a color AMARILLO» | Parcial |
| LA3 | **Comienzos de febrero de 2026**: cambios de parámetros; **2026-02-09** columna de desgasificación sobre 1000 m (cámara); **2026-02-27 a 2026-03-02** enjambre sísmico (REAV del 27-feb) | SEGEMAR/OAVV 2026-03-06 | https://www.argentina.gob.ar/noticias/se-eleva-alerta-amarilla-el-volcan-lascar-en-chile-0 | «columna de desgasificación que superó los 1000 m sobre el nivel del cráter» | No para 9-feb y 27-feb |
| LA4 | **2026-03-05**: alerta Verde a Amarilla, zona de 3 km, perímetro Senapred 5 km | Noticia institucional 2026-03-05 | https://www.sernageomin.cl/sernageomin-eleva-alerta-tecnica-amarilla-para-el-volcan-lascar/ | «un aumento sostenido de la sismicidad volcano-tectónica» | **Parcial**: cita «incremento en la radiancia térmica» por sensores satelitales |
| LA5 | Regreso a Verde: reporte OAVV del 1 al 15-abr-2026 (día exacto SIN DATO); perímetro cancelado el 2026-05-13 | OAVV 1-15 abr 2026; prensa 2026-05-13 | https://oavv.segemar.gob.ar/scripts/show_reporte.php?id_volcan=14&popup=0 ; https://www.meganoticias.cl/nacional/522016-cancelan-perimetro-seguridad-volcan-lascar-estabilidad-actividad-sismica-san-pedro-atacama-13-05-2026.html | «se disminuye el nivel de alerta técnica para el Volcán Lascar, cambiando a nivel VERDE» | No |

Láscar 2025: no se encontró la fecha de regreso a Verde (SIN DATO). Incandescencia en 2025-2026: SIN DATO.

### 2.4 Planchón-Peteroa

| # | Primer indicio | Reporte | URL | Cita | CIRCULAR |
|---|---|---|---|---|---|
| PP1 | **2025-07-10**: aumento de sismicidad LP y tremor; RSAM máximo el 16-jul | SEGEMAR/OAVV 2025-07-18 | https://www.argentina.gob.ar/noticias/se-eleva-alerta-amarilla-el-complejo-volcanico-planchon-peteroa-en-mendoza | «desde el pasado jueves 10 de julio del corriente año» | No |
| PP2 | **2025-07-18**: alerta Verde a Amarilla (SERNAGEOMIN y Senapred) | Prensa 2025-07-18 | https://www.emol.com/noticias/Nacional/2025/07/18/1172563/alerta-amarilla-volcanico-planchonpeteroa.html | (no se leyó la nota; fecha confirmada por SEGEMAR y Meganoticias) | No |
| PP3 | **2025-10-09** tarde: pulso de ceniza, columna de 840 m (cámaras) | Prensa 2025-10-09 | https://www.meganoticias.cl/nacional/502084-pulso-cenizas-erupcion-complejo-volcanico-planchon-peteroa-maule-9-10-2025.html | «pulso de cenizas» (prensa) | No. Un resumen del buscador atribuye a SEGEMAR ceniza fina «desde el 3 de octubre» (NO VERIFICADO) |
| PP4 | 2025-11-06 pulso de 1.100 m; 2025-11-13 columna de 1.860 m (REAV) | Prensa | https://www.meganoticias.cl/nacional/505269-volcan-planchon-peteroa-nueva-actividad-senapred-nuevos-episodios-maule-alerta-13-11-2025.html | (no se leyó la nota completa) | No |
| PP5 | Regreso a Verde: abril de 2026 (día exacto SIN DATO; nota del 2026-04-20) | Prensa 2026-04-20 | https://www.24horas.cl/regiones/zona-centro/maule/senapred-mantiene-alerta-temprana-preventiva-en-el-maule-pese-a-baja-de | «No se han observado cambios en la desgasificación, anomalías térmicas o deformación» (prensa) | No |

### 2.5 Otros volcanes (episodios sísmicos sin señal superficial y controles)

| # | Volcán | Indicio | Reporte | URL | Cita | CIRCULAR |
|---|---|---|---|---|---|---|
| TU1 | Tupungatito | **2025-03-23/24**: enjambre VT (M 3,6 y 3,2, unos 20 sismos); Verde | Prensa 2025-03-24 | https://www.elmostrador.cl/noticias/pais/2025/03/24/senapred-reporta-sismos-en-volcan-tupungatito-y-decreta-alerta-verde/ | «alrededor de otros 20 sismos de características similares» (prensa) | No |
| TU2 | Tupungatito | **2026-02-01** 21 a 23 h: enjambre de 230 sismos VT, sin cambios superficiales; Verde | Prensa 2026-02-02 | https://www.losandes.com.ar/sociedad/mas-200-temblores-2-horas-enjambre-sismico-el-volcan-tupungatito-y-posibles-consecuencias-activan-alerta-n5979014 | «no se han detectado cambios en la actividad superficial del volcán» (prensa) | No |
| PC1 | Puyehue-Cordón Caulle | **2026-01-07** (miércoles): enjambre de 143 sismos VT de baja energía; Verde | Prensa 2026-01-09 | https://www.biobiochile.cl/noticias/nacional/region-de-los-lagos/2026/01/09/senapred-descarta-riesgos-tras-enjambre-sismico-en-complejo-volcanico-puyehue-cordon-caulle.shtml | «no muestra indicadores que sugieran un riesgo inminente» (prensa) | No |
| PC2 | Puyehue-Cordón Caulle | Amarilla desde abril de 2024; aún Amarilla el 2025-09-14; Verde en el RAV de octubre de 2025 (fecha del cambio SIN DATO) | Prensa 2025-09-14 y fragmento de RAV | https://www.elcordillerano.com.ar/noticias/2025/09/14/220869-preocupacion-de-vecinos-por-el-puyehue-cordon-caulle-cual-es-la-situacion | (sin cita verificada) | No |

## 3. Tiempo tranquilo documentado (controles)

| Volcán | Período | Qué se documenta | Fuente | Solidez |
|---|---|---|---|---|
| Copahue | 1 al 30-nov-2026 | Verde; cámaras sin actividad superficial; MIROVA sin anomalías; laguna seca y nevada | https://oavv.segemar.gob.ar/scripts/show_reporte.php?id_volcan=2&popup=0 | Alta para ese mes. Sin episodios encontrados en 2025-2026 (ninguna noticia de SERNAGEOMIN 2026 ni de SEGEMAR) |
| Planchón-Peteroa | 1 al 30-nov-2026 | Verde; 20 anomalías VIIRS375 de «muy baja magnitud», máx. 0,3 MW (útil como piso de ruido) | https://oavv.segemar.gob.ar/scripts/show_reporte.php?id_volcan=3&popup=0 | Alta |
| Tupungatito | 1 al 30-nov-2026 | Verde; 8 anomalías VIIRS375 de muy baja potencia, máx. 0,2 MW; laguna con vapor «común» | https://oavv.segemar.gob.ar/scripts/show_reporte.php?id_volcan=6&popup=0 | Alta |
| Villarrica | 16 al 31-oct-2026 | Amarilla pero sin anomalías térmicas ni cambios morfológicos | https://oavv.segemar.gob.ar/scripts/show_reporte.php?id_volcan=11&popup=0 | Alta |
| Láscar | abr a may-2026 | Verde desde el reporte OAVV 1-15 abr; sismicidad baja, sin cambios morfológicos (13-may) | ver LA5 | Media |
| Puyehue-Cordón Caulle | oct-2025 a 2026 | Verde; el enjambre de ene-2026 fue sólo sísmico | ver PC1, PC2 | Media |
| Llaima | oct-2025 | Verde, sismicidad baja (sólo fragmento del RAV Araucanía 2025-11-06 en el buscador; PDF ya no disponible) | https://rnvv.sernageomin.cl/rnvv/TI_Santiago_prod/reportes_LB/2025/RAV_20251106_Araucania_v10.pdf | Baja (NO VERIFICADO) |
| Chaitén | sep-2025 | Paso a Verde según fragmento de RAV Los Lagos (PDF no disponible) | https://rnvv.sernageomin.cl/rnvv/TI_Santiago_prod/reportes_LB/2025/RAV_20250909_LosLagos_v16.pdf | Baja (NO VERIFICADO) |
| Isluga | toda la ventana | SIN DATO (sólo un titular de VolcanoDiscovery «unrest», oct-2026, sin fuente primaria) | | Nula |
| Lastarria | toda la ventana | SIN DATO | | Nula |

Además, las noticias institucionales de sernageomin.cl de enero a diciembre de 2026 sólo anuncian cambios de alerta
para Láscar (5-mar), Nevado de Longaví (22-may, fuera de los 11), Nevados de Chillán (15-jun) y Villarrica (4-sep).
Ninguno para Isluga, Lastarria, Tupungatito, Planchón-Peteroa, Copahue, Llaima, Puyehue-Cordón Caulle ni Chaitén.
Esto sugiere ausencia de subidas de alerta en 2026 para esos ocho, pero no prueba ausencia de actividad menor (las
bajadas a Verde, como la de Láscar en abril, tampoco aparecen ahí).

## 4. Lectura para el estudio

1. **Episodio más limpio para comparar con detectores térmicos: Nevados de Chillán, fase efusiva.** La fecha
   independiente es el **2026-09-29** (cambio de perfil en cámaras), con incandescencia en cámaras desde el
   **2026-09-25** y pulsos eruptivos desde el **2026-09-18**. El 18-sep el propio REAV dice que el satélite no veía
   nada destacable. La declaración formal del cuerpo efusivo (1-oct) es Parcial porque cita MIROVA.
2. **Villarrica tiene tres subidas independientes en 2026** (3-jun, 16-ago, 29-ago a 4-sep). En las tres los
   reportes ya mencionan satélite térmico, y en feb-2026 el calentamiento satelital habría precedido al sobrevuelo:
   en Villarrica el satélite puede ir adelante de las cámaras, lo que conviene preregistrar como posibilidad.
3. **Láscar 2026** tiene fechas sísmicas y de cámara (9-feb, 27-feb) independientes; la subida a Amarilla (5-mar) es
   Parcial.
4. **Planchón-Peteroa 2025** es episodio sísmico (10-jul) con ceniza posterior (9-oct); útil para preguntar si un
   detector térmico ve algo en emisiones de ceniza freáticas.
5. Los enjambres VT de Tupungatito y Puyehue-Cordón Caulle sin cambio superficial sirven como negativos: un detector
   térmico no debería «anticiparlos».

## 5. Cómo se obtuvo cada dato (trazabilidad)

- REAV de Chillán: lista de 37 enlaces en https://www.sernageomin.cl/alertas-volcanicas/complejo-volcanico-nevados-de-chillan/
  (descargados y leídos con PyMuPDF; 36 PDF válidos, 2 sin texto extraíble: emitidos el 28-oct 18:15 y 19:05).
- Noticias institucionales: API pública `https://www.sernageomin.cl/wp-json/wp/v2/posts?search=...` (2025-02 en
  adelante; el sitio sólo tiene entradas desde ene-2026, salvo el comunicado del ciberataque).
- SEGEMAR/OAVV: comunicados en argentina.gob.ar (texto leído del HTML) y último reporte por volcán en
  `oavv.segemar.gob.ar/scripts/show_reporte.php?id_volcan=N&popup=0` (2 Copahue, 3 Planchón-Peteroa, 6 Tupungatito,
  10 Nevados de Chillán, 11 Villarrica, 14 Láscar).
- Prensa: notas leídas una a una; las citas de prensa provienen de la lectura automática de la página.
