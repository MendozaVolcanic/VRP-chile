# Bloque de arranque S237 (escrito por S236, 2026-12-24)

S236 coordinó desde las 19:04 UTC del 2026-12-24 y cerró por contexto (600 mil).
Bitácora: `C:\vrp-trabajo\temporales\s236\NOTA_VIVA.md`. Decisiones aprobadas, con su alcance: `C:\vrp-trabajo\temporales\s236\DECISIONES_APROBADAS.md`. **Verificar todo antes de creerlo.**

## a. Todo en una pantalla

| Qué | Estado al escribir (23:35 UTC) | Evidencia |
|---|---|---|
| main | ficha v1.361 | #1425 (v1.358), #1424 (v1.359), #1426 (v1.360), #1423 (v1.361) |
| #1423 en producción | NRT verde con el cambio | run 51683981650 |
| #1425 en producción | laboratorio verde, 12 series con `tomas_fallidas` vacío | run 51654133924. Falta ver una falla real |
| #1426 en producción | 319.713 records, 0 defectos nuevos | run 51671734510 |
| #1427, tarjeta bajo nube | verificado y corregido, ficha v1.362 puesta, visto en navegador con datos reales; espera CI. S236 dejó `mergear.sh` corriendo | head 20bc4890f |
| #1428, nueve pruebas de la ronda 18 | borrador, sólo pruebas; falta ficha y merge | head c532f2239 |
| #1429, ficha nocturna de Villarrica | borrador; falta verificador limpio, ficha y merge | head 8969392a6; informe en `s236\informe_ficha_nocturna.md`. De 320 tomas publicadas, 157 comprobadas completas y 163 SIN DATO |
| Publicación con dos escritores | agente de S236 terminando; rama `s236-dos-escritores` | informe en `s236\informe_dos_escritores.md` |
| Aviso de pasadas perdidas | agente de S236 terminando; rama `s236-aviso-perdidas` | informe en `s236\informe_aviso_perdidas.md` |
| Avisos abiertos | #1399, #1401, #1402: diurnas de Chillán, límite aceptado; falta anotarlo y cerrarlos | decisión 4 |

**El estado se fijó con trabajo en curso:** la espera de merge de #1427 y tres agentes. Mirar los PR abiertos antes de tocar esas ramas.

## b. Cola, en orden sugerido

1. **#1427:** comprobar el merge y medir el sitio (Copahue y otro cubierto; tarjeta, detalle y mosaico iguales).
2. **#1429, dos escritores y aviso de perdidas:** verificador limpio en otro modelo para cada uno, ficha, CI, merge, y lanzar a mano una vez cada flujo cambiado. «Dos escritores» toca la publicación del NRT cada hora: es el de más riesgo.
3. **#1428:** ficha y merge.
4. **Octave:** repetir la comparación del port de producción (`pipeline/mirova_v750_codigo.py`) contra el código original de MIROVA, ampliando a casos que no existían en S159, S162 y S165 (escenas de día, VIIRS 375, MODIS, fondo 0, dos o más focos, la grilla de los preliminares). Guardar entradas y salidas para que la prueba quede repetible sin Octave. Partida: `experiments/_s159/o1/` y `experiments/_s162_v375/`. Octave 11.3: `C:\Users\nmend\AppData\Local\Programs\GNU Octave\Octave-11.3.0`. Sólo después, desinstalar.
5. **Limpieza:** ver sección d.
6. **Decisiones aprobadas sin empezar** (números de `DECISIONES_APROBADAS.md`):
   - 2: medir cuántos avisos al turno daría cada umbral; el umbral lo elige el dueño.
   - 3: la auditoría semanal avisa por paridad pasada a pasada, de noche, tabla sola: sobre 17 (VIIRS 375), 14 (VIIRS 750) y 7 (MODIS).
   - 4: anotar como límite las diurnas de Chillán y las 5 MODIS, y cerrar los tres avisos con esa nota.
   - 5: línea «Anoche» en el tablero.
   - 6: sacar de Pages los 34 JSON de abril, sin borrar datos (hoy se copian enteros en `pages-deploy.yml`; `podar_sitio_pages.py` sólo mira `data/_*/`); `CLAUDE.md` línea 56 a 48.334 de 48.360 filas.
   - 8: anotar pasadas ofrecidas sin record. La parte de `process_*.py` NO está aprobada: se presenta aparte (A45).
   - 10: alarma para los 11: medida en `s236\medir_alarma_11\`; llevar el número al dueño.
   - 11: guardar y mostrar en el visor NHI las tomas descartadas y las de `tomas_fallidas`, con su causa.
   - 13: límites de la ronda 18, al estado de hallazgos.
7. **Codex:** acta de la ronda 18 al repo (`C:\vrp-trabajo\temporales\s235\codex_r18\ACTA_CIERRE_AUDITORIA_CODEX_RONDA18_PROPUESTA.md`, sin rutas locales ni citas) y filas en `docs/ESTADO_HALLAZGOS_CODEX.md`. Actas 16 y 17 siguen pendientes. Ronda 19: el cupo semanal se repone el 26-dic 22:48 UTC.
8. **NHI:**
   - Google Earth Engine: guion listo y sin correr desde el 21-dic (`C:\vrp-trabajo\temporales\s231\nhi_gee\INSTRUCCIONES.md`). Necesita que el dueño inicie sesión; con su sesión abierta en el navegador se puede avanzar juntos.
   - Variante sin restricción: criterio en `experiments/_s234_variante_nhi/CRITERIO_SIN_RESTRICCION.md` (main). Sus umbrales los fija el dueño: proponer valores con datos.
   - Código del autor de la lámina: lo pide el dueño.
   - Worktree `swir-nhi`: 374 cambios sin commitear. Averiguar qué son y si conviene rescatarlos, sin tocarlos antes.
9. Pendientes anteriores: día histórico del 16-ene al 31-ago (no publicar todavía), destellos que deciden la posición (medir con criterio escrito antes), plantilla para otro observatorio y titular del código, correos a USGS y GitHub (los manda el dueño).

## c. Decisiones que espera el dueño

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | Umbral del aviso al turno | Elegirlo con la medición de la cola, punto 6 |
| 2 | Alarma de pasada no medida para los 11 | Según `medir_alarma_11` |
| 3 | Anotar pasadas sin record dentro de `process_*.py` (A45) | Presentar primero el diseño |
| 4 | Umbrales de la variante NHI sin restricción | Proponerlos con datos |
| 5 | Grupo B del inventario (unos 15 GB) | Revisar por ítem; no borrar en bloque |

## d. Limpieza: alcance de lo aprobado

Aprobado por Nicolás el 2026-12-24: desinstalar Octave después de una nueva comparación, y borrar lo propuesto por S236 (el **grupo A** de `C:\vrp-trabajo\temporales\s236\INVENTARIO_LIMPIEZA.md`) con esta condición por ítem: que no afecte el trabajo futuro, o que se pueda replicar, o que ya no se vaya a usar.
- El inventario comprobó las copias de git por MUESTRA (hasta 4 archivos por carpeta). Antes de borrar cada una, comparar todos sus archivos contra git; la que no calce se queda.
- Los grupos B y C no están aprobados.
- Borrar con rutas absolutas literales. Un `rm` con variable lo detiene la comprobación de seguridad.
- Ya borrados: los 14 HDF de `s234\modis_diurno\l1b`; sus nombres quedaron en `l1b_lista_borrada_s236.txt`.
- Al fijar esto C: mostraba 47 GB libres y una hora antes 19: S236 no borró esa diferencia. Comprobar qué sigue existiendo.
- También se pueden borrar las copias de trabajo de S236: `sitio_local`, `cdn`, `verif_*`, después de los merges.

## e. Hipótesis

- CONFIRMADO: el rótulo «cubierto» con datos reales marcó 32 de 53 volcanes el 24-dic; el modelo es regional y el umbral de 80 % se midió con ERA5, no con este modelo.
- CONFIRMADO: en `run_pipeline.py`, si algo corta a mitad del procesamiento (no un 401), una plataforma con incidencia y sin fallas puede borrar una pasada pendiente. Gravedad baja, anotado como límite en v1.361.
- SOSPECHA: las 12 tomas NHI de 2026 nunca leídas fallaron en la carga histórica.
- SOSPECHA: Terra del 2026-08-01 03:00 miraba inclinado por una maniobra.

## f. Cerrado, no rehacer

- Ronda 18 de Codex completa: 30 hallazgos, 26 confirmados, 4 en parte, 0 refutados.
- Auditorías de datos, paridad y tablero de S235. El control semanal ya corre solo.
- Falla de vista «46 Sin anomalía» del 24-dic: era el guion de S236, que entregaba la respuesta anual de nubes; no era la página.

## g. Lecciones

1. Un verificador limpio encontró defectos de diseño en 4 de 4 PR propios que ya tenían pruebas y mutaciones. El más grave: un control semanal que daba verde con NaN y con un satélite entero borrado. Un control se siembra sobre datos reales, no sólo sintéticos.
2. Una excusa por «causa conocida» necesita tope: sin él, una falla masiva se disfraza de caso conocido.
3. El detalle y la tarjeta deben decidir con el mismo conjunto de pasadas.
4. El modo automático bloquea dejar merges en espera sin el sí explícito del dueño para ese PR: pedirlo temprano y agrupado.
5. Para mirar el tablero sin red: datos de git local, librerías en copia y sólo la consulta de nubes real (`C:\vrp-trabajo\temporales\s236\ver_nube2.py`).

## h. Prompt para S237

```
Eres S237, coordinadora del loop de VRP Chile y única dueña, en el primer nivel (get_session self; si no, detach_session self).
1. Lee tasks/BLOQUE_ARRANQUE_S237.md (rama loop/activo) y C:\vrp-trabajo\temporales\s236\DECISIONES_APROBADAS.md. Comprueba contra el remoto: ficha de main, PR abiertos, NRT, sombra, disco y worktrees.
2. Sigue la cola de la sección b en orden. Las decisiones de DECISIONES_APROBADAS.md están aprobadas con ese alcance; lo que no figura ahí, no.
3. Octave primero, desinstalar después; limpieza según la sección d.
Reglas: A45, A47, git add por archivo, ficha al mergear (C:\vrp-trabajo\temporales\s236\ficha.py y mergear.sh), verificador limpio en otro modelo, lanzar a mano cada flujo cambiado, medir el sitio. Para agentes: C:\vrp-trabajo\temporales\s236\REGLAS_AGENTES.md. No tocar s228-diahist ni swir-nhi ni los archivos sin seguimiento de la raíz. Español de Chile, sin guiones largos ni la palabra vetada para máximos, rutas absolutas, repo público sin citas del dueño ni contactos externos.
Bitácora: C:\vrp-trabajo\temporales\s237\NOTA_VIVA.md. Cierra hacia 300 o 400 mil tokens.
Si no alcanza: cerrar lo que esté a medio mergear, anotar y pasar el resto al bloque siguiente.
```
