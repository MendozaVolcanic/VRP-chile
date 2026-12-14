# Beyond MIROVA Extensions — backlog de mejoras documentadas (vivo)

> **Doc vivo de mejoras que NO son parte del clon MIROVA literal pero quedan documentadas como caminos futuros**.
>
> **Regla operacional**: VRP Chile objetivo PRIMARIO = clon MIROVA NRT literal (papers Coppola/Laiolo/Massimetti/Campus/Aveni). Extensiones beyond MIROVA quedan en este backlog hasta que (a) clon literal esté validado completamente, (b) tengamos resources para investigar, (c) haya justificación operacional o científica para implementarlas.
>
> **Cada item documentado**: hipótesis + cita bibliográfica + costo estimado + decisión.

## 1. Cloud filtering "beyond MIROVA"

MIROVA admite explícitamente que su cloud handling per-scene está **ausente** (Coppola 2016 SP 426.5 §247-249 + §712-728, Coppola 2019 §1443-1480). El cap S71 (5 MW @ t_bg<270K) es la mitigación clon-MIROVA-compatible. Pero hay alternativas publicadas:

### EXT-1 — Fan, Tang, Wu 2015 LST extraction under cirrus MODIS

> **Corrección S72 F1.12**: Perplexity (F1.9) citó como "Zhu et al. 2023 DOI 10.3390/rs150509942". Validación Crossref reveló que el paper REAL es **Fan, Tang, Wu 2015** "Daytime Land Surface Temperature Extraction from MODIS Thermal Infrared Data under Cirrus Clouds" en MDPI **Sensors** (no Remote Sensing). DOI canónico: `10.3390/s150509942` (sin la "r"). AP21 confirmado: Perplexity hallucina autores+años. Paper descargado como `documentacion/Fan_2015_DaytimeLST_Cirrus.pdf`.

**Source corregido**: Fan, Tang, Wu 2015 "Daytime Land Surface Temperature Extraction from MODIS Thermal Infrared Data under Cirrus Clouds" — MDPI Sensors 15(5):9942-9962, DOI `10.3390/s150509942`, **OA**.

**Mecanismo**: fórmulas y thresholds BTD (Brightness Temperature Difference) específicos para filtrar falsos hotspots por cirrus en MODIS bandas 31-32.

**Pros**:
- Cita bibliográfica directa ⭐⭐⭐.
- OA accesible.
- Más específico que Frey 2008 (cloud mask genérico).

**Cons**:
- NO es MIROVA (sería extensión).
- Requiere lectura del paper para implementación exacta.

**Costo estimado**: 1-2 semanas (lectura + implementación + tests + A/B).

**Decisión**: Backlog. Implementar como `enable_btd_cirrus_filter_zhu2023: true` en profile aislado `mirova_equivalent_btd_cirrus_v1.yaml` cuando clon literal esté validado.

### EXT-2 — Frey 2008 MOD35 collection 5 cloud mask

**Source**: Frey et al. 2008 "Cloud Detection with MODIS Part I: Improvements in MODIS Cloud Mask for Collection 5" — AMS J. Atmos. Ocean. Tech. DOI `10.1175/2008JTECHA1052.1`, **OA**.

**Mecanismo**: tests BTD operacionales producto MOD35: split-window cirrus (BT31-BT32), high-cloud tests (BT35-BT33, BT35-BT34), water-vapor channels (banda 27).

**Decisión**: Backlog. Referencia canónica MODIS BTD. Útil como soporte teórico de Fan 2015.

### EXT-3 — Valade 2019 MOUNTS ML cloud filter

**Source**: Valade et al. 2019 "Towards global volcano monitoring using multisensor sentinel missions and artificial intelligence: The MOUNTS monitoring system" — Remote Sensing MDPI, DOI `10.3390/rs11131528`.

**Mecanismo**: ML-based cloud filtering (CNN) sobre imágenes Sentinel.

**Decisión**: Backlog informativo. NO clonar literal (es ML, no MIROVA). Pero útil como benchmark conceptual.

## 2. Multi-sensor fusion extensions

### EXT-4 — MOUNTS architecture multi-sensor

**Source**: Valade 2019 MOUNTS — arquitectura S1+S2+S5P+MODIS fusion.

**Aplicabilidad**: VRP Chile actualmente integra MODIS Terra/Aqua + VIIRS I + M. Extensiones posibles:
- Sentinel-2 SWIR (Massimetti 2020 ya validó S2 SWIR vs MIROVA).
- Sentinel-5P (TROPOMI) SO2.
- Landsat 8/9 OLI thermal.
- Multi-temporal fusion para reducir noise.

**Costo**: 4-6 semanas (cada sensor requiere fetch+parse+calibration).

**Decisión**: Backlog futuro. Prioridad: completar clon MIROVA primero.

### EXT-5 — Schroeder 2022 VIIRS/MODIS/OLI fire characteristics

**Source**: Schroeder 2022 DOI `10.3390/rs14194745`, OA.

**Aplicabilidad**: comparación cuantitativa cobertura/resolución/tasa de detección entre los 3 sensores. Calibra expectativas operacionales.

**Decisión**: Backlog reference. Útil para discussion section paper open source.

## 3. ML / Deep Learning approaches

### EXT-6 — HotLINK CNN Saunders-Shultz 2024

**Source**: Saunders-Shultz et al. 2024 "Automatic identification and quantification of volcanic hotspots in Alaska using HotLINK" — Frontiers Earth Sci 12:1345104, DOI `10.3389/feart.2024.1345104`, **OA + código GitHub `csaundersshultz/HotLINK`**.

**Mecanismo**: CNN entrenada VIIRS+MODIS. Benchmark vs MIROVA: **+22% detecciones, -12% FPs**.

**Aplicabilidad**:
- NO clonar literal (ML, no MIROVA).
- Replicar su benchmark sobre nuestros vols chilenos sería valioso (validation independiente).
- Estudio de técnicas (no implementación) puede revelar approaches útiles.

**Decisión**: Backlog. F1.14 (corriendo) explora código para estudio comparativo.

### EXT-7 — PyRawS ESA Phi-Lab S2 thermal

**Source**: PyRawS ESA Phi-Lab — Sentinel-2 RAW thermal hotspot classification + segmentación.

**Decisión**: Backlog futuro. Solo aplicable si extendemos a S2 (EXT-4).

## 4. Validation extensions

### EXT-8 — AVTOD ASTER Volcanic Thermal Output Database

**Source**: Reath, Pritchard, Pieri, **Coppola**, Moruzzi, Alcott 2019 — DOI `10.1016/j.jvolgeores.2019.03.019` JVGR (paywall).

**Mecanismo**: catálogo manual 330 volcanes latinoamericanos 2000-2017 a 90m ASTER, ya validado cross-MIROVA por sus propios autores. Cubre todos nuestros vols Tier A chilenos.

**Aplicabilidad CRÍTICA**:
- **Ground truth INDEPENDIENTE de OSF v2.5** (metodología distinta: ASTER manual vs MIROVA NRT automático).
- Permite **doble cross-validation** VRP Chile (vs MIROVA + vs AVTOD).
- Identificar vols donde MIROVA diverge de AVTOD → casos especiales documentables.

**Decisión**: **TOP PRIORITY DESCARGA** (F1.12 corriendo). Si lo conseguimos, integrar al workflow validation antes de paper publication.

### EXT-9 — Pallister 2013 Chaitén FLIR

**Source**: Pallister et al. 2013 USGS/JVGR — FLIR ThermaCAM SC640 Chaitén, datos co-publicados SERNAGEOMIN.

**Aplicabilidad**: validation cross-method para Chaitén (campañas field-based). Único caso conocido publicado de medición térmica field-based en vol chileno.

**Decisión**: Backlog ground truth tercer fuente. F1.12 corriendo.

### EXT-10 — AVA ASTER Volcano Archive NASA JPL

**Source**: NASA JPL — 1,430 volcanes activos AST_09T, open con registro.

**Aplicabilidad**: combinable con AVTOD+MIROVA para curvas VRP/LST multi-sensor.

**Decisión**: Backlog. Requiere registro NASA JPL.

## 5. Sub-pixel signal recovery

### EXT-11 — Two-component model Coppola 2024 Eq.14-16 (lava lake sub-píxel)

**Source**: Coppola 2024 Springer book chapter §1132-1141 (two-component) + §"Lava
lakes" (Burgi-Coppola, Eq.15-16, T_e asumido).

**Mecanismo**: `L_hotpix(λ, T_hotpix) = f_hot · B(λ, T_hot) + (1 − f_hot) · B(λ, T_bk) (Eq. 14)`.
Despeja A_hot asumiendo T_e (1000 K lava lake) → φ_rad = A_hot σε (T_e⁴ − T_bk⁴) (Eq.16).

**Caveat (reconfirmado S99 contra fuente primaria)**: **MIROVA NRT NO usa Eq.14-16**.
El capítulo lo presenta en sección "Applications" como **producto de 2º nivel manual,
calibrado caso por caso** ("requires specific calibrations", "valid only within the
limits of the assumptions"). MIROVA NRT es UN algoritmo por SENSOR uniforme (ver
MISSION.md hecho canónico S99). Por eso es **beyond-MIROVA, NO clon literal**.

**Estado S99 (importante)**: la función **`compute_vrp_lava_lake_eq16` YA está
construida + 10 tests** (`pipeline/vrp_regimes.py:105`, `tests/test_vrp_regimes_lava_lake.py`)
y **cableada flag-OFF** (S99 PR #326: `enable_test1_lava_lake_eq16`, gate per-vol
`lava_lake_magmatic` en Villarrica). Era un hallazgo dormido (DF-1 de
`docs/S99_DORMANT_FINDINGS_AUDIT.md`) — construida S57, nunca conectada. **Medida en el
A/B S99 por completitud** (perfil `_s99_test1_eq16`), pero **NO adoptable a
`mirova_equivalent`** (sería drift; MISSION.md anti-patrón S99).

**Caveat de calibración**: con T_e=1000 K el test canónico Villarrica da ~0.05 MW vs
MIROVA 0.31 (subestima ~6×). El A/B S54 que debía calibrar T_e (600-1400 K) nunca se
corrió → por eso quedó dormida. Si se prioriza para la fase independiente: calibrar
T_e empíricamente vs CSV MIROVA Villarrica.

**Valor beyond-MIROVA**: para la fase (2) "herramienta independiente / mejor que
MIROVA", Eq.16 es el método físicamente correcto para magnitud de lava lakes sub-píxel
(Villarrica, Erebus-tipo) — donde el Wooster del clon literal subestima por estar fuera
de rango (<600 K). Citable como contribución propia. NO encender en operacional clon.

**Decisión**: beyond-MIROVA priorizado para fase post-clon. Código ya listo (solo falta
calibrar T_e + decidir reporte dual "VRP Wooster" + "VRP lava lake"). Diseño completo en
`docs/superpowers/specs/2026-05-17-vrp-three-regimes-design.md` (incluye R3 crater lake
Eq.25 — NO escrito aún). Hermano: EXT-12 TIRVolcH (otra vía sub-MW low-T).

### EXT-12 — TIRVolcH Aveni 2024 single-band TIR low-T

**Source**: Aveni et al. 2024 RSE "TIRVolcH" — DOI `10.1016/j.rse.2024.114388` (YA tenemos como `Aveni_2024_TIRVolcH_RSE.pdf`).

**Mecanismo**: single-band TIR VIIRS I5 11.45 μm, matrices REF mensuales. **Sensibilidad 0.5 K sobre background, FP 1.8%**.

**Aplicabilidad**: detección sub-MW Tier A Muy Bajo régimen (Villarrica/Chaiten/PCC). Es extensión natural si necesitamos ir más allá de Tests 2/3 MIR.

**Decisión**: Backlog priorizado para fase post-clon-literal. Re-procesar exhaustivo el PDF que ya tenemos.

## 6. Algorithmic refinements MIROVA-internal (no son extensions)

Estos sí son parte del clon MIROVA literal, sólo que pendientes de implementar:

### INT-1 — HT1.5-NEW-1 cluster scene-wide aggregation

**Source**: Massimetti 2024 §561-562 ("5 km radius + sum scene-wide").

**Status**: **EN RE-INTERPRETACIÓN**. F1.8 (Thesis Ch2 per-cluster CONTEXTUAL) + F1.9 (state-of-the-art primary_cluster) sugieren que nuestro `primary_cluster` actual puede ser correcto. Esperar A/B unsuitable filters (PR #115) para evaluar.

**NO es extension beyond MIROVA** — si valida, sería parte del clon literal.

### INT-2 — HT1.5-NEW-3 Method-2 weekly local minima

**Source**: Coppola 2023 §530-540 ("local VRP minima are removed").

**Status**: Post-processing temporal MIROVA. **NO aplicable a NRT real-time** (es agregación weekly post-NRT).

**Aplicación posible**: dashboard layer (mostrar mediana weekly en lugar de último overpass).

**NO es extension beyond MIROVA** — es feature dashboard, no algorithm.

## 7. Estado actualizado (post-F1.10 + F1.11)

### Refs Tier 1 disponibles

| Ref | Status | Aplicabilidad |
|---|---|---|
| **Fan 2015 LST cirrus** ⭐⭐⭐ | ✅ F1.12 descargado `Fan_2015_DaytimeLST_Cirrus.pdf` | EXT-1 cirrus filter "beyond MIROVA" (corrige hallucinación "Zhu 2023") |
| Frey 2008 MOD35 | ✅ Descargado F1.10 | EXT-2 base teórica BTD |
| MOD06 ATBD Platnick | ✅ F1.12 descargado `Platnick_MODIS_MOD06_ATBD.pdf` | EXT-2 soporte canónico |
| **AVTOD Reath 2019** ⭐⭐⭐ | ✅ Ya teníamos (`AVTOD_Reath_2019.pdf` → renamed `AVTOD_Reath_2019.pdf`) | EXT-8 ground truth secundario CRÍTICO |
| HotLINK paper | ✅ Descargado F1.10 | EXT-6 ML benchmark |
| HotLINK GitHub | ✅ F1.14 exploración (5 conceptos transferibles identificados) | EXT-6 técnicas comparativas |
| TIRVolcH Aveni 2024 | ✅ Ya teníamos (`Aveni_2024_TIRVolcH_RSE.pdf` → renamed `Aveni_2024_TIRVolcH_RSE.pdf`) | EXT-12 sub-MW low-T |
| Pallister 2013 Chaitén | ✅ F1.12 descargado `Pallister_2013_Chaiten_rhyolite_dome.pdf` (secuencia eruptiva, NO FLIR como Perplexity citaba) | EXT-9 context Chaitén |
| **Bernstein 2013 Chaitén FLIR** ⭐ (bonus) | ✅ F1.12 descargado `Bernstein_2013_Chaiten_FLIR_thermal.pdf` | EXT-9 validation field-based REAL FLIR paper |
| Valade 2019 MOUNTS | ✅ Descargado F1.10 | EXT-3 ML cloud + EXT-4 multi-sensor |

### Prioridad orden post-clon-literal

1. **EXT-8 AVTOD** (cross-validation ground truth) — más crítico para paper publication.
2. **EXT-1 Fan 2015 BTD cirrus** — fix D9 "beyond MIROVA" con base bibliográfica directa.
3. **EXT-12 TIRVolcH** — sub-MW detection enhancement.
4. **EXT-6 HotLINK study** (no implementación, estudio).
5. **EXT-9 Pallister 2013** — campañas field validation (cuando tengamos colaboración SERNAGEOMIN).

## 8. Decisiones documentadas

| Decisión | Justificación | Fecha |
|---|---|---|
| Cap 5 MW path D D9 = clon literal, NO extension | Base directa Coppola 2016 §687 ("FPs <5 MW") | S71 PR #112 |
| Method-2 weekly minima → dashboard layer | NO aplicable a NRT real-time | S72 F1.8 |
| Two-component Eq.14-16 → no perseguir operacional | MIROVA NRT no lo usa, requiere T_hot assumption | S71 papers review |
| C2 distinto Muy Bajo → refutado | Laiolo 2017 §208-213: sensibilidad MIROVA nativa 1 MW basta | S72 F1.8 |
| `mirova_center` Tupungatito como anchor empírico | A30: anchor de cluster selection, no verdad geológica | S72 F1.7 |

## 9. Aprendizaje meta A32

**A32 (S72 2026-05-21)** — **separar claramente "clon MIROVA literal" vs "extensions beyond MIROVA"** en docs.

Antes: los "drifts" iban todos a `docs/MIROVA_DIVERGENCES.md` (divergencias vs MIROVA, deseables cerrar) y los "experimentos" a `experiments/`. Pero **mejoras potencialmente publicables (Zhu BTD, HotLINK study, AVTOD validation)** son territorio distinto: NO son drifts a cerrar, son features que podrían diferenciar VRP Chile como contribución científica propia.

Este doc `BEYOND_MIROVA_EXTENSIONS.md` consolida ese tercer territorio. Tres categorías:
- **MIROVA_DIVERGENCES.md**: drifts del clon literal — cerrar.
- **MIROVA_DIVERGENCES_CATALOG_S71.md**: hipótesis priorizadas para investigar.
- **BEYOND_MIROVA_EXTENSIONS.md** (este doc): mejoras potencialmente publicables como contribución propia.

## 10. EXT-12 PCC_VENT_ANCHOR — centroide térmico empírico como ancla dual (S81)

**Origen**: S48 D9-MODIS fix derivó un centroide térmico empírico para
PuyehueCordonCaulle promediando scenes MODIS con n_pixels>2500 del archive
`mirova-tif-archive/data/tif/PuyehueCordonCaulle/*MODIS*.tif`. Resultado:
`(-40.582, -72.131)` — aproximadamente la zona del **lacolito 2011 SE** [S226: es el centroide térmico de 2 TIF MODIS de MIROVA, no la posición del lacolito; Castro et al. 2016, Fig. 3b, ponen su núcleo en -40,5243, -72,1427 (datum supuesto WGS84), 6,5 km al N]
del cone morfológico. El vent canonical (`vent_lat/vent_lon`) queda a
~6.7 km al N del centroide térmico.

**Por qué se descartó S81 como `mirova_center_lat/lon`**: el clon MIROVA
literal exige usar las coords del KMZ oficial MIROVA VIIRS375
(`-40.5903, -72.1187` — centro del bbox UTM 51×51 km). Diferencia 1.39 km.
Adoptado S81 Nicolás explícito; preserva paridad bit-a-bit con MIROVA web
para R2 pixel-level. Tag `pre-s81-pcc-mirova-center`.

**Por qué vale guardar el centroide térmico como extension**: en PCC
~98% detecciones son VIIRS (donde el clon literal pesa más). Pero MODIS
del lacolito queda ~11-18 km off del `mirova_center` KMZ (el centroide
real térmico está al SE del bbox MIROVA, no en su centro). Para MODIS
específicamente, anclar `vent_anchored_clustering` al lacolito térmico
mejoraría recall + reduciría drift documentado S47.

**Idea EXT-12 — dual anchor MIROVA + empírico**:

```yaml
# Hipótesis: usar mirova_center para ROI bbox (paridad MIROVA) y un
# vent_anchor distinto para cluster anchoring (centroide térmico).
volcanoes:
  PuyehueCordonCaulle:
    mirova_center_lat: -40.5903   # KMZ MIROVA — define ROI bbox
    mirova_center_lon: -72.1187
    vent_anchor_modis_lat: -40.582   # NUEVO — centroide térmico empírico
    vent_anchor_modis_lon: -72.131   # solo para vent_anchored_clustering MODIS
```

**Implementación** (cuando se priorice EXT-12):
1. Agregar `vent_anchor_<sensor>_lat/lon` opcionales a `volcanoes.yaml`.
2. En `get_effective_vent(sensor)`: si `vent_anchor_<sensor>_*` existe,
   priorizarlo sobre `mirova_center_*` solo para clustering, no para ROI.
3. A/B test PCC MODIS 30d profile baseline vs dual-anchor. Métrica: recall
   MODIS + ratio vs MIROVA + drift centroide cluster.
4. R2 pixel-level: confirmar que el bbox ROI sigue alineado con MIROVA web
   (el cambio es interno al clustering, no afecta el bbox).
5. Generalizar a otros volcanes con offset vent-térmico documentado
   (Tupungatito 4.86 km SE del KMZ, Planchon-Peteroa 2.02 km N).

**Por qué es "beyond MIROVA"**: MIROVA usa un solo centro por volcán.
Dual-anchor es una innovación nuestra que reconoce que el vent
morfológico y la zona caliente real pueden diverger en volcanes complejos
(lacolitos, fisuras, lagos). Citable como contribución metodológica.

**Estado**: idea preservada S81. NO accionar hasta clon MIROVA literal
completo (post F2.1 + F46 completo + reproc histórico Tier A).

## 11. Aplicación futura

Cuando termine el clon literal (post adopción F2.1 unsuitable filters + Tupungatito mirova_center):

1. **Paper open source VRP Chile**: describir clon MIROVA + listar extensions documentadas en este doc como "future work".
2. **Iteración EXT-1 Fan 2015**: implementar BTD cirrus filter como primera extension experimental.
3. **EXT-8 AVTOD cross-validation**: integrar al workflow validation antes de publication.

Cuando Nicolás decida priorizar alguna extensión específica, se mueve de backlog a in_progress, se abre la tarea y se inicia la implementación.

## 12. Donde VRP Chile podría hacerlo MEJOR que MIROVA (vivo, desde S159)

> Tarea del 2026-10-21: anotar estas mejoras para desarrollos futuros. Cada sesión
> que encuentre una agrega una fila aquí, con su evidencia, en el mismo PR del hallazgo.
>
> Dos reglas para leer esta lista. (1) **Primero igualar a MIROVA, lo demás va al perfil `experimental`**: nada de
> esto entra a `mirova_equivalent`, que es la réplica. (2) **«Mejor» no se mide contra MIROVA** (A115): se mide contra
> actividad conocida del OVDAS, SWIR de alta resolución (Landsat OLI, Sentinel 2 MSI) o la física del sensor. Hasta
> tener esa medición, cada fila es una hipótesis y lo dice su estado.
>
> **S196:** el plan de cada fila sin plan propio (y de las candidatas del §6 del plan por sensor, la vara de Lastarria
> y el retiro de la sombra C0), con su medición previa, está en `docs/PLAN_EXPERIMENTAL_MEJORAS_S196.md`.

| id | qué | por qué podría ser mejor | evidencia | estado |
|---|---|---|---|---|
| MEJ-1 | **Trazabilidad por pasada**: cada record guarda su gránulo, sus diagnósticos (`diag_*`), el cúmulo y su clase | MIROVA publica una tabla filtrada (el OSF no es supervisado ni tiene datos por píxel, A105), vuelve a servir TIF viejos bajo horas nuevas (md5 repetido, A106) y sus TIF están congelados desde el 2026-09-22; el OCR puede leer la imagen de otra pasada. Para un SDA (CPLT N°372) poder reconstruir cada alerta es un requisito, no un lujo | A105, A106, `reference_mirova_tif_congelados_20260922`, `reference_ocr_imagen_de_otra_pasada` | fortaleza actual |
| MEJ-2 | **Fondo del VRP determinista con un solo píxel** | El fondo de MIROVA (`fillmissing2`, interpolación lineal sobre una triangulación de Delaunay) no es único en una grilla regular: con un píxel alertado el VRP varía hasta 1,82 veces según la triangulación (45 de 178 escenas de un píxel difieren más de 5 %). Un fondo con regla fija daría la misma magnitud siempre. La réplica igual tiene que copiar la triangulación de MATLAB (O2) | `experiments/_s159/o1/INFORME.md` H1; `docs/AUDIT_S158_R2.md` §2 | ⚠️ **S196 (A113): archivada con disparador** (`docs/PLAN_EXPERIMENTAL_MEJORAS_S196.md` §7). Producción ya es determinista: desde V750-F el port copia el desempate de `fillmissing2` de MATLAB (166 de 166 VRP, `pipeline/mirova_v750_codigo.py`); el 1,82 de S159 comparaba Octave y dos ports, ninguno MATLAB. Lo que queda es un fondo con regla física, y sin vara de magnitud no se puede llamar mejor; se reabre cuando haya una. Texto anterior: idea; el problema está medido |
| MEJ-3 | **La misma fórmula a todo ángulo** | En el OSF, el 24 % de las filas VIIRS 750 sobre 50,0° de cenit no cumple la fórmula del propio código de MIROVA (razón mediana 0,51, de 0,20 a 0,81, siempre menor que 1); bajo 50° la cumple el 100 %. No son las zonas de agregación del sensor (refutado). Si es un defecto de MIROVA, nosotros no lo tenemos; si es una corrección deliberada (por ejemplo, un subconjunto de píxeles), habría que entenderla antes de llamarla defecto | `experiments/_s159/p2/INFORME.md` H3; `experiments/_s159/geo/INFORME.md` parte S | ⚠️ **S196 (A113): archivada con disparador** (`docs/PLAN_EXPERIMENTAL_MEJORAS_S196.md` §8). La causa quedó acotada, no explicada, en S190: se sabe cuándo actúa el escalón (depende de la magnitud (2 de 12.048 filas hasta 20 MW, 4.050 de 4.111 sobre 500 MW; `experiments/_s190_d36/INFORME.md` §2), ), no por qué, y si el NRT de MIROVA lo mantiene es SIN DATO; nuestros pares de Chile sobre 50° (razón 0,996, n 39) son todos del tramo donde casi no actúa, así que no tienen poder, y no hay ningún par de 100 MW o más. Se reabre con la primera pasada VIIRS 750 chilena de 100 MW o más sobre 50° de cenit. Texto anterior: SOSPECHA; causa desconocida |
| MEJ-4 | **Grilla anclada al cráter** | El centro de la grilla de MIROVA queda a 0,2, 1,9 y 2,8 km de nuestra coordenada en Láscar, Planchón-Peteroa y Tupungatito, con una caja de cumbre de ±2,6 km. En Tupungatito el cráter podría quedar al borde de la caja sensible de MIROVA; nosotros anclamos al cráter (A63). Falta comprobar que nuestra coordenada sea el cráter activo y si esto explica la alerta de Tupungatito a 5 km que ninguna variante reproduce | `experiments/_s159/geo/INFORME.md` hallazgo 2; `docs/AUDIT_S158_R2.md` §3 | ⚠️ **S196 (A113): la premisa cayó; queda un brazo chico en MODIS** (`docs/PLAN_EXPERIMENTAL_MEJORAS_S196.md` §6). El «nosotros anclamos al cráter (A63)» describe K: la vía de producción centra la grilla en el punto de MIROVA (`pipeline/grillas_mirova.yaml`) y sólo mide la distancia desde el cráter; en MODIS la caja `def` deja el cráter fuera de la región sensible en Tupungatito (2,11 km) y Cordón Caulle (5,25 km), D36 punto 7. En VIIRS 750 la caja no es lo que calla (el 750 de Tupungatito calla con el cráter dentro de `sens`, 0 alertados en 280 de 281 pasadas en que el 375 publica). En MODIS está sin medir y es sospechoso: con el 375 sobre 1 MW, MODIS calla las 8 noches de Cordón Caulle, pero también las 4 de Villarrica, que tiene el cráter dentro de su caja, mientras publica 48 de 70 en Láscar y 32 de 42 en Chillán (`experiments/_s196_plan_mejoras/salida_m4c_disparador_mej4.txt`). Próximo paso: un brazo chico con `roi_modis: crater` en Cordón Caulle y Villarrica de control (A45). Texto anterior: SOSPECHA; probar en la ola 2 con la grilla correcta |
| MEJ-5 | **Señal real bajo el umbral de MIROVA** (lago de lava de Villarrica, Lazufre, lacolito de Cordón Caulle) | MIROVA no la publica; nosotros la detectamos. Es la categoría b de A54 | A54, A68, `docs/DISENO_SENSIBILIDAD_POR_ZONA_S147.md` | ⚠️ **S204, ronda 6 de Codex verificada (A113): el NO CUMPLE se reproduce y se mantiene, pero «el instrumento estaba sano» no**: la cobertura desigual de 3,9 a 4,6 % venía casi entera de 232 pasadas MODIS de día de producción que la vara carga y el laboratorio no tiene (R6FN-102); sin ellas baja a 0 a 0,7 % y el veredicto no cambia (Planchón-Peteroa único exceso, p 0,015). La misma vara se habría invalidado sola con fin desde el 2026-11-28 (R6FN-V201): un segundo intento exige arreglar antes el cargador y pre-registro nuevo. El exceso mínimo de abajo es sin estratos (con estratos, Chaitén 5 a 11 alertas) y «puntos fijos» no sale de la prueba. Detalle en `experiments/_s196_lab_piso/RESULTADO_NHI_S203.md` (corrección al inicio). Texto anterior S204: ⚠️ **S204 (A113): la zona A con s 3 y piso 0,0025 dio NO CUMPLE contra NHI** (vara S194 sellada, ventana 2026-02-15 a 11-26, `experiments/_s196_lab_piso/RESULTADO_NHI_S203.md`): exceso NHI con p < 0,05 sólo en Planchón-Peteroa (4 de 12 noches «sólo laboratorio» con alerta NHI contra 2 de 42 «ninguno», p 0,017; hacían falta 4 volcanes); con poder votaron 4 (Tupungatito, Planchón-Peteroa, Chillán, Chaitén); la persistencia no supera al sorteo temporal (0,637 contra 0,695, 912 extras); control ±15 días nulo y cobertura desigual bajo 5 %, así que el instrumento estaba sano. Exceso mínimo detectable por volcán (`exceso_minimo_s204.py`): 0,22 en Tupungatito, 0,27 en Chillán, 0,29 en Planchón-Peteroa, 0,32 en Chaitén; los otros cinco no tienen poder. **No llega a cron** (S194 §4.5) y no se re-corre con otro umbral sin pre-registro de segundo intento. NO CUMPLE con este poder no es «no hay señal»: un exceso menor que esos mínimos no se puede ver con nueve meses de NHI. Texto anterior S196: en curso, paso 3 del plan S190 (`docs/PLAN_EXPERIMENTAL_S190.md` §7). Perfil `laboratorio` (`pipeline/profiles/laboratorio.yaml`, `data/laboratorio_v1/`, zona A apagada) desde #1087 (ficha v1.69); pre-registro de la zona A en `experiments/_s194_lab_zona_a/` (#1093, v1.74), re-sellado por la caja NHI de Chillán junto con el del control diurno (#1098, v1.79); código del multiplicador de la zona A en la vía, apagado (#1096, v1.78); el barrido de s corrió (run 45114681532) y se aplanó; pre-registro del piso en `experiments/_s196_lab_piso/` (#1101, v1.81) y su código, apagado (#1102, v1.82). Faltan los pasos 4 (reproceso del laboratorio) y 5 (veredicto contra NHI, control y persistencia). Texto anterior: documentado; diseño del perfil experimental hecho |
| MEJ-6 | **Día con mejor filtro de reflejo solar** | MIROVA procesa el día con umbrales más altos y un rechazo de reflejo solar bajo 12°, y aun así publicó un artefacto solar de 760 MW en Láscar que se limpia a mano (A76). Nosotros rechazamos todo el día y perdemos 3 alertas protegidas diurnas de Chillán. Un filtro solar mejor que el de 12° podría recuperar el día sin los artefactos | A76; `docs/AUDIT_S158_R2.md` R2-10 y VB-3; D-10 | ⚠️ **S196 (A113): plan escrito, diseño ahora y veredicto en 2027** (`docs/PLAN_EXPERIMENTAL_MEJORAS_S196.md` §9). La premisa «rechazamos todo el día» cambió: MODIS de día está encendido en producción por decisión del 2026-11-21 (`enable_daytime_modis: true`) y VIIRS de día sigue apagado. En el A/B diurno de S190 el día recupera en VIIRS 750 13 de 18 protegidas con 0 de 2.910 negativos, y en VIIRS 375 23 de 42 con 8 de 2.620 (`experiments/_s190_diurno/INFORME_VEREDICTO.md` §3). Aparte corre el control de persistencia nocturna de #1097 (ficha v1.77, `experiments/_s195_viirs_dia_control/`), que no es este filtro: su veredicto no se mira antes del 2027-03-07 y sus ventanas V1 a V5 no se usan para diseñar éste. Texto anterior: idea |
| MEJ-7 | **Foco puntual del cráter que MIROVA calla en MODIS**: candidata Láscar 2026-05-11 07:55 UTC (Aqua, cenit 38°) | El port MODIS (tag `s162-base-portes`, no producción) publica un solo píxel a 0,20 km del cráter, de 0,30 MW, con 4,7 K de MIR sobre TIR contra 1,8 K del percentil 99 del anillo de 5 a 25 km y 1,2 K como máximo en sus 8 vecinos, sin nube y fuera de la costura. Esa noche K publica el cráter en VIIRS 375 y 750 de los tres satélites (05:00 a 05:54 UTC) y MIROVA alertó en VIIRS (1,24 y 1,73 MW), pero dejó su MODIS de las 07:55 en RUTINA; en las noches vecinas alertó casi todas, también en MODIS. Para la réplica es un costo (publicar donde MIROVA calló); físicamente parece calor real del cráter. Con banda 21 o con la geolocalización de 5 km la publicación desaparece (VRC-05 del verificador de MOD-C): depende de MxD03 (D35) | `experiments/_s162_modis_negativos/diagnostico/INFORME.md` y `experiments/_s162_modis_negativos/INFORME.md` punto 3, rama `claude/s162-modis-774bb0` (`7824fd1fc`); run 40120713181 | ⚠️ **CERRADA por paridad (S196, D-E de Nicolás del 2026-11-23, la opción recomendada; `docs/PLAN_EXPERIMENTAL_MEJORAS_S196.md` §14)**: no es una mejora que falte, porque producción ya la publica; queda como sobre-publicación chica de la réplica en la cuenta de paridad de MODIS (`docs/CAMINO_INDEPENDENCIA_MIROVA.md`, E3). Si se quiere seguir, el lugar es la vigilancia de paridad, no un perfil. Texto anterior (marca S196 del plan), conservado: ⚠️ **S196 (A113): sale del laboratorio; es paridad** (`docs/PLAN_EXPERIMENTAL_MEJORAS_S196.md` §4). La vía MODIS de producción ya publica el caso (2026-05-11 07:55: 0,21 MW, 1 píxel, a 0,26 km; no los 0,30 MW del port) y también las otras dos candidatas de Láscar del censo MOD-D (2026-06-04 01:20 y 2026-08-04 07:45). En 2026-03-01 a 2026-11-22 la vía publica 6 de 5.758 pasadas MODIS que la tabla de MIROVA lista como RUTINA (4 de Láscar), una sobre-publicación chica de la réplica; NHI no lo confirma ni lo desmiente con ese n (`experiments/_s196_plan_mejoras/salida_m7_modis_sobre_rutina.txt`). Texto anterior: SOSPECHA fuerte, sin verificador propio; la mide el censo de MOD-D. «Mejor» se valida contra OVDAS o SWIR, no contra MIROVA (A115) |
| MEJ-8 | **Descartar píxeles sobre agua (lagos, embalses, mar)**: en `experimental`, sacar un píxel alertado cuando 50 % o más de su celda es agua en JRC Global Surface Water (ocurrencia ≥ 50 %), sin margen de orilla; en Laguna del Maule, además, corregir la geometría (el punto del volcán en `volcanoes.yaml` está dentro del lago) con un punto de referencia citado o con celdas `NaN` en la `BOX`, el mecanismo de exclusión que el propio código de MIROVA prevé | De noche un lago es más tibio que la roca y la nieve que lo rodean y el contraste espacial lo alerta. MIROVA lo reconoce (Coppola 2016a: falsas detecciones en el borde de cuerpos de agua, menos de 5 MW, se quitan a mano) y su código no tiene máscara de agua, así que la réplica es fiel y no se toca. En la vía: 124 de 14.391 pasadas con detección (0,9 %) tienen el máximo sobre agua, todas de noche, mediana 0,29 MW, máxima 5,3 MW; Laguna del Maule 35 de 123 (33 a 5 km o menos, las 9 MODIS de su historia), Carrán-Los Venados 21 de 120. Costo medido: los lagos cratéricos de Tupungatito, Planchón-Peteroa y Copahue no llenan ninguna celda (0 de 3.926 píxeles de cumbre con 50 % de agua), pero 1.693 pasadas de cumbre tienen agua en el 3 × 3 (53 de 1 MW o más en Planchón-Peteroa): una máscara con margen, como los círculos de `exclusion_zones.py` (S16, apagados en S27), borraría actividad real. Un lago caliente que llene la celda o una erupción sublacustre caerían bajo la regla: hace falta una salvaguarda por BT de MIR, con umbral sacado de OVDAS y SWIR | `experiments/_s193_lagos/INFORME.md` (`resumen.txt`, `verificaciones.txt`); `tasks/_archive_s80/plan_s15_p3_6_water_aware_filter.md` | ⚠️ **S196 (A113): plan escrito; su efecto está en los 34, no en los Tier A** (`docs/PLAN_EXPERIMENTAL_MEJORAS_S196.md` §3). En los 11 Tier A ninguna de las 3.013 pasadas publicadas desde marzo tiene un alertado sobre agua (control: Laguna del Maule, 17 de 57 records; `experiments/_s196_plan_mejoras/salida_m8b_agua_en_publicadas_tier_a.txt`). La bandera de alerta de NHI no sirve de vara en los dos volcanes con lago: alerta en 19 de 133 escenas de Laguna del Maule y en 33 de 58 escenas Sentinel 2 de Carrán-Los Venados, con mediana de 257 píxeles calientes (`salida_m8_nhi_en_lagos.txt`); la vara es mirar la escena, OVDAS y la salvaguarda de BT. El «requiere que `experimental` corra la vía» ya se cumple en el perfil `laboratorio` (sobre la vía desde #1087), que cubre sólo los Tier A. Primer paso propuesto: en Laguna del Maule dejar fuera de la `BOX` las celdas de lago (decisión D-A del plan, A45). Texto anterior: hipótesis medida en su alcance, no en su acierto; requiere que `experimental` corra la vía (A117). Se valida con RAV del OVDAS y SWIR de OLI o MSI a ±3 días de cada pasada descartada; el punto de Laguna del Maule lo decide Nicolás (D5) |
| MEJ-9 | **Más de una anomalía por pasada y alerta de zona nueva**: que una fuente constante (el lacolito de Cordón Caulle, el lago de lava de Villarrica) no esconda un foco nuevo y débil en otra parte del edificio | La réplica publica una posición por pasada (regla «radiante», D8') y la suma de todos los alertados (D32), así que un foco nuevo entra a la suma y desaparece en la posición del conocido. Además el umbral contextual usa mu y sd de toda la grilla: una anomalía grande lo sube en todo el edificio (el segundo pase saca los alertados, no su halo tibio), y fuera de la región sensible rige el piso conservador (0,02 contra 0,003 en NTI). Series por área y por cúmulo, una alerta de zona nueva con línea base de recurrencia y persistencia, y un umbral sin el halo de la anomalía conocida dirían cuándo aparece calor donde ese volcán no lo tiene | Registrado el 2026-11-23 (en `docs/PLAN_EXPERIMENTAL_MEJORAS_S196.md` §2b). Medido, por volcán: el umbral sensible del segundo pase sube de 0,0036 a 0,0049 en Cordón Caulle (escenas sin calor contra 1 a 10 MW) y de 0,0037 a 0,0039 en Villarrica, sin separar todavía el efecto de la nube (`experiments/_s196_plan_mejoras/salida_m0_enmascaramiento.txt`); con el principal en el cráter y un segundo cúmulo a 3 km o más dentro del radio interno, Cordón Caulle 31 pasadas y Villarrica 0 (`salida_m0c_segundo_foco_en_edificio.txt`). Base existente: `anomaly_pixels`, la partición por áreas de #1092 y `experiments/_s194_areas/recurrencia.py` | plan escrito (§2b del plan S196), primero en el orden; sin código. Se valida con episodios del OVDAS e imagen de alta resolución a ojo: la caja de NHI mide de 1,3 a 4 km de lado medio salvo en Cordón Caulle (10 km) y no cubre el flanco |

Los MEJ-7 a MEJ-10 que aparecen en `experiments/_s159/m/INFORME.md` y en `experiments/_s159/biblio_2026/INFORME.md` son
ids locales de esos frentes, anteriores a esta fila y nunca subidos a la tabla: no son el MEJ-7 de aquí.

> ⚠️ **S162, sobre la geolocalización MODIS del párrafo que sigue** (A113; D35 de `docs/MIROVA_DIVERGENCES.md`): MOD-A
> (PR #902) confirmó MOD03 y MYD03 como insumo de MIROVA, también en el NRT (Coppola 2026, p. 4, con p. 3 y p. 6), y
> dejó SIN LOCALIZAR cómo los usa: el código del remuestreo no se publica (p. 21). El A/B de MxD03 sobre K dio CUMPLE
> SIN DAÑO, verificado; eso dice que el cambio no daña la réplica, no que copie el método de MIROVA, y la adopción sigue
> pendiente. El «hasta 3,4 km» quedó corto: en el borde del barrido `_interp_geo` corre el píxel 10 a 16 km (15 records,
> cenit 63 a 75°, VRB-07 del verificador del A/B). Texto conservado.

**Al revés, donde MIROVA hace algo mejor y hay que copiarlo** (no son extensiones; son la paridad): la
geolocalización MODIS desde MOD03 con corrección de terreno (Coppola 2026 Sci Data p. 4; nosotros interpolamos y nos
corremos hasta 3,4 km), la suma de todos los píxeles alertados y el fondo sin recorte. Lista completa en
`docs/AUDIT_S158_R2.md` §0.
