# Bloque de arranque S216 (escrito por S215, 2026-12-08 ~23:40 UTC)

> El bloque anterior (S215, escrito por S214) queda como histórico en `tasks/BLOQUE_ARRANQUE_S215.md`. Detalle hora por
> hora de S215 en la nota viva `D:\vrp-trabajo\temporales\s215\s215_nota_viva.md` y en la bitácora
> `tasks/LOOP_OBJETIVOS.md` §6 (entrada S215, arriba). S215 cerró por contexto (576 mil tokens) tras dos reinicios del
> computador (apagado 17:34 a 21:43 UTC del 8-dic). **El estado se fijó con trabajo en curso: ver «EN CURSO» en §a.**

> **Adenda 23:50 UTC (después del primer commit de cierre):** el agente de #1238 a #1241 terminó los cambios del
> verificador: cabezas #1238 71e8c1640, #1239 4099b4878, #1240 cab4d0e76, #1241 c291292d0 (mutaciones 21/21, 6/6,
> 6/6, 12/12; detalle en `D:\vrp-trabajo\temporales\s215\s215-vigentes\INFORME.md`, «Segunda vuelta»). Falta: merge
> en serie con uno.sh desde v1.197; **#1241 cambió bastante (formato desconocido de LANCE): re-verificación corta antes
> de mergear**. Límite declarado en #1241: una respuesta sin la clave `content` sigue leyéndose como vacía. El worktree
> `s215-vigentes2` ya se quitó.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.196** (a1d095530) | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| Cola del bloque S215 | **mergeados 17 PR**: #1217 v1.180 (corte del barrido), #1219 v1.181 (Pages sin experimentos: 839,9 a 321,1 MB, artefacto 91 a 37 MB), #1218 v1.182 (candado de alertas perdidas, con la clase de los 34 derivada como el tablero), #1220 v1.183 (dec. 9, CLAUDE.md MIR), #1221 v1.184 (dec. 13, R8FU-105 revisado: límite sin código), #1223 v1.185 (dec. 16, «Yate» y «Corcovado» visibles), #1222 v1.186 (dec. 3, aviso «sin pasadas nocturnas» en index, mosaico y diario), #1224 v1.187 (dec. 4, «la referencia de MIROVA aún no llega»), #1225 v1.188 (plazo de lectura para LAADS earthdatacloud), #1226 v1.189 (sin guiones visibles), #1227 v1.190 (42 preliminares contados), #1228 v1.191 (ficha F-810), #1229 v1.192 (42 citas remapeadas), #1230 v1.193 (diario norte a sur), #1231 v1.194 (horas de la tarjeta en Chile), #1236 v1.195 (Laboratorio sin guiones), #1237 v1.196 (actas de Codex al día + `docs/ESTADO_HALLAZGOS_CODEX.md`) | cada uno con verificador limpio Sonnet effort high explícito y sus cambios hechos; veredictos en `D:\vrp-trabajo\temporales\s215\verif_*\` |
| Sitio publicado | **comprobado en navegador** con v1.194: diario de norte a sur, 0 guiones, sin «34», «Yate» visible, ninguna hora UTC en tarjetas | nota viva 17:55 UTC |
| Decisión 14 (A/B área por cenit) | **no se corrió**: MIROVA y la vía multiplican por el área de la celda remuestreada (escalar), el brazo se calcula exacto: 1,12 / 2,09 / 6,68 por estrato. El 1,21 de noche sobre 50° (n 28, IC95 1,049 a 1,419) es MODIS-sólo; candidato: bow tie (D28). **Espera a Nicolás** (§b) | `D:\vrp-trabajo\temporales\s215\s215-area\DISENO.md` |
| Punto e (2 alertas quitadas por 357125894) | **cerrado**: MIROVA no publicó ninguna (PCC 2026-03-16 03:10: 0,0 MW NULO; Lastarria 2025-10-26: sin fila MODIS en el OSF v2.5, A105) | `D:\vrp-trabajo\temporales\s215\e_quitadas\salida.txt` |
| **EN CURSO: #1238 a #1241** (hallazgos vigentes de Codex R8FV-113, R7FT-102, R5FCD-107, R9FW-107) | abiertos; verificador **APROBAR CON CAMBIOS** los 4; un agente de S215 estaba aplicando los cambios (worktree `D:\vrp-trabajo\worktrees\s215-vigentes2`) al cerrar. Las cabezas pueden haber cambiado | `D:\vrp-trabajo\temporales\s215\verif_1238_1241\VEREDICTO_<N>.md`; filas `fila_1238..1241.txt` en `s195\merge`, traz en `s215\` |
| **EN CURSO: acta ronda 12 de Codex** | un agente de S215 la escribía (worktree `D:\vrp-trabajo\worktrees\s215-acta-r12`, rama `docs/s215-acta-r12`); PR quizá abierto | `gh pr list`; insumos abajo |
| Ronda 12 de Codex (frente Z) | **corrida y verificada**: 12 hallazgos; el verificador Claude rebajó todo: 0 de gravedad 3 o más; propio V201 (g2) | `D:\codex-vrp\_salida\ronda12\fz_r12\`; `D:\vrp-trabajo\temporales\s215\verif_r12\VEREDICTO.md`; maquinaria `D:\vrp-trabajo\temporales\s215\r12\` |
| **EN CURSO: reproceso San Pedro (dec. 15)** | 23 de 33 trozos guardados; trozo 23 EN ROJO 2 veces (cobertura incompleta, salida 3); la corrida iba en el trozo 25 y **muere al cerrar S215** | `D:\vrp-trabajo\temporales\s215\s215-sanpedro\progreso.log`, `run_local\`, `INFORME.md` |
| #1235 | **borrador**: plazo total por descarga; el caso que lo motivó era el computador suspendido, no goteo | comentario en el PR |
| Issues | #1233 y #1234 cerrados (sombras despachadas a mano el 8-dic: 42 de 42 con pasadas del 7-dic); #1216 y #1232 diagnosticados (Chillán diurno, misma clase que dec. 2) | comentarios en los issues |
| Sin commitear en loop/activo | sólo lo ajeno de siempre (`experiments/_s140/`, `_s160_espacial/...`, `_s176_codex/`, nunca tocar) | `git status --porcelain` |
| Disco | C: 21 GB, D: 6,9 GB (worktrees s215-sanpedro, s215-vigentes2, s215-acta-r12 de 1,8 GB c/u; copia Codex 2,6 GB) | `df -h` 23:35 UTC |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Acta de la ronda 12 de Codex | aprobar / cambiar | **Aprobar**: arreglar 101+112 (inventario: JSON ilegible = rc 2), 110 (rebuild con cambio sólo de OCR), V201 (`reproc-chunked.yml` con `sombra_34` sin candado), 107 y 109; aceptar como límite 102, 103, 104, 106, 108, 111; 105 latente con su xfail estricto |
| 2 | Decisión 6 (lado del cráter, desde S214) | X0,Y0 / `mirova_center_*` / vent | **X0,Y0**, sólo hacia adelante, tag defensivo (A45) |
| 3 | Decisión 14: cerrar sin correr y, en su lugar, A/B del bow tie MODIS (D28)? | cerrar / A/B bow tie | **Cerrar** la 14; A/B bow tie sí, pero toca la vía (A45) y hay que elegir el método de D28 antes |
| 4 | San Pedro: ¿seguir local o con el workflow `reproc-historia-via.yml` sólo San Pedro (~2,5 h)? | local / workflow | **Workflow**: local tarda ~1 h por trozo, murió 3 veces (cuelgues, suspensión, apagado) y el trozo 23 falla por cobertura |
| 5 | #1216 y #1232: Chillán MODIS 2026-12-06 21:20 UTC (8,14 MW MIROVA, de día) | aceptar como pérdida marginal / otra cosa | **Aceptar** como las 3 de la decisión 2 (celda vecina al cráter; NTI 1,060 del umbral, ETI 0,882) |
| 6 | #1235 plazo total por descarga | mergear / cerrar | **Dejar en borrador** hasta un goteo real (depende de atributos privados de urllib3) |
| 7 | R8FV-110: píxel caliente sin las dos bandas MIR da 0 MW sin motivo (MIROVA también lo pierde) | avisar al operador / dejar | avisar con un rótulo, sin cambiar la potencia |
| 8 | cron-job.org (decisión 7 del acta S213) | sólo Nicolás tiene la cuenta | NRT `10 0-12,22,23 * * *` y disparo de la sombra 10 a 11 UTC (GitHub no entregó el schedule de las sombras el 7-dic) |
| 9 | Detalles de tablero | | «·» como celda vacía; aviso nocturno también por volcán; nombre interno de Yate y Corcovado (git mv con sombra pausada); prueba de guiones también sobre `frontend/agua/*.geojson`; una convención de hora entre vistas (diario todo UTC, mosaico «hace N h») |
| 10 | #1240: incluir Lastarria al quitar la excepción del audit semanal (su motivo era Lazufre, no el de Láscar e Isluga) | sí / no | **Sí** (los datos de 4 semanas no abren aviso) |

## c. Lo aprendido (memoria: `feedback_s215_lecciones.md`)

- **REGLA GENERAL:** antes de atribuir a la red un hueco de horas en un proceso local, mirar el registro de energía de
  Windows (`Get-WinEvent` System, Kernel-Power 42/107, Kernel-General 12/13). Afirmé un «goteo lento real» que era el
  computador suspendido 3 h; un agente lo desmintió. Pedir `request_keep_awake` antes de un proceso largo.
- **REGLA GENERAL:** los agentes matan procesos ajenos si filtran por línea de comandos (3 veces en S215: un pytest, un
  http.server, casi un reproceso). En todo brief: «nunca mates un proceso que no lanzaste; comprueba el padre».
- **REGLA GENERAL:** al tomar el control de una tarea de un agente vivo, avisarle ANTES de matar o relanzar; si no, el
  agente la relanza encima (A47 sobre la misma carpeta, pasó con San Pedro).
- **REGLA GENERAL:** un proceso de Windows puede sobrevivir a un reinicio de la sesión, pero el agente que lo manejaba
  no: dejar una tarea propia que espere su PID para que alguien despierte cuando termine.
- **Proyecto:** `earthaccess.download` no pone plazo propio; el H7b de `fetch.py` sólo cubre los hosts de `_NASA_HOSTS`
  y los Standard de LAADS cambiaron de host (`data.laadsdaac.earthdatacloud.nasa.gov`). Un host nuevo de NASA debe
  entrar a esa lista (hoy cubierto por sufijo).
- **Proyecto:** un verificador limpio encontró un defecto de diseño en 9 de 12 PR de S215 (incluido el candado de #1218
  ciego para los 34 y el cortacircuito perdido de #1225): sigue valiendo «verificador limpio siempre».
- **Proyecto:** la maquinaria de Codex vivía sólo en temporales y la limpieza de S214 la borró; se reconstruyó en
  `D:\vrp-trabajo\temporales\s215\r12\`. No borrar esa carpeta. El semanal de Codex se reinicia el 10-dic 10:26 UTC
  (leído del rollout), no el lunes.
- **Proyecto:** `cron-job.org` dispara el NRT sólo de 01 a 12 UTC (diseño): sin corridas de tarde no es una caída.

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** el trozo 23 de San Pedro (2026-04-21 a 05-10) quedó en rojo dos veces por cobertura incompleta
  (`salida_pipeline=3`); el 18 pasó al tercer intento. Causa del 23: SIN DATO (mirar `logs/*trozo-SanPedro-23*intento-2*`).
- **CONFIRMADO:** los cuelgues del 7-dic (trozos 1 y 5) fueron reales (sin suspensión en el registro); el del 8-dic fue suspensión.
- **CONFIRMADO:** Aqua no dio pasadas nocturnas sobre Chile del 4 al 6-dic (CMR y MIROVA igual); volvió el 7-dic 08:15 UTC.
- **SOSPECHA:** que los cambios del verificador en #1238 a #1241 estén completos; mirar las cabezas y los veredictos.
- **SOSPECHA:** que GitHub vuelva a no entregar el schedule de las sombras; si el monitor abre «sin corrida verde en 26 h», despachar a mano y cerrar con evidencia.
- **CONFIRMADO:** `scripts/audit_metrics.py` no recorta la potencia negativa (pide R1 + R7, sin tocar).

## e. Ya cerrado, no rehacer

- Decisiones del acta S213 hechas: 1, 2, 3, 4, 5, 8, 9, 10, 11, 13, 16 (y 6 medida, 14 evaluada, 15 en curso).
- Punto e: las dos alertas quitadas no las publicó MIROVA (§a).
- Decisión 14: el A/B de área no puede responder (área de celda, no de píxel); números en `s215-area/paridad_por_cenit_salida.txt`.
- #1235 no tiene caso real: el «goteo» del trozo 23 fue suspensión (registro de energía 11:14:33 a 14:16:57 UTC).
- R8FU-105 revisado: git guarda 5.211 de 5.211 versiones; límite sin código (#1221).
- Hallazgos de Codex: 18 cerrados después de su acta, con nota fechada (#1237); tabla única en `docs/ESTADO_HALLAZGOS_CODEX.md`.

## f. Prompt para S216

```
Retomas VRP Chile como sesión dueña del loop (S216) y ÚNICA coordinadora del proyecto, de PRIMER NIVEL en el menú
(si naciste anidada, mcp__ccd_session_mgmt__detach_session("self")). Español de Chile, sin guiones largos, rutas
absolutas. S215 cerró y no trabaja más. Nicolás autorizó seguir sin preguntar cada paso (cierre preferido a los 550 mil
tokens; tope 700 mil). Pide request_keep_awake(session_idle) antes de procesos largos.

1. Verifica antes de creer: git fetch --prune; ficha de main (esperado v1.196 o más); gh pr list; gh issue list;
   git worktree list; df de C: y D: (bajo 5 GB liberar; bajo 3 GB parar); hora del servidor; procesos vivos
   (Get-CimInstance Win32_Process con 'correr_trozos|run_pipeline|codex'). Lee tasks/BLOQUE_ARRANQUE_S216.md (rama
   loop/activo), la entrada S215 de tasks/LOOP_OBJETIVOS.md §6 y D:\vrp-trabajo\temporales\s215\s215_nota_viva.md.

2. Trabajo, en orden:
   a. #1238 a #1241: mira si el agente de S215 dejó hechos los cambios de D:\vrp-trabajo\temporales\s215\verif_1238_1241\
      VEREDICTO_<N>.md; si faltan, hazlos (worktree D:\vrp-trabajo\worktrees\s215-vigentes2 si sigue vivo); luego uno.sh
      en serie (D:\vrp-trabajo\temporales\s195\merge\uno.sh; filas fila_1238..1241 ahí; traz en D:\vrp-trabajo\temporales\
      s215\traz_<N>.txt) desde v1.197. Quita los worktrees que queden limpios.
   b. Acta ronda 12 de Codex: si el PR existe, llévalo a Nicolás para aprobar; si no, escríbela (insumos
      D:\codex-vrp\_salida\ronda12\fz_r12\, D:\vrp-trabajo\temporales\s215\verif_r12\VEREDICTO.md, D:\vrp-trabajo\
      temporales\s215\r12\INFORME.md). Tras su sí: PR chicos para 101+112, 110, V201, 107 y 109 (prueba que falle antes,
      verificador limpio en OTRO modelo con effort explícito).
   c. San Pedro (decisión 15): según la respuesta de Nicolás (§b 4). Local: bash D:/vrp-trabajo/temporales/s215/
      s215-sanpedro/correr_trozos.sh D:/vrp-trabajo/temporales/s215/s215-sanpedro/jobs.jsonl como tarea de la sesión
      (run_in_background, timeout 172800000) con keep_awake; salta los guardados (23 de 33). Al tener los 33: terminar.sh
      y luego terminar.sh --copiar (inventario de #1218), PR, verificador, merge.
   d. Lo que Nicolás conteste de §b.
   e. Domingo 13-dic 20:43 UTC: medir la primera corrida del barrido con los 42 (#1215) y el corte de #1217.
   f. Etapa 2 de los 87 sólo después, con la lista de F-812.

3. Reglas duras: A45; merges con uno.sh en serie como tarea de la sesión con timeout grande, nunca nohup; nada de git
   stash; git add por archivo; nunca experiments/_s176_codex/; temporales y worktrees en D:, un worktree por agente;
   números sólo de scripts; verificador limpio con mutaciones en todo PR que toque pipeline, evaluador, tablero o
   workflows; en todo brief a un agente: «nunca mates un proceso que no lanzaste»; no borrar D:\vrp-trabajo\temporales\
   s215\r12\ (maquinaria de Codex); nunca gh run rerun --failed en un deploy de Pages; nunca cerrar el turno con trabajo
   pendiente sin una tarea viva que despierte a la sesión; nota viva propia en D:\vrp-trabajo\temporales\s216\.

4. Si la sesión no alcanza: deja en la nota viva qué quedó a medias y cierra con /cierre al umbral con el prompt de S217
   (que también nazca como única coordinadora de primer nivel).
```
