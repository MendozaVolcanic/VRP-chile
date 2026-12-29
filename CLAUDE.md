# VRP Chile

Sistema VRP independiente para volcanes chilenos (equivalente MIROVA, propio).
Repo: https://github.com/MendozaVolcanic/VRP-chile

> **Versión corta (S173; recortada en S208, 2026-12-02).** Cada regla dice lo que hoy es verdad; «(historia: X)»
> remite a `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\docs\CLAUDE_HISTORIA.md` (al final,
> sección «S208» con el texto íntegro que salió: marcas ⚠️, evidencia, cifras). **Léela antes de reabrir un frente
> cerrado o de citar un número.** Rebaja nueva: estado vigente acá y texto viejo en la historia (A113).

> ⚖️ **SDA en producción (Resolución CPLT N°372).** En código de detección o clasificación: cabecera FICHA, «POR
> QUÉ» por bloque y [`docs/FICHA_SDA_VRP_CHILE.md`](docs/FICHA_SDA_VRP_CHILE.md) al día (estándar:
> [`../../GUIA_MAESTRA_TRANSPARENCIA_ALGORITMICA.md`](../../GUIA_MAESTRA_TRANSPARENCIA_ALGORITMICA.md)). **La
> versión de la ficha se toma al mergear (S185):** quien mergea une `origin/main`, agrega la fila, pone la cabecera
> en la versión siguiente a la de main con la fecha del merge (la anterior pasa a «Versión anterior»), espera el CI y
> mergea con `--match-head-commit`. (historia: SDA)

## Worktree canónico y primer comando (LEER PRIMERO)

Canónico: la raíz `C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile/`, en `main` (A52). Los bloques
de arranque desde S151 viven en `loop/activo` (`git ls-tree --name-only origin/loop/activo tasks/`). (historia: Worktree)

```bash
cd "C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
git fetch origin --prune && git pull --ff-only
git ls-tree --name-only origin/loop/activo tasks/ | grep -E 'BLOQUE_ARRANQUE_S[0-9]+\.md$' | sort -V | tail -1   # leerlo: git show origin/loop/activo:<esa ruta>
ls docs/AUDIT_S*.md | sort -V | tail -1
cat docs/MIROVA_DIVERGENCES.md
```

## Misión vinculante (LEER ANTES DE TOCAR PIPELINE)

> **Producción: vía «código MIROVA» en los tres sensores** (`pipeline/mirova_v750_codigo.py`;
> `enable_modis_codigo_mirova`, `enable_v375_codigo_mirova`, `enable_v750_codigo_mirova`), también en la historia de
> los 11 Tier A desde 2025-02-15. K es guardia (`pipeline/profiles/guardia_k_modis.yaml`, `guardia_k_viirs.yaml`;
> `scripts/vigilancia_guardia_modis.py`, `scripts/vigilancia_guardia_viirs.py`): lo que un documento diga de la
> producción con K (D11, D12, D21, D22, D25, D26, D32, `f5_core_vrp_mw`) describe la guardia. Lo que la vía decide
> fuera del código de MIROVA: D36. **La reversión pre-autorizada** (`git revert` del PR de cada sensor) **está
> SUSPENDIDA desde S192** hasta que Nicolás apruebe qué pasa con la historia publicada; una `REVERSION_CANDIDATA` se
> confirma en la imagen de MIROVA y va a Nicolás el mismo día. (historia: Misión vinculante)

**Objetivo: clon literal MIROVA NRT.** Antes de tocar `pipeline/`, leer [docs/MISSION.md](docs/MISSION.md) y
aplicar las 3 preguntas; si las 3 dan NO, no implementar y anotarlo en `tasks/backlog_*.md`. Parches viejos
(`MAX_SIGMA_COMPONENT_K=7K`, vent-path, `exclude_zones`, Reglas D, cloud mask, pisos VRP) no vuelven sin ese paso.

## Documentación bibliográfica (leer ANTES de buscar online)

PDFs en `documentacion/` (el Vault tiene notas, no PDFs: A35); source of truth
`documentacion/BIBLIOGRAPHY_SYNTHESIS.md` (su fila de VIIRS 750, Di Bella 2024, no es MIROVA). Claves:
`sp426.5.pdf`/`sp426_5.txt` (Coppola 2016a), `THESIS_MASSIMETTI.pdf`, `coppola2024_chapter.txt`,
`campus2024_extracted.txt`. Local primero (`find documentacion/ -iname "*<topic>*"`), online al final.
(historia: Documentación bibliográfica)

## Reglas científicas (no negociables) (historia: Reglas científicas)

- **VRP MIR (Wooster)**, validados S14 contra MIROVA v2.5 OSF (error ≤0,17 % en 48.334 de 48.360 filas; las otras 26
  son VIIRS 750 a más de 50° de cenit; `scripts/verificar_coeficientes_osf.py`): MODIS `WOOSTER_COEFF=18.9`, VIIRS 750
  M13 `19.7`, VIIRS 375 I4 `18.0`; A_pix nadir fijo en los 3. NO usar Di Bella 2024 k=2,48×10⁷ para VIIRS 375.
- **VRP TIR (I05)**: no se publica: la vía publica sólo la VRP MIR (0 de 77.802 registros de los 11 Tier A traen
  `vrp_tir_mw`; main 7e0c49702, 2026-12-14). El código con Stefan-Boltzmann de píxel puro (Ec. 5 de Aveni 2024) está
  en el camino VIIRS del detector anterior (`pipeline/process_viirs.py`), apagado por `enable_vrp_tir_output: false`
  (`mirova_equivalent.yaml`, heredado por la guardia K). La formulación vigente del grupo es la Ec. 9 de Aveni et al.
  2025 (GRL, p. 4; k_TIR 60,17 µm·sr en I5, Fig. 2, p. 5), cuyo resumen dice que el supuesto de píxel puro subestima
  hasta ~90 % las fuentes de ≲600 K: toda VRP TIR nueva usa la Ec. 9 (`pipeline/vrptir.py`; diagnóstico opcional en
  `process_viirs.py` con `enable_vrptir_aveni`, encendido sólo en `experimental_lowT`). D3 abierta
  (`docs/DRIFTS_S17.md`, marca S224).
- **Detector de producción (la vía)**: port del código operacional de MIROVA VIIRS 750 (OSF zm62w, D34,
  `docs/S158_CODIGO_MIROVA_VS_VRP_CHILE.md`), validado contra Octave y MATLAB y vigilado por
  `tests/test_mirova_v750_codigo_s162.py`: grilla fija (`pipeline/grillas_mirova.yaml`), K1 -0,7, dNTI mínimo 0,02
  fuera de la cumbre, kernel dNTI de media 3 × 3 con el central, fondo interpolado bajo halo, `vrp_mw` = suma de
  todos los alertados, banda 22 primaria en MODIS (D21). MODIS y VIIRS 375 cambian bandas, λ, coeficiente, paso y
  caja, agregan el corte de 5 km y heredan de 750 el resto sin medirlo aparte (D36); el K1 y el piso de 750 en MODIS
  (no -0,8 y 0,01 de la Tabla 1) no cambian ninguna detección de MIROVA (`experiments/_s190_d36/INFORME.md`).
- **Guardia K** (S153, #850): sin Test 1 integrado (`enable_test1_path: false`, D30), conectiva `max` en Tests 2 y 3,
  piso C1 **y** `μ+C2·σ`, banda 22 primaria en MODIS, kernel dNTI `np.mean` de 8 vecinos (D1); tag
  `pre-s153-adopcion-k`.
- **Detector anterior** (en `experimental`, A117): N·σ 5/10 noche y 15 día, C1 0,003/0,010 y 0,02 día, rama `min`,
  banda 21; fiel al paper, no al código de MIROVA. El test de BT con N·σ está apagado (D31); el Test 1 integrado era
  detector propio (su cita «Coppola 2015» es Heap et al.).
- **Divergencias**: D21 (banda 22 primaria y 21 donde la 22 satura; en la guardia, `enable_modis_b22_primary: true`),
  D22 (compuerta `bt > t_bg + 3 K`, encendida), GAP #A (guard `tests/test_guard_gap_a_pool_musigma_s128.py`;
  `ENABLE_TEST1_K1_RETIRE_FROM_HOT_MASK` en `False`). «No quedan gaps de fidelidad literal» es FALSO.
- MIR también de día: MODIS desde el 2026-11-21 (D27) y VIIRS desde el 2026-12-09 (D-10), con las constantes diurnas del .m. Bandas:
  MODIS 21/22 + 31; VIIRS I04/I05; M13/M15. Constantes exactas del paper y cita en todo cambio metodológico. Si
  dudas de un método, dilo; nunca adivines.

## Reglas geométricas S14 (MIROVA-equivalent) (historia: Reglas geométricas)

- `radius_km = 25 km` en los 11 Tier A (grilla MIROVA UTM 51×51 km); los 44 restantes en 5 km
  (`volcanoes.yaml`: `{25: 11, 5: 44}`, S131; 44 desde S212).
- `inner_radius_km` por volcán (KML MIROVA):

  | Volcán | inner | Volcán | inner |
  |---|---|---|---|
  | Lastarria | 3 | Lascar, Isluga, NdC, Llaima, Villarrica, Chaiten | 5 |
  | Planchón-Peteroa | 3 | Tupungatito | 7 |
  | Copahue | 4 | PuyehueCordonCaulle | **20** |

- Esquema dual «detectar amplio + clasificar visual»: dentro de `inner_radius_km` → `distance_class="summit"`;
  fuera → `"far"`. No se filtran, se clasifican.
- En la vía la ROI de detección es la caja del `.m` sobre la grilla de MIROVA (`roi_v750` de
  `pipeline/grillas_mirova.yaml`: `def`, `crater` en Cordón Caulle, `sens` en Tupungatito, `circulo` en Copahue, que es
  `def` más 4 km alrededor del centro de la grilla, desde #1327; VIIRS 375, 2,5 km alrededor de (X0, Y0) (D43), más el cráter de 2011 en Cordón Caulle, y caja C13 en Tupungatito; MODIS `def`, 5 × 5 al
  centro, 7 × 7 en Copahue); `inner_radius_km` sólo clasifica.
- **Posición «radiante»** (Nicolás, 2026-11-15): la del record de la vía es el centroide del cúmulo 8-conexo de la
  alertada de mayor radiancia MIR, aunque haya otra más débil en el cráter; de ahí salen `distance_class` y la
  publicación (el VRP no depende de ella). `Distancia_km` de MIROVA no sirve para elegir. Prueba:
  `tests/test_guard_regla_posicion_radiante_s186.py`; detalle en D8'.
- Campo unificado `final_hotspot_lat/lon/dist_km`, el único que usan dashboard y auditorías (en K, fallback
  eruption→vent; en la sombra, sin `vent_lat`, `get_detection_anchor` usa el catálogo). `hotspot_*` es el píxel más caliente;
  `vrp_mw` es la suma de todos los alertados, no la del cúmulo (D8', D32, D36).

## Reglas operacionales A1 a A119 (estado vigente)

El puntero de cada regla es su ID: la entrada **Ann.** de `docs/CLAUDE_HISTORIA.md` (sección S208 y cuerpo
original). Las que se explicaban por el Test 1 integrado (A12, A19, A66, A67, A69, A100, A114) valen como lección de
método: ese camino no corre desde #850 (D30). (historia: Reglas operacionales)

- **A1.** Calibrar con data pública del mismo grupo (OSF, Zenodo) antes de creerle al paper.
- **A2.** Agotar diagnósticos sobre data en disco antes de reprocesos caros.
- **A3.** Todo campo de distancia dice desde qué punto mide (`final_hotspot_dist_km`).
- **A4.** Un juego de umbrales por sensor; por volcán sólo varía la geometría.
- **A5.** Valores oficiales de MIROVA (KML, OSF) tal cual; divergir sólo en `experimental`.
- **A6.** Trazar callers antes de concluir comportamiento.
- **A7.** «No calculado» ≠ «calculado pero no persistido».
- **A8.** Reprocesar un día con código actual antes de creerle a un handoff.
- **A9.** MIROVA = Torino + Firenze + Sapienza; no INGV Catania (Di Bella, Del Negro...) ni CNR-IMAA Potenza (NHI).
- **A10.** `vrp_mw` = `pc.vrp_mw` = suma de los alertados (D32); si la suma es negativa, `vrp_mw` 0 (D36).
- **A11.** Universo MIROVA = CONS + OCR; `FALSO_POSITIVO_OCR` es etiqueta del scraper.
- **A12.** El patrón térmico decide, por A/B (A19); ΔT reales Láscar 16,9 K, Isluga 8,3 K.
- **A13.** FALSA: la distancia de Villarrica se cuantiza a la celda de grilla (D15).
- **A14.** Variantes de nombre del CSV: `PlanchonPeteroa`, `Puyehue-Cordon Caulle`, `Nevados de Chillan`.
- **A15.** `timeout >= duración_esperada × 1.3`.
- **A16.** Pre-escribir scripts de audit mientras corren workflows.
- **A17.** OBSOLETA; el OCR vivo es `.../mirova_v1_snapshot/registro_vrp_ocr.csv`.
- **A18.** Un preview offline no predice la selección de cúmulo: validar con reproc real.
- **A19.** El patrón térmico no es universal (Tupungatito): decidir por volcán con A/B.
- **A20.** Anomalías difusas (PCC): magnitud agregada + geometría, no centroide (D7).
- **A21.** Las bandas de los gates R2 dependen del régimen (`docs/R2_GATES_BY_REGIME.md`).
- **A22.** PP es bimodal en selección de cúmulo: multi-caso (3 a 5 ALERTAs), reportar la moda.
- **A23.** D9 viva sólo en la co-validación del path D sobre fondo frío; la vía no tiene tope de 5 MW.
- **A24.** El TIF de MIROVA no es VRP por píxel sumable (D6).
- **A25.** `git fetch origin --prune` al inicio; el `main` local no es `origin/main`.
- **A26.** Calidad sobre tokens; sin re-lecturas, polling ni salidas gigantes.
- **A35.** Números de notas Vault `ai_generated` se cotejan con el PDF.
- **A36.** OBSOLETA: no aplicar sec³ (nadir fijo).
- **A37.** Saturación: MODIS `SI=65533`, VIIRS bit 2 del quality flag.
- **A38.** Borrado masivo (>10 archivos o >50 MB): inventario, tag `pre-<scope>-cleanup` + push, confirmación.
- **A39.** Claude mergea sola los PR que recomienda (`mergeStateStatus=CLEAN`, CI verde, 0 regresiones, ficha al mergear, `--match-head-commit`) e informa; lo dudoso se pregunta. «0 checks» recién abierto es SIN DATO; tras editar un documento, `grep -rl <archivo> tests/`.
- **A40.** Bibliografía: manual `investigacion` (OpenAlex) antes que WebSearch.
- **A41.** Perplexity Pro vía `Claude_in_Chrome` con `&sources=scholar`.
- **A42.** OBSOLETA: el HTTP 422 era el «Norway Problem» (A43).
- **A44.** Un worktree dedicado por subagente paralelo que toque git.
- **A45.** Tag defensivo + push y sí explícito de Nicolás antes de tocar `pipeline/process_*.py`, `store.py` o `mirova_equivalent.yaml`.
- **A46.** `hotspot_*` vs `primary_cluster.*` es vector de bugs: auditar los gates downstream.
- **A47.** Reproc local nunca paralelo sobre el mismo `data_subdir`; JSON corrupto: `git checkout origin/main -- <archivo>`.
- **A48.** Validar la convención de un subagente (`VIIRS_SNPP/NOAA20/NOAA21` = 375 m; `VIIRS_*_750` = M-band).
- **A49.** Al insertar código entre dos estructuras, revisar con `git diff` el `return` anterior.
- **A50.** Antes de llamar «pre-existente» a una falla, mirar `git show origin/main:<archivo>`.
- **A51.** Auditoría completa cada 20 sesiones; con >3 contradicciones, consolidar.
- **A52.** Worktrees no-main se atrasan: `git log --oneline HEAD..origin/main`.
- **A53.** Hasta 12 PRs por sesión (soft) y 20 (hard); persistir todo hallazgo en el momento.
- **A54.** Los «FP» son mayormente anomalías reales: clasificar (a/b/c/d) antes de un «fix de precisión».
- **A55.** Gate «intra-radio por path»: ¿ya lo hace el frontend?, ¿qué categoría física filtra?
- **A56-A60.** Reglas preventivas NRT en `docs/META_RULES_S80.md`.
- **A61.** Auditar detección incluye lat/lon contra el cráter y el TIF de MIROVA.
- **A62.** La insistencia del experto es señal: asumir error y refutarlo con datos.
- **A63.** Consolidar config no revierte fixes deliberados (`git log -S`, test de regresión).
- **A64.** Red NASA: circuit-breaker por host; ConnectTimeout no se reintenta, ReadTimeout sí.
- **A65.** Hangs de CI: markers `print(..., flush=True)` por etapa antes de adivinar.
- **A66.** A/B de 3 brazos con criterio pre-registrado; `ENABLE_UTM_REGRID = False` sólo rige en K (D17).
- **A67.** Cambiar área o escala (nadir fijo, D17) cambia la detección: verificar FN por record.
- **A68.** Separar display de over-detección real; el proxy `t_bg<270K` está contaminado por altitud.
- **A69.** En nevados, ¿MIR absoluto o NTI? El gradiente topográfico lo atenúa el NTI y lo cancela el ETI.
- **A70.** Offset direccional con mediana (Δlat, Δlon, rumbos), por sensor y por path.
- **A71.** Probes con reintentos bloquean la cuenta Earthdata; no tocar credenciales de Nicolás.
- **A72.** Artefacto: no generarlo; señal real sub-umbral (cat-b): display legítimo.
- **A73.** Gatear decisiones binarias sobre el first-pass dentro del inner, no sobre agregados.
- **A74.** Verificar el índice absoluto antes de concluir «normalización rota».
- **A75.** Probe de atribución por etapa con monkeypatch read-only.
- **A76.** OCR VIIRS 375 alto de día cerca del mediodía es sospechoso; «Coppola 2023 §2.5, ~5 %» está CORRUPTA.
- **A77.** «Erupciona y VRP no lo ve»: mirar MIROVA OLI/MSI (SWIR); el foco puede ser sub-píxel.
- **A78.** Explosiva ≠ efusiva: escanear `nti_max` multi-sensor antes de concluir FN.
- **A79.** Al adoptar un parámetro, verificar el evento que lo motivó.
- **A80.** `nti_max` plano (~-0,9) es sanity check, pero NO discrimina real de artefacto.
- **A81.** El bug A46 es bidireccional: medir ambas caras contra MIROVA, preferir el fix unidireccional.
- **A82.** El «irreducible / agotado» NO vale; qué hacer con D11 lo decide Nicolás.
- **A83.** El AUC 0,859 no tiene script (re-medido 0,762); sigue la búsqueda de discriminante.
- **A84.** ctx_cluster de Llaima y Lastarria indistinguibles (A/B de S106 descartado).
- **A85.** Medir el daño antes de una cerca geométrica; un cúmulo lejano más fuerte no es robo.
- **A86.** Anclar «hoy» a la hora del servidor (`gh api -i <repo>` → header `Date`).
- **A87.** Un flag que se apaga no prueba que el problema se fue: verificar en los records.
- **A88.** Data que pasa a alimentar el frontend deja de ser descartable en el mismo PR.
- **A89.** «No aparece» ≠ «no está»: trazar cómo lo lee el código (flags desde `pipeline.profile`).
- **A90.** Un conteo absoluto sobre un corpus vivo no se compara entre sesiones: proporción y ventana.
- **A92.** Un guard por subcadena da falso verde: exigir frontera de palabra.
- **A93.** Un radio no es una posición; «verdes» no es una ventana; un pareo no es el conjunto que dice contar.
- **A94.** Un caso de referencia justifica investigar, no priorizar; medir por noche.
- **A95.** Leer un PDF en la imagen renderizada (`get_pixmap(dpi=200)`), no en la capa de texto.
- **A96.** Nunca `git stash pop` sin `git stash list`; con squash, verificar por contenido, no con `git cherry`.
- **A97.** Atribuir un mecanismo simulando la etapa siguiente con el predicado literal del dashboard.
- **A98.** La brecha de paridad es sobre-publicación, no recall; toda métrica lleva negativos limpios.
- **A99.** El 0,995 compensa entre volcanes: sigue la búsqueda en k, área, banda o Planck.
- **A100.** El keep-peak focal (`FOCAL_CLUSTER_KEEP_PEAK`, `pipeline/process_modis.py:1382`) sólo actúa en K; el del Test 1, nunca.
- **A101.** Las citas `file:line` se remapean por contenido (`scripts/remapear_citas.py`), salvo A6 y A49.
- **A102.** Al corregir una función, buscar también sus copias en línea.
- **A103.** La pérdida de vecinos tibios está en la detección, no en el ensamblado.
- **A104.** Una métrica con ventana que cruza #535 (2026-08-28 23:00 UTC) se mide por tramo.
- **A105.** El OSF v2.5 NO está supervisado a mano: sus conteos no valen para el NRT.
- **A106.** GeoTIFF VIIRS 375 de MIROVA en UTM nativo sólo del 2026-09-14 06:36 al 2026-09-15 06:24 (luego EPSG:4326).
- **A107.** Una cota de distancia escalar sirve para descartar, no para identificar.
- **A108.** Un run 100 % verde no prueba cobertura pareja: contar pasadas por brazo.
- **A109.** Medir contra el mismo gránulo infla: otra pasada de la misma noche (45 a 120 min).
- **A110.** Un control se valida midiendo su nulo sobre datos sin nada que detectar.
- **A111.** Un cierre sin respaldo citable es una creencia; sin respaldo ≠ refutado.
- **A112.** Una línea base se corre sobre un árbol quieto; con edición durante la corrida, se descarta.
- **A113.** Una rebaja se propaga a los hijos en el mismo PR, con marca al inicio y el texto viejo conservado.
- **A114.** Una palanca que satura la métrica esconde las demás: estratificar antes de medir.
- **A115.** Umbrales: `mirova_equivalent` contra MIROVA; `experimental` contra OVDAS y SWIR.
- **A116.** Medir cuántos casos mueve un cambio, y que el instrumento puede dar ≠ 0.
- **A117.** Perfil derivado vigilado por dirección (sólo pisos); el laboratorio ve menos en MODIS.
- **A118.** Un flag de umbral o geometría llega a todos sus consumidores; la caja ROI1 NO CUMPLE (veto).
- **A119.** Antes de usar los CSV de MIROVA, mirar desde cuándo sirve cada canal (`scripts/calidad_referencia_mirova.py`). S151: el «86 % en enero» era Tupungatito en el denominador; «0 alertas MODIS dependen del OCR» es falso: eran 5 al 2026-10-09 (medición de S150, `docs/audit_s150/meta/VERIFICADOR_DATOS.md` D5, escrita aquí el 2026-10-14) y 2 al 2026-12-06 con la copia de `e956bd923` (auditoría S213, E-706); el número varía con el consolidado (A90).

## Explicar como geólogo, no como programador

Primero el fenómeno físico, después el mecanismo del pipeline y si tiene sentido, al final sólo los números
necesarios; nombrar el trade-off FP vs FN. Nunca adivinar un valor físico o instrumental: ir a mirarlo.

## Arquitectura (historia: Arquitectura)

- `pipeline/`: fetch.py, process_modis.py, process_viirs.py, process_viirs_mod.py, store.py, scan_geometry.py.
- `frontend/`: `index.html`, `diario.html`, `mosaico.html`, cada una con su copia de `mirovaEqVrp`: un cambio de
  display se replica en las 3; `comparacion.html` no la usa. Verificar en navegador real; GitHub Pages despliega en
  push a `frontend/**`.
- `volcanoes.yaml`: 55 volcanes; 11 Tier A en el NRT; los otros 44 (42 activos; 10 de la etapa 1 de los 87, S212) corren a diario con la vía
  (`sombra-34.yml`, `data/sombra_34/`) y se ven en el tablero.
- `nrt.yml`: cron 2 h, matrix por volcán, timeout 50 min. Reprocesos de historia en la máquina de Nicolás
  (`scripts/run_pipeline.py --profile X --volcano Y --start ... --end ...`), nunca full-history en Actions.
  `data/` JSON commiteado; L1B/HDF nunca.

## Skill triggers (OBLIGATORIO invocar antes de actuar)

Bug, FP/FN inesperado, anomalía o regresión: `superpowers-systematic-debugging`. Fix de >20 líneas en `pipeline/`
o experimento nuevo: `writing-plans` + `test-driven-development` (este también al editar `pipeline/process_*.py` o
`scan_geometry.py`). Paso atrás metodológico: `superpowers-brainstorming`; con `enable_*: true` en
`mirova_equivalent.yaml`, además R2 pixel-level (`docs/PROCESS_RULES_S33.md`). Plan escrito: `executing-plans`.
Declarar listo, pushear a main, cerrar item: `verification-before-completion`. A/B con «mejora» >30 %: debugging +
R3 audit independiente (`experiments/76_audit_independent.py`). Tocar `pipeline/audit_metrics.py`: R1 + R7, tests
sintéticos antes (`tests/test_audit_metrics.py`). 2+ investigaciones independientes: `dispatching-parallel-agents`.
«automatiza X», «cada vez que Y»: `update-config`. DataFrames/HDF grandes: `pandas-pro`; script >5 min:
`python-performance-optimization`. A/B con profile flag: `.github/workflows/_archive/reproc-ab-p3-1.yml` + 2
perfiles con `data_subdir` aislado. Cerrar sesión con learnings: `revise-claude-md` +
`anthropic-skills:consolidate-memory` + `docs/SESSION_CLOSE_CHECKLIST.md`. Si dudas si una skill aplica,
invócala. Todo hallazgo se persiste en el momento, no al cierre.

## Glosario obligatorio (historia: Glosario)

MIROVA es la hoja de respuestas; cada noche-satélite de cada volcán es una pregunta. **TP**: ambos detectan.
**FP**: sólo nosotros (lago tibio, nube fina, nieve). **FN**: sólo MIROVA, lo más grave. **TN**: ninguno. MIROVA
cuenta y suma **píxeles** alertados, no regiones. **Precision** = TP/(TP+FP). **Recall** = TP/(TP+FN), contra
MIROVA en las dos direcciones (`docs/MISSION.md`): ninguna alerta protegida (≥1 MW) se pierde; rige la lectura A
(D-4); alertas VIIRS 375 ≤0,05 MW cuentan como «MIROVA no vio nada» (D-9). **F1**: media armónica. **Ratio
ours/mirova**: mediana = sesgo. **Tier A/B/C**: ≥30 / 5 a 29 / <5 refs. **vent-path**: un píxel del cráter.
**eruption-path**: clúster. **σ_bg**: desvío en el anillo. **Path A/B/C**: BT / NTI absoluto (>-0.8) / NTI relativo.

## Regla de publicación en dashboard

Todo cambio que modifique detecciones (perfil, umbral, reproceso, fix en `pipeline/`) se refleja en el
dashboard antes de declararse completo: correr, commitear el JSON en `data/mirova_equivalent/`, verificar que
GitHub Pages publicó. Si es sólo del perfil `experimental`, decirlo y no contaminar la vista operacional.

## Regla de delegación (control de contexto)

Archivos >500 líneas o varios archivos → subagente `Explore` con resumen <500 tokens; auditorías largas → el JSON
del snapshot; investigaciones paralelas → `dispatching-parallel-agents`; estado entre sesiones → memoria.

## Constraints técnicos (historia: Constraints técnicos)

- `pyhdf` lee HDF4 en Windows con el entorno conda `vrp` y su `Library\bin` en el PATH (sin él sale con código 127
  y sin mensaje); bajar gránulos pide Actions. LANCE NRT ~3 h. NOAA-20: buscar v2 y v2.1.
- **Credenciales**: el NRT usa `EARTHDATA_TOKEN` (rotación cada 50 días; fecha en
  `C:\Users\nmend\OneDrive\Escritorio\claude\REGISTRO_CREDENCIALES.md`); el par usuario/clave está VENCIDO y bloquea
  la cuenta (A71): workflows nuevos sólo por token, copiando el `env` de `nrt.yml`.
- `fetch.py` intenta Standard y cae a `_NRT`; `store.py` auto-upgrade NRT→Standard.
- Encoding Windows: `sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')`.
- `volcanoes.yaml`: editar con `Edit` (`yaml.safe_dump` destruye comentarios).
- Actions: max-parallel=8, fail-fast=false, cron 2 h, timeout 50 min por paso. Matrix de fechas sobre el mismo
  JSON: `max-parallel: 1` o chunks + merge.
- **Concurrency**: quien hace `git push` a main lleva `group: push-main` **o** su propio retry `pull --rebase` +
  `push`, no ambos (en `nrt.yml`, a nivel workflow). Contrato:
  `tests/test_guard_declarado_vs_efectivo_s131.py::test_g4_pusher_push_main_o_retry`.
- Geofencing por volcán (`max_hotspot_dist_km`). Refs del scraper son NRT: https://github.com/MendozaVolcanic/Mirova-v1
- Frontend: el gráfico lee `primary_cluster.vrp_mw` (`vrpTablero` → `mirovaEqVrpDisplay` → `mirovaEqVrp`), o el
  núcleo F5 en records K; sin `primary_cluster`, `r.vrp_mw ?? r.vrp_mir_mw ?? 0` en las tres copias: `vrp_mir_mw` sólo
  si falta `vrp_mw` (0 de 304.828 records hoy, S216). `isValidDetection` no tiene respaldo a `vrp_mir_mw`.
- earthaccess: `g["umm"]["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"]`.
- `workflow_dispatch` sólo con el yml en `main`. **Norway Problem (A43)**: quotear `"on":`; verificar con
  `python -c "import yaml; print(list(yaml.safe_load(open(<path>)).keys()))"`.

## Estado (puntero, NO duplicar estado acá) (historia: Estado)

1. `tasks/BLOQUE_ARRANQUE_S<N>.md` más reciente (`sort -V`; desde S151 en `loop/activo`). 2. `MEMORY.md` del
proyecto. 3. Última auditoría: `ls docs/AUDIT_S*.md | sort -V | tail -1`. 4. `docs/MIROVA_DIVERGENCES.md`: el
estado de cada D en su encabezado (D9 no está cerrada; D11 y D12 los decide Nicolás). 5.
`docs/SESSION_INDEX_CONSOLIDATED_S80.md`: ancla S1-S80. 6. `docs/SINTOMAS.md`: leer el síntoma antes de proponer
una palanca. Al cerrar sesión NO escribir estado acá: va al bloque de arranque y a la memoria.
