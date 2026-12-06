# Auditoría S213, frente F: la sombra diaria de los volcanes fuera del NRT, la etapa 1 de los 87 y el laboratorio congelado

## 1. Encabezado

- Hora del servidor: los insumos de GitHub se bajaron a las 09:31:40 GMT del 2026-12-06 (`D:\vrp-trabajo\temporales\s213-audit\insumos\HORA_SERVIDOR.txt`); empecé a medir a las 11:08 UTC (`date -u`) y cerré este informe hacia las 12:40 UTC del mismo día.
- Base: código en main e956bd92364a2f460b7097304c1cad1003b9fc8d (ficha v1.160), leído desde la instantánea `D:\vrp-trabajo\temporales\s213-audit\main\`; datos con `git show e956bd923:<ruta>`; documentos del loop en fcca5106e (`D:\vrp-trabajo\temporales\s213-audit\loop\`). Todo número de este informe se midió sobre e956bd923 salvo que diga otra cosa.
- Modelo y esfuerzo: Claude Opus 5.5 (claude-opus-5-5), esfuerzo bajo (el que fija el entorno de esta sesión).
- CARPETA: `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\f\` (scripts `m1` a `m8` con su salida `mN_salida.txt` al lado). Temporal: `D:\vrp-trabajo\temporales\s213-audit\f\` (copias de los JSON de la base, corridas de GitHub, 169 MB).
- Llamadas a la API de GitHub: 6 (4 `gh run view`, 1 `gh pr view 1195`, más 1 lectura de cabeceras de raw.githubusercontent.com). Ninguna llamada a NASA, ningún despacho, ningún commit.
- Qué NO miré (mi silencio aquí no es «todo bien»):
  - El detector de la vía en sí (`pipeline/mirova_v750_codigo.py`) sobre los 42: no reprocesé ninguna pasada.
  - Los registros (`pipeline.log`, `cobertura.json`) de las corridas de la sombra: no bajé artefactos. Por eso no sé con qué excusa exacta salieron verdes los días sin MODIS del 4 y 5 de diciembre.
  - La sombra de los 11 (`sombra-codigo-mirova.yml`), las guardias K y sus vigilancias: son de otro frente.
  - El tablero como objeto completo (frente A): sólo leí lo que toca a los preliminares.
  - El crecimiento del repositorio por la sombra: cito la cifra de S207 sin re-medirla.
  - El PDF del ranking 2023: uso el texto ya extraído en S207 (`D:\vrp-trabajo\temporales\s207\v87\ranking2023.json`), sin releer el PDF en imagen.

## 2. En una pantalla

1. La sombra diaria de los 42 funciona: desde el 3-nov ningún volcán perdió un día por sensor hasta el 2-dic; los únicos 89 huecos son MODIS del 3 al 5-dic (Aqua sin datos en NASA) y siguen dentro de la ventana de 8 días.
2. La vigilancia de frescura mide «la sombra escribió algo», no «hay pasadas nuevas»: queda verde sin ningún MODIS (escenario medido) y con 72 h sin pasadas si NASA reemplaza records viejos por la versión Standard (26,8 % de los records se reescriben así).
3. La etapa 1 creó dos choques de nombre: «Yate-Hornopirén» (que en el ranking es sólo Yate) junto a una tarjeta «Hornopirén» a 13 km dentro de su grilla, y «Corcovado-Yanteles» (que es Corcovado) junto a «Yanteles».
4. La etapa 1 se hizo sin el paso previo que su propio plan pedía (mover el disparador de la sombra a cron-job.org); la sombra sigue arrancando hacia las 20:24 UTC (mediana), 7 h tarde.
5. Pendientes heredados: R10FX-102, R9FW-109, R4FEF-V201 y R5FB-102 siguen VIGENTES; R5FB-101 y R10FX-110 están YA CORREGIDOS. El laboratorio no corre a propósito, sus pruebas siguen en el CI, y su P0 espera los radios del edificio (0 guardados en el visor, comprobado hoy).

## 3. Hallazgos (lo peor primero)

### F-801. La vigilancia de la sombra no ve un sensor muerto ni la falta de pasadas nuevas

- TÍTULO: la vigilancia de frescura de los 42 mide escrituras, no pasadas, y no separa sensores
- ARCHIVO:LÍNEA: `D:\vrp-trabajo\temporales\s213-audit\main\scripts\vigilar_sombra_34.py` l. 55 a 77 (`ultimo_dato` toma el `processed_utc` más reciente de cualquier record de la vía, sin mirar `sensor` ni `datetime_utc`) y l. 91 a 98 (corte a 48 h). SCRIPT:SALIDA `m2_vigilancia_escenarios.py` : `m2_salida.txt`.
- QUÉ PASA: lo que importa físicamente es si hubo una pasada nocturna nueva sobre el volcán. La vigilancia mira otra cosa: la hora en que la corrida escribió el record. Un record viejo que NASA reemplaza por su versión Standard se reescribe con hora nueva, y eso cuenta como «fresco». Además basta un record de cualquier sensor.
- CÓMO SE VE EN EL DASHBOARD: la vigilancia no abre issue. El tablero sí dice algo distinto en cada tarjeta preliminar: «Sin anomalía» exige una pasada en 48 h (R7FT-110, `frontend\index.html` l. 3068), así que el operador ve «datos atrasados» aunque el aviso automático no llegue.
- CÓMO REPRODUCIRLO: `python "C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\f\m2_vigilancia_escenarios.py"` (usa la función `vigilar` real de la base sobre copias de `data/sombra_34/` de e956bd923; reloj 2026-12-06 09:31:40 UTC). Resultados: E0 control OK; E2 (sin MODIS desde el 3-dic) OK; E2b (sin ningún record MODIS nunca) OK; E4: 2.349 de 8.769 records de la vía tienen `processed_utc` más de 48 h después de su pasada, todos `product_version: standard`; E4b (ninguna pasada en 72 h, con esos reemplazos escritos hace 20 h) OK en los 42.
- CONFIANZA: CONFIRMADO (medido con el código de la base). Que el escenario E4b ocurra en la realidad (LANCE caído y el archivo Standard vivo) es SOSPECHA.
- GRAVEDAD 1-5: 2. Lo atenúa el revisor por trabajo (`scripts\revisar_sombra.py` l. 374 a 397), que exige un record por día y sensor y deja el trabajo rojo; ese rojo lo ve `nrt-monitor.yml` (l. 207 a 260) si no hay corrida programada verde en 26 h. El hueco que queda es una corrida verde por excusa (catálogo sin gránulos) que en realidad no midió.

### F-802. Dos tarjetas comparten el nombre de un mismo volcán tras la etapa 1

- TÍTULO: «Yate-Hornopirén» y «Hornopirén», «Corcovado-Yanteles» y «Yanteles»: choques de nombre, y el calor de Hornopirén entra al VRP de «Yate-Hornopirén»
- ARCHIVO:LÍNEA: `D:\vrp-trabajo\temporales\s213-audit\main\volcanoes.yaml` l. 455 a 458 (`display_name: Yate-Hornopirén`, lat -41,76) y l. 524 a 527 (`display_name: Corcovado-Yanteles`, lat -43,19). SCRIPT:SALIDA `m4_grillas_vecinos.py` : `m4_salida.txt` (sección 3) y `m5_ranking87_etapa2.py` : `m5_salida.txt`.
- QUÉ PASA: el ranking 2023 separa Yate (posición 20) de Hornopirén (29), y Corcovado (57) de Yanteles (38). Nuestra entrada «Yate-Hornopirén» está a 0,8 km de Yate y «Corcovado-Yanteles» a 0,6 km de Corcovado (cruce de S207, `D:\vrp-trabajo\temporales\s207\v87\salida_cruce.txt` l. 25, 33, 47). Con la etapa 1 Hornopirén y Yanteles tienen tarjeta propia, y los nombres viejos quedaron. Hornopirén está a 13,3 km de Yate, dentro de su grilla (clase 0 en las tres familias, `experiments/_s172_sombra34/vecinos.yaml` de e956bd923); la vía suma todos los alertados de la grilla (cabecera de ese mismo archivo, l. 6: «el calor de un vecino activo entra en vrp_mw del volcán de la izquierda»).
- CÓMO SE VE EN EL DASHBOARD: un foco en Hornopirén puede salir como VRP en la tarjeta «Yate-Hornopirén» y en la tarjeta «Hornopirén», y el operador lee dos veces el mismo nombre. «Yanteles» aparece en dos tarjetas a 34,5 km una de otra.
- CÓMO REPRODUCIRLO: `python "C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\f\m4_grillas_vecinos.py" D:\vrp-trabajo\temporales\s213-audit\f\vecinos_e956bd923.yaml` (sección 3: «nombre: «Yate-Hornopirén» y «Hornopirén» comparten ['hornopirén'] (13.3 km)» y «nombre: «Corcovado-Yanteles» y «Yanteles» comparten ['yanteles'] (34.5 km)»).
- CONFIANZA: CONFIRMADO (nombres, distancias y clase de vecino). Que hoy haya calor real de Hornopirén en la tarjeta de Yate: no (en la base no hay pasada con VRP en Hornopirén, `m1_salida.txt`).
- GRAVEDAD 1-5: 2 (preliminares, sin referencia; confunde la lectura, no cambia un número).

### F-803. La etapa 1 se hizo sin mover antes el disparador de la sombra, como pedía su plan

- TÍTULO: la sombra sigue con el cron de GitHub de las 13:07 UTC, que llega con 7 a 10 h de atraso, y ya tiene 42 volcanes
- ARCHIVO:LÍNEA: plan `D:\vrp-trabajo\temporales\s213-audit\loop\docs\INFORME_DATOS_Y_87_VOLCANES_S207.md` l. 111 a 113, TEXTO: «Antes de sumar volcanes: pasar el disparador de la sombra a cron-job.org». Estado: `D:\vrp-trabajo\temporales\s213-audit\main\.github\workflows\sombra-34.yml` l. 32 (`cron: "7 13 * * *"`). SCRIPT:SALIDA `m3_horario_sombra34.py` : `m3_salida.txt`.
- QUÉ PASA: en 35 corridas (3-nov al 6-dic, reconstruidas de 1.124 commits de `data/sombra_34/`) el primer commit cae a las 20,4 UTC de mediana y 23 de 35 después de las 20 UTC; dos días UTC (23-nov y 30-nov) no tienen ninguna corrida que haya commiteado (una corrida sin cambios no deja commit), y el mayor hueco entre corridas fue 31,5 h. El plan pedía resolver esto antes de sumar volcanes; el PR #1195 cita la aprobación «los 87 volcanes van por etapas, unos 10 primero» sin hora y sin mención del paso previo (`D:\vrp-trabajo\temporales\s213-audit\f\pr1195.json`). En la bitácora (`tasks/LOOP_OBJETIVOS.md` §6 de fcca5106e) no hay frase de Nicolás con hora que apruebe la etapa 1: sólo el bloque S212 l. 37 («Ya decidido en S211»).
- CÓMO SE VE EN EL DASHBOARD: lo de la noche chilena llega a los preliminares hacia las 17 a 20 h de Chile del mismo día; con 87 volcanes la pared crece a ~86 min (F-809) y la corrida cruza la medianoche UTC más seguido.
- CÓMO REPRODUCIRLO: `git log --format='%cI|%s' e956bd923 -- data/sombra_34/ | grep "Sombra 34" > m3_commits_sombra34_e956bd923.txt` y `python m3_horario_sombra34.py m3_commits_sombra34_e956bd923.txt`.
- CONFIANZA: CONFIRMADO (horas medidas; ausencia de la frase en la bitácora leída). Si Nicolás dio el sí de otro modo: SOSPECHA de que exista fuera de lo que leí.
- GRAVEDAD 1-5: 2 (latencia de datos preliminares; no toca los 11).

### F-804. La historia de San Pedro sigue con la grilla anterior a S190 y el tablero ya la muestra (R5FB-102)

- TÍTULO: 5.708 records de historia de San Pedro medidos desde un centro corrido 1,5 km, unidos en el gráfico a la sombra con el centro nuevo
- ARCHIVO:LÍNEA: `data/historia_34/SanPedro.json` de e956bd923 (todos los records con `regimen.codigo_sha` 9a7f37bcc, procesados el 2026-11-16) contra la corrección `19ff4c3c9` de `pipeline/grillas_mirova.yaml` (2026-11-17, San Pedro de -21,88/-68,40 a -21,89/-68,39). SCRIPT:SALIDA `m6_sanpedro_historia.py` : `m6_salida.txt`; ancestría en `D:\vrp-trabajo\temporales\s213-audit\f\historia34_grilla_vs_s190.txt`.
- QUÉ PASA: la grilla de MIROVA se ancla en el centro del volcán; para San Pedro la historia de 2 años se calculó con el centro viejo. Los otros seis volcanes que cambiaron de centro en S190 (Callaqui, Antillanca, Michinmahuida, Corcovado, Mentolat, Macá) sí tienen su historia procesada después del cambio. En San Pedro: 278 pasadas con VRP; la distancia publicada se midió desde el centro viejo (diferencia mediana 0,03 km contra 1,16 km desde el nuevo); 3 pasadas cambian de lado de los 5 km de la cumbre (2025-05-17 06:18, 2025-12-08 05:18 y 2026-08-24 05:30, todas VIIRS 375 bajo 0,5 MW). La detección misma también depende de la grilla y no la medí.
- CÓMO SE VE EN EL DASHBOARD: desde S205 (#1156) la historia se baja a pedido (`frontend\historia_34.js` l. 23 y `frontend\index.html` l. 3272 a 3281) y se une a la sombra; en el gráfico de distancia de San Pedro hay un corrimiento de ~1,5 km el 2026-11-03 que nadie rotula.
- CÓMO REPRODUCIRLO: `git show e956bd923:data/historia_34/SanPedro.json > D:\vrp-trabajo\temporales\s213-audit\f\historia_SanPedro_e956bd923.json` y `python m6_sanpedro_historia.py D:/vrp-trabajo/temporales/s213-audit/f/historia_SanPedro_e956bd923.json`. Control positivo: con el centro corrido 10 km cambian de lado 26.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 2 (señales débiles de un volcán preliminar; la condición del acta r5, «reprocesar San Pedro si se publican los 34», se cumplió en parte al mostrar la historia).

### F-805. Los preliminares no muestran las pasadas no medidas (R4FEF-V201, R5FB-110)

- TÍTULO: dos noches sin MODIS en los 42 volcanes y ninguna marca en sus tarjetas
- ARCHIVO:LÍNEA: `D:\vrp-trabajo\temporales\s213-audit\main\frontend\index.html` l. 3128 y l. 3639 (`CoberturaTablero.pintar` sólo si `!esPreliminar(v)`); `data/cobertura/` de e956bd923 tiene 11 archivos, sólo los de MIROVA. SCRIPT:SALIDA `m1_cobertura_sombra34.py` : `m1_salida.txt`.
- QUÉ PASA: el 4 y el 5-dic NASA no tuvo Aqua de noche (bloque S213 §d); ningún volcán de la sombra tiene record MODIS esos días (89 huecos día-sensor: 42 + 42 del 4 y 5, y 5 del norte el 3-dic por el borde de la franja de Aqua). Para los 11 el tablero lo marca como «no medido»; para los 42, nada.
- CÓMO SE VE EN EL DASHBOARD: la tarjeta preliminar sigue diciendo «Sin anomalía» con las pasadas VIIRS; el operador no sabe que MODIS no miró.
- CÓMO REPRODUCIRLO: `python m1_cobertura_sombra34.py D:/vrp-trabajo/temporales/s213-audit/f/base_sombra34 2026-12-05 D:/vrp-trabajo/temporales/s213-audit/main/.github/workflows/sombra-34.yml`.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 2 (aceptado en las actas r4 y r5 «mientras sean preliminares»; con 42 y la etapa 2 en camino, la condición de salida se acerca).

### F-806. Un día que la sombra pierde y sale de la ventana de 8 días no vuelve nunca (R9FW-109)

- TÍTULO: el barrido semanal de huecos cubre sólo los 11
- ARCHIVO:LÍNEA: `D:\vrp-trabajo\temporales\s213-audit\main\.github\workflows\barrido-huecos.yml` l. 43 a 45 («Los 11 Tier A del NRT (nrt.yml); la prueba exige que sean los mismos»); `scripts\ventana_sombra.py` l. 24 y 46 (hoy y 7 días atrás).
- QUÉ PASA: si NASA no entrega una noche por más de 8 días, o la sombra no corre 8 días seguidos, esa noche queda sin record para siempre en los 42. Hoy no pasó: entre el 3-nov y el 2-dic cada volcán tiene al menos un record de la vía por día y sensor (0 huecos en 32 × 30 días × 3 sensores), y los 89 huecos del 3 al 5-dic siguen dentro de la ventana.
- CÓMO SE VE EN EL DASHBOARD: una noche sin pasada se lee como noche sin dato; sin F-805 no hay marca.
- CÓMO REPRODUCIRLO: el mismo comando de F-805; leer las líneas «hueco».
- CONFIANZA: CONFIRMADO el mecanismo; latente (0 pérdidas permanentes medidas).
- GRAVEDAD 1-5: 2.

### F-807. El tablero baja y vuelve a leer completos los 42 JSON de la sombra cada 5 minutos, y crecen sin tope

- TÍTULO: los preliminares no tienen ventana `_recent`: lo que el navegador parsea crece ~0,75 MB por día con 42 volcanes
- ARCHIVO:LÍNEA: `D:\vrp-trabajo\temporales\s213-audit\main\frontend\index.html` l. 1148 a 1157 (la sombra se lee entera, «No tienen ... ventana `_recent`»), l. 6018 (al abrir) y l. 6122 a 6147 (sondeo cada 5 min), l. 1114 a 1118 (`r.json()` en cada lectura). SCRIPT:SALIDA `m8_peso_tablero.py` : `m8_salida.txt`; cabeceras `D:\vrp-trabajo\temporales\s213-audit\f\m8_raw_headers.txt`.
- QUÉ PASA: hoy son 20,6 MB sin comprimir (8.769 records, 2,30 KB cada uno, 7,8 records por volcán y día). Viajan comprimidos (Antuco.json: 603 KB en disco, 30,7 KB servidos con gzip, `max-age=300`), pero el navegador los parsea enteros al abrir y en cada sondeo. Proyección lineal: ~302 MB al año con 42 volcanes y ~625 MB con 87.
- CÓMO SE VE EN EL DASHBOARD: invisible hoy; en meses, una página lenta o que se cae en el computador del turno.
- CÓMO REPRODUCIRLO: `python m8_peso_tablero.py`.
- CONFIANZA: CONFIRMADO el mecanismo y el tamaño de hoy; SOSPECHA el momento en que molesta (no medí memoria ni tiempo en un navegador).
- GRAVEDAD 1-5: 2.

### F-808. Un volcán que entra deja la vigilancia en CIEGA hasta su primera corrida; uno que sale deja de vigilarse

- TÍTULO: la vigilancia no tiene gracia por volcán nuevo
- ARCHIVO:LÍNEA: `D:\vrp-trabajo\temporales\s213-audit\main\scripts\vigilar_sombra_34.py` l. 81 (la gracia usa la fecha de alta del workflow, no la del volcán) y l. 50 a 52 (la lista sale de la matriz). SCRIPT:SALIDA `m2_salida.txt` escenarios E1, E6a y E6b.
- QUÉ PASA: con el main del merge de #1195 (10 volcanes sin archivo) y el reloj de la vigilancia de las 23:27 UTC, el veredicto es CIEGA con los 10 nuevos. Se evitó despachando la sombra a mano al mergear (run 47611113142, bloque S213 l. 16). Al revés, un volcán con su JSON vacío da CIEGA si está en la matriz (E6a) y OK si se lo saca (E6b): es lo declarado en el docstring (l. 12 y 13) y lo amarra `tests/test_sombra_34_s172.py`.
- CÓMO SE VE EN EL DASHBOARD: un issue falso; la tarjeta nueva dice «no se pudo leer» hasta la primera corrida (404).
- CÓMO REPRODUCIRLO: `python m2_vigilancia_escenarios.py`, línea E1.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 1 (falsa alarma, no silencio). Para la etapa 2 el procedimiento depende de acordarse de despachar.

### F-809. Los comentarios de costo y duración del workflow de la sombra ya no describen lo medido

- TÍTULO: `sombra-34.yml` dice 550 a 600 min por día y 74 a 81 min de pared; lo medido es 295 a 351 min y 37 a 48 min
- ARCHIVO:LÍNEA: `D:\vrp-trabajo\temporales\s213-audit\main\.github\workflows\sombra-34.yml` l. 12 a 20 (ESTIMACION de S172 para 34 volcanes, nunca rebajada). SCRIPT:SALIDA `m7_costo_actions.py` : `m7_salida.txt` (corrida programada 47569992850, 32 trabajos, 295 min facturables, pared 37,1 min; despachada 47611113142, 42 trabajos, 351 min, pared 47,6 min).
- QUÉ PASA: el costo real es menos de lo que dice el comentario. Proyección lineal (ESTIMACION): 87 volcanes, ~683 min de runner al día y ~86 min de pared con 8 en paralelo; cabe en el tope de 100 min por trabajo porque el tope es por trabajo, no por corrida. La corrida de 42 es atípica: los 32 viejos no tenían noches nuevas que escribir y los 10 nuevos procesaron 8 días.
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `python m7_costo_actions.py` (lee `D:\vrp-trabajo\temporales\s213-audit\f\run_<id>.json`, de `gh run view <id> --json jobs`).
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 1.

### F-810. Textos que siguen diciendo 34 o 32 donde hoy son 42

- TÍTULO: el tablero dice «los otros 34» y la ficha SDA describe «los 32 preliminares» en presente
- ARCHIVO:LÍNEA: `D:\vrp-trabajo\temporales\s213-audit\main\frontend\index.html` l. 814, TEXTO: «Los 11 con referencia de MIROVA se actualizan cada 2 h; los otros 34, una vez al día» (visible bajo el selector de orden). `D:\vrp-trabajo\temporales\s213-audit\main\docs\FICHA_SDA_VRP_CHILE.md` l. 25, 34, 76 y 80 («los 32 volcanes preliminares», «los 32 preliminares en un bloque plegable»), mientras la l. 51 ya dice «42 preliminares». La l. 80 dice que la historia de los 32 se baja a pedido sin decir que los 10 nuevos no tienen historia.
- QUÉ PASA: la rebaja de la etapa 1 no se propagó a todo el texto de la ficha ni a esa línea del tablero (regla A113).
- CÓMO SE VE EN EL DASHBOARD: una cifra visible equivocada bajo el selector de orden.
- CÓMO REPRODUCIRLO: `grep -n "los otros 34" frontend/index.html` y `grep -n "32 preliminares\|32 volcanes" docs/FICHA_SDA_VRP_CHILE.md` en la instantánea de main.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 1 (transparencia CPLT: la ficha es documento público).

### F-811. El aviso de ausencia de nrt-monitor sobre la sombra choca con el atraso del cron

- TÍTULO: «sin corrida programada verde en 26 h» con un cron que llega entre las 15:47 y las 23:xx UTC
- ARCHIVO:LÍNEA: `D:\vrp-trabajo\temporales\s213-audit\main\scripts\nrt_monitor_decision.js` l. 63 a 74 (sólo cuentan corridas `schedule`, tope 26 h) y `.github\workflows\nrt-monitor.yml` l. 216; horas en `m3_salida.txt` y en `D:\vrp-trabajo\temporales\s213-audit\insumos\runs_200.json` (programadas creadas 2026-12-03 15:47, 12-04 21:26, 12-05 21:14 UTC).
- QUÉ PASA: dos corridas programadas seguidas pueden separarse más de 26 h sólo por el atraso de GitHub (15:47 de un día a 21:26 del siguiente son 29,7 h), y una corrida roja por una noche de borde también corta la cuenta. La bitácora registra issues así: #1164 y #1165 cerrados por «atraso del cron de GitHub» (`tasks/LOOP_OBJETIVOS.md` de fcca5106e, entrada S207) y #1187 por la noche de borde.
- CÓMO SE VE EN EL DASHBOARD: invisible; issues falsos que entrenan a ignorar el aviso.
- CÓMO REPRODUCIRLO: restar las horas de creación de las corridas programadas en `runs_200.json`.
- CONFIANZA: CONFIRMADO para los casos de la bitácora; la frecuencia futura es SOSPECHA.
- GRAVEDAD 1-5: 1.

### F-812. La etapa 2 trae conflictos que nadie decidió todavía

- TÍTULO: de los 35 sistemas del ranking que faltan, 13 caen dentro de la grilla de un volcán ya vigilado, 4 son antárticos, 5 son campos o grupos y 2 son volcanes que se retiraron por no estar en la RNVV
- ARCHIVO:LÍNEA: SCRIPT:SALIDA `m5_ranking87_etapa2.py` : `m5_salida.txt`.
- QUÉ PASA: (a) Olca-Paruma (posición 61) y Putana (69) están en el ranking 2023, pero salieron de la sombra el 2026-11-17 por la decisión D1 opción 1a («no están en la RNVV», `sombra-34.yml` l. 66): las dos fuentes de SERNAGEOMIN dicen cosas distintas. (b) Tres caen en la grilla de Láscar, que es Tier A y tiene anomalía persistente: Acamarachi (14,4 km), Chiliques (23,5) y Alítar (25,8, en el borde); Cordón del Azufre cae en la de Lastarria (18,7). Una tarjeta preliminar de Acamarachi sumaría el calor de Láscar y parecería activa. (c) Choques de nombre: Tatara-San Pedro (Maule) contra San Pedro (Antofagasta); Cay (15,2 km de Macá) contra la entrada «Macá-Cay», que es Macá (0,4 km); Olca-Paruma y Putana con entrada inactiva. (d) Antártica (Decepción, Pingüino, Paulet, Orca): sin noche en verano; Isla de Pascua: fuera de toda grilla UTM 18 o 19; campos o grupos (Cayutué-Ralún-Viguería, Grupo Aysén, Grupo Caburgua, Grupo Alto Palena, Pali-Aike): sin cráter único. Ninguno de los 35 trae `gvp_id` en el ranking.
- CÓMO SE VE EN EL DASHBOARD: todavía nada; si se agregan sin decidir esto, tarjetas preliminares con calor de un vecino Tier A y nombres repetidos.
- CÓMO REPRODUCIRLO: `python m5_ranking87_etapa2.py`. Control positivo de la marca de choque: Olca-Paruma y Putana salen con ENTRADA_INACTIVA y NOMBRE_YA_USADO. Límite: mi regla de nombre exige palabras de más de 3 letras, por eso «Cay» lo agregué a mano desde la salida («DENTRO_DE_GRILLA_DE: MacaCay 15.2 km»).
- CONFIANZA: CONFIRMADO sobre el texto del ranking extraído en S207 (no releí el PDF).
- GRAVEDAD 1-5: 1 hoy (nada publicado); sube si la etapa 2 parte sin decidir.

### F-813. Las 10 entradas nuevas no traen historia ni `gvp_id`

- TÍTULO: los 10 de la etapa 1 empiezan el 2026-11-29 y no tienen con qué comparar una noche normal
- ARCHIVO:LÍNEA: `git ls-tree e956bd923 data/historia_34/` da 32 archivos, ninguno de los 10; `frontend\historia_34.js` l. 100 (`404` pasa a `sin_historia`, «se ve como hoy»); `gvp_id` falta en las 10 (comprobado con el yaml de la base: 45 de 55 lo traen) y sólo lo usa el enlace a MIROVA (`frontend\index.html` l. 2868).
- QUÉ PASA: la historia de 2 años servía para «saber cómo es cada volcán en una noche normal» (`historia_34.js` l. 7). Los 10 nuevos no la tienen y el tablero no lo dice: el estado `sin_historia` no pinta texto (`textoEstado`, l. 55 a 61). El gráfico sí sombrea el tramo sin datos (`inicioDatosEvol`, `index.html` l. 5035 a 5040).
- CÓMO SE VE EN EL DASHBOARD: al pedir un período largo, la serie de un volcán nuevo empieza el 29-nov, con el tramo anterior sombreado y sin decir por qué.
- CÓMO REPRODUCIRLO: `git ls-tree --name-only e956bd923 data/historia_34/`.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 1 (el `gvp_id` ya está declarado gravedad 1 en el bloque S213 §d).

## 4. Pendientes heredados de mi eje (puerta de entrada)

Filas de `puerta_entrada.csv` con F como frente sugerido, con F en `regla_asignacion` o SIN_FRENTE.

| Fila | Veredicto | Evidencia de hoy |
|---|---|---|
| R10FX-102 (frescura de los 34 sin días ni sensores) | VIGENTE | F-801: E2 y E2b dan OK sin MODIS. |
| R10 decisión 4 (102 con R9FW-109) | VIGENTE | Sigue como deuda; F-801 y F-806. |
| R9FW-109 y R9 decisión 5 | VIGENTE (latente) | F-806: barrido sólo de los 11; 0 pérdidas permanentes medidas. |
| R4FEF-V201 | VIGENTE | F-805. |
| R5FB-106 y R5FB-110 | EN PARTE | R5FB-110 vigente (F-805). R5FB-106 (mapa general sin rótulo): no lo medí, es del frente A; SIN DATO. |
| R5FB-101 (historia de los 32 en el tablero) | YA CORREGIDO | `frontend\historia_34.js` (S205, #1156) y `index.html` l. 3272 a 3281 la piden. Queda F-813 para los 10 nuevos. |
| R5FB-102 (San Pedro con grilla vieja) | VIGENTE | F-804; los otros 6 volcanes corregidos en S190 tienen historia posterior (`historia34_grilla_vs_s190.txt`). |
| R10FX-110 (pruebas con 11 a 59 h) | YA CORREGIDO | `tests\test_r10fx110_ventana_frescura_s210.py` existe en la base; lo corrí solo: «3 passed» (`D:\vrp-trabajo\temporales\s213-audit\f\pytest_r10fx110.txt`). |
| R10FX-103 (aviso preventivo del token) | VIGENTE, deuda declarada | `sombra-34.yml` l. 119 a 122 sale con error si el token está vacío; no hay aviso previo al vencimiento. Gravedad 1 sin cambio. |
| R4FD-110 (resubida de artefactos al relanzar) | YA CORREGIDO para la sombra | `sombra-34.yml` l. 183: el nombre lleva `intento-${{ github.run_attempt }}`, no choca al relanzar. En otros workflows: no lo miré. |
| R5C-106 (unión de tandas, repetir en t8) | SIN DATO | No encontré una tanda 8 de la historia de los 34 (la bitácora habla de 7 tandas); no medí la unión. |
| S179-2.8 (#972, página preliminar sin frase) | EN PARTE | La página `preliminar_34.html` se retiró (S183, `index.html` l. 1147) y la presentación de los preliminares tiene frase de Nicolás: «Preliminares, rotulados» (`LOOP_OBJETIVOS.md` de fcca5106e, entrada 2026-11-20 01:20 UTC). #937 y la fila de VIIRS no son de mi eje. |
| S179-3.sin_verificar | No es mío | Lista de hallazgos chicos de S179 de los frentes A, B y D. |
| R10FX-101 | No es mío | Juzgadas y pérdidas aceptadas de los 11 (frente C). |
| R4FD-108, R6FN-102, R6 decisión 3 | No es mío | Vara sellada del laboratorio (frente E). Sólo anoto que el laboratorio no corre (sección 7). |
| D13, D17, D21 | No es mío | Divergencias del detector y del tablero de los 11. |
| S179-2.5, R10FX-108, R10FX-111, R11FY-108, R4C-V201, R5 l. 95, R8FU-111, R8FU-105, R8C-V201, R8C-V203, S105, S213-d.3 | No es mío | Reversión, referencia de MIROVA, `store.py`, copia de Codex y registros de otras rondas. |
| S213-d.8 (#1161 en el barrido del 6-dic 20:43) | No es mío, y SIN DATO | El barrido cubre los 11; a la hora de este informe todavía no corría. |

## 5. SEGUIMIENTOS (fuera de mi eje)

- `experiments/_s172_sombra34/vecinos.yaml` de e956bd923 sigue listando a OlcaParuma (inactiva desde el 17-nov) como vecino de Irruputuncu. Es inofensivo para el revisor; lo anoto por si alguien cuenta vecinos. Confianza CONFIRMADO, gravedad 1.
- `sombra-34.yml` y los textos siguen llamándose «de los 34» con 42 volcanes: cosmético, gravedad 1.
- Las dos corridas rojas de la sombra del 3 y 4-dic (47142837000 y 47367058690) son Parinacota y Guallatiri en «Revisar que salieron records de la via»: la noche de borde de Aqua que arregló #1188. Desde entonces las programadas salen verdes.

## 6. VERIFICADO LIMPIO

- Grillas de los 42: (X0, Y0) es el UTM del lat/lon de `volcanoes.yaml` a 0,1 m o menos y la zona es la de la longitud en los 42 (`m4_salida.txt`, sección 1; control: Antuco corrido 1 km da 1000,0 m). Vara: la regla de los 34 escrita en `grillas_mirova.yaml` l. 79 y 80.
- Vecinos: recalculados aparte con pyproj, coinciden con `vecinos.yaml` en los 42 (2.268 pares); las 2 diferencias (Osorno y Calbuco a 27,5 km) son vecinos de «borde» que el archivo lista a propósito y mi criterio de ±25 km no. Vara: posición del vecino en la grilla, no el archivo mismo.
- Cobertura por día y sensor (3-nov al 2-dic): 0 huecos en los 32 viejos; los 10 nuevos sin huecos del 29-nov al 2-dic (`m1_salida.txt`). Todos los records son del perfil `sombra_34` y de la vía (`no_via={}` en los 42). Vara: un record de la vía por día y sensor, la misma del revisor por trabajo.
- Ventana de 48 h de la vigilancia: la prueba del borde existe y pasa (R10FX-110 arriba).
- Corridas: la programada del 5-dic y la despachada del 6-dic salieron 32 de 32 y 42 de 42 verdes (`run_47569992850.json`, `run_47611113142.json`).
- El laboratorio congelado avisa en su página: `frontend\experimental\index.html` l. 244 a 246 («SERIE CONGELADA: el detector anterior (sombra C0) dejó de correr el 2026-11-23»).
- El revisor por trabajo de la sombra juzga cada día y sensor y no deja verde un día sin pasada ni prueba (`revisar_sombra.py` l. 374 a 397): leído, no mutado.

## 7. El perfil experimental (laboratorio) congelado

- No corre a propósito: `experimental-diario.yml` l. 3 a 13 y l. 34 (sin cron desde el 2026-11-23, decisión D-B de Nicolás); el último dato es «Experimental update Copahue 2026-11-22 21:19 UTC» (commit 6bfbeca50).
- Sus pruebas siguen corriendo: `tests.yml` corre `pytest tests/` entero en cada PR y en cada push a main (l. 13 a 16 y 52); en los insumos, la última corrida verde en main es del 2026-12-06 09:08 UTC. No encontré `skip` en `test_experimental_congelado_s150.py`, `test_laboratorio_paso1_s193.py` ni `test_retiro_sombra_c0_s196.py`. Corrí sólo `test_retiro_sombra_c0_s196.py` sobre la instantánea: 6 pasan y 1 falla porque la instantánea no trae `data/` (`D:\vrp-trabajo\temporales\s213-audit\f\pytest_retiro_c0.txt`); eso es mi entorno, no el código: SIN DATO local, el CI es la evidencia.
- Qué le falta al P0 (`docs/PLAN_EXPERIMENTAL_MEJORAS_S196.md` §2b y §13, l. 608 a 611): (1) series por área y (2) zona nueva esperan D-H (el radio del edificio por volcán) y D-D (áreas de Cordón Caulle); (3) está hecho sólo en VIIRS 750 (S200, resultado nulo en el flanco); (4) espera (3), MEJ-5 y D-H, y pide A45. El visor de radios (artefacto «Radio del edificio volcánico») tiene hoy la colección `radios` vacía: `db_list` devolvió `{"docs":[]}`. Es decir, el P0 está bloqueado por una decisión de Nicolás, no por código.

## 8. FORMAS DE MEJORAR (no implementadas)

1. Vigilancia por pasada y sensor (F-801): que `vigilar_sombra_34.py` tome el máximo de `datetime_utc` por sensor, no el de `processed_utc`, y avise cuando VIIRS (dos satélites) no tenga pasada en 48 h; MODIS sólo con Aqua merece su propio umbral.
2. Renombrar las entradas compuestas (F-802): «Yate-Hornopirén» a «Yate», «Corcovado-Yanteles» a «Corcovado» y, antes de la etapa 2, «Macá-Cay» a «Macá». El guard G9 obliga a cambiar las tres vistas a la vez.
3. Mover el disparador de la sombra a cron-job.org antes de la etapa 2 (F-803, F-811), como pedía el plan de S207.
4. Reprocesar la historia de San Pedro con la grilla de S190 (F-804), o rotular el corte del 3-nov en su gráfico.
5. Extender `data/cobertura/` y su marca a los preliminares (F-805) y el barrido de huecos a la matriz de la sombra (F-806); con 42 volcanes el barrido semanal cuesta lo mismo que una corrida diaria de búsquedas.
6. Una ventana `_recent` para la sombra en el tablero (F-807), como la de los 11.
7. Gracia por volcán nuevo en la vigilancia, usando la fecha en que el volcán entró a la matriz (F-808).

## 9. COSAS QUE FALTAN

- Historia de 2 años para los 10 nuevos (F-813). La sufre el operador que abre un volcán nuevo y no sabe si lo que ve es normal.
- Un procedimiento escrito para sumar volcanes: hoy depende de acordarse de despachar la sombra al mergear (F-808), de recalcular vecinos y de 13 archivos de prueba con conteos fijos (bitácora S212, `tasks/LOOP_OBJETIVOS.md` l. 586 de fcca5106e). Lo sufre quien haga la etapa 2.
- Una decisión sobre Olca-Paruma y Putana frente al ranking 2023 (F-812 a), y otra sobre los volcanes dentro de la grilla de un Tier A. La sufre Nicolás si la etapa 2 parte sin ella.
- Un aviso, en la tarjeta del preliminar, de que MODIS no miró (F-805). Lo sufre el operador en noches como el 4 y 5-dic.

## 10. PRUEBAS DE CAMPO

1. Abrir en el tablero la tarjeta «Yate-Hornopirén» y la de «Hornopirén» con una pasada que tenga calor en Hornopirén (cuando ocurra): ¿el VRP aparece en las dos? Decide el renombre y si hace falta la marca de vecino en la tarjeta (F-802).
2. Abrir San Pedro con «historia completa» y el modo distancia: ¿se ve el corrimiento del 3-nov? Decide si reprocesar o rotular (F-804).
3. Abrir el tablero en el computador del turno y medir memoria y tiempo de carga hoy y dentro de un mes (F-807). Decide la prioridad de la ventana `_recent`.
4. Revisar el issue que abra la vigilancia la próxima vez que se agregue un volcán sin despachar (F-808): confirma que la falsa alarma existe y cuánto dura.
5. Mirar los artefactos `sombra34-*-intento-*` de la corrida del 5-dic: ¿qué excusa dejó verde el 4 y 5-dic sin MODIS? Desbloquea la parte SIN DATO de F-801.

## 11. SIN DATO

- La excusa exacta con que el revisor dejó verdes los días sin MODIS (no bajé artefactos).
- R5FB-106 (rótulo en el mapa general): no lo ejecuté en un navegador.
- R5C-106: no encontré la tanda 8.
- Crecimiento del repositorio por la sombra de 42: no lo medí; S207 dio 4,4 MB por semana con 32.
- Memoria y tiempo de carga del tablero (F-807): no medí en un navegador.

## 12. FUERA DE ALCANCE

El detector de la vía, la sombra de los 11, las guardias K, las vigilancias contra MIROVA, la vara sellada del laboratorio y el tablero de los 11.
