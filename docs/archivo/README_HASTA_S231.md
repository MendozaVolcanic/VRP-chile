> **Archivo histórico.** Portada del repositorio hasta el 2026-12-22. Describe detectores que ya no corren y sus rutas parten de la
> raíz. La portada vigente es [README.md](../../README.md).

# VRP Chile — Volcanic Radiative Power Monitor

[![NRT Pipeline](https://github.com/MendozaVolcanic/VRP-chile/actions/workflows/nrt.yml/badge.svg)](https://github.com/MendozaVolcanic/VRP-chile/actions/workflows/nrt.yml)
[![Pages Deploy](https://github.com/MendozaVolcanic/VRP-chile/actions/workflows/pages-deploy.yml/badge.svg)](https://github.com/MendozaVolcanic/VRP-chile/actions/workflows/pages-deploy.yml)

**Near-Real-Time thermal monitoring of Chilean volcanoes using MODIS and VIIRS satellite data.**

Implementation of the MIROVA algorithm (Coppola et al. 2016, SP 426.5), whose detector ports MIROVA's
operational code (Coppola, OSF zm62w, MIT; see NOTICE), with automated satellite data processing, anomaly
detection, and a web dashboard, all self-hosted on GitHub. Goal: a literal MIROVA clone for the Chilean Tier A volcanoes,
operationally independent of mirovaweb.it.

**Live dashboard:** https://mendozavolcanic.github.io/VRP-chile/

> ⚠️ **Detector vigente (S186, 2026-11-15; A113).** Los tres sensores de producción (perfil `mirova_equivalent`)
> corren la **vía «código MIROVA»** (`pipeline/mirova_v750_codigo.py`): el código operacional que MIROVA publicó para
> VIIRS 750 (OSF zm62w), trasladado a MODIS y VIIRS 375 cambiando sólo bandas, longitudes de onda, coeficiente, paso de
> grilla y caja. MODIS desde el 2026-11-02 (#934), VIIRS 375 y 750 desde el 2026-11-11 (#974, #983). Cada pasada se
> interpola a la grilla fija de MIROVA del volcán (`pipeline/grillas_mirova.yaml`, 1 km, 750 m o 375 m), se detecta con
> el `.m` (Test 1 por celda y dos pasadas contextuales, con una región sensible por volcán), el fondo se interpola bajo
> los alertados y `vrp_mw` es la **suma de todos los alertados**. La posición publicada es el centroide del cúmulo de la
> alertada más radiante, con la distancia desde el cráter; `distance_class` (`summit` o `far`) sale de ese centroide y
> `inner_radius_km`. Desde el 2026-11-12 la historia de los 11 Tier A desde 2025-02-15 es de la vía. El detector K
> (S153) sigue corriendo sólo como guardia (`pipeline/profiles/guardia_k_modis.yaml`, `guardia_k_viirs.yaml`). Lo que
> este README dice más abajo del Test 1 integrado, del anillo de fondo, del cúmulo anclado al cráter o de K describe
> detectores anteriores y se conserva por historia. Ficha pública: `docs/FICHA_SDA_VRP_CHILE.md`; divergencias de la
> vía con MIROVA: `docs/MIROVA_DIVERGENCES.md` D34 y D36.

---

## Volcanoes monitored

**11 Tier A volcanoes** (those actively monitored by MIROVA, with reference data for
calibration), uniform 25 km ROI radius, per-volcano `inner_radius_km` from the official
MIROVA KMLs:

| Volcano | inner (km) | Volcano | inner (km) |
|---------|-----------|---------|-----------|
| Lascar | 5 | Llaima | 5 |
| Lastarria | 3 | Villarrica | 5 |
| Isluga | 5 | Chaitén | 5 |
| Tupungatito | 7 | Puyehue–Cordón Caulle | 20 |
| Planchón–Peteroa | 3 | Copahue | 4 |
| Nevados de Chillán | 5 | | |

34 additional volcanoes are configured but outside the NRT cron; they carry a short
April-2026 backfill window in `data/mirova_equivalent/` and are not part of the
operational dashboard selection.
⚠️ S186: desde el 2026-11-03 los 34 corren a diario con la vía (`.github/workflows/sombra-34.yml`, datos en
`data/sombra_34/`) y el tablero los muestra con el rótulo «sin referencia de MIROVA» (ficha SDA v1.20 y v1.26).

---

## Features

### Pipeline
- **8 satellite streams**: MODIS Terra/Aqua (1 km), VIIRS SNPP/NOAA-20/NOAA-21 I-band
  (375 m) and M-band (750 m). ⚠️ S186: Suomi NPP dejó de entregar datos el 2026-11-02 a las 13:00 UTC; desde
  entonces son 6 (ficha SDA v1.10).
- **Wooster MIR radiance VRP** per sensor, with empirically validated coefficients
  against the official MIROVA OSF v2.5 archive (error ≤0.17%): MODIS 18.9,
  VIIRS 750 m 19.7, VIIRS 375 m 18.0
- **Nadir-fixed pixel area** (MIROVA literal clone): constant-area grid like MIROVA,
  no sec³ off-nadir scaling (adopted after A/B validation vs MIROVA ground truth)
- **Detection anchored to the physical crater** (`vent_lat/lon`). The ROI is currently
  built around the configured volcano coordinates, **not** around the official MIROVA grid
  center — see divergence D17 in `docs/MIROVA_DIVERGENCES.md` (`get_grid_center()` exists
  but is not wired into production; `ENABLE_UTM_REGRID=False`). ⚠️ S186: describe K, hoy la guardia; la vía de
  producción usa la grilla de MIROVA centrada en su punto de referencia (`pipeline/grillas_mirova.yaml`) y mide la
  distancia desde el cráter
- ⚠️ **S160 (A113; hallazgo 289, CONFIRMADO en `experiments/_s160_audit/v4/INFORME.md` §3)**: desde el detector K
  (#850, 2026-10-18; S153) la réplica `mirova_equivalent` corre sin el Test 1 integrado en el ROI
  (`enable_test1_path: false`, `pipeline/profiles/mirova_equivalent.yaml:268`; D30), con la conectiva `max` en los
  Tests 2 y 3 y la banda 22 primaria en MODIS, y desde #883 todo el histórico publicado está reprocesado con K
  (⚠️ S186: superado; K es sólo guardia desde el 2026-11-11 y la historia es de la vía desde el 2026-11-12). Lo
  que este README dice del Test 1 integrado describe el detector anterior y se conserva por historia.
- **Detection paths**: NTI absolute, dNTI contextual (8-neighbor kernel, Coppola 2016a
  Tests 2–3 with dual-ROI summit/scene thresholds), ETI quadratic scene + second-pass,
  and the **integrated-ROI Test 1** for spatially-extended sub-pixel anomalies
  (lava lakes ~0.05–0.5 MW that no individual pixel can reveal)
- **Vent-anchored cluster aggregation**: `primary_cluster` is what MIROVA reports
  (the summit cluster), kept separate from scene-wide totals. ⚠️ S186: describe K; en la vía `primary_cluster.vrp_mw`
  y `vrp_mw` son la suma de todos los alertados (lo que MIROVA publica, D32) y el cúmulo sólo da la posición
- **TIR VRP** (VIIRS I05, 11.45 µm, Stefan-Boltzmann, Aveni et al. 2024) — implemented,
  currently **disabled** in the operational profile (`ENABLE_VRP_TIR_OUTPUT=False`); the
  published `vrp_tir_mw` field is 0
- **Night-time only MIR processing** (solar contamination barrier at fetch, process and
  store stages)
- **Resilient NRT fetch**: NASA auth probe with budget, per-host circuit breaker for
  LANCE outages, NRT→Standard product auto-upgrade
- **Automated via GitHub Actions**: cron every 2 hours, matrix per volcano, no server

### Dashboard (frontend — 3 live views + 1 preview)
- **`index.html`** — main dashboard: VRP time series (Chart.js), hotspot map (Leaflet)
  with crater-distance classification, MIROVA reference overlay, VRE cumulative energy,
  CSV export
- **`diario.html`** — 90-day per-volcano trend view with MIROVA per-sensor comparison
- **`mosaico.html`** — 48 h / 30 d overview across all volcanoes
- Display toggles: cluster vs core magnitude, "crater only" vs include-far detections,
  artifact suppression for known cirrus/diffuse-field cases

---

## Architecture

```
VRP-Chile/
|-- .github/workflows/
|   |-- nrt.yml                   NRT pipeline (cron 2h, matrix 11 volcanoes)
|   |-- pages-deploy.yml          Dashboard deploy on push
|   |-- sync-mirova-csv.yml       MIROVA reference CSV sync
|   |-- _archive/                 One-off A/B and reproc workflows (history)
|-- pipeline/
|   |-- fetch.py                  NASA Earthdata download (earthaccess) + circuit breaker
|   |-- mirova_v750_codigo.py     Vía «código MIROVA»: detector de producción en los 3 sensores (S186)
|   |-- grillas_mirova.yaml       Grilla y caja de MIROVA por volcán (la usa la vía)
|   |-- process_modis.py          MODIS Band 21/22 (1 km, 3.93 um)
|   |-- process_viirs.py          VIIRS I-band I04/I05 (375 m)
|   |-- process_viirs_mod.py      VIIRS M-band M13 (750 m)
|   |-- test1_integrated.py       Integrated-ROI Test 1 (sub-pixel detection; ⚠️ S160: apagado en la réplica desde K, #850)
|   |-- clustering.py             Vent-anchored cluster aggregation
|   |-- scan_geometry.py          Pixel areas, haversine, ROI masks
|   |-- geo_utils.py              Grid center vs detection anchor (crater)
|   |-- detection_context.py      dNTI contextual kernel
|   |-- store.py                  JSON persistence + gates
|   |-- profile.py                Profile/flag system (mirova_equivalent, experimental, A/B)
|   |-- mirova_csv_loader.py      Canonical MIROVA reference loader (CONS + OCR)
|-- scripts/run_pipeline.py       CLI entry point
|-- frontend/                     3 live views + comparacion.html (preview, see above)
|-- data/
|   |-- mirova_equivalent/        Operational records per volcano (11 Tier A)
|   |-- experimental/             34 additional volcanoes
|   |-- sombra_34/                Los 34 sin MIROVA con la vía, diario (S186)
|   |-- mirova_reference/         MIROVA OSF v2.5 + scraped reference data
|-- docs/                         Living documentation (see docs/INDEX.md)
|-- volcanoes.yaml                Volcano configuration
```

---

## Algorithm (MIROVA-equivalent)

⚠️ **S186:** esta sección describe K y detectores anteriores (fondo de anillo, kernel de 8 vecinos, Test 1
integrado). Lo que corre hoy está en la marca «Detector vigente» del inicio: fondo interpolado bajo los alertados
como el `.m`, media 3 × 3 con el central, suma de todos los alertados. Texto conservado:

### VRP (MIR)

Wooster MIR radiance method (Coppola et al. 2016a):

```
VRP = k_sensor * A_pix_nadir * (L_hot - L_bg)    [W]
```

- `L` via Planck inversion at the MIR band; `L_bg` = background from the annulus
- `A_pix_nadir` = **fixed nadir pixel area** (1 km² MODIS, 140,625 m² VIIRS-I,
  562,500 m² VIIRS-M) — MIROVA resamples to a constant-area grid, so does this pipeline
- `k_sensor` empirically validated against MIROVA OSF v2.5 (48k Chilean rows)

### Detection

⚠️ **S160 (hallazgo 289)**: el Test 1 integrado de este párrafo no corre en la réplica desde K (#850, D30), y el
ejemplo de record de más abajo (`"final_hotspot_source": "test1"`) es del detector anterior; ver la marca S160 de
«Detection paths». Texto conservado:

Per-pixel paths (NTI absolute > K1; dNTI contextual vs 8 neighbors with summit/scene
dual thresholds; ETI quadratic + second-pass adjacent recapture) **plus** the
integrated-ROI **Test 1** that sums the MIR excess over the 3 km summit ROI and fires
on the propagated σ — this is what detects sub-pixel lava lakes that no single pixel
reveals. Detections are clustered (≈1 km connectivity) and the vent-anchored
`primary_cluster` is reported, mirroring MIROVA's per-overpass product.

### Night-time only

MIR is solar-contaminated by day. Three barriers: granule day/night flag at fetch,
solar elevation at processing, and a final gate at store.

---

## Setup

### NASA Earthdata
Register free at https://urs.earthdata.nasa.gov. Locally use `.env` / `.netrc`;
on GitHub Actions set the secrets `EARTHDATA_USERNAME` / `EARTHDATA_PASSWORD`
(optionally `EARTHDATA_TOKEN`).

### Install

```bash
conda create -n vrp python=3.11 && conda activate vrp
conda install -c conda-forge pyhdf        # MODIS HDF4 — Linux/Actions only on Windows
pip install -r requirements.txt
```

### Run

```bash
# NRT window (default: last days including today)
python scripts/run_pipeline.py --volcano Villarrica

# Historical reprocess (run on Actions for long windows)
python scripts/run_pipeline.py --profile mirova_equivalent --volcano Lascar \
    --start 2026-04-01 --end 2026-06-01
```

Note: `pyhdf` is broken on Windows — MODIS processing runs on GitHub Actions (Linux).
Long reprocesses must be chunked (Actions soft timeout) or run via the archived
reproc workflows pattern.

---

## Data format (per record, simplified)

```json
{
  "sensor": "VIIRS_NOAA20",
  "datetime_utc": "2026-05-22 05:54",
  "vrp_mw": 0.55,
  "primary_cluster": {
    "vrp_mw": 0.51, "n_pixels": 3,
    "centroid_lat": -39.4203, "centroid_lon": -71.9400,
    "centroid_dist_km": 0.19, "geo_class": "summit"
  },
  "final_hotspot_lat": -39.4203, "final_hotspot_lon": -71.9400,
  "final_hotspot_dist_km": 0.19, "final_hotspot_source": "test1",
  "triggered_test1": true, "n_anomalous_pixels": 3,
  "anomaly_pixels": [{ "lat": -39.4203, "lon": -71.94, "dist_km": 0.19,
                       "bt_k": 295.1, "vrp_mw": 0.31 }],
  "t_bg_k": 268.4, "t_max_k": 295.1,
  "product_version": "standard"
}
```

`primary_cluster.vrp_mw` is the MIROVA-comparable magnitude (summit cluster);
`vrp_mw` at record level is the scene-wide sum (diagnostic). ⚠️ S186: el ejemplo y esta frase son de K. En un
record de la vía (`"via_codigo_mirova": true`) los dos campos valen lo mismo, la suma de todos los alertados
(⚠️ S190, F4-114: salvo si la suma es negativa; el almacén deja `vrp_mw` en 0 y `primary_cluster.vrp_mw` negativo,
1 de 10.625 records de la vía con cúmulo);
`final_hotspot_source` es `"codigo_mirova"` y el centroide es el del cúmulo de la alertada más radiante. Sensor naming:
`VIIRS_<SAT>` = I-band 375 m, `VIIRS_<SAT>_750` = M-band.

---

## MIROVA energy scale

| VRP | Class |
|-----|-------|
| < 1 MW | Very Low |
| 1–10 MW | Low |
| 10–100 MW | Moderate |
| 100–1000 MW | High |
| > 1000 MW | Very High |

---

## Known limitations / open fronts

Tracked formally in `docs/MIROVA_DIVERGENCES.md` (open: D2, D3, D9, D11). ⚠️ S186: los puntos 1 y 2 describen K;
para la vía de producción, las divergencias abiertas son las de D34 y D36 (descartes de cobertura, recorte de 45 km,
orientación de la matriz, cajas por volcán, umbrales de VIIRS 750 en MODIS, posición).

1. ⚠️ **S160 (hallazgo 289)**: el Test 1 integrado que nombra este punto está apagado en la réplica desde K (#850,
   D30); ver la marca S160 de «Detection paths». Texto conservado:
   **Topographic bias of MIR-absolute paths on snow-capped volcanoes** (D11): the
   integrated Test 1 can drift ~1 km toward warm low-altitude terrain on
   Villarrica/Tupungatito/Llaima. Position-only (alerting and magnitude unaffected).
   A uniform local-background fix is under A/B validation.
2. **Path D contextual on warm/cirrus scenes** (D9): can inflate cluster magnitude on
   MODIS for a small fraction of records (~4%); mitigated by caps, root cause open.
3. MIROVA reference CSVs are scraped NRT data (~70–80% VIIRS coverage) — comparisons
   are operationally meaningful but not archival-complete.
4. MODIS 1 km cannot resolve weak sub-pixel signals (faint lava lakes are
   VIIRS 375 m territory).

---

## References

- **Coppola et al. 2016a** — MIROVA system (Wooster MIR method, NTI, Tests 1–3).
  *Geol. Soc. London Special Publication 426.5*
- **Coppola et al. 2024** — Thermal monitoring chapter (integrated cluster background,
  Eq. 13). *Springer*
- **Aveni et al. 2024** — TIRVolcH TIR detection. *Remote Sensing of Environment 315*
- **Wooster et al. 2003** — MIR radiance method foundations. *Remote Sens. Environ.*
- MIROVA OSF v2.5 archive — empirical coefficient validation (615k global rows)
- **Código operacional de MIROVA** (Coppola, OSF, doi 10.17605/OSF.IO/ZM62W, MIT): portado en
  `pipeline/mirova_v750_codigo.py`. Su `CITATION.txt` pide citar también Coppola et al. 2016a y Campus et al. 2022.
- **Campus et al. 2022**: transición de MODIS a VIIRS. *Sensors 22:1713*, doi 10.3390/s22051713
- **Coppola et al. 2020**: experiencia del sistema MIROVA. *Frontiers in Earth Science 7:362*,
  doi 10.3389/feart.2019.00362
- **Massimetti et al. 2020**: detección con Sentinel-2 (piso A de la capa SWIR). *Remote Sensing 12:820*,
  doi 10.3390/rs12050820
- **Layana et al. 2020**: VOLCANOMS (piso B de la capa SWIR, experimental). *Remote Sensing 12:1589*,
  doi 10.3390/rs12101589
- **Pekel et al. 2016**: JRC Global Surface Water (capa de agua del tablero). *Nature 540:418-422*,
  doi 10.1038/nature20584

---

## Licencia y cita

- **Código:** GNU Affero General Public License v3.0 o posterior (AGPL-3.0-or-later, archivo `LICENSE`). Se puede
  usar, estudiar, modificar y redistribuir; quien distribuya una versión modificada, o la ofrezca a otros por red,
  debe publicar su código fuente bajo la misma licencia y conservar los avisos de autoría y de `NOTICE`.
- **Datos y documentos que produce el proyecto** (records de `data/mirova_equivalent/`, `data/sombra_34/`,
  `data/historia_34/`, `data/swir/`, figuras e informes de `docs/`): Creative Commons Atribución 4.0 Internacional
  (CC BY 4.0, https://creativecommons.org/licenses/by/4.0/deed.es). Para atribuir: «VRP Chile (SERNAGEOMIN),
  https://github.com/MendozaVolcanic/VRP-chile, CC BY 4.0», indicando si se hicieron cambios.
- **De terceros, fuera de estas licencias** (detalle y evidencia en `NOTICE`):
  - Código de MIROVA (MIT, Diego Coppola, OSF zm62w): el port lo conserva con su aviso.
  - Datos, imágenes y KMZ de MIROVA republicados como referencia (`data/mirova/`, `data/mirova_reference/`,
    `kmz/`, `imagenes/` y los CSV de MIROVA): según https://www.mirovaweb.it/NRT/credits.php, sólo uso no comercial
    con atribución a MIROVA; transformarlos requiere su permiso.
  - Datos satelitales de NASA (MODIS y VIIRS, vía LANCE y LAADS DAAC): sin restricciones de uso, con cita a NASA.
  - Capa SWIR: Contains modified Copernicus Sentinel data 2026. Landsat 8 y 9: cortesía del U.S. Geological Survey.
  - Capa de agua: JRC Global Surface Water (Source: EC JRC/Google), Pekel et al. 2016.
  - Comparación con MOUNTS: uso no comercial con atribución a MOUNTS y ESA; Valade et al. 2019.
- **Cómo citar:** `CITATION.cff` (GitHub lo muestra en «Cite this repository»). Cite también el método y el código
  de MIROVA en que se basa (referencias de arriba).

Desarrollado para apoyar la vigilancia volcánica (contexto SERNAGEOMIN/OVDAS); no es un producto oficial de
monitoreo.
