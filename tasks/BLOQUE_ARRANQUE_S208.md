# Bloque de arranque S208 (escrito por S207, 2026-12-01 ~20:40 UTC)

> El bloque anterior (S207, escrito por S206) queda como histórico en `tasks/BLOQUE_ARRANQUE_S207.md`. Detalle de S207
> en la bitácora `tasks/LOOP_OBJETIVOS.md` §6 (entrada S207, arriba) y en la nota viva
> `D:\vrp-trabajo\temporales\s207\s207_nota_viva.md`. S207 cerró por contexto (550 mil tokens).
> **Estado fijado CON TRABAJO EN CURSO:** el cierre informado de la ronda 7 en Codex corre desde las 20:08 UTC del
> 2026-12-01 (`D:\vrp-trabajo\temporales\s206_r7\corridas\cierre_r7.*`, salida `D:\codex-vrp\_salida\ronda7\cierre\`).
> Lo lanzó la sesión S207 en segundo plano: si esa sesión se archivó, comprobar si `codex.exe` sigue vivo
> (`cierre_r7.fin` aparece al terminar). Hora del servidor al cerrar: 20:31 UTC.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.136** | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| #1160 R7FT-110 (tablero) | mergeado v1.134 (2026-11-30 19:10 UTC); Pages verificado en vivo | `tests/test_tablero_sombra_detenida_r7ft110_s207.py`; huecos reales de la sombra desde el 3-nov: 0 de más de 40 h (`D:\vrp-trabajo\temporales\s207\r7ft110\salida_huecos_sombra.txt`) |
| #1161 R7FS-101, R7VS-101, R7FS-102 (búsqueda) | mergeado v1.135 (2026-11-30 19:51 UTC); 14 NRT verdes después | `tests/test_ventana_plazo_r7fs_s207.py` (8), mutaciones 6/6 (`D:\vrp-trabajo\temporales\s207\r7fs\salida_mutaciones.txt`), verificador limpio Sonnet APROBAR CON CAMBIOS, su V1 (gravedad 3, NOAA-20) arreglado (`...\r7fs\verif\INFORME_VERIFICADOR.md`) |
| #1163 (issue #1162) | mergeado v1.136 (2026-12-01 20:07 UTC); dos pasadas MODIS de día de Chillán a `PERDIDAS_ACEPTADAS` del audit; audit local VERDE | verificador limpio APROBAR (`D:\vrp-trabajo\temporales\s207\v1163\INFORME.md`) |
| #1106, #1162, #1164, #1165 | **cerrados** con enlaces (1106: recall MODIS 97,6 %; 1164 y 1165: atraso del cron de GitHub, sombras verdes 03:44 y 05:35 UTC del 1-dic) | comentarios de cierre |
| **#1166** | **abierto**: Chillán MODIS día 30-nov 20:50, 8,17 MW (tabla); la vía al 77 % del umbral; 3 de 3 pérdidas diurnas de MODIS desde el 31-oct son de Chillán; **espera a Nicolás** | comentario en el issue; `D:\vrp-trabajo\temporales\s207\i1166\` |
| **PR #1167 licencia** | **borrador sin mergear**: Apache 2.0 código, CC BY 4.0 datos, NOTICE (aviso MIT de Coppola), CITATION.cff; espera titularidad y PDF de Springer | rama `s207-licencia`, worktree `D:\vrp-trabajo\wt\s207-licencia` |
| Ronda 7 de Codex | registro consolidado (535 filas, 28 de la ronda 7: g3 1, g2 10); **cierre informado corriendo**; falta verificador del cierre y acta | `D:\codex-vrp\_salida\ronda7\hallazgos_verificados.csv`; encargo `D:\vrp-trabajo\temporales\s207\r7\cierre_r7.txt`; copia refrescada a `1d4cb57a4` |
| Informe g y h | en `loop/activo` (`3dfddfd95`) | `docs/INFORME_DATOS_Y_87_VOLCANES_S207.md` |
| Preguntas del Congreso | entregado a la sesión Congreso | `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\congreso geologico 2026\3_MATERIAL\PREGUNTAS_PROBABLES_S207.md` |
| Disco | C: 16 GB, D: 9,2 GB (bajando) | `df -h` |
| Sin commitear en `loop/activo` | sólo lo ajeno de siempre (`experiments/_s140/`, `_s160_espacial/...`, `_s176_codex/`, nunca tocar) | `git status --porcelain` |
| Worktrees | canónico y `D:\vrp-trabajo\wt\s207-licencia` (PR #1167 abierto) | `git worktree list` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | #1166, tercera pérdida MODIS diurna de Chillán (al 77 %) | (a) anotarla como juzgada; (b) investigar con el L1B de las tres pasadas | **(b)**: tres en 18 días, todas en Chillán y en la misma zona, no parece borde; SOSPECHA geolocalización o remuestreo (D17). Si no se decide antes del lunes 7-dic, el audit semanal la marca. |
| 2 | 87 volcanes del Ranking 2023 | sumar por etapas / todavía no | Por etapas, primero unos 10 de categorías 2 y 3 con cráter definido; antes mover la sombra a cron-job.org (informe g/h) |
| 3 | Tres disparos de tarde en cron-job.org (22:10, 23:10, 00:10 UTC) para MODIS Aqua de día | sí / no | Sí: lleva las pasadas de día de mediana 4,0 h a ~2,5 h. Es en su cuenta. |
| 4 | Peso del repositorio (13,7 GB en GitHub, +264 MB por semana) | sacar `data/` a otro repo o rama sin historia / dejar | Decidir aparte; es independiente de los 87 |
| 5 | PR #1167 licencia | titular SERNAGEOMIN o Nicolás; sacar el PDF de Steffke y Harris 2011 (Springer) | Consultar titularidad con jefatura o jurídica; sacar el PDF |
| 6 | Heredadas | #813, segundo intento del laboratorio, revisión en imagen de los 32 sin MIROVA, D-H, MEJ-4, MEJ-8, MEJ-6, D-D, D-C, PAT en `settings.json` | ver bloque S207 §b |

**Ya decidido en S207 (no volver a preguntar):** #1163 «Sí, mergéalo» (2026-12-01).

**Preguntas de Nicolás en S207 sin respuesta explícita:** ninguna. Las dos preguntas de S207 a Nicolás (87 volcanes por
etapas; #1166) no tienen respuesta.

## c. Lo aprendido

- **REGLA GENERAL:** antes de culpar al disparador de una demora, cruzar cada pasada atrasada con las corridas que
  hubo entre «la fuente ya la tenía» y «la guardamos»: en S207, 29 de 30 atrasos tenían corridas verdes en el tramo
  (la causa era el catálogo de NASA, no el cron).
- **REGLA GENERAL:** un worktree en D: con temporales en C: hace fallar `os.path.relpath` (2 pruebas de
  `test_guard_libro_de_pruebas_s146.py`): es del entorno, no del cambio; comprobar con el archivo de main en otro
  worktree antes de llamarlo regresión.
- **REGLA GENERAL:** un `epoch` de reinicio se convierte con `datetime.fromtimestamp(e, timezone.utc)` antes de citarlo:
  el bloque S207 dio la semana de Codex como «17:43 del 30-nov» y era 04:23 del 1-dic.
- **Proyecto:** una decisión de Nicolás sobre una pasada (juzgada en la guardia) no llega sola al audit semanal, que
  tiene su propio registro (`PERDIDAS_ACEPTADAS`); al anotar una juzgada, revisar los dos.
- **Proyecto:** una corrida NRT sin pasadas nuevas no reescribe el JSON del volcán; el crecimiento del repo es por
  datos nuevos, no por corridas.
- **Proyecto:** el aviso de atraso de la sombra (40 h) queda a 1 a 4 h de la llegada normal; si GitHub atrasa la
  sombra pasada la medianoche, se enciende (atraso real).

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** #1166 (arriba). 695 pasadas MODIS de día con tabla desde el 31-oct, MIROVA 15 alertas, la vía 12; las
  3 pérdidas en Chillán (márgenes 0,97, 0,91 y 0,77); bajar el umbral al 77 % metería ~6 falsas, la regla «o» 32.
- **SOSPECHA:** la diferencia diurna de Chillán es de geolocalización o remuestreo (D17); no medida.
- **CONFIRMADO:** quedan de la ronda 7, gravedad 2, sin arreglar: R7FS-103, 104, 109 (costo o límite declarado),
  R7FT-102, 105, 106 y R7VT-101; el cierre de Codex dirá su estado.
- **CONFIRMADO:** el cron `schedule` de GitHub es poco fiable (NRT 58 corridas en 19 días; sombra de las 13:07 UTC
  arranca entre 20 y 23 UTC, una vez pasada la medianoche).
- **SOSPECHA:** el p90 de demora igual al de MIROVA desde el 28-nov se mide en 3 días (55 pasadas): volver a medir.
- **CONFIRMADO (cosmético):** en Guallatiri a 2 años se superponen «sin Suomi NPP» y la marca del cese de Terra.

## e. Ya cerrado, no rehacer

- La cola de demora contra MIROVA **no** era el cron: 28 de 30 atrasos son del 24, 26 y 27-nov (CMR); desde el 28-nov
  el p90 es igual al de MIROVA (`D:\vrp-trabajo\temporales\s207\latencia\salida_por_fecha.txt`).
- «LANCE primero» **no se recomienda** ahora (gana poco; el respaldo LANCE cubre los incidentes).
- El 87 es el **Ranking de riesgo específico 2023** de SERNAGEOMIN (`D:\vrp-trabajo\temporales\s207\v87\ranking2023.json`):
  42 vigilados, faltan 45.
- R7FT-110, R7FS-101, R7VS-101, R7FS-102 arreglados y en producción; V1 del verificador arreglado.
- #1106, #1162, #1164, #1165 cerrados.
- El código de MIROVA en OSF es MIT (Coppola 2026), compatible con Apache 2.0.

## f. Prompt para S208

```
Retomas VRP Chile como sesión dueña del loop (S208). Español de Chile, sin guiones largos, rutas absolutas.
Si te abrió otra sesión, mcp__ccd_session_mgmt__detach_session("self"). S207 cerró y no trabaja más.
Nicolás autorizó seguir sin preguntar cada paso, hasta 900 mil tokens por sesión (cierre preferido a los 550 mil).

1. Verifica antes de creer: git fetch --prune; ficha de main (esperado v1.136 o más); gh pr list; gh issue list;
   df de C: y D:; hora del servidor (gh api -i ... | grep Date). Lee tasks/BLOQUE_ARRANQUE_S208.md (rama loop/activo)
   y la entrada S207 de tasks/LOOP_OBJETIVOS.md §6; nota viva D:\vrp-trabajo\temporales\s207\s207_nota_viva.md.
2. Trabajo, en orden:
   a. Cierre de la ronda 7 en Codex: ¿existe D:\vrp-trabajo\temporales\s206_r7\corridas\cierre_r7.fin? Si no y no hay
      codex.exe vivo de esa corrida, relanzar con resume (lanzar_r7.sh cierre_r7 vrp_r7 <encargo> <session_id del
      jsonl>) o de nuevo (COMUN=D:\vrp-trabajo\temporales\s207\r7\_comun_cierre_r7.txt). Con la salida en
      D:\codex-vrp\_salida\ronda7\cierre\: verificador Claude limpio del cierre (plantilla
      D:\vrp-trabajo\temporales\s204_r6\verificador_cierre_r6.txt), acta docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA7_*.md
      en PR borrador hasta que Nicolás apruebe, resumen para Nicolás.
   b. #1166: según lo que decida Nicolás (recomendación: investigar con el L1B de las tres pasadas de Chillán de día).
      Si no decide antes del lunes 7-dic, avisar que el audit la marcará.
   c. PR #1167 (licencia): no mergear sin titularidad y decisión sobre el PDF de Springer.
   d. Verificar #1161 en el barrido de huecos del domingo 6-dic 20:43 UTC (sin búsqueda día por día de los días 11 a 30).
   e. Lleva a Nicolás las decisiones del bloque S208 §b.
3. Reglas duras: A45; merges con D:\vrp-trabajo\temporales\s195\merge\uno.sh en serie (fila_<N>.txt antes; versión
   siguiente a la de main; fecha UTC del merge); nada de git stash; git add por archivo; nunca experiments/_s176_codex/;
   temporales y worktrees en D: (D: tiene 9 GB: limpiar antes de A/B grandes); números sólo de scripts; verificador
   limpio en todo PR propio que toque el pipeline o un evaluador; no correr la suite completa con otros agentes
   corriendo suites; las 2 rojas de test_guard_libro_de_pruebas_s146 en worktrees de D: son del entorno; grep -c en
   cadenas con || true; no agregar líneas a frontend/index.html sin remapear citas (G8).
4. Si la sesión no alcanza: deja escrito en la nota viva qué quedó a medias y cierra con /cierre al umbral de contexto
   con el prompt de S209.
```
