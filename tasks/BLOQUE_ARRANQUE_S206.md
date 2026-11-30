# Bloque de arranque S206 (escrito por S205, 2026-11-30 ~00:45 UTC)

> El bloque anterior (S205, escrito por S204) queda como histórico en `tasks/BLOQUE_ARRANQUE_S205.md`. Detalle de S205
> en la bitácora `tasks/LOOP_OBJETIVOS.md` §6 (entrada S205, arriba) y en la nota viva
> `D:\vrp-trabajo\temporales\s205\s205_nota_viva.md`. S205 cerró por contexto.
> **Estado fijado con trabajo en curso:** la NRT despachada a mano `46330213117` (00:39 UTC del 30-nov, head
> `be354734f`, la primera con el arreglo de #1146) seguía en cola de GitHub; nadie la vigila. Ninguna cadena de
> merge, agente, vigilante ni Codex quedó viva.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.130** (#1151, #1153 a #1156 de S205) | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| #1151 residuales del respaldo LANCE | mergeado v1.126 (2026-11-29 07:34 UTC) | suite local 5.075/0 (`D:\vrp-trabajo\temporales\s204\pytest_lance_completo5.txt`) |
| #1153 descarga CSV de tablas | mergeado v1.127 (08:14 UTC); **verificado en Pages** (Chillán: «CSV», «CSV de lo que se ve», «CSV del período», «JSON») | `frontend/descargas.js`, `tests/test_tablero_descargas_s205.py` |
| #1154 Standard parcial tapa NRT (#1146) | mergeado v1.128 (22:38 UTC), CI verde con batería | `pipeline/fetch.py` (`_intentos_por_tipo`, `_complementa_nrt`, `_unir_por_minuto`, `_un_intento_cmr`); 18 pruebas `tests/test_standard_parcial_nrt_s205.py`; mutaciones 12 atrapadas + 1 equivalente (`D:\vrp-trabajo\temporales\s205\std\mutar.py`); verificador limpio 2 pasadas, APRUEBA (`D:\vrp-trabajo\temporales\s205\std\verif\INFORME_VERIFICADOR.md`) |
| **Efecto de #1154 en producción** | **SIN VERIFICAR**: falta ver en la NRT `46330213117` (o la siguiente) la línea `SEARCH_STD_PARCIAL [MODIS_TERRA_L1B 2026-11-26]` y el record de Chillán 2026-11-26 13:10 MODIS_TERRA en `data/mirova_equivalent/NevadosDeChillan.json` | a las 21:4x UTC del 29-nov el Standard Terra del 26 seguía en 145/288 y sin record 13:10 |
| #1155 vista diaria y comparación | mergeado v1.129 (00:16 UTC del 30-nov); leyenda común en `diario.html` (`frontend/leyenda_comun.js`); `comparacion.html` sólo con «Vía, K y MIROVA» | verificado en navegador local; Pages publicó `leyenda_comun.js` (200) |
| #1156 página del volcán y grilla | mergeado v1.130 (00:39 UTC); gráfico único con selector y «Ampliar», miniaturas bajo el gráfico, «Mostrar 20 más», 32 preliminares plegables, historia de los 32 a pedido (`frontend/vista_grafico.js`, `tabla_pasadas.js`, `grilla_preliminares.js`, `historia_34.js`) | verificado en navegador local (alto de 6.200 a 5.008 px; Ampliar y Esc); Pages sirve los cuatro módulos desde las 00:41 UTC (200); falta mirarlo en navegador sobre Pages |
| #1152 acta ronda 6 | BORRADOR, espera a Nicolás | rama `s204-acta-r6` |
| #1106 audit fuera de banda | predicción local VERDE (worktree de main, datos al 29-nov, ventana 2026-09-30 a 2026-11-29). **Ningún workflow lo cierra solo**: cerrarlo a mano tras el audit del lunes 30-nov si da VERDE | `gh run list --workflow audit-weekly.yml` |
| #1146 | diagnosticado (comentario en el issue) y arreglado por #1154; **no cerrar** hasta ver la pasada 13:10 en producción | issue #1146 |
| #1141 | cerrado 2026-11-28 08:17 | `gh issue view 1141` |
| Propuesta del tablero | publicada: `D:\vrp-trabajo\temporales\s205\propuesta_tablero\PROPUESTA_TABLERO.html` y https://claude.ai/artifact/MXG5mzpSnREdymcTZfh4Ta; Nicolás aprobó todo («continúa con todo lo que propones, usamos mosaico y vista diaria») y quedó hecho en #1153, #1155 y #1156 | |
| Pendientes de paridad y experimental | lista con fuentes: `D:\vrp-trabajo\temporales\s205\pendientes\PENDIENTES_PARIDAD_Y_EXPERIMENTAL.md` | entregada a Nicolás en el chat |
| Confiabilidad de los 32 | `D:\vrp-trabajo\temporales\s205\reproceso\confiabilidad_32.py` (salida `.txt` y `.json`) | ver §d |
| Disco | C: 25 GB, D: 14 GB (`pagefile.sys` 39,5 GB en C:) | `df -h` |
| Sin commitear en `loop/activo` | sólo lo ajeno de siempre: `experiments/_s140/`, `_s160_espacial/_censo_s159/` y `data/`, `experiments/_s176_codex/` (nunca tocar) | `git status --porcelain` |
| Worktrees de S205 | todos quitados (s205-audit, s205-tablero, s205-std, s205-vista-volcan, s205-diaria-comp); contenido verificado en main | `git worktree list` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Acta de la ronda 6 (#1152) | aprobar / cambiar | Aprobar con las decisiones 2 y 3 |
| 2 | R6C-105: CMR con 503 lentos pasa el paso de 50 min | (a) plazo total de red por proceso también para CMR / (b) aceptar con vigilancia | **(a)**, sin urgencia |
| 3 | Residuales de gravedad 2 del respaldo (R6C-102, 103, 109) | aceptar / arreglar | Aceptar |
| 4 | H2 de #1154: con Standard a medias Y el NRT de CMR sin la pasada (catálogo congelado), LANCE no la recupera; cambiarlo revierte la regla sellada de S203 (`test_estandar_de_cmr_no_consulta_lance`) | aceptar el límite / consultar LANCE también con Standard (sólo hoy y ayer) | Aceptar por ahora; reabrir si otro congelamiento deja una protegida fuera |
| 5 | Anomalías de los 32 sin MIROVA: qué revisar en imagen | Calbuco y Osorno (mismas noches con dos sensores, 6 y 8-abr-2025, y ambos más de 1 MW el 9-abr), Mentolat (6,2 MW el 24-nov-2025), Guallatiri e Irruputuncu (persistentes y débiles), lagos (Laguna del Maule, Carrán) | Que OVDAS mire esas fechas; publicar los 32 sin rótulo sigue esperando D1 a D15 |
| 6 | Heredadas | #813 (VIIRS de día), D-H (radios del edificio), MEJ-4, MEJ-8, D-D, D-C, MEJ-6, PAT en settings.json, licencia | ver `PENDIENTES_PARIDAD_Y_EXPERIMENTAL.md` |

**Ya decidido en S205 (no volver a preguntar):** «Sí, arréglalo» (#1146, 2026-11-29); «mergea #1154 cuando el CI pase
además continúa con todo lo que propones, usamos mosaico y vista diaria» (2026-11-29 ~21:45 UTC).

**Preguntas de Nicolás de S205 sin respuesta explícita:** ninguna. Respondidas en el chat: reproceso publicado (los 11
sí desde 2025-02-15; los 32 calculados en `data/historia_34/` y desde #1156 visibles a pedido), visuales del tablero
(propuesta y hecho), descargas (hecho), confiabilidad de los 32 (§d), lista de pendientes (archivo).

## c. Lo aprendido

- **REGLA GENERAL:** no correr la suite completa mientras otros agentes corren suites en la misma máquina: la batería
  V750-A cayó por `MemoryError` (C: casi lleno, el archivo de paginación no crece) y luego por `TimeoutExpired`; el CI
  de GitHub la pasó verde. Ante una falla así, leer el mensaje antes de culpar al cambio.
- **REGLA GENERAL:** un subagente que terminó pero dejó monitores propios repite notificaciones; detenerlo con
  `TaskStop` apenas entrega su veredicto.
- **Proyecto:** la regla S12 «Standard primero, NRT sólo si el Standard viene vacío» suponía que el Standard de un día
  llega entero. Falso: NASA lo publica por partes durante días (25-nov Terra 216/288 cuatro días después). Arreglado
  por #1154 para los últimos 10 días.
- **Proyecto:** ningún workflow cierra el issue del audit semanal; cerrar a mano cuando la corrida siguiente da VERDE.
- **Proyecto:** el cron externo del NRT es irregular (22:28 y nada a las 00:10 del 30-nov); para verificar un arreglo
  en producción, despachar `nrt.yml` a mano.
- **Proyecto:** el CI puede caer en `apt` (paquete `libhdf4-dev` sin bajar): `gh run rerun <id> --failed`.
- **Proyecto:** el arnés de `tests/test_tablero_falla_de_carga_r4fef.py` no tiene `MutationObserver`: un módulo de
  display nuevo debe tolerar su ausencia.

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** el Standard del 26-nov (Terra 145/288, Aqua 119/288) y el NRT de CMR (211/288) siguen incompletos
  a las 21:4x UTC del 29-nov; LANCE tiene 288/288.
- **SOSPECHA:** la NRT con #1154 recupera las 12 pasadas (8 Terra 13:10 del 26-nov, 4 Aqua nocturnas del 25-nov).
  Verificar en el log (`SEARCH_STD_PARCIAL`) y en los JSON. El 26-nov sale de la ventana de 7 días el 3-dic.
- **SOSPECHA:** las 14 pasadas Aqua nocturnas del 25-nov que el laboratorio no tiene (R6FN-110) son el mismo mecanismo.
- **CONFIRMADO (números de `confiabilidad_32.py`, sólo noches, cumbre a 5 km):** 608 detecciones en 222.767 pasadas;
  34 de 1 MW o más; 12 noches con dos sensores; en 30 de los 32 la cumbre publica bajo la tasa de falsas alarmas de la
  vía en los Tier A (MODIS 0,082 %, V375 3,021 %, V750 0,382 % por pasada); Guallatiri (89) e Irruputuncu (121) sobre
  ella, casi todo VIIRS 375 a unos 0,03 MW.
- **SOSPECHA:** Calbuco y Osorno el 6 a 9-abr-2025 comparten una causa regional (incendio o artefacto); sin mirar.
- **CONFIRMADO (del agente de #1155):** `diario.html` ya tenía scroll horizontal a 375 px (grilla de 440 px mínimo),
  anterior a S205. **SOSPECHA:** la leyenda del mapa de `index.html` sale unos 22 px a 1.024 px (no comparado con main).

## e. Ya cerrado, no rehacer

- #1146 diagnosticado: no es la guardia K ni la vía; es la búsqueda (Standard parcial). Comentario en el issue.
- El reproceso de los 32 está completo (32 archivos, 2025-02-15 a 2026-11-02, 100 % vía, 7 tandas, última #1080);
  desde #1156 el tablero lo baja a pedido.
- C: sin espacio por `pagefile.sys` (39,5 GB), no por el repo (`tmp_pack` sólo 25 MB).
- Descargas: ya existían dos «Exportar CSV» al pie; ahora hay acceso junto al título y en todas las tablas.
- Pestañas 1 a 3 de la comparación retiradas (#1155); el enlace de `index.html` ya no las nombra (#1156).

## f. Prompt para S206

```
Retomas VRP Chile como sesión dueña del loop (S206). Español de Chile, sin guiones largos, rutas absolutas.
Si te abrió otra sesión, mcp__ccd_session_mgmt__detach_session("self"). S205 cerró y no trabaja más.
Nicolás autorizó seguir sin preguntar cada paso, hasta 900 mil tokens por sesión (cierre preferido a los 550 mil).

1. Verifica antes de creer: git fetch --prune; ficha de main (esperado v1.130 o más); gh pr list; gh issue list;
   df de C: y D:. Lee tasks/BLOQUE_ARRANQUE_S206.md (rama loop/activo) y la entrada S205 de tasks/LOOP_OBJETIVOS.md §6;
   nota viva D:\vrp-trabajo\temporales\s205\s205_nota_viva.md.
2. Trabajo, en orden:
   a. #1146 en producción: busca en la NRT 46330213117 (o la primera NRT después de 2026-11-29 22:38 UTC) la línea
      SEARCH_STD_PARCIAL del 2026-11-26 en el job de NevadosDeChillan, y en origin/main el record 2026-11-26 13:10
      MODIS_TERRA de data/mirova_equivalent/NevadosDeChillan.json. Mide con
      D:\vrp-trabajo\temporales\s205\i1146\medir_std_parcial.py cuántas de las 12 pasadas quedan sin record. Si
      entraron, cierra #1146 con el número; si no, diagnostica (systematic-debugging) antes del 3-dic.
   b. #1106: si el audit semanal del 30-nov dio VERDE, ciérralo a mano con el enlace de la corrida.
   c. Pages: confirma que sirve vista_grafico.js, tabla_pasadas.js, grilla_preliminares.js, historia_34.js y
      leyenda_comun.js, y mira en navegador real Chillán, Guallatiri con 2 años, la vista diaria y la comparación.
   d. Lleva a Nicolás las decisiones 1 a 5 del bloque (acta #1152 con D:\codex-vrp\_salida\ronda6\RESUMEN_R6_PARA_NICOLAS.md).
3. Reglas duras: A45; merges con D:\vrp-trabajo\temporales\s195\merge\uno.sh en serie (fila_<N>.txt antes; versión
   siguiente a la de main; fecha UTC del merge; --match-head-commit); nada de git stash; git add por archivo; nunca
   experiments/_s176_codex/; temporales y worktrees en D:; números sólo de scripts; .md con newline=""; nada de python
   en heredoc con barras invertidas (Write o Edit); nunca mutar ni editar un worktree donde corre una suite (A112) ni
   correr la suite completa mientras otros agentes corren suites; un vigilante por corrida; nunca pedir ni recibir
   tokens por el chat; verificador limpio en todo PR propio que toque un evaluador o el pipeline; git fetch antes de
   leer origin/... de datos vivos; no agregar líneas a frontend/index.html sin remapear citas (G8).
4. Cierra con /cierre al llegar al umbral de contexto y deja el prompt de S207.
```
