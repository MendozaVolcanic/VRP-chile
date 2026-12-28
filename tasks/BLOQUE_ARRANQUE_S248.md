# Bloque de arranque S248 (escrito por S247, 2026-12-28 15:30 UTC)

S247 coordinó el 28-dic de 13:22 a 15:30 UTC y cerró por contexto. Bitácora con horas: `C:\vrp-trabajo\temporales\s247\NOTA_VIVA.md`.
**Verificar todo antes de creerlo.** Las rutas cortas son de `C:\vrp-trabajo\temporales\`.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| main | ficha v1.444, NRT 15:10 verde | `d8bd4eed4` |
| Zoom, 5 pantallas y Nicanor | **en main y vistos en el sitio** | PR 1519; `s247\vivo_zoom.py`, `vivo_rota.py`, `nic.py` |
| Archivo para la base de OVDAS | **publicado y comprobado** (4 CSV con su sha256, 53 volcanes, sin claves repetidas) | PR 1520, v1.443; `https://mendozavolcanic.github.io/VRP-chile/data/ovdas/` |
| Cola del reproceso en GitHub | **en main, PAUSADA a propósito** (sección c) | PR 1521, v1.444; `cola-historia.yml` en `disabled_manually` |
| **Causa de los fallos VIIRS de día** | **hallada**: MIROVA traza los triángulos de la interpolación en grados y nosotros en metros. Falta medir en grande | `s247\viirs_grados.py`, `s247\f3_viirs\INFORME.md` |
| **MODIS: filas repetidas** | la imagen de MIROVA dice que de noche conserva la copia del barrido anterior | `s247\f2_imagen\INFORME.md` |
| **MODIS: fondo** | el fondo del `.m` no es el de MIROVA en MODIS (agente Fable, sin terminar) | `s247\f4_mirada\NOTA.md` |
| Prueba grande VIIRS (1.232 pasadas) | corriendo en GitHub | run 52324850508 |
| Recortes MODIS (216 pasadas) | corriendo en GitHub | run 52324957630 |
| Grupo a de 2024 (12 volcanes) | **terminado y bajado**, 252 de 252, sin rojos (`historia_atras\2024_a`); sin publicar | run 52168601576 |

## b. Cola, en orden

1. **Leer las dos pruebas.** Bajarlas con `gh run download`. En el worktree `s247-probe-bowtie`:
   - VIIRS: `python experiments/_s247_triangulacion/evaluar.py CARPETA`. Usar el commit `c187af8e5`: el que se disparó (`f5c8e6ebc`) trae la lista `ya_vistas.json` incompleta. Los artifacts `rec-*` pesan; bajar sólo los `res-*`.
   - MODIS: `python experiments/_s247_bowtie_modis/evaluar.py CARPETA --controles`, y sólo si pasan, sin `--controles`. Antes de mirar potencias de día, correr la imagen: `f2_imagen\png.py` con la predicción `siguiente`.
   - Los dos preregistros están sellados: no cambiar la regla. Lo del fondo MODIS es otra hipótesis y pide su propio criterio antes de medir.
2. **Leer el informe de Fable** (`f4_mirada\INFORME.md`; si no está, `NOTA.md`): dice que en MODIS el fondo calza en 13 % de las pasadas contra 86 % en VIIRS 375, y que Aqua NRT difiere del Standard en 25 de 39 noches. `f3_viirs` ya terminó.
3. **Si VIIRS cumple:** verificador limpio en otro modelo, tag `pre-s248-triangulos`, el sí de Nicolás (A45), y el cambio en `remuestrear_grilla` detrás de un flag con prueba antes. Después, decidir el reproceso de lo publicado: cambia
   potencias de toda la serie. Ojo con la prueba que compara el port con Octave y MATLAB, y con las grillas de la sombra y la guardia.
4. **Grupo a de 2024:** `s247\bajar_cola.sh` lo baja (relanzar una sola copia: sólo baja, no despacha). Armar y revisar como dice la sección b.4 de `tasks/BLOQUE_ARRANQUE_S247.md`, comparar con `s247\cmp_grupo.py`. **Antes de publicarlo, decidir
   con el punto 3**: está calculado con los triángulos en metros, igual que todo lo publicado.
5. **Reanudar la cola** cuando se decida el detector: `gh workflow enable cola-historia.yml`. **No correr** `s242\cadena_atras.sh` ni `s243\cadena_anio.sh`: duplicarían los despachos.
6. **30-dic: lectura sellada de la demora de MODIS de día**, por un agente limpio que no haya leído `s246\causas.txt`. S247 no lo abrió. No abrir antes `latencia_14dic_salida.txt` ni `latencia_salida.txt`.
7. **Programa que llena la base de OVDAS:** espera los datos de la sección d.
8. Siguen abiertos, sin cambios, los puntos 6, 7 y 8 de la sección b del bloque S247 (control semanal con 4 defectos conocidos, menores y de arrastre). Se suma: `preliminares` y `vrp` de OVDAS leen también `historia_atras` cuando se publique.

## c. Aprobado por Nicolás

- 2026-12-28: dejar programado en GitHub el reproceso de la historia durante la semana. S247 lo dejó hecho y después lo pausó: lo que se procese con los triángulos en metros habría que rehacerlo.
- 2026-12-28: **mantener la cola en pausa** hasta decidir el cambio del detector.
- 2026-12-28: investigar la paridad de día con agentes y sesiones en paralelo, incluido Fable (`tasks/S247_PLAN_PARIDAD_DIA.md`).
- 2026-12-28: publicar el archivo para OVDAS (hecho).
- Siguen las aprobaciones de la sección c del bloque S247. A45 rige: ningún cambio del detector sin su sí.

## d. Decisiones y datos que espera el dueño

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | Cambiar los triángulos a grados en el detector | Sí, si la prueba grande cumple y el verificador confirma | 28-dic |
| 2 | Mantener la cola en pausa hasta decidir lo anterior | **RESUELTA: aprobado el 2026-12-28** | 28-dic |
| 3 | Publicar ya el grupo a de 2024 o recalcularlo | Esperar la decisión 1 | 28-dic |
| 4 | Captura de la tabla de OVDAS: base, columnas, si guardan ceros, hora UTC o de Chile | Una captura basta | 28-dic |
| 5 | PC de OVDAS siempre encendido, con internet y permiso de escritura | La clave la ponen ellos, nunca en el repo | 28-dic |
| 6 | Período en paralelo con el scraper | 30 días, con la regla de la sección d del bloque S247 | 28-dic |
| 7 | Quién recibe los avisos; titular y suplente | Definirlo antes de apagar el scraper | 28-dic |
| 8 | Si la presentación traía otros gráficos | Pedirle la imagen | 25-dic |

Sólo él puede: renovar el permiso de NASA antes del 15-ene (vence el 2027-01-22), revocar el token de GitHub de `settings.json`, borrar en cron-job.org el despacho de la sombra de los 11 e iniciar sesión en Google Earth Engine.
Ya tiene el texto y el gráfico para su grupo: `s247\paridad_mirova_noche.png`.

## e. Hallazgos e hipótesis

- CONFIRMADO en 20 recortes de Chillán de día: con grados aparecen 6 de 6 alertas perdidas, siguen calladas 8 de 8, y 19 de 20 dan la cifra de MIROVA (diferencias de 0,01 MW, una de 0,06). La otra (17-oct 17:42) queda a 0,14 % del umbral. Dos agentes
  llegaron a lo mismo por separado. El estiramiento contrario no recupera las dos alertas probadas.
- CONFIRMADO por un agente, sin verificador (`f3_viirs`, terminado): en un GeoTIFF de MIROVA (Villarrica 19-sep, V750) 99,4 % de las celdas son iguales con grados y 59,3 % con metros. En 26 alertas calzan 21 con grados, 9 con metros y a lo más 15 con 32
  triangulaciones al azar. Sin explicar: V375 sobre 50 MW y las 14 pasadas que publicamos con MIROVA en 0 (están en la prueba grande).
- CONFIRMADO por un agente, sin verificador: `anterior` gana en 157 de 157 miniaturas nocturnas sobre 35 grados; los GeoTIFF de Terra dan 94 % de celdas idénticas con la regla por latitud y 15 % con la nuestra.
- CONFIRMADO: MODIS de noche da 1,22 sobre 50 grados (n 27) y entre 0,97 y 1,04 bajo eso; VIIRS da 1,00 en todo ángulo.
- Frente de Fable TERMINADO (`f4_mirada\INFORME.md`), sin verificador. MODIS de noche contra el archivo público de MIROVA de 2025: con las mismas celdas, la radiancia caliente coincide en 121 de 174 pasadas y el fondo sólo en 16 de esas 121
  (VIIRS 375: 970 de 1.125). Prueba que decide: rehacer 120 a 255 grillas MODIS de 2025 y buscar la regla que reproduce `Tot_Lmir_bk`, eligiendo en meses impares y juzgando en pares. Aqua rápida difiere de la definitiva en 25 de 39 noches y 7 de 11 días.
  Su diferencia entre SNPP y NOAA-20 se midió con los triángulos en metros: repetirla con grados.
- SOSPECHA: de día MODIS conserva la otra copia (2 pasadas). MODIS usa otro fondo (media del anillo). La banda 32 en vez de la 31 (D20). V375 sobre 50 MW da 1,23 (n 5).
- Con datos de NOAA corregidos, 4 pasadas V750 oblicuas empeoran con grados: mirarlas en la prueba grande.

## f. Cerrado, no rehacer

- «De día la causa es desconocida» (D39) queda superado para VIIRS si la prueba grande cumple: corregir D39 en el mismo PR.
- Bajar el umbral diurno: recupera 3 y enciende 8. Reflejo: 23 a 130 grados. Geolocalización VIIRS: 3 a 9 m. Rápido contra definitivo en VIIRS: iguales en 110 de 110 pares de noviembre y diciembre.
- Inventario de 100 y tantas pruebas, con el detector de cada una: `s247\f5_inventario\INFORME.md`.

## g. Lecciones

1. Preguntarle a la salida cruda del otro (su GeoTIFF, su imagen) qué hace vale más que ajustar parámetros: dio el método en una hora. REGLA GENERAL.
2. Una razón que calza en la mediana puede esconder una mezcla de calces exactos y saltos: mirar la fracción que calza al centésimo. REGLA GENERAL.
3. Una descarga que ya se tiene en disco responde antes que una nueva: los 20 recortes de S232 bastaron. REGLA GENERAL.
4. Un flujo que corre solo tiene que avisar en un issue si se detiene; el vigilante de reprocesos mira sólo la corrida más nueva.
5. `git add` en un worktree disperso deja afuera en silencio las rutas nuevas: usar `--sparse` y leer `git show --stat`.

Qué trabó: conflicto de merge en `scripts/README.md` entre dos PR propios; cortes de red de GitHub; la CI tarda 28 minutos.

## h. Reglas para S248

Las de la sección h del bloque S247. Agentes con `s247\REGLAS_FRENTES.md`. Worktrees de S247: `s247-probe-bowtie` se conserva; `s246-zoom`, `s247-cola` y `s247-ovdas` (1,0 GB en total) están subidos y fusionados y se pueden quitar con el sí de Nicolás.

## i. Prompt para retomar

```
Título: S248 VRP Chile: coordinadora del loop
Eres S248, coordinadora del loop de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Lo primero: comprueba con get_session("self") que estás en el primer nivel; si no, sepárate con detach_session("self").
Lee C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\tasks\BLOQUE_ARRANQUE_S248.md (rama loop/activo) y contrástalo con el remoto: ficha v1.444, runs 52324850508 y 52324957630, NRT, disco.
Sigue la cola de la sección b, en orden: leer las dos pruebas de paridad con su regla ya escrita, informe de Fable, verificador limpio, y llevarle a Nicolás la decisión de cambiar los triángulos a grados. No cambies el detector sin su sí (A45).
Listo cuando: las dos pruebas estén leídas y verificadas, la decisión esté tomada, el grupo a de 2024 tenga destino y la cola esté reanudada.
Reglas: sección h. Bitácora C:\vrp-trabajo\temporales\s248\NOTA_VIVA.md. Cierra hacia 550 mil tokens; si no alcanza, deja el bloque S249.
Al empezar, recuérdale a Nicolás el token de GitHub de settings.json.
```
