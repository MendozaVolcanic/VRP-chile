# Bloque de arranque S211 (escrito por S210, 2026-12-03 ~12:40 UTC)

> El bloque anterior (S210, escrito por S209) queda como histórico en `tasks/BLOQUE_ARRANQUE_S210.md`. Detalle de S210
> en la bitácora `tasks/LOOP_OBJETIVOS.md` §6 (entrada S210, arriba) y en la nota viva
> `D:\vrp-trabajo\temporales\s210\s210_nota_viva.md`. S210 cerró por contexto (576 mil tokens) tras siete PR y la
> ronda 10 de Codex. **Estado fijado con trabajo en curso:** la cadena de merges #1183 (v1.151), #1185 (v1.152) y
> #1184 (v1.153) corría al escribir esto; ver la actualización al pie de §a y verificar con `gh pr view`.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.150** al escribir (v1.153 si la cadena terminó) | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| #1179 R9FW-102 (CMR congelado + Standard a medias no bloquea LANCE) | **mergeado** v1.148 | `pipeline/fetch.py::_completar_con_lance`; bolsa propia `estandar` en `pipeline/lance_respaldo.py` (verificador: la antigua dejaba sin respaldo los días 2 y 3); 590 verdes en 41 archivos; 6/6 mutaciones |
| #1180 R9FW-103 (día cerrado no tapa una pasada no medida) | **mergeado** v1.147 | `scripts/cobertura_publicada.py`; pasada sin minuto no se publica en día cerrado (falsa alarma real, Terra 25-nov); 7/7 mutaciones |
| #1181 acta ronda 10 de Codex | **mergeado** v1.150, aprobada por Nicolás | `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA10_2026-12-03.md` |
| #1182 R10FX-110 (ventana de 48 h de la sombra) | **mergeado** v1.149 | `tests/test_r10fx110_ventana_frescura_s210.py`; 5/5 mutaciones |
| #1183 regla del 401 | **en uno.sh** (v1.151, empujado 61503bdcb 12:22 UTC) | `pipeline/fetch.py`: 401 de descarga tolerado sólo si el MISMO servidor ya entregó en la corrida (`_HOSTS_DESCARGA_BUENA`); 606 verdes; verificador APROBAR CON CAMBIOS hechos |
| #1185 R8FU-103 conservadora (store.py, A45) | **en cadena** tras #1183 (v1.152) | `pipeline/store.py`: Standard que da vuelta la alerta del NRT medido queda en `standard_alternativo`; tag `pre-s210-store-r8fu103`; verificador APROBAR; 2 de 1.391 transiciones cambian |
| #1184 R8FU-106 (juzgadas con VRP y protección) | **en cadena** tras #1185 (v1.153) | `scripts/vigilancia_sombra.py::juzgada`, guardia, `auto_audit_weekly.PERDIDAS_ACEPTADAS_VRP`; 691 verdes; 12/12 mutaciones |
| Ronda 10 de Codex (frente X, vigilancias que callan) | **terminada**: ciego, confrontación, verificador y acta | `D:\codex-vrp\_salida\ronda10\`; registro 625 filas; 0 g3+, ninguna alerta callada |
| 401 transitorio de LANCE (NRT 08:10 UTC, Chaitén) | **diagnosticado** y arreglado en #1183 | logs `D:\vrp-trabajo\temporales\s210\nrt_0810_chaiten.log` y `_0710_` |
| cron-job.org de tarde | **pasos escritos**, espera que Nicolás edite su trabajo | `D:\vrp-trabajo\temporales\s210\CRON_JOB_ORG_TARDE.md` (`10 0-12,22,23 * * *` UTC) |
| Copia de Codex | base `c63288102` (v1.148) | `D:\codex-vrp\BASE.txt` |
| Worktrees | canónico + `D:\vrp-trabajo\wt\s210-regla401`, `s210-r8fu103`, `s210-juzgadas` (quitar tras su merge, `git cherry` en 0) + `D:\vrp-trabajo\worktrees\s195m-118x` (los quita uno.sh) | `git worktree list` |
| Disco | C: 17 GB, D: 13 GB | `df -h` |
| Sin commitear en `loop/activo` | sólo lo ajeno de siempre (`experiments/_s140/`, `_s160_espacial/...`, `_s176_codex/`, nunca tocar) | `git status --porcelain` |

**Actualización al pie (estado de la cadena al commitear este bloque):** ver la línea `CADENA:` al final de este archivo.

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Cargar los tres disparos de tarde en cron-job.org | hacerlo / no | Hacerlo: editar el trabajo existente a `10 0-12,22,23 * * *` UTC (pasos en `D:\vrp-trabajo\temporales\s210\CRON_JOB_ORG_TARDE.md`); después pedir la verificación de la corrida de las 22:10. |
| 2 | Los 2 casos ya publicados de R8FU-103 (Láscar 2026-11-08 08:00 0,246 MW; Chillán 2026-11-28 21:10 16,45 MW de día), hoy Standard con alerta donde MIROVA dice RUTINA | dejarlos / marcarlos | Dejarlos y declararlos (no hay NRT guardado para volver atrás; #1185 rige hacia adelante). |
| 3 | 87 volcanes del Ranking 2023 | por etapas / todavía no | Por etapas, ~10 primero (sin cambio desde S207). |
| 4 | Licencia #1167 | | espera titularidad institucional y el PDF de Springer (sin cambio). |
| 5 | VRP por píxel en el record (para el KMZ) | sí / no | No por ahora (A45; el KMZ ya da el VRP de la pasada). |

**Ya decidido en S210 (no volver a preguntar):** acta r10 aprobada; cambiar la regla del 401; R8FU-103
conservadora (A45 incluido); cron-job.org con los pasos escritos por Claude; seguir hasta 700 mil tokens y mergear al aprobar
los verificadores.

**Preguntas de Nicolás en S210 sin respuesta explícita:** ninguna. (La consulta de por qué la sesión no siguió estando en loop
se respondió: la sesión se detuvo ~4 h por lanzar uno.sh con nohup; ver §c.)

## c. Lo aprendido (memoria: `feedback_s210_lecciones.md`)

- **REGLA GENERAL:** en el loop nunca cerrar el turno esperando un proceso lanzado con `nohup` o `&`: no despierta a la
  sesión. Toda espera (uno.sh, cadenas de Codex, suites) como Bash con `run_in_background` o Monitor. S210 perdió
  ~4 h (06:15 a 10:15 UTC) así.
- **Proyecto:** el verificador de un cambio del respaldo LANCE debe medir el costo en tiempo de las bolsas, no sólo la
  corrección (R9FW-102 dejaba sin respaldo los días 2 y 3).
- **Proyecto:** toda regla nueva de publicación debe decidir qué hace con pasadas sin minuto (la incidencia agregada
  `sin_geolocalizacion` no se borra con un record).
- **Proyecto:** una tolerancia de credencial debe ser por servidor, no por corrida (un LAADS sano no prueba que LANCE
  acepte el token).
- **Proyecto:** al guardar un VRP «juzgado» de una pasada sólo OCR, usar el de la decisión o la tabla, no el piso
  truncado del OCR (la tabla lo supera en 66 de 66 pasadas MODIS).
- **Proyecto:** la confrontación de Codex reescribe `hallazgos.csv` con sólo lo nuevo; el ciego queda en
  `hallazgos_pase_ciego.csv` (unir con `D:\vrp-trabajo\temporales\s210_r10\unir_hallazgos.py` antes del verificador).
- **Proyecto:** la memoria comprometida del computador está en ~85 % por los navegadores; la cadena de Codex corre con
  techo 88 % (`cadena_r10.sh`), la guardia la corta igual al 90 %.

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** R9FW-102 deja un resto declarado: tras el deshielo de CMR los huecos no vuelven al catálogo; para los
  días 2 a 7 con Standard a medias y CMR sano, LANCE no se consulta ni queda falla (nota en el acta r7).
- **CONFIRMADO:** R9FW-109 / R10FX-102: un día que la sombra salta sale de su ventana a los 8 días y nadie lo reintenta;
  en los datos del 3-nov al 2-dic no falta ningún día por volcán y familia (verificador r10).
- **CONFIRMADO:** R10FX-108: una referencia parcial por volcán pasa las guardas de frescura (acta r10, decisión 2:
  frescura por volcán y sensor, sin implementar).
- **CONFIRMADO:** R10FX-106 y 107: sobrepublicación compartida con K sin alarma (regla declarada) y guardia verde sin
  pares posteriores al encendido (latente).
- **CONFIRMADO:** #1183, costo declarado: un token que vence a mitad de corrida deja esa corrida verde con fallas; la
  siguiente sale roja. Un archivo ya en disco cuenta como descarga buena (no pasa en el NRT; sí en `reproc_brazos.py`).
- **SOSPECHA:** el rótulo «· NRT» de las miniaturas queda fijo en las pasadas que #1185 mantiene en NRT (sólo display).
- **SOSPECHA:** quedan sin plazo de lectura `frontend/agua.js` y `historia_34.js` (H4 de #1171, de S209).
- Pendiente de fecha: **verificar #1161 en el barrido de huecos del domingo 6-dic 20:43 UTC** (no alcanzó en S210).

## e. Ya cerrado, no rehacer

- R9FW-102, R9FW-103, R9FW-113 (nota en acta r7), R10FX-110: mergeados (ver §a). No reabrir.
- 401 de las 08:10: NO fue #1179 (cero líneas `LANCE_RESPALDO` en esa corrida; el archivo vino del complemento NRT de
  CMR). 1 de 100 corridas NRT del 26-nov al 3-dic.
- Ronda 10: ninguna vigilancia calló una alerta de MIROVA ni un día de la sombra; las 5 juzgadas y 5 aceptadas reales
  tienen hoy el VRP de su decisión; los 17 volcán-día de Aqua faltantes de la sombra (18 a 22 °S) son hueco de órbita
  (cenit 60 a 65°), los 33 de Terra son su cese.
- R8FU-103: en noviembre sólo 2 volteos de 1.391, los dos «aparece» y con MIROVA RUTINA (verificador vr103 con el
  `append_record` real). Ningún Standard retiró una alerta NRT.
- La guardia abrió el issue de Chillán 2026-12-01 02:05 (#1173, 17:51 UTC del 2-dic): no calló.

## f. Prompt para S211

```
Retomas VRP Chile como sesión dueña del loop (S211). Español de Chile, sin guiones largos, rutas absolutas.
Si te abrió otra sesión, mcp__ccd_session_mgmt__detach_session("self"). S210 cerró y no trabaja más.
Nicolás autorizó seguir sin preguntar cada paso (cierre preferido a los 550 mil tokens).

1. Verifica antes de creer: git fetch --prune; ficha de main (esperado v1.153 si la cadena de S210 terminó; si no,
   mira D:\vrp-trabajo\temporales\s195\merge\uno_1183.log, uno_1185.log y uno_1184.log y relanza lo que falte en
   serie, como tarea de la sesión); gh pr list; gh issue list; df de C: y D:; hora del servidor. Quita los worktrees
   D:\vrp-trabajo\wt\s210-regla401, s210-r8fu103 y s210-juzgadas tras comprobar status limpio y que su rama es
   ancestro de origin/main. Lee tasks/BLOQUE_ARRANQUE_S211.md (rama loop/activo) y la entrada S210 de
   tasks/LOOP_OBJETIVOS.md §6; nota viva D:\vrp-trabajo\temporales\s210\s210_nota_viva.md.
2. Trabajo, en orden:
   a. Mira el primer NRT después de cada merge (#1183, #1185, #1184): verde, sin «STORE upgrade NRT->standard
      REHUSADO» inesperados, vigilancias de la guardia con el mismo veredicto.
   b. Verificar #1161 en el barrido de huecos del domingo 6-dic 20:43 UTC (si ya pasó).
   c. Acta r10, decisión 2 (R10FX-108): frescura de la referencia por volcán y sensor en las vigilancias, con prueba
      que falle antes y verificador limpio con mutaciones.
   d. Si Nicolás cargó el cron-job.org de tarde: verificar la corrida workflow_dispatch de las 22:10 UTC.
   e. Con cupo de Codex (python D:\vrp-trabajo\temporales\s210_r10\cupo.py), ronda 11 sobre lo de más riesgo que no se
      haya auditado. Maquinaria: D:\vrp-trabajo\temporales\s210_r10\ (copiar a s211_r11; perfiles ~/.codex/vrp_r10*;
      refrescar_copia.py en D:\vrp-trabajo\temporales\s190_codex_r2\ con 3 argumentos; BASE.txt a mano; la
      confrontación reescribe hallazgos.csv: unir con unir_hallazgos.py).
   f. Lleva a Nicolás las decisiones del bloque S211 §b.
3. Reglas duras: A45; merges con D:\vrp-trabajo\temporales\s195\merge\uno.sh en serie y SIEMPRE como tarea de la
   sesión (run_in_background), nunca con nohup; nada de git stash; git add por archivo; nunca experiments/_s176_codex/;
   temporales y worktrees en D: (MSYS_NO_PATHCONV=1 delante de git show ref:ruta); números sólo de scripts;
   verificador limpio con mutaciones en todo PR propio que toque el pipeline, un evaluador o el tablero; no correr la
   suite completa con otros agentes corriendo suites; scripts con Write, no con heredoc de python; nunca cerrar el turno
   con trabajo pendiente sin una tarea viva que despierte a la sesión.
4. Si la sesión no alcanza: deja en la nota viva qué quedó a medias y cierra con /cierre al umbral con el prompt de S212.
```

CADENA (12:33 UTC, al commitear): #1183 empujado 61503bdcb esperando CI; #1185 y #1184 en espera detrás. Estado fijado con trabajo en curso.
CADENA (13:32 UTC, final): #1183 MERGED 12:40 (v1.151), #1185 MERGED 13:06 (v1.152), #1184 MERGED 13:31 (v1.153). main en v1.153. Falta quitar los worktrees D:\vrp-trabajo\wt\s210-regla401, s210-r8fu103 y s210-juzgadas (tarea de S211).
