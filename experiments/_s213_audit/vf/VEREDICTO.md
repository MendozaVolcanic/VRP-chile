# VEREDICTO del verificador VF, frente F, auditoria S213

## Encabezado

- Fecha y hora del servidor: 2026-12-06 13:20 UTC (cabecera `Date` de la API de GitHub: 12:57:43 y 13:15:15 GMT; `date -u` local 13:20:09).
- Base medida: codigo en main e956bd92364a2f460b7097304c1cad1003b9fc8d (ficha v1.160); documentos del loop en fcca5106e906655bef75194ce1f3429c4a8586dd. Todo se leyo con `git show <commit>:<ruta>`; las instantaneas de D:\vrp-trabajo\temporales\s213-audit\main\ resultaron identicas a e956bd923 en los cuatro archivos que cotejé (vigilar_sombra_34.py, sombra-34.yml, barrido-huecos.yml, frontend/index.html; `diff` sin salida).
- Modelo: Sonnet 5.5 (claude-sonnet-5-5). Esfuerzo: lo fija y lo registra quien orquesta (el encargo lo da como high); no lo declaro yo.
- CARPETA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\vf\ ; temporal: D:\vrp-trabajo\temporales\s213-audit\vf\ (copia de los 42 JSON de la sombra en e956bd923, 20 MB, y salidas crudas de la API).
- caminos.md: escrito antes de abrir ningun archivo citado. sha256 del contenido al cierre (antes del pie): `f92476de73cdc01740d7e9bb136a455d1a8044cea555d7eb6e645a5303df59e3`, hora 2026-12-06 12:47:39 UTC. El pie con la hash se agrego despues (por eso el archivo completo da `2bedabf329147955c95b1034c3e063d61167f76ff46798233989913d379ffbd4`). No se volvio a editar.
- Llamadas a la API de GitHub: 2 de 8 (lista de corridas schedule de sombra-34.yml y una corrida suelta). Una bajada anonima de raw.githubusercontent.com (Antuco.json, con y sin If-None-Match). Sin NASA, sin pytest, sin commits, sin workflows despachados.
- NO miré: la carpeta del auditor (experiments\_s213_audit\f\), docs/PLAN_AUDITORIA_S213.md ni otras carpetas experiments\_s213_*; lo que hay dentro de cron-job.org (no se ve desde el repo); los artefactos `cobertura.json` de las corridas de la sombra (retencion 90 dias en Actions, no publicados); el navegador (el tablero se leyo, no se ejecuto con node; ver F-805); el costo real de parseo en un celular.

## En una pantalla

- Los 6 hallazgos del frente F se sostienen en lo que afirman (5 CONFIRMADO, 1 CONFIRMADO EN PARTE: F-801), pero ninguno tiene exposicion observada todavia: son riesgos latentes, no fallas medidas. Mi gravedad: F-801 2, F-803 2, F-804 1, F-805 2, F-806 2 (latente), F-807 1.
- F-801: `processed_utc` se reescribe en cada upgrade NRT a Standard (1.009 de 1.268 records escritos en 48 h tenian la pasada de mas de 48 h, mediana 3,2 dias) y el vigilante da OK aunque MODIS tenga 0 pasadas en los 42 volcanes el 4 y 5 de diciembre. Lo atenua `revisar_sombra.py` (control por sensor y dia, pero a nivel de job).
- F-804 es mas ancho que el titulo: tambien hay 825 records de la propia sombra (11-03 a 11-16) con el centro viejo en los 7 volcanes que S190 movio (VF-01).
- F-806 + F-805 + F-801 forman una cadena: un dia que sale de la ventana de 8 dias sin record no se recupera, no se marca en el tablero y el vigilante no lo ve (VF-02). En 32 dias no hubo ni una celda VIIRS vacia, asi que hoy no se ha usado esa cadena.
- Decisiones de Nicolas: F-803 (cron-job.org), F-806 (barrido de los 42, costo NASA y runner) y la reprocesada de SanPedro (F-804). F-801, F-805 y F-807 las puede arreglar el loop con PR (A39), sin A45.

## Instrumento: las dos preguntas, una vez por medicion

Para todas las mediciones de abajo: (1) si lo medido estuviera roto, la medicion lo veria porque cada script imprime su denominador y un control positivo que cambia (se indica en cada una); (2) si el instrumento estuviera muerto, el denominador impreso seria 0 y la salida se veria distinta. Todas las cifras de datos salen de los 42 JSON de data/sombra_34/ en e956bd923 (ventana 2026-11-03 a 2026-12-05, 8.769 records de la via del perfil sombra_34) o de data/historia_34/ en e956bd923.

## Veredictos por afirmacion

### F-801 (auditor: gravedad 2) | CONFIRMADO EN PARTE | mi gravedad 2

Afirmacion: la vigilancia de frescura de los 42 mide escrituras, no pasadas, y no separa sensores.

- Lo que se confirma. `scripts/vigilar_sombra_34.py:55-98` (identico en e956bd923 y en la instantanea): `ultimo_dato` toma el maximo de `processed_utc` (l. 74) de los records de la via del perfil, de cualquier sensor; `vigilar` (l. 96) lo compara con 48 h. `pipeline/store.py:568` escribe `processed_utc = now` al guardar cada record, y lo reescribe en el reemplazo NRT a Standard (l. 690-760). Medido: f801_frescura.py, salida f801_frescura_salida.txt: 1.268 records con `processed_utc` en las 48 h previas a la base; 1.009 de ellos con la pasada de mas de 48 h. f801_mecanismo_standard.py: esos 1.009 son todos `product_version=standard`, edad de la pasada minima 2,1, mediana 3,2, maxima 9,2 dias. Es decir, un volcan con el NRT sin pasadas nuevas pero con Standard llegando seguiria "fresco" 3 a 5 dias.
- Sin separar sensores, medido por otro camino: f801_modis_silencio.py (pasadas por dia y familia, suma de los 42): MODIS 46 el 3-dic, 0 el 4-dic y 0 el 5-dic; VIIRS 375/750 normal (119 a 132). El vigilante real, corrido sobre los datos de la base con ahora=2026-12-06T09:08:13Z (f801_vigilar_real_salida.txt), dice `OK: 42 volcanes`. Control positivo: la tabla distingue dias con y sin MODIS; el tablero de MODIS de los 42 estaba mudo dos dias y el vigilante no lo ve (es el hueco real de Aqua, conocido: tasks/BLOQUE_ARRANQUE_S213.md l.20 y l.72 en fcca5106e, no un defecto de la sombra).
- Lo que NO se confirma / atenua. (a) En el historial no hay exposicion: en 34 commits de Antuco y 34 de Parinacota (f801_historia_commits_salida.txt) la edad maxima de la ultima pasada de la via al momento de escribir fue 19,0 y 22,2 h; nunca paso de 48 h, porque VIIRS (NOAA-20 y NOAA-21, 375 y 750) sostiene el dato. (b) `scripts/revisar_sombra.py` (control 2, l. 36 a 39 del docstring) exige al menos un record de la via por dia y por sensor (MODIS, VIIRS 750, VIIRS 375) en cada corrida y deja el job rojo si falta, salvo prueba escrita de que no hubo pasada. Asi que "no separa sensores" vale para el vigilante de cron (vigilancia-sombra-34.yml), no para el sistema completo; pero esa revision es de job (rojo en Actions), no un issue.
- Ojo con la vara: la afirmacion habla de "los 42" y de `vigilar_sombra_34.py`; esa es la vara que use. No audite si alguien recibe aviso de un job rojo de la sombra (SIN DATO, ver SEGUIMIENTOS).
- Arreglo propuesto (sin implementar): que `ultimo_dato` use `datetime_utc` (hora de la pasada) y no `processed_utc`, y que informe aparte la ultima pasada por familia (MODIS, V750, V375) con umbral propio: VIIRS 48 h, MODIS mas holgado o solo aviso (Aqua con huecos de NASA, #1196). Control de prueba: los 42 JSON de la base con ahora=2026-12-06T09:08:13Z deben dar MODIS "sin pasadas desde el 3-dic". Toca `scripts/` y un workflow, no `pipeline/`: sin A45. Decision de Nicolas: solo el umbral MODIS (para no abrir issues por huecos de NASA); lo demas lo puede hacer el loop.

### F-803 (auditor: gravedad 2) | CONFIRMADO | mi gravedad 2

Afirmacion: etapa 1 sin mover antes el disparador de la sombra a cron-job.org; arranque mediano 20,4 UTC.

- `.github/workflows/sombra-34.yml:32`: `cron: "7 13 * * *"` es el unico disparador programado; el resto es `workflow_dispatch` manual (l. 33). Nada de `repository_dispatch`. La matriz tiene 42 (l. 69-76) tras #1195 (commit 47877e52a, sombra-34.yml: 5 lineas, todas de la matriz, mas un comentario).
- Arranque real, 32 corridas `schedule` (API, workflow 404660420, crudo en D:\vrp-trabajo\temporales\s213-audit\vf\sombra34_runs_schedule_raw.txt, `Date` 12:57:43 GMT; f803_arranque.py, salida f803_arranque_salida.txt): mediana de `run_started_at` 20,51 UTC (7,4 h despues de las 13:07); 20,73 sin tres corridas fuera de hora; 21,03 en las ultimas 14; 21,23 en las ultimas 10. El 20,4 del auditor cae en el mismo rango: la cifra depende de la ventana (f803_mediana_variantes_salida.txt). Corridas que cruzaron la medianoche UTC: 2 de 32 (11-16 y 11-24). Con 32 volcanes duraban 37 a 48 min; la primera corrida con 42 (dispatch del 06-dic 05:02, run 47611113142) duro 47,7 min.
- El propio informe de S207 lo habia puesto antes de sumar volcanes: docs/INFORME_DATOS_Y_87_VOLCANES_S207.md l.111 (fcca5106e), TEXTO: «Antes de sumar volcanes: pasar el disparador de la sombra a cron-job.org». Los bloques S208 (l.34) y S209 (l.76) lo repiten. #1195 se mergeo sin ese paso (BLOQUE_ARRANQUE_S213.md l.15) y el cron de tarde de cron-job.org tampoco esta cargado (l.23, "preguntado tres veces").
- Consecuencia: una pasada nocturna VIIRS de las 06:42-06:48 UTC queda publicada hacia las 21:30 UTC (unas 15 h), para volcanes que el tablero rotula "preliminar". No es un valor equivocado: es latencia. No pude ver cron-job.org: si hubiera un disparo para la sombra alli, no aparece en los runs (los `workflow_dispatch` de los dias 04 y 06-dic son a horas sueltas, 15:38, 17:22, 17:33, 05:02, no periodicas).
- Arreglo propuesto: un disparo en cron-job.org para sombra-34.yml entre las 10 y 11 UTC (VIIRS de la noche ya publicado, termina antes de las 12), conservando el cron de GitHub como respaldo (el grupo `sombra-34` con `cancel-in-progress: false` evita solapes). Decision de Nicolas: si (su cuenta y token de cron-job.org; S207 dice que mover el disparador espera su sí).

### F-804 (auditor: gravedad 2) | CONFIRMADO | mi gravedad 1

Afirmacion: historia de San Pedro con la grilla anterior a S190, unida en el tablero a la sombra con el centro nuevo.

- data/historia_34/SanPedro.json@e956bd923: 5.708 records, todos con `regimen.codigo_sha` 9a7f37bcc, `processed_utc` entre 2026-11-16T06:46Z y 09:09Z. `pipeline/grillas_mirova.yaml` en 9a7f37bcc: SanPedro x0 561985.3, y0 7580334.3, centro (-21,88; -68,40); en 19ff4c3c9 y en la base: x0 563014.0, y0 7579223.4, centro (-21,89; -68,39). Desplazamiento del centro: 1,517 km (f804_centro_sanpedro.py). 19ff4c3c9 es de 2026-11-17T05:46Z; #1031 se mergeo el 11-17 06:04:41 UTC (tasks/LOOP_OBJETIVOS.md l.931 en fcca5106e). Por otro camino, f804_shas_historia.py: de los 7 volcanes de S190 solo SanPedro tiene una historia generada con un sha que NO contiene 19ff4c3c9 (control positivo: los otros 6 dicen SI). 
- El tablero une ambas (frontend/historia_34.js `unir`, l. 31, y `unirEnDatos`, l. 75; index.html l. 1192 lo llama) sin marca de cambio de grilla; el comentario de historia_34.js l. 16 dice que no pasa por `CambioDetector`.
- Efecto medido (no supuesto): de 278 records con posicion y vrp>0 en la historia de SanPedro, 3 cambian de clase cumbre/lejana (corte 5 km) con el centro nuevo (0,25; 0,50 y 0,36 MW). El efecto de la grilla desplazada 1,5 km sobre las detecciones mismas: SIN DATO (habria que reprocesar con L1B, que no se puede aqui). Por eso gravedad 1.
- Era un pendiente conocido y se perdio: tasks/LOOP_OBJETIVOS.md l.934 (fcca5106e), TEXTO: «Pendiente: reprocesar SanPedro (tanda 2 aplicada con el centro viejo)». Ningun BLOQUE_ARRANQUE_S19x a S213 lo menciona (git grep).
- Arreglo propuesto: o bien reprocesar SanPedro (una de las 5 tandas de la tanda 2: 33 trozos por volcan, ~15 h de runner por volcan segun el plan, ESTIMACION) y aplicar con `aplicar-reemplazo`, o declararlo como limite en la ficha SDA y en D-xx. Decision de Nicolas: si, porque reemplaza datos publicados y gasta runner/NASA (precedente: las 7 tandas pidieron su si).

### F-805 (auditor: gravedad 2) | CONFIRMADO | mi gravedad 2

Afirmacion: los preliminares no muestran las pasadas no medidas.

- frontend/index.html l.3128 (tarjeta) y l.3639 (panel de detalle): ambos pintan `CoberturaTablero` solo si `!esPreliminar(v)`; `esPreliminar(v)` es `v.fuente === "sombra_34"` (l.2190) y l.906 marca asi a todo volcan sin `hasMirova`. El modulo `frontend/cobertura.js` lee `data/cobertura/<volcan>.json`; en la base solo existen 11 (los Tier A: `git ls-tree e956bd923 data/cobertura/`, 11 archivos). sombra-34.yml l.179-188 sube `cobertura.json` como artefacto (90 dias), no lo publica; no hay paso `cobertura_publicada.py` en ese workflow (si en nrt.yml l.290-300 y barrido-huecos.yml l.103-126).
- Lo que el operador ve: una pasada que NASA no entrego o que no se pudo bajar en uno de los 42 se lee como noche sin anomalia (mismo problema que S199 resolvio para los 11). No se ve la pasada vacia por motivo (`motivo_vacio`, "cráter no medido"), que si se pinta para todos (l.3124-3126).
- Limites de mi prueba: el predicado se leyo, no se ejecuto con node (regla A97 pide node para lo que "publica"; aqui la afirmacion es de presencia de una llamada, no de un valor). IDs R4FEF-V201 y R5FB-110 no estan en el repo (git grep); no los puedo contrastar.
- Contraste con una decision de Nicolas: index.html l.902, TEXTO: «todos deben tener la misma funcionalidad» (S180, Nicolas, 2026-11-12). Los 42 no tienen la del aviso de pasada no medida.
- Arreglo propuesto: agregar a sombra-34.yml el paso `cobertura_publicada.py` por volcan (`data/cobertura/<V>.json`, mismo patron del NRT), quitar `!esPreliminar(v)` en l.3128 y l.3639, y corregir el comentario de cobertura.js ("sólo para los volcanes del NRT"); prueba en tests/test_cobertura_publicada_s199.py. Ademas SDA: ficha. Decision de Nicolas: no (ya la dio en S180); lo hace el loop con A39.

### F-806 (auditor: gravedad 2) | CONFIRMADO (estructura); sin exposicion observada | mi gravedad 2 (latente)

Afirmacion: un dia perdido de la sombra que sale de la ventana de 8 dias no vuelve; el barrido de huecos cubre solo los 11.

- `.github/workflows/barrido-huecos.yml:43-45`: la matriz son los 11 Tier A (el comentario dice que la prueba exige que sean los mismos que nrt.yml). La lista de workflows de la base (D:\vrp-trabajo\temporales\s213-audit\insumos\workflows.txt) no tiene otro barrido. La ventana de la sombra: scripts/ventana_sombra.py l. 9 y l. 24 (`LOOKBACK_DIAS = 7`, l.24, mas hoy = 8 dias). `revisar_sombra.py` l.38, TEXTO: «un día perdido se sigue viendo hasta que sale de la ventana»: el rojo dura 8 dias y se apaga solo, sin que nada recupere el dia (por diseno: l.101 dice que "la corrida siguiente las recoge porque la ventana es de 8 días").
- Medicion de exposicion (f806_huecos_sombra.py, salida f806_huecos_sombra_salida.txt): 32 volcanes antiguos x 32 dias (11-03 a 12-04) x 3 familias = 3.072 celdas. Celdas vacias VIIRS 750 y 375: 0. MODIS: 37 (12-03 en 5 volcanes del borde de Aqua; 12-04 en los 32, hueco de NASA). Control positivo: MODIS muestra celdas vacias reales, asi que el instrumento las ve. Demora maxima entre pasada y primera escritura (`first_processed_utc` menos `datetime_utc`, 8.234 records): 4,61 dias (SanJose, 2026-11-17 06:36, VIIRS_NOAA20_750), 0 records por sobre 7 dias.
- Sentido: la falla se materializaria si NASA o la red fallaran mas de ~8 dias seguidos para un volcan; en 32 dias el maximo fue 4,6 dias. El riesgo es el mismo que S198 cerro para los 11 con el barrido (aprobado por Nicolas el 2026-11-24, barrido-huecos.yml l.3).
- `scripts/run_pipeline.py` acepta `--solo-sin-record` (l. 706); no verifique que funcione con el perfil sombra_34 (SIN VERIFICAR).
- Arreglo propuesto: o ampliar el barrido a los 42 (matriz generada de la de sombra-34.yml, perfil sombra_34, carpeta data/sombra_34/), o subir `LOOKBACK_DIAS` a, por ejemplo, 14 (costo: busquedas CMR extra por volcan y dia, no descargas si el record existe; confirmar). Decision de Nicolas: si (carga sobre la cuenta Earthdata, A71, y minutos de runner; el barrido de los 11 fue decision suya).

### F-807 (auditor: gravedad 2) | CONFIRMADO en el codigo; costo hoy bajo | mi gravedad 1

Afirmacion: el tablero baja y parsea completos los JSON de la sombra al abrir y cada 5 min; crecen sin tope.

- Codigo: index.html l.1145-1157 (`loadVolcano`; la sombra se lee en l.1157: `SOMBRA_34_BASE + nombre + ".json"` completo, sin sufijo `_recent`), l.6018 (`Promise.all(VOLCANOES.map(loadVolcano))` al abrir) y l.6122-6147 (`setInterval` de 5 min que repite `loadVolcano` para todos los volcanes). Cada vuelta hace `r.json()` completo aunque la red conteste 304.
- La red es mucho mas barata de lo que sugiere el titulo (medido, f807 y h1.txt/h2.txt en D:\vrp-trabajo\temporales\s213-audit\vf\): Antuco.json pesa 603.134 bytes y viaja en 30.698 bytes gzip (20 veces menos), con `Cache-Control: max-age=300` y ETag; con `If-None-Match` contesta 304. Python parsea ese archivo en 0,057 s.
- Crecimiento (f807_tamano_sombra.py): los 32 antiguos pasaron de 8,37 MB (11-18) a 19,32 MB (12-06 01:47Z); pendiente lineal 0,58 MB/dia en total, unos 6,7 MB por volcan y ano (la primera muestra del 11-11 incluye 34 volcanes y sesga ~3 % la pendiente). No hay poda: se agregan ~8 records por volcan y dia. Extrapolacion lineal: 7,3 MB por volcan en un ano (232 MB los 32), 13,9 MB en dos; con 87 volcanes (plan de etapas) unos 600 MB de JSON por ano. El propio historia_34.js l.8-9 dice que bajar las 32 historias (unos 14 MB cada una) "serían unos 450 MB" y por eso las baja a demanda.
- Cuando duele: 5 MB por volcan se alcanzan en unos 8 meses (~agosto 2027) al ritmo actual; antes de eso, el costo de parseo (~20 MB hoy, desktop) es insignificante. No torcera una decision de alerta; afecta la carga en celular/red lenta. Gravedad 1.
- Arreglo propuesto: publicar `<V>_recent.json` (100 dias, como el NRT) para la sombra desde sombra-34.yml y leer el completo solo si el periodo lo pide (la historia vieja ya es perezosa). Decision de Nicolas: no.

## Hallazgos propios

### VF-01 | CONFIRMADO | gravedad 1 | funde y amplia F-804
- TITULO: La propia sombra de 7 volcanes tiene 825 records (11-03 a 11-16) con el centro/grilla anterior a S190, no solo la historia de SanPedro.
- ARCHIVO:LINEA: data/sombra_34/{Callaqui,AntillancaCasablanca,Michinmahuida,CorcovadoYanteles,Mentolat,MacaCay,SanPedro}.json@e956bd923; SCRIPT:SALIDA f804_shas_sombra.py : f804_shas_sombra_salida.txt.
- QUE PASA: S190 movio el centro (y la grilla de 51 km) de siete volcanes (Mentolat 3,3 km, MacaCay 2,5 km, SanPedro 1,5 km) el 2026-11-17. `store.py` solo reemplaza NRT a Standard o con overwrite, de modo que los records de la sombra del 11-03 al 11-16 quedaron calculados con la grilla vieja: 114, 117, 121, 121, 129, 128 y 95 records (825 en total, 11 con vrp>0).
- COMO SE VE EN EL DASHBOARD: invisible; el grafico los junta con los posteriores sin marca.
- COMO REPRODUCIRLO: `python -I f804_shas_sombra.py` (usa `git merge-base --is-ancestor 19ff4c3c9 <codigo_sha>` por record).
- CONFIANZA: CONFIRMADO. Limite: el efecto sobre el VRP de cada record es SIN DATO.
- GRAVEDAD: 1.

### VF-02 | CONFIRMADO en cada eslabon; la cadena es inferencia | gravedad 2
- TITULO: Un dia perdido de uno de los 42 queda fuera de la ventana sin recuperarse, sin marca en el tablero y sin que el vigilante lo vea (F-806 + F-805 + F-801).
- ARCHIVO:LINEA: barrido-huecos.yml:43-45; index.html:3128 y 3639; scripts/vigilar_sombra_34.py:74; scripts/revisar_sombra.py:38.
- QUE PASA: eslabon 1, el job queda rojo hasta 8 dias y luego se apaga; eslabon 2, ningun barrido cubre la sombra; eslabon 3, el tablero no pinta "no medida" para los preliminares; eslabon 4, el vigilante de cron sigue verde mientras VIIRS o los Standard escriban. Sin exposicion observada hasta hoy (0 celdas VIIRS vacias en 32 dias).
- COMO SE VE EN EL DASHBOARD: una noche sin barra que se lee como volcan tranquilo.
- COMO REPRODUCIRLO: ver F-801, F-805 y F-806; no hay un unico comando porque el caso real no ha ocurrido (SOSPECHA como cadena; cada eslabon, CONFIRMADO).
- CONFIANZA: CONFIRMADO por eslabon; SOSPECHA como escenario completo.
- GRAVEDAD: 2 (cerrar cualquiera de los tres, preferiblemente F-806, corta la cadena).

### VF-03 | SOSPECHA | gravedad 1 | pendiente que se perdio
- TITULO: El pendiente "reprocesar SanPedro" solo vive en la bitacora del 17-nov.
- ARCHIVO:LINEA: tasks/LOOP_OBJETIVOS.md:934 (fcca5106e); sin mencion en tasks/BLOQUE_ARRANQUE_S190 a S213.
- QUE PASA/COMO SE VE/COMO REPRODUCIRLO: ver F-804; `git grep -n -i "SanPedro" fcca5106e -- 'tasks/BLOQUE_ARRANQUE_S19*.md' 'tasks/BLOQUE_ARRANQUE_S2*.md'` solo da l.59 de S190 (Tatara-San Pedro, otro asunto).
- CONFIANZA: SOSPECHA de que nadie lo tiene en lista (puede estar en una memoria que no lei).
- GRAVEDAD: 1.

## SEGUIMIENTOS (lo visto fuera de mi eje)

- Las corridas `schedule` de sombra-34.yml: 11 de 32 terminaron `failure` (f803_arranque_salida.txt); no verifique la causa ni si alguien recibe aviso de un job rojo de la sombra (el unico issue automatico de la sombra es vigilancia-sombra-34.yml, que solo mira datos frescos). Confianza: SOSPECHA.
- La hora de la vigilancia (23:27 UTC, vigilancia-sombra-34.yml l.8) esta despues de la hora tipica de termino de la sombra (~21:30) pero antes de las corridas mas tardias (3 de 32 empezaron a las 22:50 o despues; 2 terminaron pasada la medianoche con 32 volcanes). Con 42 el riesgo aumenta, aunque la ventana de 48 h lo tolera. Confianza: CONFIRMADO como numeros, sin consecuencia medida.

## VERIFICADO LIMPIO

- La matriz de sombra-34.yml se parsea con el codigo del vigilante: `python -I vigilar.py --dir sombra_e956 --workflow sombra-34.yml --ahora 2026-12-06T09:08:13Z` imprime "42 volcanes" (f801_vigilar_real_salida.txt). Vara: el propio script en e956bd923; un parseo roto habria dado 0 y CIEGA.
- `ventana_sombra.py`: 8 dias (hoy y 7 atras), coincide con lo que dice el comentario de sombra-34.yml l.44-46 (`start` vacio = hoy y 7 dias atras).
- Que los 10 volcanes nuevos tienen records de la via del perfil: min 40, max 63 por volcan (f801_frescura_salida.txt); ninguno quedaria CIEGO.
- Que los otros 6 volcanes de S190 tienen su historia generada con un sha que contiene el cambio de centro (f804_shas_historia_salida.txt).

## SIN DATO

- cron-job.org: si existe algun disparo para la sombra. No es visible desde el repo.
- Efecto de la grilla desplazada sobre VRP y posicion de los records de F-804/VF-01: requiere reproceso con L1B.
- Tiempo de parseo en celular y memoria del navegador con 42 JSON a +1 ano (F-807): no se midio en navegador.
- Si `run_pipeline.py --solo-sin-record` funciona con el perfil sombra_34 (F-806).
- Artefactos `cobertura.json` de la sombra: no se leyeron (no estan publicados).

## FUERA DE ALCANCE

- Corregir cualquier archivo; despachar workflows; llamar a NASA; reprocesar; tocar cron-job.org.
- La correccion de numeros de linea de citas viejas del repo.
