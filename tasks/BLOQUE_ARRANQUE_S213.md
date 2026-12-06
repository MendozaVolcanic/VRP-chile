# Bloque de arranque S213 (escrito por S212, 2026-12-06 ~06:15 UTC)

> El bloque anterior (S212, escrito por S211) queda como histórico en `tasks/BLOQUE_ARRANQUE_S212.md`. Detalle de S212
> en la bitácora `tasks/LOOP_OBJETIVOS.md` §6 (entrada S212, arriba) y en la nota viva
> `D:\vrp-trabajo\temporales\s212\s212_nota_viva.md`. S212 cerró por contexto, sin nada en vuelo (ningún agente,
> worktree ni tarea de la sesión vivos al escribir esto).

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.159** | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| #1194 R11FY-103 y R11FY-V201 (aviso «pasada no medida») | **mergeado** v1.158 (2026-12-06 03:29 UTC) | `pipeline/fetch.py` anota `ofrecidas`; `scripts/cobertura_publicada.py::_siguen_sin_medir`; `tests/test_r11fy103_pendiente_no_medida_s212.py` (20); verificador limpio APROBAR CON CAMBIOS, D1 arreglado, 5 de 5 mutaciones mueren |
| Prueba del KMZ con tolerancia (dentro de #1194) | **mergeado** | `tests/test_tablero_kmz_pixeles_s209.py`: bt_c con ±0,05 °C (JS 14,3 contra Python 14,2 en 287,40 K) |
| #1195 etapa 1 de los 87 | **mergeado** v1.159 (05:02 UTC) | Socompa, Maipo, Fui, PuntiagudoCordonCenizos, Hornopiren, ApagadoHualaihue, Yanteles, Lautaro, Reclus, MonteBurney; `tests/test_etapa1_87_s212.py`; verificador limpio APROBAR CON CAMBIOS, cambios hechos |
| Primera sombra con los 42 | **verde** | run 47611113142: 42 de 42 trabajos; los 10 con 40 a 63 records de la vía (8 días) |
| Vigilancia de la sombra | **OK, 42 volcanes** | run 47615460466 (despachada a mano) |
| Acta ronda 11 de Codex | **APROBADA por Nicolás** («Sí, apruébala», 2026-12-06 ~06:30 UTC); #1193 en `uno.sh` como v1.160 al cerrar (log `D:\vrp-trabajo\temporales\s195\merge\uno_1193.log`) | `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA11_2026-12-06.md` en la rama `s212-acta-r11`; decisión 2 marcada hecha en #1194 |
| Issue #1187 | **cerrado** por nrt-monitor 2026-12-05 08:15 | sombra programada verde |
| Issue #1196 (guardia K MODIS «ciega» en Isluga) | **abierto, FALSA ALARMA diagnosticada** | comentario S212: Aqua no tomó a Isluga de noche desde el 2-dic (borde el 3, huecos de NASA el 4 y 5) |
| NRT acelerado (#1189) | **verde** | corridas de 3,3 a 4,7 min el 5-dic |
| Latencia 5-dic | medida | `D:\vrp-trabajo\temporales\s212\latencia_05dic.txt` |
| cron-job.org de tarde | **sin cargar** | dispara sólo 01:10 a 12:10 UTC (sin 00:10, 22:10, 23:10) |
| Worktrees | sólo el canónico | `git worktree list` |
| Disco | **C: 6,2 GB**, D: 19 GB | `C:\pagefile.sys` en 21,4 GB, memoria comprometida 48,2 de 52,5 GB por procesos Python de OTRAS sesiones (mapas, render, Sentinel-2); bajo 3 GB se para |
| Sin commitear en `loop/activo` | sólo lo ajeno de siempre (`experiments/_s140/`, `_s160_espacial/...`, `_s176_codex/`, nunca tocar) | `git status --porcelain` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Cargar los tres disparos de tarde en cron-job.org (preguntado tres veces) | lo carga él / lo cargo yo en su Chrome con su sí | **Hacerlo**: MODIS Aqua de día espera 3,4 h nuestras (5-dic: la 20:40 publicada 21:48, procesada 01:13). Expresión `10 0-12,22,23 * * *` UTC; pasos en `D:\vrp-trabajo\temporales\s210\CRON_JOB_ORG_TARDE.md` |
| 2 | R11FY-102 en `pipeline/store.py` (A45) | **DECIDIDO: sí.** Nicolás, 2026-12-06, textual: «Sí, aplica R11FY-102 con tag defensivo» | lo hace S213 (ver §f) |
| 3 | Acta de la ronda 11 (#1193) | **DECIDIDO: aprobada** | verificar que `uno.sh` la mergeó |
| 4 | Nombres que chocan con los volcanes nuevos (verificador #1195, gravedad 2) | dejar «Yate-Hornopirén» y «Corcovado-Yanteles» / mostrar «Yate» y «Corcovado» | **«Yate» y «Corcovado»**: sus coordenadas son las de Yate y Corcovado, y Hornopirén (13 km) y Yanteles (34 km) ahora tienen tarjeta propia |
| 5 | Radios del edificio en el visor (D-H, S196) | | **Fijarlos**: destraba el P0 del experimental. Visor https://claude.ai/artifact/YaZuZ3pWuxfAZQG2UJY7PL; al 2026-12-06 tiene **0 radios guardados** (`db_list radios` vacío) |
| 6 | D-A (Laguna del Maule), D-C (vara de Lastarria), D-D (zona A de Cordón Caulle) del plan del experimental | ver `docs/PLAN_EXPERIMENTAL_MEJORAS_S196.md` §14 | las recomendaciones de esa tabla |
| 7 | Reiniciar el computador | ahora / cuando pueda | **Pronto**: C: 6,2 GB; el reinicio achica el pagefile |
| 8 | #1167 licencia, #813 día, #913 plan del paper | | Sin cambio |

**Pedido de Nicolás tras el cierre (2026-12-06, textual):** «revisa si podemos generar una auditoria de todo el proyecto
piensa tu que es todo, para que no falte nada, codigos, visor, reglas etc, que busque posibles errores, formas de mejorar,
cosas faltantes y otras cosas que tu recomiendes generar un plan con skills, tenemos tokens de sobra para todo,
necesitamos hacerlo en paralelo si es posible, puedes iniciar sesiones nueva tu mismo, y que no estan anidadas, genera la
nueva sesion luego de cerrar esta». Plan escrito: `docs/PLAN_AUDITORIA_S213.md` (rama `loop/activo`). S213 lo ejecuta.

**Preguntas de Nicolás de S212:** «como podemos mejorar todo? algo mas que hacer con el experimental?» (2026-12-06
~05:10 UTC). Respondida en el chat: lo de arriba (1, 2, 5, 6), más la vigilancia de huecos de Aqua y la etapa 2 tras
2 o 3 días. No quedan preguntas sin respuesta.

## c. Lo aprendido (memoria: `feedback_s212_lecciones.md`)

- **REGLA GENERAL:** para saber qué pruebas toca un cambio de conteo, el `grep` por nombre de archivo no alcanza: una
  prueba que lee la grilla por un módulo (`test_reproc_historia_via_s180`) se escapó y la encontró el CI. Correr el CI
  (o la suite entera, sin otros agentes con suites) antes de dar los conteos por al día.
- **REGLA GENERAL:** una prueba que compara un valor redondeado en dos lenguajes es frágil en el borde (14,25 °C): cae
  el día que llega un dato justo ahí. Comparar con tolerancia de medio decimal.
- **REGLA GENERAL:** no corras pruebas sobre un árbol que estás editando (A112): la primera corrida de la etapa 1 quedó
  inválida por eso y hubo que repetirla.
- **REGLA GENERAL:** antes de leer una caída de disco como problema propio, mira la memoria comprometida y de quién son
  los procesos: hoy eran de otras sesiones.
- **Proyecto:** en `frontend/index.html` las líneas están citadas por número (guarda G8): un volcán nuevo va en la
  misma línea del volcán al norte, sin agregar líneas; y un comentario `//` en esa línea deja comentado todo lo que
  viene después.
- **Proyecto:** un volcán nuevo en la sombra hace que la vigilancia abra un issue falso hasta su primera corrida (no
  hay gracia por volcán): despachar `sombra-34.yml` apenas se mergea.
- **Proyecto:** con Terra cesado, MODIS de noche es sólo Aqua; dos noches seguidas sin Aqua en NASA (4 y 5-dic)
  dejaron «ciega» la guardia de Isluga sin culpa de nadie.

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** Aqua sin datos de noche en NASA dos días seguidos: LANCE MYD021KM día 338 huecos 07:30-09:20 y
  18:15-20:25; día 339 huecos 06:30-10:00 y 17:55-19:20 (días 336 y 337 completos). MIROVA tampoco publicó MODIS
  nocturno el 4 ni el 5.
- **CONFIRMADO:** el aviso «la guardia no produce hace N días» (`vigilancia-guardia-modis.yml`) no distingue un
  hueco de Aqua de una guardia caída (#1196). Arreglo propuesto: exigir que producción tenga una pasada nocturna que la
  guardia no tiene. Sin A45.
- **CONFIRMADO, latente:** R11FY-102 (ver §b.2).
- **CONFIRMADO (verificador #1194), gravedad 1:** D2 (un día queda sin cerrar una corrida más si el record borra una
  pendiente no ofrecida) y D3 (pendiente con motivo «búsqueda fallida» no se borra con su record, el tablero no la
  muestra). Transitorios; deuda declarada.
- **CONFIRMADO (verificador #1195), gravedad 1:** las 10 entradas nuevas no traen `gvp_id`; el generador
  `experiments/_s212_etapa1_87/generar_grillas_etapa1.py` no se puede volver a correr como control (exige que haya
  exactamente 10 sin grilla).
- **SOSPECHA:** Aqua se está degradando (dos noches seguidas); mirar LANCE días 340 en adelante.
- **SOSPECHA:** en 4 volcanes del extremo norte habrá rojos ocasionales por borde de Aqua (de S211).
- Pendiente de fecha: **#1161 en el barrido de huecos del domingo 6-dic 20:43 UTC.**

## e. Ya cerrado, no rehacer

- R11FY-103 y R11FY-V201: cerrados en #1194; con D1 (falla sin minuto) también. No reabrir sin un caso real.
- La primera prueba roja del CI de #1194 (`test_tablero_kmz_pixeles_s209`) NO era un defecto del tablero: redondeo.
- Las 3 pasadas con VRP de los 10 nuevos (Maipo 2026-11-29 06:12 a 13,2 km, 0,22 MW; Maipo 11-30 05:54 a 26,4 km,
  0,32 MW; Fui 11-30 05:54 a 8,4 km al NE, 0,24 MW) son lejanas y débiles; Fui no apunta al Mocho-Choshuenco (que está
  al SO). No es actividad.
- El experimental no corre desde el 22-nov **a propósito** (D-B de S196): no es un workflow roto.
- #1196 no es una guardia caída (ver §d).

## f. Prompt para S213

```
Retomas VRP Chile como sesión dueña del loop (S213). Español de Chile, sin guiones largos, rutas absolutas.
Si te abrió otra sesión, mcp__ccd_session_mgmt__detach_session("self"). S212 cerró y no trabaja más.
Nicolás autorizó seguir sin preguntar cada paso (cierre preferido a los 550 mil tokens; tope 700 mil).

1. Verifica antes de creer: git fetch --prune; ficha de main (esperado v1.159 o más); gh pr list; gh issue list; df de C: y
   D: (C: estaba en 6,2 GB; bajo 3 GB, parar y avisar); hora del servidor. Lee tasks/BLOQUE_ARRANQUE_S213.md (rama
   loop/activo) y la entrada S212 de tasks/LOOP_OBJETIVOS.md §6; nota viva D:\vrp-trabajo\temporales\s212\s212_nota_viva.md.
2. Trabajo, en orden:
   a. Verificar que #1193 (acta r11, aprobada) quedó mergeado como v1.160; si no, mergearlo con uno.sh.
   b. AUDITORÍA INTEGRAL (pedido de Nicolás, textual en §b): ejecutar docs/PLAN_AUDITORIA_S213.md. Leer antes
      C:\Users\nmend\OneDrive\Escritorio\claude\GUIA_MAESTRA_AUDITORIAS.md y docs/_prompts/PREAMBULO-AUDITOR.md.
      Siete frentes (A a G) en dos olas, cada uno en una sesión NUEVA de primer nivel: start_session y enseguida
      mcp__ccd_session_mgmt__detach_session con su id. Tú orquestas y verificas; no auditas.
   c. R11FY-102 (A45 APROBADO por Nicolás: «Sí, aplica R11FY-102 con tag defensivo»): tag pre-s212-store-r11fy102 en
      origin/main y push del tag ANTES de tocar pipeline/store.py; comparar también si la alerta es de cráter
      (distance_class == "summit") y guardar clase y distancia en standard_alternativo; propuesta del verificador en
      D:\codex-vrp\_salida\ronda11\fy_r11_verificacion\propuestas\R11FY-102_store.diff; prueba que falle antes,
      verificador limpio con mutaciones, uno.sh. Va en paralelo a la auditoría (rotularlo como posterior a la BASE).
   d. #1161 en el barrido de huecos del domingo 6-dic 20:43 UTC, si ya pasó.
   e. #1196: arreglar el aviso de la guardia MODIS para que exija una pasada nocturna de producción que la guardia no
      tenga (prueba con el caso de Isluga del 3 al 5-dic, verificador limpio). Si el frente C o F de la auditoría lo toma,
      no duplicar.
   f. Aqua: mirar LANCE (https://nrt3.modaps.eosdis.nasa.gov/api/v2/content/details/allData/61/MYD021KM/2026/<día>)
      desde el día 340; si siguen los huecos nocturnos, proponer una vigilancia (o dejarlo al frente C).
   g. Si Nicolás eligió «Yate» y «Corcovado», o guardó radios en el visor: aplicarlo (ver §b).
   h. Etapa 2 de los 87, después de la auditoría y de 2 o 3 días de la etapa 1 sin problemas (molde: PR #1195).
3. Reglas duras: A45; merges con uno.sh en serie y SIEMPRE como tarea de la sesión (run_in_background), nunca con
   nohup; nada de git stash; git add por archivo; nunca experiments/_s176_codex/; temporales y worktrees en D: (crear uno
   tarda más de 2 min: en segundo plano); números sólo de scripts; verificador limpio con mutaciones en todo PR propio
   que toque el pipeline, un evaluador o el tablero; no correr pruebas sobre un árbol que se está editando; nunca cerrar
   el turno con trabajo pendiente sin una tarea viva que despierte a la sesión.
4. Si la sesión no alcanza: deja en la nota viva qué quedó a medias y cierra con /cierre al umbral con el prompt de S214.
```
