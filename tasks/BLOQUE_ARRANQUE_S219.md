# Bloque de arranque S219 (escrito por S218, 2026-12-11 ~01:10 UTC)

> El bloque anterior (S218, escrito por S217) queda como histórico en `tasks/BLOQUE_ARRANQUE_S218.md`. Detalle hora por
> hora de S218 en la nota viva `D:\vrp-trabajo\temporales\s218\s218_nota_viva.md` (las horas «21:15» y «21:35» de esa
> nota eran estimadas; desde la línea de corrección se tomaron de `date -u`) y en la bitácora `tasks/LOOP_OBJETIVOS.md`
> §6 (entrada S218, arriba). S218 cerró por el umbral de contexto (550 mil tokens).
> **Estado fijado sin trabajo en curso**: todos los agentes terminaron; los `codex.exe` 17416 y 23344 no son de S218.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.242** (9 PR mergeados en S218, v1.235 a v1.242 más #1278 de S217) | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| #1278 | MERGED v1.235 (día VIIRS 26-nov a 2-dic de los 11 Tier A); Pages lo muestra | nota viva 20:28 |
| #1281 | MERGED v1.236: la columna «Traz. interna» de la ficha publicaba RUTAS locales desde v1.181 (55 filas); repuesta con el texto. `D:\vrp-trabajo\temporales\s190\ficha_al_mergear.py` ahora lee el archivo si recibe una ruta y aborta si el texto parece ruta | `traz_base.txt`, `traz_rama.txt` en `s218\` |
| #1280 | MERGED v1.237: prueba de avisos legales (AGPL, Esri, Copernicus, USGS, MIT de MIROVA); 7 de 7 mutaciones rojas | `tests/test_licencias_avisos_s218.py` |
| #1279 | MERGED v1.238 (saturación I04 V375 al techo, sólo `mirova_equivalent`); cambios H1 a H3 del verificador de S217 hechos por S218 (c6c6b421c) | `D:\vrp-trabajo\temporales\s217\verif_1279\VEREDICTO.md` |
| #1282 | MERGED v1.239: el techo NO es cota inferior (ficha, D38, comentarios) | F2-204 verificado |
| #1283 | MERGED v1.240: `docs/AUDIT_S218_LECTURA_INSUMOS.md` (auditoría de lectura, 5 frentes, 3 verificadores; 60 hallazgos, 14 verificados, 0 refutados) + fila en `docs/INDEX.md` | ver §d |
| #1284 | MERGED v1.241: 32 pasadas V375 saturadas de la historia reprocesadas (criba de 6.004 de 6.004 gránulos); 24 cambian, 0 alertas perdidas, 1 nueva; **Pages: Chillán 2026-12-03 19:42 = 116,736 MW (21 px)**, 2026-11-29 19:18 = 11,578 MW | `D:\vrp-trabajo\temporales\s218\reproc_sat\INFORME.md`; `verif_1284\VEREDICTO.md` |
| #1286 | MERGED v1.242: `tests/test_fetch_respaldo_lance_s203.py` no falla al cruzar la medianoche UTC | CI de #1284 run 48676868861 |
| **#1285 ABIERTO** | acta PROPUESTA de la ronda 15 de Codex + `ESTADO_HALLAZGOS_CODEX.md` al día (seis R14FAB cerrados). **Espera aprobación de Nicolás**; con el sí: `uno.sh 1285 s218-acta-r15 v1.243 ...` | rama `s218-acta-r15` (430cb2a89) |
| Ronda 15 de Codex | corrida (base 2cab264a0, frente AC: #1273 a #1282 + lectura de insumos); 17 hallazgos; verificador Sonnet: 10 confirmados, 6 en parte, 1 refutado (112), ninguno sobre gravedad 2 | `D:\vrp-trabajo\temporales\s218\r15\INFORME.md`; `D:\vrp-trabajo\temporales\s218\verif_r15\VEREDICTO.md`; salida `D:\codex-vrp\_salida\ronda15\fac_r15\`. Cupo final: ventana 63 %, semana 16 % (reinicio semanal 2026-12-17 15:32 UTC) |
| Día en los 42 preliminares | medido: **MIROVA no monitorea ninguno de los 42** (latest.php 177 volcanes, en Chile sólo los 11 Tier A; OSF 0 filas); paridad diurna imposible | `D:\vrp-trabajo\temporales\s218\dia_42\INFORME.md` (t1, t4b) |
| Worktree vivo | `D:\vrp-trabajo\worktrees\s218-insumos` (rama `s218-insumos-lectura`, workflow temporal de descarga). Insumos en `D:\vrp-trabajo\temporales\s218\insumos\` (3,9 GB; los lee la ronda 15) | `git worktree list` |
| Ramas a conservar | `s218-reproc-sat-corrida` (codigo_sha de los 32 records de #1284), `s217-reproc-dia-corrida` y tag `s217-reproc-dia-codigo` | `git ls-remote origin` |
| Disco | C: 14 GB, D: 8,5 GB (01:06 UTC) | `df -h` |
| Sin commitear en loop/activo | sólo lo ajeno de siempre (`experiments/_s140/`, `_s160_espacial/...`, `_s176_codex/`, nunca tocar) | `git status --porcelain` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Aprobar el acta de la ronda 15 (#1285): 5 arreglos con prueba (102 «mínimo» del aviso del cráter, 115 rótulo SWIR con saturadas, 104 mutantes de bit extra, 111 S2 sin offsets falla en voz alta, 117 + V15-701 comentario de la regla NASA), 103 cubierto por #1284, 107 va a la decisión 4, límites 101/108/109/110, cierres 105/106/113/114/116, 112 refutado | aprobar / revisar | **aprobar** |
| 2 | Qué cifra publicar en pasadas V375 saturadas (F2-204): techo (iguala MIROVA, 116,74) o estimación con M13 (27,6 a 53,5 MW por vista) | techo / M13 / ambas | **techo en producción (A115), M13 al experimental** |
| 3 | Destellos de la Anomalía del Atlántico Sur (F2-203, MIROVA los publica igual) | filtrar / no | **no filtrar en producción; medir filtro con M13 en experimental** |
| 4 | 44 records MODIS de noviembre quedaron NRT con el Standard disponible (F5-451; MIROVA lee NRT; NRT y Standard difieren 8 % en Chillán por 146 m de geolocalización) | pasar a Standard / dejar | **medir primero cuál calza con MIROVA** |
| 5 | Arreglar la guardia K (A45, `process_*.py`): F1-304 posición MODIS corrida 1,8 km, F1-306 tope 500 K | arreglar / documentar | **arreglar 304 y 306 con tag defensivo**; el resto documentar |
| 6 | Día de VIIRS y MODIS en los 42 preliminares: MIROVA no los monitorea | encender / A/B / dejar de noche | **A/B de una semana (26-nov a 2-dic, 12 de los 42 + Chillán control) juzgado contra SWIR u OVDAS**, fijando antes la vara y el umbral de alertas por semana |
| 7 | Titularidad del código (NOTICE «por confirmar») | SERNAGEOMIN / Nicolás | **preguntar a jurídica** |
| 8 | Permiso de Coppola para republicar tablas de MIROVA y Campus 2024 | enviar / no | **enviar** el borrador `D:\vrp-trabajo\temporales\s218\correo_coppola.md` |
| 9 | Token de cron-job.org: fecha de rotación | | avisar la fecha para la fila 31 del registro |
| 10 | Pagefile: reiniciar en un momento tranquilo | | **reiniciar** |
| 11 | Vigilancia con una entrada mal escrita en pérdidas aceptadas: hoy cae entera | saltar con aviso / dejar | **saltar con aviso** (gravedad 1) |
| 12 | Máscara de cirro en el piso B (R14FAB-105): #1277 midió que cambiaría 4 bloques y 1 marca | aplicar / no | sin recomendación nueva (ver acta r14) |

## c. Lo aprendido (memoria: `feedback_s218_lecciones.md`)

- **REGLA GENERAL:** una herramienta que escribe un documento público con un argumento «texto» puede estar recibiendo una
  ruta (la ficha publicó 55 rutas locales en 4 sesiones). Tras cada merge, leer la fila que quedó.
- **REGLA GENERAL:** un subagente de otra sesión corre dentro de ese proceso: no aparece en Win32_Process y la falta de
  su informe no prueba que murió. Antes de quitar un worktree ajeno, preguntar a la sesión dueña.
- **REGLA GENERAL:** una prueba que fija «hoy» al importarse falla cuando la suite cruza la medianoche UTC.
- **Proyecto:** `mergear_verdes.sh` sale con código 0 ante un error GraphQL sin mergear: comprobar `state == MERGED`.
- **Proyecto:** el eje «lectura contra documentación y segunda fuente, píxel a píxel» rindió: encontró en un día lo
  que 14 rondas que leían código no vieron. Línea base roja con el defecto real (Chillán 3-dic) y SDR de NOAA en NODD
  (público, sin token) como segunda fuente.
- **Proyecto:** la regla de NASA para I y M sí existe (nota 1 de la Tabla C.1, pág. 41: DN saturado a 4095 y
  calibrado); el techo 4,65933 lo pone NOAA en su SDR. El techo no es cota inferior: la cota es el valor del archivo.

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** saturación V375 escondida por la agregación a bordo cerca del nadir (F2-202): mecanismo documentado en
  el ATBD de fuego; V375 = 0,39 × V750 en 26 pasadas nocturnas de Chillán (MIROVA 0,38). No demostrado pasada por
  pasada (pide L1A). Gravedad 2.
- **CONFIRMADO:** la guardia K lee con sesgo (posición MODIS 1,77 km mediana por desfase de 2 píxeles; tope 500 K;
  radiancia reconstruida 3 a 10 %; cenit VIIRS sin escala en rama apagada). Ninguno cambió la vigilancia en 3 pasadas
  re-corridas; si F1-304 cambia la clase de 13 de 73 positivas es **SIN DATO**.
- **CONFIRMADO:** Landsat OLI sobre lava, banda 7 baja con la 6 en el tope y el piso A no lee el bit (F4-401, D-A11
  deliberado): La Palma 66 píxeles sin alerta; en Chile no visto (3 escenas revisadas, 5 **SIN DATO**).
- **CONFIRMADO:** «T máx» publicada = celda interpolada, no el píxel medido (F1-302, F3-253; hasta 14 K menos).
- **CONFIRMADO:** 44 records MODIS de noviembre siguen NRT (F5-451).
- **CONFIRMADO:** 7 pasadas diurnas V375 saturadas sin record publicado antes de 2026-11-26 (verificador de #1284,
  gravedad 1): no se agregaron.
- **SOSPECHA:** el corte día/noche en cenit 90° con las pasadas de la tarde de Aqua en crepúsculo de invierno (F5-455).
- **SOSPECHA:** 3 V750 diurnas de Chillán 1,36 a 1,71 veces MIROVA y 2 alertas V750 sin MIROVA (heredada de S217); y a
  cenit alto la vía da mucho menos que el producto de fuego de NASA (SG-3 de F3; otra magnitud).
- **CONFIRMADO (heredado):** la auditoría semanal no cuenta el día de VIIRS anterior al 2026-12-02 (R13FAA-102).
- Silencio de la guardia MODIS desde el 7-dic (#1196): **CONFIRMADO legítimo**, no zombie: sin pasadas nocturnas de
  Aqua antes de la corrida (registro «kept 0 of 1 granules (night filter)»; Chillán sólo 12-07 08:20 y 12-10 08:35).

## e. Ya cerrado, no rehacer

- La lectura de producción de MODIS, VIIRS 750 y SWIR está sana: 0 diferencias píxel a píxel (F1 4 gránulos Aqua; F3
  1.449.218 píxeles; F4 14 escenas S2 y 37 Landsat). Constantes, λ y Planck no mueven el VRP (F5, 11 de 11).
- Hora del record = inicio del gránulo, igual que MIROVA (pareo a 0 a 2 s): no es defecto de paridad.
- El caso del 4-dic Landsat 9 de Chillán con nube 100 % y 7 píxeles: calor real visto a través de nube real (QA_PIXEL
  55052 en toda la caja; mismos píxeles que el 18-nov).
- Historia saturada V375: contada (32) y reprocesada (#1284). El remanente de 8 records del gránulo 2026-12-10 19:12:
  sin saturadas en ningún recorte.
- R15FAC-112 (backticks del issue semanal): REFUTADO (`printf` con comillas simples).
- Día en los 42: no hay vara MIROVA (no los monitorea): no volver a buscarla en latest.php ni en el OSF.

## f. Prompt para S219

```
Retomas VRP Chile como sesión dueña del loop (S219) y ÚNICA coordinadora del proyecto, de PRIMER NIVEL en el menú
(si naciste anidada, mcp__ccd_session_mgmt__detach_session("self")). Español de Chile, sin guiones largos, rutas
absolutas. S218 cerró y no trabaja más. Nicolás autorizó seguir sin preguntar cada paso (cierre preferido a los 550 mil
tokens; tope 700 mil). Pide request_keep_awake(session_idle) antes de procesos largos.

1. Verifica antes de creer: git fetch --prune; ficha de main (esperado v1.242, o v1.243 si se mergeó #1285); gh pr
   list; gh issue list; git worktree list; df de C: y D: (bajo 5 GB liberar; bajo 3 GB parar); hora del servidor. Lee
   tasks/BLOQUE_ARRANQUE_S219.md (rama loop/activo), la entrada S218 de tasks/LOOP_OBJETIVOS.md §6 y
   D:\vrp-trabajo\temporales\s218\s218_nota_viva.md.

2. Trabajo, en orden:
   a. Si Nicolás aprobó el acta de la ronda 15 (#1285): mergear con uno.sh (versión siguiente) y lanzar los 5 arreglos
      del acta, uno por PR, cada uno con prueba roja antes y verificador limpio en otro modelo: 102 (aviso «mínimo» en
      frontend/crater_no_medido.js), 115 (rótulo SWIR con saturadas), 104 (prueba que mate los mutantes de bit extra;
      fixture C3a con bit 2), 111 (lector S2: baseline >= 04.00 sin RADIO_ADD_OFFSET falla en voz alta), 117 y V15-701
      (comentario de la regla NASA en pipeline/mirova_v750_codigo.py y D38). Si no aprobó, llévasela de nuevo.
   b. Llevar a Nicolás las decisiones 2 a 6 del §b del bloque (cifra de las saturadas, destellos SAA, 44 records NRT, guardia
      K con A45, día en los 42) y 7 a 11 (titularidad, correo a Coppola, token de cron-job.org, pagefile, vigilancia).
      Con su sí en la 4: medir contra MIROVA si calzan mejor los NRT o los Standard antes de tocar los 44 records.
   c. Lunes 14-dic: auto-audit semanal (primera con día de VIIRS, con el piso de #1257 y con la historia saturada de
      #1284) y latencia de día con el NRT cada hora (repetir D:\vrp-trabajo\temporales\s216\latencia\). Domingo 13-dic
      20:43 UTC o lunes: primera corrida del barrido con los 42 (#1215) y el corte de #1217. Capa SWIR del 11-dic:
      confirmar que el rótulo de nube usa la regla de #1277 (F4-404).
   d. Quitar D:\vrp-trabajo\worktrees\s218-insumos cuando ya no se use (rama s218-insumos-lectura: workflow temporal;
      borrar la rama remota sólo si nada la necesita). Los insumos de D:\vrp-trabajo\temporales\s218\insumos\ (3,9 GB)
      se pueden liberar después de la ronda 16 de Codex o si D: baja de 5 GB.
   e. Seguimientos: Copernicus con año fijo en swir.html (2027); historia S2 anterior a 2024 ilegible (F4-408);
      comparacion_via_k.py con el día de VIIRS; 7 pasadas diurnas V375 saturadas antes del 26-nov sin record.

3. Reglas duras: A45; merges con uno.sh en serie como tarea de la sesión con timeout grande, nunca nohup ni `&`; tras
   cada merge leer la fila nueva de la ficha (la traz debe ser texto, no ruta); nada de git stash; git add por archivo;
   nunca experiments/_s176_codex/; temporales y worktrees en D:, un worktree por agente, sparse con
   MSYS_NO_PATHCONV=1; números sólo de scripts; verificador limpio en otro modelo con mutaciones en todo PR que toque
   pipeline, evaluador, tablero o workflows; listas de pruebas por grep: abortar si quedan vacías; en todo brief: «nunca
   mates un proceso que no lanzaste», «no quites un worktree que no creaste» y «no dejes monitores vivos al terminar»;
   antes de quitar un worktree ajeno, preguntar a la sesión dueña; no borrar D:\vrp-trabajo\temporales\s215\r12\,
   s216\r13\, s217\r14\ ni s218\r15\ (maquinaria de Codex); no borrar las ramas s217-reproc-dia-corrida ni
   s218-reproc-sat-corrida ni el tag s217-reproc-dia-codigo; nunca gh run rerun --failed en un deploy de Pages; nunca
   cerrar el turno con trabajo pendiente sin una tarea viva que despierte a la sesión; nota viva propia en
   D:\vrp-trabajo\temporales\s219\. No más de 3 agentes con pytest a la vez.

4. Si la sesión no alcanza: deja en la nota viva qué quedó a medias y cierra con /cierre al umbral con el prompt de S220
   (que también nazca como única coordinadora de primer nivel).
```
