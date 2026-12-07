# Bloque de arranque S215 (escrito por S214, 2026-12-07 ~07:40 UTC)

> El bloque anterior (S214, escrito por S213) queda como histórico en `tasks/BLOQUE_ARRANQUE_S214.md`. Detalle de S214
> en la bitácora `tasks/LOOP_OBJETIVOS.md` §6 (entrada S214, arriba) y en la nota viva
> `D:\vrp-trabajo\temporales\s214\s214_nota_viva.md` (todo lo hecho, hora por hora, con cabezas de PR).
> S214 cerró por pedido de Nicolás («inicia tú misma la siguiente sesión, que no esté anidada, y continúa con todo»),
> tras dos reinicios del proceso. **El estado se fijó con trabajo en curso: ver la fila «A MEDIAS» de §a.**

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.179** | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| Celular (#1198, #1199, #1200) | **mergeados** v1.163 a v1.165; mirados en el sitio publicado a 375 px (sin desborde, hojas cargadas; comparación 6,2 pantallas) | nota viva 22:37, 22:53, 23:13 UTC |
| Cola de la auditoría S213 §6 | **mergeados**: #1202 E-703 (prueba que mata «NRT sobre NRT»), #1205 VC-04 (token con exp en ms), #1208 C-507 (versiones fijas, `constraints-produccion.txt`), #1204 F-801 (vigilancia de los 42 por pasada y sensor), #1206 VC-03 (`sin_pasada_nocturna` en cobertura), #1209 C-508 (monitor del disparador externo, minuto 10 a 14 de 01 a 12 UTC), #1203 A-303 («Sin anomalía» en vez de «Sin datos»), #1207 F-805 (cobertura de los 42, workflow nuevo `cobertura-sombra-34.yml`), #1210 A-309 y G-910 (diario igual al tablero, potencia negativa a 0), #1211 documentos (D27, D23, D20, D24, actas r8 y r9, ficha, A119, E-701) | cada uno con verificador limpio Sonnet effort high explícito y sus cambios hechos; veredictos en `D:\vrp-trabajo\temporales\s214-*\verif_*\VEREDICTO.md` |
| #1208 en producción | **confirmado**: NRT 47727252699 (01:10 UTC) instaló con `-c constraints-produccion.txt` en los 11 jobs, verde | `gh run view 47727252699 --log` |
| Acta S213 (16 decisiones) | **APROBADA por Nicolás** el 2026-12-07 («Sí, apruébala») | `docs/ACTA_AUDITORIA_S213_2026-12-06.md` en loop/activo cacd3657b |
| Decisión 2 (Chillán MODIS diurno) | **cerrada**: las 3 caen en el test contextual del pase 1 (cociente 0,972 / 0,913 / 0,883 bajo μ + 15σ); sin diferencia con el .m ni la Tabla 1; no tocar `pipeline/` | #1212 mergeado v1.176; `experiments/_s214_chillan_dia/INFORME.md`; verificador APROBAR CON CAMBIOS, hechos |
| Decisión 6 (lado del cráter) | **medida**: 35 pasadas cambian en la historia con el centro X0,Y0 (37 con `mirova_center_*`), 1 en 30 días; contra la tabla de MIROVA el centro coincide 8 de 8 (X0,Y0) y el vent 0 de 8. **Espera a Nicolás** (A45) | #1213 mergeado v1.177; `experiments/_s214_acta6/INFORME.md` |
| Decisión 10 | **hecha**: #1214 mergeado v1.178; secretos `EARTHDATA_USERNAME` y `EARTHDATA_PASSWORD` **borrados** de GitHub (queda `EARTHDATA_TOKEN`) | `gh secret list` |
| Decisión 8 | **hecha**: #1215 mergeado v1.179 (barrido de huecos también para los 42) | primera corrida real: domingo 13-dic 20:43 UTC |
| **A MEDIAS: #1217** (decisión 1, corte de fecha del día en el barrido) | **empujado con ficha v1.180 (13c8f4ac1), sin mergear**; worktree de merge `D:\vrp-trabajo\worktrees\s195m-1217` vivo. Terminar: `bash D:/vrp-trabajo/temporales/s190/mergear_verdes.sh 1217`, luego quitar el worktree y la rama `s195m-1217` | `D:\vrp-trabajo\temporales\s195\merge\uno_1217.log` |
| #1219 (decisión 11, Pages sin experimentos: 862 a 344 MB) | abierto, verificado y ajustado (fd6e1d1c0); **UNSTABLE al cierre: mirar `gh pr checks 1219`** antes de mergear como v1.181 | `verif_1219/VEREDICTO.md` |
| #1218 (decisión 5, candado de alertas perdidas antes de reemplazar historia, también en `nrt.yml` con `overwrite=true`) | abierto, CLEAN (eabc25500); verificador + segunda ronda APROBAR; mergear como v1.182 | `verif_1218/`, `verif_1218b/` |
| #1161 | **verificado**: barrido 47733134738 (2026-12-07 02:04 UTC) buscó 2026-11-07..11-28 por ventana (106), 0 OFF, 0 TRUNCADA, 0 SIN_PLAZO | `D:\vrp-trabajo\temporales\s214\barrido_47733134738.log` |
| V1201-04 | **verificado**: NRT 21:37 -> sync por `workflow_run` 21:40, empujó y despachó Pages | nota viva 22:20 |
| Limpieza de disco (pedido de Nicolás) | **hecha**: grupos A y B borrados (210 rutas, 5,4 GB; log `s214/BORRADO_A_B.log`); C (`s195/notas_respaldo`, 2,4 GB) conservado; 5 sesiones VRP archivadas | C: 23 GB, D: 14 GB al cierre |
| Sin commitear en loop/activo | sólo lo ajeno de siempre (`experiments/_s140/`, `_s160_espacial/...`, `_s176_codex/`, nunca tocar) | `git status --porcelain` |
| Fichas en `D:\vrp-trabajo\temporales\s195\merge\` | `fila_1217.txt`, `fila_1218.txt`, `fila_1219.txt` listas | |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Decisión 6 del acta: ¿medir el lado del cráter desde el centro de la grilla de MIROVA? | X0,Y0 / `mirova_center_*` / quedarse con el vent; y reescribir las 35 pasadas o sólo hacia adelante | **X0,Y0** (8 de 8 contra la tabla), con tag defensivo (A45), **sólo hacia adelante** primero y reescritura de la historia en un segundo PR con el candado de #1218 |
| 2 | Decisión 7: disparos de cron-job.org | sólo Nicolás tiene la cuenta | NRT con horario `10 0-12,22,23 * * *` y un trabajo nuevo que despache la sombra entre 10 y 11 UTC; regenerar el token del cron con 90 días. Después, la coordinadora ajusta el monitor de #1209 a las horas nuevas |
| 3 | ¿El silencio de MODIS en los 42 abre issue? (hoy sólo log, #1204) | issue / log | **log** hasta ver un mes de datos (MODIS de los 42 es ruidoso por geometría) |
| 4 | `reproc-historia-via.yml` sin versiones fijas (atado a una prueba sellada) | fijar y re-sellar / dejar | **dejar** (no corre en producción) |
| 5 | #1167 licencia, #913, #813 | | sin cambio |

## c. Lo aprendido (memoria: `feedback_s214_lecciones.md`)

- **REGLA GENERAL:** nunca `gh run rerun --failed` en un workflow con `actions/deploy-pages`: sube un segundo artefacto
  y falla con «Multiple artifacts named github-pages». Corrida nueva (`gh workflow run`) o esperar la programada.
- **REGLA GENERAL (app):** una sesión iniciada por otra no puede abrir sesiones hasta que el usuario escribe en ella;
  mientras, la cola va con subagentes.
- **REGLA GENERAL:** tarea larga en segundo plano con `timeout` grande explícito (una cadena de merges, 10800000 ms);
  con 600000 muere a los 10 min y deja un worktree bloqueado («initializing»: `worktree remove -f -f`, `prune`, `rm -rf`).
- **REGLA GENERAL:** un reinicio del proceso mata tareas y subagentes: al volver, ficha de main, `gh pr list`,
  `git worktree list`, el log de cada `uno.sh` (un PR empujado con ficha y sin merge se termina con `mergear_verdes.sh`),
  y reanudar agentes con SendMessage. Pasó dos veces en S214 y no se perdió nada por la nota viva.
- **Proyecto:** cada worktree completo pesa ~1,8 GB; cinco a la vez dejaron D: en 3 GB. Un worktree por agente, la base
  con `git archive origin/main <rutas> | tar -x`.
- **Proyecto:** fallas transitorias de CI vistas hoy: clon (`pack-objects died of signal 6`) y apt («Unable to locate
  package libhdf4-dev»); ambas verdes al reintentar el job (que no publica).
- **Proyecto (auditorías):** el verificador de #1218 encontró que el commit 357125894 (S193, #1069, fondo nulo a «no
  medida») quitó dos alertas publicadas, deliberadas y listadas en su informe: un reemplazo deliberado también necesita
  su explicación registrada (es lo que #1218 exige ahora).

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** #1217 empujado sin merge (§a). #1219 UNSTABLE al cierre: SIN DATO de por qué (CI en curso o falla).
- **CONFIRMADO:** 357125894 quitó Lastarria MODIS_TERRA 2025-10-26 02:45 (3,12 MW) y Cordón Caulle MODIS_TERRA
  2026-03-16 03:10 (2,535 MW). **SOSPECHA:** que MIROVA las haya publicado; mirarlo en su tabla (A119) antes de juzgar.
- **SOSPECHA:** el tiempo del barrido de la sombra para los 10 volcanes nuevos (22 días) es estimado; medir el domingo
  13-dic 20:43 UTC (GitHub lo atrasa hasta 5,5 h).
- **SOSPECHA:** observación latente de #1210: un record sin cúmulo, `vrp_mw` nulo y `vrp_mir_mw` 3 daría 3 en index y
  mosaico y 0 en diario; 0 casos hoy.
- **CONFIRMADO:** el artefacto nuevo de Pages tras #1219 no se ha medido (se mide en su primer deploy).
- **CONFIRMADO:** `scripts/audit_metrics.py` no recorta la potencia negativa (tocarlo pide R1 + R7, tests sintéticos antes).

## e. Ya cerrado, no rehacer

- Decisión 2 (Chillán diurno): cerrada sin cambio de código; el verificador probó también vecino más cercano (recupera 2,
  duplica falsas alarmas 3 a 6), regla `min` del paper (12 falsas en 27) y ventana de 61 (mueve 3 a 4 %): ninguna limpia.
- El «14 en 30 días» del acta era de marzo a diciembre; en 30 días cambia 1 pasada.
- #1161, V1201-04 y #1208 en producción: verificados (§a).
- Errores de Actions del 6 y 7-dic en todos los repositorios: VRP Tests (clon de GitHub), Chillan-Landsat (secretos USGS,
  ya cargados), Copernicus-v1 y riesgomapas (caída de Pages; riesgomapas republicado con corrida nueva 47750853584).
- Limpieza de `D:\vrp-trabajo\temporales`: hecha (A y B); C se conserva hasta comprobar que las notas siguen en AppData.

## f. Prompt para S215

```
Retomas VRP Chile como sesión dueña del loop (S215) y ÚNICA coordinadora del proyecto, de PRIMER NIVEL en el menú
(si naciste anidada, mcp__ccd_session_mgmt__detach_session("self")). Español de Chile, sin guiones largos, rutas
absolutas. S214 cerró y no trabaja más. Nicolás autorizó seguir sin preguntar cada paso y aprobó el acta S213 completa
(cierre preferido a los 550 mil tokens; tope 700 mil). Toda sesión que abras va anidada bajo ti (start_session sin
detach); al terminar cada una, archívala si no tiene PR abierto. Si la app no te deja abrir sesiones (pasa hasta que
Nicolás escriba aquí), usa subagentes.

1. Verifica antes de creer: git fetch --prune; ficha de main (esperado v1.179 o más); gh pr list; git worktree list;
   df de C: y D: (bajo 5 GB, pedir que archive sesiones; bajo 3 GB, parar); hora del servidor. Lee
   tasks/BLOQUE_ARRANQUE_S215.md (rama loop/activo), la entrada S214 de tasks/LOOP_OBJETIVOS.md §6 y la nota viva
   D:\vrp-trabajo\temporales\s214\s214_nota_viva.md.

2. Trabajo, en orden:
   a. Terminar #1217: si sigue OPEN con cabeza 13c8f4ac1 y ficha v1.180, `bash D:/vrp-trabajo/temporales/s190/mergear_verdes.sh 1217`
      como tarea de la sesión (run_in_background, timeout 3600000), luego quitar el worktree D:/vrp-trabajo/worktrees/s195m-1217
      y la rama s195m-1217. Si main se movió y la ficha choca, rehacer con uno.sh.
   b. #1219 (mirar gh pr checks 1219; v1.181) y #1218 (v1.182) con D:\vrp-trabajo\temporales\s195\merge\uno.sh EN SERIE
      (filas listas en esa carpeta; traz en D:\vrp-trabajo\temporales\s214-acta-wf\traz_<N>.txt). Tras #1219, medir el
      artefacto de Pages del primer deploy.
   c. Decisiones del acta S213 que faltan (aprobadas): 3 y 4 en el tablero (aviso chico por sensor «MODIS: sin pasadas
      nocturnas desde X» usando sin_pasada_nocturna de #1206; texto «la referencia de MIROVA aún no llega a esta pasada»
      cuando la pasada es posterior a la última copia), 9 (texto nuevo de «MIR sólo nocturno» en CLAUDE.md: «MIR nocturno
      en VIIRS; MODIS también de día desde el 2026-11-21 (D27), con las constantes diurnas del .m»), 13 (revisar
      R8FU-105 y registrar), 16 (nombres «Yate» y «Corcovado»), 14 (A/B de área de píxel con cenit en experimental) y
      15 (reprocesar San Pedro con la grilla de S190 en este computador). Uno por PR, prueba que falle antes, verificador
      limpio (subagente en OTRO modelo con effort explícito), uno.sh.
   d. Lo que Nicolás conteste de §b (decisión 6 con A45 y tag defensivo; cron-job.org y luego ajustar el monitor de #1209).
   e. Comprobar en la tabla de MIROVA si publicó Lastarria MODIS_TERRA 2025-10-26 02:45 y Cordón Caulle MODIS_TERRA
      2026-03-16 03:10 (quitadas por 357125894).
   f. Domingo 13-dic 20:43 UTC: medir la primera corrida del barrido con los 42 (#1215) y el corte de #1217.
   g. Etapa 2 de los 87 sólo después, con la lista de F-812.

3. Reglas duras: A45; merges con uno.sh en serie como tarea de la sesión con timeout grande, nunca nohup; nada de git
   stash; git add por archivo; nunca experiments/_s176_codex/; temporales y worktrees en D:, un worktree por agente;
   números sólo de scripts; verificador limpio con mutaciones en todo PR que toque pipeline, evaluador, tablero o
   workflows; el esfuerzo de un agente se registra desde get_session o el parámetro effort; no correr pruebas sobre un
   árbol en edición; nunca `gh run rerun --failed` en un deploy de Pages; nunca cerrar el turno con trabajo pendiente
   sin una tarea viva que despierte a la sesión; nota viva propia en D:\vrp-trabajo\temporales\s215\.

4. Si la sesión no alcanza: deja en la nota viva qué quedó a medias y cierra con /cierre al umbral con el prompt de S216
   (que también nazca como única coordinadora de primer nivel).
```
