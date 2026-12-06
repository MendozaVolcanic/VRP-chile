# Bloque de arranque S214 (escrito por S213, 2026-12-06 ~14:50 UTC)

> El bloque anterior (S213, escrito por S212) queda como histórico en `tasks/BLOQUE_ARRANQUE_S213.md`. Detalle de S213
> en la bitácora `tasks/LOOP_OBJETIVOS.md` §6 (entrada S213, arriba) y en la nota viva
> `D:\vrp-trabajo\temporales\s213\s213_nota_viva.md`. S213 cerró por contexto (~510 mil tokens), sin agentes ni
> worktrees propios en vuelo. Quedan abiertos tres PR de otra sesión (celular), listos para mergear.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.162** | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| #1193 acta r11 | mergeado v1.160 (09:08 UTC) | |
| #1197 R11FY-102 (`store.py`: el Standard que mueve el foco dentro o fuera del radio del cráter ya no reemplaza al NRT) | **mergeado** v1.161 (10:34 UTC) | tag `pre-s212-store-r11fy102`; criterio del tablero (`_publica_en_crater`, clase y centroide; 5 km en la sombra); 0 casos movidos en 1.820 + 2.935 pares; verificador limpio APROBAR CON CAMBIOS, hechos (`tests/test_store_r11fy102_v1197_s213.py`) |
| #1201 sync de la referencia de MIROVA tras cada NRT (`workflow_run`), timeout 15 min, `curl --max-time 90`, despacha Pages si empujó | **mergeado** v1.162 (14:43 UTC) | `tests/test_sync_mirova_disparo_s213.py`; verificador limpio APROBAR CON CAMBIOS, hechos. **Falta ver el primer evento `workflow_run`** (V1201-04) |
| Auditoría integral S213 (pedido de Nicolás) | **terminada**: 84 hallazgos, 55 verificados, 29 sin verificar, 18 propios de verificadores | síntesis `docs/AUDIT_S213.md`; acta `docs/ACTA_AUDITORIA_S213_2026-12-06.md` (16 decisiones, **espera a Nicolás**); todo en `experiments/_s213_audit/` (loop/activo `dbaf8922e`) |
| PR #1198, #1199, #1200 (tablero, diario y mosaico, comparación en celular; sólo CSS en `@media`, escritorio idéntico) | **abiertos, sin mergear**; verificador limpio de la sesión celular: aprobados | informe `D:\vrp-trabajo\temporales\s213-celular\INFORME.md`; sesión [VRP Chile: dashboard optimizado para celular](#local_c5d70f7f-ea30-4d82-9469-0e79f8297ed4) terminada |
| Guía de auditorías: el esfuerzo se registra desde quien lanza, no el declarado | commit `dd15e56f` del repo del workspace | `GUIA_MAESTRA_AUDITORIAS.md` §5 |
| Disco y memoria | C: 25 GB, D: 15 GB a las 14:45 UTC | se archivaron S211 y S212; otros proyectos recibieron el pedido de archivar y usar D: |
| Sin commitear en `loop/activo` | sólo lo ajeno de siempre (`experiments/_s140/`, `_s160_espacial/...`, `_s176_codex/`, nunca tocar) | `git status --porcelain` |

## b. Decisiones que espera Nicolás

Las 16 del acta (`docs/ACTA_AUDITORIA_S213_2026-12-06.md`), cada una con recomendación. Las más urgentes:

| # | Pregunta | Recomendación |
|---|---|---|
| acta 2 | MODIS de día pierde 3 alertas protegidas de Chillán (10,26, 3,46, 8,00 MW; recall diurno 11 de 14) | investigar en una sesión propia antes de tocar `pipeline/` (A45) |
| acta 4 | rótulo cuando la referencia aún no llega a la pasada | «la referencia de MIROVA aún no llega a esta pasada» |
| acta 3 | aviso por sensor cuando falta la noche de una plataforma | sí, chico, se apaga solo |
| acta 7 y bloque S213 §b.1 | disparos en cron-job.org: tarde del NRT (`10 0-12,22,23 * * *` UTC) y la sombra a las 10-11 UTC | hacerlo (también vuelve confiable el sync de #1201 fuera de 01:10-12:10) |
| acta 16 | nombres «Yate-Hornopirén» y «Corcovado-Yanteles» | «Yate» y «Corcovado» |
| bloque S213 §b.5 y 6 | radios del edificio en el visor; D-A, D-C, D-D del experimental | sin cambio |
| #1167, #813, #913 | | sin cambio |

## c. Lo aprendido (memoria: `feedback_s213_esfuerzo_declarado.md`)

- **REGLA GENERAL:** el esfuerzo de un agente se lee desde quien lanza (`get_session`, parámetro `effort`), nunca del
  informe del agente: el modelo no ve su nivel y lo adivina (el frente E corría en `high` y escribió «bajo»; un
  verificador sin `effort` escribió «esfuerzo 5»). Un subagente en otro modelo no hereda el nivel: `effort` explícito.
- **REGLA GENERAL:** `start_session` no aplica un modelo superior al de la sesión que lanza (Fable desde Opus se
  ignora). Si el plan pide Fable para auditores, la sesión orquestadora tiene que correr en Fable.
- **REGLA GENERAL (app):** la app pone un tope de sesiones trabajando a la vez por mensaje del usuario (5) y no abre sesiones en
  turnos de evento; `notify_when_idle` no sirve con sesiones de Desktop; al dejar una sesión de primer nivel se pierde
  su aviso de término. Vigilar el término por archivos (secciones finales del informe y 20 min quieto) y confirmar con
  `get_session`; un esqueleto temprano engaña a un vigilante de 15 min.
- **REGLA GENERAL:** la memoria comprometida la llenan las sesiones vivas (58 procesos de Claude, 22,7 GB). Archivar dos
  sesiones cerradas subió C: de 4,7 a 14,2 GB (el pagefile se achica).
- **Proyecto:** el cron horario de GitHub da ~3 corridas al día; todo lo que importe a tiempo se cuelga del NRT
  (`workflow_run`) o de cron-job.org. El instrumento que lo midió: `gh run list --workflow <wf> --limit 100`.
- **Proyecto:** 3 de 7 frentes no reencontraron su línea base roja (C, D, E): su eje se repite con instrumento mejor.

## d. Problemas abiertos e hipótesis

- **CONFIRMADO (VD-01 = VG-02):** MODIS de día no publica 3 protegidas de Chillán; el NRT también dio 0.
- **CONFIRMADO (A-301, C-501, F-801, VC-03):** Aqua sin noche el 4 y 5-dic; tablero, vigilancia por plataforma y
  vigilancia de la sombra siguen verdes; la cobertura no marca el hueco. Sólo la guardia K avisó (#1196).
- **CONFIRMADO (A-303, VA-01):** «Sin datos» en el detalle y el mapa de 47 de 53 volcanes con pasada en 48 h.
- **CONFIRMADO (F-805):** los 42 preliminares no muestran pasadas no medidas (contra la decisión S180).
- **CONFIRMADO (E-703):** R8FU-111 no está cerrado: el mutante «NRT sobre NRT» de `store.py` sobrevive.
- **CONFIRMADO (VC-02):** las sombras fallaron 23 % y 32 % de sus corridas programadas; las últimas fallas (3-dic) son
  anteriores a #1188 y #1190; desde entonces verdes. Vigilar.
- **CONFIRMADO (V1201-02):** el sync es confiable sólo de 01:10 a 12:10 UTC (cuando cron-job.org dispara el NRT).
- **SOSPECHA:** el primer `workflow_run` del sync tras #1201 todavía no se vio (el NRT siguiente fuera de la ventana de
  cron-job.org depende del cron de GitHub).
- **SOSPECHA (VA-03):** `vigilar_plataformas.py` no separa noche de día.
- Pendiente de fecha: **#1161 en el barrido de huecos del domingo 6-dic 20:43 UTC** (heredado de S212).

## e. Ya cerrado, no rehacer

- R11FY-102: cerrado en #1197 (0 casos reales; el caso de Cordón Caulle del 7-nov lo borró el reemplazo K a vía, no el
  Standard: `vd/VEREDICTO.md`). R11FY-V202 sigue abierto aparte.
- G-901 (alertado sin fondo suma su radiancia): MIROVA hace lo mismo (`MIROVA_VIIRS750_VRP.m` l. 83-85, `omitnan`) y el
  tablero lo avisa desde v1.99 (13 records marcados, ninguno de más). No es divergencia.
- E-702 (saturación): 0 casos en 1.146 records MODIS; sólo hay que corregir la ficha.
- C-505: `nrt.yml` aborta antes de loguear con el par vencido; el riesgo son los 21 workflows manuales.
- C-504: el artefacto de Pages comprimido pesa 91 MB; no hay urgencia si el tope de 1 GB es comprimido.
- El esfuerzo «bajo» de los agentes: no era esfuerzo bajo; era la adivinanza del modelo (ver §c).

## f. Prompt para S214

```
Retomas VRP Chile como sesión dueña del loop (S214). Español de Chile, sin guiones largos, rutas absolutas.
Si te abrió otra sesión, mcp__ccd_session_mgmt__detach_session("self"). S213 cerró y no trabaja más.
Nicolás autorizó seguir sin preguntar cada paso (cierre preferido a los 550 mil tokens; tope 700 mil).

1. Verifica antes de creer: git fetch --prune; ficha de main (esperado v1.162 o más); gh pr list; gh issue list; df de C: y D:
   (bajo 5 GB, pedir que archive sesiones; bajo 3 GB, parar); memoria comprometida; hora del servidor. Lee
   tasks/BLOQUE_ARRANQUE_S214.md (rama loop/activo), la entrada S213 de tasks/LOOP_OBJETIVOS.md §6, y
   docs/ACTA_AUDITORIA_S213_2026-12-06.md (¿contestó Nicolás alguna de las 16?).
2. Trabajo, en orden:
   a. V1201-04: comprobar que sync-mirova-csv corrió por workflow_run tras un NRT
      (gh run list --workflow sync-mirova-csv.yml --limit 5 --json event,createdAt,conclusion) y que despachó Pages si empujó.
   b. Mergear los PR del celular #1198, #1199, #1200 con uno.sh EN SERIE (v1.163, 1.164, 1.165), cada uno como tarea de
      la sesión (run_in_background). Antes, leer D:\vrp-trabajo\temporales\s213-celular\INFORME.md y mirar el sitio en
      navegador real a 375 px tras cada merge. Si chocan entre sí al unir main, resolver en el worktree de merge.
   c. #1161 en el barrido de huecos del domingo 6-dic 20:43 UTC, si ya pasó.
   d. Cola de arreglos de docs/AUDIT_S213.md §6 (sin decisión de Nicolás), uno por PR, prueba que falle antes,
      verificador limpio (subagente en OTRO modelo con effort explícito), uno.sh: 2) «Sin datos» que no es tal (A-303);
      3) cobertura para los 42 (F-805); 4) vigilancia de la sombra por datetime_utc y sensor (F-801), hueco de Aqua en la
      cobertura (VC-03), vigilar cron-job.org (C-508); 5) prueba que mate «NRT sobre NRT» (E-703); 6) diario.html y
      potencia negativa (A-309, G-910); 7) documentos (D27, D23, marcas S186 en D20 y D24, actas r8 y r9, ficha, MEMORY.md,
      A119; la regla «MIR sólo nocturno» espera la decisión 9); 8) versiones fijas en workflows (C-507), token_edad (VC-04).
      Con varias, abrir sesiones de primer nivel por familia (start_session + detach) y orquestar.
   e. Lo que Nicolás decida del acta (ej. 2: sesión propia de diagnóstico de MODIS diurno en Chillán; A45 si toca pipeline/).
   f. Etapa 2 de los 87 sólo después de la cola y con la lista de F-812 (13 sistemas dentro de la grilla de un vigilado).
3. Reglas duras: A45; merges con uno.sh en serie como tarea de la sesión, nunca nohup; nada de git stash; git add por
   archivo; nunca experiments/_s176_codex/; temporales y worktrees en D:; números sólo de scripts; verificador limpio con
   mutaciones en todo PR propio que toque pipeline, evaluador o tablero; el esfuerzo de un agente se registra desde
   get_session o el parámetro effort, nunca del informe; no correr pruebas sobre un árbol en edición; nunca cerrar el
   turno con trabajo pendiente sin una tarea viva que despierte a la sesión.
4. Si la sesión no alcanza: deja en la nota viva qué quedó a medias y cierra con /cierre al umbral con el prompt de S215.
```
