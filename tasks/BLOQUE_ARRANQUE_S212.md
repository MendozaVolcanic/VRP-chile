# Bloque de arranque S212 (escrito por S211, 2026-12-04 ~16:40 UTC)

> El bloque anterior (S211, escrito por S210) queda como histórico en `tasks/BLOQUE_ARRANQUE_S211.md`. Detalle de S211
> en la bitácora `tasks/LOOP_OBJETIVOS.md` §6 (entrada S211, arriba) y en la nota viva
> `D:\vrp-trabajo\temporales\s211\s211_nota_viva.md`. S211 cerró por contexto (~600 mil tokens), sin nada en
> vuelo. Resultado de la sombra en la línea `SOMBRA` al pie.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.157** | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| Cadena de S210 (#1183, #1185, #1184) | **mergeada** v1.151 a v1.153; worktrees quitados | `git log origin/main --merges` |
| #1186 R10FX-108 (frescura de la referencia por volcán y sensor) | **mergeado** v1.154 | `avisos_referencia_por_volcan` en `scripts/vigilancia_sombra.py`; desde enero ningún par pasó más de 2 días sin fila; las tres guardias VERDE con el código nuevo |
| #1188 noche de borde de Aqua | **mergeado** v1.155 | causa del issue #1187; `scripts/revisar_sombra.py::_bordes_de_franja`; 8 de 8 mutaciones |
| #1190 noche vecina sin datos de NASA | **mergeado** v1.157 | complemento de #1188; Parinacota y Guallatiri verdes en producción |
| #1189 NRT acelerado | **mergeado** v1.156 | primera corrida en producción (run 47372226838): 7,5 min de punta a punta (antes 20 a 24), 11 de 11 verdes, 0 gránulos con error, 455 saltos de descarga |
| Issue #1187 (sombra de los 34 sin corrida verde) | **abierto**; lo cierra `nrt-monitor` con la próxima corrida PROGRAMADA verde | ver la línea `SOMBRA` al pie |
| Ronda 11 de Codex (frente Y, arreglos del 1 al 3-dic) | **terminada**: ciego, confrontación y verificador limpio; **acta sin escribir** | `D:\codex-vrp\_salida\ronda11\`; 9 hallazgos más 2 del verificador; ninguna alerta real perdida |
| Latencia | **medida por etapa** | `D:\vrp-trabajo\temporales\s211\latencia_etapas.txt` |
| cron-job.org de tarde | **sin cargar** (ninguna corrida el 3-dic entre 14:31 y 01:10 UTC) | pasos en `D:\vrp-trabajo\temporales\s210\CRON_JOB_ORG_TARDE.md` |
| Copia de Codex | base `d449a3f52` (v1.154) | `D:\codex-vrp\BASE.txt` |
| Worktrees | sólo el canónico | `git worktree list` |
| Disco | C: 17 GB, D: 20 GB | `df -h`; ver §c sobre la paginación |
| Sin commitear en `loop/activo` | sólo lo ajeno de siempre (`experiments/_s140/`, `_s160_espacial/...`, `_s176_codex/`, nunca tocar) | `git status --porcelain` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Cargar los tres disparos de tarde en cron-job.org (preguntado dos veces, sin respuesta) | lo carga él / lo cargo yo en su Chrome, con su sí en el chat | Hacerlo: las pasadas diurnas de Aqua bajan de 4,2 h a 1,95 h (simulado con las horas reales de NASA), igual que MIROVA. Expresión `10 0-12,22,23 * * *` UTC. Agregar las 21:10 no aporta. |
| 2 | Cambiar `store.py` para que el definitivo tampoco dé vuelta lo VISIBLE (R11FY-102, A45) | sí / no por ahora | Sí, con tag defensivo: es una condición más en la comparación de alerta (la decisión visible en el cráter). Hoy es latente: 0 casos en 1.749 pasadas del 12-nov al 3-dic, 263 con alerta en las dos versiones, ninguna movida más de 0,5 km. |
| 3 | Aprobar el acta de la ronda 11 | | Primero hay que escribirla (§f). |
| 4 | Reiniciar el computador | ahora / cuando pueda | Cuando pueda: C: se recuperó a 17 GB. |
| 5 | Licencia #1167, alertas diurnas #813, plan del paper y congreso #913 | | Sin cambio: #1167 espera titularidad institucional y el PDF de Springer. |

**Ya decidido en S211 (no volver a preguntar):** los 2 casos publicados de R8FU-103 se dejan y se declaran; los 87
volcanes van por etapas, unos 10 primero; no habrá VRP por píxel en el record.

**Preguntas de Nicolás sin respuesta explícita:** ninguna (los pedidos de mejorar el tiempo de llegada y de listar lo
pendiente se respondieron con la tabla de latencia, los cambios y la lista).

## c. Lo aprendido (memoria: `feedback_s211_lecciones.md`)

- **REGLA GENERAL:** el verificador limpio encontró un defecto serio en los tres PR de S211, y en los tres era de diseño,
  no de código. No saltárselo aunque el cambio sea chico y las pruebas estén verdes.
- **REGLA GENERAL:** una excusa en una vigilancia tiene que exigir que TODO lo esperado haya fallado por la causa excusada,
  no que haya fallado algo (un gránulo de borde tapaba la pérdida de la pasada buena de la misma noche).
- **REGLA GENERAL:** un control que prueba que algo funciona tiene que ocurrir ANTES de lo que protege. La corrida va del
  día más viejo al más nuevo; mi control quedaba al final.
- **REGLA GENERAL:** si C: cae varios GB en horas, mirar `C:\pagefile.sys` antes de borrar archivos: Windows lo agranda con
  la memoria comprometida alta (llegó a 22,7 GB) y lo achica al reiniciar.
- **Proyecto:** para saber en qué se va la demora, la hora de producción de NASA viene en el nombre del archivo: separa lo
  de NASA de lo nuestro (`latencia_etapas.py`).
- **Proyecto:** ensayar un workflow del NRT desde una rama sirve para medir el procesamiento, pero el `git pull` contra
  main baja toda la historia y se atasca en el grupo `push-main`: cancelar apenas termine el procesamiento.
- **Proyecto:** las pruebas de vigilancias deben armar la referencia con los 11 volcanes (la real los trae siempre).
- **Proyecto:** el cron `schedule` de GitHub entrega con horas a un día de atraso; los disparos de cron-job.org, puntuales.

## d. Problemas abiertos e hipótesis

- **CONFIRMADO (sintético), latente:** R11FY-102, ver §b.2.
- **CONFIRMADO (sintético):** R11FY-103 y R11FY-V201: en `scripts/cobertura_publicada.py` el aviso «pasada no medida» se
  borra sin que la pasada se haya medido (una corrida parcial, o una limpia cuyo catálogo no la lista). Gravedad 2, sin A45.
- **CONFIRMADO:** con 11 trabajos a la vez hubo hasta 3 reintentos de subida en 3 volcanes; todos subieron (tope 8).
- **CONFIRMADO:** con Terra cesado, un hueco de Aqua deja a TODOS los volcanes sin MODIS (4-dic, de noche). No es pérdida
  nuestra; si NASA repone esos archivos, el NRT los toma solo durante 7 días.
- **CONFIRMADO, costo declarado:** si la vía MODIS empezara a descartar todo, la sombra sale verde la primera noche.
- **SOSPECHA:** con el arreglo de Aqua, en 4 volcanes del extremo norte habrá una ventana roja muy de vez en cuando (3
  noches de borde en 8 días, visto en ventanas contadas de 626 días).
- **SOSPECHA:** `scripts/revisar_guardia_modis.py` no tiene la excusa de borde; podría dar un rojo parecido en Isluga.
- Pendiente de fecha: **#1161 en el barrido de huecos del domingo 6-dic 20:43 UTC**.

## e. Ya cerrado, no rehacer

- R10FX-108: mergeado y con las guardias verdes. No hay falsas alarmas (0 avisos con la referencia viva).
- La sombra roja del 3-dic NO perdió datos: Parinacota y Guallatiri quedaron en el borde de la franja de Aqua. 22
  volcán-noches así en 30 días, todas sueltas, en 6 volcanes de 18 a 22° S. No limitar la excusa al norte: los otros 26
  también tienen 2 a 4 huecos en 657 días.
- De noche no hay nada que ganar contra MIROVA: 2,66 h nuestras, 2,85 h de ellos; 2,07 h son de NASA.
- El definitivo no ha movido ninguna alerta fuera del cráter (0 de 263): R11FY-102 no es un incidente.
- «Las guardias perdieron la clave generado» era un error de mi consulta (la clave es `generated_utc`), no del dato.
- R11FY-101 no es alcanzable en el NRT (la carpeta de descargas se borra); gravedad 1.

## f. Prompt para S212

```
Retomas VRP Chile como sesión dueña del loop (S212). Español de Chile, sin guiones largos, rutas absolutas.
Si te abrió otra sesión, mcp__ccd_session_mgmt__detach_session("self"). S211 cerró y no trabaja más.
Nicolás autorizó seguir sin preguntar cada paso (cierre preferido a los 550 mil tokens; tope 700 mil).

1. Verifica antes de creer: git fetch --prune; ficha de main (esperado v1.157 o más); gh pr list; gh issue list; df de C: y
   D:; hora del servidor. Lee tasks/BLOQUE_ARRANQUE_S212.md (rama loop/activo) y la entrada S211 de
   tasks/LOOP_OBJETIVOS.md §6; nota viva D:\vrp-trabajo\temporales\s211\s211_nota_viva.md.
2. Trabajo, en orden:
   a. Issue #1187: si la sombra programada salió verde y nrt-monitor no lo cerró, mirar por qué.
   b. Mirar las corridas nocturnas del NRT acelerado (#1189): duración, reintentos de subida, ningún volcán sin subir; y
      repetir D:\vrp-trabajo\temporales\s211\latencia_etapas.py con las fechas nuevas para ver la mejora real.
   c. Escribir el acta de la ronda 11 (docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA11_<fecha>.md, molde: la de la ronda 10) con
      D:\codex-vrp\_salida\ronda11\fy_r11_verificacion\VEREDICTO.md y la medición volteo_visible.txt. Declarar ahí los 2
      casos publicados de R8FU-103 (Láscar 2026-11-08 08:00, 0,246 MW; Chillán 2026-11-28 21:10, 16,45 MW).
   d. Arreglar R11FY-103 y R11FY-V201 en scripts/cobertura_publicada.py con prueba que falle antes y verificador limpio.
   e. Con el sí de Nicolás (A45 y tag defensivo): R11FY-102 en pipeline/store.py.
   f. Verificar #1161 en el barrido del domingo 6-dic 20:43 UTC, si ya pasó.
   g. Si Nicolás cargó el cron-job.org de tarde: verificar la corrida workflow_dispatch de las 22:10 UTC.
   h. Etapa 1 de los 87 volcanes (aprobada): Puntiagudo-Cordón Cenizos, Apagado o Hualaihué, Hornopirén, Fui, Monte
      Burney, Reclus, Yanteles, Socompa, Maipo y Lautaro, en la sombra de los 34, con el rótulo «Preliminar, sin referencia
      de MIROVA». Plan y costos: docs/INFORME_DATOS_Y_87_VOLCANES_S207.md §h (rama loop/activo).
3. Reglas duras: A45; merges con D:\vrp-trabajo\temporales\s195\merge\uno.sh en serie y SIEMPRE como tarea de la sesión
   (run_in_background), nunca con nohup; nada de git stash; git add por archivo; nunca experiments/_s176_codex/; temporales
   y worktrees en D: (crear un worktree tarda más de 2 min: en segundo plano); números sólo de scripts; verificador limpio
   con mutaciones en todo PR propio que toque el pipeline, un evaluador o el tablero; no correr la suite completa con otros
   agentes corriendo suites; nunca cerrar el turno con trabajo pendiente sin una tarea viva que despierte a la sesión.
4. Si la sesión no alcanza: deja en la nota viva qué quedó a medias y cierra con /cierre al umbral con el prompt de S213.
```

SOMBRA (17:43 UTC, final): la corrida 47367058690 terminó roja en Parinacota y Guallatiri: a NASA le faltó Aqua el 4-dic de
07:30 a 09:20 UTC (23 archivos seguidos, ausentes en CMR y en LANCE; MIROVA tampoco publicó MODIS ese día) y la regla de
#1188 exigía la noche vecina medida. Corregido en #1190 (v1.157); los dos volcanes corrieron verdes en producción (runs
47386237296 y 47388257460). El issue #1187 sigue abierto hasta la próxima corrida PROGRAMADA verde.
