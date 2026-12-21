# Bibliografía de la capa SWIR diurna (S216, 2026-12-09)

Tarea del 2026-12-09: sumar a la plataforma la capa SWIR de día (20 a 30 m, Sentinel-2 y Landsat 8/9) en
dos pisos. El **piso A** replica la capa OLI/MSI de MIROVA; el **piso B** es experimental y aplica el método de
VOLCANOMS. Código en `swir/` (fuera de `pipeline/`), página `frontend/swir.html`.

**Dónde están los PDF.** En la carpeta local `documentacion/` del checkout de Nicolás, que no se versiona
(`.gitignore`: el repo es público y no todos los PDF permiten redistribuirse). Una versión más detallada de estas
entradas está en `documentacion/BIBLIOGRAPHY_SYNTHESIS.md` §11. Las páginas citadas son las del PDF, leídas en el
texto extraído con PyMuPDF; las ecuaciones hay que mirarlas renderizadas (A95), porque la capa de texto las desordena.

**Qué autoridad tiene cada uno.** Sólo Massimetti et al. 2020 es MIROVA core (`docs/MISSION.md`, pregunta 1) y es la
única autoridad del piso A. Layana et al. 2020 manda en el piso B, que va rotulado «No es MIROVA». Los demás son
contexto o comparación (A9: MIROVA es Torino, Firenze y Sapienza).

### Massimetti et al. 2020: detección de puntos calientes con Sentinel-2 (piso A, MIROVA core)
- **Referencia**: Massimetti F., Coppola D., Laiolo M., Valade S., Cigolini C., Ripepe M. (2020). *Volcanic Hot-Spot
  Detection Using SENTINEL-2: A Comparison with MODIS-MIROVA Thermal Data Series*. Remote Sensing 12(5):820.
  DOI 10.3390/rs12050820. Licencia CC BY.
- **PDF**: `documentacion/remotesensing-12-00820-v4.pdf` (versión publicada, 32 p.); texto en
  `documentacion/massimetti2020_extracted.txt`.
- **Rol**: el paper dice que el algoritmo corre en MOUNTS y que se integrará a MIROVA (p. 4; Landsat como perspectiva,
  p. 27). Que es el de la capa OLI/MSI de MIROVA lo respalda la tesis de Massimetti (cap. 5, arquitectura NRT de
  Sentinel-2 y Landsat 8 dentro de MIROVA), no este paper. Autoridad del piso A.
- **Valida**: Sentinel-2 L1C en reflectancia TOA, bandas B8A, B11 y B12 a 20 m (p. 5 y 6); recorte de 10 km
  (501 × 501 píxeles) centrado en la cumbre del catálogo GVP (p. 5); paso 1, pruebas α, β, S y γ derivadas de Hotmap
  (Ec. 1 a 4, p. 7); paso 2, cúmulos e índice térmico TI = ρ8a + ρ11 + ρ12 (Ec. 5, p. 7); paso 3, los cúmulos de 9 píxeles
  o menos se conservan y los mayores se recortan con TIflex o con el percentil 30 del TI (Ec. 6 y 7, p. 8). Salida:
  S2Pix, el número de píxeles calientes.
- **NO aborda**: Landsat queda como posibilidad (p. 27); la tesis de Massimetti (cap. 3) usa ρ5, ρ6 y ρ7 de Landsat 8.
  El paper no fija la conectividad de los cúmulos, qué significa «rodeado» en γ ni cómo se calcula TIflex más allá de
  «la máxima diferencia con la normal teórica»: son decisiones propias del port, declaradas en el código.
- **Aplicabilidad**: piso A en los 11 Tier A. Vara externa independiente: `S2Pix` de MOUNTS.

### Layana et al. 2020: VOLCANOMS (piso B, experimental)
- **Referencia**: Layana S., Aguilera F., Rojo G., Vergara Á., Salazar P., Quispe J., Urra P., Urrutia D. (2020).
  *Volcanic Anomalies Monitoring System (VOLCANOMS), a Low-Cost Volcanic Monitoring System Based on Landsat Images*.
  Remote Sensing 12(10):1589. DOI 10.3390/rs12101589. Licencia CC BY. UCN y Ckelar Volcanes.
- **PDF**: `documentacion/Volcanic_Anomalies_Monitoring_System_VOLCANOMS_a_L.pdf`.
- **Rol**: método del piso B, que va rotulado «No es MIROVA».
- **Valida**: Landsat TM, ETM+ y OLI; método píxel a píxel (la NIR predice el reflejo solar en SWIR, Ec. 8 y 9);
  umbral μ + 3σ de los píxeles no térmicos en NIR y SWIR (Ec. 10); en la banda TIR, μ + 2σ (Ec. 33, según Blackett);
  radiancia térmica integrada en SWIR1, SWIR2 y TIR; temperatura de brillo y flujo radiativo del TIR.
- **NO aborda**: proceso automático (la región, la marca de píxeles y la verificación de falsos positivos por reflejo,
  azufre o roca alterada son manuales); Sentinel-2. El código del grupo no tiene licencia publicada y no se copia: se
  usa el método citado (el único repositorio público del grupo, `godiecl/varis`, no tiene licencia). Reemplazar el paso manual es una divergencia propia que el código declara.
- **Aplicabilidad**: piso B sobre los mismos píxeles del piso A. Casos del paper para validar: Láscar, máximo de SWIR1
  del 2013-04-28 (372 W/m²/sr/µm; el de SWIR2 es del 2013-05-14; el paper no dice el sensor y en abril de 2013
  operaban ETM+ y OLI; p. 24, Fig. 10) y Villarrica, OLI del 2015-02-06 (Fig. 6, p. 18). S221: esas dos fechas son
  de OLI (no hay ETM+ esos días en la órbita de Láscar), la Fig. 10 es una barra por imagen y pone los dos máximos con
  las fechas cruzadas respecto del texto; comparación completa en `experiments/_s221_piso_b/INFORME.md`.

### Material suplementario S1 de Layana 2020: informe VIPS de ejemplo
- **PDF**: `documentacion/Layana_2020_RemoteSens_suplementario_S1_VIPS.pdf` (5 p.).
- **Rol**: muestra los parámetros por defecto del sistema VIPS (emisividad espectral, radiancia atmosférica
  ascendente, transmisividad) en un informe de Láscar (p. 1). Se citan como «valor por defecto de VIPS», no como
  constantes físicas generales.

### Blackett 2014, USGS y Gerace y Montanaro 2017: el 0,29 de la banda 10 de Landsat 8 (S221)
- **Referencias**: Blackett M. (2014). *Early Analysis of Landsat-8 Thermal Infrared Sensor Imagery of Volcanic
  Activity*. Remote Sensing 6(3):2282. DOI 10.3390/rs6032282. Licencia CC BY. Gerace A., Montanaro M. (2017).
  *Derivation and validation of the stray light correction algorithm for the thermal infrared sensor onboard Landsat
  8*. Remote Sensing of Environment 191:246. DOI 10.1016/j.rse.2017.01.029. Barsi J. y otros (2017), SPIE,
  DOI 10.1117/12.2276045 (sólo el resumen, en la página de USGS). USGS, *Landsat 8-9 OLI-TIRS Collection 2 Level 1
  Data Format Control Book*, LSDS-1822 v7.0 (marzo de 2025). USGS, avisos de calibración de Landsat 8,
  https://www.usgs.gov/landsat-missions/landsat-8-oli-and-tirs-calibration-notices.
- **PDF**: sin versionar; copias locales en `documentacion/Blackett_2014_RemoteSens_Landsat8_TIRS.pdf`,
  `documentacion/Gerace_Montanaro_2017_RSE_stray_light.pdf` (copia del repositorio de RIT; Elsevier, no redistribuir)
  y `documentacion/USGS_LSDS-1822_C2_L1_DFCB_v7.pdf`.
- **Rol**: deciden que el piso B no reste el 0,29 de Layana 2020 §2.5. Blackett (p. 7, Ec. 3) lo resta sobre una
  escena del 2013-04-29 bajada antes de la corrección de USGS. Gerace y Montanaro (p. 247) dicen que el producto L1T
  de entonces ya tenía quitado ese error medio de 0,29 en la banda 10. Los avisos de USGS: el offset se aplicó en el
  procesamiento desde el 2014-02-03; el aviso del 2019-12-15 dice que esa corrección inicial se retiró al implantar
  en la Colección 1 la corrección completa de luz parásita. El DFCB de Colección 2 (p. 34 del PDF) documenta el campo
  `DATA_SOURCE_TIRS_STRAY_LIGHT_CORRECTION`, que el MTL de las escenas que lee el piso B trae con valor `"TIRS"`.

### Aguilera, Caro y Layana 2021: lagos del cráter del Peteroa, 1984 a 2020
- **Referencia**: Aguilera F., Caro J., Layana S. (2021). *The Evolution of Peteroa Volcano (Chile-Argentina) Crater
  Lakes Between 1984 and 2020 Based on Landsat and Planet Labs Imagery Analysis*. Frontiers in Earth Science 9:722056.
  DOI 10.3389/feart.2021.722056. Licencia CC BY.
- **PDF**: `documentacion/feart-09-722056.pdf` (20 p.).
- **Rol**: el mismo método Landsat aplicado a los cuatro lagos del cráter, con dos ciclos térmico-eruptivos
  (resumen, p. 1).
- **Aplicabilidad**: línea base del calor de baja temperatura de Planchón-Peteroa, para leer posibles falsos positivos
  del piso B y del tablero (lagos tibios, A54 categoría b).

### Marchese et al. 2019: NHI (comparación, no MIROVA)
- **Referencia**: Marchese F., Genzano N., Neri M., Falconieri A., Mazzeo G., Pergola N. (2019). *A Multi-Channel
  Algorithm for Mapping Volcanic Thermal Anomalies by Means of Sentinel-2 MSI and Landsat-8 OLI Data*. Remote Sensing
  11(23):2876. DOI 10.3390/rs11232876. Licencia CC BY. CNR-IMAA (no es MIROVA).
- **PDF**: `documentacion/Marchese_2019_RemoteSens_NHI.pdf` (25 p.).
- **Rol**: índices normalizados NIR y SWIR sobre radiancias de MSI y OLI, de día (resumen, p. 1); lo corre el repo
  `MendozaVolcanic/NHI-v1`. Sólo comparación: la auditoría S131 lo descartó como compuerta, y el proyecto
  Chillan-Landsat-Termico obtuvo falsos positivos masivos con un índice de ese tipo sobre reflectancia de superficie.
- **DOI que no es del NHI**: 10.1016/j.rse.2019.05.024 es Qiu, Zhu y He 2019, *Fmask 4.0* (Remote Sensing of
  Environment 231:111205), una máscara de nubes y no el NHI. En `MendozaVolcanic/NHI-v1` hay un PDF con ese nombre
  que contiene Fmask, y por eso se ha citado mal como fuente del NHI (verificado el 2026-12-21).

### Genzano, Pergola y Marchese 2020: NHI tool en Google Earth Engine (comparación, no MIROVA)
- **Referencia**: Genzano N., Pergola N., Marchese F. (2020). *A Google Earth Engine Tool to Investigate, Map and
  Monitor Volcanic Thermal Anomalies at Global Scale by Means of Mid-High Spatial Resolution Satellite Data*. Remote
  Sensing 12(19):3232. DOI 10.3390/rs12193232. Licencia CC BY. CNR-IMAA (no es MIROVA).
- **PDF**: `documentacion/rs12193232.pdf` (22 p.).
- **Rol**: describe la app pública del NHI y sus versiones v1.1 a v1.4 (Tabla 1, p. 4): radiancia mínima en
  2,2 µm, píxeles extremos por saturación a 1,6 µm y un filtro con bandas visibles y el índice normalizado B12/B8A
  contra el desregistro multiespectral de Sentinel-2 en bordes de nube. La v1.5 que replica `NHI-v1` está sólo en el
  código GEE, sin paper propio.
- **Variantes para pluma o nubes**: en la revisión del 2026-12-21 no se encontró un NHI publicado con máscara de
  pluma ni de nubes. Lo publicado son reglas de lectura: bajo nube o pluma NHI_SWNIR se vuelve negativo (Marchese et al. 2022, Remote Sens.
  14:3136, p. 7), y en una escena de Mauna Loa los píxeles marcados sólo por NHI_SWIR bajo nubes resultaron artefactos (Genzano et al. 2023, JAG
  doi 10.1016/j.jag.2023.103388, p. 6). Los umbrales negativos de NHI_SWIR de SLSTR, Himawari y GOES (Falconieri et al. 2022, Remote Sens. 14:5481,
  p. 11; Filizzola et al. 2026, Sensors 26:4262, Tabla 2) son para píxeles de 500 m a 2 km y no se trasladan a Sentinel-2 ni a Landsat.

### Ai et al. 2023: dron térmico del cráter de Láscar
- **Referencia**: Ai L., Walter T.R., Aguilera F., Layana S. y otros (2023). *Crater morphology, nested ring
  structures, and temperature anomalies studied by unoccupied aircraft system data at Lascar volcano, northern Chile*.
  Journal of Volcanology and Geothermal Research. DOI 10.1016/j.jvolgeores.2023.107840. Licencia CC BY-NC-ND.
- **PDF**: sin bajar. El 2026-12-09 ScienceDirect respondió 403 a la descarga automática y al navegador interno.
- **Aplicabilidad**: dónde está el calor dentro del cráter de Láscar; sirve para comprobar la posición de los píxeles
  del piso A contra el cráter (A61).
