# Bloque de arranque S217 (escrito por S216, 2026-12-09 ~23:40 UTC)

> El bloque anterior (S216, escrito por S215) queda como histórico en `tasks/BLOQUE_ARRANQUE_S216.md`. Detalle hora por
> hora de S216 en la nota viva `D:\vrp-trabajo\temporales\s216\s216_nota_viva.md` y en la bitácora
> `tasks/LOOP_OBJETIVOS.md` §6 (entrada S216, arriba). S216 cerró por contexto (~530 mil tokens).
> **El estado se fijó con trabajo en curso** (ver «EN CURSO» en §a): una cadena de merges (#1258, #1259, #1260) y la
> sesión lateral `capa-swir` (local_3ccf50c6-174c-41b7-9857-89e41ae3ee45) con sus PR #1261 a #1264 y el del flujo.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.216** al cerrar (#1257 mergeado 23:21 UTC); sube a v1.217 a v1.219 con la cadena en curso | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| Mergeados en S216 (20) | #1238 v1.197, #1239 v1.198, #1240 v1.199 (con Lastarria), #1241 v1.200, #1242 v1.201 (acta r12), #1244 v1.202 (inventario 101+112+109), #1245 v1.203 (V201), #1246 v1.204 (OCR regenera tablero), #1247 v1.205 (107), #1243 v1.206 (Chillán juzgada; #1216 y #1232 cerrados), #1249 v1.207 (LANCE forma rara), #1248 v1.208 (**historia de San Pedro reemplazada**), #1253 v1.209 (CLAUDE.md vrp_mir_mw), #1252 v1.210 (audit no commitea OCR), #1250 v1.211 (rótulo «cráter no medido»), #1251 v1.212 (**decisión 6: clase desde X0,Y0**), #1254 v1.213 (**día de VIIRS encendido**), #1255 v1.214 (acta r13), #1256 v1.215, #1257 v1.216 | cadenas `D:\vrp-trabajo\temporales\s216\cadena_*.out`; veredictos `s216\verif_*\VEREDICTO.md` |
| **EN CURSO: cadena** | `cadena_1256_1259.sh` va en #1258 (v1.217) y #1259 (v1.218); `cadena_1260.sh` espera #1259 y mergea #1260 (v1.219). Tareas de la sesión S216: si murieron, relanzar con uno.sh a mano | `D:\vrp-trabajo\temporales\s216\cadena_1256_1259.out`, `cadena_1260.out`; worktree `D:\vrp-trabajo\worktrees\s195m-1258` |
| **EN CURSO: sesión `capa-swir`** | capa SWIR (Sentinel-2 y Landsat, piso A clon de MIROVA Massimetti 2020, piso B Layana 2020 experimental, página `frontend/swir.html`, flujo diario). PR #1260 docs (verificado), #1261 piso B (en corrección: nieve y ceros sin dato), #1262 piso A (en re-verificación; 3 de 3 escenas de Villarrica = MOUNTS), #1263 lectores, #1264 página; flujo sin PR. **Esa sesión NO mergea: S217 los mergea con uno.sh tras su verificador** | `D:\vrp-trabajo\temporales\s216-swir\INFORME.md` y `nota_viva.md`; secrets USGS cargados (registro fila 7b) |
| Ronda 13 de Codex (frente AA) | corrida, verificada (0 de gravedad 3), **acta aprobada y mergeada** (#1255); arreglos 106 (#1256), 102 (#1257) mergeados; 107 (#1258), 108 (#1259) en cadena; 101, 103, 104, 105 LÍMITE | `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA13_2026-12-09.md`; `docs/ESTADO_HALLAZGOS_CODEX.md` |
| Día de VIIRS (D-10, #813) | **encendido** (#1254, aprobado por Nicolás). Primera corrida NRT 21:10 UTC: 17 min, 456 records diurnos (relleno 7 días); 12 cumbre publicadas, todas Chillán; 8 de 9 alertas diurnas de MIROVA de la semana las tenemos (Láscar 9-dic es referencia dudosa de MIROVA) | `s216\verificar_nrt_2110.out`; `s216\diavii\INFORME.md`; `s216\lascar\INFORME.md` |
| Decisión 6 (clase desde X0,Y0) | **encendida** (#1251): en 30 días cambia 1 pasada publicada (Tupungatito 2026-11-17, 0,513 MW, MIROVA lejana); tag `pre-s216-decision6` | `s216\dec6\INFORME.md` |
| San Pedro (dec. 15) | **historia reemplazada** (#1248): 6 alertas perdidas aprobadas una por una por Nicolás, 9 nuevas; todo por geometría (15 de 15 reproducidas) | `s216\sanpedro\INFORME.md`; `s216\verif_1248\VEREDICTO.md` |
| cron-job.org | Nicolás dejó el NRT **cada hora** (`10 * * * *`, UTC) con avisos de falla; sombra-34 `0 11 * * *`; sombra-codigo-mirova `40 11 * * *`; los tres comprobados con corridas `workflow_dispatch` | `gh run list --workflow nrt.yml` |
| Latencia (2 a 9-dic, 527 pares) | noche 2,58 h nosotros vs 3,08 MIROVA (379 de 460 antes); día MODIS 4,53 vs 2,11 (antes del cambio a cada hora) | `s216\latencia\INFORME.md` |
| Sitio publicado | comprobado en navegador tras la corrida de 21:10: VIIRS de día de Chillán visible, textos nuevos, 0 guiones, 0 errores de consola | nota viva 21:40 |
| Disco | **C: 8,8 GB** (bajó de 20 GB esta tarde; sospecha: cachés de la capa SWIR; aviso enviado a esa sesión); D: 11 GB tras borrar 227 carpetas bt y 57 copias del repo de verificadores viejos | `df -h` 23:33 UTC |
| Sin commitear en loop/activo | sólo lo ajeno de siempre (`experiments/_s140/`, `_s160_espacial/...`, `_s176_codex/`, nunca tocar) | `git status --porcelain` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Token de cron-job.org quedó parcialmente visible en una captura y no vence | rotar a 90 días / dejar | **Rotar** y cambiarlo en los 3 trabajos; avisar la fecha para el registro (fila 31) |
| 2 | Divergencia nueva: MIROVA V375 no aplica el corte de reflejo como nosotros (alertó 2 de 7 pasadas que anulamos, ambas lejanas) | anotar como D nueva / investigar | **Anotar** en `docs/MIROVA_DIVERGENCES.md` (PR de documentos) y medir en un mes de día de VIIRS antes de tocar nada (A45) |
| 3 | Segundo disparo de media hora en la ventana de Aqua (`40 22,23,0 * * *`) | sí / no | **Medir una semana** con cada hora y decidir con el número (latencia día esperada ~2,5 h) |
| 4 | #1235 plazo total por descarga | mergear / cerrar | **Borrador** hasta un caso real |
| 5 | Detalles de tablero (decisión 9 del bloque S216) | | siguen pendientes: «·» celda vacía, aviso nocturno por volcán, nombre interno Yate y Corcovado, una convención de hora entre vistas |
| 6 | Capa SWIR: contactar a Susana Layana (series de Láscar 1984 a 2020, criterio de falsos positivos) | sí / no | **Sí, más adelante**, con la capa ya publicada para mostrarle |

## c. Lo aprendido (memoria: `feedback_s216_lecciones.md`)

- **REGLA GENERAL:** una lista de pruebas armada con grep puede salir vacía, y `pytest` sin archivos corre la suite
  completa (pasó: ~1 h de CPU con otros agentes en paralelo). Siempre `[ -n "$T" ] || exit`.
- **REGLA GENERAL:** dos PR verdes por separado pueden romperse juntos (#1244 fijó el conjunto de llamadores y #1245
  agregó un comentario que lo contaba; #1251 y #1254 agregaron cada uno su flag a la misma prueba). El uno.sh que une
  main antes del CI los atrapó: no saltarse esa unión.
- **REGLA GENERAL:** un agente verificador que deja monitores de espera vivos repite avisos de su propio fin; pedir en
  el brief «no dejes monitores vivos al terminar» y detenerlo con TaskStop si repite (S205).
- **REGLA GENERAL:** el cron de GitHub entregó la sombra 11 h tarde y el NRT 14 de 84 veces en 7 días; disparos
  externos (cron-job.org) para todo workflow que deba correr a hora.
- **Proyecto:** el día de VIIRS «perdido» era en su mayoría lejano: las 19 protegidas «no recuperadas» del A/B S190 sí
  alertaban, con el foco lejos del cráter; la distancia «cercana» era del OCR, que lee la estrella de la última pasada
  (A119 en acción).
- **Proyecto:** el bow tie de MODIS (D28) no explica el exceso de 1,21 sobre 50° (Fase 0 NO CUMPLE: 1,108 a 1,064, IC95
  con 0) con la muestra disponible (18 de 28 pares, sólo Chillán).

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** Aqua sin pasadas sobre Chile desde el 7-dic 22 UTC (CMR y MIROVA igual), además del 4 al 6-dic.
- **CONFIRMADO:** C: bajó a 8,8 GB el 9-dic. **SOSPECHA:** lo llenan cachés de la capa SWIR (aviso enviado).
- **SOSPECHA:** que la latencia de día baje a ~2,5 h con el NRT cada hora (simulado, no medido).
- **CONFIRMADO:** el barrido de huecos de los 42 nunca ha corrido; primera corrida domingo 13-dic (puede caer lunes 14
  UTC por el atraso del cron de GitHub).
- **SOSPECHA:** #1259 commitea los 10 JSON restantes en cada sync horario mientras persista un fallo de regeneración
  (crece el repo); medir si ocurre.
- **CONFIRMADO:** `comparacion_via_k.py` no compara el día de VIIRS (seguimiento de #1254).
- **CONFIRMADO:** las dos listas de pérdidas aceptadas (vigilancia `scripts/vigilancia_guardia_modis.py:120` y
  `scripts/auto_audit_weekly.py:1515`) siguen separadas; hoy hubo que escribir Chillán dos veces.

## e. Ya cerrado, no rehacer

- Acta r12 aprobada y sus arreglos mergeados; acta r13 aprobada; `docs/ESTADO_HALLAZGOS_CODEX.md` al día (rondas 2 a
  11: 8 vigentes, 3 SIN DATO, 69 LÍMITE, 23 cerrados; ronda 12: 1 vigente latente R12FZ-105; ronda 13 en curso).
- Bow tie Fase 0: NO CUMPLE; Fase 1 no se corre salvo decisión de Nicolás.
- Decisión 14: cerrada (el A/B de área no puede responder).
- #1216 y #1232 cerrados (Chillán 6-dic aceptada); San Pedro reemplazado; día de VIIRS y decisión 6 encendidos.
- Láscar 9-dic de día: no es pérdida (referencia de MIROVA dudosa; reflejo en agua visible en su imagen).
- Latencia: de noche somos más rápidos que MIROVA; la cola de S207 era CMR caído.

## f. Prompt para S217

```
Retomas VRP Chile como sesión dueña del loop (S217) y ÚNICA coordinadora del proyecto, de PRIMER NIVEL en el menú
(si naciste anidada, mcp__ccd_session_mgmt__detach_session("self")). Español de Chile, sin guiones largos, rutas
absolutas. S216 cerró y no trabaja más. Nicolás autorizó seguir sin preguntar cada paso (cierre preferido a los 550 mil
tokens; tope 700 mil). Pide request_keep_awake(session_idle) antes de procesos largos.

1. Verifica antes de creer: git fetch --prune; ficha de main (esperado v1.216 o más; v1.219 si la cadena terminó);
   gh pr list; gh issue list; git worktree list; df de C: y D: (bajo 5 GB liberar; bajo 3 GB parar; C: estaba en
   8,8 GB); hora del servidor. Lee tasks/BLOQUE_ARRANQUE_S217.md (rama loop/activo), la entrada S216 de
   tasks/LOOP_OBJETIVOS.md §6 y D:\vrp-trabajo\temporales\s216\s216_nota_viva.md.

2. Trabajo, en orden:
   a. Cadena de merges de S216: mira D:\vrp-trabajo\temporales\s216\cadena_1256_1259.out y cadena_1260.out; lo que no
      quedó MERGED (#1258 v1.217, #1259 v1.218, #1260 v1.219) se termina con D:\vrp-trabajo\temporales\s195\merge\uno.sh
      en serie (filas en s195\merge\fila_<N>.txt, traz en s216\traz_<N>.txt) como tarea de la sesión con timeout grande.
   b. Sesión lateral capa-swir (local_3ccf50c6-174c-41b7-9857-89e41ae3ee45): hereda su coordinación (SendMessage a ese
      id). Sus PR #1260 a #1264 y el del flujo diario se mergean con uno.sh sólo con su verificador limpio APROBAR y
      tras comprobar la página en navegador; la vista clon de MIROVA no debe leer data/swir/. Su informe:
      D:\vrp-trabajo\temporales\s216-swir\INFORME.md. Vigila el disco C:.
   c. Lleva a Nicolás las decisiones de §b del bloque (token de cron-job.org, divergencia del reflejo en V375).
   d. Lunes 14-dic: leer el auto-audit semanal (primera con día de VIIRS y con el piso de #1257) y medir la latencia de
      día con el NRT cada hora (repetir D:\vrp-trabajo\temporales\s216\latencia\).
   e. Domingo 13-dic 20:43 UTC (o lunes): medir la primera corrida del barrido con los 42 (#1215) y el corte de #1217.
   f. Seguimientos: unir las dos listas de pérdidas aceptadas; comparacion_via_k.py con el día de VIIRS; anotar la
      divergencia del reflejo V375; audit-weekly commitea el consolidado con -X theirs.
   g. Etapa 2 de los 87 sólo después, con la lista de F-812.

3. Reglas duras: A45; merges con uno.sh en serie como tarea de la sesión con timeout grande, nunca nohup; nada de git
   stash; git add por archivo; nunca experiments/_s176_codex/; temporales y worktrees en D:, un worktree por agente;
   números sólo de scripts; verificador limpio en otro modelo con mutaciones en todo PR que toque pipeline, evaluador,
   tablero o workflows; listas de pruebas por grep: abortar si quedan vacías; en todo brief a un agente: «nunca mates un
   proceso que no lanzaste» y «no dejes monitores vivos al terminar»; no borrar D:\vrp-trabajo\temporales\s215\r12\ ni
   s216\r13\ (maquinaria de Codex); nunca gh run rerun --failed en un deploy de Pages; nunca cerrar el turno con trabajo
   pendiente sin una tarea viva que despierte a la sesión; nota viva propia en D:\vrp-trabajo\temporales\s217\.

4. Si la sesión no alcanza: deja en la nota viva qué quedó a medias y cierra con /cierre al umbral con el prompt de S218
   (que también nazca como única coordinadora de primer nivel).
```
