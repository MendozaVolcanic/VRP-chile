<!-- CLAUDE_HISTORIA: encabezado agregado en S173 (2026-11-05). -->
> **Qué es este archivo.** Copia íntegra del `CLAUDE.md` del proyecto tal como estaba en `origin/main` el
> 2026-11-05 (commit `80aafc49e`), con todas las marcas «⚠️ rebajada / refutada / obsoleta» y el texto original
> que la regla A113 manda conservar. Desde S173 el `CLAUDE.md` de la raíz es una versión operativa corta que
> resume el estado vigente de cada regla y apunta acá. **Consulta este archivo antes de reabrir un frente
> cerrado o de citar un número.** Bajo la línea `CUERPO ORIGINAL` el texto es el `CLAUDE.md`
> viejo, ya no byte a byte: tres líneas diferían antes de S219, y desde S219 (2026-12-11, PR #1293 y la segunda pasada S219) se quitaron de él las citas y paráfrasis de Nicolás sin cambiar reglas, números ni marcas, así que su sha256 ya no es el del `CLAUDE.md` de `80aafc49e` (sigue en git). Una marca nueva se agrega en el `CLAUDE.md` corto y, si conserva texto
> viejo, acá abajo de la regla que corresponda.
>
> **S208 (2026-12-02).** El `CLAUDE.md` corto se recortó otra vez para bajar lo que se carga en cada turno. Lo que
> salió (marcas, evidencia, cifras, texto anterior) está entero, bloque por bloque, en la sección «S208» al final de
> este archivo; este recorte no tocó el cuerpo de abajo.
<!-- CUERPO ORIGINAL -->
# VRP Chile

Sistema VRP independiente para volcanes chilenos (equivalente MIROVA, propio).
Repo: https://github.com/MendozaVolcanic/VRP-chile

> ⚖️ **SDA en producción (Resolución CPLT N°372).** Este proyecto es un Sistema de Decisiones
> Automatizadas en scope de transparencia algorítmica. Al crear/editar código que participe en la
> detección/clasificación, aplicar la **cabecera FICHA** y el comentario "POR QUÉ" por bloque, y
> mantener [`docs/FICHA_SDA_VRP_CHILE.md`](docs/FICHA_SDA_VRP_CHILE.md) al día. Estándar:
> [`../../GUIA_MAESTRA_TRANSPARENCIA_ALGORITMICA.md`](../../GUIA_MAESTRA_TRANSPARENCIA_ALGORITMICA.md).

## ⚡ Working worktree canónico (LEER PRIMERO en cada sesión nueva)

**Path canónico post-S82-prep**: `C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile/` (raíz del repo).

**Primer comando obligatorio de cualquier sesión Claude**:

> ⚠️ **S157** (`experiments/_s155_audit/frente_1_verif/INFORME.md` F1-12): en `main` el último bloque de arranque
> es el de S150, anterior a K; los de S151 en adelante viven en la rama `loop/activo`
> (`git ls-tree --name-only origin/loop/activo tasks/`). Y el «hoy: AUDIT_S123.md» del bloque quedó viejo: el
> comando mismo da la última. Bloque conservado por historia.

```bash
cd "C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
git fetch origin --prune
git pull --ff-only
ls tasks/BLOQUE_ARRANQUE_S*.md | sort -V | tail -1   # último bloque de arranque (sort -V, no alfabético)
ls docs/AUDIT_S*.md | sort -V | tail -1              # última auditoría integral (hoy: AUDIT_S123.md)
cat docs/MIROVA_DIVERGENCES.md                       # catálogo vivo: qué está abierto y qué NO reabrir
```

**Razón actualización S86 (resuelve C1 auditoría I)**: S82-prep reapuntó la raíz `VRP Chile/` a `main` (commit `81c38e7b`) tras detectar que estaba quedada en branch `s15-dev` stale (S33). La raíz es el worktree principal y se mantiene siempre en main al día. El worktree antiguo `VRP-Chile-s70/` quedó en branch huérfano `work-s78-bloque-arranque-s79` y NO se debe usar como canónico (regla A52: worktrees no-main pueden estar atrasados). Otros worktrees (`VRP-Chile-s80-consolidation/`, `VRP-Chile-s79-f66/`) sirven para trabajo específico de sus branches pero NO son canónicos.

**Bloques de arranque por sesión**: cada cierre de sesión persiste `tasks/BLOQUE_ARRANQUE_S{N+1}.md` con el plan ejecutivo de la siguiente. Leer ese archivo **antes** de empezar trabajo. Última actualización: ver `MEMORY.md` index.

## Misión vinculante (LEER ANTES DE TOCAR PIPELINE)

> ⚠️ **S186 (A113): texto del CLAUDE.md corto reemplazado el 2026-11-15** (documentos al día con la vía en los tres sensores; el estado vigente está en el `CLAUDE.md` de la raíz). Texto anterior, tal cual:
>
> ⚠️ **S177 B2 (A113; PROPUESTA: rige sólo desde el merge del PR B2): VIIRS 750 de producción deja de ser K.** Corre la
> vía «código MIROVA» (`enable_v750_codigo_mirova: true`); K de VIIRS queda de guardia
> (`pipeline/profiles/guardia_k_viirs.yaml`), reversión por `git revert -m 1` del merge de B2 (regla
> `experiments/_s176_v375e_adopcion/REGLA_REVERSION_V375E_BORRADOR.md`). Lo que abajo diga «VIIRS 375 y 750 siguen con
> K» o «VIIRS 375 y 750 = K» vale para VIIRS 750 sólo hasta ese merge. Ver `docs/MISSION.md`, ficha v1.24.
>
> ⚠️ **S172 (A113): MODIS de producción ya no es K.** Desde el merge del PR B (#934) MODIS corre la vía «código
> MIROVA» (`enable_modis_codigo_mirova: true`, `pipeline/mirova_v750_codigo.py`); VIIRS 375 y 750 siguen con K.
> Decisión de Nicolás del 2026-10-31. K de MODIS queda de guardia (`pipeline/profiles/guardia_k_modis.yaml`,
> `scripts/vigilancia_guardia_modis.py`), reversión pre-autorizada por `git revert` del PR B. Lo que describa el
> MODIS de producción como K (D21, D12, cara MODIS de D11) es previo a S172. Ver `docs/MISSION.md`, ficha v1.18.
>
> ⚠️ **S177 B1 (A113; PROPUESTA: rige sólo desde el merge del PR B1): VIIRS 375 de producción deja de ser K.** Corre la
> vía «código MIROVA» (`enable_v375_codigo_mirova: true`); K de VIIRS queda de guardia
> (`pipeline/profiles/guardia_k_viirs.yaml`), reversión por `git revert -m 1` del merge de B1 (regla
> `experiments/_s176_v375e_adopcion/REGLA_REVERSION_V375E_BORRADOR.md`). Lo que abajo diga «VIIRS 375 y 750 = K» o que
> el tablero publica `f5_core_vrp_mw` en VIIRS 375 vale para VIIRS 375 sólo hasta ese merge. Ver `docs/MISSION.md`,
> ficha v1.23.

> ⚠️ **S175 (A113; hallazgo 154 de `docs/AUDIT_S175.md`, PR #955): lo de «re-escribe las 8 fechas» y «hasta unos 8 días antes» de la marca S172 que sigue no se cumple**; la primera observación con la vía quedó 18,95 horas antes del encendido (detalle en la ficha v1.19, `docs/FICHA_SDA_VRP_CHILE.md`, y en la marca S175 de `docs/MISSION.md`). Texto conservado.
>
> ⚠️ **S172 (A113): MODIS de producción ya no es K.** Desde la primera corrida del NRT con la vía, después del merge del PR B
> (#934, rama `claude/s173-modd-flip`), MODIS corre la vía «código MIROVA»; como cada corrida re-escribe las 8 fechas
> de su ventana, también las pasadas observadas hasta unos 8 días antes quedan con la vía (regla
> `experiments/_s171_modd_adopcion/REGLA_REVERSION_MODD_BORRADOR.md` §4.1). Flag `enable_modis_codigo_mirova: true`, código
> `pipeline/mirova_v750_codigo.py`; VIIRS 375 y VIIRS 750 siguen con K. Decisión de Nicolás del 2026-10-31 (adelantar MODIS); K de MODIS queda de guardia
> (`pipeline/profiles/guardia_k_modis.yaml`, vigilancia `scripts/vigilancia_guardia_modis.py`) con reversión
> pre-autorizada por `git revert` del PR B. Todo lo de este archivo que describa el MODIS de producción como K (la marca
> S153 del punto NTI / dNTI, D21, D12, la cara MODIS de D11) es previo a S172 en MODIS. Detalle: marca S172 al inicio de
> `docs/MISSION.md` y ficha `docs/FICHA_SDA_VRP_CHILE.md` v1.18.

**Objetivo: clon literal MIROVA NRT.** Antes de implementar cualquier feature,
fix, threshold, exclusion, path o transformación en `pipeline/`, leer
[docs/MISSION.md](docs/MISSION.md) y aplicar las 3 preguntas. Si las 3 dan NO,
NO IMPLEMENTAR — anotar en `tasks/backlog_*.md` con la razón.

Lecciones acumuladas: cada parche que agregamos en sesiones pasadas
(`MAX_SIGMA_COMPONENT_K=7K`, vent-path, `exclude_zones`, Reglas D, cloud mask,
pisos VRP) era remediación de un drift previo, no causa raíz. Acumulados,
anulaban la diferenciación summit/scene de MIROVA. **Volver a meter ese tipo
de parche NO está autorizado** — primero pasar por las 3 preguntas en MISSION.md.

## Documentación bibliográfica (source of truth — leer ANTES de buscar online)

**PDFs papers + síntesis viven en `VRP Chile/documentacion/`** (NO en el Vault).

### `documentacion/BIBLIOGRAPHY_SYNTHESIS.md` — SOURCE OF TRUTH bibliográfico

429 líneas con síntesis algoritmo + umbrales + tablas canónicas + sistemas
competidores. Creado S13 (2026-04-18). Cobertura **30/60 PDFs (54%)**.
**Antes de investigar cualquier paper MIROVA, leer este doc primero.**
Contiene:
- Algoritmo Coppola 2016a SP426.5 completo (ETI cuadrático + Tests 1/2/3 + second-pass)
- ⚠️ **S158 R2** (docs/AUDIT_S158_R2.md, marca A113; evidencia en `experiments/_s158_audit_r2/a113/INFORME.md`
  n 4): la fila de VIIRS 750 de esa tabla (§6, «n=12 nocturno, n=8 diurno», Di Bella 2024) **no es MIROVA**. El
  código operacional de VIIRS 750 usa 5 σ en la caja de cumbre y 10 σ fuera de noche, y 15 σ de día
  (`MIROVA_VIIRS750_hotspot_detection.m` l. 177 a 199; la caja de cumbre es `BOX == 2`, 7 × 7 celdas en la matriz de
  ejemplo). Di Bella es INGV Catania (A9). Para VIIRS 375 no hay código: la fila no está refutada por código, sólo es
  ajena a MIROVA por A9. El archivo está fuera de git y sin marca propia. Texto original:
- Tabla canónica umbrales por sensor (MODIS / VIIRS750 / VIIRS375)
- Sistemas competidores (HotLINK USGS AVO +22% recall, MOUNTS, NHI, V-STAR, etc.)
- MIROVA OSF v2.5 stats (615k filas globales, 5211 Villarrica refs)
- Coppola 2025 book chapter resumen

### `documentacion/` archivos clave (paper completo / texto extraído)
- `sp426.5.pdf` + `sp426_5.txt` — Coppola 2016a SP426.5 (algoritmo MIROVA core)
- `THESIS_MASSIMETTI.pdf` + `_mm_ch[2,4,5]_*.txt` — tesis con detalle VIIRS adaptation
- `coppola2024_chapter.txt` — Coppola 2025 book chapter "Thermal Monitoring"
- `feart-12-1345104.pdf` — HotLINK (Saunders-Shultz 2024)
- `Advancing_Volcanic_Activity_Monitoring_A_Near-Real.pdf` — Di Bella 2024 RSDF
- `campus2024_extracted.txt` — Campus 2024 Vulcano VIIRS 375m
- `coppola2021thermal.txt` — Coppola 2021 thermal monitoring

### Workflow obligatorio ANTES de investigar papers (lección S36 fallo)

1. `find "VRP Chile/documentacion/" -iname "*<topic>*"` — verificar PDF disponible local
2. Leer `BIBLIOGRAPHY_SYNTHESIS.md` sección correspondiente
3. Si paper NO está sintetizado → leer PDF directo o `.txt` extraído antes de
   buscar online
4. **NUNCA** dar por sentado que un paper no está disponible sin haber buscado
   en `documentacion/` primero
5. S36 fallo: yo busqué Coppola 2016a SP426.5 online cuando el PDF estaba
   en `documentacion/sp426.5.pdf` desde abril. **Costo: 1h investigación
   innecesaria + falsa conclusión "no podemos implementar sin paper"**.

## Integración con el vault Obsidian (secundario — notas resumidas)

Las **notas resumidas** de papers viven en `C:\Users\nmend\OneDrive\Escritorio\claude\Vault\`.
Los PDFs completos están en `documentacion/` (ver arriba). El Vault es útil
para cross-linking con conceptos volcanológicos pero NO contiene los PDFs.

- **Procesar papers nuevos**: ver `..\..\Vault\CLAUDE.md` sección "Workflow de
  procesamiento de papers". Útil para crear notes resumidas en Vault, NO para
  consultar contenido completo.
- **Índice de proyectos** (cross-project linking): `..\..\Vault\00_Meta\proyectos.md`.
- **Convenciones del vault** (kebab-case, frontmatter `ai_generated`/`confidence`/
  `explored`, links `[[]]`, tags jerárquicos): ver `..\..\Vault\CLAUDE.md`.

## Reglas científicas (no negociables)

> ⚠️ **S186 (A113): texto del CLAUDE.md corto reemplazado el 2026-11-15** (documentos al día con la vía en los tres sensores; el estado vigente está en el `CLAUDE.md` de la raíz). Texto anterior, tal cual:
>
> - **Código operacional de MIROVA VIIRS 750** (OSF zm62w, 2026-07-24, D34,
>   `docs/S158_CODIGO_MIROVA_VS_VRP_CHILE.md`): difiere de producción en 10 de 13 puntos (K1 -0,7, dNTI mínimo
>   0,02 fuera de la cumbre, media 3 × 3 con el central, fondo interpolado bajo halo).
>
> - **Detector de producción**: MODIS = vía «código MIROVA» (S172). VIIRS 375 y 750 = **K** (S153, #850,
>   `34cea39e`): sin Test 1 integrado (`enable_test1_path: false`, D30), conectiva `max` en Tests 2 y 3 (piso C1
>   **y** `μ+C2·σ`), banda 22 primaria en MODIS (D21; la guardia K y también la vía). Regla
>   `experiments/_s151_prereg_fk_11/REGLA_ADOPCION.md` (#848), evidencia `experiments/_s153_fk_v2/README.md`. El
>   histórico de los 11 Tier A desde 2025-02-15 está reprocesado con K (#883). `experimental` sigue con el detector
>   anterior (A117). Tag `pre-s153-adopcion-k`; el `git revert` ya no es limpio (S157).
>
> - **Kernel dNTI**: `np.mean` de 8 vecinos (D1, S17); en VIIRS 750 MIROVA usa 3 × 3 con el central (S158 R2).
- **VRP MIR (Wooster)** por sensor, coeficientes **empíricamente validados S14
  contra MIROVA v2.5 OSF (error ≤0.17% sobre 48,360 filas)**:
  - MODIS 1 km (B21/22): `k = 18.9 × A_pix(1e6)` = **18,900,000** (`WOOSTER_COEFF=18.9`)
  - VIIRS M-band 750m (M13): `k = 1.97×10⁷ × A_pix(km²)` = **11,081,250** (`WOOSTER_COEFF=19.7`)
  - VIIRS I-band 375m (I4): `k = 18.0 × A_pix(140625)` = **2,531,250** (`WOOSTER_COEFF=18.0`)
  - MIROVA usa **A_pix nadir fijo** (sin corrección zenithal) para los 3 sensores.
  - NO usar Di Bella 2024 k=2.48×10⁷ para VIIRS 375m — no reproduce OSF (empírico).
- **VRP TIR (I05)**: Stefan-Boltzmann puro (`σ = 5.67×10⁻⁸`). **Drift D3 RESUELTO S17**: Aveni 2024
  RSE (TIRVolcH, mismo grupo MIROVA) usa Stefan-Boltzmann igual que Coppola 2024 y nuestro código.
  La Eq.9 con k_TIR=60.17 de Aveni 2025 GRL es investigación no adoptada operacionalmente. Referencia
  correcta ahora: Coppola 2024 cap Springer Eq.16 + Aveni 2024 RSE Eq.5. Ver `docs/DRIFTS_S17.md`.
  ⚠️ **Rebajada S146 (AUDIT_S146 C-06)**: la Ec. 5 de Aveni 2024 sí es Stefan-Boltzmann con
  emisividad 1 y está bien citada, pero la **Ec. 16 del capítulo Springer es la potencia del
  modelo de dos componentes** (`A_hot σ ε (T_hot⁴ − T_bk⁴)`, exige suponer T_hot), la misma que
  el catálogo dice que el NRT no usa. Y **ningún paper dice cuál está «adoptado
  operacionalmente»**: el «no adoptada» de la Ec. 9 es SOSPECHA, no cita. El cierre de D3 se
  apoya en esa Ec. 16. Texto original conservado por historia.
- ⚠️ **S158: MIROVA publicó su código operacional de VIIRS 750** (OSF zm62w, 2026-07-24, MIT; `docs/S158_CODIGO_MIROVA_VS_VRP_CHILE.md`, D34): difiere
  de producción en 10 de 13 puntos, entre ellos K1 (-0,7), el mínimo de dNTI fuera de la cumbre (0,02), la media de 3 × 3
  con el central y el fondo del VRP (interpolación bajo un halo dilatado, sin recorte). Lo de abajo describe nuestro
  detector, no el de MIROVA.
- **NTI / dNTI contextual**: ⚠️ **S172 (A113): en MODIS, lo que sigue ya no corre en producción**: MODIS pasó a la vía
  «código MIROVA» (marca S172 al inicio de «Misión vinculante»); la banda 22 primaria, la conectiva `max` y los Tests de
  la marca S153 describen ahora VIIRS 375, VIIRS 750 y la guardia K de MODIS. ⚠️ **S153, el detector de producción cambió (adopción de K, marca A113)**:
  desde el merge del PR de adopción, `mirova_equivalent` corre **sin el Test 1 integrado en el ROI**
  (`enable_test1_path: false`, D30), con la **conectiva `max`** en los Tests 2 y 3
  (`enable_tests_23_prose_branch: true`: hacen falta el piso C1 **y** `μ+C2·σ`, no el `min` de abajo)
  y con la **banda 22 primaria en MODIS** (`enable_modis_b22_primary: true`, D21). Regla aprobada
  antes del resultado en `experiments/_s151_prereg_fk_11/REGLA_ADOPCION.md` (#848); evidencia en
  `experiments/_s153_fk_v2/README.md` (con la lectura A, CUMPLE en V1 y V2: negativos limpios de
  VIIRS 375 publicados de 88,2 y 85,4 % a 2,5 y 3,7 %, 0 protegidas perdidas que decidan). El
  laboratorio `experimental` sigue con el detector anterior y es la sombra. Reversión: (⚠️ **S157**:
  el PR es **#850**, squash `34cea39e`, 2026-10-18 09:57:30 UTC; ⚠️ **S158 R2** (docs/AUDIT_S158_R2.md R2-12,
  marca A113): la frontera del 2026-09-18 ya no separa detectores; después se reprocesó el histórico y 0 de 71.968
  records fechados de `data/mirova_equivalent/` tienen `processed_utc` anterior al merge (los 2.843 de los 34 volcanes
  fuera del cron no traen sello), así que todo el corpus fechado es K y una ventana «antes de K» por fecha de
  observación no mide el detector anterior; texto original: los datos cambian de detector en la
  observación del 2026-09-18, no en el merge, porque los 30 días previos se reescribieron con K; y el
  `git revert` ya no es limpio: sobre `main` del 2026-10-20 choca en tres archivos y no toca esos
  datos, ver la marca S157 del inicio de `docs/MISSION.md` y `experiments/_s157_propagar_k/revert_hoy.out`)
  `git revert` del PR (tag `pre-s153-adopcion-k`); ficha `docs/FICHA_SDA_VRP_CHILE.md` v1.9. El texto que sigue,
  incluida la «rama OR completa `min(C1, μ+C2·σ)`» y la banda 21 primaria, describe el estado
  previo a S153 y se conserva por historia. Texto anterior: el gate de detección usa los umbrales **N·σ de Coppola 2016a Tabla 1
  por dual-ROI** (NO 3σ uniforme — eso era el drift D2 histórico, ya resuelto). (⚠️ **S160, propagación de
  S158** (pendientes F2-H7 y U8 de `experiments/_s158_audit_r2/m1/INFORME.md`; hallazgos 286 y 293 de
  `experiments/_s160_audit/v4/INFORME.md` §3): el «C1 = 0.003 summit / 0.010 scene» y el «kernel 8-vec
  aritmético» de abajo son fieles al paper, no a lo que corre MIROVA. En su código de VIIRS 750 el mínimo de dNTI
  fuera de la cumbre es 0,02 y la media local es de 3 × 3 con el píxel central (D34;
  `docs/S158_CODIGO_MIROVA_VS_VRP_CHILE.md` §3); para MODIS no hay código, y la Tabla 1 renderizada da 0,01 en
  ROI2 (marca S158 R2 de D9 en `docs/MIROVA_DIVERGENCES.md`). Texto original:) Verificado por
  auditoría de fidelidad file:line S114: el profile `mirova_equivalent.yaml` tiene
  `enable_dual_roi_bt: true` (**N·σ = 5 summit / 10 scene** noche, 15 día) + `enable_dnti_dual_roi:
  true` (**C1 = 0.003 summit / 0.010 scene**, 0.02 día), Tests 2∧3 con la rama OR completa
  `min(C1, μ+C2·σ)`, σ **global per-imagen** (no del anillo), second-run (excluye activos, recomputa
  μ/σ), ETI por regresión cuadrática, kernel 8-vec aritmético. **La detección MODIS es FIEL a
  Coppola 2016a** (S114). ⚠️ **Rebajada también en S146, dos caminos más** (AUDIT_S146 V-08 y
  V-06): (a) el **test de temperatura de brillo con N·σ = 5 / 10 no está en la Tabla 1**, donde
  C2 multiplica la desviación del dNTI y del dETI; el paper no tiene ningún test de temperatura
  de brillo, así que es un préstamo de esos números a otra variable, y es justo la clase de path
  que A69 marca como vulnerable al gradiente topográfico (cuánto decide hoy: **nada**, el camino
  está apagado desde S40, `ENABLE_BT_PATH_HOT = False` leído de `pipeline.profile`, comprobado
  por la Fase 1 de S146 y por su verificador; la divergencia es de atribución, no de
  comportamiento, ver D31).
  (b) (⚠️ **S153: apagado en producción**, ver la marca al inicio de este punto) el **Test 1 integrado en el ROI es un detector propio**: en `sp426.5.pdf` p. 6 el Test 1 es
  por píxel contra K1, sin suma sobre el ROI, y la cita «Coppola 2015, Bull. Volcanol. 77:55»
  corresponde a Heap et al., mecánica de rocas en andesita (DOI 10.1007/s00445-015-0938-7;
  Crossref y OpenAlex dan 0 artículos de Coppola en esa revista en 2015, con control de
  consulta). ⚠️ **FALSO desde S137, verificado contra el PDF**: la auditoría S114
  nunca miró los pasos previos a los Tests. Hoy hay dos divergencias literales abiertas con cita
  verbatim: **D21** (usamos la banda 21 como primaria; el paper usa la 22 y la 21 sólo donde la 22
  satura, p. 3) y **D22** (el primer paso exige `bt > t_bg + 3 K`; la fórmula de los Tests 2 y 3 no
  tiene condición de temperatura, p. 7). Medidas en `experiments/_s137/`: con banda 22 el sigma del
  dNTI cae 3,5 a 4,7× y el primer paso queda vacío; la compuerta elimina el cráter de Villarrica en
  la figura A6 del propio paper. La frase que sigue se conserva por historia. ⚠️ **FALSA en sus dos partes, verificado S138 (AUDIT_S138 C1)**: el GAP #A está **REABIERTO desde S128** en `docs/MIROVA_DIVERGENCES.md` con guard `tests/test_guard_gap_a_pool_musigma_s128.py`; el paper (p. 6) descarta los píxeles del Test 1 como no aptos para los pasos siguientes y el código no los retira (`ENABLE_TEST1_K1_RETIRE_FROM_HOT_MASK = False`). Efecto nulo hoy por falta de sustrato; la frase apagaba el frente para una fase efusiva. Texto original: **NO quedan gaps de fidelidad literal pendientes**: el antiguo GAP #A
  (§298-300, retiro de píxeles Test 1 K1 del pool μ/σ) fue **RESUELTO S115 = MISLABEL** — no era un
  gap real (ver `docs/MIROVA_DIVERGENCES.md:1292` + `docs/AUDIT_S114_PARITY_BY_SENSOR.md:232`). NO
  reabrir como trabajo pendiente (anti-A8/A50). NTI absoluto floor 0.005 legacy.
- ⚠️ **S158 R2** (docs/AUDIT_S158_R2.md, marca A113; `experiments/_s158_audit_r2/a113/INFORME.md` n 7): la media
  aritmética se sostiene, el conteo no en VIIRS 750. El código de MIROVA promedia la ventana de **3 × 3 con el píxel
  central incluido** (`colfilt(..., [3 3], 'sliding', mean omitnan)`, `MIROVA_VIIRS750_hotspot_detection.m` l. 281 a
  294 y 362 a 368). Sin NaN eso da 8/9 del contraste contra los 8 vecinos: el σ escala igual, pero los mínimos fijos
  (0,003 / 0,02 / 0,01) quedan 9/8 más exigentes que en nuestro kernel. Para MODIS y VIIRS 375 manda el paper, que
  renderizado dice «eight neighbouring pixels» (Coppola 2016a p. 5). Texto original:
- **Kernel 8-vecinos dNTI contextual**: `np.mean` aritmética (Coppola 2016a + Campus 2024). **Drift D1
  RESUELTO S17** — previamente usábamos `np.median` sin respaldo documental.
- **MIR solo nocturno** (contaminación solar diurna).
- Bandas: MODIS 21/22 (3.929/3.959 μm) + 31 (11 μm TIR),
  VIIRS I04 (3.74 μm) / I05 (11.45 μm), VIIRS M13 (4.05 μm) / M15 (10.76 μm).
- Constantes físicas **exactas** de los papers, nunca aproximar. Citar paper en cualquier cambio metodológico.
- Si dudas de un método con datos geofísicos, **dilo** — nunca adivines.

## Reglas geométricas S14 (MIROVA-equivalent)

> ⚠️ **S186 (A113): texto del CLAUDE.md corto reemplazado el 2026-11-15** (documentos al día con la vía en los tres sensores; el estado vigente está en el `CLAUDE.md` de la raíz). Texto anterior, tal cual:
>
> - Campo unificado `final_hotspot_lat/lon/dist_km` (fallback eruption→vent). Dashboard y auditorías usan sólo
>   este campo.
- **`radius_km = 25 km` en los 11 Tier A** — replica grilla MIROVA UTM 51×51 km
  (radio inscrito 25.5 km). Los 34 volcanes restantes quedan en 5 km (`volcanoes.yaml`:
  `{25: 11, 5: 34}`, verificado S131; el texto anterior decía «uniforme» y era falso).
- **`inner_radius_km` por volcán** (valores oficiales MIROVA de los KML):
  | Volcán | inner | Volcán | inner |
  |---|---|---|---|
  | Lastarria | 3 | Lascar, Isluga, NdC, Llaima, Villarrica, Chaiten | 5 |
  | Planchón-Peteroa | 3 | Tupungatito | 7 |
  | Copahue | 4 | PuyehueCordonCaulle | **20** |
- **Esquema dual "detectar amplio + clasificar visual"**: detecciones dentro
  de `inner_radius_km` → `distance_class="summit"` (rojo, anomalía real).
  Fuera → `"far"` (gris, posible lejana). **No se filtran**, se clasifican.
- **Campo unificado `final_hotspot_lat/lon/dist_km`** con fallback
  eruption→vent. El dashboard y las auditorías usan **solo** este campo, no
  `hotspot_*` o `vent_hotspot_*` por separado.

## Reglas operacionales S14 (aprendizajes)

> ⚠️ **S186 (A113): texto del CLAUDE.md corto reemplazado el 2026-11-15** (documentos al día con la vía en los tres sensores; el estado vigente está en el `CLAUDE.md` de la raíz). Texto anterior, tal cual:
>
> A114) se escribieron con ese camino encendido; desde #850 no corre (D30) y desde #883 todo el histórico es K.
>
> - **A10.** Rebajada en su premisa (S147, D32): `pc.vrp_mw` NO es «lo que MIROVA reporta» (MIROVA suma todos los píxeles alertados). Sigue en pie: `record.vrp_mw` no es el campo correcto; el dashboard publica `f5_core_vrp_mw` en VIIRS 375 (S132) y `pc.vrp_mw` en MODIS y VIIRS 750 (cita vigilada por el guard G8). (historia: A10)

> ⚠️ **S160 (A113; hallazgo 281, `experiments/_s160_audit/v4/INFORME.md` §3)**: el «en los datos desde la
> observación del 2026-09-18» de la marca que sigue ya no rige. #883 (`8471add46`, 2026-10-21) reprocesó con K el
> histórico de los 11 Tier A desde el 2025-02-15; detalle en la marca S160 del inicio de `docs/MISSION.md`.
>
> ⚠️ **S157, propagación de K** (A113): las reglas A-número que explican un resultado por el Test 1 integrado en el
> ROI (entre otras A12, A19, A66, A67, A69, A100 y A114) se escribieron con ese camino encendido. Desde #850
> (2026-10-18; en los datos desde la observación del 2026-09-18) no corre en la réplica (D30): la lección de
> método de cada regla se conserva, el mecanismo descrito ya no actúa en producción. A69, A82, A100 y A117 llevan
> además su marca propia.
- **A1. Calibración empírica > derivación teórica**: cuando haya data pública
  del mismo grupo (OSF, Zenodo), calcular coeficientes empíricos antes de
  confiar en un número de paper. Resolvió en 1 min discrepancia Di Bella vs
  Laiolo que ocupó un mes de discusión teórica.
- **A2. Diagnósticos paralelos antes de reprocesos caros**: agotar análisis
  sobre data ya en disco antes de descargar más. Paso 0+1a+diagnósticos
  A/B/D resolvieron 80% de dudas sin fetch. Solo entonces tiene sentido
  reprocesar.
- **A3. Campos "distance" en schema deben documentar desde qué punto miden**:
  `hotspot_dist_km` se medía desde `volcano_lat/lon` (centro) no desde el
  vent. Ahora `final_hotspot_dist_km` unifica y documenta.
- ⚠️ **S158 R2** (docs/AUDIT_S158_R2.md, marca A113; `experiments/_s158_audit_r2/a113/INFORME.md` n 3): «no hay
  máscaras geométricas ni radios adaptativos» cae en su forma absoluta para VIIRS 750. El código de MIROVA admite
  píxeles excluidos (NaN en `BOX`, que no pueden alertar ni entrar a la estadística de la detección) y su comentario dice que las ROI se
  desplazan, cambian de forma y tamaño por volcán, y pueden adaptarse para excluir volcanes vecinos u otras fuentes
  térmicas persistentes (`MIROVA_VIIRS750_hotspot_detection.m` l. 25 a 29, 120 a 128, 140). Si MIROVA excluye algo en
  los volcanes chilenos es SIN DATO (la matriz de ejemplo no trae NaN). Lo que sigue en pie: un solo juego de umbrales
  por sensor; la variación por volcán es geometría. Texto original:
- **A4. MIROVA es arquitecturalmente más simple que lo que creíamos**:
  no hay máscaras geométricas ni radios adaptativos. Es grilla UTM 51×51 +
  NTI/ETI/contextual (Coppola 2016a) + clasificación visual post-detección.
  La complejidad está en los umbrales, no en la geometría.
- **A6. Trazar callers cuando concluyas comportamiento (S21)**: leer firma+cuerpo
  de un callee NO basta. El caller puede transformar args. S21 leí
  `process_viirs.py:518` (vent_dist=haversine(vent_lat,...)) y concluí "vent-path
  usa vent_lat nominal" — falso: el caller ya pasaba un ancla resuelta. ~30 min
  perdidos en hipótesis ya implementada S15.
  - ⚠️ **El ejemplo drifteó — verificado S127.** La regla citaba
    `run_pipeline.py:220` pasando `eff_vent_lat` desde `get_effective_vent()`.
    Hoy son las líneas **252/296/345** (252/295/342 hasta S165, cuando V165-03 agregó el aviso `al_sin_dato` a la llamada MODIS y V375-E dos líneas a la de VIIRS 375; 234/277/324 hasta S161, que agregó la cabecera FICHA) y la función es **`get_detection_anchor()`**;
    `get_effective_vent` quedó como alias sin llamador en producción (ver D17 y
    `docs/AUDIT_S127.md` §Hallazgo 7). **La lección vale entera**; el ejemplo no,
    como ya les pasó a A7, A13 y A17. Es la propia A6 aplicada a A6.
- **A7. ⚠️ El ejemplo quedó OBSOLETO — verificado S125.** Los tres campos que la regla
  dice persistidos (`std_bg_i04`, `threshold_mir`, `nti_std`) **no existen** en ninguno de
  los 2.547 records VIIRS de Villarrica; hoy se llaman `diag_sigma_bg_k`,
  `diag_eff_threshold_k`, `diag_nti_std`. La lección de método sigue valiendo; el ejemplo
  ya no se verifica tal como está escrito. Texto original:
  **A7. Schema gaps: "no calculado" ≠ "calculado pero no persistido" (S21)**:
  cuando un campo aparece None en JSONs, ANTES de proponer "agregar cómputo"
  verificar si la variable local YA se calcula y solo falta el key en el return
  dict. H_S21_11: process_viirs.py calculaba `std_bg_i04`, `threshold_mir`,
  `nti_std` — solo no los retornaba. Fix de 6 líneas, no 60.
- **A5. Los valores MIROVA oficiales (KML, OSF) son datos no opiniones**:
  usarlos tal cual es más defendible que inventar umbrales. Solo divergir
  con experimentos propios y en el perfil `experimental`, no en
  `mirova_equivalent`.
- **A8. Verificar data fresca antes de asumir problema (S25)**: cuando un
  handoff o CLAUDE.md afirme "X tiene problema Y" (ej: "Villarrica recall
  0%"), reprocesar primero un día con código actual sobre profile destino
  antes de proponer fix. Costo verificación = 5-15 min. Costo de saltarla:
  S25 implementó Test 1 Coppola 2015 (~4h) que resultó redundante porque
  data stale en `data/mirova_equivalent/Villarrica.json` reportaba 4%
  recall mientras código S25 daba 94% real.
- **A9. Verificar afiliación de paper antes de citarlo como autoridad MIROVA
  (S26)**: por ~10 sesiones citamos Di Bella 2024 §3.3 (12σ VIIRS noche)
  como "thresholds MIROVA". Di Bella es del grupo INGV Catania (sistema
  RSDF), NO MIROVA. Auditoría S26 detectó 13 papers más confundibles
  (Catania + CNR Potenza). Regla canonical:
  - **MIROVA = Torino + Firenze + Sapienza Roma**: Coppola, Laiolo,
    Massimetti, Campus, Aveni, Cigolini.
  - **NO MIROVA aunque sea italiano**: INGV Catania (Del Negro, Corradino,
    Di Bella, Torrisi, Cariello, Amato, Malaguti) → sistemas RSDF/V-STAR/
    FastVRP/CNN. CNR-IMAA Potenza (Marchese, Pergola, Genzano, Filizzola)
    → sistema NHI.
  - Lista completa en `~memory/reference_papers_mirova_canonical.md`.

## Reglas operacionales S60-S62 (aprendizajes adicionales)
- **A10. ⚠️ REBAJADA S147 en su premisa, por verificador con contexto limpio**
  (`docs/audit_s147/VERIFICADOR_F_05.md`). La regla dice que `pc.vrp_mw` es «lo que MIROVA
  reporta», y esa premisa **no la sostiene ni el paper ni el dato**. El paper: Campus et al. 2024
  (Bull Volcanol 86:25, p. impresa 3, Ec. 1), Campus et al. 2022 (Sensors 22:1713, p. impresa 7,
  §3.2 y §3.3) y Coppola et al. 2026 (Scientific Data, p. idx 4 y 5) dicen los tres, verificados
  **renderizando la página a imagen**, que MIROVA suma el VRP de **todos los píxeles alertados** de
  la pasada, y el §3.2 de Campus 2022 lo pone explícitamente como el paso (iv) de la cadena **de
  tiempo casi real**, que es la que clonamos. El dato: sobre 1.512 pares publicados, `pc.vrp_mw` es
  el **peor** de los cuatro candidatos contra MIROVA en VIIRS 375 (mediana 0,600, contra 0,706 del
  núcleo que el tablero publica y 0,783 de la suma). **Lo que NO cambia**: `record.vrp_mw` sigue sin
  ser el campo correcto (trae el tope D9 y la suma de escena), y el matiz S132 sobre `f5_core_vrp_mw`
  sigue en pie. Lo que cae es la justificación de por qué. Ver **D32**. Texto original por historia:
  **A10. Audit vs MIROVA usar `pc.vrp_mw` (NO `record.vrp_mw`)**: `record.vrp_mw` es sum
  scene-wide de todos hot_pixels; `pc.vrp_mw` (primary_cluster.vrp_mw) es solo cluster summit
  = lo que MIROVA reporta. Dashboard (`mirovaEqVrp`/`isValidDetection` en frontend/index.html,
  l. 1595 (era 1594 hasta la marca de adopción del detector K de S153, 1578 hasta el selector de noche o rango de S153, 1493 hasta las alertas diurnas de MIROVA con sol de S151, 1483 hasta la marca de MIROVA sin distancia de V31.1, 1473 hasta S151, que agregó la marca A113 sobre el tope D9, y 1466 hasta S150, que agregó la marca del OCR en la línea de MIROVA); la cita la vigila el guard G8; el `:680` original hoy es una fila de la lista de volcanes) usa pc.vrp_mw. Audits con
  campo equivocado ocultaron problemas: Lastarria 1.04× → real 7.67×, Llaima 1.01× → real
  11.82×, PCC 52.77× → real 6.9×.
  - ⚠️ **Matiz S132, sólo VIIRS375**: para I-band el dashboard NO publica `pc.vrp_mw` sino la
    magnitud del NÚCLEO — el recorte del cúmulo al entorno del píxel más caliente, que es el mismo
    recorte que hace MIROVA al informar el cúmulo del cráter en vez de toda la escena. Medido
    S131 sobre 1.609 pares por pasada: **0,68** contra MIROVA frente a **0,58** de `pc.vrp_mw`,
    y coinciden entre sí sólo en el **5,7 %**. Hasta S131 ese número vivía sólo en JavaScript y
    no existía en ningún JSON. Desde S132 lo calcula y persiste el pipeline en
    **`f5_core_vrp_mw`** (`pipeline/f5_core.py`; el port está probado contra el JS sobre 4.000
    records reales). **Un audit de VIIRS375 que quiera medir lo que el operador ve debe usar
    `f5_core_vrp_mw`**, con fallback a `pc.vrp_mw` cuando el campo no está (asimetría A46: sin
    cúmulo validado o sin píxeles dentro del inner no se recomputa — 6.909 de 24.368 I-band).
    MODIS y VIIRS750 siguen publicando `pc.vrp_mw`.
- **A11. Universo MIROVA = CONS + OCR**: `registro_vrp_ocr.csv` (Mirova-v1) tiene 457
  ALERTA_TERMICA_OCR adicionales (~2-3× más data que solo consolidado). OCR es COMPLEMENTO
  (no validación) — MIROVA publica en `latest.php` (CONS) y otros datos solo en imágenes
  por vol (OCR extrae). `FALSO_POSITIVO_OCR` es etiqueta del scraper Nicolás (no MIROVA),
  significa que el OCR no pudo confirmar visualmente.
- **A12. Patrón térmico Tier A — qué necesita kernel-bg**: vols con ΔT mediano (t_max - t_bg)
  <12K en régimen Muy Bajo + ring background frío sufren ΔL inflado en Test 1 integrated-ROI
  → magnitud 8-15× MIROVA. Vols con ΔT >20K (Lascar 21.6K, Isluga ~20K) calibrados
  naturalmente sin fix. ⚠️ **El ejemplo es FALSO — medido S128, marcado S131.** Los ΔT
  reales son Láscar **16,9 K** e Isluga **8,3 K** (`scripts/libro_de_cuentas.py`, ids
  `A12_dT_lascar` / `A12_dT_isluga`). Isluga cae debajo del propio corte de 12 K, o sea
  pertenece a la clase que la regla dice que necesita kernel-bg. La lección de método
  (el patrón térmico decide, validar por A/B — A19) sigue; los dos números no. ⚠️ **S158 R2** (docs/AUDIT_S158_R2.md,
  marca A113; `experiments/_s158_audit_r2/a113/INFORME.md` n 5): la cita «Coppola 2024 L1129» no respalda el kernel.
  Renderizada (libro `978-3-031-86841-2.pdf`, p. impresa 337), la frase es condicional y habla del **modelo de dos
  componentes** («If T_bk is retrieved from the pixels adjacent to the hot one, Eq. 14 can be solved...»), no del fondo
  del VRP. Y en VIIRS 750 el código de MIROVA aparta justo esos vecinos (dilatación de 3, 5 o 7 celdas) e interpola el
  fondo desde más afuera (`MIROVA_VIIRS750_VRP.m` l. 63 a 81). Para MODIS el respaldo posible es otro: Coppola 2016a
  p. 8 («arithmetic mean of all the pixels surrounding the active one»). El resultado empírico de S61 no cambia. Texto
  original: Fix kernel-bg (Coppola 2024 L1129) reduce 70-90% del gap en Muy
  Bajo (validado Villarrica/PP S61).
- **A13. ⚠️ FALSA — corregida S124.** Villarrica NO tiene distancia fija 0.84:
  sobre n=3338, el valor es **0.0 en 3284 casos** (98 %) y 0.84 solo 15 veces. El
  mecanismo propuesto (coord GVP nominal) además quedó superado por **D15**: el
  campo está **cuantizado a la celda de grilla** de MIROVA, así que «0.0» significa
  «en la misma celda que su referencia», no «a 0 km del cráter». Texto original:
  **`Distancia_km` MIROVA Villarrica fija 0.84 km = idiosincrasia**: MIROVA mide dist
  desde coord Smithsonian GVP nominal (no centroide variable). Smithsonian Villarrica
  (-39.42,-71.93) está a 0.85 km del cráter actual (-39.420292,-71.939908). NO afecta
  nuestra magnitud VRP. Otros vols con cráter grande sí muestran dist variable. NO
  interpretar como bug.
- **A14. Nombre vol en CSV — TODAS las variantes**: el scraper Mirova-v1 normaliza algunos
  nombres. `PlanchonPeteroa` (sin guión), `Puyehue-Cordon Caulle` (con guión), `Nevados de
  Chillan` (espacios). S60 perdió 46 ALERTAS PlanchonPeteroa por buscar con
  `Planchon-Peteroa`. Siempre verificar variantes.
- **A15. Workflow timeout vs duración**: reproc Villarrica 90 días tarda ~175 min, timeout
  default 110 min era too tight (PR #68 lo extendió a 300 min). Patrón seguro:
  `timeout >= duración_esperada × 1.3`.
- **A16. Pre-escribir audit scripts mientras corren workflows**: patrón productivo S61-S62.
  Cuando audit script + bloque arranque + hipótesis log entries están pre-escritos, el
  cierre post-workflow toma <15 min en lugar de 1-2h. Workflow de 3h se "amortiza" haciendo
  trabajo paralelo offline.
- **A17. ⚠️ OBSOLETA desde S77 — verificado S125.** El procedimiento manual
  (`cp … latest_consolidado.csv` + commit + push) está **automatizado** por
  `.github/workflows/sync-mirova-csv.yml` (cron 1 h), que cita a esta misma regla como
  el bug que vino a arreglar. ⚠️ **Pero ojo (S125 B1)**: el canal OCR quedó partido en
  dos — `data/mirova_reference/registro_vrp_ocr.csv` está **congelado en 2026-03-28**
  (235 filas) mientras `.../mirova_v1_snapshot/registro_vrp_ocr.csv` llega al 2026-08-24
  (887 filas). ~~`scripts/build_c2ab_windows.py:55` consume el congelado~~ (⚠️ S131: ya
  no — `build_c2ab_windows.py:64` apunta al snapshot vivo y el comentario de la l. 55
  documenta el fix; el split de archivos sí sigue existiendo). Texto original:
  **CSV consolidado del scraper Nicolás actualizable**: el CSV en
  `data/mirova_reference/mirova_v1_snapshot/` tiene fecha de snapshot. Para audits con data
  fresca: descargar latest desde
  `https://raw.githubusercontent.com/MendozaVolcanic/Mirova-v1/main/monitoreo_satelital/registro_vrp_consolidado.csv`
  y reemplazar el local. Misma URL para `registro_vrp_ocr.csv`.
  - **S73 dehardcode (root del repo)**: `frontend/diario.html` y
    `.github/workflows/pages-deploy.yml` ya NO referencian el archivo fechado.
    Consumen `latest_consolidado.csv` (copia del CSV más reciente en root del
    repo). **Cuando llegue un nuevo consolidado**: `cp <nuevo>_registro_vrp_consolidado.csv
    latest_consolidado.csv`, `git add -f latest_consolidado.csv && git commit && git push`.
    El frontend tiene fallback al snapshot fechado `01_05_2026_*.csv` si `latest`
    no existe (deploys históricos siguen funcionando). Los experimentos
    históricos en `experiments/` mantienen el path fechado adrede (snapshot
    reproducible).
- **A18. Preview offline NO predice cluster selection real** (S62 lección dura):
  para parámetros que afectan `cluster_hotspots(vent_anchored)` o cualquier path
  de selección (inner_radius_km, exclude_zones, vent_radius_km), validar SIEMPRE
  con reproc REAL (workflow GH Actions). Preview offline filtra records ya
  seleccionados con el parámetro viejo, pero el reproc real rerunnea cluster
  selection desde cero — puede elegir cluster DIFERENTE. S62 PCC: preview offline
  predijo inner=7 → ratio 1.86× pero reproc real dio 3.64× (peor que baseline).
- **A19. Patrón térmico no es universal: Tupungatito refuta kernel-bg** (S62):
  Lastarria (ΔT 12K, ring desierto frío) responde a kernel-bg = 6.78× → 1.07×.
  Pero Tupungatito (similar ΔT pero ring **glaciar**) EMPEORA con kernel-bg
  10.37× → 18.46×. Mecanismo opuesto: vecinos directos del hot pixel en glaciar
  son "warm relativo" para escena gigante (no pure ice) → L_bg local sube → ΔL
  no se reduce → magnitud no cura. Decisión per-vol DEBE validar empíricamente
  con A/B, NO extrapolar de patrón ΔT solo.

## Reglas operacionales S70 (aprendizajes A20-A26)
- **A20. R2 con centroide NO aplica a anomalías difusas** (S70-1 T4 PCC):
  el método R2 retroactivo (centroide ponderado top-N pixels TIF) asume cluster
  focal puntiforme. Para vols con anomalía extendida (lacolito PCC ~707 km² [S226: cifra sin sustento, es el área de un círculo de 15 km (π·15² = 706,9 km²); Castro et al. 2016, Nat. Commun. 7:13585, dan ~12 km² de deformación],
  domos extensos, intrusiones) el centroide del campo sin foco no representa
  cluster discreto — drift resultante es artefacto del método (PCC 9.77 km),
  NO error del pipeline. Validar adopción por **magnitud agregada** (ratio
  per-record vs agregado S6X) + **confirmación geométrica** (cluster nuestro
  está EN la zona difusa, ej. PCC 5.6-8.5 km del vent coincide con MIROVA
  @ 7.73 km). Ver D7 en MIROVA_DIVERGENCES.md.
- **A21. Bandas gates R2 son régimen-dependientes** (S70-1 cross-vol):
  banda estricta `[0.5-2.0]` ratio + drift `<2 km` (Lastarria-style) solo
  aplica a **Tier A Alto** (ΔT >20K) con cluster focal puro. **Tier A Muy Bajo**
  (Chaiten/Villarrica/PP, ΔT <12K) requiere banda revisada con drift `<3 km`
  porque la cola térmica del halo difuso del lava lake/domo es físicamente
  real (no error del cluster). **Vols no focales**: R2 no aplica.
  Doc operacional: `docs/R2_GATES_BY_REGIME.md`.
- **A22. PP es bimodal en cluster selection** (S70-2 T1 multi-caso N=7):
  pipeline a veces aísla cráter Peteroa (Modo A ratio ~1×), a veces se va al
  halo regional del complejo multi-cráter Planchón+Peteroa+Azufre (Modo B
  ratio 10×). Mediana N=7 dio 2.08× pero **varianza alta** = single record es
  ruidoso. Para verdict robusto Tier A Muy Bajo: **multi-caso (3-5 ALERTAs)** +
  reportar moda + frecuencia, no single record. Mismo mecanismo que Tupungatito
  43% residual. Pendiente arquitectural S71+.
- **A23.** ⚠️ **S158 R2** (docs/AUDIT_S158_R2.md, marca A113; `experiments/_s158_audit_r2/a113/INFORME.md` n 13): el
  tope de 5 MW con fondo bajo 270 K es nuestro; el código de MIROVA para VIIRS 750 no tiene tope de magnitud ni
  compuerta por temperatura de fondo (`MIROVA_VIIRS750_VRP.m` l. 83 a 91; el único filtro térmico previo es BT de M15
  ≤ 200 K, `MIROVA_VIIRS750_hotspot_detection.m` l. 147 a 154). Para MODIS y VIIRS 375 no hay código (TRASLADADA).
  ⚠️ **S160, sobre los números de la marca S151 que sigue** (hallazgo 282 de `experiments/_s160_audit/f4/INFORME.md`,
  CONFIRMADO EN PARTE en `experiments/_s160_audit/v4/INFORME.md` §3): el 65.705, el 1.565, el 343 y el 110 son del
  corpus del 2026-10-14 (`88e97d84e`), donde V4 los reproduce exactos; hoy no, porque #883 reemplazó el histórico con
  K (A90). En main `d516b9d8c` (74.811 records) hay 9 cúmulos con `pc.vrp_mw` = 5,0, los 9 con
  `primary_cluster.d9_capped`, y 183 sobre 5 MW (`experiments/_s160_audit/v4/v_282_d9_capped_salida.txt`). Bajo K
  el tope casi no actúa, y la cara de co-validación del path D se midió con el detector anterior.
  ⚠️ **S151, sobre el tope de 5 MW** (`docs/audit_s150/meta/VERIFICADOR_DOCUMENTOS.md` P5):
  las dos frases de esta regla que dicen que el tope «funciona» sólo quieren decir que recorta. No está
  medido que lo recortado sea artefacto (`docs/AUDIT_S146.md` C-02: el paper no lo sostiene), y el tope
  se arma con el fondo de la escena bajo 270 K sin que ningún píxel pase por temperatura ni por NTI
  absoluto (`pipeline/process_modis.py:1191`, era 1185 hasta V165-03, 1094 hasta S165, 1056 hasta S164 y 1009 hasta S157). Corpus al 2026-10-14 (65.705 records): 1.565 cúmulos
  topados en 5,0 exacto (277 `summit`), los 1.565 con `primary_cluster.d9_capped`, y **343 cúmulos
  sobre 5 MW** (110 `summit`), así que «0 records sobre 5 MW» vale sólo para la población de S113 (A90).
  Script: `experiments/_s150_meta_audit/verif_docs/contar_topados_d9.py`. Marca de S146 conservada:
  **⚠️ La declaración de obsolescencia cayó en parte, S146 (AUDIT_S146 V-01): D9 vuelve a
  estar abierta SÓLO en la cara de co-validación del path D sobre fondo frío. De las tres
  alternativas que esta regla manda probar, sigue descartado el gate por `t_bg` (anti-MIROVA) y el
  tope de magnitud ya está adoptado y funciona; lo único vivo es la co-validación (Fase 3 del
  plan).** Los denominadores de S113 se reproducen exactos sobre el commit
  de junio (199 `far`, 214 `summit`), pero el numerador no: con cualquier definición en que
  «confirmado» signifique que MIROVA publicó una alerta el máximo es **80 de 214 (37,4 %)**, y el
  rango 201 a 211 sólo aparece contando cualquier fila de la referencia, incluidas las RUTINA («
  MIROVA miró», no «MIROVA vio»). El «0 fuga» es circular, porque el dashboard oculta todo `far` por
  construcción; el tope de 5 MW sí funciona (0 records sobre 5 MW). Y la lectura física tampoco se
  sostiene: el volcán con más records es PCC (59 de 214, 2.236 m) y 3 de cada 4 son VIIRS 750
  (sensor medido sobre la población de hoy, 162 de 216; el 59 de 214 es la población de junio).
  O sea
  que el argumento con que se descartó para siempre la co-validación del path D («mataría 207
  detecciones reales») no tiene respaldo: entre 63 y 88 % de esa población no tiene alerta de MIROVA.
  Lo que sigue se conserva por historia:
  **⚠️ OBSOLETA desde S113 — verificado S125.** D9 quedó **CERRADA en sus dos
  caras** (`docs/MIROVA_DIVERGENCES.md:515`: «No quedan acciones abiertas en D9»). El
  A/B de 3 alternativas que esta regla manda correr sería reabrir trabajo cerrado
  (viola anti-A8). Se conserva el texto por historia:
  **Path D dNTI ctx tiene FPs sistémicos en cirrus alto** (D9 ABIERTO, S70-2 T4):
  cuando `t_bg_k <260K` (cirrus alto frío) el path D dNTI contextual puede
  dispararse falsamente e inflar `pc.vrp_mw` **20-150×** vs ground truth. Trigger
  mecánico: kernel local 8-vecinos sobre cirrus uniforme da `dNTI` artificial
  altísimo aun sin actividad volcánica real. **Co-validación con BT path o
  NTI absoluto requerida** antes de adoptar record path D-only en condiciones
  atmosféricas frías. Fix S71+: papers-first (Coppola 2016a §SP 426.5,
  Campus 2024, Coppola 2024) → si no resuelven, A/B test 3 alternativas
  (gate atm `t_bg ≥260K`, co-validación obligatoria, cap magnitud).
- **A24. TIF MIROVA NO es VRP per-pixel sumable** (D6, S70-0 T3):
  el TIF "Last" descargado público de mirovaweb tiene ~17,911 pixels positivos
  sumando ~1680 MW pero el header MIROVA reporta solo "VRP: 0.2 MW @ 9.7 km".
  El TIF es **producto de visualización del campo de radiancia** — el "VRP
  reportado" viene de **selección de cluster específica**, no suma del TIF.
  **No usar suma de pixels TIF como ground truth de magnitud**. El método R2
  S69 verdadero (centroide ponderado top10 pixels <3km del vent) sí valida
  contra el cluster MIROVA específico cuando es focal.
- **A25. Worktrees Claude no contaminan main pero filesystem local queda desfasado**:
  sesiones Claude con `isolation: worktree` corren en branches aislados
  (`claude/sNN-*`) que mergean directo a `origin/main` sin tocar el filesystem
  local de Nicolás. Resultado: `git log main` local puede mostrar S33 mientras
  `git log origin/main` ya está en S69. **Hacer `git fetch origin --prune` al
  inicio de cada sesión** para detectar trabajo nuevo. NO asumir que `git log
  main` refleja origin/main. Si hay desfase grande: crear worktree limpio
  sobre `origin/main` para la sesión (`git worktree add ../proyecto-sNN
  origin/main`) y dejar el local viejo como red de seguridad.
- **A26. Calidad sobre tokens** (S70-2 cierre):
  **gastar los tokens que sean necesarios para hacer buen trabajo**. NO
  optimizar costo si compromete calidad. Las herramientas se usan cuando
  aportan valor, no se recortan por presupuesto:
  - **Subagentes**: usar libremente para investigaciones independientes,
    paralelización, dispatching-parallel-agents. El costo de un fix mal
    hecho > costo de una sesión cara.
  - **Skills**: invocar todas las que apliquen — `superpowers-brainstorming`,
    `systematic-debugging`, `writing-plans`, `verification-before-completion`,
    `test-driven-development`. Regla meta de CLAUDE.md global ("si dudás,
    invocala igual") se mantiene.
  - **Brainstorming + design docs** antes de adopciones metodológicas:
    paso ineludible. Aunque tome 30 min y muchos tokens, evita refactors
    posteriores que cuestan 10×.
  - **Auditoría integral** cuando se encarga: despachar 5-7 agentes
    en paralelo cubriendo todos los ejes (misión, código, docs, git,
    ground truth) es la forma correcta. No recortar a 2 agentes por
    economía.
  - **Verificación pixel-level + audit independiente** antes de declarar
    "listo": obligatorios en adopciones (regla S33). NO saltarlos.
  - **Persistencia in-vivo**: documentar hallazgos INMEDIATAMENTE en docs
    cuando aparecen, no al cierre. La memoria viva vale los tokens.

  Costos que SÍ vale evitar (no comprometen calidad):
  - Re-leer un archivo que ya leíste en la sesión sin que haya cambiado.
  - Loops de polling con `sleep` cuando se puede usar `run_in_background`
    + notificación automática.
  - Tool output gigantes pegados al contexto (snapshots, listados largos):
    delegar a subagente con pedido de resumen, o escribir a JSON.
  - Decisiones obvias preguntadas innecesariamente al usuario.

- **A35. Notas Vault `ai_generated: true` necesitan verificación verbatim para
  valores numéricos críticos** (S73 F2.8): cuando un threshold, fórmula o
  constante entra a un test/PR/código, cotejar contra el PDF original del paper
  antes de citarlo como autoridad. La nota Vault `wooster2003fire.md` decía
  "Saturación MODIS B21 ~57.6 W/m²/sr/µm como criterio operacional" — pero el
  PDF Wooster muestra que ese 57.6 W es **valor de ejemplo de Figure 4** (un
  caso que YA satura MODIS, BT=473 K), no el threshold mismo (que es BT≈450 K
  per Wooster, actualizado a 500 K por Coppola 2025 Cap.11). El costo de la
  confusión sería 50 K de drift en el umbral del fix.

  **Jerarquía de autoridad cuando hay conflicto**:
  1. UserGuide oficial del sensor (Toller & Isaacman 2025 MODIS L1B C7, VIIRS
     L1B UserGuide Aug 2021) — autoritativo absoluto para sentinels / LUT max.
  2. Paper canon-MIROVA reciente (Coppola 2025 Cap.11 Springer) — autoritativo
     para thresholds operacionales actualizados (vs valores nominales históricos).
  3. Paper algorithm-MIROVA histórico (Coppola 2016, Wooster 2003) — referencia
     fundacional para mecanismos y rangos.
  4. Notas Vault `ai_generated` — síntesis útil para ideas, NO para valores
     numéricos sin verificación cruzada.

- **A36. ⚠️ OBSOLETA desde S102/S103 — verificado S124.** El pipeline YA NO
  aplica sec³: `ENABLE_NADIR_FIXED_PIXEL_AREA_{MODIS,VIIRS}=True` hacen que
  `scan_geometry.py` devuelva área uniforme (A66/A67). Un audit que hoy siga esta
  regla mete un factor 1-5× **espurio**. Se conserva el texto por historia:
  **sec³(θ_z) scan-angle elongation puede multiplicar discrepancias
  factor 1-5×** (S73 F2.8): MODIS pixels off-nadir tienen área efectiva mucho
  mayor que nominal 1km². Para sensor angle θ_z = 50° → factor 3.74. Cualquier
  análisis manual o script de verificación que ignore esto produce
  discrepancias factor 1-5× (S73: cálculo inicial dio 185K MW, real fue 695K).
  El pipeline ya lo aplica via `modis_pixel_areas()` con sec³ correction;
  análisis manuales/audits ad-hoc también deben.

- **A37. VIIRS L1B y MODIS L1B usan esquemas distintos para saturation flagging**
  (S73 F2.8 audit cross-sensor): MODIS reporta `SI=65533` sentinel para
  "Detector saturated" (Tabla 5.6.1 L1B C7 UserGuide), parte de un esquema
  general donde `SI > 32767 = invalid` (14 sentinels en 65500-65535). VIIRS NO
  usa sentinel uint16 para saturation: clampea la radiancia al "Reported Range"
  value y setea bit-2 (=4) del SDS de quality flags separado (Tabla C.1 L1B
  UserGuide Aug 2021). Code que asume uniformidad de esquema entre sensores
  produce gaps de protección distintos. **Regla operacional**: cuando trabajés
  con un sensor L1B nuevo, leé el UserGuide específico de ese sensor — NO
  extrapoles de MODIS asumiendo que VIIRS hace lo mismo.

- **A38. Tag git defensivo antes de cleanup destructivo** (S73 data/_*/ audit):
  cualquier `git rm`/borrado masivo (>10 archivos o >50 MB) requiere PRIMERO:
  (a) inventario clasificatorio en `docs/<F##>_<scope>_INVENTORY.md` con
  recomendación archivar/conservar por item, (b) `git tag -a pre-<scope>-cleanup
  -m "snapshot defensivo..."` + `git push --tags`, (c) confirmación explícita
  del usuario si tiene dudas. Recovery: `git checkout <tag> -- path/` o
  navegar el tag en GitHub.com UI. Costo: 1 comando. Beneficio: recovery 100 %
  si dudas surgen después. **Anti-pattern S73**: casi lanzo subagente para
  `git rm` masivo data/_*/ sin pensar bien beyond-MIROVA value; se detuvo
  a tiempo. La regla nació de ahí.

- **A39. Claude es responsable de mergear PRs cuando CI/review OK** (S73): NO
  esperar a Nicolás. Verificación pre-merge obligatoria:
  (a) `gh pr view <N> --json mergeStateStatus,statusCheckRollup,reviewDecision`,
  (b) si `mergeStateStatus=CLEAN` y checks pasados (o no requeridos) y tests
  locales 0 regresiones → ejecutar `gh pr merge <N> --squash --delete-branch`
  (o el strategy del repo), (c) si hay conflicts/fails → reportar y pedir
  instrucciones, NO mergear a ciegas. Excepción: PRs con cambios de alta
  criticidad (data destructiva, security, breaking changes) → pedir
  confirmación explícita aunque CI esté verde.

  **Workaround S74 cuando `gh pr merge` falla porque `main` está en otro
  worktree**: `gh api --method PUT repos/<owner>/<repo>/pulls/<N>/merge -f
  merge_method=merge`. Esto bypassa el local checkout y mergea via GitHub API
  directo. Probado funcional en PRs #133-#142.

- **A40. Para queries bibliográficas dirigidas, manual `investigacion` >
  skill orchestrators** (S73 4-way A/B/C/D). OpenAlex permite barrer toda la
  biblio de un autor por ID con metadata Crossref-verified. Skills tipo
  `deep-research` orquestan pero usan WebSearch como backend (parafrasea DOIs
  → riesgo "vibe citing"). Perplexity Academic vía Chrome genera synthesis
  bien estructurada pero **0 papers nuevos específicos**.

  **Combo óptimo por use case**:
  - **Discovery dirigido**: A (manual investigacion) + C (WebSearch arxiv
    pre-prints)
  - **Synthesis writing (paper P5)**: D (Perplexity Academic vía Chrome) o B
    (`deep-research` full mode)
  - **Verificación post-discovery**: `citation-audit` skill (no probado, pre-
    submission)

- **A41. `Claude_in_Chrome` MCP funciona para Perplexity Pro con sesión
  activa** (S73). Workflow validado:
  1. `list_connected_browsers` → `select_browser <deviceId>`
  2. `tabs_context_mcp createIfEmpty:true` → tab disponible
  3. **Navegar directo URL pattern**:
     `https://www.perplexity.ai/search/new?q=<URL_ENCODED>&sources=scholar`
  4. `get_page_text` para extraer respuesta

  **Caveats**:
  - Textbox de Perplexity es `<div contenteditable>` (no `<input>`/`<textarea>`)
    → `form_input` falla con "DIV not supported". Usar `computer` action `type`
    con `ref` post-click, **o URL navigate directo (más confiable)**.
  - No requiere `PERPLEXITY_API_KEY` env var — usa cookies de la sesión Chrome
    activa de Nicolás.
  - El MCP `perplexity` server-side configurado en `~/.claude/settings.json`
    requiere `PERPLEXITY_API_KEY` env var — si no está seteada, fallback a
    Chrome MCP es la opción.

- **A42. ⚠️ OBSOLETA desde S74 — verificado S125.** La causa raíz **sí se determinó**:
  es el «Norway Problem» de YAML 1.1 documentado en **A43** (`on:` sin comillas parsea
  como booleano, hay que quotearlo `"on":`), aplicado en producción. Esta regla dice «no
  vale el ROI determinar cuál» y manda a dar vueltas sobre algo resuelto. Texto original:
  **GH Actions `workflow_dispatch` puede rechazar workflows con HTTP 422
  incluso post-merge a default branch** (S73 F2.8.f). Workarounds intentados:
  (1) extract Python heredoc a script externo (PR #134, no resolvió),
  (2) rename del archivo yml para forzar nuevo workflow ID (PR #138, no resolvió),
  (3) yml minimal scratch desde cero (PR pendiente S74). El parser puede ser
  más estricto de lo documentado — posibles culprits: encoding (BOM/CRLF/UTF-8
  con tildes en comments), formato `on:` multi-líneas, indent específico.

  **Si falla post-3-intentos**: el fix mergeado a main sigue siendo aplicado
  por NRT cron automático. El reproc histórico empírico es nice-to-have, no
  bloqueante operacional.

- **A44. Worktrees dedicados por subagente paralelo** (S75 cierre, 3 race
  conditions documentadas): cuando lances 2+ subagentes en background que
  toquen git en el mismo repo, cada uno debe trabajar en su propio worktree.
  Mecanismo: `git worktree add ../VRP-Chile-s76-<task> origin/main` previo
  al spawn. Razón: `git checkout -b` cambia la branch global del worktree
  compartido; otros procesos atrapan branch incorrecta. Mitigaciones
  reactivas (stash + cherry-pick + branch v2) funcionan pero comen tiempo
  y carga mental. Caveat espacio: cada worktree es checkout completo
  (~hundred MB). Para disco al 98% considerar shallow clone o sparse-checkout.
  Cleanup post-merge con `git worktree remove`.

- **A45. Tag defensivo + confirmación explícita son OBLIGATORIOS antes de
  modificar pipeline NRT operacional** (lección de S75):
  refuerzo de A38+A39 cuando el target es `pipeline/process_modis.py`,
  `pipeline/process_viirs.py`, `pipeline/process_viirs_mod.py`,
  `pipeline/store.py` o cualquier `pipeline/profiles/mirova_equivalent.yaml`.
  Pasos no-opcionales:
  1. `git tag pre-s<NN>-<feature>-integration <sha>` antes del primer edit
     y `git push origin <tag>`.
  2. Pedirle a Nicolás confirmación explícita aunque los tests baseline
     estén verdes y el plan parezca seguro.
  Razón: NRT cron corre 12 veces/día sobre 11+ volcanes. Un bug que pasa
  tests pero rompe semántica VRP se replica a 132+ records antes de
  detectarlo. Lección concreta S75: justo antes de empezar A2, se encargó respaldar
  la configuración actual, lo más conservador;
  ese era el sanity check correcto, y por eso
  hoy existe el tag `pre-s75-vrptir-a2-integration` que respalda PR #158.

- **A46. Schema asimétrico hotspot single vs primary_cluster es vector de bugs
  sistémicos** (S77, lección F47 H4): cuando un record tiene dos representaciones
  del "punto caliente" computadas por paths distintos del pipeline (e.g.
  `hotspot_*` del pixel hottest scene-wide vs `primary_cluster.*` vent-anchored),
  cualquier gate posterior que use UNA sola de las representaciones para tomar
  decisiones binarias (rollup vs zero-out) es candidato directo a producir
  resultados incoherentes con la otra. El bug F47 H4 hizo invisible ~400 records
  VRP en 11 Tier A durante meses por exactamente este patrón.
  - **How to apply**: cuando agregues una nueva representación del hotspot al
    schema (S20 vent_hotspot, S14 final_hotspot, S27 primary_cluster, S25 Test1
    integrated, etc.), audit los gates downstream que evalúen otras
    representaciones del mismo concepto. Si un gate puede dar VRP=0 con cluster
    válido cerca, es un F47-style bug latente.
  - **Etiqueta diagnóstica**: el fix S77 introdujo `final_hotspot_source =
    "cluster_rescue"` cuando el cluster vent-anchored gana al pixel single far.
    Auditorías posteriores pueden contar `records con source='cluster_rescue'`
    para medir impacto del bug y exposure.

- **A47. Reproc paralelo sobre `data/mirova_equivalent/` corrompe JSONs por
  race condition** (S77, lección 2026-05-25): 4 procesos `run_pipeline.py`
  concurrentes sobre el mismo volcán o sobre directorio compartido produjeron
  JSON parse error "Expecting ',' delimiter" en Tupungatito.json (escritura
  interleaved del mismo archivo). Reglas:
  - **Reproc local NUNCA paralelo** sobre el mismo `data_subdir`. Usar
    `for V in $VOLS; do python ... --volcano $V; done` (loop bash secuencial)
    dentro de UN solo background process.
  - **Paralelo sí seguro** cuando cada proceso usa profile distinto con
    `data_subdir` aislado (patrón A/B test S24/S25 — perfiles
    `_f46_disabled/_enabled` con dirs distintos).
  - **GH Actions matrix NRT** ya tiene `max-parallel:1` global por workflow,
    cron cada 2h, sin race observado — el race es local solamente.
  - Si race ocurre y JSON queda corrupto: `git checkout origin/main -- data/mirova_equivalent/<vol>.json` restaura.

- **A48. Subagentes pueden inventar regex/heurísticas que parecen razonables
  pero rompen la convención real del proyecto** (S77, lección 2026-05-25):
  el subagente F49 audit comprehensivo PR #196 escribió
  `sensor_bucket_ours(sensor)` con regex `"375" in s` ó `"_I" in s` para
  detectar VIIRS I-band. PERO la convención real es:
  - `VIIRS_SNPP`/`VIIRS_NOAA20`/`VIIRS_NOAA21` (sin sufijo) = I-band 375m.
  - `VIIRS_*_750` = M-band 750m.
  - El regex del subagente clasificó nuestros I-band como M-band → audit
    concluyó "pipeline no procesa VIIRS375" (FALSO). Conclusión #1 del PR
    inválida. Corregido en addendum v2 PR #197.

  Mitigaciones aplicables a sesiones futuras con subagentes:
  - **Validar convención del proyecto antes** de inventar regex/heurísticas:
    `grep ^sensor data/mirova_equivalent/*.json` o ver `Counter(r['sensor'])`.
  - **Cross-check conclusión "alto impacto"** del subagente con sanity test
    rápido antes de aceptarla. Si dice "pipeline no procesa X", un
    `python -c "import json; ..."` debería confirmarlo en 30 segundos.
  - Subagentes son útiles para investigaciones de alto volumen pero NO
    son source-of-truth metodológica. Sus regex/heurísticas reflejan
    educated guess, no convenciones verificadas.

- **A49. Insertar código entre dos funciones no debe comer el `return`
  final de la función anterior** (S80, lección regresión `compute_bg_stats`):
  el commit `a73775cd` (F66 Task 1) insertó el helper
  `apply_f66_consistency_gate` inmediatamente después de
  `compute_bg_stats`, borrando accidentalmente la línea
  `return t_bg, std_bg, n_bg` final. Como el return temprano por
  `n_bg < min_bg_pixels` SÍ retornaba tupla, la función "parecía
  funcionar" pero retornaba `None` implícito en el camino exitoso.
  `process_modis.py:316` desempaca `None` → `TypeError`. Pasó 1 sesión
  sin detección porque S79 etiquetó los 6 tests fallidos como
  "pre-existing" sin verificar contra `origin/main`.

  Mitigación: antes de commitear cualquier `Edit`/`Write` que **inserte
  código entre dos estructuras existentes** (funciones, clases, bloques),
  verificar con `git diff` que la última línea de la estructura anterior
  y la primera de la siguiente siguen intactas. Para inserciones >20
  líneas, usar `Edit` con `old_string` incluyendo 5 líneas de contexto
  antes y después.

- **A50. "Pre-existing fails" requiere verificación cross-source con
  `origin/main`** (S80, complemento A49): antes de etiquetar un test
  fallido como "pre-existing" (sugiriendo bug histórico), correr
  `git show origin/main:<archivo>` y comparar el cuerpo de la función
  afectada. Si la función fue modificada en algún commit del branch
  actual, es candidato a regresión. Costo verificación = 30 segundos;
  costo de no verificar = 1 sesión perdida (S79 S80).

- **A51. Auditoría completa cada 20 sesiones** (S80, regla M8 de
  `docs/META_RULES_S80.md`): la velocidad de cambio del proyecto
  (117 PRs en S70–S80) supera la capacidad de `MEMORY.md` para
  trackear. Cada 20 sesiones ejecutar el protocolo de 5 subagentes
  paralelos (inventario sesiones / drifts+hipótesis / git activity /
  profile flags / estado operacional) y producir `docs/AUDIT_S<N>.md`.
  Si detecta >3 contradicciones cross-source, **pausar features
  nuevas y consolidar primero**.

- **A52. Worktrees no-main pueden estar atrasados (siempre `git fetch +
  pull`)** (S80, lección worktree `VRP-Chile-s70/` en branch huérfano):
  el worktree canónico declarado en CLAUDE.md estaba en branch
  `work-s78-bloque-arranque-s79` sin remote, mostrando 17 workflows
  reproc-* activos cuando `origin/main` ya los había archivado (PR
  #217). Confundió a un subagente. Política: al entrar a worktree,
  verificar siempre `git fetch origin --prune && git log --oneline
  HEAD..origin/main`. Si la branch local no es `main` y diverge por
  >10 commits, **no asumir que el estado del worktree refleja el
  proyecto**.

- **A53. Cap PRs/sesión y persistencia in-vivo agresiva** (S80, regla
  M1+M2): pasado **12 PRs por sesión** (cap soft) Claude debe pausar
  y proponer consolidación + actualización `MEMORY.md` antes de seguir
  abriendo PRs. Pasado **20 PRs** (cap hard) bloquear merges hasta
  ejecutar `SESSION_CLOSE_CHECKLIST` y revisar el batch. Excepción:
  cleanups masivos de cosas equivalentes (ej. archive workflows),
  documentar en el PR. Y todo hallazgo no trivial (schema gap, source
  externa, regresión, default operacional cambiado) → persistir
  **inmediatamente** en doc/memoria, no esperar al cierre.

- **A54. El gap precisión vs MIROVA es mayormente artefacto metodológico,
  no bug del pipeline** (S86 auditoría profunda Subagentes E+F+G):
  composición real de los "FPs" del cruce estricto contra MIROVA CONS:
  49.1% MIROVA SÍ publicó pero el cruce falló por bugs del loader local
  (OCR no consumido, distancias OCR mal parseadas, alias nombres
  variantes, Tupungatito coverage start date, FALSO_POSITIVO filtrados
  por `limite_km` scraper); 46.3% son features volcánicas reales no
  publicadas por MIROVA (Cerro Blanco NdC, Pichi-Llaima Llaima,
  Lazufre Lastarria, cráter El Agrio Copahue, complejo multi-cráter PP,
  lacolito difuso PCC, lava lake Villarrica); 0% geotermal/lacustre no
  volcánico (el gate `inner_radius_km` del frontend ya los filtra desde
  S33); **4.6% artefactos reales** (cirrus path D PCC + ring glaciar
  Tupungatito). 95.4% de los "FPs" son anomalías térmicas físicamente
  reales. **How to apply**: antes de proponer cualquier "fix de
  precisión" o gate adicional, primero clasificar la categoría (a/b/c/d)
  de los records que el fix filtraría. Si filtra (b), eso es destruir
  valor agregado VRP Chile. El "bug a cerrar" reside en el loader CSV
  + en la metodología de evaluación + en el etiquetado del dashboard,
  NO en los algoritmos del pipeline.

- **A55. Anti-patrón emergente "gate intra-radio por path"** (S86
  hallazgo I-C6): PRs #224 (S83 path D intra-radio) + #229 (S85
  second_pass intra-radio) pasaron MISSION 3-preguntas solo por puerta 3
  GRIS "infra alineación" pero el hallazgo S85 (`frontend mirovaEqVrp`
  desde S33) reveló que **eran redundantes** — el frontend ya aplicaba
  exactamente esa supresión. Patrón análogo al S22-S26 que MISSION.md
  documenta como anti-patrones (acumulación de parches que parecían
  justificados individualmente pero anulaban diferenciación
  summit/scene MIROVA). **How to apply**: cualquier PR que proponga un
  gate "intra-radio por path X" requiere verificar primero (a) que el
  frontend no hace ya esa supresión, (b) clasificar categoría
  físicamente (A54 / E S86) de los records filtrados, (c) confirmar
  que no se está destruyendo categoría (b). Si entra un PR más sin
  estas verificaciones, se reabre el ciclo cerrado S27.

- **A56-A60. Reglas preventivas NRT (S82)**: viven en
  [docs/META_RULES_S80.md](docs/META_RULES_S80.md). Consultar ahí cuando
  se mencionen en bloques de arranque o handoffs. **Nota S86 (resuelve
  C2 auditoría I)**: A54 y A55 antes eran gap numérico — ahora llenas
  por las reglas S86. A56-A60 quedan en META_RULES_S80 por ahora;
  migración a CLAUDE.md proyecto pendiente para S87+ si se vuelve a
  citar mucho.

- **A61. AUDIT-SPATIAL: auditar detección SIEMPRE incluye el eje espacial**
  (S97, lección dura — fallé 2 auditorías por saltarlo). Comparar la
  **lat/lon** de nuestras detecciones contra (a) el cráter físico (`vent_lat`)
  y (b) la radiancia LOCAL del TIF MIROVA alrededor del cráter — NUNCA solo
  números de distancia. Las distancias nuestra y de MIROVA pueden compartir el
  mismo ancla (centro del grid) y "coincidir" estando ambas corridas del cráter
  físico. El bug Tupungatito (detecciones 5 km al sur del lago) era invisible a
  una auditoría de número-vs-número; solo aparece comparando ubicaciones.

- **A62. AUDIT-ADVERSARIAL: la insistencia del experto de dominio es señal, no
  ruido** (S97). Al
  concluir "estamos bien", y MÁS aún cuando el geólogo que conoce el volcán
  disiente, **asumir que hay un error y refutarlo con datos** antes de reafirmar.
  No defender la propia conclusión. S97: estuve sobreconfiado, me contradije
  varias veces, y solo cavé hondo ante la insistencia del experto. Herramientas que SÍ
  tengo y debo usar antes de decir "no puedo": **Chrome MCP** (mirovaweb/Maps),
  **TIF en `../mirova-tif-archive`** (sibling del repo, NO interno).

- **A63. Consolidar config NO debe revertir fixes deliberados** (S97, regresión
  S65→S80 git-confirmada). S65 (PR #93) quitó deliberadamente el `mirova_center`
  de Tupungatito (ancla al cráter, validado S66 56%). S80 (PR #220, "consolidación
  post-pérdida-contexto, 11/11 mirova_center") regeneró los 11 desde el KMZ y
  **revirtió el fix sin saberlo**. Regla: al regenerar/consolidar config
  (mirova_center, coords, flags), revisar `git log -S`/comentarios por excepciones
  deliberadas previas ANTES de sobrescribir. Defensa durable: un **test de
  regresión** que asegure la intención (ej. `get_detection_anchor` ancla al
  cráter en Tupun/PCC/PP) — falla si una consolidación lo revierte.

- **A64. NRT timeout = hang de fetch a un host caído; circuit-breaker por host, no
  solo por auth** (S102, incidente resuelto). El cron NRT fallaba ~50% desde 2026-06-04
  por timeout 50min en vol aleatorio. Root cause (probado con instrumentación, run
  27089474584): el host LANCE NRT `nrt3.modaps.eosdis.nasa.gov` da ConnectTimeout a
  183s; `download_granules` reintentaba 4× por granule × N plataformas VIIRS NRT →
  acumulaba >50min. El auth ya estaba blindado (probe S70-0, budget ≤22min) pero la
  DESCARGA no. Fix (`pipeline/fetch.py`, #364): circuit-breaker por host — al 1er
  ConnectTimeout/ConnectionError marcar el host caído PARA LA CORRIDA y saltar sus
  descargas siguientes al instante (devuelve lo de LAADS). Errores genéricos
  (ReadTimeout) conservan retries. Degrada con gracia (nunca peor que el hang). Patrón
  análogo a `_probe_nasa_auth`. **How to apply**: cualquier blindaje de red NASA debe
  cubrir AUTH **y** DOWNLOAD por separado; LANCE (`nrt3.modaps`) es flaky para fechas
  recientes (Standard/LAADS no existe aún → cae a LANCE). Distinguir ConnectTimeout
  (host caído, no reintentar) de ReadTimeout (transient, reintentar).

- **A65. Instrumentación-primero para hangs de CI con timeout-kill** (S102, método
  validado). Cuando un job de GH Actions timeoutea, GitHub NO flushea el stdout del
  proceso al matarlo → los logs `--log-failed` solo muestran el cleanup, no dónde se
  colgó. El argumento por eliminación (budgets acotados vs duración real) es fuerte pero
  no definitivo. La prueba definitiva: agregar markers de borde **print-only con
  `flush=True`** (timestamped) en las etapas (auth/search/download/process), mergear
  (bajo riesgo), y la próxima falla muestra EXACTO dónde se cuelga (ej: `DOWNLOAD_START`
  sin `DOWNLOAD_DONE`). S102: la instrumentación convirtió "download sin timeout" en el
  diagnóstico preciso "LANCE host ConnectTimeout 183s × 4 retries × N granules". Vale 1
  ciclo de cron; barato vs adivinar el fix.

- **A66. nadir-fijo es el modo de área clon-literal de MIROVA para los 3 sensores; un
  parche de magnitud previo puede estar parcheando el mismo drift** (S102). ⚠️ **«Clon literal» es demasiado fuerte, verificado S138 (AUDIT_S138 C6)**: el paper (p. 3) recorta y **remuestrea** a una grilla de 1 km; el código sólo fija el área en la fórmula (`ENABLE_UTM_REGRID = False`) y S130 midió que el ratio contra MIROVA cae 2,7× con el ángulo aun con nadir fijo. El área uniforme es necesaria pero no es el remuestreo: D17 sigue abierta. La lección de método (A/B de 3 brazos) vale entera. El sec³(θ)
  off-nadir activo era un DRIFT; MIROVA resamplea a grid 1km de área constante
  (calibración S14 `experiments/21_results.json` a_pix_mode=nadir_fijo para MODIS+
  VIIRS750+VIIRS375). El WOOSTER_COEFF ya es para área nadir → activar nadir-fijo
  RESTAURA la calibración, NO la rompe. **MODIS adoptado S102** (#354: PCC 342→60MW,
  Lascar 0.92×, 0 FN con piso 0.05). **VIIRS decidido S102** (adoptar + mantener
  ctxpeak). Lección de método clave: sospeché que ctxpeak (adoptado S100 para curar
  Tupun 18.9×) era un parche redundante del sec³ → lo testée con un **A/B de 3 brazos
  con criterio pre-registrado** (base / nadir+ctx / nadir-SIN-ctx). Los datos REFUTARON
  la hipótesis (nadir-sin-ctx = 2.43× peor; ctxpeak cura el anillo nival del Test1, otro
  mecanismo). **How to apply**: antes de apilar dos correcciones de magnitud, aislar con
  un A/B de 3 brazos + criterio pre-registrado (evita confirmation bias, A62). El sec³
  afecta el ÁREA; ctxpeak/Test1 afecta el FONDO del ROI — son ortogonales.

- **A67. nadir-fijo VIIRS ADOPTADO+PROMOVIDO; el área nadir afecta también la DETECCIÓN
  Test1, no solo la magnitud** (S103). ⚠️ Misma salvedad S138 que A66: adoptado y promovido, pero no «clon literal» mientras D17 (remuestreo) siga abierta. Ciclo A45 completo: tag `pre-s103-nadir-fixed-viirs`
  → TDD (GR2 + `test_nadir_fixed_vrp_integration_s103`) → flip #368 → reproc (runs
  27098410956 + re-reproc PCC/Tupun 27140784929) → promoción #373 → R3 (VIIRS375 global
  2.27×→**0.78×**, VIIRS750 1.59×→**0.80×**, 0 FN nuevos VIIRS375) → R8 live. Curados
  Villarrica 18.3→1.0×, Tupun 11.2→0.71×, PCC 2.4→0.95×. **Hallazgo de método**: el área
  es multiplicador en la integral de radiancia del Test1 → reducirla (nadir) **baja la
  energía integrada y puede hacer que el Test1 DEJE de disparar** para señales sub-píxel
  borderline (Isluga VIIRS750: 2 detecciones glaciar 5.0/2.56 MW → 0; eran sobre-detecciones
  vs MIROVA 0.19/0.25). Efecto colateral: el nadir **reduce la cantidad de detecciones**
  (Villarrica 636→602) y el footprint de anomaly_pixels (los JSON se achican). **How to
  apply**: al adoptar un cambio de área/escala, NO asumir "solo magnitud" — verificar FN a
  nivel record (triggered_test1) y distinguir efecto-magnitud de efecto-detección. Detalle:
  `docs/MIROVA_DIVERGENCES.md` S103 + `docs/S103_VIIRS_NADIR_PROMOTE_RESULTS.md`.

- **A68. "Sobre-detección" reportada por el experto: separar display de over-detección real
  ANTES de tocar pipeline** (S103, re-auditoría PCC/Villarrica). Cuando
  el experto señala exceso de detecciones en el mapa (A62 = señal), el cruce de 4 ejes (display, espacial
  A61, cruce-MIROVA, código) reveló: (1) los **núcleos son calor real** (t_max−t_bg +10K, 0%
  más fríos que el fondo — REFUTÉ el claim de un subagente de "70% píxel frío"; miró el footprint
  crudo, no el record); (2) PCC "lejos del cráter" (mediana 10.5km) **NO es error** — es el
  lacolito Cordón Caulle offset real (~7km, 707km²); el `inner_radius_km=20` lo pinta todo
  "summit-rojo" → parece cráter denso (problema de DISPLAY); (3) la sobre-detección vs MIROVA
  es **SISTÉMICA** (3-241× en los 11; PCC 5×/Villarrica 37× son medios, Copahue/Llaima 238-241×
  peores) = **recall real sub-umbral** (A54, MIROVA lo llama RUTINA) + drift D9/A23 path-D, NO
  un bug. Loader sano. **How to apply**: ante "sobre-detección", (a) verificá los núcleos a
  nivel record (no el footprint); (b) chequeá si `inner_radius_km` grande o la ventana
  acumulada del mapa amplifican el visual; (c) cruzá si es localizado o sistémico; (d) el proxy
  cirrus `t_bg<270K` está **contaminado por altitud** (Láscar 5592m marca 85%) — NO usar solo.
  Doc: `docs/AUDIT_S103_OVERDETECTION_PCC_VILLARRICA.md`. Acciones derivadas (futuras): display
  PCC (extensión naranja, no summit) + D9/A23 co-validación path-D.

- **A69.** ⚠️ **S157, propagación de K** (`experiments/_s155_audit/frente_1_verif/INFORME.md` F1-08): el camino
  que esta regla culpa, el Test 1 integrado sobre MIR absoluto, está apagado en la réplica desde #850 (0 de 3.661
  records procesados después del merge con `triggered_test1`, `experiments/_s155_audit/frente_1/efecto_k_en_datos.out`).
  El «sigue viva en los 3 sensores» del sub-punto S125 de abajo describe el estado previo a K. Parte del mecanismo
  puede seguir por otra puerta (la compuerta `bt > t_bg + 3 K` de D22 sigue encendida; la etiqueta MODIS sale del
  `final_hotspot`): SOSPECHA del verificador de S155, no medida. Texto conservado por historia.
  **A69. El gradiente topográfico nocturno contamina los paths que usan MIR ABSOLUTO;
  MIROVA es inmune porque detecta por NTI** (S104, causa raíz del sesgo espacial de los
  nevados, confirmada con 2 probes ground truth). En volcanes con cumbre nevada (cráter
  frío ~272K) y valle tibio de baja altitud (~281K), el campo crudo de BT MIR (I04) está
  dominado por el gradiente de altitud, NO por actividad volcánica. Cualquier método que
  mida "exceso sobre el fondo" en **radiancia/BT MIR absoluta** (nuestro `Test1 integrado`,
  `compute_test1_mir`) capta el valle tibio como anomalía y sesga la detección/centroide
  ~1 km al N del cráter. **El NTI = (L_MIR−L_TIR)/(L_MIR+L_TIR) ~~cancela~~ ATENÚA FUERTEMENTE la topografía**
  (⚠️ **matizado S128 contra el paper que inventó el NTI**: Wright et al. 2002 p. 141 dice
  *«As the NTI is based on absolute radiance values, variations in geography and season
  will influence its value»*. El NTI atenúa —lo bastante para que la medición empírica de
  abajo siga siendo válida— pero **no cancela**. Lo que cancela es la forma **diferencial**,
  el ETI = NTI − NTI_bk, que es aporte de Coppola, no de Wright. La lección vale entera;
  la palabra no.)
  (MIR y TIR suben juntos sobre terreno tibio → la diferencia normalizada se anula);
  verificado: (I04−I05) es plano (mediana 0.01-0.14K) donde I04 tiene gradiente de 15K.
  La lava sí rompe la simetría (sub-pixel brilla en MIR, no en TIR). **How to apply**: al
  auditar o diseñar un path de detección, preguntá SIEMPRE ¿usa MIR absoluto o NTI? Los
  MIR-absolutos son vulnerables a falsos positivos topográficos en los nevados. (Matiza A54
  para nevados: parte del "extra" sobre MIROVA son FP topográficos, no solo cat-b real.)
  Lastarria NO entra (su offset N es el campo fumarólico Lazufre, real — dato de campo).
  Ground truth + rediseño (Test1 integra NTI, núcleo `compute_test1_nti` #379):
  `docs/AUDIT_S104_VIIRS_POSITION_OFFSET.md`.
  - ⚠️ **OBSOLETO el cierre — verificado S125.** El rediseño que esta regla cita como
    desenlace **NO está en producción**: `ENABLE_TEST1_NTI_INTEGRAL = False` (verificado
    con `VRP_PROFILE=mirova_equivalent python -c "import pipeline.profile as p;
    print(p.ENABLE_TEST1_NTI_INTEGRAL)"`), y la rama `compute_test1_nti` existe **sólo en
    `process_viirs.py:214/1173`** (era 213/1138 hasta S165, por el import y el bloque de la vía «código MIROVA» de VIIRS 375; el 1112 que decía hasta S164 ya estaba corrido; 212/1111 hasta S149, 211/1080 tras la 8b de S140, 210/1079 antes, 208/1070 antes de S135, y 958 antes); `process_modis.py:64` (era 62 hasta S165, por los dos renglones de la cabecera FICHA que nombran los flags MxD03; 59 hasta S147, la cabecera FICHA creció al retirar la cita de D30) y `process_viirs_mod.py:164` (era 163 hasta S162, por la línea de import de la vía «código MIROVA»)
    (eran 674/665; líneas actualizadas S131) importan únicamente `compute_test1_mir`, sin alternativa. **La causa raíz que A69
    describe sigue viva en los 3 sensores.** Ni encendiendo el flag se cura MODIS/V750,
    que es donde el píxel grande amplifica el gradiente (A80). Caso de manual de A87:
    el flag no es el fenómeno. Detalle: `docs/AUDIT_S125_PROFUNDA.md` §2 O1.

- **A70. Auditar el offset DIRECCIONAL con MEDIANA, no la distancia con media** (S104,
  refuerzo A61). La distancia mediana al cráter (Villarrica 1.87 km) OCULTÓ un sesgo
  direccional sistemático (todas las detecciones al N). Y la MEDIA del offset (1836 m con
  std 7 km) me engañó por outliers lejanos — la mediana robusta contó la historia real.
  **How to apply**: computá el offset medio (Δlat, Δlon) + la distribución de rumbos
  (N/E/S/W), no solo |dist|; usá MEDIANA, no media; y desglosá por sensor y por path
  (Test1 vs dNTI vs cluster tienen sesgos espaciales distintos — en S104 el Test1 estaba
  a 1.45 km y el cluster a 4.63 km del cráter).

- **A71. Probes de red con reintentos pueden BLOQUEAR la cuenta Earthdata** (S104,
  incidente): el `.netrc` local tenía credenciales inválidas; `auth()` + earthaccess
  reintentan → la cuenta se bloqueó 10 min. Verificá la validez ANTES de un camino con
  reintentos; si las credenciales locales son dudosas, corré el probe en GitHub Actions
  (secrets válidos, el NRT funciona ahí). NUNCA manipular credenciales de Nicolás vos
  mismo (acción prohibida). Pendiente: el .netrc local necesita actualización (Nicolás).

- **A72. Fix de ALGORITMO sobre fix de DISPLAY — si hay algo que arreglar del
  algoritmo, se prefiere eso antes que solo arreglar el display** (S104, principio
  vinculante de Nicolás). El discriminante es ¿el dato es REAL o ARTEFACTO?:
  - **Artefacto** (no-volcánico, MIROVA NO lo entrega, lo generamos NOSOTROS — ej.
    campo difuso MODIS, FP topográfico, cirrus path-D): la raíz es **no generarlo en
    la detección** (pipeline, A45). Ocultarlo en el frontend es un parche que esconde
    el problema — el dato sigue en los JSON/datos crudos. Va contra "No Laziness".
  - **Señal REAL sub-umbral** (cat-b: lava lake, fumarolas, lacolito — MIROVA no
    PUBLICA pero existe físicamente, A54): acá el display SÍ es legítimo para
    distinguir/atenuar SIN borrar del pipeline (borrarla destruiría el valor agregado
    VRP Chile). El display no esconde un error, separa señal real de la alerta.
  - **How to apply**: antes de proponer un fix de display, clasificar el dato
    (artefacto vs cat-b real, marco A54/A68). Si es artefacto → atacar la raíz en el
    pipeline. Si es real → display ok. El error S104 (proponer ocultar el MODIS difuso
    en display cuando es artefacto que no deberíamos generar) fue detectado a tiempo. Nota:
    los display-suppression previos de artefactos (ej. cirrus S90) son candidatos a
    migrar a fix de algoritmo cuando se reabra ese frente.

- **A73. Gatear decisiones binarias sobre la señal de DETECCIÓN genuina, no sobre
  agregados contaminados** (S110, diseño D11 + probe ensamblado): cuando una decisión
  binaria (flip far→summit del ancla; rollup vs zero-out) necesita "¿hay señal real al
  cráter?", usar la salida del FIRST-PASS restringida al inner_radius, NO el
  `primary_cluster.centroid` ni `n_anomalous_pixels` — esos están contaminados por la
  recaptura `second_pass_adjacent` + el gate intra-radio S85, que PRESERVA recaptura sin
  soporte de first-pass dentro del inner. Probado (probe_ndc_assembly run 27625289232):
  NdC artefacto first_pass_summit=0 / 2pass_recapture=31; REAL first_pass_summit=57.
  Confirma A55 (S85 fabrica el cluster near-crater artefacto). Análogo a A46 (schema
  asimétrico hotspot = vector de bugs).

- **A74. Verificar el índice ABSOLUTO antes de concluir "normalización rota"** (S110,
  probe ETI run-2): un diferencial contextual ≠0 (dETI del valle ≈0.0125) NO implica que
  la normalización espectral (ETI = NTI − NTI_bk, Coppola Eq 4-5) falle. El probe mostró
  el ETI **absoluto** del valle ≈0 → la regresión SÍ cancela el gradiente topográfico de
  gran escala; el leak era textura residual cruzando el piso absoluto C1. Verificar el
  valor absoluto (no solo el diferencial) antes de "arreglar" código fiel al paper (A48).
  Un subagente propuso "tu ETI está roto" — el dato lo refutó.

- **A75. Probe de atribución por ETAPA del ensamblado (monkeypatch read-only)** (S110,
  método A65-adyacente): para diagnosticar qué etapa del pipeline genera ciertos
  píxeles/records SIN tocar el pipeline (A45), monkeypatchear en el probe las funciones de
  cada etapa (`first_pass_tests_2_and_3` / `second_pass_adjacent` / `apply_second_pass_
  intra_radio_gate`) y capturar sus masks de entrada/salida; luego atribuir los píxeles
  objetivo por etapa. Reusa el preámbulo real del pipeline (fiel), es read-only, y
  resuelve "¿de qué path viene esto?" que el JSON persistido no puede.

- ⚠️ **S158 (F5, fuera de alcance; F6 m9)**: el «no gate automático» de A76 cae para VIIRS 750: el código rechaza la
  escena entera con sun-glint bajo 12° (`MIROVA_VIIRS750_hotspot_detection.m` l. 83 a 89) y tiene umbrales diurnos
  propios; en 17.859 pasadas diurnas del OSF ninguna tiene glint bajo 10°. Ver `docs/AUDIT_S158.md`.
- **A76. MIROVA publica artefactos solares diurnos en su producto per-volcán; los limpia
  por supervisión MANUAL, no gate automático** (S110, caso Láscar 760 MW verificado):
  VIIRS375 diurno cerca del mediodía solar sobre nube → la nube refleja sol en MIR (I04
  3.74µm) brillante + TIR (I05) frío → NTI enorme → VRP fantasma (760 MW ≈ 100× el máx de
  Láscar). MIROVA lo mostró "HIGH" en la imagen per-volcán, pero su consolidado (latest.php)
  Y nuestro pipeline (night-only) dieron ~0 → ambos inmunes. Confirma con caso real Coppola
  2023 §2.5 (FP removidos a mano, ~5% tolerados "aleatorios en espacio/tiempo" ⚠️ **cita
  CORRUPTA, S146 (AUDIT_S146 C-05)**: §2.5 p. 4 sí dice que se supervisó a mano y que quedan
  errores, pero no trae ni el «5 %» ni «random»; el «c. 5 %» de falsas está en Coppola 2016a
  p. 9, otro paper, y «aleatorios en espacio/tiempo» no aparece en ninguno de los dos, queda
  SIN LOCALIZAR. Cita original conservada por historia). **How to
  apply** (refina A11/A54): la ground-truth OCR contiene estos artefactos marcados "alta
  confianza" por el scraper (validación geométrica no distingue reflexión solar de lava) →
  en auditorías de recall, valores OCR VIIRS375 ALTOS en pasadas DIURNAS cerca del mediodía
  solar = sospechosos; NO contar como FN si los "perdemos" (perderlos es correcto). Detalle:
  `~memory/reference_mirova_daytime_cloud_artifact.md`.

- **A77. Ante "el volcán erupciona pero VRP no lo ve", revisar MIROVA OLI/MSI (alta-res SWIR),
  no solo MIR** (S112, refuerzo A62 — el experto insistió 5× y tenía razón). Si hay hot pixels
  en alta-res (Landsat OLI 30m / Sentinel-2 MSI 20m, campo `NPixHot`) pero ~0 en VIIRS/MODIS MIR,
  el foco incandescente es **SUB-PÍXEL** para 375m-1km → el canal correcto es **SWIR de alta
  resolución (método NHI: Landsat-v1 / NHI-v1)**, NO VRP Chile (instrumento equivocado por física
  de resolución). Caso NdC junio 2026: Sentinel-2 NPixHot=6 (16-jun, mismo día que la ALERTA
  VIIRS375 0.06), Landsat OLI 8-9 (mayo); VIIRS375/MODIS marginales/NONE. NO forzar el número
  térmico en VIIRS (amplifica A69). Detalle: [[project_s112_estado]].

- **A78. Erupción explosiva/freática (ceniza/gas) ≠ efusiva (lava expuesta) en firma térmica MIR;
  escanear `nti_max` multi-sensor** (S112). Si el `nti_max` máximo de TODO el período nunca sube
  de ~−0.9 (piso ~−1.0) en ningún sensor (VIIRS375/750/MODIS) ni día/noche → NO hay material
  caliente expuesto resoluble en MIR = fase no-efusiva → el VRP térmico no aplica (la erupción es
  real pero invisible al MIR). Distinguir explosiva (térmicamente invisible) de efusiva (visible)
  ANTES de concluir FN o de forzar una magnitud.

- **A79. Al adoptar un parámetro (anillo, umbral, gate), verificar el EVENTO ESPECÍFICO objetivo,
  no solo la métrica agregada del A/B** (S112). El anillo [2,4] tenía buen med_err agregado pero
  PERDÍA el trigger del evento objetivo (NdC 06-16); [1.5,3] lo recupera. Antes de commitear data
  de una adopción, correr el caso concreto que motivó el cambio y confirmar que aparece. (Mismo
  espíritu que A18/A8: la métrica agregada puede ocultar la falla del caso que importa.)

- **A80. Detecciones V750/MODIS con `nti_max` plano (~−0.9) = artefacto topográfico A69
  amplificado por área de píxel grande, NO señal** (S112). Los píxeles grandes (750m/1km) amplifican
  el gradiente cráter-vs-nieve. Cruzar `nti_max` antes de creer una magnitud "summit" de 1-5 MW al
  cráter en un nevado: si el NTI está en el piso, es el gradiente topográfico, no lava. Complementa
  A69/A68/D11.
  - **⚠️ REFINAMIENTO S116 (investigación read-only, `docs/AUDIT_S116_FOLLOWUP.md` Hilo 1): `nti_max`
    plano NO es un DISCRIMINANTE real-vs-artefacto.** El piso es **COMPARTIDO** por ambas clases: el
    cat-b REAL MIROVA-confirmado se sienta INCLUSO MÁS ABAJO (mediana −0.941) que el artefacto (−0.919);
    como discriminante da AUC 0.251 (inverso). Es decir: "nti_max en el piso" indica "señal sub-umbral
    a esta resolución" (real o artefacto, no distingue), contaminado además por fondo frío de altitud
    (A68). Usar `nti_max` plano como **sanity check** de "no creas una magnitud summit grande" (uso
    original A80) sigue válido; usarlo para **separar** cat-b de artefacto NO. Solo el eje espacial
    separa (ver A83).

- **A81. El bug A46 (schema asimétrico hotspot↔cluster) es BIDIRECCIONAL; la cara dominante puede
  ser la OPUESTA a la del handoff** (S113, frente #3). `distance_class` se deriva de `final_hotspot`
  pero el dashboard reporta `primary_cluster.vrp` → pueden discrepar en AMBAS direcciones: (a)
  summit→far espurio (final cerca, pc lejos: 2 records Villarrica artefacto) y (b) far→summit oculto
  (final lejos por un Salar/fuego que roba el hotspot, pero pc crateriana real: **2527 records**
  ⚠️ **sobre el corpus de junio-2026 — verificado S130**: hoy son **9.196**, y NO porque el pipeline
  haya cambiado sino porque S120 metió el backfill histórico de 2025 y casi triplicó el denominador.
  La tasa es plana en **15-17 % de los records de cada mes** desde feb-2025, sin un solo quiebre;
  reconstruyendo la ventana que S113 pudo ver dan 2.579 contra los 2.527 declarados. **La conclusión
  de A81 vale entera**, el conteo absoluto no — ver A90 y `docs/s130/A81_DISCREPANCIA_RESUELTA.md`).
  La cara (b) es ~1000× más grande pero re-derivar simétrico es **trap A48/A18**: 98.8% MIROVA-
  confirmadas pero impacto NETO recall = 84 noches, 73 de NdC = artefacto A69 (NO destapar
  ⚠️ **ese «NO destapar» hereda la rebaja de A82, S146 (AUDIT_S146 V-02, frente E)**: la
  clasificación de esas 73 como artefacto cuelga del «irreducible» de A82, cuyo número no tiene
  tasa base. No es una decisión cerrada); el resto
  redundantes (otra pasada summit cubre la noche); el gate conservador S100 es correcto. **How to
  apply**: al cerrar una incoherencia de clasificación medí AMBAS direcciones del flip y crúzalas vs
  MIROVA (A62/A10) ANTES de elegir el predicado; preferí el fix UNIDIRECCIONAL que toca solo la cara
  espuria. Además A8 reforzada: el flagship del handoff ("75MW@28km") ya se había auto-curado por el
  ancla honesta — verificar data fresca antes de asumir el problema. Detalle:
  [[reference_s113_a46_bidirectional]] + `docs/S113_A46_COHERENCE_GUARD.md`.

- **A82.** ⚠️ **S157, propagación de K** (`experiments/_s155_audit/frente_1_verif/INFORME.md` F1-04): el «Sólo
  Láscar; en los otros diez volcanes no está medido» de la marca que sigue ya no vale: K midió MODIS con banda 22 y
  `max` en los 11, y fuera de Láscar publica en negativos limpios 7 de 825 (V1) y 18 de 2.173 (V2), contra 107 y 242
  con el detector anterior (`experiments/_s153_fk_v2/v1.log:178`, `v2.log:233`; 158 de los 242 son de PCC). La
  condición «bajo banda 21» con que S138 dejó vivo el «irreducible» ya no rige en producción. Qué hacer con D11 lo
  decide Nicolás. ⚠️ **S150, marca agregada en S151 (A113, hija de la marca S151 de D21 en `docs/MIROVA_DIVERGENCES.md`)**: el «a 1 km el foco débil y el gradiente difuso son el mismo objeto» queda en tensión con lo medido con banda 22 en Láscar, marzo a junio de 2026 (`docs/S150_RESULTADO_MESES.md`, verificado): con banda 22 MODIS publica 68 de 73 alertas de MIROVA y 11 de 96 pasadas en que MIROVA miró y no vio nada, y con `max` 67 de 73 y 2 de 96. Sólo Láscar; en los otros diez volcanes no está medido. Marcas anteriores conservadas: **⚠️ REBAJADA S124: «agotado» ya no aplica.** ⚠️ **Rebajada también por la vía espectral en S138 (AUDIT_S138 C3)**: los ejes que la regla da por agotados se barrieron sobre records producidos con banda 21 primaria (D21) y compuerta `bt > t_bg + 3 K` (D22), las dos divergencias que S137 abrió; «irreducible» vale sólo bajo esa configuración. ⚠️ **Y el número que sostiene el cierre no tiene tasa base, verificado S146 (AUDIT_S146 V-02)**: el «el pipeline encuentra el cráter 90 %» mide presencia de cúmulo, no detección. Con negativos limpios (pasadas donde MIROVA miró y todas sus filas son RUTINA) hay cúmulo con magnitud dentro del inner en **89,1 % de 4.800 pasadas MODIS**, contra **93,7 % de 158** cuando MIROVA alertó (ventana 2026-01-29 a 2026-08-28; después de #535, 86,0 % de 500 negativos y sólo 2 positivos): menos de 5 puntos de contraste, y 144 de esas 158 positivas son de Láscar. En VIIRS sí hay contraste (84,5 contra 62,1 en I-band; 47,5 contra 22,8 en M-band), así que el instrumento funciona y el problema es del número, no de la medición. Consecuencia: destapar la etiqueta destaparía por igual las noches con y sin actividad. **Esta rebaja baja también a A83, A84 y A85**, que citan el «irreducible / agotado» de A82 (A113). La auditoría S114 en que se
  apoya cubrió umbrales, tests, kernel y second-run — **NO la geometría del ROI**.
  S124 mostró que la grilla UTM de MIROVA no está replicada y que
  `geo_utils.get_grid_center()` (escrita en S98 justo para eso) **nunca se cableó**
  (D17). Un eje no auditado ≠ eje agotado. Sigue valiendo todo lo que la regla
  descartó por vía espectral/de magnitud; **NO** sigue valiendo el «no reabrir» si
  alguien llega por la vía geométrica. Texto original:
  **El far→summit MODIS / sobre-detección difusa A69 es FÍSICAMENTE IRREDUCIBLE a 1 km dentro
  del clon literal; a esa resolución el foco sub-píxel débil y el gradiente topográfico difuso son
  el mismo objeto en TODOS los ejes medibles** (S114, cierre exhaustivo de D11-MODIS). La
  re-auditoría por sensor con data fresca dio recall dashboard VIIRS375 99% / VIIRS750 86% / **MODIS
  16%** — pero el "16%" NO es falta de detección (el pipeline encuentra el cráter 90%), es el bug de
  etiquetado A46 far→summit (el `final_hotspot` por MIR absoluto salta a un Salar/valle no-volcánico).
  Se probó y descartó TODO con datos: 8 discriminantes per-record (barrido AUC~0.5), N·σ Tabla 1
  (frente B: no separa, a 5σ apaga Láscar), y los 3 ejes ortogonales — ancla `first_pass_summit`
  (NO ADOPTAR S111), cross-sensor VIIRS-magnitud (AUC 0.88 pero MISSION lo prohíbe), cap de magnitud
  (AUC 0.45) y contexto temporal Method-2 (difuso tan variable como el foco, CV 0.84-1.22). La
  auditoría de fidelidad file:line+adversarial confirmó que **la detección MODIS YA es fiel a Coppola
  2016a** (dual-ROI 5/10, Tests 2∧3 OR, second-run, ETI cuadrático) → el difuso pasa GENUINAMENTE, no
  por bug. **How to apply**: NO reabrir el far→summit MODIS buscando un gate/discriminante/cap
  post-hoc — está agotado (anti-A8). El KILLER recurrente: los focos cat-b reales en nevado
  (Villarrica lava-lake, Chaitén domo) son espectralmente idénticos al difuso a 1 km → cualquier
  umbral que corte el difuso mata cat-b. El recall MODIS lo cubre VIIRS375 (A77: a 1 km el instrumento
  es el equivocado para sub-píxel). Detalle: `docs/AUDIT_S114_PARITY_BY_SENSOR.md` +
  [[project_s114_estado]].

- **A83. ⚠️ REBAJADA S146 en su número, su etiqueta y su alcance** (AUDIT_S146 V-03): el AUC
  **0,859 no tiene script** en el repo, vive sólo en `experiments/_s116_followup/c2_discriminator.json`.
  Su etiqueta positiva es «MIROVA publicó una alerta», y todo lo demás se llamó artefacto, que por
  A54 es en su mayoría señal real no publicada. Re-medido sobre el corpus de hoy con la misma
  población y etiqueta (n = 4.547) el AUC global es **0,762**, y es **paradoja de Simpson**: la sola
  variable «el record es VIIRS 375» da 0,706 contra esa etiqueta, y dentro de un mismo volcán y
  sensor el AUC ponderado cae a **0,554** (11 estratos, varios bajo 0,50). La conclusión práctica
  (no hay un escalar por record) sale **reforzada** bajo esa etiqueta; lo que A83 **no puede** hacer
  es apagar la búsqueda de un discriminante real contra artefacto, porque nunca midió esa pregunta.
  El «agotado» vale sólo contra la etiqueta de MIROVA. Hereda además la rebaja de A82 (A113). El
  texto original se conserva por historia:
  **No existe un discriminante FÍSICO per-record universal que separe el foco débil real
  (cat-b) del artefacto topográfico a resolución gruesa; el único eje que separa es el ESPACIAL**
  (S116, investigación read-only `docs/AUDIT_S116_FOLLOWUP.md`, precursor del A/B de gates intra-radio).
  Sobre 4560 records summit-intra (37% MIROVA-confirmados) se barrieron todos los candidatos físicos:
  el mejor (`test1_k_observed`, energía MIR integrada del Test1) da AUC 0.859 PERO (a) su cut óptimo es
  **régimen-dependiente** (focal ~4-5 K / nevado ~2,8-3,9 K), y (b) cualquier cut **global** que rechace
  ~70% del artefacto nevado **destruye 14-16% del cat-b real**. En régimen nevado el discriminante
  colapsa (AUC 0.762). Mecanismo (A82): a 1 km el foco sub-píxel real y el ruido topográfico difuso son
  el MISMO objeto en energía/NTI/magnitud; solo la posición (espacial/contextual) los separa. **How to
  apply**: (1) NO buscar un escalar físico mágico para gatear cat-b-vs-artefacto — está agotado (anti-A8).
  (2) Un criterio "físico" que SÍ funcione será **régimen-estratificado** = un gate per-volcán disfrazado
  de física, NO más clon-literal que la máscara por distancia (MISSION lo evalúa igual). (3) El A/B de
  cualquier gate de este tipo (ej. intra-radio C2) debe ser **estratificado focal/nevado**, midiendo FN
  sobre cat-b real, no solo FP. (4) `nti_max` plano NO discrimina (A80 refinada: piso compartido).

- **A84. ⚠️ Hereda la rebaja de A82, aplicada S146 (AUDIT_S146 V-02, E-01)**: el «irreducible igual
  que el far→summit» se apoya en A82, y el número que sostenía a A82 no tiene tasa base. Lo que A84
  midió por su cuenta (los `ctx_cluster` de Llaima y Lastarria indistinguibles) sigue en pie y el
  frente A lo reprodujo; lo que queda sin respaldo, y condicionado igual que en A82, es el
  «irreducible» heredado. Texto original:
  **La POSICIÓN within-inner del `ctx_cluster` es irreducible igual que el far→summit (A82); NO
  re-anclar — instance-en-posición de A82/A83** (S117, cierre del backlog #1b con evidencia convergente).
  El sesgo topográfico N del `ctx_cluster` en nevados de señal débil (Llaima A69) NO se puede separar del
  offset within-inner **REAL** (Lastarria, campo fumarólico Lazufre, que el `ctx_cluster` justamente
  conserva) por ningún eje físico: probe read-only S117 (`scratchpad/probe_ctx_cluster_s117.py`) mostró
  que los `ctx_cluster` de Llaima (artefacto) y Lastarria (real) son **indistinguibles** en n_pixels
  (mediana 1, ~83-93% single-pixel) y VRP (~0.04-0.05 MW) — A83. Las dos únicas anclas alternativas YA
  están agotadas: (a) snap-a-vent (`test1_roi`) **destruye el cat-b real** (Lastarria); (b) el `nti_peak`
  es **RUIDO en NTI plano de noches débiles** — S106 ya corrió el A/B vent-vs-nti_peak (brazo B) con
  reproc real y lo **descartó formalmente** (Villarrica offN 884>748 base, **Llaima 2263 m** PEOR; el máximo
  de un campo NTI plano cae aleatorio/lago; `docs/superpowers/specs/2026-06-11-ancla-espacial-honesta-design.md`
  §8). El `ctx_cluster` (modo vent) CONSERVA el Lazufre real (S106: 300/453 records). **How to apply**:
  (1) NO reabrir el re-ancla `ctx_cluster` (anti-A8) — es cosmético (los records ya están bien
  clasificados *summit*; el sesgo es solo de posición dentro del inner). (2) Antes de cualquier
  reproc de ancla/posición, revisar el A/B vent-vs-nti_peak de S106 — ya está hecho (A50: la respuesta
  estaba en el repo; casi re-corrí el mismo experimento). (3) El `ctx_cluster` arrastra el sesgo porque
  es el `primary_cluster` (todos los paths del hot_mask), no solo Tests 2/3 — pero quitarlo o snapearlo
  rompe Lastarria.

- **A85.** ⚠️ **S153 (tarea 1.23 bis, `experiments/_s153_deriva_123bis/`, verificador limpio CONFIRMADO)**: lo de
  abajo de que «la recaptura extra-radio volvió 4-6×» vale sólo para records escritos DESPUÉS del flip del
  2026-07-01. Los records MODIS observados de enero a junio de 2026 (3.231, 10 volcanes) quedaron escritos con los dos
  gates intra-radio encendidos (#226 y #229 del 2026-05-28 a #474) y nunca se reprocesaron; el 2025 lo escribió el
  backfill S120 después del flip. Toda serie o A/B MODIS que cruce esas fronteras mezcla dos detectores (A104). En la
  muestra de 250 cambian 5 publicaciones, ninguna protegida; VIIRS SIN VERIFICAR.
  ⚠️ **S151 (`docs/audit_s150/meta/VERIFICADOR_DOCUMENTOS.md` P4)**: esta regla habla de
  cercas alrededor de la selección, no de la regla de selección, y en eso sigue en pie. Pero bajo la
  regla de la anomalía MAYOR (decidida por Nicolás el 2026-10-09, A/B `vent_anchored` contra `vrp_max`
  pendiente, `docs/AUDIT_S150.md` §8) un cúmulo lejano más fuerte que gana no es robo, es fidelidad a
  MIROVA: «0 robos» deja de ser la vara de ese A/B. Marca de S146 conservada:
  **⚠️ Hereda la rebaja de A82, aplicada S146 (AUDIT_S146 V-02, E-01)**, y su «0 robos en 214
  noches focales» quedó observado por el auditor B (hallazgo B-03, sólo leído, sin pasar por el
  verificador): la población de 214 incluye noches donde el robo es imposible. La lección de método
  (medir el daño antes de cercar) no cambia. Texto original:
  **La selección de cluster vent-anchored es robusta a píxeles extra-radio; una cerca
  geométrica que "protege" la selección es carga sin beneficio — medir el robo real ANTES de
  cercar** (S118, A/B run 28312968093 + flip PR #474 + post-flip verde S119). Con las cercas
  intra-radio S84/S85 apagadas, la recaptura extra-radio volvió 4-6× al dato persistido y aun
  así hubo **0 robos de cluster en 214 noches focales MIROVA-confirmadas** — el cráter conserva
  el cluster primario por sí solo (el anclaje al vent ya hace ese trabajo). El costo real fue
  solo cola inflada 0.5-1.3% (mayormente far, filtrada por el frontend). **How to apply**:
  (1) ante la tentación de agregar una cerca/gate geométrico "protector", primero medir con A/B
  reproc + criterio pre-registrado espacial (robo de cluster, A61/A66) si el daño que la cerca
  evitaría EXISTE; (2) si el A/B da 0 daño, la cerca es anti-patrón A55 (carga que puede
  destruir cat-b) y no se implementa; (3) el criterio de la decisión es binario clon-literal
  ON/OFF uniforme — per-régimen/per-volcán está EXCLUIDO por MISSION l.77 (trap S99).

- **A86. Anclar "hoy" a la hora del SERVIDOR en sesiones largas** (S123). Una sesión puede
  abarcar días; la memoria de la sesión no es un reloj. En S123 razoné 8 días con la fecha
  del 09-ago porque seguí tratando timestamps leídos al principio como si fueran de ahora:
  reporté "NRT verde hace 5 días" cuando eran 13. **How to apply**: antes de afirmar "hoy",
  "hace N días" o "reciente", pedir la hora al servidor (`gh api -i <repo>` → header `Date`).
  Un timestamp leído hace 20 mensajes no es "ahora".

- **A87. ⚠️ El EJEMPLO quedó SIN VERIFICAR, S146** (sospecha S-1 del verificador de la Fase 0,
  seguida acá). El «482 píxeles del path BT ... en agosto» **no puede ser `diag_n_bt_path`**: ese
  contador vale 0 en los 6.626 records de `data/mirova_equivalent/Villarrica.json` (barrido mes a
  mes de abril a septiembre de 2026, y también por sensor en los 8), y el verificador de la Fase 1
  lo midió en 0 en los 60.112 records de toda la historia del corpus
  (`docs/audit_s146/FASE1_VERIFICADOR.md` §4); el flag `ENABLE_BT_PATH_HOT` está apagado desde el
  2026-05-13. Busqué además **todos** los campos numéricos de ese archivo, en agregado, en la
  ventana del 1 al 9 de agosto y por sensor, y **ninguno** reproduce «≈482 en agosto contra 0 en
  abril-mayo» (el único que se acerca en agosto, `discarded_max_cluster_pixels` con 492, vale 420
  en abril-mayo, no 0). Las medianas tampoco: `pc.vrp_mw` da 0,093 y 0,144 en abril y mayo contra
  0,223 en agosto, no 0,060 contra 2,107. El número viene de `docs/AUDIT_S123.md:174` y de
  `tasks/BLOQUE_ARRANQUE_S124.md:43`, que no dicen qué campo midieron ni con qué script. **No está
  refutado, está SIN VERIFICAR**: o el corpus se reprocesó desde S123, o el «path BT» de esa frase
  nombra otro contador. **No usar A87 como evidencia de que el camino de BT decide** (choca con
  D31, donde ese camino está apagado). La LECCIÓN DE MÉTODO vale entera; el ejemplo no se
  reproduce hoy. Texto original conservado por historia:
  **Un flag que se apaga NO prueba que el problema se fue** (S123). El auto-audit dejó
  de marcar Villarrica (antes 7.70×) porque la magnitud sólo se evalúa en noches donde MIROVA
  también publicó, y ese `n` es chico. El mecanismo seguía vivo: 482 píxeles del path BT y
  2.107 MW medianos en agosto contra 0 y 0.060 en abril-mayo. **How to apply**: antes de
  cerrar un hallazgo porque la métrica volvió a banda, verificar el **mecanismo** directamente
  en los records (serie mensual del diagnóstico relevante). Las métricas con ventana rodante y
  `n` chico dejan de señalar fenómenos que persisten. *(S125: esta regla es la que habría
  atrapado el cierre obsoleto de A69 — el rediseño citado como desenlace está flag-OFF.)*

- **A88. Data que pasa a alimentar el frontend deja de ser descartable en el mismo PR** (S123).
  Un archivo que un PR convierte en insumo del dashboard no puede seguir tratándose como
  artefacto temporal borrable en ese mismo PR.

  *(A86-A88 nacieron en S123 y vivían **sólo** en la memoria del agente pese a estar declaradas
  vinculantes en `MEMORY.md`; se incorporaron al archivo en S125 — hallazgo B5 de
  `docs/AUDIT_S125_PROFUNDA.md`.)*

- **A89. «No aparece en ningún lado» casi nunca significa que no esté: el nombre en el
  punto de uso no es el nombre en la definición** (S127, sub-patrón dominante de la
  técnica T9). Buscar un identificador y no encontrarlo **no da error — da cero**, y el
  cero se lee como ausencia. En una sola sesión apareció **cinco veces**, en tres formas:

  | forma | ejemplo | el falso negativo que produjo |
  |---|---|---|
  | el parámetro no se llama como la clave | `local_kernel_bg_compatible` (firma) vs `local_kernel_bg` (YAML), con `run_pipeline.py:263` (262 hasta S190, 244 hasta S161) de puente | «el kernel no corre en producción» — corre en 5 de los 11 Tier A |
  | la clave se lee de otra sección | `enable_utm_regrid` escrito en la raíz, leído de `thresholds:` (S124) | el flag arrancaba siempre apagado; su A/B habría corrido 4 brazos idénticos |
  | la llamada es calificada o renombrada | `store.append_record(`, `from pipeline.vrptir import vrp_tir_mw as _aveni_vrp_tir_mw` | «nadie la llama» sobre funciones que corren en cada granule |

  **How to apply**: antes de escribir «esto no se usa / no está puesto en ningún perfil»,
  trazá **cómo lo lee el código** (A6) — el caller, el `.get()`, el import— y no cómo se
  llama donde está definido. Un `grep` del nombre de la definición es justamente el
  instrumento que no sirve para esa pregunta. Para flags: leer `pipeline.profile`, nunca
  el YAML.

  **El corolario incómodo**: las cinco veces el error fue de quien estaba **auditando**,
  no de quien escribió el código — y dos de esas veces el texto correcto ya estaba en el
  repo (el docstring de `process_viirs_mod.py:467` (era 466 hasta S162, cuando la vía «código MIROVA» agregó una línea de import, 465 hasta S149, 439 tras la 8b de S140, 438 antes, 436 hasta S135, 416 en S131 y 409 antes) nombraba los 5 volcanes opt-in desde
  S72). La técnica se equivoca en la misma dirección que el defecto que busca, así que un
  hallazgo de la forma «esto está muerto» exige verificación cruzada antes de reportarse.
  Detalle: `docs/AUDIT_S127.md` + T9 en `docs/PROTOCOLO_AUDITORIA_PROFUNDA.md`.

- **A90. Un conteo absoluto sobre un corpus vivo no es comparable consigo mismo entre sesiones,
  y falla EN SILENCIO** (S130, tercera aparición del mismo problema). Nadie recibe un error: sólo
  un número distinto, que se lee como hallazgo. Los tres casos, todos del mismo proyecto:

  | número | parecía | era |
  |---|---|---|
  | far→summit 2.527 → **9.196** | el pipeline empeoró 3,6× | S120 metió el backfill de 2025 y triplicó el denominador; la tasa está plana en 15-17 % desde feb-2025 |
  | `flags_true` 17 → **28** | flags nuevos encendidos | dos denominadores distintos (los escritos en el YAML vs todos los que evalúan True) |
  | `recall_v750_dash` 84,55 → **85,06** | deriva | dos ventanas distintas (toda la data vs 2026) |

  **How to apply**: cuando el número cuente elementos de un corpus que crece —records, detecciones,
  píxeles, papers— registrar la **proporción** además del total, o pegarle la **ventana temporal**
  al conteo. Y antes de tratar como hallazgo la diferencia entre un número de hoy y uno de un
  informe viejo, **reconstruir el corpus que ese informe pudo ver** — en S130 eso convirtió una
  discrepancia "bloqueante" en una nota al pie, en el tiempo de correr un script. El corpus puede
  crecer **hacia atrás** (backfill histórico), que es el caso que menos se sospecha.

  Es el mismo modo de olvido que persigue `scripts/libro_de_cuentas.py`, y por eso ese registro
  exige la **definición DENTRO de la afirmación**: sin denominador, una afirmación numérica no es
  una afirmación. Detalle: `docs/s130/A81_DISCREPANCIA_RESUELTA.md`.

- **A92. Un guard que verifica por SUBCADENA da falso verde cuando el nombre viejo queda
  dentro del nuevo** (S133, encontrado sobre mi propio cambio). Al envolver
  `viirs_pixel_areas` en `resolve_viirs_pixel_areas`, el tripwire de S103 que vigila
  justamente ese cableado siguió en verde: comprobaba `assert "viirs_pixel_areas(" in src`
  y el nombre viejo es subcadena del nuevo. La llamada directa ya no existía y el test no se
  enteró. Un guard que pasa por coincidencia de texto es **peor que no tenerlo**, porque da
  permiso justo para el cambio que debería frenar.
  - **How to apply**: (a) al renombrar o envolver una función vigilada, revisar si el nombre
    viejo queda dentro del nuevo, y si queda, exigir frontera de palabra
    (`re.search(r"(?<![A-Za-z0-9_])" + re.escape(token) + r"\s*\(", src)`); (b) no arreglar
    sólo el caso encontrado — barrer la familia con
    `experiments/_s133/auditar_guards_por_subcadena.py`, que cruza todos los `assert "X" in
    src` de la suite contra los identificadores reales de `pipeline/`. En S133 dio 2
    candidatos (ninguno roto aún) y tras endurecerlos da 0 (⚠️ S138: volvió a dar **1**, el guard de la conectiva de S136 `assert "min(" in src`, satisfecho por `min_bg_pixels` y por recortes de bounding box; endurecido en S138 a la expresión real `combinar = max if use_prose_branch else min`). Volver a correrlo al agregar
    guards. (c) Los flags con sufijo por sensor son la forma más común de la trampa acá:
    `ENABLE_LOCAL_CLUSTER_MAGNITUDE` es prefijo de `..._VIIRS375`.
  - **Lo que el barrido NO cubre**, para que nadie lo tome por garantía: sólo mira asserts de
    subcadena sobre código fuente. Un guard puede pasar por la razón equivocada de otras
    maneras — comparar NaN con `!=` (S132), medir sobre una ventana que no contiene el
    fenómeno (A87), engancharse con el texto de una leyenda (S132). Las tres ya pasaron acá.
    La familia general es «el instrumento mide otra cosa que la que dice medir», y no hay un
    script que la cierre entera.

- **A93. Un radio no es una posición; una fracción de «verdes» no es una ventana; un pareo no es
  el conjunto que dice contar** (S134, cinco enunciados refutados por los verificadores, cuatro
  de instrumento). El CSV de MIROVA trae `Distancia_km` **sin acimut**: comparar su radio con el
  nuestro re-anclado dio «0,21 km de separación» cuando la cota superior real era 15,6 km (PCC) —
  la diferencia de dos radios es una cota inferior de la distancia entre puntos, no la distancia.
  Un auditor leyó «24/24 jobs verdes» como «universo completo» sin mirar la ventana de fechas de
  los datos (era el chunk 1, abril-mayo). Otro contó pares TIF+record y los reportó como
  «ALERTAS de MIROVA» (Villarrica 3 → 15). Otro transcribió una ventana horaria («17:24-18:24»)
  que su propia salida contradecía en 14 de 59 casos. Ninguno cambió un veredicto; **todos habrían
  quedado escritos como hechos sin un verificador con contexto limpio**, que además aportó 14
  hallazgos propios (el mayor: la pata de magnitud de `keep_peak`, D19).
  - **How to apply**: (a) antes de comparar dos «distancias», preguntar desde qué punto y en qué
    espacio mide cada una (escalar vs 2D; A3, A13, D15); (b) todo conteo de un run/artefacto lleva
    la ventana temporal de los DATOS, no del job (A90); (c) un número que nombra un conjunto
    («alertas», «pasadas», «records») debe salir de la definición de ese conjunto, no de un pareo
    intermedio; (d) el que verifica no es el que encontró, recibe sólo título + ruta + script, y
    enumera los caminos por los que la afirmación podría estar mal — en S134 encontró algo propio
    en 4 de 4 frentes. Detalle: `docs/AUDIT_S134.md` §5.5.

- **A94. Un caso de referencia solido justifica INVESTIGAR un mecanismo, no PRIORIZARLO; y el
  agregado se cuenta en la unidad en que el operador lo vive** (S136, error propio corregido en la
  misma sesion). Propuse el bug de la etiqueta `far` como "lo mas rentable" del frente apoyado en el
  caso A6 del Apendice A de Coppola, donde el propio autor publica que ahi se detecta y donde
  verificamos que detectamos el crater y la etiqueta lo esconde del dashboard. El caso era real y el
  mecanismo tambien. Medido el agregado, el fix rinde **una noche util sobre 946** (recall del gate
  94,8 % a 95,2 %), y de las 4 noches que destaparia **3 son el artefacto de NdC** que S113 ya dijo no
  destapar.
  - **Por que**: un caso de referencia prueba que el mecanismo EXISTE, lo que justifica ir a mirarlo,
    pero no dice nada de su TAMANO, y la prioridad se decide por tamano. Saltar de "esta demostrado
    que pasa" a "es lo mas rentable" convierte una prueba de existencia en una estimacion de impacto,
    que es otro tipo de afirmacion y que nadie habia medido.
  - **How to apply**: (a) de un caso de referencia se concluye "vale investigarlo", nunca un orden de
    prioridad; (b) el impacto de cada frente se mide en la unidad en que el operador lo vive, que para
    recall de alerta volcanica es la **noche** y no el record (un record oculto no es una alerta
    perdida si otra pasada de la misma noche si se publica: en records el bug afecta ~9.350 casos y
    parece enorme, en noches afecta 4); (c) si el agregado desmiente la prioridad, decirlo y corregir
    el orden. Es el error de unidades de A90 y A93 aplicado a **la eleccion de que hacer**, no a un
    numero reportado.

- **A95. Un corolario que cierra frentes hereda las premisas de la lectura con que se derivo; si esa
  lectura se refuta en la misma sesion, el cierre cae con ella** (S137, dos casos el mismo dia). S136
  midio que la conectiva `min` no reproduce a MIROVA (3 de 3 negativos del Apendice A con falso
  positivo) y en la misma sesion cerro tres frentes (pool de mu y sigma, retiro de los Test 1, C2) con
  el corolario "el piso manda, luego sigma es irrelevante", que solo vale bajo `min`. Y esta misma
  seccion de reglas decia "NO quedan gaps de fidelidad literal" mientras faltaban la banda primaria,
  el remuestreo, el bow tie y una compuerta de temperatura que el paper no tiene: la auditoria en que
  se apoyaba (S114) nunca miro los pasos previos a los Tests.
  - **How to apply**: (a) ante toda afirmacion "cerrado / agotado / no reabrir / fiel", preguntar
    bajo QUE lectura del paper vale y comprobar esa lectura en el PDF **renderizando la pagina a imagen** (`page.get_pixmap(dpi=200)` con PyMuPDF y mirarla): la capa de TEXTO de PyMuPDF corrompe los operadores y símbolos igual que el `.txt` (verificado S138: p. 21 da `,20.93` donde el papel dice `< -0.93`; S139: `>` sale como punto y `=` como `¼`, ver `docs/audit_s139/LECTURA_PDF_TABLAS_FIGURAS.md` l. 32 y 77), nunca en docs previos; (b) un cierre que
    se apoya en una auditoria vale lo que cubrio esa auditoria (A82 ya cayo asi en S124); (c) si un
    frente se cerro "sin necesidad de A/B", ese es el primero que hay que revisar, porque no tiene
    medicion detras. Las afirmaciones de cierre apagan trabajo futuro: cuando una esta mal, cuesta
    sesiones enteras. Es el eje 1 de `docs/PLAN_AUDITORIA_S138.md`.

- **A96. `git stash pop` reaplica el stash MAS RECIENTE de la lista, que puede ser ajeno; y `git
  cherry` da falsos "sin integrar" con squash merges** (S137, regla general del workspace). Con el
  arbol limpio, `git stash -u` no crea entrada, y el `pop` siguiente reaplico "WIP audit fresh" de
  S78 sobre `data/mirova_equivalent/Tupungatito.json` (conflicto) y un CSV de audit. Se restauro con
  `git checkout HEAD -- <rutas>`; el stash sigue guardado. Y `git cherry main origin/s137-*` marco
  como pendientes dos ramas ya integradas por squash (el squash cambia el patch id).
  - **How to apply**: nunca `stash pop` sin mirar `git stash list`; para llevar cambios a una rama
    nueva, `git checkout -b X origin/main` directo (los cambios sin commitear viajan solos si no
    chocan). Integracion de ramas: verificar por contenido (`git diff <rama> main -- <archivos>`),
    no por identificador. Los 4 stashes de S72 a S78 no son de ninguna sesion viva: no tocarlos sin
    tag defensivo (A38).

- **A97. Atribuir un mecanismo simulando la etapa siguiente, con el predicado literal del operador**
  (S138): "publicamos" es el predicado del dashboard ejecutado con node, nunca uno reconstruido a mano.
- **A98. La brecha de paridad es SOBRE-PUBLICACIÓN, no recall** (S139): 874 de 877 noches con alerta
  detectadas; toda métrica nueva lleva negativos limpios (pasadas donde MIROVA miró y no vio nada).
- **A99. Magnitud ~0,7 = conteo de píxeles × fondo de anillo más tibio** (S139): a igual conteo la razón
  es 0,995; el déficit es de selección (vecinos tibios que MIROVA suma), no de fórmula ni calibración.
  ⚠️ **La frase que resume la regla quedó rebajada S146 (AUDIT_S146 V-12)**: ese 0,995 es el producto
  de **dos factores opuestos** (píxel caliente 1,140 y fondo 0,873 sobre n = 342 pares), y además
  **compensa entre volcanes**, de **0,66 en Copahue a 1,39 en Villarrica** (n = 8; el extremo con
  muestra es Planchón Peteroa, 1,33 con 63, y el pareo es contra el OSF de 2025, anterior a #535),
  con sólo **156 de 342**
  pares entre 0,8 y 1,25. El subconjunto es el 23 % de los pares y está sesgado a lo simple (233 de
  343 son de un solo píxel). A igual selección **no coincidimos**: discrepamos 14 % en un sentido y
  13 % en el otro. Que el problema no esté en la fórmula sigue apoyado por otro script, pero **A99 ya
  no puede apagar la búsqueda en k, área, banda o Planck**.
- **A100.** ⚠️ **S160 (hallazgo 281, `experiments/_s160_audit/v4/INFORME.md` §3)**: desde #883 el cero de la marca
  S157 vale para todo el histórico: 0 records con `final_hotspot_source` `test1` o `test1_roi` entre los 74.811 de
  main `d516b9d8c` (`experiments/_s160_audit/f4/mis_conteos_salida.txt` §1; V4 lo re-corrió con salida idéntica).
  ⚠️ **S157**: con K el `keep_peak` de esta regla (el del filtro contextual del Test 1, D10 y D19) no actúa, porque sólo corre sobre records con
  `final_hotspot_source == "test1"` y el Test 1 integrado está apagado (D10, D30; 0 de 3.687 records con esa fuente
  desde la observación del 2026-09-18, `experiments/_s155_audit/frente_1_verif/v_fuente_hotspot_k.txt`). El «nunca
  apagarlo solo» vale para el detector anterior. El keep-peak focal de MODIS y VIIRS 750 (`FOCAL_CLUSTER_KEEP_PEAK`,
  `pipeline/process_modis.py:1356`, donde la llamada lo pasa como `keep_peak=`; la cita decía 1172 y ya estaba corrida antes de S165, V16503-03) es otro mecanismo y sigue corriendo. **A100. `keep_peak` daba paridad por accidente** con un píxel a ~3 km del cráter (S139): nunca apagarlo solo.
- **A101. Las citas `file:line` se remapean por contenido** (`difflib` contra `origin/main`, sólo bloques
  idénticos), nunca por aritmética ni en citas históricas deliberadas como A6 y A49 (S141).
- **A102. Al corregir una función, buscar también las copias en línea de su lógica** (S141): el detector
  NRT se arregló en S133 y la expresión vieja siguió un mes en los tres procesadores.
- **A103. Toda pérdida de vecinos tibios está en la DETECCIÓN, no en el ensamblado** (S141):
  `cluster_hotspots` une componentes 8-conexas, así que un vecino alertado que toca al centro siempre entra.
  S142 lo precisó: en la ruta contextual falla el dETI (52 de 52) y en la del Test 1 la compuerta de BT
  (18 de 18), con el piso C1 = 0,003 como umbral efectivo en los 70.
- **A104. Una métrica con ventana que cruza #535 (2026-08-28 23:00 UTC) mezcla dos regímenes** (S141/S142):
  la máscara de nube de 260 K dejaba sin fondo las pasadas de invierno y eso se leía como precisión. VIIRS 375
  publica en negativos limpios 62,1 % antes y 87,1 % después de #571. Medir siempre por tramo.
- **A105. El OSF v2.5 NO está supervisado a mano** (Coppola et al. 2026, Scientific Data, p. 7, sección
  "Data aggregation", 3.er párrafo): clase automática DBSCAN y umbrales VRP por sensor (Tabla 1, p. 8). La
  supervisión manual de Coppola 2023 §2.5 es de la base v.1. El OSF es filtrado: sus conteos no valen para el NRT.
- **A106. Los GeoTIFF VIIRS 375 de MIROVA son UTM nativo de 375 m sólo desde el 2026-09-14** (S141): sólo esos
  dan la celda exacta. En `mirova-tif-archive` la hora del nombre puede no ser la de la pasada (S142: dos TIF
  rotulados de madrugada eran escenas diurnas escritas 17 h después); leer la hora de adquisición del TIF.
  ⚠️ **Corregida S144, leyendo el CRS de cada archivo con rasterio**: la grilla UTM duró **sólo ocho
  adquisiciones, del 2026-09-14 06:36 al 2026-09-15 06:24**. Desde la tarde del 15-sep MIROVA volvió a
  EPSG:4326. Los TIF geográficos (~375 m, desde mayo) no sirven para contar celdas, pero pueden servir
  para ubicar un objeto a km del cráter si su georreferencia se verifica antes. Y MIROVA a veces vuelve a
  servir una imagen vieja bajo una hora nueva (md5 repetido): no cuentes esa imagen como la de la pasada.
  Detalle: `experiments/_s144_conteo_tif/README.md`.
- **A107. Una cota de distancia escalar no identifica el objeto** (S143): en el A/B D22/D25 el control
  "coincidía" con MIROVA en 5 noches por un píxel de `keep_peak` a 2,2-2,8 km que caía por azar en su
  radio (`Distancia_km` no trae acimut, A93). Una cota sobre radios sirve para descartar lo distinto,
  no para decidir que es lo mismo; eso pide dirección (TIF UTM de MIROVA, A106).
- **A108. Un run 100 % verde no prueba cobertura pareja** (S143): 54 de 54 jobs verdes en cada tramo y
  3 de 108 quedaron con pasadas de menos por cortes de NASA (`SEARCH_CMR_TIMEOUT`, A64). Contar las
  pasadas de cada brazo contra el control ANTES de mirar el veredicto
  (`experiments/_s143_evaluador/bajar_tramos.py --estricto`) y repetir el job corto sobre el mismo código.
- **A109. Medir una detección contra un dato derivado del MISMO gránulo la infla por selección: es la
  maldición del ganador** (S144, medido). Nuestro detector conserva el píxel porque fue el exceso local
  más alto de ese gránulo VIIRS, y el GeoTIFF que MIROVA publica de esa pasada sale del **mismo**
  gránulo. Preguntarle a esa imagen "¿hay algo ahí?" devuelve en parte lo que nuestro propio detector
  puso, sea lava, borde de nube o ruido del detector: medido, el mismo contraste da **+0,1214 con la
  imagen propia y +0,0786 con la de otra pasada de la misma noche**. **How to apply**: cuando compares
  nuestra detección contra un producto externo, preguntá primero si ese producto deriva del mismo
  gránulo que usó nuestro detector. Si deriva, la comparación no es independiente; el arreglo barato es
  medir sobre **otra pasada de la misma noche** (gránulo distinto, mismo estado del volcán), con
  separación de 45 a 120 min: debajo de 45 el residuo todavía vale +0,047 porque la nube dura.
  Detalle y nulos: `docs/CIERRE_FRENTE_KEEP_PEAK_S144.md` §3.

- **A110. Un control se valida midiendo su nulo, no razonándolo; cuatro controles "obvios" fallaron
  seguidos** (S144, siete rondas de verificador con contexto limpio). Los cuatro parecían correctos por
  argumento y los cuatro estaban rotos, cada uno de una forma distinta:
  - **el punto reflejado** a través del cráter mide **textura del flanco**, no calor: nulo +0,1014
    [+0,018, +0,197] sin nada que detectar, porque el estadístico es un máximo sobre un disco y el
    flanco donde vive la detección es más rugoso (la celda exacta sí es simétrica: -0,0023);
  - **el mismo punto en otras noches** es ciego por construcción a las fuentes **permanentes**, que son
    justo la categoría b que A54 pide no destruir;
  - **el intercambio de roles** (tomar una referencia como observado) **atenúa el sesgo exactamente
    cinco veces** con 5 referencias: habría certificado como limpio un instrumento ya refutado;
  - **el estrato hermano** (mismas detecciones, otra etiqueta del sistema externo) **no es un nivel de
    instrumento**: contiene la señal, y restarlo hacía inalcanzable el positivo (+0,0120 = -0,0355 de
    suelo + 0,0476 de efecto del sitio).
  **How to apply**: (a) todo control lleva su nulo **medido** sobre datos donde no hay nada que
  detectar, antes de usarlo; (b) desconfiá de cualquier control cuyo nulo no se pueda medir; (c) el
  control bueno es el que se **cancela por construcción** (comparar dos puntos sorteados en el mismo
  ráster da cero por simetría, y eso se comprueba); (d) un control que pasa en verde sobre un
  instrumento ya refutado es la prueba de que el control está roto, y conviene tener ese caso de prueba
  a mano.

- **A111. Un cierre apaga trabajo futuro, y hereda las premisas de la lectura con que se derivó**
  (S145, refuerzo de A95 con censo). Cuatro cayeron el mismo día, los cuatro porque la medición era
  más estrecha que el enunciado: **D26** («efecto nulo bajo `min`») se apoyaba en un script que lee
  sólo el dNTI, midió el Test 2 y habló de los dos (el sigma gobierna en 58,7 % de V375 y 75,0 % de
  V750); **D13** titulaba «el 31 % de la MAGNITUD» y ese 31 % era fracción de **records** (en
  magnitud, 70,7 %); el informe de **S137** dejó una hipótesis sin verificar porque «la batería
  guarda distancias pero no posiciones» cuando cada pasada guarda `pc_lat`/`pc_lon`; y el
  orquestador afirmó que `pc.classification` no existe cuando la capacidad existe como `geo_class`
  (40.901 de 62.880 records). El cuarto lo cometió **quien estaba auditando los otros tres**. Y el
  daño encadena: D11 estaba «cerrada» apoyada en D21 y D22, bloqueadas por un criterio que resultó
  estar mal, así que un cierre falso apagaba tres frentes.
  - **How to apply**: (a) un cierre que no cita script, run, PR, paper, documento ni
    `archivo:línea` **no es un cierre, es una creencia** (censo S145: 50 de 89 son así); (b) si cita
    un script, correrlo y comprobar que **mide lo que la afirmación dice**; (c) si cita un número,
    preguntar qué numerador, qué denominador y qué ventana; (d) el que se derivó «sin necesidad de
    A/B» es el primero a revisar, porque no tiene medición detrás; (e) **sin respaldo citable no es
    lo mismo que refutado**: la salida honesta es SIN EVIDENCIA. Instrumento:
    `experiments/_s145_censo_cierres/censo.py` (declara su límite: busca por palabras clave, es un
    piso). Plan: `docs/PLAN_AUDITORIA_S146.md`.

- **A112. Una suite corriendo en segundo plano mientras editas no mide lo que dice medir** (S145,
  regla general del workspace). La línea base salió con 3 fallas, una en un test sobre el archivo
  que yo estaba editando; re-corrida **sin tocar nada**, las 3 eran **otras tres**, justo las que el
  plan predecía. pytest colecta al inicio pero lee cada archivo cuando le toca, así que un archivo
  editado a mitad de corrida se lee en un estado que **nunca existió como conjunto**. No da error:
  da un número plausible. Mismo modo de falla que A90 y A104, el instrumento mide otra cosa y falla
  en silencio.
  - **How to apply**: una línea base se corre sobre un **árbol quieto**; si fue en segundo plano, no
    tocar ningún archivo hasta que termine. Si hubo edición, el resultado **no es línea base**: se
    descarta, no se interpreta. A A50 (verificar contra `origin/main` antes de decir
    «pre-existente») se le suma: comprobar que la corrida fue sobre un árbol quieto. El síntoma que
    delata es que las fallas **cambian de identidad** entre dos corridas del mismo estado. Vale para
    linters, builds y auditores automáticos.

- **A113. Una rebaja se propaga a los hijos en el mismo PR: mientras el texto viejo siga sin marca
  donde se lee primero, el cierre sigue vivo** (S146, hallazgo central de la auditoría). El proyecto
  ya sabía que varios cierres habían caído, y aun así `docs/MISSION.md`, que es la puerta que toda
  sesión lee antes de tocar el pipeline, seguía dando D9 por resuelta, D11 por «irreducible, todos
  los ejes agotados», el GAP #A por «no reabrir» y NEW-8 por gap abierto cuando corre en producción
  desde S72. La rebaja de A82 se había anotado en A82 y no había bajado a A83, A84, A85, D13, D18 ni
  a la frase de D19 que la citan. El defecto dominante de los 89 cierres auditados **no fue falta de
  evidencia** (de los 50 «sin respaldo» del censo S145, 27 se verifican, 5 en parte, 1 queda sin
  evidencia, 7 se refutan y
  10 no eran cierres): fue **falta de propagación**. Y el daño encadena, porque un cierre falso apaga
  los frentes que cuelgan de él.
  - **How to apply**: (a) cuando rebajes, refutes o matices una afirmación, en el **mismo PR** busca
    quién la cita (`grep` del número, de la frase y del ID) y marca cada hijo, aunque el hijo esté en
    otro archivo; (b) la marca va **al inicio del pasaje**, con el símbolo de advertencia, qué parte
    cayó, en qué sesión y el puntero a la evidencia, y **conserva el texto viejo como historia**: se
    degrada, no se borra; (c) el orden de prioridad es por **dónde se lee primero**, o sea
    `docs/MISSION.md` y `CLAUDE.md` antes que el informe de la sesión, porque son los que cada sesión
    hereda; (d) un encabezado que contradice a su propio cuerpo más abajo cuenta como texto sin
    marcar. Es A95 vista desde el otro lado: A95 dice que un cierre hereda las premisas de su
    lectura, A113 dice que la corrección tiene que heredarse también. Detalle: `docs/AUDIT_S146.md`
    §2 y §8, `docs/audit_s146/FRENTE_E_GRAFO_DE_CIERRES.md`.

- **A114. Una palanca que satura la métrica esconde todas las demás, y un A/B corrido bajo esa
  saturación no midió nada** (S147, regla general del workspace). Con el Test 1 integrado encendido,
  la publicación en negativos limpios de VIIRS 375 es **80 a 92 % en cualquier estrato**: por zona
  del barrido, por temperatura del fondo, por lo que sea. Al sacarlo aparece estructura que siempre
  estuvo ahí (18,6 / 25,0 / 38,1 % del nadir al borde; 12,2 / 27,9 / 42,0 % del fondo tibio al
  frío; 57 % en la celda borde con fondo frío contra 9 % en nadir con fondo tibio). El daño concreto:
  S130 corrió el A/B de la caja de 5 × 5 km (D18) con el Test 1 encendido, encontró que
  «redistribuye, no recorta» y la cerró como NO ADOPTAR. No podía encontrar otra cosa: el Test 1
  publica por su cuenta sin mirar los umbrales contextuales. Es A95 y A111 por otra puerta.
  - **How to apply**: (a) antes de medir el efecto de una palanca, estratificar la métrica por dos o
    tres variables físicas y mirar si **varía**; si da casi lo mismo en todos los estratos, algo la
    está saturando y hay que sacarlo primero; (b) al leer un cierre viejo del tipo «sin beneficio» o
    «inerte», preguntar qué otra cosa estaba encendida ese día; (c) el brazo de control de un A/B
    debe ser el régimen donde la palanca **puede** actuar, no necesariamente producción.
    Instrumento: `experiments/_s147_residual/estructura_del_residual.py`.

- **A115. Si un criterio necesita un umbral, se le pregunta a la referencia antes de inventarlo: el
  objetivo del proyecto ordena la decisión** (S147, error propio corregido; regla general).
  Agregué al evaluador un criterio de posición del cúmulo (C7) con un umbral inventado, cero cúmulos
  movidos más de 500 m, y se lo llevé a Nicolás como una decisión de gusto (cuánto movimiento
  tolerar). Tenía la referencia de MIROVA congelada en el mismo directorio. Medido contra ella, el
  criterio dispara en **94 de 96 casos fuera del universo que MIROVA puede arbitrar**, o sea que no
  sirve para la réplica; y al mirarlo así apareció algo mejor que el criterio (la estabilidad del
  cúmulo: 1,3 % donde MIROVA alertó contra 22,8 % donde no vio nada, con el confusor de magnitud
  controlado).
  - **How to apply**: para `mirova_equivalent` toda decisión se mide contra la base de datos de
    MIROVA (CSV del scraper, OSF, TIF), no se elige; para `experimental` MIROVA **no puede** ser la
    vara, porque se busca lo que ella no publica, y la validación va contra actividad conocida de
    OVDAS y SWIR de alta resolución. O sea que los dos perfiles no necesitan los mismos criterios
    con distinto umbral: **necesitan criterios distintos**. Si te descubres preguntándole al dueño
    «cuánto toleras», primero revisa si el dato ya lo contesta.

- **A116. Medir el efecto antes de llamarlo arreglo, y medir el nulo antes de creerle a un cero**
  (S147, tres casos el mismo día; refuerza S126 y A110). (1) El plan daba por verificado que
  `diario.html` graficaba lo que `index.html` oculta: cierto en la forma (0 usos de
  `isValidDetection` contra 18) y **falso en el efecto**, porque cambia 0 de 4.448 records: las dos
  condiciones dependen del mismo número. Quedó como guarda de coherencia, dicho en voz alta.
  (2) El nulo estructural del evaluador del A/B acusaba al brazo C de inventar 392 publicaciones
  que **el control también publica**; y peor, le daba verde al brazo B no por no inventar sino
  porque apaga el camino que las hace publicar: el único brazo al que el nulo le funcionaba era
  aquel para el que la pregunta no aplicaba. (3) Mi propia columna «en riesgo» daba cero en todas
  las filas porque pedía una condición que el predicado del tablero hace imposible.
  - **How to apply**: un cambio se declara arreglo cuando se midió **cuántos casos mueve**; un cero
    se acepta cuando se mostró que el instrumento **puede** dar distinto de cero sobre esos datos; y
    un nulo se valida corriéndolo sobre el control contra sí mismo y sobre un caso que deba fallar.

- **A117. Un perfil derivado se vigila por DIRECCIÓN, no por valor** (S147). El perfil `experimental`
  existe para ver más que el operacional, y su única diferencia eran tres pisos de magnitud
  (0,005 / 0,05 / 0,02 MW). S130 bajó los del operacional a 0,0 y nadie actualizó el laboratorio:
  durante **17 sesiones** el laboratorio fue estrictamente más ciego que el instrumento que estudia
  (anulaba 5 de 1.755 records y no agregaba ninguno), con un test de S124 en verde que fijaba el
  valor viejo y un comentario de `store.py` diciendo lo contrario. `experimental_ndc_focus` tenía el
  mismo defecto. Nadie recibió un error: un laboratorio que ve menos no se nota mirando una pantalla.
  - **How to apply**: cuando un perfil se define **en relación** a otro, el guard compara los dos
    (`tests/test_guard_laboratorio_no_mas_ciego_s147.py`), no fija un número; y al cambiar un
    parámetro del perfil padre, buscar quién lo sobrescribe (`grep` de la clave en
    `pipeline/profiles/`). (⚠️ **S157, FALSO desde K** (`experiments/_s155_audit/frente_1_verif/INFORME.md`
    F1-07): el laboratorio quedó congelado con el detector anterior y difiere de producción en los tres flags
    de K; en MODIS ve **menos**: en V2 el brazo C0 del A/B, que es el detector con que quedó el laboratorio,
    publica 6 de 39 alertas protegidas contra 39 de 39 de K
    (`experiments/_s153_fk_v2/v2.log:223-224`), aunque en VIIRS 375 y en negativos publica más. El guard de
    esta regla sólo compara pisos de magnitud y sigue verde. Texto original:) Hoy el laboratorio es **idéntico** al operacional salvo el directorio de
    salida; su diferenciación real está diseñada en `docs/DISENO_SENSIBILIDAD_POR_ZONA_S147.md`.

- **A118. Un flag que cambia un umbral o una geometría tiene que llegar a TODOS sus consumidores;
  y un evaluador sólo ve los estratos que etiqueta** (S148, dos casos la misma noche; regla
  general). (1) `enable_roi1_box_paper` entregaba la caja de 5 × 5 km sólo al primer pase. El
  segundo pase (`second_pass_adjacent`) seguía recibiendo el círculo de `inner_radius_km`
  (`pipeline/process_viirs.py:1316` al momento del hallazgo; **arreglado en S149**: los tres procesadores arman hoy esa máscara con `roi1_summit_mask(..., _roi1_mask)` y lo vigila `tests/test_guard_caja_llega_al_segundo_pase_s149.py`, con el flag todavía apagado), corre sin condicionar sobre toda la escena, y recapturaba con
  el umbral permisivo lo que el primero acababa de rechazar con el estricto: en los 51 negativos de
  fuera de la caja el primer pase cayó de 86 a 7 píxeles, la recaptura subió de 98 a 175 y el cúmulo
  publicado quedó idéntico en los 51. El cero estaba **bien medido** (el flag se leía desde
  `pipeline.profile`, los diagnósticos cambiaban, el instrumento tenía control negativo y positivo)
  y aun así **no medía la caja**: medía el cableado. (⚠️ **S160, marca que faltaba acá** (hallazgo 285 de
  `experiments/_s160_audit/f4/INFORME.md`, CONFIRMADO en `experiments/_s160_audit/v4/INFORME.md` §3): la caja se
  midió en S151, con el cableado ya arreglado y sobre K, y salió KC NO CUMPLE (veto) en D1 por una alerta
  protegida MODIS de Láscar (marcas S151 de D18 en `docs/MIROVA_DIVERGENCES.md`;
  `experiments/_s151_prereg_caja/resultado_d1/`). El «nunca se ha medido» que sigue describe S148. Texto
  original:) D18 nunca se ha medido, y el «NO ADOPTAR» de
  S130 probablemente salió de este mismo defecto (SOSPECHA). (2) El recall por pasada del A/B de la
  conectiva daba 137 a 135 de 143; el costo serio estaba en un estrato que el evaluador no
  etiqueta: 50 publicaciones apagadas en noches en que MIROVA sí alertó por **otra** pasada (84 a
  34 de 171). Lo encontró el verificador con contexto limpio, no el evaluador.
  - **How to apply**: (a) al agregar un flag de umbral, máscara o geometría, listar con `grep`
    **todos** los sitios donde se usa el valor que reemplaza (acá `is_summit`, `inner_radius_km`) y
    pasarlo a cada uno, o dejar escrito por qué no; (b) ante un A/B que «no cambia nada», A116 no
    basta: además de comprobar que el flag se lee y que el instrumento puede dar distinto de cero,
    **trazar por etapa** qué pasa con los píxeles que debían cambiar (A75), porque una etapa
    posterior puede deshacer el efecto; (c) antes de creerle a un recall, preguntar qué pasadas
    quedan **fuera** de las etiquetas del evaluador (ni positivas ni negativos limpios) y contarlas
    aparte. Detalle: `docs/audit_s148/POR_QUE_LA_CAJA_NO_APAGA.md` y
    `docs/audit_s148/VERIFICADOR_RESULTADO_CONECTIVA.md`.

- **A119. Antes de usar los CSV de la referencia de MIROVA, mirar desde cuándo sirve cada canal: la
  base no tiene la misma calidad todo el año, y el defecto es NUESTRO, no de MIROVA** (S149, regla de
  Nicolás). La tabla `latest.php` arrancó incompleta y el OCR de las imágenes estuvo inestable primero y
  mal calibrado después. Un análisis que cruza uno de esos tramos sin saberlo no da error: da un número
  plausible y equivocado. Ya estaba medido en S139 (`docs/audit_s139/MAPA_BASES_MIROVA_V1.md` §2) y en
  S149 igual elegí una ventana de A/B sin mirarlo, porque vivía sólo en un informe.
  - ⚠️ **Dos cifras de este punto cayeron en S151** (loop 0.4c, `docs/audit_s150/meta/VERIFICADOR_DATOS.md`
    D5 y D6). (1) El «86 % en enero» es Tupungatito en el denominador (no tiene filas antes del 2026-02-14);
    sin él, enero da 99,0 % en MODIS, 98,6 a 99,5 % en VIIRS 375 y 95,2 a 95,7 % en VIIRS 750, y febrero 98,2
    a 99,6 %: enero no está «incompleto» al 86 %. (2) «0 alertas MODIS dependen del OCR» es falso: son 5 hoy,
    todas de Láscar (4 nocturnas), y el número sube cada vez que el consolidado remoto pierde filas, así que
    no es una propiedad de MIROVA. Texto original:
  - **Tabla** (canal CONS, de donde salen TODAS las RUTINA y todo MODIS): cobertura nocturna 86 % en
    enero, 95 % en febrero, **99 a 100 % desde marzo**. Tupungatito no existe antes del 2026-02-14.
    **MODIS está completo y es plano todo el año** (0 alertas MODIS dependen del OCR, medido S149).
  - **OCR** (sólo aporta alertas VIIRS que la tabla no trae, 20 a 39 % de las de VIIRS 375 entre marzo y
    agosto): inestable hasta el 2026-02-24, **geometría mal calibrada hasta el 2026-06-11**, **sin
    distancia medida hasta el 2026-06-13**, versión 30.0 desde el 2026-08-06. Sin reproceso retroactivo.
  - **Tasas por pasada de VIIRS**: la tabla expone más gránulos por noche desde abril (1,6 a 1,8 antes;
    3,0 a 3,4 en agosto y septiembre). Una tasa por pasada anterior a abril no se compara con una posterior.
  - **How to apply**: (a) en toda ventana que empiece antes del 2026-06-13 la etiqueta positiva que
    DECIDE es la de la tabla sola, y el OCR se informa aparte; (b) VIIRS por pasada, desde abril; MODIS,
    desde marzo sin reparos; enero no se usa; (c) no hace falta acordarse: los hitos viven en
    `scripts/calidad_referencia_mirova.py` y `banco_paridad.indexar_referencia` los imprime por stderr
    cada vez que se indexa una ventana que los pisa. Si el scraper cambia, se agrega el hito ahí y en el
    documento de S139; (d) un script nuevo que lea los CSV sin pasar por `banco_paridad` llama a
    `calidad_referencia_mirova.avisar(desde, hasta)` en su primera línea.

- **A39, enmienda S142**: "0 checks" recién abierto un PR es SIN DATO, no verde. #676 se mergeó así con el CI
  en rojo. Esperar el run con conclusión (`gh pr checks <N> --watch`) antes de mergear, y después de editar un
  documento correr `grep -rl <archivo> tests/` y la suite completa: un test puede leer ese documento.

**Explicar como geólogo, no como programador.** Cuando discutas resultados, bugs,
decisiones de umbrales, o cambios metodológicos:

1. **Primero el fenómeno físico**: qué está pasando realmente en el volcán, el
   pixel del satélite, la atmósfera, el background. Describirlo en lenguaje natural
   — "el cráter mantiene calor residual después del atardecer y produce un gradiente
   térmico local", "la nube fina alta enfría el background porque irradia desde
   -40°C", "el pixel VIIRS de 375m mezcla roca caliente con nieve y el promedio queda
   en valores intermedios".
2. **Después el mecanismo del pipeline**: cómo el código interpreta ese fenómeno,
   qué umbrales lo filtran, qué paths lo capturan. Explicar por qué esa elección de
   código tiene o no tiene sentido frente al fenómeno físico.
3. **Recién al final, si aplica, los números y fórmulas**, y solo los estrictamente
   necesarios para apoyar el razonamiento. Nunca empezar por la fórmula.
4. **El "por qué" antes del "cómo"**. Si hay un trade-off científico (por ejemplo
   falsos positivos vs falsos negativos en monitoreo volcánico), nombrarlo
   explícitamente y decir cuál es el costo de cada lado.
5. **Tablas comparativas y métricas agregadas sí**, son útiles. Pero las derivaciones
   matemáticas largas, constantes de Planck, conversiones de radiancia — esas viven
   en los papers y en los comentarios de código, no en la conversación con Nicolás.
6. **Nunca adivinar** un valor físico o un dato instrumental. Si no sabés el ΔT real
   de un volcán, dilo y andá a mirarlo antes de proponer un umbral.

## Arquitectura

> ⚠️ **S186 (A113): texto del CLAUDE.md corto reemplazado el 2026-11-15** (documentos al día con la vía en los tres sensores; el estado vigente está en el `CLAUDE.md` de la raíz). Texto anterior, tal cual:
>
>   (`mirovaEqVrp`): un cambio de display se replica en las 3 (S92). `comparacion.html` es PREVIEW sin
>   `mirovaEqVrp` a propósito. Verificar en navegador real. GitHub Pages despliega en push a `frontend/**`.
> - `volcanoes.yaml`: 45 volcanes; 11 Tier A con serie continua (sin hueco nov-ene tras #883); 34 fuera del cron.
- `pipeline/`: fetch.py (earthaccess), process_modis.py, process_viirs.py, process_viirs_mod.py, store.py, scan_geometry.py
- `frontend/` — **3 vistas live + 1 preview**, cada una con su copia de helpers (`mirovaEqVrp`, etc.): `index.html` (dashboard Chart.js+Leaflet), `diario.html` (tendencia 90d/volcán), `mosaico.html` (overview 48h/30d). **Un cambio de display/filtro (ej. supresión cirrus) debe replicarse en esas 3** (S92 L5). La cuarta, `comparacion.html`, **también se despliega** (`cp -r frontend/.`) y está enlazada desde `index.html`, pero se rotula a sí misma *"PREVIEW S115 · no es el dashboard live"* y **no lleva `mirovaEqVrp`** (0 usos, contra 25/8/8) — es deliberado, no un olvido: no la "arregles" replicándole el helper. Verificado S127. Verificación = preview real navegador (no `node --check`): sirven desde `/frontend/`, `BASE_PATH=/`, data en `/data/...`. GitHub Pages (deploy on push a `frontend/**`).
- (⚠️ **S160, el hueco de la marca S146 que sigue ya no existe** (V4-02 en
  `experiments/_s160_audit/v4/INFORME.md` §4): tras #883, los 11 Tier A tienen record en 74 de 74 días del
  2025-11-16 al 2026-01-28 (689 a 880 records cada uno, main `d516b9d8c`;
  `experiments/_s160_audit/v4/v_nuevo_hueco_salida.txt`; control: en el tag `pre-s158-reemplazo-k` Láscar,
  Llaima y PCC dan 0 de 74). La ventana nov-ene se puede parear en los 11, no sólo en Villarrica. Marca S146
  conservada por historia:)
- (⚠️ **«serie continua» es FALSO, verificado S146 (AUDIT_S146 V-15)**: hay un hueco de
  **2025-11-16 a 2026-01-28** en 9 de los 11 Tier A, y en PCC es más largo (**111 días**, desde
  2025-10-10). **Sólo Villarrica es continuo.** Consecuencia: los primeros 19 días de la referencia
  del scraper (que parte el 2026-01-10) sólo se pueden parear en Villarrica. El texto que sigue se
  conserva por historia.)
- `volcanoes.yaml` (45 configurados · 11 Tier A con serie continua desde 2025-02 · 34 con
  una ventana corta de abril-2026 (67-94 records c/u) en `data/mirova_equivalent/`, fuera del
  cron NRT — corregido S131: antes decía «11 con data, 34 sin pull»)
- `.github/workflows/nrt.yml` (cron cada 2h, matrix por volcán, **timeout 50 min per-step**)

**Aprendizaje S15 sobre reprocesos largos (obligatorio respetar)**:
- GitHub Actions free tier: **6h hard limit por job, 50 min soft timeout en nuestro workflow**.
- **Nunca** lanzar reproceso full-history en GitHub Actions — timeout seguro.
- Reprocesos de historia (más de 1 día) **deben correr en máquina local de Nicolás**
  via `scripts/run_pipeline.py --profile X --volcano Y --start ... --end ...`.
- GitHub Actions NRT solo procesa 1 día / cron (paraleliza por volcán, cabe en 50 min).
- `data/` JSON por volcán (committed). Raw L1B/HDF **nunca** committed.

## Skill triggers (OBLIGATORIO invocar proactivamente)

**Regla fuerte**: Claude DEBE invocar `Skill` ANTES de actuar cuando el trabajo
encaje con la tabla. No es "proactivo opcional", es **vinculante**. El costo
de invocar de más es bajo; el costo de saltarla es un fix mal hecho que
después hay que revertir.

| Situación | Skill a invocar | Por qué |
|---|---|---|
| Cualquier bug, FP/FN inesperado, anomalía, regresión de métricas, "no entiendo por qué pasa esto" | `superpowers-systematic-debugging` | Forzar hipótesis → evidencia → root cause. 4 fases obligatorias. Prohibido proponer fix sin investigación previa |
| Antes de escribir fix que toque `pipeline/` con >20 líneas | `writing-plans` | Plan bite-sized con criterios de aceptación antes de tocar código |
| **Paso atrás metodológico, revisión integral de trabajo, "estamos haciendo las cosas bien?"** | **`superpowers-brainstorming`** | Gate de diseño antes de seguir con implementación |
| Ejecutar un plan ya escrito paso a paso | `executing-plans` | Checkpoints y no saltarse pasos |
| Antes de editar `pipeline/process_*.py` o `scan_geometry.py` | `test-driven-development` | Primero el test que captura el bug, después el fix |
| Antes de declarar un fix "listo", pushear a main, o cerrar item | `verification-before-completion` | Re-audit obligatoria sobre Tier A completo antes del push |
| **Antes de cambiar `enable_*: true` en `pipeline/profiles/mirova_equivalent.yaml`** (adopción operacional metodológica) | **`superpowers-brainstorming` OBLIGATORIO + R2 verificación pixel-level** | S33: bug `mirovaEqVrp` causó adopción Driver B Phase 1 con métrica auto-confirmatoria. Sin R2 (pixel-level vs MIROVA web) NO adoptar. Ver `docs/PROCESS_RULES_S33.md` |
| **Antes de aceptar resultado A/B con "mejora" >30%** | **`superpowers-systematic-debugging` + R3 audit independiente** | S33: cuestionar la métrica antes de confirmar resultado. Audit independiente (`experiments/76_audit_independent.py`) debe coincidir |
| **Antes de modificar `pipeline/audit_metrics.py` o cualquier función de métrica** | **R1 + R7 — tests sintéticos antes del cambio** | Bug S33 era detectable con 1 test unitario. Ver `tests/test_audit_metrics.py` |
| 2+ investigaciones independientes que se pueden hacer en paralelo | `dispatching-parallel-agents` | Paralelismo real vía subagentes, no serie |
| Pedido de automatizar ("automatiza X", "cada vez que Y", "antes de Z haz W") | `update-config` | Esto es un hook de settings.json, no instrucción conversacional |
| Trabajo con HDF/NetCDF/DataFrames grandes de records satelitales | `pandas-pro` | Operaciones vectorizadas, no loops |
| Audit script que tarda >5 min | `python-performance-optimization` | Perfilar antes de "optimizar a ojo" |
| Diseñar nuevo experimento (`experiments/NN_*.py`) | `writing-plans` + `test-driven-development` | Mismo rigor que código de producción |
| A/B test cuantitativo de un fix con profile flag | clonar `.github/workflows/_archive/reproc-ab-p3-1.yml` o `_archive/reproc-ab-test1.yml` como template + 2 profiles `_<feature>_{enabled,disabled}.yaml` con `data_subdir` aislado | Patrón validado S24+S25, no contamina operacional. **Los templates viven en `_archive/` desde S80** (PR #217 archivó 71 yml de reproc); copiarlos a `.github/workflows/` para usarlos y volver a archivarlos al terminar |
| **Cerrar sesión con learnings nuevos** | **`revise-claude-md` + `anthropic-skills:consolidate-memory`** + seguir [`docs/SESSION_CLOSE_CHECKLIST.md`](docs/SESSION_CLOSE_CHECKLIST.md) bloque por bloque | El trigger sin checklist falló S20 (gaps redescubiertos S21). Checklist obligatorio bloques A-F |

**Regla meta (reforzada S16)**: si Claude duda si una skill aplica, la invoca igual.
Costo invocar = 30 segundos. Costo de NO invocar = sesión entera perdida por
fix mal hecho (ej: S15 S12 F1 sigma-gating que se aplicó sin systematic-debugging
previo y tardamos 4 sesiones en entender la regresión).

**Regla meta-meta (S21)**: persistencia in-vivo, no al cierre. Cuando descubras un
hallazgo durante la sesión (schema gap, source externa, dato nuevo), persistilo
INMEDIATAMENTE en memoria/docs antes de continuar con el trabajo. La sesión puede
cortarse abruptamente. La regla del cierre (Bloque A del SESSION_CLOSE_CHECKLIST) es
red de seguridad, no la persistencia primaria.

## Glosario obligatorio (usar estos términos siempre en discusiones de resultados)

Pensá la auditoría como un examen donde MIROVA es la hoja de respuestas y nuestro
pipeline es el alumno. Cada noche-satélite de cada volcán es una pregunta.

- **TP (True Positive)** — MIROVA detectó anomalía térmica esa noche y nosotros
  también. Acertamos: hay actividad real y la vimos.
- **FP (False Positive)** — Nosotros detectamos, MIROVA no. Ejemplos físicos
  típicos: lago que retiene calor post-atardecer, nube fina que deforma el
  background, ruido sobre nieve parcial. "Grito de fuego" sin fuego.
- **FN (False Negative)** — MIROVA detectó, nosotros perdimos. **Lo más grave en
  monitoreo**: un evento real sin alerta. Típico en señales sub-pixel (lava lake
  Villarrica, 0.05–0.2 MW) que MIROVA ve integrando ROI completo.
- **TN (True Negative)** — Ambos coinciden en que no hay nada. No se tabula.
- ⚠️ **S158, auditoría contra el código de MIROVA (F2-H1, confirmado por V2 con gravedad 2):** el punto que sigue es
  falso. MIROVA cuenta **píxeles**, no regiones: `npix = numel(alert)` y suma todos los alertados sin agrupar
  (`MIROVA_VIIRS750_VRP.m` l. 61 y 83 a 85), y lo mismo dicen la guía del tablero v2.5 y la ec. 8 del paper. Pareado por
  pasada en 2025 hoy contamos **menos** píxeles que MIROVA (razón 0,67, V2), y en el caso original del «factor 42»
  (Láscar 2025-11-15 05:48) MIROVA tiene 4 píxeles y nuestro record de hoy 3. Ver `docs/AUDIT_S158.md`. Texto viejo:
- **Cluster vs pixel (S23 T14, hallazgo factor 42)** — MIROVA reporta
  `n_hotspots` (regiones espacialmente contiguas, conectividad ~1km).
  VRP Chile reporta `n_anomalous_pixels` (pixels individuales del granule).
  Para 1 cluster MIROVA esperamos 5-50 pixels nuestros (depende tamaño región
  hot). NO es bug — diferencia de agregación al reportar. Recall/precision no
  afectados. Ver `experiments/50_FACTOR_42_HALLAZGO.md` para detalles
  empíricos (Lastarria 77px=3 clusters@1km, ratio 25.7).

Métricas derivadas:
- **Precision** = TP / (TP+FP). De lo que gritamos, cuánto era real. Baja =
  ruido de falsa alarma, operador deja de confiar.
- **Recall** = TP / (TP+FN). De lo real, cuánto detectamos. Baja = perdemos
  eventos. ⚠️ **Precisada por D-9 (Nicolás, 2026-10-15, issue #811)**: una alerta del scraper de VIIRS 375
  con VRP de 0,05 MW o menos, que el banner de MIROVA llama NONE, no entra al recall: cuenta como «MIROVA
  no vio nada» (regla SN). Cada evaluación informa también SE (estrato aparte) y la regla original
  (`docs/MISSION.md`, criterio de victoria, punto 5; `scripts/clase_mirova.py::aplicar_regla_minimas`).
  Marca anterior conservada: ⚠️ **Rebajada S151** (`docs/audit_s150/meta/VERIFICADOR_DOCUMENTOS.md` P2; criterio de
  victoria decidido por Nicolás el 2026-10-13, en `docs/MISSION.md`, sección «Criterio de victoria de
  la réplica»): en la réplica el recall se mide **contra MIROVA** y en las dos direcciones, porque
  callar donde MIROVA calla también es parte de la réplica. Ninguna alerta protegida (alerta de
  MIROVA de 1 MW o más) se puede perder; bajo 1 MW, una alerta perdida y una publicación de más pesan
  igual. Nicolás decidió proteger las alertas de MIROVA de clase Bajo para arriba; el corte de 1 MW lo puso la tarea 0.2 (PR #780) y lo
  sostiene el banner de MIROVA, no el paper. (⚠️ **S160** (hallazgo 283, `experiments/_s160_audit/v4/INFORME.md`
  §3): el 439 y el 992 que siguen son de la unión del 2026-10-14 (`03c44eed7`), donde se reproducen exactos; sobre
  la de main `d516b9d8c` dan 478 y 1.055 por corpus vivo (A90), y decide la definición, no el número; ver la marca
  S160 del punto 1 del criterio en `docs/MISSION.md`.) Rige la lectura A (alertas del scraper de 1 MW o más,
  439 pasadas), decidida por Nicolás el 2026-10-14 (D-4, issue #782 cerrado); la lectura B (toda
  pasada de 1 MW o más a cualquier distancia, 992) quedó descartada y sólo se informa
  (`docs/S151_CRITERIO_CLASE_MIROVA.md`). Texto original: **Para `mirova_equivalent` priorizamos recall sobre precision**.
- **F1** = media armónica de ambas. Un solo número para comparar.
- **Ratio ours/mirova** = VRP nuestro / VRP MIROVA en la misma noche. 1.0 =
  calibración perfecta. Mediana sobre muchas noches = sesgo sistemático.

Conceptos de detección:
- **Tier A/B/C** — A ≥30 refs MIROVA (calibración), B 5–29 (corroboración), C <5
  (solo NRT, no calibramos).
- **vent-path** — detecta un solo pixel del cráter cuando supera background
  (señal débil persistente). Más sensible, menos específico.
- **eruption-path** — requiere clúster de varios pixels (señal fuerte). Más
  específico, ciego a sub-pixel.
- **σ_bg** — desvío estándar de T en el anillo de fondo. Se infla con terreno
  heterogéneo (nieve parcial, orografía) y rompe gates `N·σ`.
- **Path A / B / C** — A=umbral BT clásico; B=NTI absoluto (>-0.8);
  C=NTI relativo (supera 3σ local, S11+).

## Regla de publicación en dashboard (obligatorio)

Cualquier cambio que modifique detecciones (nuevo perfil, ajuste de umbral,
reproceso masivo, fix en pipeline/) **debe reflejarse en el dashboard antes
de declarar el trabajo completo**. Flujo:

1. Correr el reproceso/fix.
2. Commit + push del JSON bajo `data/mirova_equivalent/`.
3. Verificar que GitHub Pages publicó la nueva data (o que el JSON local abrió
   correctamente en el dashboard) antes de cerrar el tema.
4. Si el cambio es solo del perfil `experimental`, mencionarlo explícitamente
   y no contaminar la vista operacional.

El dashboard es el entregable final para Nicolás/SERNAGEOMIN. Auditoría en
stdout es trabajo interno — no cuenta como resultado hasta que es visible.

## Regla de delegación a subagentes (control de contexto)

Para minimizar compactaciones automáticas ("session continued..."):

- **Lecturas exploratorias** de archivos >500 líneas o de múltiples archivos
  relacionados → delegar a `Explore` subagent con pedido de resumen <500 tokens,
  no cargar el archivo completo al contexto principal.
- **Salidas de auditoría largas** (>200 líneas stdout) → leer directamente el
  JSON del snapshot (`experiments/audit_s*/Volcano.json`) en vez de reimprimir
  el stdout crudo.
- **Investigaciones paralelas** (2+ volcanes independientes, 2+ RF a la vez)
  → `dispatching-parallel-agents`, cada rama en su propio contexto.
- **Estado entre sesiones** → memoria (`MEMORY.md` + archivos) en vez de
  re-derivar al inicio de cada sesión.
- No re-leer archivos ya leídos en la misma sesión salvo que haya cambio
  observable.

## Constraints técnicos
- **pyhdf roto en Windows** → MODIS solo corre en GitHub Actions Linux.
- NASA LANCE NRT ~3h latencia.
- NOAA-20: buscar v2 **y** v2.1 (disponibilidad variable).
- Secrets en GitHub: EARTHDATA_USERNAME, EARTHDATA_PASSWORD.
  - ⚠️ **Desactualizado, verificado S146**: el NRT autentica por **`EARTHDATA_TOKEN`** (vence el
    2026-10-03, se rota cada 50 días). El par usuario y clave de los secretos está VENCIDO: un
    workflow nuevo que lo usó (run 35507516244) falló con `invalid_credentials` y **bloqueó la
    cuenta 10 minutos** (A71). Todo workflow nuevo autentica sólo por token, falla al instante si
    viene vacío, y copia el bloque `env` de `nrt.yml`, no esta línea.
- **NRT vs Standard L1B**: fetch.py intenta Standard primero, cae a `_NRT`
  (LANCE). Records llevan `product_version: "standard"|"nrt"`. store.py
  auto-upgrade NRT→Standard. Delta BT <0.1K, despreciable para VRP.
- **Encoding Windows**: scripts Python que imprimen Unicode (σ, →, ✓) deben
  usar `sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')`.
- **volcanoes.yaml**: `yaml.safe_dump` destruye comentarios. Preferir `Edit`
  tool para cambios puntuales, no rewrite completo con Python.
- **GitHub Actions**: repo público = minutos ilimitados. Matrix 45 volcanes,
  max-parallel=8, fail-fast=false, cron cada 2h. **Timeout real hoy: 50 min
  per-step** en `nrt.yml` (el "25 min" que decía esta línea quedó obsoleto y
  contradecía la sección Arquitectura — corregido S123). Sigue siendo corto
  para reprocess full history; para eso usar máquina local (ver S15) o
  `timeout >= duración_esperada × 1.3` (A15).
- **Concurrency (S123, reescrito S131)**: un workflow que hace `git push` a main debe tener
  **o** `group: push-main` (`cancel-in-progress: false`), **o** su propio bucle de reintento
  `pull --rebase` + `push` (5 intentos con backoff) — la defensa real contra la carrera que
  el PR #502 cerró. **No se mantiene acá la lista de cuáles son**: envejece sola (S123 decía
  «6 workflows / 3 excepciones» y al medir en S131 eran 9 pushers, 5 en el grupo y 4 con
  retry propio — `nrt-retry` no pushea y `audit-weekly` sí, con retry). La condición la mide
  el guard `tests/test_guard_declarado_vs_efectivo_s131.py::test_g4_pusher_push_main_o_retry`
  derivando la lista de los yml, y ese es el contrato. El motivo de salirse: `nrt.yml` ocupa el lock ~50 min de
  cada 2 h, y GitHub mantiene **un solo run pendiente por grupo**, así que el
  segundo que llega **desplaza** al encolado — el job `merge` se perdió así en
  S125 y en S126. O grupo compartido, o retry propio: las dos cosas juntas sólo
  agregan el riesgo de perder corridas. En `nrt.yml` el grupo va a nivel **workflow**, nunca a nivel
  job: los 11 volcanes son jobs de una matrix y GitHub solo mantiene 1 run
  pendiente por grupo — a nivel job se perderían 9 volcanes por corrida.
- **Radios geofencing MIROVA-OVDAS**: cada volcán tiene radius_km propio
  (3-15 km). store.py usa `max_hotspot_dist_km` per-volcano, no global 5km.
  Refs: https://github.com/MendozaVolcanic/Mirova-v1
- **La referencia MIROVA no sirve igual todo el año (A119)**: ver la regla y `scripts/calidad_referencia_mirova.py` antes de elegir una ventana.
- **Refs MIROVA son NRT**: los CSV consolidado/OCR scrapeados de mirovaweb.it
  contienen datos NRT. Comparar contra NRT es operacionalmente correcto.
  OCR cubre ~80% VIIRS, MODIS completo. No re-scrapear para homogeneizar.
- **Frontend chart gotcha**: VIIRS 375m debe usar `vrp_mw` (filtrado), no
  `vrp_mir_mw` (pre-filtro). Bug S12: barras fantasma de detecciones
  descartadas por geofencing.
- **Race condition matrix paralelo sobre mismo archivo (S25)**: workflows
  con matrix-de-fechas que escriben al MISMO `data/<profile>/<vol>.json`
  tienen race con `pull --rebase -X theirs origin main`: cada commit
  posterior puede borrar records del anterior. Mitigación: `max-parallel: 1`
  o split a archivos distintos por chunk + merge final. Patrón A/B
  vol×profile (`reproc-ab-*.yml`) NO afecta porque cada job toca archivo único.
- **earthaccess granule API**: `g["umm"]` (dict-like, no `g.umm`).
  Estructura: `g["umm"]["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"]`.
- **GH Actions `workflow_dispatch` limitation** (S73): solo es invocable si el yml
  está en la default branch (`main`). En feature branches retorna HTTP 422
  "Workflow does not have 'workflow_dispatch' trigger" aunque el yml SÍ lo tenga
  configurado. Solución: mergear PR primero, después `gh workflow run --ref main ...`.
- **GH Actions YAML 1.1 "Norway Problem"** (S74 F2.8.f breakthrough, A43): tokens
  como `on`, `off`, `yes`, `no`, `true`, `false` (case-insensitive, SIN quotes)
  parsean como **booleans** en YAML 1.1 estricto. GitHub Actions normalmente trata
  `on:` como special key, pero bajo ciertas condiciones de cache/indexing aplica
  parse YAML 1.1 estricto y ve la key como `True` → rechaza el workflow con
  HTTP 422 "Workflow does not have workflow_dispatch trigger" aunque el yml SÍ
  lo tenga configurado.

  **Fix universal**: quote la key como `"on":` string explícito. **Defensivo gratis**:

  ```yaml
  # ✗ Puede fallar HTTP 422 random:
  on:
    workflow_dispatch:
      inputs: ...

  # ✓ Siempre funciona:
  "on":
    workflow_dispatch:
      inputs: ...
  ```

  S74 F2.8.f: 2 workflows previos (`reproc-f28-pp-saturation.yml`,
  `reproc-f28-pp-sat-v2.yml`) fallaron HTTP 422 13+ horas hasta que v3
  (`reproc-f28-v3.yml`, PR #143 commit `d2ea629`) usó `"on":` y dispatched al
  primer intento. Diferencias adicionales que **pudieron** contribuir (no
  aislado, no vale el ROI determinar cuál): bloque comentarios largo encima de
  `on:`, `cache: "pip"` sin lockfile (silently fails), inputs múltiples + commit
  messages multilínea con literal newlines en `-m`.

  **Anti-pattern S75+**: cualquier yml nuevo de GH Actions con `on:` debe usar
  `"on":` quoted. También vale para otros tokens YAML 1.1 problemáticos (no,
  off, false). Verificar pre-merge con `python -c "import yaml;
  print(list(yaml.safe_load(open(<path>)).keys()))"` — si la key aparece como
  `True`/`False`/`None` en vez de string, falla.

## Estado (puntero — NO duplicar estado acá)

**Esta sección NO contiene estado de sesión.** El estado vivo del proyecto se lee, en
orden, de estas fuentes (regla AUDIT_S105 — la sección Estado anterior quedó congelada
en S35 durante ~70 sesiones y confundía a las sesiones frías):

1. `tasks/BLOQUE_ARRANQUE_S<N>.md` más reciente (`ls tasks/BLOQUE_ARRANQUE_S*.md | sort -V | tail -1`
   — ojo: `sort -V`, porque el orden alfabético pone S99 después de S122)
2. `MEMORY.md` del proyecto (memoria del agente) — índice de últimas sesiones
3. **La auditoría integral más reciente** — `ls docs/AUDIT_S*.md | sort -V | tail -1`.
   NO hardcodear un número acá: este puntero quedó clavado en S105 durante 18
   sesiones y mandaba leer una auditoría de junio como si fuera vigente (hallazgo
   S123). Al 2026-08-09 la última es `docs/AUDIT_S123.md`.
4. `docs/MIROVA_DIVERGENCES.md` — catálogo VIVO de divergencias. Estado al S123:
   (⚠️ S131: no duplicar acá la lista de abiertas — quedó congelada en S123 y omitía
   D13, D17 y D18; el estado vivo son los encabezados de cada D en el catálogo) ~~**abiertas
   D2 y D3**~~ (ambas congeladas desde S27, sin plan activo; D2 quedó mitigada de facto por el
   loader CONS∪OCR de S86 — medida en 79,2 % en S128 y anotada en el doc en S131)
   y **D12** (⚠️ **S157**: con K, banda 22 y `max` desde #850, MODIS publica las 39 alertas protegidas de Láscar de la
   ventana V2 contra 6 del detector anterior, `experiments/_s153_fk_v2/v2.log:223-224`; el «pierde ~70/79» de D12 es
   previo a K y si D12 se cierra lo decide Nicolás. Texto original:) (FN MODIS; C2 peak-of-kernel refutado en S122, cierre formal pendiente
   de Nicolás). **CERRADAS, no reabrir** (anti-A8): (⚠️ **S151**: el «sólo el tope de 5 MW se
   confirma» de la marca que sigue quiere decir que el tope recorta, no que lo recortado sea
   artefacto; hoy hay 343 cúmulos sobre 5 MW, ver la marca S151 de A23. ⚠️ **S160**: ese «hoy» es el corpus del
   2026-10-14; en main `d516b9d8c`, ya con K en todo el histórico, son 183, ver la marca S160 de A23.)
   (⚠️ **D9 salió de esta lista en S146**
   (AUDIT_S146 V-01): el «207 de 214 confirmados» no se reproduce con ninguna definición basada
   en alertas (máximo 80 de 214, 37,4 %) y el «0 fuga» es circular; sólo el tope de 5 MW se
   confirma. Ver la rebaja de A23. El texto que sigue se conserva por historia.)
   D9 (S113, sus dos caras),
   D11 cara far→summit (⚠️ **S157**: la condición «bajo banda 21» con que S138 dejó vivo este cierre ya no rige desde K
   (#850); ver la marca S157 de D11 en `docs/MIROVA_DIVERGENCES.md` y de A82. Qué hacer con D11 lo decide Nicolás.)
   (**⚠️ S125: leer con la rebaja de A82 — la auditoría S114
   en que se apoya nunca miró el eje geométrico del ROI, así que el "irreducible"
   vale para la vía espectral/de magnitud, NO bloquea una llegada por geometría**)
   y los gates intra-radio S84/S85 (flip OFF S118, verificado S119).
5. `docs/SESSION_INDEX_CONSOLIDATED_S80.md` — ancla histórica S1-S80
6. `docs/SINTOMAS.md` (S157, tarea 1.34): **antes de proponer una palanca, leer ahí el síntoma** (magnitud baja, sobre-publicación, posición corrida, recall, A/B inerte, run verde sin datos) con lo medido, lo abierto y lo que no se reabre.

**Regla**: al cerrar sesión NO escribir estado acá — va al bloque de arranque + memoria.

<!-- S208: inicio de la sección del segundo recorte -->
## S208, 2026-12-02: texto que salió del CLAUDE.md corto

> **Qué es.** Nicolás aprobó el 2026-12-02 recortar otra vez el `CLAUDE.md` del proyecto (que se carga en cada
> turno) sin perder ninguna regla (`docs/INFORME_TOKENS_ARRANQUE_S208.md`, opción D). Acá está, sin resumir, cada
> bloque (párrafo, viñeta, cita, tabla o código) del `CLAUDE.md` al commit `c1ee3d57f` que no quedó idéntico en la
> versión recortada, bajo el título de la sección donde estaba. Las reglas A conservan su forma `- **Ann.**`, así
> que el puntero de cada una es su ID. El `CLAUDE.md` dice el estado vigente; esto es su texto anterior completo.

### Encabezado y SDA (antes del primer título)

> **Versión operativa corta (S173, 2026-11-05).** La historia completa de cada regla (todas las marcas
> «⚠️ rebajada / refutada / obsoleta» con su evidencia y el texto original que A113 manda conservar) está en
> [`docs/CLAUDE_HISTORIA.md`](docs/CLAUDE_HISTORIA.md)
> (`C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\docs\CLAUDE_HISTORIA.md`), copia íntegra
> del CLAUDE.md al commit `80aafc49e`. **Consúltala antes de reabrir un frente cerrado o de citar un número.**
> Cada regla de abajo dice lo que hoy es verdad y termina con su puntero «(historia: Ann)», que remite a ese archivo. Una rebaja nueva
> se escribe acá (estado vigente) y, si conserva texto viejo, en la historia (A113).

> ⚖️ **SDA en producción (Resolución CPLT N°372).** Al crear o editar código de detección o clasificación,
> aplicar la cabecera FICHA y el comentario «POR QUÉ» por bloque, y mantener
> [`docs/FICHA_SDA_VRP_CHILE.md`](docs/FICHA_SDA_VRP_CHILE.md) al día. Estándar:
> [`../../GUIA_MAESTRA_TRANSPARENCIA_ALGORITMICA.md`](../../GUIA_MAESTRA_TRANSPARENCIA_ALGORITMICA.md).
> **Número de versión de la ficha: se toma al mergear (Nicolás, S185).** Un PR no escribe la ficha mientras está
> abierto: su descripción trae el texto de la fila. Al mergear (Claude mergea sola lo que recomienda, sin esperar
> «mergea #N»: regla S193 en A39), quien mergea une `origin/main` en la
> rama, agrega la fila del historial y pone la cabecera en esa versión (la anterior pasa a «Versión anterior»; se hace
> en toda versión, cambie o no la lógica, como v1.28 y v1.30), con la versión siguiente a la de main y la fecha del
> merge, espera el CI de ese commit y mergea con `--match-head-commit`. Por qué: con la versión al abrir, #999 tuvo
> que renumerarse dos veces (v1.27 a v1.29) porque #1002, #1005 y #1006 entraron antes.

### Worktree canónico y primer comando (LEER PRIMERO)

Canónico: la raíz `C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile/`, en `main`. Los worktrees
`VRP-Chile-s70/`, `-s80-consolidation/`, `-s79-f66/` no son canónicos (A52).

```bash
cd "C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
git fetch origin --prune && git pull --ff-only
ls tasks/BLOQUE_ARRANQUE_S*.md | sort -V | tail -1   # último bloque de arranque
ls docs/AUDIT_S*.md | sort -V | tail -1              # última auditoría integral
cat docs/MIROVA_DIVERGENCES.md                       # catálogo vivo
```

⚠️ S157: en `main` el último bloque de arranque es S150; desde S151 viven en `loop/activo`
(`git ls-tree --name-only origin/loop/activo tasks/`).

### Misión vinculante (LEER ANTES DE TOCAR PIPELINE)

> ⚠️ **S186 (A113): los tres sensores de producción corren la vía «código MIROVA»** (`pipeline/mirova_v750_codigo.py`;
> `enable_modis_codigo_mirova`, `enable_v375_codigo_mirova` y `enable_v750_codigo_mirova` en `true`): MODIS desde el
> 2026-11-02 (#934, decisión de Nicolás del 2026-10-31), VIIRS 375 y 750 desde el 2026-11-11 (#974 a las 13:09:21 y
> #983 a las 13:22:13 UTC, decisión del 2026-11-08). K queda sólo de guardia (`pipeline/profiles/guardia_k_modis.yaml`
> y `guardia_k_viirs.yaml`; vigilancias `scripts/vigilancia_guardia_modis.py` y `scripts/vigilancia_guardia_viirs.py`),
> con reversión pre-autorizada por `git revert` del PR de cada sensor (`-m 1` en VIIRS; ⚠️ S192: SUSPENDIDA, marca
> que sigue). Desde el 2026-11-12 la
> historia de los 11 Tier A desde 2025-02-15 es de la vía (ficha v1.25): no queda serie K publicada. Lo que un
> documento diga de la producción con K (D11, D12, D21, D22, D25, D26, D32, `f5_core_vrp_mw`) describe hoy la guardia.
> Lo que la vía decide fuera del código de MIROVA: `docs/MIROVA_DIVERGENCES.md` D36. Las marcas S172, S177 B1 y S177 B2
> que decían esto por partes (B1 y B2 como «PROPUESTA») están en la historia. Ver `docs/MISSION.md`, ficha v1.18 y
> v1.23 a v1.25. (historia: Misión vinculante)

> ⚠️ **S192 (A113, decisión de Nicolás del 2026-11-21): la reversión pre-autorizada de los tres
> sensores está SUSPENDIDA** hasta que (1) el tablero marque el paso de la vía a K y (2) una regla aprobada por Nicolás
> diga qué pasa con la historia ya publicada. Por qué (F11-102, auditoría Codex ronda 2, frente 11): la historia es
> toda de la vía y `frontend/cambio_detector.js` sólo marca K seguido de la vía (⚠️ S193: describe el tablero anterior a #1072, que desde el 2026-11-21 marca también el paso de la vía a K con la línea «vuelve a K»; lo que falta para levantar la suspensión es la condición (2) y la decisión de Nicolás), así que un revert dejaría caer la
> potencia a cerca de la mitad sin marca en el tablero. Mientras tanto, una `REVERSION_CANDIDATA` de las guardias se
> confirma en la imagen de MIROVA y se lleva a Nicolás el mismo día; no se revierte sola. Detalle en la marca S192 de
> las dos reglas de reversión.

### Documentación bibliográfica (leer ANTES de buscar online)

PDFs y síntesis en `documentacion/` (no en el Vault). Source of truth: `documentacion/BIBLIOGRAPHY_SYNTHESIS.md`
(⚠️ S158 R2: su fila de VIIRS 750, Di Bella 2024, no es MIROVA). Claves: `sp426.5.pdf`/`sp426_5.txt` (Coppola
2016a), `THESIS_MASSIMETTI.pdf`, `coppola2024_chapter.txt`, `campus2024_extracted.txt`. Workflow S36: buscar
local (`find documentacion/ -iname "*<topic>*"`), síntesis, PDF, y sólo entonces online. El Vault
(`C:\Users\nmend\OneDrive\Escritorio\claude\Vault\`) tiene notas, no PDFs (A35).

### Reglas científicas (no negociables)

- **VRP TIR (I05)**: Stefan-Boltzmann puro (Ec. 5 de Aveni 2024). El cierre de D3 está rebajado (S146): la
  Ec. 16 de Springer es el modelo de dos componentes y el «no adoptada» de la Ec. 9 es SOSPECHA.

- **Código operacional de MIROVA VIIRS 750** (OSF zm62w, 2026-07-24, D34,
  `docs/S158_CODIGO_MIROVA_VS_VRP_CHILE.md`): producción corre su port en los tres sensores (K1 -0,7, dNTI mínimo
  0,02 fuera de la cumbre, media 3 × 3 con el central, fondo interpolado bajo halo, suma de todos los alertados),
  validado contra Octave y MATLAB en VIIRS 750 (⚠️ S191 (A113; auditoría Codex ronda 2, F3-V301, verificada): los 311 de
  311 contra MATLAB fijaron el módulo con sha256 `62d6538b`; el de main del 2026-11-20 es `a1615f92`, y los `.mat` de
  esa vara no están en el repo; lo que se re-comprueba hoy son las 4 pruebas de oro MATLAB y Etna de
  `tests/test_mirova_v750_codigo_s162.py`, que pasan). MODIS y VIIRS 375 cambian sólo bandas, λ, coeficiente, paso y caja
  (⚠️ S191, frente 3, R4: además quedan fijos en el valor de 750, sin medir por separado, los cortes de reflejo solar y
  de frío, la regla de media escena, el halo y los multiplicadores; MODIS y VIIRS 375 agregan el corte de 5 km, D36
  punto 1);
  que MODIS use el K1 y el piso de 750 en vez de -0,8 y 0,01 de la Tabla 1 es divergencia sin medir (D36) (⚠️ S190, F1M-110: ya medida, A/B de 330 pasadas en `experiments/_s190_d36/INFORME.md`; con los números de la Tabla 1 y la conectiva `max` del `.m` no se gana ni se pierde ninguna alerta de MIROVA y la potencia cambia en 9 pasadas de NdC; la fórmula «or» del texto del paper no se midió, F1M-117; ⚠️ S193, F9-V303 y F9-V304: las 9 pasadas son todas protegidas, así que «ni se pierde» vale para la detección y no para el valor; de «or» ya se midió la exposición, no el efecto: umbral bajo el de la vía en 6.024 de 6.024 escenas nocturnas MODIS, marca S193 de D36 punto 6). El «difiere
  de producción en 10 de 13 puntos» de S158 comparaba con K. (S186; historia: Reglas científicas)

- **Detector de producción**: la vía «código MIROVA» en los tres sensores (S186): grilla fija de MIROVA
  (`pipeline/grillas_mirova.yaml`), detector y fondo del `.m`, `vrp_mw` = suma de todos los alertados; banda 22
  primaria en MODIS (D21). K es la guardia (S153, #850, `34cea39e`: sin Test 1 integrado, `enable_test1_path: false`,
  D30; conectiva `max` en Tests 2 y 3, piso C1 **y** `μ+C2·σ`; banda 22 primaria en MODIS), con regla
  `experiments/_s151_prereg_fk_11/REGLA_ADOPCION.md` (#848) y evidencia `experiments/_s153_fk_v2/README.md`. La
  historia de los 11 Tier A desde 2025-02-15 es de la vía (reemplazo del 2026-11-12; #883 la había dejado en K).
  `experimental` sigue con el detector anterior (A117). Tag `pre-s153-adopcion-k`. (historia: Reglas científicas)

- **Detector anterior** (N·σ 5/10 noche y 15 día, C1 0,003/0,010 y 0,02 día, rama `min`, banda 21): fiel al
  paper, no al código de MIROVA (S160). El test de BT con N·σ no está en la Tabla 1 y está apagado desde S40
  (D31). El Test 1 integrado era detector propio (su cita «Coppola 2015» es Heap et al.).

- **Divergencias de S128 a S138**: D21 (banda primaria; S174: en MODIS de producción la vía usa siempre la banda 22 primaria y la 21 donde la 22
  satura, `pipeline/mirova_v750_codigo.py::leer_radiancia_modis`; la guardia K también, `enable_modis_b22_primary: true`),
  D22 (compuerta `bt > t_bg + 3 K`, encendida según S157), GAP #A (reabierto S128, guard
  `tests/test_guard_gap_a_pool_musigma_s128.py`; S174: `ENABLE_TEST1_K1_RETIRE_FROM_HOT_MASK` sigue en `False` en los
  tres procesadores; MODIS de producción no pasa por ese código cuando corre la vía; efecto en VIIRS bajo K SIN MEDIR). «No quedan gaps de fidelidad
  literal» es FALSO (S137).

- **Kernel dNTI**: en producción (la vía) media 3 × 3 con el central, como el `.m` (S158 R2); el `np.mean` de 8
  vecinos (D1, S17) es de K, hoy la guardia. (S186; historia: Reglas científicas)

- MIR sólo nocturno. Bandas: MODIS 21/22 + 31; VIIRS I04/I05; M13/M15. Constantes exactas del paper y cita en
  todo cambio metodológico. Si dudas de un método, dilo; nunca adivines. (historia: Reglas científicas)

### Reglas geométricas S14 (MIROVA-equivalent)

- En la vía (producción) la ROI de detección no es el círculo `inner`: es la caja del `.m` sobre la grilla de MIROVA.
  En VIIRS 750, `roi_v750` de `pipeline/grillas_mirova.yaml`: `def` en casi todos, `crater` en Cordón Caulle (#999,
  ficha v1.29) y `sens` en Tupungatito (D36); en VIIRS 375 la caja C13 en el cráter; en MODIS `def`, 5 × 5 al centro.
  `inner_radius_km` sólo clasifica. (S186)

- **Regla de posición «radiante» (decisión de Nicolás del 2026-11-15 en S186, respuesta a
  §b.3 del bloque S186; transmitida por la coordinadora S186):** la
  posición del record de la vía es el centroide del cúmulo 8-conexo que contiene a la alertada de mayor radiancia MIR,
  aunque haya otra alertada más débil en el cráter; `distance_class` y la publicación en el tablero salen de ahí. El
  VRP no depende de la regla (suma de todos los alertados, D32). Clase igual a la de MIROVA en 98,7 % de 2.037
  pasadas, tabla sola (cercano 93,6 %); `Distancia_km` de MIROVA no sirve para elegir (sesgo al alertado más
  lejano). ⚠️ S193 (A113; auditoría Codex ronda 2, F12-104 y F12-V301, verificadas): su costo son 12 protegidas
  nocturnas sólo OCR con el mecanismo de «radiante» del 2026-03-01 al 2026-11-18, no las 5 declaradas; con la tabla
  sola, 0 (marca S193 de D8'). Prueba: `tests/test_guard_regla_posicion_radiante_s186.py` (#1022, en main desde el 2026-11-15).
  Detalle en D8'. (S186)

- Campo unificado `final_hotspot_lat/lon/dist_km`. En la vía es el centroide del cúmulo 8-conexo de la alertada más
  radiante, con la distancia desde el cráter (⚠️ S191 (A113; auditoría Codex ronda 2, R1, verificada en parte): exacto en
  los 11 Tier A (copia auditada `785b4c45`: 10.333 records de la vía con cúmulo, 0 discrepancias); en los 34 de la sombra no hay `vent_lat` y
  `get_detection_anchor` cae al `lat`/`lon` del catálogo, y 10 records de 5 volcanes guardan la grilla y el centro
  anteriores a la corrección de coordenadas de S190, `experiments/_s190_coordenadas/INFORME.md`); `hotspot_*` es el píxel más caliente; `distance_class` sale de ese centroide; y
  `vrp_mw` es la suma de todos los alertados, no la del cúmulo (`procesar_grilla`; D8', D32, D36). En K es el fallback
  eruption→vent. Dashboard y auditorías usan sólo este campo. (S186; historia: Reglas geométricas)

### Reglas operacionales A1 a A119 (estado vigente)

Nota S157/S160: las reglas que explican un resultado por el Test 1 integrado (A12, A19, A66, A67, A69, A100,
A114) se escribieron con ese camino encendido; desde #850 no corre (D30), y desde el 2026-11-12 todo el histórico
es de la vía, que no lo tiene (S186; antes, desde #883, era K).
La lección de método de cada una se conserva; el mecanismo ya no actúa en producción. detalle:
docs/CLAUDE_HISTORIA.md, inicio de «Reglas operacionales S14».

- **A1.** Calibración empírica > derivación teórica: con data pública del mismo grupo (OSF, Zenodo), calcular el coeficiente antes de creerle al paper. (historia: A1)

- **A2.** Agotar diagnósticos sobre data en disco antes de reprocesos caros. (historia: A2)

- **A3.** Todo campo de distancia documenta desde qué punto mide; usar `final_hotspot_dist_km`. (historia: A3)

- **A4.** Un solo juego de umbrales por sensor; la variación por volcán es geometría. ⚠️ S158 R2: en VIIRS 750 MIROVA sí admite píxeles excluidos y ROI desplazables; si excluye algo en Chile es SIN DATO. (historia: A4)

- **A5.** Valores MIROVA oficiales (KML, OSF) son datos: usarlos tal cual; divergir sólo con experimentos en `experimental`. (historia: A5)

- **A6.** Trazar callers al concluir comportamiento. El ejemplo drifteó (S127): la función hoy es `get_detection_anchor()` (`get_effective_vent` es alias sin llamador, D17); la lección vale entera. (historia: A6)

- **A7.** El ejemplo es OBSOLETO (S125; hoy `diag_sigma_bg_k`, `diag_eff_threshold_k`, `diag_nti_std`). Lección: «no calculado» ≠ «calculado pero no persistido». (historia: A7)

- **A8.** Verificar data fresca (reprocesar un día con código actual) antes de asumir el problema de un handoff. (historia: A8)

- **A9.** MIROVA = Torino + Firenze + Sapienza (Coppola, Laiolo, Massimetti, Campus, Aveni, Cigolini). NO MIROVA: INGV Catania (Di Bella, Del Negro...) ni CNR-IMAA Potenza (NHI). Lista: `~memory/reference_papers_mirova_canonical.md`. (historia: A9)

- **A10.** ⚠️ S190 (A113; auditoría Codex ronda 2, F4-114, verificada): «`vrp_mw` = `pc.vrp_mw`» no vale si la suma es negativa: `pipeline/store.py` lleva `vrp_mw` a 0 y deja negativo `primary_cluster.vrp_mw` (1 de 10.625 records de la vía con cúmulo: Nevados de Chillán MODIS_TERRA 2025-11-18 03:00, 0 contra -0,032 MW; D36 «Almacén»). Rebajada en su premisa (S147, D32): `pc.vrp_mw` NO es «lo que MIROVA reporta» en K (MIROVA suma todos los píxeles alertados). En la vía, los tres sensores, `vrp_mw` = `pc.vrp_mw` = la suma de todos los alertados, y el tablero publica `pc.vrp_mw` (la vía está eximida del núcleo `f5_core_vrp_mw`, S180); el núcleo de VIIRS 375 (S132) sólo actúa sobre records K residuales (cita vigilada por el guard G8). (S186; historia: A10)

- **A11.** Universo MIROVA = CONS + OCR; OCR es complemento; `FALSO_POSITIVO_OCR` es etiqueta del scraper, no de MIROVA. (historia: A11)

- **A12.** El ejemplo es FALSO (S128/S131): ΔT reales Láscar 16,9 K, Isluga 8,3 K. ⚠️ S158 R2: «Coppola 2024 L1129» no respalda el kernel-bg. Lección vigente: el patrón térmico decide, validar por A/B (A19). (historia: A12)

- **A13.** FALSA (S124): Villarrica no tiene distancia fija 0,84; el campo está cuantizado a la celda de grilla (D15). (historia: A13)

- **A14.** Buscar todas las variantes de nombre del CSV (`PlanchonPeteroa`, `Puyehue-Cordon Caulle`, `Nevados de Chillan`). (historia: A14)

- **A15.** `timeout >= duración_esperada × 1.3`. (historia: A15)

- **A16.** Pre-escribir scripts de audit mientras corren workflows. (historia: A16)

- **A17.** OBSOLETA desde S77: `sync-mirova-csv.yml` automatiza el CSV. Ojo (S125): `data/mirova_reference/registro_vrp_ocr.csv` está congelado; el vivo es `.../mirova_v1_snapshot/registro_vrp_ocr.csv`. (historia: A17)

- **A18.** Un preview offline no predice la selección de cúmulo: validar con reproc real. (historia: A18)

- **A19.** El patrón térmico no es universal (Tupungatito, anillo glaciar, empeora con kernel-bg): decidir por volcán con A/B. (historia: A19)

- **A20.** R2 con centroide no aplica a anomalías difusas (PCC); validar por magnitud agregada + geometría (D7). (historia: A20)

- **A21.** Las bandas de los gates R2 dependen del régimen (`docs/R2_GATES_BY_REGIME.md`). (historia: A21)

- **A22.** PP es bimodal en selección de cúmulo: multi-caso (3 a 5 ALERTAs) y reportar la moda. (historia: A22)

- **A23.** D9 reabierta en parte (S146): sigue viva sólo la co-validación del path D sobre fondo frío; gate por `t_bg` descartado; el tope de 5 MW recorta sin medir que lo recortado sea artefacto, el código MIROVA V750 no lo tiene (S158) y bajo K casi no actúa (S160). ⚠️ S193 (F10-107): la vía, producción en los tres sensores, no tiene tope (70 records MODIS de la vía sobre 5 MW; marca S193 de D9). (historia: A23)

- **A24.** El TIF de MIROVA no es VRP por píxel sumable (D6). (historia: A24)

- **A25.** `git fetch origin --prune` al inicio; `git log main` local no refleja `origin/main`. (historia: A25)

- **A26.** Calidad sobre tokens (S70-2): subagentes, skills y verificación sin recortar; evitar re-lecturas, polling y salidas gigantes. (historia: A26)

- **A35.** Valores numéricos de notas Vault `ai_generated` se cotejan contra el PDF (UserGuide > Coppola 2025 > papers históricos > Vault). (historia: A35)

- **A36.** OBSOLETA desde S102/S103: el pipeline ya no aplica sec³ (nadir fijo); seguirla mete un factor espurio. (historia: A36)

- **A37.** MODIS marca saturación con `SI=65533`, VIIRS con el bit 2 del quality flag: leer el UserGuide de cada sensor. (historia: A37)

- **A38.** Antes de borrados masivos (>10 archivos o >50 MB): inventario, tag `pre-<scope>-cleanup` + push, confirmación. (historia: A38)

- **A39.** Claude mergea PRs con `mergeStateStatus=CLEAN`, checks verdes y 0 regresiones (alta criticidad: confirmar); fallback `gh api --method PUT .../pulls/<N>/merge`. Enmienda S142: «0 checks» recién abierto es SIN DATO (`gh pr checks <N> --watch`); tras editar un documento, `grep -rl <archivo> tests/` y suite completa. Enmienda S193 (decisión de Nicolás, 2026-11-21: los PR que Claude recomienda se mergean sin pedir permiso, porque siempre se puede volver atrás): la dueña del loop mergea sin pedir «mergea #N» los PR que recomienda (CLEAN, CI verde, ficha al mergear, `--match-head-commit`) e informa después; lo dudoso se pregunta igual, y A45 para EMPEZAR un cambio y las decisiones científicas siguen siendo de Nicolás. (historia: A39)

- **A40.** Búsqueda bibliográfica dirigida: manual `investigacion` (OpenAlex) > orquestadores con WebSearch. (historia: A40)

- **A41.** `Claude_in_Chrome` sirve para Perplexity Pro navegando a `perplexity.ai/search/new?q=<...>&sources=scholar`. (historia: A41)

- **A42.** OBSOLETA desde S74: la causa del HTTP 422 era el «Norway Problem» (A43): quotear `"on":`. (historia: A42)

- **A44.** Un worktree dedicado por subagente paralelo que toque git. (historia: A44)

- **A45.** Tag defensivo + push y confirmación explícita de Nicolás antes de tocar `pipeline/process_*.py`, `store.py` o `mirova_equivalent.yaml`. (historia: A45)

- **A46.** Dos representaciones del punto caliente (`hotspot_*` vs `primary_cluster.*`) son vector de bugs: auditar los gates downstream (F47 H4). (historia: A46)

- **A47.** Reproc local nunca paralelo sobre el mismo `data_subdir`; JSON corrupto: `git checkout origin/main -- <archivo>`. (historia: A47)

- **A48.** Validar la convención antes de aceptar heurísticas de un subagente (`VIIRS_SNPP/NOAA20/NOAA21` = 375 m; `VIIRS_*_750` = M-band). (historia: A48)

- **A49.** Al insertar código entre dos estructuras, revisar con `git diff` que el `return` anterior sigue intacto. (historia: A49)

- **A50.** Antes de llamar «pre-existente» a una falla, comparar con `git show origin/main:<archivo>`. (historia: A50)

- **A51.** Auditoría completa cada 20 sesiones (`docs/AUDIT_S<N>.md`); con >3 contradicciones, consolidar antes de features. (historia: A51)

- **A52.** Worktrees no-main pueden estar atrasados: `git fetch origin --prune && git log --oneline HEAD..origin/main`. (historia: A52)

- **A53.** Cap de 12 PRs por sesión (soft) y 20 (hard); persistencia in-vivo de todo hallazgo. (historia: A53)

- **A54.** El gap de precisión vs MIROVA es mayormente metodológico (S86: 95,4 % de los «FP» son anomalías reales): clasificar la categoría (a/b/c/d) antes de un «fix de precisión». Matizada por A69 en nevados. (historia: A54)

- **A55.** Un gate «intra-radio por path» exige verificar que el frontend no lo hace ya y qué categoría física filtra. (historia: A55)

- **A56-A60.** Reglas preventivas NRT (S82) en `docs/META_RULES_S80.md`. (historia: A56-A60)

- **A61.** Auditar detección incluye el eje espacial: lat/lon contra el cráter y el TIF de MIROVA, no sólo distancias. (historia: A61)

- **A62.** La insistencia del experto es señal: asumir error y refutarlo con datos (Chrome MCP, `../mirova-tif-archive`). (historia: A62)

- **A63.** Consolidar config no debe revertir fixes deliberados: revisar `git log -S` y dejar un test de regresión. (historia: A63)

- **A64.** Blindar la red NASA en auth y descarga: circuit-breaker por host (#364); ConnectTimeout no se reintenta, ReadTimeout sí. (historia: A64)

- **A65.** Hangs de CI: instrumentar con markers `print(..., flush=True)` por etapa antes de adivinar el fix. (historia: A65)

- **A66.** Nadir fijo adoptado en MODIS (#354), pero no es «clon literal» (S138): el paper remuestrea a 1 km (`ENABLE_UTM_REGRID = False`, D17 abierta). ⚠️ S190 (F1M-111): ese flag sólo rige en la guardia K; MODIS de producción corre la vía, que sí remuestrea a la grilla de 1 km de MIROVA (`mirova_v750_codigo.py::remuestrear_grilla`) y vuelve antes de llegar al flag. Lección vigente: A/B de 3 brazos con criterio pre-registrado. (historia: A66)

- **A67.** Nadir fijo VIIRS adoptado (#368, #373), misma salvedad D17. Cambiar área o escala cambia también la detección: verificar FN por record. (historia: A67)

- **A68.** Ante «sobre-detección», separar display de over-detección real; el proxy `t_bg<270K` está contaminado por altitud. (historia: A68)

- **A69.** Los paths de MIR absoluto son vulnerables al gradiente topográfico de los nevados; el NTI lo atenúa pero no lo cancela (S128), el ETI sí. El Test 1 integrado que culpaba está apagado desde #850; parte del mecanismo puede seguir por D22 (SOSPECHA). `compute_test1_nti` está flag-OFF (S125). Pregunta siempre: ¿MIR absoluto o NTI? (historia: A69)

- **A70.** Auditar el offset direccional con mediana (Δlat, Δlon, rumbos), por sensor y por path. (historia: A70)

- **A71.** Probes con reintentos pueden bloquear la cuenta Earthdata; nunca manipular credenciales de Nicolás. (historia: A71)

- **A72.** Fix de algoritmo sobre fix de display: artefacto → no generarlo; señal real sub-umbral (cat-b) → display legítimo. (historia: A72)

- **A73.** Gatear decisiones binarias sobre el first-pass dentro del inner, no sobre agregados contaminados. (historia: A73)

- **A74.** Verificar el índice absoluto antes de concluir «normalización rota». (historia: A74)

- **A75.** Probe de atribución por etapa con monkeypatch read-only. (historia: A75)

- **A76.** MIROVA publica artefactos solares diurnos en su producto por volcán: OCR VIIRS 375 alto en pasada diurna cerca del mediodía es sospechoso. La cita «Coppola 2023 §2.5, ~5 %» está CORRUPTA (S146). ⚠️ S158: VIIRS 750 sí tiene gate automático (sun-glint bajo 12°). (historia: A76)

- **A77.** «Erupciona pero VRP no lo ve»: revisar MIROVA OLI/MSI (SWIR alta resolución, NHI); el foco puede ser sub-píxel. (historia: A77)

- **A78.** Explosiva ≠ efusiva: escanear `nti_max` multi-sensor antes de concluir FN. (historia: A78)

- **A79.** Al adoptar un parámetro, verificar el evento específico que lo motivó, no sólo la métrica agregada. (historia: A79)

- **A80.** `nti_max` plano (~-0,9) sirve de sanity check, pero NO discrimina real de artefacto (S116, AUC 0,251). (historia: A80)

- **A81.** El bug A46 es bidireccional: medir ambas caras contra MIROVA y preferir el fix unidireccional. El 2.527 es del corpus de junio (A90); el «NO destapar» NdC hereda la rebaja de A82. (historia: A81)

- **A82.** El «irreducible / agotado» NO vale: rebajado en S124 (eje geométrico, D17), S138 (sólo bajo banda 21 y D22), S146 (sin tasa base), S151 (banda 22 en Láscar) y S157 (K en MODIS fuera de Láscar); MODIS cambió de vía en S172. Qué hacer con D11 lo decide Nicolás. (historia: A82)

- **A83.** Rebajada (S146): el AUC 0,859 no tiene script y su etiqueta es «MIROVA publicó» (re-medido 0,762; 0,554 dentro de volcán y sensor). No apaga la búsqueda de un discriminante real vs artefacto. (historia: A83)

- **A84.** Lo medido sigue (ctx_cluster de Llaima y Lastarria indistinguibles; A/B de S106 descartado); el «irreducible» heredado de A82 no. (historia: A84)

- **A85.** Lección vigente: medir el daño antes de agregar una cerca geométrica. El «0 robos en 214» está observado (B-03); bajo la regla de la anomalía mayor (Nicolás, 2026-10-09) un cúmulo lejano más fuerte no es robo. La nota S153 (MODIS ene-jun 2026 escrito con los gates intra-radio) quedó OBSOLETA con #883: los 4.286 records MODIS de ene-jun 2026 de los 11 Tier A tienen `processed_utc` de 2026-10 (main `f36a8fb98`, S174). (historia: A85)

- **A86.** Anclar «hoy» a la hora del servidor (`gh api -i <repo>` → header `Date`). (historia: A86)

- **A87.** El ejemplo quedó SIN VERIFICAR (S146), no usarlo como evidencia (D31). Lección vigente: un flag que se apaga no prueba que el problema se fue; verificar el mecanismo en los records. (historia: A87)

- **A88.** Data que pasa a alimentar el frontend deja de ser descartable en el mismo PR. (historia: A88)

- **A89.** «No aparece» casi nunca significa que no esté: trazar cómo lo lee el código; flags desde `pipeline.profile`, nunca del YAML. (historia: A89)

- **A90.** Un conteo absoluto sobre un corpus vivo no se compara entre sesiones: registrar proporción y ventana (el corpus crece también hacia atrás). (historia: A90)

- **A92.** Un guard por subcadena da falso verde: exigir frontera de palabra y barrer con `experiments/_s133/auditar_guards_por_subcadena.py`. (historia: A92)

- **A93.** Un radio no es una posición; «verdes» no es una ventana; un pareo no es el conjunto que dice contar. (historia: A93)

- **A94.** Un caso de referencia justifica investigar, no priorizar; medir en la unidad del operador (la noche). (historia: A94)

- **A95.** Un cierre hereda las premisas de su lectura: comprobarla en el PDF renderizado a imagen (`get_pixmap(dpi=200)`), no en la capa de texto. (historia: A95)

- **A96.** Nunca `git stash pop` sin mirar `git stash list`; `git cherry` da falsos «sin integrar» con squash: verificar por contenido. (historia: A96)

- **A97.** Atribuir un mecanismo simulando la etapa siguiente con el predicado literal del dashboard. (historia: A97)

- **A98.** La brecha de paridad es sobre-publicación, no recall (874 de 877 noches); toda métrica lleva negativos limpios. (historia: A98)

- **A99.** Rebajada (S146): el 0,995 es producto de dos factores opuestos y compensa entre volcanes (0,66 a 1,39); ya no apaga la búsqueda en k, área, banda o Planck. (historia: A99)

- **A100.** Con K el `keep_peak` del Test 1 no actúa (0 records con fuente `test1`/`test1_roi` desde #883); el «nunca apagarlo solo» valía para el detector anterior. El keep-peak focal (`FOCAL_CLUSTER_KEEP_PEAK`) es otro mecanismo y hoy no actúa en producción (S174, main `f36a8fb98`): en VIIRS 750 y en la segunda llamada de MODIS sólo corre con fuente `test1` (0 de 73.620 records de los 11 Tier A); la primera de MODIS (`pipeline/process_modis.py:1356`) es del camino K, que la vía salta (74 de 74 records MODIS desde el 2026-11-02 18 UTC con `via_codigo_mirova: true`). Sigue vivo en la guardia K y en los records que caen a K (`sin_grilla`, `sin_mxd03`). (historia: A100)

- **A101.** Las citas `file:line` se remapean por contenido (`scripts/remapear_citas.py`), salvo las históricas deliberadas (A6, A49). (historia: A101)

- **A102.** Al corregir una función, buscar también las copias en línea de su lógica. (historia: A102)

- **A103.** La pérdida de vecinos tibios está en la detección, no en el ensamblado (dETI 52 de 52; BT 18 de 18). (historia: A103)

- **A104.** Una métrica con ventana que cruza #535 (2026-08-28 23:00 UTC) mezcla dos regímenes: medir por tramo. (historia: A104)

- **A105.** El OSF v2.5 NO está supervisado a mano (Coppola et al. 2026, Sci. Data p. 7): sus conteos no valen para el NRT. (historia: A105)

- **A106.** Corregida (S144): GeoTIFF VIIRS 375 de MIROVA en UTM nativo sólo del 2026-09-14 06:36 al 2026-09-15 06:24, después EPSG:4326; leer la hora de adquisición y desconfiar de md5 repetidos. (historia: A106)

- **A107.** Una cota de distancia escalar sirve para descartar, no para identificar el objeto. (historia: A107)

- **A108.** Un run 100 % verde no prueba cobertura pareja: contar pasadas por brazo (`bajar_tramos.py --estricto`). (historia: A108)

- **A109.** Medir contra un producto del mismo gránulo infla por selección: usar otra pasada de la misma noche (45 a 120 min). (historia: A109)

- **A110.** Un control se valida midiendo su nulo sobre datos sin nada que detectar; preferir controles que se cancelan por construcción. (historia: A110)

- **A111.** Un cierre sin respaldo citable es una creencia: correr el script, pedir numerador, denominador y ventana; sin respaldo ≠ refutado. (historia: A111)

- **A112.** Una línea base se corre sobre un árbol quieto; si hubo edición durante la corrida, se descarta. (historia: A112)

- **A113.** Una rebaja se propaga a los hijos en el mismo PR (`grep` de número, frase e ID), con marca al inicio y el texto viejo conservado. (historia: A113)

- **A114.** Una palanca que satura la métrica esconde las demás: estratificar antes de medir. (historia: A114)

- **A115.** Un umbral se le pregunta a la referencia: `mirova_equivalent` contra MIROVA; `experimental` contra OVDAS y SWIR. (historia: A115)

- **A116.** Medir cuántos casos mueve un cambio antes de llamarlo arreglo, y que el instrumento puede dar ≠ 0 antes de creerle a un cero. (historia: A116)

- **A117.** Un perfil derivado se vigila por dirección (`tests/test_guard_laboratorio_no_mas_ciego_s147.py`). ⚠️ S157: el laboratorio NO es idéntico al operacional: quedó con el detector anterior y en MODIS ve menos (6 de 39 protegidas contra 39 de 39); el guard sólo compara pisos. (historia: A117)

- **A118.** Un flag de umbral o geometría llega a todos sus consumidores (caja ROI1 al segundo pase, arreglado S149); un evaluador sólo ve los estratos que etiqueta. ⚠️ S160: la caja, medida en S151 sobre K, NO CUMPLE (veto). (historia: A118)

- **A119.** Antes de usar los CSV de MIROVA, mirar desde cuándo sirve cada canal (tabla sana desde marzo; OCR mal calibrado hasta 2026-06-11; VIIRS por pasada desde abril; enero no se usa; hitos en `scripts/calidad_referencia_mirova.py`). ⚠️ S151: el «86 % en enero» era Tupungatito en el denominador; «0 alertas MODIS dependen del OCR» es falso, son 5 hoy. (historia: A119)

### Explicar como geólogo, no como programador

1. Primero el fenómeno físico (qué pasa en el volcán, el píxel, la atmósfera, el fondo), en lenguaje natural.

2. Después el mecanismo del pipeline y si tiene sentido frente al fenómeno.

3. Al final, sólo los números y fórmulas necesarios.

4. El «por qué» antes del «cómo»; nombrar el trade-off FP vs FN y su costo.

5. Tablas y métricas agregadas sí; derivaciones largas viven en papers y comentarios de código.

6. Nunca adivinar un valor físico o instrumental: ir a mirarlo.

### Arquitectura

- `frontend/`: `index.html`, `diario.html`, `mosaico.html` live, cada una con su copia de helpers
  (`mirovaEqVrp`): un cambio de display se replica en las 3 (S92). `comparacion.html` es pública desde la ficha v1.28 (pestaña «Vía, K y MIROVA»), sin
  `mirovaEqVrp` a propósito. Verificar en navegador real. GitHub Pages despliega en push a `frontend/**`.

- `volcanoes.yaml`: 45 volcanes; 11 Tier A con serie continua (sin hueco nov-ene tras #883); 34 fuera del cron del NRT (⚠️ S190, F6-120: 32 activos;
  OlcaParuma y Putana salieron de la matriz el 2026-11-17, `active: false`, por no estar en la RNVV), que corren
  a diario con la vía (`sombra-34.yml`, `data/sombra_34/`) y se muestran en el tablero (ficha v1.26). (S186)

### Skill triggers (OBLIGATORIO invocar antes de actuar)

| Situación | Skill / regla |
|---|---|
| Bug, FP/FN inesperado, anomalía, regresión | `superpowers-systematic-debugging` |
| Fix de >20 líneas en `pipeline/`, experimento nuevo | `writing-plans` (+ `test-driven-development`) |
| Paso atrás metodológico | `superpowers-brainstorming` |
| Ejecutar un plan escrito | `executing-plans` |
| Editar `pipeline/process_*.py` o `scan_geometry.py` | `test-driven-development` |
| Declarar listo, pushear a main, cerrar item | `verification-before-completion` |
| `enable_*: true` en `mirova_equivalent.yaml` | `superpowers-brainstorming` + R2 pixel-level (`docs/PROCESS_RULES_S33.md`) |
| A/B con «mejora» >30 % | debugging + R3 audit independiente (`experiments/76_audit_independent.py`) |
| Tocar `pipeline/audit_metrics.py` | R1 + R7: tests sintéticos antes (`tests/test_audit_metrics.py`) |
| 2+ investigaciones independientes | `dispatching-parallel-agents` |
| «automatiza X», «cada vez que Y» | `update-config` |
| DataFrames/HDF grandes; script >5 min | `pandas-pro`; `python-performance-optimization` |
| A/B con profile flag | template `.github/workflows/_archive/reproc-ab-p3-1.yml` + 2 perfiles con `data_subdir` aislado |
| Cerrar sesión con learnings | `revise-claude-md` + `anthropic-skills:consolidate-memory` + `docs/SESSION_CLOSE_CHECKLIST.md` |

Si dudas si una skill aplica, invócala. Todo hallazgo se persiste en el momento, no al cierre.

### Glosario obligatorio

- **TP**: ambos detectan. **FP**: sólo nosotros (lago tibio, nube fina, nieve). **FN**: sólo MIROVA, lo más
  grave. **TN**: ninguno.

- **Cluster vs pixel**: ⚠️ S158: MIROVA cuenta y suma **píxeles** alertados, no regiones; el «factor 42» de
  S23 es falso (`docs/AUDIT_S158.md`). (historia: Glosario)

- **Precision** = TP/(TP+FP). **Recall** = TP/(TP+FN), medido contra MIROVA en las dos direcciones (criterio de
  victoria, Nicolás 2026-10-13, `docs/MISSION.md`): ninguna alerta protegida (≥1 MW) se pierde; rige la lectura
  A (D-4, #782); alertas VIIRS 375 ≤0,05 MW cuentan como «MIROVA no vio nada» (D-9, #811). **F1**: media
  armónica. **Ratio ours/mirova**: mediana = sesgo.

- **Tier A/B/C**: ≥30 / 5 a 29 / <5 refs. **vent-path**: un píxel del cráter. **eruption-path**: clúster.
  **σ_bg**: desvío en el anillo. **Path A/B/C**: BT / NTI absoluto (>-0.8) / NTI relativo.

### Regla de delegación (control de contexto)

Lecturas de archivos >500 líneas o de varios archivos → subagente `Explore` con resumen <500 tokens. Salidas
de auditoría largas → leer el JSON del snapshot. Investigaciones paralelas → `dispatching-parallel-agents`.
Estado entre sesiones → memoria. No re-leer archivos sin cambios.

### Constraints técnicos

- ⚠️ S190 (F1M-112): `pyhdf` importa y lee HDF4 en Windows con el entorno conda `vrp` y su `Library\bin` en el PATH (sin ese PATH sale con código 127 y sin mensaje); bajar gránulos sigue pidiendo Actions, porque el token de Earthdata existe sólo como secreto. Texto anterior: `pyhdf` roto en Windows: MODIS sólo en Actions Linux. LANCE NRT ~3 h. NOAA-20: buscar v2 y v2.1.

- **Credenciales**: el NRT usa `EARTHDATA_TOKEN` (rotación cada 50 días; fecha vigente en `C:\Users\nmend\OneDrive\Escritorio\claude\REGISTRO_CREDENCIALES.md`). El par usuario/clave de los secretos
  está VENCIDO y bloquea la cuenta (A71): workflows nuevos sólo por token, copiando el `env` de `nrt.yml`.

- **Concurrency**: quien hace `git push` a main lleva `group: push-main` **o** su propio retry
  `pull --rebase` + `push`, no ambos; en `nrt.yml` el grupo va a nivel workflow. Contrato:
  `tests/test_guard_declarado_vs_efectivo_s131.py::test_g4_pusher_push_main_o_retry`.

- Frontend: ⚠️ S216 (verificador de #1244): lo de «no `vrp_mir_mw`» resultó falso; ver la sección S216 al final. ⚠️ S190 (A113; auditoría Codex ronda 2, R1, verificada EN PARTE): el gráfico no lee `vrp_mw` del record sino `primary_cluster.vrp_mw` (`vrpTablero` → `mirovaEqVrpDisplay` → `mirovaEqVrp`), o el núcleo F5 en records K; `r.vrp_mw` sólo sin `primary_cluster`. Lo de «no `vrp_mir_mw`» sigue cierto. Texto anterior: VIIRS 375 grafica `vrp_mw`, no `vrp_mir_mw` (S12).

- Matrix de fechas sobre el mismo JSON: `max-parallel: 1` o chunks + merge (S25).

### Estado (puntero, NO duplicar estado acá)

2. `MEMORY.md` del proyecto (memoria del agente).

3. Última auditoría: `ls docs/AUDIT_S*.md | sort -V | tail -1` (no hardcodear el número).

4. `docs/MIROVA_DIVERGENCES.md`: catálogo vivo; el estado de cada D está en su encabezado. D9 salió de la lista
   de cerradas en S146 (A23); qué hacer con D11 y si D12 se cierra lo decide Nicolás (S157). (historia: Estado)

5. `docs/SESSION_INDEX_CONSOLIDATED_S80.md`: ancla histórica S1-S80.

6. `docs/SINTOMAS.md` (S157): antes de proponer una palanca, leer el síntoma.

## S214, 2026-12-06: texto que salió del CLAUDE.md por la auditoría integral S213

> **Qué es.** Hallazgo E-706 de la auditoría integral S213 (CONFIRMADO por el verificador del frente E, gravedad 1;
> `experiments/_s213_audit/ve/VEREDICTO.md`, rama `loop/activo`): la regla A119 decía «son 5 hoy» sobre una medición
> de S150 y S151, sin fecha ni ventana. El verificador midió 2 con la copia de la referencia de main `e956bd923`
> (script `m706_ocr_modis.py` y salida `m706_salida.txt` de `experiments/_s213_audit/ve/`, rama `loop/activo`: Láscar 2026-05-05 19:30 y Nevados de
> Chillán 2026-10-30 07:15). El `CLAUDE.md` dice ahora las dos cifras con su fecha; este es su texto anterior, al
> commit `49bc22106` de main.

### Reglas operacionales A1 a A119 (estado vigente)

- **A119.** Antes de usar los CSV de MIROVA, mirar desde cuándo sirve cada canal (`scripts/calidad_referencia_mirova.py`). S151: el «86 % en enero» era Tupungatito en el denominador; «0 alertas MODIS dependen del OCR» es falso, son 5 hoy.

## S216, 2026-12-09: texto que salió del CLAUDE.md por el verificador de #1244

> **Qué es.** El verificador limpio de #1244 (`D:/vrp-trabajo/temporales/s216/verif_1244/VEREDICTO.md`) encontró que
> la viñeta «Frontend» de Constraints técnicos negaba algo que el código hace: las tres copias de `mirovaEqVrp`
> (`frontend/index.html:1358`, `frontend/diario.html:287`, `frontend/mosaico.html:290`, en main `2af37b30e`) hacen,
> sin `primary_cluster`, `r.vrp_mw ?? r.vrp_mir_mw ?? 0`, así que si falta `vrp_mw` el gráfico sí lee `vrp_mir_mw`.
> Con los datos de hoy ese respaldo no se usa: 0 de 304.828 records de `data/mirova_equivalent`, `data/sombra_34` y
> `data/historia_34` no tienen cúmulo y tienen `vrp_mw` nulo o ausente (290.008 no tienen cúmulo; script
> `D:/vrp-trabajo/temporales/s216/claudemd/medir_respaldo.py`). Lo que sí no tiene respaldo a `vrp_mir_mw` es
> `isValidDetection` (`frontend/index.html:1834`). El `CLAUDE.md` dice ahora las dos cosas; este es su texto
> anterior, al commit `2af37b30e` de main. Prueba: `tests/test_claudemd_respaldo_vrp_mir_s216.py`.

### Constraints técnicos

- Frontend: el gráfico lee `primary_cluster.vrp_mw` (`vrpTablero` → `mirovaEqVrpDisplay` → `mirovaEqVrp`), o el
  núcleo F5 en records K; `r.vrp_mw` sólo sin `primary_cluster`; nunca `vrp_mir_mw`.

## S224 (2026-12-14): texto que salió del CLAUDE.md

- Reglas científicas, VRP TIR. Antes decía: «- **VRP TIR (I05)**: Stefan-Boltzmann puro (Ec. 5 de Aveni 2024); D3
  abierta.» Salió porque la línea no decía que la VRP TIR no se publica (la vía publica sólo la MIR) ni que el mismo
  grupo reemplazó la Ec. 5 de 2024 por la Ec. 9 de Aveni et al. 2025, que S223 usó en el laboratorio (VRP TIR con I5,
  negativo en 7 áreas; la Ec. 5 dio 0,74 veces la Ec. 9). Marca en `docs/DRIFTS_S17.md` (D3) y `docs/HYPOTHESIS_LOG.md` (H14).
