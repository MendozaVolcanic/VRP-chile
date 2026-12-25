# Bloque de arranque S240 (escrito por S239, 2026-12-25)

S239 coordinó desde las 09:05 hasta las 18:45 UTC del 2026-12-25 y cerró por contexto (unos 610 mil).
Bitácora: `C:\vrp-trabajo\temporales\s239\NOTA_VIVA.md`. **Verificar todo antes de creerlo.**

## a. Todo en una pantalla

| Qué | Estado al escribir (18:42 UTC) | Evidencia |
|---|---|---|
| main | ficha v1.393, pruebas en verde en `852e44cca` | mergeados #1453, #1455, #1456, #1457, #1458 y #1459 |
| Historia de los 10 preliminares, tanda 8 | corriendo en GitHub: Socompa, Maipo, Fui, Puntiagudo, Hornopirén | run 51823305836, 165 trozos |
| Historia, tanda 9 | en cola, parte sola: Apagado-Hualaihué, Yanteles, Lautaro, Reclus, Monte Burney | run 51823334139 |
| Relleno 3 a 13-nov de esos 10 | hechos Socompa, Maipo, Fui, Puntiagudo y Hornopirén; faltan 5 | `s239\relleno.sh`, proceso separado (pid 22480), registro `s239\relleno.log` |
| Textos repetidos del tablero | sesión hija aplicando la lista aprobada; sin PR | `local_55ae45bf-653d-423a-87db-40ddefa326f8`, worktree `s239-textos` (28 archivos sin commitear: está trabajando); lista en `s239\REPETICIONES_TABLERO.md`; informe en `s239\informe_textos.md` |
| Botón TIF | aprobado, sin empezar | repo `MendozaVolcanic/vrp-chile-geotiff`, su recolector verde a las 11:08 UTC; 0 enlaces en `frontend/` |
| Codex, ronda 19 | preparada, sin lanzar | `local_b234ab14-7613-42dd-a240-4d7241a892db`; alarma 26-dic 20:07 de Chile |
| NRT | verde a las 18:10 UTC | |
| Disco | **C: 7,8 GB libres** (21 a las 13:45); D: 16 GB | `pagefile.sys` ocupa 23,5 GB y usa 2,2 (medido 18:50 UTC) |

**El estado se fijó con trabajo en curso:** las dos tandas, el relleno y la sesión de textos.

## b. Cola, en orden

1. **Disco:** medir C: al partir. Bajo 3 GB, detener lo local. Reiniciar el PC recupera el `pagefile`, pero corta el relleno y la sesión de textos.
   **Limpieza pedida por el dueño el 2026-12-25:** buscar lo guardado que ya no se usará. Partir del inventario `s236\INVENTARIO_LIMPIEZA.md` (A: sin pérdida; B: dudoso, unos 15 GB; C: conservar) y ver qué del A sigue en disco. Lo más grande medido en `C:\vrp-trabajo\temporales\`: s225 1,6 GB; s229, s226 y s228 unos 0,6 cada uno; s162_v375 0,24. Antes de proponer cada ítem: `git grep` de la ruta, qué contiene y si se puede volver a obtener. Presentar la lista con tamaños y esperar su sí antes de borrar; nada que sea dato crudo o irreemplazable. Ojo con los enlaces de carpeta.
2. **Sesión de textos:** avisarle el relevo. Al tener verificador en APROBAR sobre el sha final y CI verde: ficha, merge y mirar el sitio (tarjetas, línea «Anoche», mosaico). El dueño aprobó la lista completa, con las 14 filas marcadas D.
3. **Botón TIF** junto al KMZ de cada pasada. Los archivos están en Releases del repo aparte, una por volcán, últimos 45 días, nombre `<Volcan>_<AAAAMMDD>_<HHMM>_<SENSOR>.tif` en UTC; sólo los 11 con MIROVA. Comprobar que un enlace abre antes de mostrarlo: el recolector corre cada varias horas y la pasada más nueva puede no estar. Abrir un TIF de verdad: S239 no lo hizo. Hacerlo DESPUÉS de mergear los textos: tocan los mismos archivos.
4. **Historia de los 10.** Plan `docs/superpowers/plans/2026-11-13-historia-34-volcanos-via.md`, tareas 5 y 6; bitácora `experiments/_historia_34/TANDAS.md` (agregar piloto y tandas 8 y 9); worktree limpio `s239-historia`.
   - No despachar un tercer run del mismo flujo mientras la 9 espere: la desplazaría. Rojos: `gh run rerun <id> --failed`.
   - Bajar con `D:\claude\vrp-chile\vrp-trabajo\temporales\s187_tanda2\bajar_trozos.sh <run> <carpeta>` (C: tiene poco espacio: usar D:), unir con `unir_trozos.py`, exigir 626 días, 0 huecos y todo de la vía, ensayo, PR y `aplicar-reemplazo.yml` con tag `pre-historia-34-tanda8` y `9`.
   - `test_los_...` y los textos que dicen «los 32» pueden necesitar ajuste. Los artefactos vencen a los 30 días.
   - Al terminar el relleno, comprobar que los 10 parten el 2026-11-03 en `data/sombra_34/`.
5. **Codex 19:** si la alarma no suena, escribir «sigue» a su sesión después del 26-dic 22:48 UTC. Si un señuelo se lee, no se lanza y decide el dueño.
6. **Calor débil de Cordón Caulle** con Landsat térmico: ofrecido como lo siguiente; el dueño puso primero la historia.
7. **NRT con un merge en medio:** todavía no se ha visto en vivo. Hasta entonces, `s238\mergear.sh` sigue esperando. Al verlo, comprobar que «Commit updated data files» tarda segundos.
8. Pendientes anteriores: `BLOQUE_ARRANQUE_S237.md`, sección b, punto 9, salvo los destellos.

## c. Aprobado por el dueño el 2026-12-25

- #1455 (atrasos del NRT), ya en main.
- La historia de los 10 preliminares.
- La lista completa de textos repetidos y el botón TIF.
- La variante NHI sin restricción queda fuera y no se repite el contraste.
- A45 sigue rigiendo: nada en `process_*.py`, `store.py` ni `mirova_equivalent.yaml` sin su sí.

## d. Decisiones que espera el dueño

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | R17-03: retirar de `store.py` la suma opcional por píxel (A45) | Sí: está apagada, nadie la lee y encendida podría guardar 0 donde hay calor |
| 2 | Cuatro alertas diurnas de septiembre sólo por OCR | Dejarlas sin aceptar |
| 3 | Si la presentación traía otros gráficos además de la lámina de Villarrica | Pedirle la imagen; S239 sólo halló esa |

Sólo él puede: revocar el token de GitHub de `settings.json` (sigue ahí), iniciar sesión en Google Earth Engine (`C:\vrp-trabajo\temporales\s231\nhi_gee\INSTRUCCIONES.md`), borrar `D:\codex-vrp-0ac5b898c` y reiniciar el PC.

## e. Hipótesis y hallazgos

- CONFIRMADO: #1455. Dos corridas del NRT publicaron los 11, cada una sólo lo suyo. Copia superficial contra GitHub con #1458 en medio: antes 26.101 commits y 118.433 objetos; ahora 1 y 6.
- CONFIRMADO: con el código viejo, 26 volcanes de la sombra tardaron de 571 a 1.140 s en publicar tras los merges de hoy; antes, 15 s.
- CONFIRMADO: el código de hoy reproduce la historia. Osorno, marzo de 2025: 354 de 354 records iguales salvo campos de diagnóstico y fechas de proceso.
- CONFIRMADO: auditoría semanal de noche y día, VERDE. MODIS sin juzgar: 12 noches y 4 pasadas de día, mínimo 15.
- CONFIRMADO: un 401 de NASA en un solo archivo (MYD021KM 08:10) puso en rojo tres trabajos de `sombra-codigo-mirova` a las 11:49; el resto usó el mismo token sin falla.
- SOSPECHA: que ese 401 sea pasajero. Si se repite, mirar el token (vence 2027-01-22 según el healthcheck).
- SOSPECHA: la causa de las tres descargas fallidas de Maipo en la sombra diaria, sin leer.
- SOSPECHA: el tope del minigráfico que se monta sobre el rótulo en las tarjetas compactas puede ser anterior a S239.

## f. Ya cerrado, no rehacer

- Variante NHI: 0 marcadas en 830 controles y 4 tomas nuevas de 10 pedidas. No bajar el mínimo.
- El correo al turno, cancelado (#1443).
- 24 worktrees quitados hoy, todos subidos. Quedan `s228-diahist` (no tocar), `s239-historia`, `s239-textos` y `s239-textos-base` (de la sesión de textos).
- Sesiones archivadas: potencia, acta 17, escrituras y NHI.

## g. Lecciones (en memoria: `feedback_s239_lecciones.md`)

1. No escribir un veredicto antes de tenerlo: la fila de ficha se redacta después del verificador.
2. Un rótulo visible puede ser clave del código: buscar quién lo lee antes de cambiarlo.
3. Un verde sin datos que subir no prueba el flujo: mirar el registro del paso.
4. Si el control de una tanda de mutaciones falla, la tanda no vale.
5. En Git Bash, `git show ref:ruta` pide `MSYS_NO_PATHCONV=1`.

## h. Reglas para S240

Primer nivel, no anidada. Única que mergea. A45, A47, `git add` por archivo, ficha al mergear (`s236\ficha.py`; fila en `s238\fila_N.txt`, sha en `s238\headN`; `s238\subir_y_mergear.sh PR RAMA WORKTREE`, y `tras.sh` para encadenar), verificador limpio en otro modelo, medir el sitio. Lo pesado del PC, de a uno con `python C:/dev/turno_cpu/turno.py "VRP: que es" -- comando`. Agentes: `s236\REGLAS_AGENTES.md`. Las rutas cortas `sNNN\` son de `C:\vrp-trabajo\temporales\`. Repo público: nada de citas del dueño ni de contactos con MIROVA. Español de Chile con tú, sin guiones largos ni medios, sin la palabra vetada p-i-c-o, rutas absolutas en los mensajes al dueño. No tocar los archivos sin seguimiento de la raíz: son 12, los mismos desde antes de S238.

## i. Prompt para retomar

```
Título: S240 VRP Chile: coordinadora del loop
Eres S240, coordinadora del loop de VRP Chile y única que mergea. Comprueba con get_session("self") que estás en el primer nivel.
Lee tasks/BLOQUE_ARRANQUE_S240.md (rama loop/activo) y contrástalo con el remoto: ficha, PR, runs 51823305836 y 51823334139, NRT, disco.
Sigue la cola de la sección b, en orden. No preguntes cada paso; lo científico, legal y de publicación fuera de la sección c es del dueño.
Reglas: sección h. Bitácora C:\vrp-trabajo\temporales\s240\NOTA_VIVA.md. Cierra hacia 550 mil tokens.
```
