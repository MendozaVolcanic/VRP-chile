# scripts/

Inventario rehecho en S241 (2026-12-26) contra lo que hay en la carpeta. Cada guion explica en su cabecera por qué
existe y cómo se usa; acá va sólo para qué sirve.

## Corren solos o los llama un flujo

| Archivo | Para qué |
|---|---|
| `run_pipeline.py` | Entrada del pipeline: el NRT, las sombras, los barridos y los reprocesos a mano (`--profile`, `--volcano`, `--start`, `--end`). |
| `borde_pasada.py` | Por qué una pasada no dejó registro (el volcán cayó en el borde de la franja). |
| `geo_vecina.py` | Baja las posiciones del archivo anterior y del siguiente, para `borde_pasada.py`. |
| `corte_dia_barrido.py` | Hasta qué fecha el barrido de huecos procesa también el día. |
| `cobertura_publicada.py` | Escribe en `data/cobertura/` las pasadas que no se pudieron medir. |
| `cobertura_sombra_34.py` | Lo mismo para los volcanes preliminares. |
| `unir_cobertura.py` | Une dos versiones de un archivo de cobertura por contenido. |
| `reintento_cobertura_nrt.py` | Decide si se reintenta una corrida verde con fallas de descarga. |
| `revisar_errores_modis_nrt.py` | Pone en rojo la corrida si un gránulo terminó en error. |
| `publicar_parcial_nrt.sh` | Publica lo que el NRT alcanzó a procesar antes de fallar. |
| `validar_parcial_nrt.py` | Comprueba que esa publicación parcial sea válida. |
| `validar_tras_rebase.py` | Después del rebase, comprueba que no falte ninguna pasada publicada. |
| `barrido_nrt_standard.py` | Elige qué registros provisorios pasar al producto definitivo de NASA. |
| `ventana_sombra.py` | Ventana de fechas de las sombras y del barrido de huecos. |
| `sync_mirova_csv.sh` | Baja los CSV de MIROVA y rehace `data/mirova/`. |
| `guarda_llaves_consolidado.py` | Rechaza un CSV de MIROVA con llaves repetidas. |
| `avisar_llaves_perdidas_consolidado.py` | Avisa si la copia nueva del CSV perdió filas. |
| `rebuild_mirova_from_consolidado.py` | Rehace `data/mirova/<volcán>.json` desde el CSV; lo llama la sincronización. |
| `tachar_secreto_log.py` | Tacha el token en los registros que se suben como artefacto. |
| `token_edad.py` | Días que le quedan al token de NASA. |

## Arman el sitio (`pages-deploy.yml`)

| Archivo | Para qué |
|---|---|
| `build_recent_json.py` | Datos recientes livianos por volcán. |
| `build_serie_json.py` | Serie completa liviana para el mosaico. |
| `build_archivo_json.py` | Archivo de detecciones de `frontend/archivo.html`. |
| `cola_historia.py` | Decide qué reproceso de la historia parte después (`cola-historia.yml`). |
| `build_ovdas_csv.js` | Los CSV para la base de OVDAS (`data/ovdas/` del sitio), con las reglas del tablero; `ovdas_leeme.txt` es su explicación. |
| `build_marcas_preliminares.py` | Marcas y clase de los volcanes preliminares. |
| `marcas_preliminares_predicado.js` | La regla del tablero que usa el anterior. |
| `podar_sitio_pages.py` | Saca del sitio las carpetas de `data/` que ninguna página lee. |
| `versionar_recursos.py` | Agrega la versión a los `.js` y `.css` de cada página. |

## Vigilan

| Archivo | Para qué |
|---|---|
| `auto_audit_weekly.py` | Auditoría semanal contra MIROVA. |
| `controles_datos_publicados.py` | Controles semanales de los datos publicados. |
| `comparacion_via_k.py` | Comparación diaria del detector vigente, el anterior y MIROVA. |
| `medir_cadencia_cron.py` | Cuántas corridas programadas ocurrieron de verdad. |
| `medir_atraso_despacho_nrt.py` | Dónde se atrasa el NRT: al crearse o al arrancar. A mano. |
| `nrt_monitor_decision.js` | Decisión del monitor del NRT. |
| `vigilar_plataformas.py` | Avisa cuando un satélite deja de entregar. |
| `ceses_esperados.json` | Ceses de satélites ya anunciados; lo lee el anterior. |
| `vigilar_osf_mirova.py` | Avisa si MIROVA publica algo nuevo en OSF. |
| `osf_mirova_linea_base.json` | Línea base del anterior. |
| `vigilar_pages_servido.py` | Compara lo que sirve el sitio con lo desplegado. |
| `vigilar_sombra_34.py` | Avisa si la sombra de los preliminares deja de correr. |
| `revisar_sombra.py` | Comprueba que una corrida de la sombra produjo registros. |
| `vecinos_sombra_34.py` | Separa el calor que puede ser de un volcán vecino. |
| `revisar_guardia_modis.py` | Comprueba la corrida de la guardia de MODIS. |
| `revisar_guardia_viirs.py` | Comprueba la corrida de la guardia de VIIRS. |
| `vigilancia_guardia_modis.py` | Busca alertas fuertes de MIROVA que no publicamos, en MODIS. |
| `vigilancia_guardia_viirs.py` | Lo mismo en VIIRS. |
| `vigilancia_sombra.py` | Su flujo está retirado, pero las guardias importan sus funciones. |

## Miden contra MIROVA (los importan las vigilancias y la auditoría)

| Archivo | Para qué |
|---|---|
| `banco_paridad.py` | Banco de paridad por pasada, con negativos. |
| `banco_paridad_variantes_d9.py` | El mismo banco con las variantes de la regla D-9. |
| `calidad_referencia_mirova.py` | Desde qué fecha sirve cada canal de MIROVA. |
| `clase_mirova.py` | Clase de intensidad y qué es una alerta protegida. |
| `clasificacion_referencia.py` | Clasifica cada pasada nuestra contra la referencia. |
| `clasificar_referencia.py` | Uso a mano del anterior. |
| `referencia_mirova_unificada.py` | Referencia por pasada: CSV, OCR y respaldo. |
| `perdidas_aceptadas.py` | Registro de alertas que ya se decidió no perseguir. |
| `descomponer_magnitud_osf.py` | Descompone la razón de magnitud contra el archivo OSF. |
| `verificar_coeficientes_osf.py` | Comprueba los coeficientes contra el archivo OSF. |

## Reprocesos de historia y estudios

| Archivo | Para qué |
|---|---|
| `armar_historia_atras.py` | Une los trozos de los años anteriores a 2025-02-15 en un archivo por volcán y año. |
| `inventario_alertas_reemplazo.py` | Antes de reemplazar historia: qué alertas se perderían. |
| `reemplazar_ventana_reproceso.py` | Reemplaza una ventana de la serie publicada. |
| `verify_reproc.py` | Revisión rápida después de un reproceso. |
| `backfill_geometry.py` | Rellena los ángulos de observación en registros antiguos. |
| `reparar_product_version_modis_s133.py` | Corrige la etiqueta provisorio o definitivo en MODIS. |
| `split_date_window.py` | Parte una ventana de fechas en trozos que caben en un trabajo. |
| `merge_chunk_stores.py` | Une esos trozos. |
| `plan_trozos_ab.py` | Planifica un A/B con todos los brazos en el mismo trabajo. |
| `reproc_brazos.py` | Corre los brazos de ese A/B. |
| `unir_trozos_ab.py` | Une sus trozos. |
| `evaluador_comun.py` | Evaluador común de los A/B por sensor. |
| `build_c2ab_windows.py` | Ventanas del A/B de S118, cerrado. Lo vigilan dos pruebas. |
| `nrt_local.bat` | Corre el NRT en el PC si GitHub se cae. |

## Preparan capas y geometría del tablero (a mano)

| Archivo | Para qué |
|---|---|
| `generar_capa_agua.py` | Cuerpos de agua por volcán. |
| `generar_esquinas_grillas.py` | Esquinas de la grilla de MIROVA por volcán y sensor. |
| `roi_v750b_a_grillas.py` | Lleva la región sensible de VIIRS 750 a `pipeline/grillas_mirova.yaml`. |
| `extract_mirova_centers_from_kmz.py` | Centros y radios desde los KMZ de MIROVA. |
| `medir_centros_nhi.py` | Centro y tesela del área NHI. |
| `radios_laboratorio.py` | Radio del edificio por volcán para el laboratorio. |
| `credito_mirova.py` | Pone el crédito a MIROVA en cada vista. |
| `build_mirova_imgs_index.py` | Índice de la galería de imágenes. |

## Documentos, citas y bibliografía (a mano)

| Archivo | Para qué |
|---|---|
| `libro_de_cuentas.py` | Recalcula las cifras que el proyecto afirma. |
| `libro_de_pruebas.py` | Genera `docs/LIBRO_DE_PRUEBAS.md`: qué se probó y con qué. |
| `paper_numbers.py` | Números del manuscrito. |
| `remapear_citas.py` | Corrige las citas `archivo:línea` cuando se mueve el código. |
| `audit_corpus_documentacion.py` | Cuántos documentos cubre la síntesis bibliográfica. |
| `audit_lectura_papers.py` | Qué artículos se leyeron a fondo. |
| `vault_link_papers_to_project.py` | Enlaza los artículos del Vault con este proyecto. |

## Lo que se retiró en S241

Salieron 25 guiones de un solo uso (limpiezas, migraciones y reprocesos de S11 a S130) que nadie llamaba. Para verlos o
recuperar uno: `git checkout pre-s241-archivos-sin-uso -- scripts/<nombre>`.

## Al agregar uno

Suma su fila acá. Si es de un solo uso, escribe en su cabecera cuándo se puede borrar.
