# Bloque de arranque S221 (escrito por S220, 2026-12-12 ~19:30 UTC)

> El bloque anterior (S220, escrito por S219) queda como histórico en `tasks/BLOQUE_ARRANQUE_S220.md`. Detalle hora por
> hora de S220 en la nota viva `D:\vrp-trabajo\temporales\s220\s220_nota_viva.md` (horas de `date -u`; entre ~06:45 y
> ~07:30 UTC del 12-dic iban unos 40 min adelantadas, hay una línea de corrección). Bitácora: `tasks/LOOP_OBJETIVOS.md`
> §6, entrada S220. S220 cerró por contexto (~600 mil tokens). El computador estuvo suspendido varias horas en la noche
> del 11 al 12-dic: las corridas en Actions siguieron solas.
> **Estado fijado sin trabajo en vuelo de S220**: todas las colas de merge terminaron. Queda viva la sesión
> «Señal térmica persistente» (local_fd389e38), inactiva, esperando la decisión 1 del §b.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.271**; 17 PR mergeados en S220 | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| Mergeados S220 | #1298 v1.255 (provisorio NRT), #1299 v1.256 (A/B día 42, 1ª), #1301 v1.257 (máximo de día y aviso de saturación en mosaico y diario), #1303 v1.258 (barrido semanal NRT a Standard), #1300 v1.259 (segunda pasada sin citas, con correcciones de fidelidad), #1305 v1.260 (página de radios del edificio), #1306 v1.261 (A/B día 42, 2ª: pregunta cerrada por ahora), #1304 v1.262 (preregistro del segundo intento de umbrales, vía rápida no concluyente), #1309 v1.263 (caja SWIR de Cordón Caulle en el cráter 2011), #1302 v1.264 (vigilancia de cadencia de workflows con hora), #1308 v1.265 (sensor con satélite y resolución), #1311 v1.266 (SWIR reprocesa escenas de caja vieja), #1312 a #1316 v1.267 a v1.270 (menores), #1310 v1.271 (aviso El Azufral) | filas de la ficha con traz en texto |
| **#1315 ABIERTO** | cifra del archivo en pasadas V375 saturadas (`diag_codigo_mirova.vrp_mw_valor_archivo`); CI verde; sin A45; falta verificador limpio, merge, reproceso de 32 records en dos PR más, y mostrarla en el tablero | `D:\vrp-trabajo\temporales\s220\cifra_archivo\PLAN.md`, `fila.txt`, `traz.txt`; worktree `D:\vrp-trabajo\worktrees\cifra_archivo` |
| Cron externo | Nicolás creó 3 trabajos más en cron-job.org (monitor `30 */6`, salud `0 12`, SWIR `40 4`, UTC); despachos de prueba 06:40 a 06:42 UTC del 12-dic; el token mueve 6 trabajos | `REGISTRO_CREDENCIALES.md` fila 31 |
| Vigilancia de cadencia | corre cada hora tras el NRT, en verde (17:14, 18:14, 19:13 UTC del 12-dic); 0 issues de cadencia abiertos | `gh run list --workflow vigilancia-cadencia.yml` |
| Barrido NRT a Standard | primera corrida real 2026-12-11 (run 48812050325): 91 records de `sombra_34` a Standard, 0 cambios de vrp_mw ni de alerta | `D:\vrp-trabajo\temporales\s220\barrido_efecto_salida.txt` |
| Prospectiva de umbrales (zona A) | tanda 1 OK (run 48940350194, 27-nov a 7-dic): 0 elegibles; **tanda 2 (8 al 21-dic) no antes del 2026-12-25**; parada: 10 elegibles o 2027-04-30 (rige el preregistro) | `D:\vrp-trabajo\temporales\s220\lab_umbrales_swir\CALENDARIO_PROSPECTIVA.md` |
| Reproceso SWIR Cordón Caulle | 12 de 14 escenas con caja nueva (run 48951549593); 2 Landsat 8 con la vieja (19-nov falla B5; 5-dic RT no entregada); aviso de mezcla visible, correcto | `D:\vrp-trabajo\temporales\s220\swir_pcc_b10\REPROCESO_14.md` |
| Las Sopas con VIIRS | etapa 1 (V375 verano) y 2a (V750 verano): exceso térmico persistente bajo el umbral | `D:\vrp-trabajo\temporales\s220\senal_persistente\INFORME_SOPAS_VIIRS.md` |
| Worktrees | raíz, `D:\vrp-trabajo\worktrees\cifra_archivo` (#1315) y `.claude\worktrees\youthful-solomon-1a8b61` (de la sesión de radios, terminada; lo creó la app) | `git worktree list` |
| Disco | C: 12 GB, D: 7,1 GB (19:29 UTC del 12-dic) | `df -h` |
| Sin seguimiento en la raíz (anteriores a S220, no tocar) | `experiments/_s140/`, `experiments/_s160_espacial/_censo_s159/`, `experiments/_s160_espacial/data/`, archivos de `experiments/_s176_codex/` | `git status --porcelain` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Las Sopas, etapa 2: MODIS mismo verano (2c, predicción ~0,15 K por dilución) y VIIRS 375 resto del año (2b, estacionalidad y nieve, ~2,5 a 3 h de runner) | 2b sola / 2b y 2c / ninguna | **2b sola** (2c probablemente bajo el ruido) |
| 2 | Celda VIIRS 375 a 0,418 km al este de El Azufral (153 records en 117 noches): ¿es parte del campo? | incluir (radio 0,45 km, el aviso pasa de 82 a 204 pasadas) / dejar 0,4 km / rotularla aparte | sin recomendación: es juicio de terreno; mapa en `D:\vrp-trabajo\temporales\s220\mapa_azufral\mapa_cordon_caulle.html` |
| 3 | D-D: radio de la zona A del laboratorio en Cordón Caulle | 3 / 5 / 8 km | **5 km** si se quiere que El Azufral (3,1 km) y Las Sopas (3,6 km) cuenten como cráter; 3 km si se quieren separar como flanco |
| 4 | Radios del edificio (D-H) desde la pestaña Laboratorio | Nicolás los fija y pasa el YAML | hacerlo: desbloquea series por área y zona nueva |
| 5 | Las 2 pasadas «fuera de caja» de las 46 sin píxel (Copahue V750, Chaitén V375) | A/B de ampliar la caja por volcán / dejar | **A/B** antes de decidir (A94, A116) |
| 6 | Heredadas de S219: 20 archivos sellados con citas; revisiones «edited» de GitHub; titularidad (Ley 17.336 art. 8); correo a Coppola; pagefile | | dejar los sellados; borrar las revisiones más visibles (sólo el dueño); consultar a jurídica |
| 7 | Token del cron externo | rotar ahora / cerca de los 90 días | **decidido por Nicolás el 2026-12-12: cerca de los 90 días**; contados desde 2026-10-16 serían ~2027-01-14 (SOSPECHA de fecha: confirmar con él) |

## c. Lo aprendido (memoria: `feedback_s220_lecciones.md`)

- **REGLA GENERAL:** en una receta de Git Bash con `MSYS_NO_PATHCONV=1`, rutas `C:/...`, nunca `/c/...`, y todo comando
  que cambia el árbol encadenado con `&&` tras comprobar `git rev-parse --show-toplevel`. La receta del brief S220 traía
  `/c/` y CUATRO agentes corrieron `git sparse-checkout set` en el checkout principal (13:33 UTC del 11-dic): sacaron
  9.464 archivos (repuestos) y dejaron `core.sparseCheckout=true` en el `.git/config` compartido, lo que hizo nacer
  sparse el worktree de merge de #1299 (69 pruebas rojas falsas).
- **REGLA GENERAL:** al resumir una opción en una pregunta al dueño, no cambiar la regla preregistrada sin decirlo
  («análisis único al final» se leyó como cambio de la regla de parada; rige el preregistro).
- **Proyecto:** la lectura de un resultado preregistrado también pasa por verificador: la vía rápida de umbrales dio
  NO CUMPLE por regla, pero la primera lectura exageraba (Villarrica 6 de 10 noches sin fuente SWIR visible, CUMPLE
  inalcanzable; Chillán sin fuente antes de octubre).
- **Proyecto:** la vara SWIR (Sentinel-2 y Landsat, 20 a 30 m) sólo ve fuentes de cientos de grados: Chillán y
  Villarrica sí; Láscar (27 de 31 noches con calor publicado) nunca. El calor persistente débil (fumarolas, geotermia)
  pide otra vara; ECOSTRESS nocturno todavía no sirve (sensibilidad baja en el piloto).
- **Proyecto:** el historial de git guarda la versión NRT de records ya subidos a Standard: sirvió para descartar
  NRT contra Standard como causa de las diferencias con MIROVA (25 de 25 idénticos con el mismo detector).
- **Proyecto:** la `Distancia_km` de MIROVA se mide desde la celda central de su grilla ((67,66) en V375), no desde el
  cráter ni desde (X0, Y0).

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** Las Sopas tiene exceso térmico persistente bajo el umbral en VIIRS: I04-I05 +1,03 K en 375 m (0 de
  476 placebos, verano) y M13-M15 +0,31 K en 750 m (1 de 128); producción no lo publica (zona 0, piso NTI 0,02 contra
  exceso ~0,004).
- **CONFIRMADO:** de las 46 pasadas con alerta MIROVA sin píxel nuestro: 23 en la misma celda y bajo el umbral por
  ≤13 %, 6 en celda vecina, 3 lejos, 2 fuera de caja, 3 sin señal, 9 sin determinar; siempre falla el pase contextual.
  En 8 pasadas de «posición» nuestro port alerta un píxel lejano que MIROVA no (contraste NTI 0,017 a 0,031 contra piso
  0,02): celdas en el filo que caen hacia ambos lados. NRT contra Standard descartado (25 de 25). `D:\vrp-trabajo\temporales\s220\sin_pixel_46\INFORME.md`.
- **SOSPECHA:** la diferencia del filo está en el remuestreo u otro paso no publicado de la cadena de MIROVA.
- **CONFIRMADO:** las 15 alertas MIROVA del 10 al 12-mar sin pasada nuestra son Suomi NPP en un hueco global del
  Standard de NASA (2026-03-09 17:54 a 03-13 00:00 UTC); no recuperable.
- **CONFIRMADO:** la figura del congreso sobreestima lo «no detectado»: de 114, 68 son de posición (mismo calor, razón
  mediana 1,006), 58 dependen sólo del OCR de MIROVA.
- **SOSPECHA (S219):** MODIS de Chillán sobre MIROVA (+45 % de mediana); revisar en la auto-audit del lunes 14-dic.
- **Seguimiento menor:** #1313 g1: una falla de reproceso seguida de un despacho saltado deja de reportarse; texto del
  aviso de mezcla de cajas SWIR («primera con la caja nueva» anterior a lo viejo); clase cumbre o lejana medida desde
  (X0, Y0), a 0,354 km del origen de MIROVA (decisión 6 de S216).

## e. Ya cerrado, no rehacer

- Día en los 42: dos A/B preregistrados (#1299, #1306): cercanas 4, 0 confirmadas; lejanas 77, 0 volcánicas; pregunta
  cerrada por ahora, aprobado por Nicolás el 2026-12-11.
- Vía rápida de umbrales: no informativa (Villarrica 4 noches informativas, 1 confirmada; Chillán no evaluable); la
  prospectiva es la prueba válida y ya corre.
- NRT de marzo a octubre ya no existe en NASA (LANCE desde 2026-12-05): no se puede reprocesar con NRT.
- B10 de Landsat en toda la caja: descartado de día (variación de 8,0 K de mediana sin calor volcánico).
- #1307: falsa alarma del watchdog (corrida saltada por diseño), cerrado; arreglado en #1313.
- El pantallazo del tooltip del 19-nov era Guallatiri (sombra), no Láscar.

## f. Prompt para S221

```
Retomas VRP Chile como sesión dueña del loop (S221) y ÚNICA coordinadora, de PRIMER NIVEL en el menú (si naciste
anidada, mcp__ccd_session_mgmt__detach_session("self")). Español de Chile, sin guiones largos, rutas absolutas, y
NUNCA citas ni paráfrasis de pedidos u opiniones de Nicolás en lo que va a git o GitHub (repo público; hook
sin_citas_nicolas.py). Nicolás autorizó seguir sin preguntar cada paso (cierre a los 550 mil tokens; tope 700 mil) y
abrir sesiones paralelas cuando hagan falta. Pide request_keep_awake(session_idle) antes de procesos largos.

1. Verifica antes de creer: git fetch --prune; ficha de main (v1.271 al cerrar S220); gh pr list (#1315 abierto);
   gh issue list; git worktree list; df de C: y D:; hora del servidor. Lee tasks/BLOQUE_ARRANQUE_S221.md (rama
   loop/activo), la entrada S220 de tasks/LOOP_OBJETIVOS.md §6 y D:\vrp-trabajo\temporales\s220\s220_nota_viva.md.

2. Trabajo, en orden:
   a. #1315 (cifra del archivo en V375 saturadas): verificador limpio Sonnet, cambios, uno.sh (fila y traz en
      D:\vrp-trabajo\temporales\s220\cifra_archivo\), luego el reproceso en dos pasos de PLAN.md (PR con workflow de
      medición y script; PR con el JSON) y mostrar el campo en mosaico y diario. Quitar el worktree al terminar.
   b. Llevar a Nicolás las decisiones del §b (1 a 7) y aplicar lo que apruebe con prueba roja y verificador limpio.
      La sesión «Señal térmica persistente» (local_fd389e38) espera la decisión 1: avísale.
   c. Lunes 14-dic: auto-audit semanal y la SOSPECHA de MODIS Chillán +45 %; latencia de día.
   d. Desde el 2026-12-19: repetir p3_cajas_registradas.py y p5_aviso_publicado.py
      (D:\vrp-trabajo\temporales\s220\swir_pcc_b10\) y arreglar el texto del aviso de mezcla.
   e. Desde el 2026-12-25: tanda 2 de la prospectiva según CALENDARIO_PROSPECTIVA.md (sin mirar resultados).
   f. Seguimientos menores del §d.

3. Reglas duras: A45 (tag y sí de Nicolás para process_*.py, store.py, mirova_equivalent.yaml); merges con
   D:/vrp-trabajo/temporales/s195/merge/uno.sh en serie como tarea de la sesión (nunca nohup ni &), resumen sin «ver
   el historial»; git add por archivo; nunca experiments/_s176_codex/; worktrees SPARSE en D: con la receta corregida
   (REPO en C:/, nunca /c/; sparse-checkout encadenado tras comprobar git rev-parse --show-toplevel), uno por agente;
   parar si C: o D: bajan de 3 GB; números sólo de scripts; verificador limpio en otro modelo en todo PR que toque
   pipeline, evaluador, tablero o workflows, y también para la LECTURA de un resultado preregistrado; no borrar las
   ramas de corrida s217-reproc-dia-corrida, s218-reproc-sat-corrida, s219-reproc-std-corrida,
   s219-ab-dia42-corrida, s220-dia42-v2-corrida, s220-lab-swir-corrida, s220-lab-swir/*, s220-sin-pixel-46 ni los
   tags s217-reproc-dia-codigo, s219-reproc-std-codigo, pre-s219-guardia-k; nota viva propia en
   D:\vrp-trabajo\temporales\s221\.

4. Si la sesión no alcanza: deja en la nota viva qué quedó a medias y cierra con /cierre al umbral, con el prompt de
   S222 (que también nazca como única coordinadora de primer nivel).
```
