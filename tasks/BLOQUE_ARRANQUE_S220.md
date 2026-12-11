# Bloque de arranque S220 (escrito por S219, 2026-12-11 ~13:30 UTC)

> El bloque anterior (S219, escrito por S218) queda como histórico en `tasks/BLOQUE_ARRANQUE_S219.md`. Detalle hora por
> hora de S219 en la nota viva `D:\vrp-trabajo\temporales\s219\s219_nota_viva.md` (horas de `date -u` desde la línea de
> corrección; la sesión se reinició entre ~05:35 y 11:15 UTC y murieron sus tareas de fondo). Bitácora:
> `tasks/LOOP_OBJETIVOS.md` §6, entrada S219. S219 cerró por contexto (~640 mil tokens).
> **Estado fijado CON TRABAJO EN CURSO**: la tarea de fondo de S219 que mergea #1298 (espera su CI verde) y la cadena que
> después mergea #1299 con `uno.sh` (v1.256) pueden aterrizar DESPUÉS de este commit; y un verificador limpio Sonnet de
> #1300 escribe en `D:\vrp-trabajo\temporales\s219\verif_1300\VEREDICTO.md`. Comprobar todo contra el remoto.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.254** al cerrar (12 PR mergeados en S219: #1287, #1285, #1289, #1288, #1290, #1291, #1292, #1293, #1294, #1295, #1296, #1297) | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| Acta r15 de Codex | aprobada por Nicolás el 2026-12-11 y mergeada (#1285, v1.244); sus 5 arreglos mergeados, cada uno con prueba roja y verificador limpio: #1292 (aviso «mínimo»), #1288 (rótulo SWIR con saturadas), #1291 (máscara de bit extra), #1289 (Sentinel-2 sin offset falla en voz alta), #1290 (regla NASA de I y M en comentario y D38) | verificadores en `D:\vrp-trabajo\temporales\s219\verif_12*` |
| Decisiones del bloque S219 aplicadas | 4: los 44 records MODIS de noviembre pasan a Standard (#1296, v1.253; 3 valores de Chillán cambian, 0 alertas; tag `s219-reproc-std-codigo`) y rótulo «provisorio (NRT)» (#1298, en merge). 5: guardia K con MxD03 y tope del archivo (#1297, v1.254; tag defensivo `pre-s219-guardia-k`). 6: A/B del día en 12 de los 42 (#1299, recomienda NO encender). 11: vigilancias saltan con aviso una juzgada mal escrita (#1294, v1.251). 2 y 3: producción no cambia (techo; sin filtro SAA) | PR y `D:\vrp-trabajo\temporales\s219\` |
| #1287 | MERGED v1.243: año de Copernicus en la capa SWIR sale de las escenas MSI | |
| **#1298 ABIERTO** | «provisorio (NRT)»; arreglo del CI rojo (ReferenceError del popup) empujado (e73b953bb); fila v1.255 ya en la rama; se mergea con `mergear_verdes.sh 1298` | `D:\vrp-trabajo\temporales\s219\merge_1298b.log` |
| **#1299 ABIERTO** | A/B día 42: 17 alertas diurnas nuevas, 0 confirmadas, 2 falsas, 15 sin imagen; control Chillán 51 de 51 | `D:\vrp-trabajo\temporales\s219\ab_dia42\INFORME.md`; cadena `D:\vrp-trabajo\temporales\s219\cadena_1299.sh` |
| **#1300 ABIERTO** | segunda pasada sin citas ni paráfrasis (docs, ficha, frontend, tests, código, workflows, experiments, tasks de main); toca comentarios de `pipeline/store.py` y `mirova_equivalent.yaml` (sólo comentarios); verificador Sonnet en curso | `D:\vrp-trabajo\temporales\s219\parafrasis\`; `verif_1300\` |
| Citas fuera del repo | 24 comentarios e issues editados; descripciones de #1293, #1295, #1204 corregidas; originales en `D:\vrp-trabajo\temporales\s219\citas_comentarios\` (privado, nunca a git). Notas de `tasks/` de `loop/activo` limpias (96406515e y 1bb0e5700) | |
| Auditoría S219 | plan `D:\vrp-trabajo\temporales\s219\auditoria\PLAN_AUDITORIA_S219.md`; F1, F2, F3 en Fable 5.2 con preámbulo entero; verificador Opus limpio sobre los 7 de gravedad 3: 4 confirmados, 3 en parte, 0 refutados | `auditoria\f1\`, `f2\`, `f3\`, `verif\INFORME_VERIF_F2_F3.md` |
| Capa SWIR del 11-dic | el cron de GitHub no disparó; despachada a mano 11:18 UTC; rótulo de nube con la regla de #1277 confirmado en 19 escenas (F4-404 cerrado) | run 48771638769 |
| Worktrees | 13 en D: (los de PR abiertos y los de agentes terminados); quitar los de PR mergeados tras verificar `git status` limpio | `git worktree list` |
| Disco | C: 16 GB, D: 6,4 GB (13:23 UTC) | `df -h` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Workflows con hora sin disparo externo (cron de GitHub entrega ~22 % de los disparos; F2-201 a 205) | pasar a cron-job.org los críticos / dejar | **pasar primero `nrt-monitor.yml` y `nrt-healthcheck.yml` (F2-203, gravedad 3) y `swir-diario.yml`**; necesita la fecha de rotación del token de cron-job.org (pendiente desde S218) |
| 2 | Vigilante del disparador externo cuenta sólo 01 a 12 UTC (F2-204) | contar 24 h / dejar | **contar 24 h** (PR chico con prueba) |
| 3 | Saturadas de día: mostrar la cifra segura (valor del archivo) junto a la del techo y avisar en mosaico y diario (F3-301, F3-302); el 116,74 MW de Chillán se ve sólo como un ícono ☀ | mostrar ambas cifras y el máximo de día con número / dejar | **mostrar ambas** (sólo display; producción sigue con el techo) |
| 4 | Barrido de records NRT viejos (92 pegados en la sombra de noviembre; raíz de #1296) | barrido semanal sin tocar `store.py` / dejar | **barrido** |
| 5 | 20 archivos sellados por sha256 conservan citas (reglas MODD, V375E, batería V750-A) | re-sellar / dejar | **dejar** (son actas selladas; editar rompe el sello) |
| 6 | Revisiones viejas de PR y comentarios editados (menú «edited» de GitHub) | borrar las más visibles / todas / ninguna | **las más visibles** (sólo el dueño puede) |
| 7 | Titularidad del código (Ley 17.336 art. 8 inc. 2: programas de dependientes en funciones son del empleador salvo pacto escrito) | consultar a jurídica | **consultar**; borrador ofrecido |
| 8 | Heredadas de S218 sin respuesta: correo a Coppola (`D:\vrp-trabajo\temporales\s218\correo_coppola.md`), pagefile, cirro en el piso B | | enviar / reiniciar / sin recomendación nueva |
| 9 | #1299: aceptar no encender el día en los 42 | aceptar / repetir con OVDAS | **aceptar** (vara SWIR preregistrada; OVDAS SIN DATO) |

## c. Lo aprendido (memoria: `feedback_s219_lecciones.md`)

- **REGLA GENERAL:** el repo es público: nada de citas ni paráfrasis de pedidos, preguntas u opiniones del dueño en
  archivos, commits, PR ni issues; un pedido se anota como tarea («Encargo (S###)»), nunca como decisión. El hook global
  `sin_citas_nicolas.py` frena hasta el texto del comando: editar con regex sin escribir la cita.
- **REGLA GENERAL:** todo brief que cree un worktree dice SPARSE (sin `data/` ni `experiments/`): tres agentes con
  worktree completo llenaron D: en minutos (1,8 GB cada uno).
- **REGLA GENERAL:** un reinicio del proceso mata cadenas de merge y monitores sin aviso; al volver, mirar el estado de
  cada PR en el remoto antes de relanzar (un PR ya empujado con su fila de ficha se mergea con `mergear_verdes.sh`, no
  con `uno.sh`, que duplicaría la fila).
- **Proyecto:** el resumen que se pasa a `uno.sh` no lleva «ver el historial»: `ficha_al_mergear.py` lo agrega y queda
  duplicado en la cabecera (pasó en v1.243 a v1.255; cosmético).
- **Proyecto:** el cron de GitHub entrega ~22 % de los disparos programados (crónico, medido dos semanas); un workflow con
  hora sin disparo externo ni vigilante no avisa cuando no corre.
- **Proyecto:** una auditoría según la guía (eje nuevo, preámbulo entero, línea base roja, verificador de otro modelo)
  encontró en S219 lo que 13 verificadores por PR no vieron (cron, saturadas de día, pedidos convertidos en decisiones).

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** el 116,74 MW de Chillán (2026-12-03 19:42 UTC, pasada de día) está publicado y el mosaico lo dibuja
  como ícono ☀ arriba del minigráfico (eje hasta 120), sin número salvo al pasar el mouse y sin aviso de saturación.
- **CONFIRMADO:** 3 de las 20 pasadas saturadas cambian de nivel entre la cifra del archivo y la del techo (29-nov 0 a
  11,58; 3-dic 43,66 a 116,74; 9-dic 4,60 a 32,30 MW).
- **CONFIRMADO:** `nrt-monitor.yml` y `nrt-healthcheck.yml` dependen sólo del cron degradado y nadie vigila su ausencia.
- **SIN DATO:** si el cron 04:40 de `swir-diario.yml` está registrado (repetir
  `D:\vrp-trabajo\temporales\s219\auditoria\verif\v13_swir_recheck.sh` después del 2026-12-12 05:00 UTC).
- **SOSPECHA:** MODIS de Chillán sobre MIROVA (+45 % de mediana en 8 pasadas, con NRT y con Standard); revisar con la
  auto-audit semanal del lunes 14-dic.
- **SOSPECHA (de otra sesión, sólo lectura, para el congreso):** de 114 pasadas con alerta de MIROVA no publicadas, 68
  son de posición (calor visto, foco más radiante fuera de la cumbre), 46 sin píxel alertado (todas bajo 1 MW; 13 de 17
  de VIIRS 750 en Cordón Caulle y Tupungatito), las 20 de más de 1 MW son de posición y sólo del OCR. Informe:
  `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\congreso geologico 2026\3_MATERIAL\INFORME_VRP_SIN_PUBLICAR_S212.md`.

## e. Ya cerrado, no rehacer

- NRT contra Standard de los 44 MODIS de noviembre: indistinguibles frente a MIROVA (mediana 45,4 % y 42,5 %; diferencia
  entre versiones 0,5 % del valor de MIROVA); el NRT de esas fechas ya no existe en NASA (`D:\vrp-trabajo\temporales\s219\nrt_vs_std\INFORME.md`).
- Chillán MODIS 2026-12-06 21:20 (MIROVA 8,14 MW, nosotros 0): pérdida marginal ya aceptada en S216 (decisión 5).
- F4-404: el rótulo de nube de la capa SWIR usa la regla de #1277 (cirro cuenta como nube).
- La limpieza de citas ya mergeada (#1293, #1295, tasks) no perdió números, fechas, negaciones ni IDs (F1: 978 pares
  leídos; control 10 de 10).
- Día en los 42: sin vara MIROVA; A/B hecho (#1299).

## f. Prompt para S220

```
Retomas VRP Chile como sesión dueña del loop (S220) y ÚNICA coordinadora, de PRIMER NIVEL en el menú (si naciste
anidada, mcp__ccd_session_mgmt__detach_session("self")). Español de Chile, sin guiones largos, rutas absolutas, y
NUNCA citas ni paráfrasis de pedidos u opiniones de Nicolás en lo que va a git o GitHub (repo público; hook
sin_citas_nicolas.py). Nicolás autorizó seguir sin preguntar cada paso (cierre a los 550 mil tokens; tope 700 mil).
Pide request_keep_awake(session_idle) antes de procesos largos.

1. Verifica antes de creer: git fetch --prune; ficha de main (v1.254 al cerrar S219; v1.255 si entró #1298 y v1.256
   si entró #1299); gh pr list; gh issue list; git worktree list; df de C: y D:; hora del servidor. Lee
   tasks/BLOQUE_ARRANQUE_S220.md (rama loop/activo), la entrada S219 de tasks/LOOP_OBJETIVOS.md §6 y
   D:\vrp-trabajo\temporales\s219\s219_nota_viva.md (sus horas entre 03:25 y la corrección son estimadas).

2. Trabajo, en orden:
   a. Cola de PR: #1298 (si no entró: mergear_verdes.sh 1298, la fila v1.255 ya está en la rama), #1299 (uno.sh,
      versión siguiente, resumen SIN «ver el historial»), #1300 (leer D:\vrp-trabajo\temporales\s219\verif_1300\
      VEREDICTO.md; si no existe, relanzar verificador limpio Sonnet; hacer sus cambios; uno.sh). Tras cada merge,
      leer la fila nueva de la ficha (traz en texto). Quitar worktrees de PR mergeados (status limpio).
   b. Llevar a Nicolás las decisiones del §b (1 a 9) y aplicar lo que apruebe, cada cambio con prueba roja y
      verificador limpio en otro modelo: F2-203/F2-205 (disparo externo y vigilante), F2-204 (24 h), F3-301/F3-302
      (máximo de día con número y cifra segura junto al techo), barrido de NRT viejos.
   c. 2026-12-12 después de 05:00 UTC: repetir v13_swir_recheck.sh (¿llegó el cron de swir-diario?).
   d. Lunes 14-dic: auto-audit semanal (primera con día de VIIRS y con la historia saturada) y revisar la SOSPECHA
      MODIS Chillán +45 % sobre MIROVA; latencia de día con el NRT cada hora (repetir D:\vrp-trabajo\temporales\s216\latencia\).
   e. Leer el informe de las 114 pasadas sin publicar (§d) cuando exista y decidir si entra a una auditoría.

3. Reglas duras: A45 (tag y sí de Nicolás para process_*.py, store.py, mirova_equivalent.yaml); merges con uno.sh en
   serie como tarea de la sesión, nunca nohup ni &; git add por archivo; nunca experiments/_s176_codex/; worktrees
   SPARSE en D: (MSYS_NO_PATHCONV=1), uno por agente; parar si C: o D: bajan de 3 GB; números sólo de scripts;
   verificador limpio en otro modelo en todo PR que toque pipeline, evaluador, tablero o workflows; auditorías con
   GUIA_MAESTRA_AUDITORIAS.md y preámbulo entero; no borrar la maquinaria de Codex (s215\r12 a s218\r15), las ramas
   s217-reproc-dia-corrida, s218-reproc-sat-corrida, s219-reproc-std-corrida, s219-ab-dia42-corrida ni los tags
   s217-reproc-dia-codigo, s219-reproc-std-codigo, pre-s219-guardia-k; nota viva propia en D:\vrp-trabajo\temporales\s220\.

4. Si la sesión no alcanza: deja en la nota viva qué quedó a medias y cierra con /cierre al umbral, con el prompt de
   S221 (que también nazca como única coordinadora de primer nivel).
```
