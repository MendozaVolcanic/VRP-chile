# Bloque de arranque S223 (escrito por S222, 2026-12-13 ~16:30 UTC)

S222 coordinó el loop como única dueña desde las 04:01 UTC del 13-dic (relevo de S221, que no escribió bloque ni
bitácora: ambos quedan aquí y en `tasks/LOOP_OBJETIVOS.md` §6). Cerró al umbral de contexto (577 mil tokens).

**ESTADO FIJADO CON TRABAJO EN CURSO** (verificar todo con `gh` antes de creerlo):
1. Cadena de merge en una tarea de S222: espera MERGED de #1336, corre `uno.sh 1335` (versión siguiente a la de main)
   y, si #1335 queda MERGED, despacha `aplicar-reemplazo.yml` con
   `experiments/_s222_copahue_circulo_aplicar/aplicar_copahue_v750.sh`, prueba
   `tests/test_aplicar_copahue_circulo_s222.py` y tag `pre-s222-copahue-circulo`. Logs:
   `D:\vrp-trabajo\temporales\s222\cola\uno_1336.log`, `uno_1335.log`.
2. #1337 (tarjetas: máximo de día, aviso de lago, nubosidad, rótulo en la línea del número, vocabulario, NRT cada
   hora): CI en curso; la parte 7 (cifra en saturadas) está DETENIDA esperando la decisión 1 de §b.
3. Barrido de vocabulario fuera de `frontend/` (rama `s222-vocabulario-sin-pico`, worktrees
   `D:\vrp-trabajo\worktrees\sin_pico` y `sin_pico_base`): sin PR al cerrar.

## 0. Después del cierre (16:30 a 17:30 UTC del 13-dic, agregado por S222 antes de iniciar S223)

- #1336 MERGED (16:41 UTC). #1335 MERGED y reproceso de Copahue APLICADO: run 49138288036, 2.910 nocturnas, 2.909
  iguales, 1 cambia (2026-08-10 05:54, 0 a 0,422 MW), 40 pruebas verdes, inventario 0 perdidas y 1 nueva. Falta:
  despachar `pages-deploy.yml` (el push del bot no lo dispara), verificar en el tablero publicado esa pasada con 0,422 MW,
  correr `chequeo_caja_copahue.py` y quitar el worktree `copahue_reproc`.
- #1337 abierto con 6 de 7 partes, CI verde en a91b32ece. **Decisión 1 resuelta: opción 3, aprobada por Nicolás el
  2026-12-13** (116,74 visible con «cifra con el tope de escala, como MIROVA; no es una medición y puede quedar sobre o
  bajo el calor real»; en el globo, 43,66 como lo que el sensor alcanzó a contar, mínimo seguro, y que MIROVA publicó
  113,55). Pedido nuevo aprobado por Nicolás el 2026-12-13: explicar los topes de los sensores en «Acerca de» y en el
  globo del aviso de saturación (cifras sólo desde el catálogo, D21, D24, D38). Detalle en la nota viva.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.290** al cerrar (16:22 UTC) | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| Mergeados S221 (12-13 dic) | #1315 v1.272, #1317 v1.273, #1318 v1.274, #1319 v1.275, #1320 v1.276, #1321 v1.277, #1322 v1.278, #1323 v1.279, #1324 v1.280 | filas de la ficha |
| Mergeados S222 | #1326 v1.281 (campo 1 de Lastarria a 0,9 km), #1328 v1.282 (anticipación: negativo), #1325 v1.283 (piso B SWIR contra Layana 2020), #1327 v1.284 (**caja círculo de Copahue V750: cambio de detección**), #1329 v1.285 (mosaico: recuadro rojo, sonido, puntos), #1330 v1.286 (CLAUDE.md), #1331 v1.287 (búsqueda ciega: negativo), #1333 v1.288 (plausibilidad de los 42 sin MIROVA), #1332 v1.289 (tarjetas de index), #1334 v1.290 (citas a nombres de función) | filas de la ficha |
| Cifra del archivo, paso 2 | HECHO: run 49066963825, 32 records, 0 alertas perdidas; tablero publicado verificado | commit `a515c9d96` en main |
| Copahue caja círculo | vigente desde 2026-12-13 06:05 UTC; pasadas de 05:12 y 05:54 del 13-dic con `roi=circulo` | `data/mirova_equivalent/Copahue.json` |
| Reproceso de la historia de Copahue V750 | #1335 con CI verde: 2.910 nocturnas, cambia 1 (2026-08-10 05:54 NOAA-20, 0 a 0,422 MW), 0 perdidas; 52 de día sin reproceso (0 MW); runs 49108404781 y 49126127887 | cuerpo de #1335; ver «en curso» 1 |
| #1336 (P0(2) foco nuevo, sólo experimento) | en cola de merge | sesión local_e00c8af7 terminada |
| Latencia (11-29 a 12-12) | VIIRS noche 2,8 contra 3,2 h de MIROVA (primeros en 326/384 y 324/386) porque MIROVA se atrasó; MODIS noche empate (2,41 contra 2,35); MODIS día 3,96 contra 1,94 (última semana 2,14 contra 2,02) | `D:\vrp-trabajo\temporales\s222\latencia\INFORME.md` (fuera del repo) |
| Sesiones paralelas | todas terminadas (caja, piso B, anticipación, ciega v2, lab-areas, vigilancias, tablero, P0(2)); sesión de radios archivada | `list_sessions` |
| Worktrees al cerrar | raíz, `copahue_reproc` (#1335), `s195m-1336` (merge), `sin_pico`, `sin_pico_base`, `tarjetas_dia_agua` (#1337) | `git worktree list` |
| Disco | C: 19 GB, D: 3,8 GB (sube ~1,8 GB al quitarse `s195m-1336`) | `df -h` |
| Sin seguimiento en la raíz (anteriores, no tocar) | `experiments/_s140/`, `_s160_espacial/_censo_s159/`, `_s160_espacial/data/`, archivos de `_s176_codex/` | `git status --porcelain` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | RESUELTA (opción 3, ver §0). Cifra en pasadas VIIRS 375 saturadas en pantalla (parte 7 de #1337). Hecho verificado (D38): el archivo guarda la cuenta saturada real (unos 357 K): 43,66 MW en Chillán 2026-12-03 19:42 es la única cota mínima segura; el techo 4,65933 (unos 368 K) es el máximo de la escala informada, no cota ni medición, y reproduce MIROVA (116,74 contra 113,55); FRP de NASA con M13: 27,6 a 53,5 MW | (1) sólo 116,74 con «tope de escala, como MIROVA; puede exagerar»; (2) sólo 43,66 «mínimo medido»; (3) 116,74 visible y 43,66 en el globo como mínimo seguro | **(3)** |
| 2 | Ventana del inventario de foco nuevo (#1336) | N 30 (13 entradas en el edificio) / N 60 (la de la regla sellada, 6) | **N 30**, sólo como inventario sin color de alerta; prospectiva antes de llamarlo aviso |
| 3 | Búsqueda ciega v3 (pista post hoc del cenit) | v3 preregistrada en volcanes no vistos (~6,5 h runner los 11) / cerrar | **cerrar** |
| 4 | Piso B SWIR: saturados al valor saturado (§2.6) y candidatos alrededor del piso A | cambiar código / preguntar antes a Layana | **enviar antes el resumen** `D:\vrp-trabajo\temporales\s221\piso_b\RESUMEN_PARA_SUSANA_LAYANA.md` (lo envía Nicolás) |
| 5 | Radios del edificio (D-H) en la pestaña Laboratorio | Nicolás los fija | hacerlo: desbloquea P0(4) |
| 6 | #813: día en la réplica | | sin cambio |
| 7 | Heredadas de S219 (sellados con citas, revisiones editadas, titularidad, Coppola) y fecha del token del cron externo (~2027-01-14, SOSPECHA) | | confirmar la fecha con él |

Decidido en S222 (no reabrir): los 42 sin MIROVA siguen con una corrida diaria por ahora (Nicolás, 2026-12-13); la palabra
retirada no se usa en ningún texto (memoria `feedback_s222_no_decir_pico.md`), y su cambio en comentarios A45 está
aprobado por Nicolás el 2026-12-13; reprocesar la historia de Copahue V750 aprobado por Nicolás el 2026-12-13 (sólo
nocturnas, las 52 de día se conservan); aviso de lago en Laguna del Maule y Carrán; máximo de día, nubosidad y rótulo
en la línea del número en las tarjetas.

## c. Lo aprendido (memoria `feedback_s222_lecciones.md`)

- REGLA GENERAL: antes de explicar un valor físico o instrumental que el proyecto ya midió, buscarlo en el catálogo
  (`docs/MIROVA_DIVERGENCES.md`): S222 explicó la saturación al revés que D38 y el subagente la frenó.
- REGLA GENERAL: con `MSYS_NO_PATHCONV=1`, nunca `git -C "$PWD"` (Git Bash da `/c/...`); usar la ruta `C:/...`
  literal. La aserción de `ficha_al_mergear.py` atajó una versión v1.1.
- Proyecto: antes de cambiar una cita `archivo:línea`, buscar en `tests/` si una prueba la vigila
  (`test_citas_corridas_b408_s215.py` rompió #1334).
- REGLA GENERAL: `git sparse-checkout set --no-cone` sobre una lista en modo cone saca los archivos de la raíz.
- REGLA GENERAL: un apagado del computador mata los subagentes; se retoman con SendMessage a su id y conviene pedirles
  commits y push a medida que avanzan.
- Proyecto: el push del bot de `aplicar-reemplazo.yml` no dispara Pages: despachar `pages-deploy.yml` a mano.
- REGLA GENERAL: no se puede quitar el worktree donde vive una sesión abierta (carpeta tomada); archivarla primero.
- Proyecto: una sesión iniciada por otra no puede abrir sesiones; se proponen tarjetas o se usan subagentes.

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** VIIRS de noche llegamos antes que MIROVA (mediana 0,5 h) porque MIROVA pasó de 2,8 a 3,2 h; nuestro
  tiempo no cambió. SIN ATRIBUIR por qué se atrasó MIROVA.
- **CONFIRMADO:** MODIS de día sigue más lento que MIROVA en la ventana de 14 días (3,96 contra 1,94 h).
- **SOSPECHA:** con los disparos de tarde MODIS de día ya casi empata (2,14 contra 2,02 en la última semana; corte de 7
  días no preregistrado).
- **CONFIRMADO:** 42 preliminares: 27 % calor fumarólico creíble (Irruputuncu, Guallatiri), 12 % agua, 62 %
  indeterminado; Callaqui se inclina a real (SOSPECHA sin posición de fumarolas).
- **Seguimiento:** remapeo de citas en comentarios de `store.py` y `mirova_equivalent.yaml` (A45) queda para el barrido;
  `tests/test_referencia_pendiente_s215.py:174` fija la línea 1771 de index a propósito.

## e. Ya cerrado, no rehacer

- Anticipación frente a MIROVA: no demostrada (a lo más 1 noche en 1 de 4; la regla sellada dio SÍ y no se sostiene).
- Búsqueda ciega v2: falla en Lastarria y Copahue (campo 1, Las Máquinas y Termas no salen sobre el nulo).
- P0(2) foco nuevo: los avisos no se juntan alrededor de episodios más que al azar.
- La sospecha de MODIS Chillán +45 % quedó refutada en S221 (+4 % de mediana pareada).
- Las 2 fallas de infraestructura del 13-dic (sombra 05:09 por NASA, batería V750 06:05 por el checkout) no son regresiones.

## f. Prompt para S223

```
Eres S223, la coordinadora del loop de VRP Chile y la ÚNICA dueña, sesión de primer nivel. Si naciste desde otra sesión,
lo primero es mcp__ccd_session_mgmt__detach_session("self"). Español de Chile, sin guiones largos, rutas absolutas,
nunca la palabra retirada (ver la memoria del proyecto, regla S222) y nunca citas ni paráfrasis de Nicolás en git o GitHub (repo público;
«aprobado por Nicolás el FECHA»). Nicolás autoriza seguir sin preguntar cada paso (cierre a los 550 mil tokens, tope 700
mil) y abrir sesiones paralelas cuando hagan falta. Pide request_keep_awake(session_idle) antes de procesos largos.

1. Verifica antes de creer: git fetch --prune; ficha de main; gh pr list; gh run list --workflow aplicar-reemplazo.yml
   --limit 2; git worktree list; df -h de C: y D:; hora del servidor. Lee tasks/BLOQUE_ARRANQUE_S223.md (rama
   loop/activo), D:\vrp-trabajo\temporales\s222\s222_nota_viva.md y el CLAUDE.md del proyecto.
2. Lo que S222 dejó en curso: (a) ¿#1336 y #1335 MERGED? ¿corrió aplicar-reemplazo de Copahue (tag
   pre-s222-copahue-circulo)? Si no, terminarlo con D:/vrp-trabajo/temporales/s195/merge/uno.sh (filas fila_1336.txt y
   fila_1335.txt, traz en D:/vrp-trabajo/temporales/s222/cola/). Después verificar: inventario 0 perdidas y 1 nueva,
   chequeo_caja_copahue.py da 52 sin circulo (de día, 0 MW), y en el tablero publicado Copahue V750 2026-08-10 05:54
   con 0,422 MW (captura). Quitar los worktrees copahue_reproc y s195m-*. (b) #1337: aplicar la decisión 1 de §b
   (parte 7, coherente con D38), verificador limpio Sonnet de ese tramo, capturas, merge con uno.sh, verificación en el
   sitio publicado; quitar el worktree tarjetas_dia_agua. (c) Barrido de la palabra retirada fuera de frontend/: rama
   s222-vocabulario-sin-pico (worktrees sin_pico y sin_pico_base): revisar si hay PR; si no, terminarlo (sellados con
   sha256 y claves de datos quedan listados; en A45 sólo comentarios, tag pre-s222-sin-pico), verificador limpio,
   merge; barrer también tasks/ de loop/activo y la memoria del proyecto.
3. Pendientes con fecha: auto-audit semanal (lunes 14-dic); desde el 19-dic p3_cajas_registradas.py y
   p5_aviso_publicado.py (D:\vrp-trabajo\temporales\s220\swir_pcc_b10\); desde el 25-dic tanda 2 de la prospectiva de
   umbrales (D:\vrp-trabajo\temporales\s220\lab_umbrales_swir\CALENDARIO_PROSPECTIVA.md, sin mirar antes).
4. Reglas duras: A45 (tag y sí de Nicolás para pipeline/process_*.py, store.py, mirova_equivalent.yaml); merges con
   uno.sh en serie como tarea de la sesión (nunca nohup ni &), fecha real del merge; versión calculada con
   git -C "C:/..." (nunca $PWD); git add por archivo; nunca experiments/_s176_codex/; worktrees SPARSE en D: con
   MSYS_NO_PATHCONV=1, REPO en C:/... y sparse en modo cone tras comprobar git rev-parse --show-toplevel; parar si C:
   o D: bajan de 3 GB (D: está justo); números sólo de scripts; verificador limpio en otro modelo en todo PR de
   pipeline, evaluador, tablero o workflows y en la lectura de resultados preregistrados; antes de cambiar una cita
   archivo:línea, grep en tests/; antes de explicar un valor físico, leer su D en MIROVA_DIVERGENCES; no borrar ramas de
   corrida ni tags (s221-ab-fuera-caja, s221-ciega-v2-copahue, s222-copahue-reproc-13437f5, pre-s222-*).
5. Al cierre: bloque S224 y entrada en tasks/LOOP_OBJETIVOS.md §6 en loop/activo, memoria del proyecto y prompt de S224.
```
