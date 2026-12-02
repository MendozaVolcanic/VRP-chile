# Bloque de arranque S209 (escrito por S208, 2026-12-01 ~23:15 UTC)

> **HISTÓRICO desde S209 (2026-12-02 21:40 UTC):** el vigente es `tasks/BLOQUE_ARRANQUE_S210.md`.

> El bloque anterior (S208, escrito por S207) queda como histórico en `tasks/BLOQUE_ARRANQUE_S208.md`. Detalle de S208
> en la bitácora `tasks/LOOP_OBJETIVOS.md` §6 (entrada S208, arriba) y en la nota viva
> `D:\vrp-trabajo\temporales\s208\s208_nota_viva.md`. S208 cerró por dos hitos grandes y contexto (~480 mil).
> **Estado fijado CON TRABAJO EN CURSO:** la cadena de la ronda 8 de Codex (`D:\vrp-trabajo\temporales\s208_r8\cadena_r8.sh`,
> lanzada con nohup) espera la reposición de la ventana de Codex (98 % a las 22:50 UTC) para correr la confrontación del
> frente U (`fub`) hacia las 01:10 UTC del 2-dic. Registro: `D:\vrp-trabajo\temporales\s208_r8\corridas\cadena.log`;
> al terminar escribe «cadena ronda 8 terminada» o `corridas\cadena.parada`. Hora del servidor al cerrar: 23:09 UTC.

## 0-prev. Actualización del 2026-12-02 ~16:40 UTC (S208 siguió por pedido de Nicolás: «SI, hace todo lo que recomiendes ademas revisa si hay working trees o cosas que ya no necesitemos»)

Esta sección manda sobre lo de abajo, que queda como el cierre de la noche del 1-dic.

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.141** | #1170 acta r7 aprobada (v1.139), #1168 juzgada de #1166 + D36 (v1.140), #1172 `CLAUDE.md` corto (v1.141) |
| #1166 | **cerrado**: la del 30-nov 20:50 juzgada en la guardia y en el audit | PR #1168, verificador limpio APROBAR (`D:\vrp-trabajo\temporales\s208\v1168\INFORME.md`) |
| Ronda 7 | **terminada** (acta aprobada y mergeada) | `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA7_2026-12-01.md` |
| Ronda 8 | frentes V y U **terminados y verificados**; falta el cierre informado en Codex, su verificador y el acta | `D:\codex-vrp\_salida\ronda8\RESUMEN_R8_PARA_NICOLAS.md`; U: `fu_r8_verificacion\VEREDICTO.md` |
| Tokens | `CLAUDE.md` 39,9 a 24,5 mil caracteres (las 105 reglas A siguen; la historia en `docs/CLAUDE_HISTORIA.md`, sección S208) y copiado a `loop/activo`; `MEMORY.md` 18,5 a 8,7 mil (archivo `MEMORY_ARCHIVE_FEEDBACK_S124_S201.md`) | #1172; respaldo `D:\vrp-trabajo\temporales\s208\MEMORY_antes_recorte.md` |
| Worktrees | sólo el canónico; quitados s207-licencia, s208-acta-r7, s208-l1b, s208-claude | `git worktree list` |
| Ramas | 155 ramas locales integradas borradas con `-d`; quedan 382 (no integradas en `loop/activo`) | `D:\vrp-trabajo\temporales\s208\ramas_borradas.txt` |
| Temporales en D: | **borrados** con el sí de Nicolás tras una segunda revisión: 849 rutas (pytest, mutaciones y copias de git que están en el remoto); antes se rescataron 67 archivos útiles (260 KB, verificados por sha256) en `D:\vrp-trabajo\temporales\s208\rescatados\`. D: de 8,3 a 21 GB libres | `D:\vrp-trabajo\temporales\s208\revision2\INFORME.md` |
| Disco | C: 14 GB, D: 8,5 GB | `df -h` |

**Decisiones que esperan a Nicolás (reemplazan la §b de abajo donde se toquen):**

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | Temporales | **Hecho** (2-dic ~17:30 UTC). Quedan 3,11 GB DUDOSOS sin tocar (`D:\vrp-trabajo\temporales\s208\rutas_dudosas_regenerables.txt`). |
| 2 | Arreglo mínimo de `pipeline/store.py` para R8FU-101 y R8FU-114: rehusar el reemplazo NRT por Standard si borra una alerta medida con una escena no medida o si baja de la vía a K | **Sí, con A45** (tag defensivo, prueba que falle antes, verificador limpio). No cambia ninguna de las 1.391 transiciones reales de noviembre. Código propuesto en el VEREDICTO del frente U. |
| 3 | Política R8FU-103: ¿el Standard debe reemplazar al NRT cuando MIROVA publica desde el NRT? | Decidir aparte; dos alertas aparecieron así en noviembre (Láscar 0,246 MW, Chillán 16,45 MW contra RUTINA). Opción conservadora: mantener lo publicado del NRT y guardar el Standard como versión alternativa. |
| 4 | Desactivar plugins de cuenta sin uso (ventas, finanzas, legal, marketing, RR. HH., operaciones, producto) | Sí; se hace en claude.ai, Configuración, Plugins (Claude no puede). |
| 5 | Tres disparos de tarde en cron-job.org para MODIS Aqua de día; 87 volcanes por etapas; peso del repo; licencia #1167 | como en la §b de abajo. |

**Prompt para S209:** el de la §f de abajo, cambiando el punto 2 por: (a) cierre informado de la ronda 8 en Codex
(plantilla `D:\vrp-trabajo\temporales\s207\r7\cierre_r7.txt` adaptada a los frentes V y U, perfiles `vrp_r8`), su
verificador limpio y el acta en PR borrador; (b) lo que Nicolás decida de las decisiones 1 a 3 de arriba; (c) verificar
#1161 en el barrido de huecos del domingo 6-dic 20:43 UTC.

**Lección nueva (REGLA GENERAL):** un proceso lanzado con `nohup ... &` desde la sesión muere con ella en Windows (la
cadena de la ronda 8 se cortó en una espera de 2,3 h); un paso largo que debe sobrevivir al cierre va a una tarea
programada o se relanza al retomar.

## a-prev. Todo en una pantalla (cierre del 1-dic, histórico)

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.138** | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| #1169 R7C-101 (regresión de #1161 en la búsqueda) | **mergeado** v1.137, 2026-12-01 22:09 UTC: LANCE completa el Standard a medias cuando el complemento NRT falla | `tests/test_r7c101_lance_tras_complemento_fallido_s208.py` (cae con main); 251 pruebas de búsqueda verdes; verificador limpio APROBAR (`D:\vrp-trabajo\temporales\s208\v1169\INFORME.md`) |
| #1171 R7C-105 y R7C-V203 (tablero) | **mergeado** v1.138, 22:49 UTC: plazo de 60 s hasta la respuesta (300 s en la historia completa), encabezado «Cargando datos» y «No se pudo cargar el tablero» si `init()` falla; Pages verificado en vivo (43 tarjetas, «Sistema Operativo» tras cargar) | `tests/test_tablero_carga_colgada_r7c105_s208.py`; verificador limpio APROBAR CON CAMBIOS, H1 y H2 arreglados (`...\s208\v1171\INFORME.md`) |
| #1166 (Chillán MODIS día) | **diagnosticado con L1B, espera a Nicolás**: ninguna diferencia de insumo explica las pérdidas; recomendación juzgar la del 30-nov 20:50 | PR borrador **#1168** (rama `s208-l1b-chillan`, `experiments/_s208_l1b_chillan/INFORME.md`, pre-registro tag `s208-prereg-l1b`, run 46748389633); 2 comentarios en #1166 |
| Acta de la ronda 7 | **PR borrador #1170** (rama `s208-acta-r7`): propone dar la ronda por terminada (decisiones 1 y 3 ya hechas con #1169 y #1171) | `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA7_2026-12-01.md` |
| Ronda 8, frente V (vía MODIS de día) | **terminado y verificado**: ningún defecto de código calla o inventa una alerta de hoy; todo en gravedad 2 o menos | `D:\codex-vrp\_salida\ronda8\fv_r8\` y `fv_r8_verificacion\VEREDICTO.md`; resumen `D:\codex-vrp\_salida\ronda8\RESUMEN_R8_PARA_NICOLAS.md` |
| Ronda 8, frente U (reemplazo NRT por Standard en `store.py`) | **ciego terminado**; confrontación en cola (~01:10 UTC); falta verificador limpio y acta | `D:\codex-vrp\_salida\ronda8\fu_r8\` (17 hallazgos, gravedades 4 y 5 en código); insumo `_insumos\U\reemplazos_tier_a.csv` |
| Informe de tokens al iniciar | en `loop/activo` (`dfecc83d5`); **espera a Nicolás** | `docs/INFORME_TOKENS_ARRANQUE_S208.md` |
| PR #1167 licencia | borrador sin cambios (titularidad y PDF de Springer) | rama `s207-licencia` |
| Disco | C: 18 GB, D: 6,7 GB | `df -h` |
| Sin commitear en `loop/activo` | sólo lo ajeno de siempre (`experiments/_s140/`, `_s160_espacial/...`, `_s176_codex/`, nunca tocar) | `git status --porcelain` |
| Worktrees | canónico; `D:\vrp-trabajo\wt\s207-licencia` (#1167), `s208-acta-r7` (#1170), `s208-l1b` (#1168), los tres dispersos o chicos | `git worktree list` |
| Carpeta vacía `C:\d\vrp-trabajo\wt` | creada por error (MSYS_NO_PATHCONV con una ruta /d/); el chequeo de seguridad no deja que Claude la quite | Nicolás la borra a mano |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | #1166: juzgar la pérdida MODIS diurna de Chillán del 30-nov 20:50 (8,17 MW) | juzgar sin tocar el detector / otra cosa | **Juzgar.** La sonda L1B (26 de 26 reproducidas) muestra que ningún insumo la explica, y la ronda 8 (frente V, confrontación y verificador) lo mantiene. Si dice que sí: anotar en `experiments/_s171_modd_adopcion/sombra_pasadas_juzgadas_modis.json` y en `PERDIDAS_ACEPTADAS` de `scripts/auto_audit_weekly.py` dentro del PR #1168 y mergearlo. **Si no decide antes del lunes 7-dic, el audit semanal la marca.** |
| 2 | Acta de la ronda 7 (#1170) | aprobar / cambiar | Aprobar: deja la ronda terminada, acepta R7FS-103, 104, 109 como límites declarados y R7C-103, 104, 106 como deuda menor. |
| 3 | Tokens al iniciar (`docs/INFORME_TOKENS_ARRANQUE_S208.md`) | subir el umbral / recortar lo que se carga / dejar | **No subir** el umbral de 550 mil: cada 150 mil extra cuesta ~19 % más. **Sí recortar**: `CLAUDE.md` del proyecto de 41 a ~18 mil caracteres con punteros a la historia, `MEMORY.md` de 18 a ~9 mil, desactivar plugins de negocio sin uso: ~4 % menos por sesión. |
| 4 | Ronda 8, frente U: arreglos en `pipeline/store.py` (A45) | esperar su verificador / no tocar | Esperar el verificador limpio del frente U (S209). Candidato claro: que una escena Standard no medida no reemplace una alerta NRT medida (R8FU-101). Requiere tag defensivo y tu sí. |
| 5 | K1 diurno de MODIS: -0,5 del `.m` de VIIRS 750 o -0,6 de la Tabla 1 (R8FV-V201) | declararlo en D36 / cambiar a -0,6 con A/B | Declararlo en D36 ya; cambiar sólo con A/B (A45): hoy sin casos. |
| 6 | Tres disparos de tarde en cron-job.org (22:10, 23:10, 00:10 UTC) | sí / no | Sí: hoy el último NRT fue 12:10 UTC y el cron de GitHub no corrió en ~11 h. Es en tu cuenta. |
| 7 | 87 volcanes del Ranking 2023 | por etapas / todavía no | Por etapas, ~10 primero; antes mover la sombra a cron-job.org. |
| 8 | Peso del repo (13,7 GB), licencia #1167, heredadas (#813, laboratorio, 32 sin MIROVA, D-H, MEJ-4, MEJ-8, MEJ-6, D-D, D-C, PAT en settings.json) | | ver bloque S207 §b |

**Ya decidido (no volver a preguntar):** investigar #1166 con el L1B (Nicolás, 2026-12-01); usar el cupo de Codex para
seguir auditando; sesión no anidada.

**Preguntas de Nicolás en S208 sin respuesta explícita:** ninguna. Su pedido «analiza nuestro gasto de tokens» se
respondió con `docs/INFORME_TOKENS_ARRANQUE_S208.md`; espera su decisión (§b.3).

## c. Lo aprendido

- **REGLA GENERAL:** `git checkout <ref> --` sin rutas deja el checkout en HEAD separado. S208 lo hizo en el canónico y
  un commit quedó fuera de `loop/activo` (arreglado con cherry-pick). Para leer de otra rama: `git show ref:archivo`.
- **REGLA GENERAL:** con `MSYS_NO_PATHCONV=1` exportado, una ruta `/d/...` pasada a git se vuelve `C:/d/...` (creó
  `C:\d\vrp-trabajo\wt`). Para worktrees en D:, escribir `D:/vrp-trabajo/...` y no exportar la variable en la misma línea.
- **REGLA GENERAL:** un worktree disperso (`git worktree add --no-checkout` y `git sparse-checkout set --no-cone`) pesa
  4 MB a 500 MB en vez de 1,8 GB; `git add` de un archivo fuera del patrón exige `--sparse` o ampliar el patrón.
- **Proyecto:** «las N pérdidas son todas de X» puede ser efecto de selección: antes de concluir algo de un volcán,
  contar cuántas alertas de la referencia tiene cada volcán en esa clase (en MODIS de día, las 15 de MIROVA son de Chillán).
- **Proyecto:** el reemplazo automático NRT por Standard puede crear o cambiar alertas: lo publicado puede ser Standard
  mientras MIROVA vio el NRT. En noviembre, 1.391 reemplazos, 0 alertas perdidas y 2 aparecidas (una, Chillán 28-nov
  21:10, 16,45 MW contra RUTINA de MIROVA). Al comparar con MIROVA, mirar `product_version`.
- **Proyecto:** «alerta de MIROVA» es la lectura A (fila ALERTA_TERMICA con VRP > 0); las filas FALSO_POSITIVO con
  clasificación NULO tienen VRP > 0 y no son alertas. Un encargo a Codex debe decirlo (el ciego V contó 10 en vez de 3).
- **Proyecto:** con HTTP/1.1 los JSON de historia (16 a 18 MB) esperan en la cola del navegador: un plazo de lectura
  debe cubrir sólo hasta la respuesta, y ser más largo en la historia completa (verificador de #1171).

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** #1166 sigue abierto hasta que Nicolás decida (§b.1).
- **CONFIRMADO (código, sintético):** R8FU-101, R8FU-114, R8FU-106, R8FU-105 del ciego U; ocurrencia real de R8FU-101 en
  noviembre: 0 (insumo). Falta su confrontación y verificador.
- **CONFIRMADO:** quedan sin plazo de lectura `frontend/agua.js` y `historia_34.js` (H4 del verificador de #1171).
- **CONFIRMADO:** ninguna prueba fija los números del detector de día ni la fórmula del reflejo (R8FV-113; 6 mutantes
  diurnos viven).
- **SOSPECHA:** el MODIS de MIROVA no aplica el corte de reflejo de 12° (R8FV-V202: 6 pasadas FALSO_POSITIVO lejos del
  cráter con reflejo de 2,7 a 6,8°); hoy no cuesta alertas.
- **SOSPECHA:** el VRP diurno de la vía puede diferir mucho del de MIROVA (R8FV-115: 5,88 veces en una coincidencia).
- **CONFIRMADO:** el cron `schedule` de GitHub sigue poco fiable (NRT del 1-dic: última 12:10 UTC; ninguna programada en
  ~11 h al cerrar).

## e. Ya cerrado, no rehacer

- #1166: **no hay diferencia de insumo que explique** las pérdidas diurnas de Chillán. Grilla corrida media celda N o E
  y geolocalización de 5 km recuperan 2 de 3, pero apagan 3 a 5 de las 12 coincidencias y bajan la concordancia con
  MIROVA de 20 a entre 12 y 17 de 26. La banda 21 primaria es peor (13 de 26). El K1 y la regla «o» ya estaban
  descartados en S206.
- R7C-101 arreglado (#1169) y R7C-105/V203 arreglados (#1171); no rehacer.
- Frente V de la ronda 8: el código de día de la vía es el del `.m`; las gravedades 5 del ciego bajaron a 2 o menos.
- Subir el umbral de cierre **no** ahorra tokens (simulación en `D:\vrp-trabajo\temporales\s208\tokens\`).

## f. Prompt para S209

```
Retomas VRP Chile como sesión dueña del loop (S209). Español de Chile, sin guiones largos, rutas absolutas.
Si te abrió otra sesión, mcp__ccd_session_mgmt__detach_session("self"). S208 cerró y no trabaja más.
Nicolás autorizó seguir sin preguntar cada paso, hasta 900 mil tokens por sesión (cierre preferido a los 550 mil).

1. Verifica antes de creer: git fetch --prune; ficha de main (esperado v1.138 o más); gh pr list; gh issue list;
   df de C: y D:; hora del servidor (gh api -i ... | grep Date). Lee tasks/BLOQUE_ARRANQUE_S209.md (rama loop/activo)
   y la entrada S208 de tasks/LOOP_OBJETIVOS.md §6; nota viva D:\vrp-trabajo\temporales\s208\s208_nota_viva.md.
2. Trabajo, en orden:
   a. Ronda 8, frente U: ¿la cadena terminó? (D:\vrp-trabajo\temporales\s208_r8\corridas\cadena.log; si hay
      cadena.parada, ver por qué y relanzar el paso con esperar_r8.sh). Con fub listo: verificador Claude limpio del
      frente U (python D:\vrp-trabajo\temporales\s208_r8\hacer_verificador_r8.py U fu_r8 fu_r8_verificacion R8FU-V201
      <contrato U> <salida>; escribir el contrato como contrato_vv_r8.txt, diciendo la lectura A de MIROVA), luego
      cierre informado de la ronda 8 en Codex (plantilla D:\vrp-trabajo\temporales\s207\r7\cierre_r7.txt) con su
      verificador, y acta en PR borrador. Arreglos de store.py sólo con A45 (tag defensivo y sí de Nicolás).
   b. #1166: según lo que decida Nicolás (§b.1). Si dice que sí, juzgada en el PR #1168 y uno.sh.
   c. Acta r7 #1170: mergear (uno.sh) sólo con su aprobación.
   d. Tokens (§b.3): aplicar sólo lo que Nicolás apruebe.
   e. Verificar #1161 en el barrido de huecos del domingo 6-dic 20:43 UTC.
   f. Lleva a Nicolás las decisiones del bloque S209 §b.
3. Reglas duras: A45; merges con D:\vrp-trabajo\temporales\s195\merge\uno.sh en serie (fila_<N>.txt antes; versión
   siguiente a la de main; fecha UTC del merge); nada de git stash; git add por archivo; nunca experiments/_s176_codex/;
   temporales y worktrees en D: (dispersos cuando se pueda); números sólo de scripts; verificador limpio en todo PR
   propio que toque el pipeline, un evaluador o el tablero; no correr la suite completa con otros agentes corriendo
   suites; las 2 rojas de test_guard_libro_de_pruebas_s146 en worktrees de D: son del entorno; grep -c en cadenas con
   || true; no agregar líneas a frontend/index.html sin remapear citas (G8); nunca git checkout <ref> -- sin rutas.
4. Si la sesión no alcanza: deja escrito en la nota viva qué quedó a medias y cierra con /cierre al umbral de contexto
   con el prompt de S210.
```
