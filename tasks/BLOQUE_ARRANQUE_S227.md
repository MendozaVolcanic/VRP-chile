# Bloque de arranque S227 (escrito por S226, 2026-12-15 ~03:00 UTC)

S226 coordinó el loop como única dueña desde las 19:00 UTC del 14-dic hasta este cierre (umbral de contexto). Atendió
a las sesiones del congreso (S220 y r42) para la charla AT8.7 (martes 15-12, 10:00 de Chile), mergeó #1357 (v1.313),
dejó dos PR del tablero en borrador para después de la charla, recuperó 42 de 79 PDF de `documentacion/` y abrió dos
issues en repos hermanos. Bitácora completa: `D:\vrp-trabajo\temporales\s223\s223_nota_viva.md` (entradas S226).

**ESTADO FIJADO CON TRABAJO EN CURSO:** ningún subagente de S226 queda vivo. La sesión S224
(`local_b6c0f31a-ee94-42af-b832-a6a48fc8bad1`) figuraba «working» al cierre: archivarla cuando termine. Las sesiones
del congreso (S220 `local_5d15cc6d-a81e-46b4-bf65-378f493d45fe`, r42 `local_187122cc-2c51-49d9-a249-171604de6553`)
pueden seguir pidiendo cosas hasta la charla.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.313** | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| Mergeado S226 | #1357 v1.313 (19:28Z): cifras del lacolito sin sustento («707 km²» = π·15²; -40,582/-72,131 es centroide de TIF, no el lacolito) y censo SAA 90 días, marcados en línea | `C:\vrp-trabajo\temporales\s226\merge\uno_1357.log` |
| PR #1358 BORRADOR | descarga desde «Últimas 10 pasadas»: PNG por miniatura y KMZ de las marcadas con la escena NTI (gx:LatLonQuad) bajo los polígonos; verificador Sonnet aprobó, arreglos en e00456d94; 13 pruebas nuevas | worktree `C:\vrp-trabajo\worktrees\s226-miniaturas`, verificador en `C:\vrp-trabajo\temporales\s226\miniaturas\verificador\` |
| PR #1359 BORRADOR | gráfico del volcán sin series de MIROVA; «Volcán en el tiempo» en comparacion.html; enlace «Comparar con MIROVA →»; verificador aprobó, arreglos en cb621b010 | worktree `C:\vrp-trabajo\worktrees\s226-grafico-sin-mirova`, verificador en `C:\vrp-trabajo\temporales\s226\grafico\verificador\` |
| Audit semanal 14-dic | **VERDE**, sin issue; GitHub NO disparó el cron (lunes 09:00 UTC), lanzado a mano (run 49417298821); V375 99,0 %, V750 98,5 %, MODIS sin juzgar (6 noches) | commit 0430938a2 en main |
| PDF de documentacion/ | 42 de 79 de vuelta (21 copias sha1 idénticas + 21 bajados y comprobados por texto); `BIBLIOGRAPHY_SYNTHESIS.md` reconstruido (649 líneas, lectura del 13-dic 18:50 UTC); faltan 37 (22 abiertos con muro anti-robots, 15 cerrados) | `C:\vrp-trabajo\temporales\s226\pdfs\SIGUEN_FALTANDO.md` |
| Causa de la pérdida | CONFIRMADA por marcas de tiempo: docs/, documentacion/, experiments/ y scripts/ recreadas 03:39 UTC del 14-dic (reversión del sparse de un verificador de S223); sólo volvió el archivo seguido por git | nota viva |
| Issues hermanos | Mirova-v1#30 (celdas VRP>0 fuera del canal OCR; desde V31 «SKIP V31», 73 ≥1 MW); mirova-tif-archive#4 (README «~80 %» contra 88/82/27,5 %) | GitHub |
| Registro de credenciales | fila 7: el token USGS vive en tres repos (archivo fuera de git) | `C:\Users\nmend\OneDrive\Escritorio\claude\REGISTRO_CREDENCIALES.md` |
| Entregas al congreso | figura de cobertura 11/43/87; inventario de 45 funciones del tablero; r39 (13 preguntas) y r39b (grises separados L8/L9, Chillán abr-dic, interpolación, MIT, NASA, deriva de Aqua) | `C:\vrp-trabajo\temporales\s226\` (figura_cobertura_43, funciones_tablero, preguntas_r39, preguntas_r39b) |
| Worktrees | raíz + los dos de los PR en borrador | `git worktree list` |
| Disco | C: 23 GB, D: ~5 GB | `df -h` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Publicar el día como MIROVA (chip ☀ de cumbre 24 h en barra, tarjetas y mosaico) | sí / no | **sí, sólo cumbre** (41 de 50 diurnas de cumbre coinciden con MIROVA; lejanas 0 de 39); deshace en parte #1356; plan, 10 pruebas y fila v1.314 en `C:\vrp-trabajo\temporales\s226\preguntas_r39b\parte_3_4.md` |
| 2 | Arreglos de licencia MIT F1 a F5 (aviso en 3 traducciones de experiments/, LICENSE.txt en 5 carpetas de .m, exención de garantía completa, ficha nombra a Coppola y la MIT, README «Independent implementation») | aplicar / no | **aplicar** (texto exacto en `C:\vrp-trabajo\temporales\s226\preguntas_r39b\parte_interp_mit.md`) |
| 3 | Disparo externo del audit semanal en cron-job.org (lunes 09:00 UTC, mismo token `vrp-chile-cron-externo`) | lo agrega Nicolás / no | **sí**: GitHub no lo disparó el 14-dic |
| 4 | Bajar los 22 PDF abiertos bloqueados y los 15 cerrados | Nicolás los baja a Descargas / biblioteca SERNAGEOMIN | Nicolás con su navegador; la coordinadora los copia y comprueba |
| 5 | Pedidos del tablero tras la charla: (11) color de 24 h por anomalía de día (junto con 1); (12) mosaico con los órdenes de index; (13) CSV de todos los datos | orden | 12 y 13 son chicos; 11 va con 1 |
| 6 | Heredadas de S225 §b (validación alta resolución, rumbo del laboratorio, círculo Chillán 0,9 km, rótulo «SIN ANOMALÍA», Copahue por área) | | igual que S225 |

## c. Lo aprendido (memoria `feedback_s226_lecciones.md`)

- REGLA GENERAL: el cron de GitHub puede no dispararse en todo el día (audit-weekly del 14-dic): todo workflow con hora necesita disparo externo o vigilante que lo lance a mano.
- REGLA GENERAL: un sparse-checkout en cono que se aplica y se revierte borra para siempre los archivos ignorados de las carpetas que quedan fuera; antes de cualquier sparse, respaldar lo ignorado valioso.
- REGLA GENERAL: las transcripciones JSONL de Claude Code guardan el texto de cada Read: sirven para reconstruir un archivo perdido (BIBLIOGRAPHY_SYNTHESIS.md).
- Proyecto: desde el 2-dic los records VIIRS incluyen pasadas de día; todo banco o figura «nocturna» filtra por el Sol, no por sensor.
- Proyecto: «ninguna sobrevive a Holm» con p empíricos de 74 controles es inevitable (p mínimo 0,0033): no es un negativo.
- Proyecto: el «91 días» de NODD vale sólo para M13 y geolocalización 750 m; I4/I5 están desde 2021-23.
- Proyecto: una leyenda corta puede ser falsa para la mitad de los puntos («no publica en su página» contra Latest10NTI); medir antes de rotular.

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** el raspador Mirova-v1 sigue dejando fuera del OCR celdas con calor (desde V31 por cabecera de Dist.png); Mirova-v1#30.
- **CONFIRMADO:** LAADS tiene MODIS v7 completo y el pipeline usa 6.1 (CMR, 14-dic). Si 6.1 se retira: SIN DATO.
- **CONFIRMADO:** deriva de Aqua +45 min/año de noche y acelerándose (Láscar, Villarrica, Isluga; `C:\vrp-trabajo\temporales\s226\preguntas_r39b\t3_t4\`).
- **CONFIRMADO:** el «salar» en Láscar bajó con la vía: pasadas con píxeles a 18-35 km al W 3,1 % contra 5,7 % con K (`C:\vrp-trabajo\temporales\s226\salares\comparar_salida.txt`).
- **SOSPECHA:** MODIS en CMR cuenta de noche cerca del doble que la base (4-5 contra ~2): huellas de gránulo solapadas u órbitas vecinas; no medido.
- **SOSPECHA:** Aqua sin noches el 8 y 9-dic (el 4 a 6 ya estaba en CMR y MIROVA); causa sin ver.
- **SOSPECHA:** Laboratorio muestra «serie congelada» desde el 23-nov y 34 de 45 volcanes sin datos (inventario de funciones); no revisado.
- **ABIERTO (pedido de Nicolás, primera tarea de S227):** cuántas pasadas publicaba MIROVA por día (Latest10NTI guardadas, TIF archivados, tabla y OCR) contra lo disponible en CMR (promedio 17/día antes de los ceses, 9 hoy; `C:\vrp-trabajo\temporales\s226\rangos\`).

## e. Ya cerrado, no rehacer

- Causa de la pérdida de PDF: reversión del sparse de S223 (marcas de tiempo). En git sólo estuvo Steffke; sin OneDrive, sin Historial de archivos; 0 copias no idénticas por texto en 7.318 PDF.
- «35 h de falla en septiembre»: no se sostiene; el hueco es el 13-oct (`docs/AUDIT_S158_R2.md` l. 207).
- Chillán en la figura L9 no pierde noches (38/33 salen de los conteos; «solo cráter» saca 35 noches lejanas sin alerta de MIROVA).
- Licencia de MIROVA: MIT (OSF zm62w v1.0.0, Coppola); el repo la respeta en lo principal.
- 15-02-2025 no es límite de NASA (LAADS desde 2000/2002/2012/2018/2023).
- **CORREGIDO por S227 (2026-12-15):** la línea siguiente duplica MODIS (CMR trae las versiones 6.1 y 7 del mismo gránulo).
  Lo correcto: 12,6 pasadas en octubre (MODIS 4,3, VIIRS 8,3) y 7,1 en diciembre (1,6 y 5,5); MIROVA publicó 12,1 y 7,0 en sus
  Latest10NTI. Primera tarea CERRADA: `C:\vrp-trabajo\temporales\s227\pasadas\INFORME.md`.
- Pasadas por volcán y día (CMR): antes 17 (MODIS 9, VIIRS 8), hoy 9 (MODIS 4, VIIRS 5); base de noche 5-7 antes, 3-4 hoy.
- Audit semanal del 14-dic: VERDE.

## f. Prompt para S227

```
Eres S227, la coordinadora del loop de VRP Chile y la ÚNICA dueña, sesión de primer nivel (si naciste anidada:
mcp__ccd_session_mgmt__detach_session("self")). Español de Chile, sin guiones largos, rutas absolutas, nunca la
palabra retirada (memoria feedback_s222_no_decir_pico.md), nunca citas ni paráfrasis de Nicolás en git o GitHub.
Nicolás autoriza seguir sin preguntar cada paso (cierre a los 550 mil tokens). Antes de abrir sesiones, mira la
memoria virtual libre. date -u antes de anotar horas.

1. Verifica antes de creer: git fetch --prune; ficha de main (v1.313 al cierre de S226); gh pr list (#1358 y #1359
   en borrador); git worktree list; df -h de C: y D:; hora del servidor. Lee tasks/BLOQUE_ARRANQUE_S227.md (rama
   loop/activo) y las entradas S226 de D:\vrp-trabajo\temporales\s223\s223_nota_viva.md.
2. PRIMERA TAREA, pedida por Nicolás: ¿cuántas pasadas publicaba MIROVA por volcán y día? Revisa las Latest10NTI
   guardadas por Mirova-v1 (remoto MendozaVolcanic/Mirova-v1, monitoreo_satelital/imagenes_satelitales/<Volcán>/
   <fecha>/..._Latest.png; leer cada imagen da las últimas 10 pasadas que MIROVA mostraba), los TIF de
   MendozaVolcanic/mirova-tif-archive (un TIF por pasada publicada, hasta el 22-sep) y la tabla y el OCR. Cuenta
   pasadas distintas por volcán, sensor y día (antes y después del 2-nov) y compáralas con lo disponible en NASA
   (CMR: C:\vrp-trabajo\temporales\s226\rangos\cmr_pasadas.py, promedio 17/día antes y 9 hoy). Entrega a Nicolás
   promedio y rango por sensor, con fuente, y avisa a la sesión del congreso si la charla aún no ocurrió.
3. Atiende con prioridad a la sesión del congreso (S220 o r42) hasta la charla (martes 15-12 10:00 de Chile).
4. Después de las 13:00 UTC del 15-12: mergea #1358 y luego #1359, en serie (los dos tocan frontend/index.html):
   unir main, ficha al mergear (regla S185) con C:\vrp-trabajo\temporales\s226\merge\uno_doc.sh adaptado (worktree
   existente, guiones largos agregados <= quitados), CI verde, --match-head-commit; tras cada despliegue, medir que
   los .js no lleguen en 0 bytes. Quitar los worktrees al terminar.
5. Decisiones §b: plantéalas con recomendación cuando Nicolás escriba (día como MIROVA, MIT F1-F5, cron externo).
6. PDF: copia a documentacion/ los que Nicolás deje en Descargas (comprobar título y texto contra Biblioteca\texto).
7. Con fecha: 19-dic p3/p5 de swir_pcc_b10; 25-dic tanda 2 de umbrales; 30-dic preregistro MODIS de día (#1339).
8. Limpieza: archivar S224 cuando termine; borrar pix_*.npz de D:\vrp-trabajo\temporales\s224\limite_deteccion\
   tras la charla. No borrar ramas de corrida ni tags.
9. Reglas duras: A45; git add por archivo; nunca experiments/_s176_codex/; worktrees SPARSE con MSYS_NO_PATHCONV=1 y
   git -C; números sólo de scripts; verificador limpio en otro modelo en todo PR de pipeline, evaluador, tablero o
   workflows; filtrar noche por el Sol (VIIRS trae día desde el 2-dic).
10. Si la sesión no alcanza: bloque S228 en loop/activo, memoria y prompt.
```
