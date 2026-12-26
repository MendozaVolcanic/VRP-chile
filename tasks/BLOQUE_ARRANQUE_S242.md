# Bloque de arranque S242 (escrito por S241, 2026-12-26)

S241 coordinó desde el 2026-12-26 17:45 hasta las 23:20 UTC y cerró por contexto (unos 560 mil). Bitácora: `C:\vrp-trabajo\temporales\s241\NOTA_VIVA.md`
(las horas entre 18:15 y 19:45 están corridas hasta 40 minutos; valen las que dicen `date -u` en este bloque). **Verificar todo antes de creerlo.**

## a. Todo en una pantalla

| Qué | Estado (23:08 UTC) | Evidencia |
|---|---|---|
| main | ficha v1.411, suite completa verde | `39c3aeb3e`, run de Tests 51999647330 |
| Paso 0, Chillán 101,8 MW | hecho: el calor es real | D38 y `experiments/_s241_chillan_dos_bandas/` |
| Grupo A (A1 a A7) | hecho, visto en el sitio en 6 páginas | PR 1475; CSV de Chillán con 8.232 filas |
| Grupo B (B1 a B4) | hecho | PR 1480; `aviso-protegidas.yml` corrió a mano en verde, 0 sin publicar |
| Grupo C (C1 a C3) | hecho; tags `pre-s241-archivos-sin-uso` y `pre-s241-datos-archivados` | PR 1481 y 1478 |
| NRT con copia chica (C1) | confirmado con pasadas nuevas | corrida de las 21:00 UTC: 2 nuevas en Chaitén, 0 perdidas en los 11; copia de 3 a 31 s contra 65 a 92 |
| NHI y sectores colgados de `sombra-34` | NHI ya partió solo tras ella | `workflow_run` del 2026-12-26 19:55 UTC, verde |
| Tanda 9 de la historia | **bajada, sin unir ni publicar** | run 51823334139 verde; 165 de 165 en `D:\claude\vrp-chile\vrp-trabajo\temporales\historia_34\tanda9` |
| Prospectiva S220 (umbral más sensible) | cerrada sin analizar | `experiments/_s220_lab_swir/CIERRE_S241.md` |
| Codex, ronda 19 | su alarma era a las 23:07 UTC; a las 23:10 no se le veía turno nuevo | `local_b234ab14-7613-42dd-a240-4d7241a892db` |
| Disco | C: 24 GB, D: 13 GB | |

**Nada de S241 queda corriendo.** PR abierto: sólo 913, borrador viejo.

## b. Cola, en orden

1. **Tanda 9** (Apagado-Hualaihué, Yanteles, Lautaro, Reclus, Monte Burney). En el worktree `s239-historia`, rama nueva desde `origin/main`:
   `unir_trozos.py`, exigir 626 días y 0 huecos, revisar con `s240\ver8.py`, ensayo con `data/historia_34/` presente (0 nuevos en los antiguos, o no vale),
   PR y `aplicar-reemplazo.yml` con tag `pre-historia-34-tanda9` cuando `sombra-34` no corra. Parámetros del despacho: los de la tanda 8 en `s240\NOTA_VIVA.md`, 06:12 UTC. En `TANDAS.md`,
   anotar que la 8 y la 9 se aplicaron. Después medir los tamaños que dice `frontend/descarga_todo.js:86`. Aprobado por Nicolás el 2026-12-25.
2. **Codex 19:** avisarle que ahora informa a S242; si no partió, escribirle «sigue». Si un señuelo se lee, no se lanza y decide el dueño.
3. **27-dic, después de las 13:30 UTC:** ver que NHI, sectores y `aviso-protegidas.yml` partieron por `workflow_run` tras la corrida de las 11:01 UTC, y que el cron de la
   tarde de `sombra-34.yml` repitió sólo los volcanes que fallaron. Hoy falló uno, Lonquimay: comprobar que se recuperó.
4. **30-dic: lectura sellada de la demora de MODIS de día.** No abrir antes `latencia_14dic_salida.txt` ni `latencia_salida.txt`; la hace alguien que no los vio. S241 no los abrió.
5. **Copia chica en `sombra-34.yml`**, el flujo que más gasta. Es el mismo cambio de C1; falta trazar qué lee. Está dentro de lo aprobado como C1 sólo para el NRT: decirlo en el informe.
6. Reparos menores: si la página se redibuja mientras baja el CSV, el aviso de falla se pierde (A1); `cambio_detector.js` y `comparacion*.js` aún dicen «vía» y «K» (A4).
7. De arrastre: día histórico del 16-ene al 31-ago, sin publicar; plantilla para otro observatorio y titular del código; correos a USGS y GitHub, que manda el dueño; NRT con un merge en medio, sin ver en vivo.

## c. Aprobado por Nicolás

- 2026-12-26: paso 0 y grupos A, B y C (hechos), y cerrar la prospectiva S220 sin mirar resultados. El grupo D no: cada parte pide su aprobación.
- 2026-12-25: historia de los 10 preliminares.
- A45 sigue rigiendo.

## d. Decisiones que espera el dueño

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | Cuatro alertas diurnas de septiembre leídas sólo por OCR | No aceptarlas | 25-dic |
| 2 | Si la presentación traía otros gráficos además de la lámina de Villarrica | Pedirle la imagen | 25-dic |

Sólo él puede: revocar el token de GitHub de `settings.json` (sigue ahí, medido el 26-dic), borrar en cron-job.org el despacho de la sombra de los 11 (11:40 UTC, ya inofensivo), iniciar sesión en
Google Earth Engine, borrar `D:\codex-vrp-0ac5b898c`.

## e. Hipótesis y hallazgos

- CONFIRMADO: en la pasada del 2026-12-26 06:06 UTC el mismo píxel está caliente en ocho bandas. La onda corta predice en M13 un exceso de 4,1 a 5,9 y se midió 6,3: respalda el orden de magnitud, no la cifra.
- CONFIRMADO: en Chillán, VIIRS 375 sobre 750 de la misma pasada da 0,45 de mediana cerca de la vertical (n 60), 0,78 (n 36) y 1,15 de lado (n 50).
- SOSPECHA: VIIRS promedia a bordo tres muestras y la saturada se diluye sin bandera. Prueba posible: buscar lo mismo en otro foco muy caliente. No cambiar valores: MIROVA publica lo mismo.

## f. Ya cerrado, no rehacer

- Que los 101,8 MW fueran una lectura falsa de M13: descartado por las otras siete bandas.
- Prospectiva S220: reabrirla pide un preregistro nuevo, y la tanda 1 no debe mirarse para diseñarlo.

## g. Lecciones (memoria: `feedback_s241_lecciones.md`)

1. Apilar las ramas de un grupo y mergear sólo la de arriba: una CI de 23 minutos en vez de una por PR, y GitHub marca las demás como mergeadas.
2. La ficha pide cuatro columnas; `test_ficha_higiene_s223.py` y `test_tarjetas_dia_agua_nubes_s222.py` (palabra vetada, también con tilde) se corren antes de subir.
3. Leer el dato original antes de rotular un valor como dudoso: la sospecha iba al revés.
4. El verificador limpio encontró fallas reales en A2, A3 y A4 que las pruebas propias no veían.
5. Un vigilante estrenado antes de la primera corrida de su flujo da falsa alarma: lanzar el flujo a mano apenas se mergea.
6. Un 502 al crear un PR no prueba que no se creó: buscarlo por rama.

Qué trabó: C: llegó a 139 MB libres por descargas del dueño en `Downloads`, y un reinicio cortó agentes y esperas.

## h. Reglas para S242

Las de la sección h de `BLOQUE_ARRANQUE_S241.md`, con dos cambios: para mergear usar `s241\subir_y_mergear.sh PR RAMA WORKTREE` (acepta un solo check; sha en `s238\headN`), y las reglas de agentes son
`s241\REGLAS_AGENTES.md`, con `s241\wt.sh NOMBRE` para el worktree. Anotar horas sólo con `date -u`. Parar bajo 3 GB libres en C:.

## i. Prompt para retomar

```
Título: S242 VRP Chile: coordinadora del loop
Eres S242, coordinadora del loop de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Comprueba con get_session("self") que estás en el primer nivel; si no, sepárate.
Lee tasks/BLOQUE_ARRANQUE_S242.md (rama loop/activo) y contrástalo con el remoto: ficha, PR, NRT, disco.
Sigue la cola de la sección b, en orden. No preguntes cada paso; lo científico, legal y de publicación fuera de la sección c es del dueño.
Listo cuando: los 10 preliminares tengan historia en el sitio, los flujos recolgados estén comprobados y Codex 19 tenga acta o motivo.
Reglas: sección h. Bitácora C:\vrp-trabajo\temporales\s242\NOTA_VIVA.md. Cierra hacia 550 mil tokens.
```
