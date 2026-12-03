# Bloque de arranque S210 (escrito por S209, 2026-12-02 ~21:40 UTC)

> El bloque anterior (S209, escrito por S208) queda como histórico en `tasks/BLOQUE_ARRANQUE_S209.md`. Detalle de S209
> en la bitácora `tasks/LOOP_OBJETIVOS.md` §6 (entrada S209, arriba) y en la nota viva
> `D:\vrp-trabajo\temporales\s209\s209_nota_viva.md`. S209 cerró por tres hitos grandes (Terra, KMZ, store.py) y dos
> rondas de Codex. Hora del servidor al cerrar: ~21:40 UTC.
> **Actualización tras el cierre (~22:00 UTC, pedido de Nicolás):** #1178 MERGEADO a las 21:49 UTC (ficha v1.145).
> Nicolás aprobó las actas de las rondas 8 y 9 («Sí, apruébalas»): quedaron marcadas como aprobadas en la rama
> `s209-acta-r8` (75c39ebef) y `uno.sh 1176` (v1.146) quedó esperando el CI. **Trabajo en curso:** si al retomar #1176
> no está MERGED, mirar `D:\vrp-trabajo\temporales\s195\merge\uno_1176.log` y relanzar con los mismos argumentos
> (`fila_1176.txt`); luego quitar los worktrees `D:\vrp-trabajo\wt\s209-acta-r8` y `s209-sol`. Con el acta r9 aprobada,
> **R9FW-102 está autorizado** (decisión 1): ya no es pregunta, es trabajo de S210 (§b.2 y prompt, punto c).

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.144** (v1.145 si #1178 entró) | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| #1173, alerta perdida de Terra | **cerrado y recuperado**: Chillán MODIS_TERRA 2026-12-01 02:05 publicada con 32,27 MW, 10 píxeles (MIROVA 29,42) | causa: cese de Terra a las 00:00 saltaba el 1-dic entero; #1174 (v1.142) lo mueve a 16:00 UTC; NRT run 46952780695 |
| KMZ de píxeles (pedido de Nicolás) | **terminado y en vivo**: botones «KMZ de esta pasada» y «KMZ del período» en el mapa de cada volcán | #1175 (v1.143); `frontend/kmz_pixeles.js`; 15 pruebas; Pages en vivo: pasada de 5 polígonos = record, período 210 carpetas / 2.018 polígonos, zip y CRC bien |
| Arreglo de `store.py` (R8FU-101 y 114) | **mergeado** con A45 (tag `pre-s209-store-r8fu101`, sí de Nicolás «Sí, aplícalo») | #1177 (v1.144); 24 pruebas, 7 de 7 mutaciones mueren; 497 verdes en las 36 rutas de `append_record` |
| Ronda 8 de Codex | cierre + verificador terminados; **acta en borrador** | PR #1176; `D:\codex-vrp\_salida\ronda8\cierre_verificacion\VEREDICTO.md`; ninguna g3 en pie |
| Ronda 9 de Codex (frente W: pasadas perdidas en silencio) | ciego, confrontación y verificador terminados; **acta en borrador** (mismo PR #1176) | `D:\codex-vrp\_salida\ronda9\fw_r9_verificacion\VEREDICTO.md`; ninguna alerta de MIROVA perdida hoy; R9FW-102 g3 |
| #1178 (R9FW-110) | uno.sh corriendo al cerrar | prueba que fija el umbral del sol del filtro de noche |
| Registro de Codex | 613 filas | `D:\codex-vrp\_salida\ronda9\hallazgos_verificados.csv` |
| Copia de Codex | base `60eefaca9` (v1.143) | `D:\codex-vrp\BASE.txt` |
| Worktrees | canónico + `D:\vrp-trabajo\wt\s209-acta-r8` (#1176) + `s209-sol` (#1178, quitar tras merge) + `D:\vrp-trabajo\worktrees\s195m-1178` (lo quita uno.sh) | `git worktree list` |
| Disco | C: 20 GB, D: 19 GB | `df -h` |
| Sin commitear en `loop/activo` | sólo lo ajeno de siempre (`experiments/_s140/`, `_s160_espacial/...`, `_s176_codex/`, nunca tocar) | `git status --porcelain` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Actas de las rondas 8 y 9 (#1176) | **APROBADAS por Nicolás el 2026-12-02**; uno.sh 1176 en curso al cerrar | Ronda 8: arreglo de store hecho (#1177), R8C-122 y su gemelo como costo aceptado, R8FU-103 aparte. Ronda 9: decisiones 1 a 6. Al aprobar, mergear con uno.sh. |
| 2 | R9FW-102 (g3): con el Standard a medias y CMR congelado, LANCE no se consulta y no queda falla | **AUTORIZADO con el acta r9** (ya no preguntar) | Aplicar: en `pipeline/fetch.py::_completar_con_lance`, no devolver antes de consultar LANCE si `lance_respaldo.catalogo_congelado()`. Revierte en parte H2 de S203 (por eso es suya). El 2-dic hubo 118 minutos de los días 25 a 27-nov sólo en NRT. Prueba que falle antes + verificador limpio. |
| 3 | R8FU-103: ¿el Standard reemplaza al NRT cuando MIROVA publicó desde el NRT? | mantener / conservadora | Opción conservadora: mantener lo publicado del NRT y guardar el Standard como versión alternativa. 2 de 1.391 casos en noviembre. |
| 4 | Tres disparos de tarde en cron-job.org (22:10, 23:10, 00:10 UTC) | sí / no | Sí (en su cuenta). El cron de GitHub sigue poco fiable. |
| 5 | 87 volcanes del Ranking 2023 | por etapas / todavía no | Por etapas, ~10 primero. |
| 6 | Licencia #1167 | | espera titularidad institucional y el PDF de Springer |
| 7 | VRP por píxel en el record (para el KMZ) | sí / no | No por ahora: toca el pipeline (A45) y el KMZ ya da el VRP de la pasada. |

**Ya decidido en S209 (no volver a preguntar):** mergear #1174 (Terra a las 16:00 UTC); aplicar el arreglo mínimo de
`store.py`; continuar con Codex; sesión no anidada.

**Preguntas de Nicolás en S209 sin respuesta explícita:** ninguna.

## c. Lo aprendido (memoria: `feedback_s209_lecciones.md`)

- **REGLA GENERAL:** un cese de plataforma con hora 00:00 salta el día entero (`cese_cumplido`). Antes de fijar o
  creer la hora de un cese, consultar CMR (API pública) y ponerlo después del último gránulo real.
- **Proyecto:** el NRT y la sombra de los 34 recorren hoy y 7 días atrás (`default_date_window`; `sombra-34.yml` con
  start vacío); el barrido de huecos cubre los días 9 a 30 sólo de los 11. Un verificador afirmó lo contrario dos
  veces: contrastar con el código.
- **Proyecto:** «0 checks» puede ser una caída de GitHub Actions (2-dic, 18:48 a ~19:15 UTC): mirar
  `githubstatus.com/api/v2/summary.json`.
- **REGLA GENERAL:** `sed` sobre JS con `\u2013` pierde las barras; usar Edit. `sed -i` sobre un archivo CRLF lo deja
  LF en el árbol (git lo normaliza, pero ojo con diffs).
- **Proyecto:** el panel del navegador no guarda descargas en disco; para revisar bytes de una descarga, capturarlos
  en la página (`KmzPixeles.bajar` envuelto) y mandarlos a un receptor local (`D:\vrp-trabajo\temporales\s209\kmz\receptor.py`);
  desde https (Pages) el navegador bloquea el POST a localhost: revisar dentro de la página.
- **Proyecto:** las mutaciones dirigidas de un verificador encuentran pruebas que no miran el archivo final (KMZ: 8 de
  10 sobrevivían; store: 3 de 7). Pedir siempre mutaciones en el encargo del verificador.

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** R9FW-102 (decisión b.2).
- **CONFIRMADO:** R9FW-103: un día cerrado por `--solo-sin-record` oculta fallas posteriores
  (`scripts/cobertura_publicada.py`); arreglo propuesto en el acta r9, sin implementar.
- **CONFIRMADO:** R9FW-109: un día que la sombra de los 34 salta sale de su ventana a los 8 días y el barrido semanal
  sólo cubre los 11.
- **CONFIRMADO:** R9FW-113: la decisión 2 del acta r7 dice que H2 deja falla y la corrida siguiente recupera; no es así.
  Corregir con nota fechada cuando se apruebe el acta r9.
- **CONFIRMADO:** quedan sin plazo de lectura `frontend/agua.js` y `historia_34.js` (H4 de #1171).
- **SOSPECHA:** la capa «Píxeles medidos» del mapa dibuja las celdas sin girar (hasta 17 m en MODIS); el KMZ sí las
  gira. Cosmético; no se cambió el mapa.
- **SOSPECHA:** el KMZ no se abrió en Google Earth (no está instalado); es KML 2.2 estándar y abre con zipfile y
  ElementTree.

## e. Ya cerrado, no rehacer

- #1173 / Terra: causa y arreglo (#1174); pasadas del 1-dic recuperadas en los 11 (Lastarria sólo tuvo la diurna de las
  13:05 según CMR). No hay Terra en CMR el 2-dic.
- KMZ (#1175): geometría contra pyproj a 3 cm (sin giro, 17 m); distancia desde el vent marcada (PCC a 7,6 km del
  centro); 8 de 8 mutaciones mueren. No rehacer.
- store.py (#1177): no cambia ninguna de las 1.391 transiciones de noviembre; R8C-122 con 0 casos.
- Ronda 9: las 28 pasadas nocturnas sin record no son alertas (19 RUTINA, 9 sin fila) y sí se buscaron (23 con record
  K, 8 con gránulo vecino, 20 en el borde del barrido, 171-01 / D36).
- El rojo de main tras #1172 fue `fatal: index-pack failed` en `bateria-v750a` (infraestructura), pytest verde.

## f. Prompt para S210

```
Retomas VRP Chile como sesión dueña del loop (S210). Español de Chile, sin guiones largos, rutas absolutas.
Si te abrió otra sesión, mcp__ccd_session_mgmt__detach_session("self"). S209 cerró y no trabaja más.
Nicolás autorizó seguir sin preguntar cada paso, hasta 900 mil tokens por sesión (cierre preferido a los 550 mil).

1. Verifica antes de creer: git fetch --prune; ficha de main (esperado v1.146 si #1176 entró, si no v1.145 y mira
   D:\vrp-trabajo\temporales\s195\merge\uno_1176.log); gh pr list; gh issue list; df de C: y D:; hora del servidor
   (gh api -i repos/MendozaVolcanic/VRP-chile | grep Date). Lee tasks/BLOQUE_ARRANQUE_S210.md (rama loop/activo) y la
   entrada S209 de tasks/LOOP_OBJETIVOS.md §6; nota viva D:\vrp-trabajo\temporales\s209\s209_nota_viva.md.
2. Trabajo, en orden:
   a. #1178 ya entró (v1.145). #1176 (actas aprobadas por Nicolás): si no entró, relanzar uno.sh 1176
      (fila_1176.txt, v1.146); luego quitar D:\vrp-trabajo\wt\s209-sol y D:\vrp-trabajo\wt\s209-acta-r8.
   b. Actas r8 y r9: aprobadas el 2026-12-02 (no volver a preguntar).
   c. R9FW-102 (§b.2, AUTORIZADO por el acta r9): una línea en pipeline/fetch.py::_completar_con_lance con prueba que
      falle antes y verificador limpio; junto, la nota fechada de R9FW-113 en el acta r7.
   d. R9FW-103 (scripts/cobertura_publicada.py): arreglo con prueba y verificador limpio (no es A45).
   e. Verificar #1161 en el barrido de huecos del domingo 6-dic 20:43 UTC.
   f. Con cupo de Codex libre (python D:\vrp-trabajo\temporales\s209_r9\cupo.py), ronda 10 sobre lo de más riesgo
      (candidatos: la sombra de los 32 y su ventana, R9FW-109; la guardia y sus juzgadas por versión, R8FU-106).
      Maquinaria: D:\vrp-trabajo\temporales\s209_r9\ (copiar a s210_r10, perfiles ~/.codex/vrp_r9*.config.toml).
   g. Lleva a Nicolás las decisiones del bloque S210 §b.
3. Reglas duras: A45; merges con D:\vrp-trabajo\temporales\s195\merge\uno.sh en serie (fila_<N>.txt antes; versión
   siguiente a la de main; fecha UTC del merge); nada de git stash; git add por archivo; nunca experiments/_s176_codex/;
   temporales y worktrees en D: (dispersos; MSYS_NO_PATHCONV=1 delante de git sparse-checkout y git show ref:ruta);
   números sólo de scripts; verificador limpio con mutaciones en todo PR propio que toque el pipeline, un evaluador o el
   tablero; no correr la suite completa con otros agentes corriendo suites; no agregar líneas a frontend/index.html sin
   scripts/remapear_citas.py (G8); nunca git checkout <ref> -- sin rutas; escribir scripts con Write, no heredoc;
   un nohup lanzado desde la sesión muere con ella: vigilar y relanzar.
4. Si la sesión no alcanza: deja en la nota viva qué quedó a medias y cierra con /cierre al umbral con el prompt de S211.
```
