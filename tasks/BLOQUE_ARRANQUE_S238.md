# Bloque de arranque S238 (escrito por S237, 2026-12-25)

S237 coordinó desde las 23:33 UTC del 2026-12-24 y cerró por contexto (550 mil).
Bitácora: `C:\vrp-trabajo\temporales\s237\NOTA_VIVA.md`. **Verificar todo antes de creerlo.**

## a. Todo en una pantalla

| Qué | Estado al escribir | Evidencia |
|---|---|---|
| main | ficha v1.372 | mergeados #1427 a #1437, menos #1438 en adelante |
| #1438 juzgadas (v1.373) y #1439 `data/experimental` (v1.374) | espera de merge corriendo en S237 (`cadena3.sh`) | heads 9df7515d4 y ecd8a8a62 |
| #1440, #1441, #1442: pasadas sin record y alarma de los 11 | borrador; esperan verificador final y CI | sesión `local_0f7a4cd9-d894-46dc-857f-616baf32777e`; informe `s237\informe_sin_record.md` |
| #1443: correo al turno | borrador; corrigiendo hallazgos, falta segunda verificación | sesión `local_03aa7b62-1260-4f03-b881-09305e131c91`; `s237\informe_vigilancia.md` |
| Variante NHI | criterio sellado en 8d9714b6e (rama `s237-variante`) antes de correr; bajando 1.871 tomas | sesión `local_0b5fdfe5-61f5-45b4-88e1-8cb399a02922`; `s237\informe_nhi.md` |
| Vista por volcán con todas las series | primera versión en rama `s237-series` (5e7bb7123), sin PR; capturas mostradas al dueño, sin respuesta aún | sesión `local_b69157a3-08ce-424a-9a07-9f21c269d268`; `s237\series\` |
| Octave | 1.853 escenas, 0 diferencias; desinstalado | #1432; respaldo `D:\claude\vrp-chile\vrp-trabajo\octave_s237` |
| D: ordenado | todo lo del proyecto en `D:\claude\vrp-chile`; mapa en su `LEEME.md` | `D:\X` pasó a `D:\claude\vrp-chile\X` |

**El estado se fijó con trabajo en curso:** la espera de merge y cuatro sesiones. Mirar los PR antes de tocar esas ramas.

## b. Cola, en orden

1. **#1438 y #1439:** comprobar el merge. Después cerrar #1399, #1401 y #1402 con el texto de `s237\informe_vigilancia.md`, punto 2, y medir el sitio sin `data/experimental/`.
2. **#1440 a #1442 y #1443:** al terminar sus sesiones, comprobar verificador sobre el commit final, poner ficha, CI, merge y lanzar a mano cada flujo nuevo o cambiado (incluida la vigilancia de cadencia).
3. **Codex, ronda 19** (pedida por el dueño el 2026-12-25). El cupo semanal se repone el 26-dic 22:48 UTC: preparar antes y lanzar al reponerse. Partida: `C:\vrp-trabajo\temporales\s235\codex_r18\TRASPASO_R18.md`. La copia está ahora en `D:\claude\vrp-chile\codex-vrp`: guiones, perfiles de `C:\Users\nmend\.codex` y lanzadores nuevos con esa ruta (los de rondas anteriores no se tocan). **Repetir la prueba del señuelo antes de lanzar: el aislamiento depende de rutas que cambiaron.** Candidatos a auditar: todo lo mergeado desde la base de la ronda 18, en especial #1430, #1431, #1437 y #1440 a #1443, y los 7 hallazgos vigentes de la 18.
4. **Vista por volcán:** esperar lo que diga el dueño sobre las capturas; su PR no está autorizado a mergearse sin que él la vea.
5. **NHI:** resultado de la variante (no cambia el visor aunque pase). Google Earth Engine sigue esperando que el dueño inicie sesión: `C:\vrp-trabajo\temporales\s231\nhi_gee\INSTRUCCIONES.md`.
6. **Auditoría semanal:** la banda MODIS por fecha cae con una sola pérdida ya aceptada (n = 15). s237-vigilancia prepara una propuesta; la decide el dueño.
7. Fuera de alcance hasta ahora: `sombra-34.yml`, `backfill-tier-a.yml` y `backfill-geometry.yml` suben con `-X theirs` sin validar; `data/cobertura` se mezcla como texto (`s237\verif_1430.md`). En la ficha nocturna, si falla la escena elegida no se prueba la otra (`s237\verif_1429.md`).
8. Pendientes anteriores de S236, sección b, punto 9.

## c. Aprobado por el dueño el 2026-12-25, con su alcance

- Mergear a medida los PR de estas decisiones, cada uno con verificador limpio y CI verde: juzgadas, `data/experimental`, pasadas sin record y alarma, correo al turno y resultado de la variante NHI. La vista por volcán NO está incluida.
- Correo al turno: 2 MW, uno por volcán cuando lo supera tras 7 días sin superarlo; primera etapa sólo para él, por GitHub.
- Límites de la variante NHI: 6 de 681, 2 de 131 y 1 de 149, desde el 2025-02-18.
- A45 sigue rigiendo: nada en `process_*.py`, `store.py` ni `mirova_equivalent.yaml` sin su sí.

## d. Decisiones que espera el dueño

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | Qué cambiar en la vista por volcán | Achicar los paneles NHI sin calor y pulir; el resto se ve bien |
| 2 | Banda MODIS de la auditoría semanal | Según la propuesta de s237-vigilancia |
| 3 | Actas 16 y 17 de Codex, hoy como propuestas | Aprobarlas tal como están en main |

Sólo él puede: iniciar sesión en Earth Engine; revocar el token de GitHub de `settings.json`; borrar `D:\codex-vrp-0ac5b898c` (autorizado, pero el control de seguridad rechaza la orden; ya se intentó tres veces); archivar S235 y S236.

## e. Hipótesis

- CONFIRMADO: el paso nuevo del NRT corre y no perdió pasadas (11 agregadas, 0 perdidas) con otro barrido subiendo a la vez. No se dio aún un choque real sobre el mismo volcán.
- CONFIRMADO: el paso a Standard sólo corrió en modo de ensayo; su subida nueva se verá en el cron del miércoles.
- SOSPECHA: 7 de las 9 pasadas de la alarma de los 11 son de borde de franja.

## f. Lecciones

1. `os.walk` de Python 3.12 entra en los enlaces de carpeta (junction): excluirlos antes de borrar. No hubo daño porque los destinos ya no existían.
2. «Existe en git» no es «está respaldado»: comparar contra los objetos alcanzables desde el remoto, no contra cualquier objeto local.
3. Un merge puede fallar con «Base branch was modified» si un robot sube a la vez: reintentar el mismo sha.
4. Una prueba que compara contra un original necesita romper el original a propósito para saber que ve errores.
5. Verificar las cifras de una propuesta antes de correrla: un defecto en los controles movía los umbrales ya aprobados.

## g. Prompt para S238

El de la sesión que abrió S237. Si no llegó a abrirse: leer este bloque, comprobarlo contra el remoto y seguir la sección b en orden, en el primer nivel (`detach_session("self")` si hace falta).
Reglas: A45, A47, `git add` por archivo, ficha al mergear (`C:\vrp-trabajo\temporales\s236\ficha.py`, `mergear.sh`; con reintento, `C:\vrp-trabajo\temporales\s237\cadena3.sh`), verificador limpio en otro modelo, lanzar a mano cada flujo cambiado, medir el sitio. Agentes: `C:\vrp-trabajo\temporales\s236\REGLAS_AGENTES.md`. No tocar `s228-diahist` ni los archivos sin seguimiento de la raíz. Cierra hacia 300 o 400 mil tokens.
