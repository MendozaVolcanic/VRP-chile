# Bloque de arranque S218 (escrito por S217, 2026-12-10 ~20:20 UTC)

> El bloque anterior (S217, escrito por S216) queda como histórico en `tasks/BLOQUE_ARRANQUE_S217.md`. Detalle hora por
> hora de S217 en la nota viva `D:\vrp-trabajo\temporales\s217\s217_nota_viva.md` y en la bitácora
> `tasks/LOOP_OBJETIVOS.md` §6 (entrada S217, arriba). S217 cerró a pedido de Nicolás (cerrar la sesión y abrir la
> nueva desde ella).
> **El estado se fijó con trabajo en curso** (ver «EN CURSO» en §a): el merge de #1278 (v1.235) y el verificador limpio
> de #1279. Comprueba los dos antes de creerle a esta tabla.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.234** al cerrar; sube a v1.235 si #1278 termina | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| Mergeados en S217 (17) | #1261 a #1265 capa SWIR (v1.221 a v1.225), #1268 D37 reflejo V375 (v1.220), #1269 registro único de pérdidas aceptadas (v1.226), #1270 audit-weekly sin `-X theirs` (v1.227), #1271 detalles del tablero (v1.228), #1272 vigilante de sombras cuenta cron-job.org (v1.229), #1273 VRP no válido y dedupe FUERA DE BANDA (v1.230), #1274 acta r14 (v1.231), #1275 arreglos r14 106/101/103 (v1.232), #1277 arreglos r14 104/105/111 SWIR, cirro = nube (v1.233), #1276 licencias AGPL-3.0-or-later + CC BY 4.0 (v1.234). #1167 cerrado (reemplazado por #1276) | `D:\vrp-trabajo\temporales\s217\cadena_*.out`; veredictos `s217\verif_*\VEREDICTO.md` |
| **EN CURSO: #1278** | reproceso del día de VIIRS de los 11 Tier A del 2026-11-26 al 2026-12-02 17:36: +366 records (179 de 375, 187 de 750), 0 previos cambiados, inventario 0 perdidas y 21 nuevas (Chillán cumbre). Verificador APROBAR CON CAMBIOS (texto; hechos). `uno.sh 1278 v1.235` empujó la ficha (be5f063e8) a las 20:08 UTC y espera CI; **corre como proceso huérfano** (lanzado con `&` por error). Si no quedó MERGED: `bash D:\vrp-trabajo\temporales\s190\mergear_verdes.sh 1278` desde el checkout y quitar `D:\vrp-trabajo\worktrees\s195m-1278` | `D:\vrp-trabajo\temporales\s217\cadena_1278.out`; `s217\reproc_dia\INFORME.md`; `s217\verif_1278\VEREDICTO.md` |
| **EN CURSO: #1279** | corrección de saturación de I04 en VIIRS 375 (flag `enable_v375_saturadas_al_techo`, sólo `mirova_equivalent`; tag `pre-s217-saturacion-v375`, A45 con el sí de Nicolás). CI verde. Verificador limpio Sonnet corriendo al cerrar (worktree `D:\vrp-trabajo\worktrees\s217-v1279`) | `D:\vrp-trabajo\temporales\s217\verif_1279\VEREDICTO.md` (léelo; si no existe, el verificador murió: relánzalo); `s217\saturacion\diagnostico.txt` y `PLAN.md` |
| Ronda 14 de Codex | corrida (base 1abad50c9), verificada (12 hallazgos, 0 falsos), **acta aprobada** (#1274); arreglos 101, 103, 104, 105, 106, 111 mergeados (#1275, #1277); 107 y la parte MODIS de R13FAA-102 LÍMITE; 102, 108, 109, 110 cerrados por #1273 | `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA14_2026-12-10.md`; `D:\codex-vrp\_salida\ronda14\fab_r14\`; `s217\verif_r14\VEREDICTO.md` |
| Capa SWIR | publicada y comprobada en el sitio real (Villarrica 12 escenas; enlace en index; 0 errores de consola). Flujo diario `swir-diario.yml` cron `40 4 * * *`; primera corrida 06:48 UTC verde (14 min) | run 48490352186; nota viva 07:20 UTC |
| Issues #1266 y #1267 | **cerrados solos** por el monitor tras #1272 (run 48591747580) | `gh issue view 1266` |
| Chillán 113 MW (3-dic 19:42 V375) | causa CONFIRMADA: 2 muestras I04 saturadas; el L1B de NASA las guarda como cuenta saturada calibrada (~357 K, bit 4), no en el techo (4,65933, Tabla C.3 pág. 42 de la guía de NASA). Con el techo: 116,74 MW contra 113,55 de MIROVA. La colada (frente a 1,7 km SO, visible en SWIR) existe pero no explica la diferencia | `s217\chillan113\INFORME.md`; `s217\barrido_magnitud\INFORME.md` |
| Barrido de magnitud (14 días, 11 Tier A) | sin sesgo: mediana nuestra/MIROVA 0,998 a 1,024 en los 3 sensores de día y de noche; los únicos casos bajos son las pasadas saturadas | `s217\barrido_magnitud\` |
| Disco | C: 15 GB (bajó a 3,7 GB por el pagefile, 29,5 GB, presión de memoria; recuperó tras archivar S215, S216 y capa-swir); D: 14 GB | `df -h` 20:17 UTC |
| Sin commitear en loop/activo | sólo lo ajeno de siempre (`experiments/_s140/`, `_s160_espacial/...`, `_s176_codex/`, nunca tocar) | `git status --porcelain` |
| Ramas a conservar | `s217-reproc-dia-corrida` (codigo_sha de los 366 records de #1278) y tag `s217-reproc-dia-codigo` (6f6338310) | `git ls-remote origin` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Titularidad del código (NOTICE dice «[TITULAR POR CONFIRMAR: SERNAGEOMIN o Nicolás Mendoza]») | SERNAGEOMIN / Nicolás | **Preguntar a jurídica de SERNAGEOMIN**; no se adivina |
| 2 | Permiso escrito de Coppola para republicar tablas transformadas de MIROVA (scraper y OCR; créditos de MIROVA: sólo uso no comercial y transformar pide permiso) y datos de Campus 2024 | pedir / no | **Pedir**; Claude redacta el correo y Nicolás lo envía |
| 3 | Rotar el token de cron-job.org (aprobado el 10-dic: lo hace Nicolás) | | avisar la fecha para la fila 31 del registro |
| 4 | Archivo de paginación: no fijarlo en 8 GB (el uso pide ~22 GB); reiniciar en un momento tranquilo o tope 16 a 24 GB | reiniciar / tope | **reiniciar** tras los merges; menos sesiones y pestañas abiertas |
| 5 | Día de VIIRS y MODIS para los 42 preliminares (`sombra_34.yaml`: `enable_daytime_viirs: false`, `enable_daytime_modis: false`) | encender / dejar de noche | **medir primero** (como se hizo con los 11) y decidir con el número; ver §d |
| 6 | #1235 (plazo total por descarga) | | sigue en borrador hasta un caso real |

## c. Lo aprendido (memoria: `feedback_s217_lecciones.md`)

- **REGLA GENERAL:** en Git Bash, `git sparse-checkout set --no-cone '/x/'` necesita `MSYS_NO_PATHCONV=1`: sin la
  variable los patrones se convierten en `C:/Program Files/Git/x/` y el sparse falla en silencio (worktree vacío o
  completo, 1,8 GB en vez de 50 MB).
- **REGLA GENERAL:** nunca `&` dentro de un Bash en primer plano para un proceso largo: queda huérfano y nada despierta
  a la sesión. Siempre `run_in_background`.
- **REGLA GENERAL:** el C: que baja sin archivos nuevos puede ser el pagefile creciendo por presión de memoria (S217:
  23,4 a 29,5 GB en horas). Medir commit con `Win32_OperatingSystem` y archivar sesiones terminadas; no recomendar un
  tope de pagefile menor que el commit en uso.
- **Proyecto:** un vigilante que cuenta sólo `event == schedule` da falsa alarma cuando el disparo pasa a un servicio
  externo (cron-job.org despacha `workflow_dispatch`): todo cambio de disparo revisa los vigilantes que lo cuentan.
- **Proyecto:** el L1B de NASA no guarda la I04 saturada en el techo que su propia guía dice: subestima justo el píxel
  más caliente. Antes de culpar al detector por una magnitud baja, mirar el insumo crudo (DN, escala, flag) en Actions.
- **Proyecto:** la distancia de MIROVA es mayor que la nuestra en el 86 a 95 % de los pares normales: no sirve para
  delatar una colada (A107).
- **Proyecto:** Codex exagera la gravedad de entradas que requieren editar un JSON a mano con valores absurdos; el
  verificador las baja (r14: 101, 102, 108 de 5/4 a 2).

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** el día (MODIS y VIIRS) está apagado en los 42 preliminares (`pipeline/profiles/sombra_34.yaml`).
  Sus datos de día faltan por diseño, no por falla. Esto responde al pedido de Nicolás sobre los reprocesos de otros volcanes.
- **CONFIRMADO:** tras #1279 hay que reprocesar la historia de las pasadas VIIRS 375 con I04 saturada (13 en 30 días,
  todas Chillán; la historia completa desde 2025-02-15 no está contada) para que el tablero muestre los MW corregidos.
- **CONFIRMADO:** Chillán 28-nov 18:54 V375: MIROVA alerta, nosotros 0; la celda decisiva quedó 4,3 % bajo el umbral
  (desviación estándar diurna alta). Causa de fondo SIN DATO.
- **SOSPECHA:** 3 pasadas V750 diurnas de Chillán dan 1,36 a 1,71 veces lo de MIROVA y 2 alertas V750 de Chillán
  (26-nov 19:30 26,85 MW; 28-nov 19:36 13,68 MW) no tienen alerta de MIROVA.
- **SOSPECHA:** 20 ceros publicados de la capa SWIR con nube 0,0 podrían esconder nube o cirro hasta que se relean.
- **CONFIRMADO:** la auditoría semanal no cuenta el día de VIIRS anterior al 2026-12-02 (regla R13FAA-102).
- **SOSPECHA:** con una entrada mal escrita en el registro de pérdidas, la vigilancia cae entera (ruidosa) y queda
  ciega para todos los volcanes hasta corregirla; alternativa: saltar la entrada con aviso (gravedad 1).
- **CONFIRMADO:** ninguna prueba vigila la atribución de Esri, la frase de Copernicus, el hash de LICENSE ni el aviso
  MIT de NOTICE (gravedad 2, seguimiento de #1276).
- **CONFIRMADO (pendiente de S216):** medir la primera corrida del barrido con los 42 (#1215) el domingo 13-dic 20:43
  UTC o lunes; leer el auto-audit semanal del lunes 14-dic y medir la latencia de día con el NRT cada hora.

## e. Ya cerrado, no rehacer

- Capa SWIR completa y publicada; acta r14 aprobada y sus arreglos mergeados; licencias decididas y mergeadas.
- Falsa alarma de las sombras: arreglada (#1272) y los issues cerrados solos.
- DescabezadoGrande 2026-12-10 04:01: HTTP 502 de LAADS 04:08 a 04:34 (5 de 42 jobs); pasajero, no se arregla.
- Sesgo diurno: descartado por número (barrido de 14 días, mediana ~1,00); la hipótesis de la colada no explica la
  diferencia de Chillán (de noche ya se suma; de día no aparece ni con el techo).
- Tratamientos alternativos de la saturación (NaN, I5, M13): dan 0 a 1,1 MW; sólo el techo calza con MIROVA.
- Disco: la caída de C: era el pagefile; no hay que buscar archivos.

## f. Prompt para S218

```
Retomas VRP Chile como sesión dueña del loop (S218) y ÚNICA coordinadora del proyecto, de PRIMER NIVEL en el menú
(si naciste anidada, mcp__ccd_session_mgmt__detach_session("self")). Español de Chile, sin guiones largos, rutas
absolutas. S217 cerró y no trabaja más. Nicolás autorizó seguir sin preguntar cada paso (cierre preferido a los 550 mil
tokens; tope 700 mil). Pide request_keep_awake(session_idle) antes de procesos largos.

1. Verifica antes de creer: git fetch --prune; ficha de main (esperado v1.234 o v1.235 si #1278 terminó); gh pr list;
   gh issue list; git worktree list; df de C: y D: (bajo 5 GB liberar; bajo 3 GB parar); hora del servidor. Lee
   tasks/BLOQUE_ARRANQUE_S218.md (rama loop/activo), la entrada S217 de tasks/LOOP_OBJETIVOS.md §6 y
   D:\vrp-trabajo\temporales\s217\s217_nota_viva.md.

2. Trabajo, en orden:
   a. #1278: si no quedó MERGED, termina con D:\vrp-trabajo\temporales\s190\mergear_verdes.sh 1278 como tarea de la
      sesión y quita D:\vrp-trabajo\worktrees\s195m-1278. Comprueba en el tablero publicado que Chillán muestra el
      día de VIIRS del 26-nov al 2-dic.
   b. #1279 (saturación): lee D:\vrp-trabajo\temporales\s217\verif_1279\VEREDICTO.md (si no existe, relanza un
      verificador limpio Sonnet effort high con mutaciones). Con APROBAR, mergea con uno.sh (versión siguiente, «cambia
      valores publicados, sólo hacia adelante»). Después reprocesa la historia de las pasadas VIIRS 375 con I04
      saturada de los 11 Tier A (cuéntalas primero en toda la historia de la vía) con el mismo camino que #1278
      (reproc-historia-via.yml desde una rama de corrida, PR con inventario y 0 records no saturados cambiados), y
      comprueba Chillán 3-dic 19:42 en el tablero (~116,7 MW).
   c. Pedido de Nicolás del 2026-12-10: AUDITORÍA PROFUNDA de errores como el de la saturación en todo el código:
      lectura de insumos (escala, offset, fill, valores especiales, flags de calidad y saturación, unidades, bandas,
      geolocalización, ángulos) en los lectores de MODIS (MxD021KM, MxD03), VIIRS 375 y 750 (L1B NASA, NRT y
      Standard), Sentinel-2 y Landsat (capa SWIR). Lee primero GUIA_MAESTRA_AUDITORIAS.md del workspace (cobertura
      primero, verificador con contexto limpio, línea base roja). Diseña un instrumento que compare, gránulo a
      gránulo, lo que leemos contra la documentación oficial y contra una segunda fuente (p. ej. SDR de NOAA en NODD
      para VIIRS), y vale también como ronda 15 de Codex si conviene. Plan escrito antes de lanzar auditores.
   d. Pedido de Nicolás: reprocesar los datos de día faltantes. Los 11 Tier A ya tienen día de VIIRS desde el 26-nov
      (#1278); falta decidir el día para los 42 preliminares (sombra_34.yaml tiene el día apagado: decisión 5 del
      §b). Explícale a Nicolás qué pasó con los reprocesos de los otros volcanes (los 42 corren sólo de noche por
      diseño; historia_34 completa de noche) y mide qué ganaría el día antes de encender.
   e. Lunes 14-dic: auto-audit semanal (primera con día de VIIRS y con el piso de #1257) y latencia de día con el NRT
      cada hora (repetir D:\vrp-trabajo\temporales\s216\latencia\). Domingo 13-dic 20:43 UTC o lunes: primera corrida
      del barrido con los 42 (#1215) y el corte de #1217.
   f. Seguimientos: prueba que vigile atribuciones y licencias (#1276 H11); comparacion_via_k.py con el día de VIIRS;
      vigilancia que salte la entrada mal escrita con aviso en vez de caer (decidir); 3 V750 de Chillán sobre MIROVA.
   g. Llevar a Nicolás el §b (titularidad, permiso de Coppola con correo redactado, token de cron-job.org, pagefile).

3. Reglas duras: A45; merges con uno.sh en serie como tarea de la sesión con timeout grande, nunca nohup ni `&`;
   nada de git stash; git add por archivo; nunca experiments/_s176_codex/; temporales y worktrees en D:, un worktree
   por agente, sparse con MSYS_NO_PATHCONV=1; números sólo de scripts; verificador limpio en otro modelo con
   mutaciones en todo PR que toque pipeline, evaluador, tablero o workflows; listas de pruebas por grep: abortar si
   quedan vacías; en todo brief: «nunca mates un proceso que no lanzaste» y «no dejes monitores vivos al terminar»; no
   borrar D:\vrp-trabajo\temporales\s215\r12\, s216\r13\ ni s217\r14\ (maquinaria de Codex); no borrar la rama
   s217-reproc-dia-corrida ni el tag s217-reproc-dia-codigo; nunca gh run rerun --failed en un deploy de Pages; nunca
   cerrar el turno con trabajo pendiente sin una tarea viva que despierte a la sesión; nota viva propia en
   D:\vrp-trabajo\temporales\s218\. Cuida la memoria del computador: archiva sesiones terminadas (con el sí de
   Nicolás) y no más de 3 agentes con pytest a la vez.

4. Si la sesión no alcanza: deja en la nota viva qué quedó a medias y cierra con /cierre al umbral con el prompt de S219
   (que también nazca como única coordinadora de primer nivel).
```
