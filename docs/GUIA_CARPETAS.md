# Folder guide / Guía de carpetas

Start with the first table. The rest is working material, kept so that every result can be traced.
Parte por la primera tabla. Lo demás es material de trabajo, guardado para poder rastrear cada resultado.

## Main folders / Lo principal

| Folder | English | Español |
|---|---|---|
| [`pipeline/`](../pipeline/) | Detection and power calculation. The translated MIROVA code is `mirova_v750_codigo.py`; the grids are in `grillas_mirova.yaml` | Detección y cálculo de potencia. El código de MIROVA traducido es `mirova_v750_codigo.py`; las grillas, `grillas_mirova.yaml` |
| [`volcanoes.yaml`](../volcanoes.yaml) | Volcano list and coordinates | Lista de volcanes y coordenadas |
| [`scripts/`](../scripts/) | Command-line tools. Start with `run_pipeline.py` | Herramientas de línea de comandos. Parte por `run_pipeline.py` |
| [`frontend/`](../frontend/) | Dashboard. `experimental/` holds trial views, not MIROVA results | Tablero. `experimental/` tiene vistas de prueba, no resultados de MIROVA |
| [`tests/`](../tests/) | Automatic tests | Pruebas automáticas |
| [`docs/`](.) | Documentation, mostly in Spanish. Full list in [`INDEX.md`](INDEX.md) | Documentación. Lista completa en [`INDEX.md`](INDEX.md) |

## Data / Datos

| Folder | English | Español |
|---|---|---|
| `data/mirova_equivalent/` | Our results for the 11 volcanoes that MIROVA also follows. The name means "calculated with the MIROVA method"; these are not MIROVA data | Nuestros resultados de los 11 volcanes que MIROVA también sigue. El nombre significa «calculado con el método de MIROVA»; no son datos de MIROVA |
| `data/sombra_34/`, `data/historia_34/` | Preliminary results for the other volcanoes: daily and past | Resultados preliminares de los demás volcanes: diarios e historia |
| `data/swir/`, `data/laboratorio_nhi/`, `data/laboratorio_noche/` | Experimental, from Sentinel-2 and Landsat | Experimental, con Sentinel-2 y Landsat |
| `data/audit_continuous/` | Weekly comparison with MIROVA | Comparación semanal con MIROVA |
| `data/guardia_k_modis/`, `data/guardia_k_viirs/` | Previous detector, kept running only as a check | Detector anterior, que sigue corriendo sólo como control |

## Material from MIROVA, not ours / Material de MIROVA, no nuestro

Source: MIROVA, University of Turin, <https://www.mirovaweb.it>. Used only for comparison, under [its terms](https://www.mirovaweb.it/NRT/credits.php). See [`NOTICE`](../NOTICE).
Fuente: MIROVA, Universidad de Turín. Se usa sólo para comparar, según [sus condiciones](https://www.mirovaweb.it/NRT/credits.php). Ver [`NOTICE`](../NOTICE).

`data/mirova/`, `data/mirova_reference/`, `data/clasificacion_referencia/`, `kmz/`, `imagenes/`, `Pruebas/mirova_real/`, `Pruebas/bajadas por mi/`, `latest_consolidado.csv`,
`01_05_2026_registro_vrp_consolidado.csv`, and some copies inside `experiments/` listed in `NOTICE` / y algunas copias dentro de `experiments/` que detalla `NOTICE`.
`data/mirova_reference/campus2024_vulcano/` comes from another published dataset / viene de otro conjunto publicado (`NOTICE`, 4).

## Working history / Historia de trabajo

| Folder | English | Español |
|---|---|---|
| `experiments/` | Studies and trials, one folder each. Not used for published results unless a document says so | Estudios y ensayos, uno por carpeta. No producen lo publicado, salvo que un documento lo diga |
| `tasks/` | Working notes. `_archive_s80/` keeps the first status log and an old monitor | Notas de trabajo. `_archive_s80/` guarda el primer registro de estado y un monitor antiguo |
| `reports/`, `Pruebas/output/` | Early reports and tests, from 2026 | Informes y pruebas iniciales, de 2026 |
| [`docs/archivo/`](archivo/) | The previous README | El README anterior |
| Other `data/_*` folders | Old trials. Most were archived in a tag: [`DATOS_ARCHIVADOS.md`](DATOS_ARCHIVADOS.md) | Ensayos antiguos. La mayoría quedó archivada en un tag: [`DATOS_ARCHIVADOS.md`](DATOS_ARCHIVADOS.md) |

Some old documents call the goal a "literal clone" of MIROVA. It is internal shorthand for following the published method closely; it does not mean the project is MIROVA or replaces it.
Algunos documentos antiguos llaman «clon literal» al objetivo. Es una forma interna de decir que se sigue de cerca el método publicado; no significa que el proyecto sea MIROVA ni que lo reemplace.
