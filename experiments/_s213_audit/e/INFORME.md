# Auditoría S213, frente E: los cierres escritos desde S179

## 1. Encabezado

- Hora del servidor al empezar: Sun, 06 Dec 2026 09:31:40 GMT (de `D:\vrp-trabajo\temporales\s213-audit\insumos\HORA_SERVIDOR.txt`). Hora del servidor al terminar: Sun, 06 Dec 2026 11:18:58 GMT (header `Date` de `gh api -i repos/MendozaVolcanic/VRP-chile`, la única llamada a GitHub de esta auditoría).
- Código medido: main e956bd92364a2f460b7097304c1cad1003b9fc8d (ficha v1.160). Documentos del loop: loop/activo fcca5106e906655bef75194ce1f3429c4a8586dd. Todo número de este informe se midió sobre esos dos commits (con `git show` o con las instantáneas `D:\vrp-trabajo\temporales\s213-audit\main\` y `...\loop\`). Nada de lo medido es «posterior a la base».
- Modelo: Claude Opus 5.5 (claude-opus-5-5). Esfuerzo: presupuesto de razonamiento bajo, según la configuración de esta sesión (no lo puedo leer desde dentro con más precisión).
- CARPETA: `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\e\`. Temporal: `D:\vrp-trabajo\temporales\s213-audit\e\`.
- Qué NO miré, para que mi silencio no se lea como «todo bien»:
  - De los 347 cierres que encontró mi censo, verifiqué uno por uno 31 de la puerta de entrada y unos 25 más elegidos por peso (CLAUDE.md, encabezados de divergencias, actas de Codex, bloque S213, memoria). Los otros ~290 (sobre todo frases «issue cerrado» y «sesión cerrada» de los bloques de arranque S180 a S212, y 17 filas de `docs/superpowers/specs/2026-10-24-programa-replica-por-sensor.md`) quedaron sólo inventariados en `censo_e.json`, sin veredicto.
  - `docs/CLAUDE_HISTORIA.md` (16 filas) y `tasks/DECISIONES_34_S187.md` (9 filas «RESUELTA POR LOS HECHOS» y «OBSOLETA»): leídas, no verificadas contra el código.
  - No re-corrí ninguna métrica de paridad contra MIROVA (no usé `banco_paridad.py`): ninguno de los cierres que verifiqué lo necesitaba. Por eso tampoco usé las referencias `latest_consolidado.csv` ni `registro_vrp_ocr.csv`.
  - No llamé a NASA ni a CMR: lo que depende de saber qué pasadas existieron en NASA (por ejemplo, si Aqua de verdad no tomó a Isluga del 3 al 5 de diciembre) queda SIN DATO.
  - No leí ningún PDF: ningún cierre que verifiqué dependía de una cita de paper.

## 2. En una pantalla

1. Un cierre que apaga trabajo sigue en pie aunque es falso: la regla de reversión de MODIS dice que el `git revert` del encendido «hoy es limpio»; simulado sobre la base, choca en 14 archivos (13 y 10 en los dos de VIIRS). La reversión está suspendida, así que hoy no muerde, pero es el mecanismo que nombran CLAUDE.md y las dos reglas (701).
2. La ficha pública dice que la pérdida de píxeles saturados «no cambia lo publicado» porque sólo afecta a K. El código de la vía documenta lo contrario en MODIS: un píxel del cráter saturado en las bandas 22 y 21 queda sin valor y se rellena con vecinos más fríos (702).
3. Dos cierres de actas de Codex se dieron por hechos y no lo están: R8FU-111 (el mutante «NRT reemplaza NRT» sobrevive a las 32 pruebas, también a las de #1177) y dos revisiones condicionadas cuyo disparador ya ocurrió sin que nadie las registrara (703, 707).
4. La memoria del proyecto y los encabezados del catálogo de divergencias dicen un estado viejo: la memoria lista 4 divergencias abiertas; el catálogo tiene 19 encabezados con «ABIERTA», y 4 de ellos contradicen su propio cuerpo (704, 705).
5. Lo que sí se sostiene con datos de hoy: los 11 Tier A tienen el 100 % de su historia con la vía; VIIRS no tiene ningún record de día; la sombra de los 34 es toda de la vía; el plazo de las guardias está cumplido en los tres sensores y su informe de cierre declara bien su alcance. El censo de cierres de S145 habría visto 6 de los 347 cierres escritos desde S179.

## 3. Cómo se midió (el instrumento)

**Censo propio** (`censo_e.py`, salida `censo_e_salida.txt`, filas en `censo_e.json`). Toma sólo las líneas AGREGADAS desde la última foto anterior a S179 (`git diff -U0`, main de 62977b4dc a e956bd923 y loop/activo de deb8288e7 a fcca5106e, en `docs/`, `tasks/` y `CLAUDE.md`), más los archivos de la memoria del proyecto modificados desde el 2026-11-11 (88 archivos). Busca 11 tipos de palabra de cierre (cerrado, agotado, no reabrir, fiel, irreducible, FALSO, OBSOLETA, RESUELTO, refutado, descartado, efecto nulo).
- Pregunta 1 del instrumento: si los cierres estuvieran todos mal, ¿el censo lo vería? No: sólo los inventaria. Es un piso; un cierre escrito con otras palabras no aparece.
- Pregunta 2: control positivo y negativo dentro del script (sale con error si fallan); pasó.
- Resultado: 347 filas (202 del loop, 104 de main, 41 de la memoria); 207 sin respaldo citable en la misma línea. **Cuánto más que el instrumento de partida**: el censo de S145 (`experiments/_s145_censo_cierres/censo.py`, 5 documentos y sus 11 patrones) vería 6 de estas 347 filas. El grueso está en `tasks/LOOP_OBJETIVOS.md` (53), los bloques de arranque (~75), la ficha (11), las actas (20) y la memoria (41), que el censo de S145 no barre.

Además encontré cierres por otro camino que el censo no ve: el «hoy es limpio» de la regla de reversión (701) está en `experiments/`, fuera de las carpetas del censo; la contradicción de la saturación (702) salió de leer el código; los encabezados mixtos (705) salieron de un script propio.

## 4. Hallazgos (lo peor primero)

### 702. Saturación: la ficha dice que sólo afecta a K; la vía MODIS pierde igual el píxel doblemente saturado
- TÍTULO: La ficha pública declara que perder píxeles saturados «no cambia lo publicado»; el código de producción dice que sí puede.
- ARCHIVO:LÍNEA: `docs/FICHA_SDA_VRP_CHILE.md:36` (límite ii); `pipeline/mirova_v750_codigo.py:1062-1067`, `:1085`, `:1264-1270`; `pipeline/process_modis.py:257`; `docs/MIROVA_DIVERGENCES.md:2982` (D24). Todo en main e956bd923.
- QUÉ PASA: En una fuente de lava o un flujo, el píxel del cráter es el más caliente y puede saturar la banda de 4 µm de MODIS. La vía lee MODIS con el lector de K (`read_modis_l1b`, que deja en NaN todo DN mayor que 32767) y usa la banda 21 donde la 22 satura; si saturan las dos, el píxel queda sin valor. El propio docstring de la vía lo dice, TEXTO, `pipeline/mirova_v750_codigo.py:1065-1067`: «la interpolación lineal rellena el hueco con los vecinos, más fríos: el detector ve una noche tranquila y publica 0 MW, o una fracción de la potencia». Pero la ficha, TEXTO, l. 36, cierra el hallazgo F1V-115 así: «Hoy K es sólo la guardia, así que no cambia lo publicado; pesaría si se revirtiera a K». Y D24 (que dice que el paper conserva los saturados, gravedad 3) sólo tiene marcas que hablan de K; ninguna dice que aplica a la vía.
- CÓMO SE VE EN EL DASHBOARD: en la noche más caliente, una potencia baja o cero, con la marca «cráter no medido» (`frontend/crater_no_medido.js:48` lee `px_mir_hueco_crater`). El operador ve la marca; lo que no ve es que la ficha y el acta le aseguran que esto no ocurre en producción.
- CÓMO REPRODUCIRLO: leer las líneas citadas en la instantánea de main (copiadas en `lecturas_citadas.txt`). No hay en la ventana una pasada real con las dos bandas saturadas: el efecto es latente.
- CONFIANZA: CONFIRMADO (contradicción leída). SOSPECHA que no haya pasadas así en la historia: no lo medí.
- GRAVEDAD: 3. Toca justo la decisión de alerta en un paroxismo; la marca del tablero lo mitiga.
- Dónde propagar la rebaja: `docs/FICHA_SDA_VRP_CHILE.md:36`; `docs/ACTA_CIERRE_AUDITORIA_CODEX_2026-11-24.md:44` y `:77`; D24 (`docs/MIROVA_DIVERGENCES.md:2982`, falta marca de la vía); `grep -rn "F1V-115"` da sólo esos tres lugares en main.

### 701. «Hoy es limpio»: el revert del encendido choca en 14 archivos
- TÍTULO: La regla de reversión de MODIS dice que el `git revert` del PR de encendido es limpio; hoy choca en 14 archivos, y los de VIIRS en 13 y 10.
- ARCHIVO:LÍNEA: `experiments/_s171_modd_adopcion/REGLA_REVERSION_MODD_BORRADOR.md:244` (e956bd923); `experiments/_s176_v375e_adopcion/REGLA_REVERSION_V375E_BORRADOR.md`, §4.3 («Cómo»); `CLAUDE.md:38`.
- QUÉ PASA: Si la vía empezara a callar alertas, el plan es volver a K revirtiendo el PR que la encendió. La regla de MODIS, TEXTO, l. 244: «Si el revert choca: hoy es limpio (simulado el 2026-11-02 ...)». Simulé el `git revert -m 1` de los tres merges de encendido sobre la base con `git merge-tree` (mezcla de tres vías en memoria, sin tocar el checkout): #934 (MODIS) choca en 14 archivos, entre ellos `nrt.yml`, `CLAUDE.md`, la ficha, la propia regla y 7 archivos de `tests/`; #974 (VIIRS 375) en 13; #983 (VIIRS 750) en 10. El pedido de S179 (decisión 5 y §5 de `docs/AUDIT_S179.md`: corregir «hoy es limpio», nombrar el apagado del flag como camino principal y registrar #959) sigue sin hacer en la regla (0 apariciones de «#959» en ella). La bitácora sí nombra el apagado del flag (`tasks/LOOP_OBJETIVOS.md`, 2026-11-11 13:22 UTC), pero CLAUDE.md, TEXTO, l. 38, sigue nombrando «`git revert` del PR de cada sensor».
- CÓMO SE VE EN EL DASHBOARD: invisible. Se vería el día de una reversión: la sesión tendría que resolver a mano 10 a 14 conflictos el mismo día, con pruebas incluidas.
- CÓMO REPRODUCIRLO: `bash C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\e\revert_simulado.sh` (salida `revert_simulado_salida.txt`). Pregunta 1: si el revert chocara, ¿lo vería? Sí, `merge-tree` lista los archivos. Pregunta 2: control: el mismo revert aplicado sobre el propio merge da código 0 (limpio) en los tres casos.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD: 2. La reversión está suspendida desde S192 (`docs/MISSION.md:7`), así que hoy no tuerce ninguna alerta; pesaría el día que se levante la suspensión.
- Dónde propagar: las dos reglas (§4.3), `CLAUDE.md:38`, `docs/MISSION.md` (marca S192), `docs/PROPUESTA_REVERSION_VIA_A_K_S192.md` (la condición 2 de la suspensión debería exigir el mecanismo).

### 703. R8FU-111: el cierre «se cierra con las pruebas del arreglo» no se cumplió entero
- TÍTULO: El mutante que deja a un NRT reemplazar a otro NRT sobrevive a las 32 pruebas de persistencia, también a las de #1177.
- ARCHIVO:LÍNEA: `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA8_2026-12-02.md:84` y `:106` (decisión 5, TEXTO: «111 se cierra con las pruebas de la decisión 1»); `pipeline/store.py:722-725`; `tests/test_store_reemplazo_r8fu101_s209.py`.
- QUÉ PASA: NASA publica primero la versión rápida (NRT) y días después la definitiva (Standard); el store reemplaza la NRT por la Standard sin que nadie lo pida. Codex mostró (R8FU-111) que dos cambios dañinos de ese código pasaban todas las pruebas: (M1) que la clave del record olvide el sensor, y (M4) que una NRT pueda reemplazar a otra NRT. Medí los dos sobre la base: M1 ya muere (lo mata `test_identidad_conserva_otro_sensor`, de #1177); **M4 sigue vivo**: 32 de 32 pruebas pasan con él. El acta sigue diciendo «ABIERTA» en la tabla (l. 84) y el ID no aparece en ningún otro documento.
- CÓMO SE VE EN EL DASHBOARD: invisible hoy (el código vigente no hace M4). Si un cambio futuro lo introdujera, una NRT reprocesada podría pisar una alerta ya publicada sin que una prueba se pusiera roja.
- CÓMO REPRODUCIRLO: `python C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\e\mutar_store_r8fu111.py M4` (y `NADA`, `M0`, `M1`; salida `mutar_store_r8fu111_salida.txt`). La mutación se aplica en memoria, sin tocar ningún archivo. Controles: sin mutación, 32 pasan (código 0); M0 (el reemplazo nunca ocurre) lo matan (código 1). Corre 3 archivos de prueba, uno tras otro, con `-p no:cacheprovider` y `--basetemp` en mi temporal.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD: 2 (cobertura de pruebas; no hay defecto instalado).

### 704. La memoria del proyecto da un estado viejo de lo abierto y de lo cerrado
- TÍTULO: MEMORY.md lista 4 divergencias abiertas, dice que no hay plan de Codex y fija el cierre de sesión al 50 %: las tres cosas contradicen los documentos de hoy.
- ARCHIVO:LÍNEA: `C:\Users\nmend\.claude\projects\C--Users-nmend-OneDrive-Escritorio-claude-Volcanologia-VRP-Chile\memory\MEMORY.md:83`, `:77`, `:57`.
- QUÉ PASA: La memoria es lo que una sesión nueva lee primero. TEXTO, l. 83: «catálogo vivo (abiertas D2, D3, cara-posición D11, D12 congelada)». El catálogo en la base tiene 19 secciones con «ABIERTA» en el encabezado (D13, D17, D18, D19, D21 a D26, D28 a D36), entre ellas D24 (saturación, gravedad 3) y D36 (lo que la vía decide fuera del código de MIROVA). CLAUDE.md l. 295 dice además «D9 no está cerrada», que la memoria no nombra. TEXTO, l. 77: «pedido de Nicolás; aún no hay plan», cuando hubo once rondas de Codex con acta. TEXTO, l. 57: «cerrar al 50 % del contexto», mientras el CLAUDE.md global de Nicolás fija para VRP Chile «no antes de 550 mil».
- CÓMO SE VE EN EL DASHBOARD: invisible. Se ve en el trabajo: una sesión nueva cree cerradas divergencias abiertas.
- CÓMO REPRODUCIRLO: `python ...\encabezados_divergencias.py` (conteo de encabezados) y las líneas copiadas en `lecturas_citadas_2.txt`.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD: 2.

### 705. Encabezados del catálogo de divergencias que contradicen su cuerpo
- TÍTULO: CLAUDE.md manda leer el estado de cada D en su encabezado; cuatro encabezados dicen lo contrario de su marca más reciente, y uno dice «pendiente» de algo resuelto en S118.
- ARCHIVO:LÍNEA: `docs/MIROVA_DIVERGENCES.md:3430` (D32), `:2885` (D21), `:3196` (D30), `:3563` (D34), `:1677` (D11), `:1898` (nota S105), `:3523` (D33); `CLAUDE.md:295`.
- QUÉ PASA: D32 titula «nosotros publicamos un recorte ... ABIERTA», y su marca S186 (l. 3436) dice «RESUELTA en producción en los tres sensores»: hoy la vía publica la suma, como MIROVA (CLAUDE.md A10). D34 titula «difiere de producción en 10 de 13 puntos», y su marca S186 dice que producción ES ese port. D21 y D30 llevan ABIERTA y ADOPTADA o RESUELTA en el mismo encabezado. D11 lleva «CERRADA S114, CONDICIONADA S138» y marcas que dicen que la condición cayó. La nota S105 se titula «decisión pendiente» y su cuerpo dice «OFF desde S118». D33 dice desde S172 que si aplica a la vía está «SIN VERIFICAR»; el código lo contesta: la vía MODIS usa una sola longitud de onda, 3,959 µm, para la MIR fusionada (`pipeline/mirova_v750_codigo.py:102` y `:173`), así que la mezcla de longitudes de onda de K no se repite (lectura mía del código, sin medir magnitudes).
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `python C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\e\encabezados_divergencias.py` (salida `encabezados_divergencias_salida.txt`). Es un piso: sólo ve marcas que usan las palabras de estado (D34 salió por lectura, no por el script).
- CONFIANZA: CONFIRMADO.
- GRAVEDAD: 1.

### 707. Revisiones condicionadas de actas cuyo disparador ya ocurrió y nadie registró
- TÍTULO: Dos cierres de actas de Codex quedaron «aceptados con revisión cuando pase X»; X pasó y no hay rastro de la revisión.
- ARCHIVO:LÍNEA: `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA8_2026-12-02.md:105` (R8FU-105, decisión 4); `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA6_2026-11-28.md:58` (R6C-102, 103 y 109, decisión 2).
- QUÉ PASA: (a) R8FU-105, TEXTO: «revisar si se decide la opción conservadora de la decisión 3». Nicolás eligió «Conservadora» el 2026-12-03 y #1185 la implementó: el store ahora guarda el Standard como `standard_alternativo` (`pipeline/store.py:744-768`), lo que cambia en parte el límite que R8FU-105 aceptaba («el JSON no guarda la versión sustituida»). La última mención del ID es del bloque S209 (l. 106), anterior a #1185. (b) R6, decisión 2: «revisar si un log muestra `LANCE_RESPALDO_SIN_RESPUESTA` por presupuesto agotado en una caída real»; los bloques S205 y S206 lo repiten como pendiente y nada lo da por hecho. Afecta la trazabilidad, no a producción.
- Corrección de mi propio borrador: había puesto aquí también R5C-106 («repetir la medición en t8»). Es falso: `tasks/BLOQUE_ARRANQUE_S203.md:79` (loop fcca5106e), TEXTO: «R5C-106 en t8: la rama del run viene del intento bueno (commit 12:33 UTC, parcial borrada a las 11:21)». Se hizo; sólo falta en el acta.
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `git grep -c "<ID>" e956bd923 -- docs scripts tests CLAUDE.md experiments pipeline` y en fcca5106e `-- tasks` (salida `menciones_ids_salida.txt`).
- CONFIANZA: CONFIRMADO que no hay registro; SOSPECHA que la revisión no se hizo (pudo hacerse sin escribirla).
- GRAVEDAD: 1.

### 706. Un número con «hoy» sin fecha dentro de una regla de CLAUDE.md
- TÍTULO: A119 dice «son 5 hoy» sobre una medición de S151.
- ARCHIVO:LÍNEA: `CLAUDE.md:214` (main e956bd923).
- QUÉ PASA: TEXTO: «"0 alertas MODIS dependen del OCR" es falso, son 5 hoy». El «hoy» es de S151 (octubre); desde entonces cambió el detector y la historia se reprocesó. La regla A90 del propio proyecto pide proporción y ventana para un conteo sobre un corpus vivo. No lo re-medí.
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `sed -n 214p CLAUDE.md`.
- CONFIANZA: CONFIRMADO (lectura); el valor actual es SIN DATO.
- GRAVEDAD: 1.

### 708. Un acta dice ABIERTA lo que se arregló al día siguiente, sin marca
- TÍTULO: R9FW-103 sigue «ABIERTA, arreglo propuesto» en el acta de la ronda 9; #1180 lo arregló el 2026-12-03.
- ARCHIVO:LÍNEA: `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA9_2026-12-02.md:61`; arreglo en `scripts/cobertura_publicada.py:168` y `tests/test_r9fw103_dia_cerrado_s210.py`; ficha v1.147.
- QUÉ PASA: un acta es un registro de un momento y puede quedar así; pero el resto del repo (ficha, bitácora) sí dice que está arreglado, y un lector del acta sola cree que sigue abierto. Mismo patrón en `docs/AUDIT_S179.md:37`: la decisión 2 no dice que Nicolás eligió «Deja el plazo» (bitácora, 2026-11-11 06:09 UTC).
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `git grep -n "R9FW-103" e956bd923`.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD: 1.

## 5. Pendientes heredados de la puerta de entrada (31 filas: 15 con la letra E y 16 SIN_FRENTE)

| Fila | Veredicto | Evidencia de hoy |
|---|---|---|
| S179-2.2 (plazo de reversión, enmienda) | YA RESUELTO por decisión | Nicolás, «Deja el plazo», bitácora 2026-11-11 06:09 UTC (`LOOP_OBJETIVOS.md` l. 1522 en fcca5106e). El plazo se cumplió en los tres sensores: `data/audit_continuous/guardia_{modis,v375,v750}_latest.json` dicen `fase: plazo_cumplido` (48, 53 y 51 protegidas de 29). |
| S179-2.3 (cinco condiciones de VIIRS §5) | YA CORREGIDO | Hechas en S179 07:00 UTC (bitácora: navegador, paso de `nrt.yml`, tiempo del NRT, excepción §12.6, aviso a consumidores); el paso está en `.github/workflows/nrt.yml:438-451`. La condición de tres noches de guardia se saltó por decisión explícita de Nicolás (bitácora, 2026-11-11 ~13:05 UTC). |
| S179-2.5 (mecanismo de reversión) | VIGENTE | Hallazgo 701. |
| S179-5.1 (regla MODIS: «hoy es limpio», apagado del flag, #959) | VIGENTE | Hallazgo 701 (l. 244 sin cambio; «#959» no aparece en la regla). |
| S179-5.2 (regla VIIRS: plazo por volcanes, intervalos, cota de un caso, cinco condiciones) | EN PARTE | Plazo por volcanes: superado por «Deja el plazo». Cinco condiciones: hechas. Intervalos y cota (ii) «de un caso»: no hechos (la palabra «intervalo» no aparece en la regla). Hoy no pesa: plazo cumplido y reversión suspendida. |
| R3 F1V-115 (saturación) | EN PARTE (el límite está declarado, con el alcance equivocado) | Hallazgo 702. |
| R11FY-103 y V201 (decisión 2) | YA CORREGIDO (existencia) | #1194 mergeado 2026-12-06 03:29 UTC (`insumos\prs_mergeados_40.json`); prueba `tests/test_r11fy103_pendiente_no_medida_s212.py` en main. No re-corrí sus mutaciones. |
| R4FD-108 (vara S194) | no era un cierre: límite aceptado | Sin medir hoy (SIN DATO). |
| R4FB-105 g1 («ya cerrados R4FB-105, V202 y R4FEF-101 en #1121») | VERIFICADO | #1121 cambia `frontend/miniaturas.js` y agrega `tests/test_miniaturas_rotulo_r4fb.py`, que nombra R4FB-105 y V202; R4FEF-101 es de las miniaturas (registro de Codex), el mismo archivo. |
| R5C-103, R5FA-V201, R5FA-108 | YA CORREGIDO | `experiments/_s196_lab_piso/chequeo_perfil_r5c103.py` y su salida, citados en `RESULTADO_CALIBRAR_S203.md` l. 14-15. |
| R5C-106 (SIN_FRENTE, es mío) | YA CORREGIDO | Medido en t8: `tasks/BLOQUE_ARRANQUE_S203.md:79`. El acta no lo marca (mismo patrón que 708). |
| R6FN-102 | YA CORREGIDO en la lectura | #1148 mergeado 2026-11-28; no releí la lectura. |
| R6 decisión 2 (R6C-102, 103, 109) | SIN EVIDENCIA de la revisión | Hallazgo 707 (b). |
| R6 decisión 3 (cargador de la vara) | VIGENTE, sin dueño ni fecha | No encontré un «segundo intento del laboratorio» con pre-registro nuevo después del 2026-11-28 (búsqueda de «segundo intento» en la bitácora). |
| R8FU-111 (SIN_FRENTE, es mío) | EN PARTE | Hallazgo 703. |
| R8FU-105 (SIN_FRENTE, es mío) | EN PARTE | Hallazgo 707 (a). |
| R9FW-103 | YA CORREGIDO | Hallazgo 708 (el acta no lo marca). |
| D11 (encabezado mixto) | VIGENTE (documental) | Hallazgo 705. |
| D13 | EN PARTE | El título sigue diciendo «31 % de la magnitud» (con marca S146: son records; en magnitud 70,7 %). La cerca sigue en el código (`frontend/index.html:1368`). Los dos números se midieron en S145 sobre la historia de K; la historia de hoy es de la vía y no se re-midió. |
| S105 nota pendiente (SIN_FRENTE, es mío) | YA RESUELTO en su cuerpo (OFF desde S118) | Hallazgo 705: el título dice «pendiente». |
| R10FX-108, R10FX-110, R10FX-111 y V201 | no son de mi eje | Frescura y pruebas de vigilancia (frente C). Para el registro: #1186 y #1182 están mergeados. |
| R11FY-108 | no es de mi eje | Pruebas del alternativo. |
| R4FD-110, R4C-V201 | no son de mi eje | Servicio de GitHub y copia de Codex. |
| R5 g1, R8C-V201, R8C-V203 | no son de mi eje | Deuda de gravedad 1 declarada, sin cierre. |
| S213-d.3 (R11FY-102) | no es de mi eje | Se arregla en paralelo (store.py). |
| S213-d.8 (#1161, barrido del domingo 20:43 UTC) | SIN DATO | Ocurre después de la hora de esta auditoría (09:31 UTC). |

## 6. SEGUIMIENTOS (fuera de mi eje)

- **Records K de 34 volcanes dentro de la carpeta de producción.** `data/mirova_equivalent/` tiene 2.843 records sin `via_codigo_mirova` True, todos de los volcanes que no son Tier A, entre 2026-04-17 y 2026-04-24, varios con `vrp_mw` > 0 (por ejemplo Laguna del Maule, VIIRS 375, 20). Salida: `records_sin_via_salida.txt`. Si algo del tablero lee esa carpeta para los 34, publicaría K como si fuera producción. SOSPECHA; frente A (tablero).
- **La ficha pública tiene texto corrupto.** `docs/FICHA_SDA_VRP_CHILE.md:125-128` y `:132` (v1.78 y v1.82 a v1.85) dicen «lÃ³gica de detecciÃ³n»: doble codificación UTF-8, entrada en los commits `0fca205b5` y `8ac732d85` (S195). Es el documento CPLT. CONFIRMADO; frente B.
- **La guardia K de MODIS duplica una pasada.** En `data/guardia_k_modis/Isluga.json` el 2026-11-30 hay Terra 01:30 y 01:35; producción tiene sólo 01:30 (`isluga_aqua_1196_salida.txt`). Probablemente el volcán cae en dos gránulos contiguos. SOSPECHA; frente C o D.
- **D33 se puede cerrar para la vía** con la lectura del hallazgo 705 (una sola longitud de onda en la MIR fusionada); queda medirlo.

## 7. VERIFICADO LIMPIO

- **Toda la historia de los 11 Tier A es de la vía** (`docs/MISSION.md`, ficha v1.25): 0 records sin `via_codigo_mirova` True en los 11, sobre 78.921 records de `data/mirova_equivalent` en e956bd923. Comando: `python ...\records_sin_via.py`. Vara: el campo del record, no un documento. Control: la suma de records sin la marca (2.843) es igual a la de `conteo_dia_y_via.py` (518 + 1.163 + 1.162).
- **«No hay records VIIRS de día en ningún conjunto»** (bitácora l. 963, S189): 0 de 30.551 (VIIRS 375) y 0 de 31.888 (VIIRS 750) en producción; 0 en la sombra de los 34. Dos lecturas independientes (dayflag y cenital solar). Control positivo: MODIS da 776 records de día en producción. Comando: `python ...\conteo_dia_y_via.py`.
- **«Los 34 de la vista preliminar son todos de la vía»** (bitácora l. 1389): `data/sombra_34`, 8.769 records de 42 volcanes, todos con `via_codigo_mirova` True. Mismo comando.
- **El cierre de la guardia MODIS** (`experiments/_s171_modd_adopcion/s198_cierre/INFORME_CIERRE_GUARDIA_MODIS.md`) declara bien su alcance: dice que 29 de las 30 protegidas son de Chillán y que para otros volcanes es SIN DATO. Es el modelo de cierre que el resto debería copiar.
- **#1196 «no es una guardia caída»** (bloque S213, l. 20): producción tampoco tiene noches MODIS de Isluga después del 2026-12-02 (`isluga_aqua_1196_salida.txt`, 2026-11-26 a 12-06; control: las 7 noches anteriores aparecen en los dos). Lo que la guardia no ve, producción tampoco. Si Aqua tomó o no esas noches queda SIN DATO (no consulté NASA).
- **«Fui no apunta al Mocho-Choshuenco»** (bloque S213 §e): la pasada del 2026-11-30 05:54 (VIIRS NOAA-20, 0,24 MW) está a 8,4 km de Fui con rumbo 26° (NNE); el Mocho está al OSO de Fui según `volcanoes.yaml`.
- **«El experimental no corre a propósito»** (bloque S213 §e): decisión D-B de Nicolás del 2026-11-23, escrita en `docs/PLAN_EXPERIMENTAL_MEJORAS_S196.md:635` y `:648`.
- **Rutas citadas como respaldo**: las 50 rutas distintas que citan CLAUDE.md, MEMORY.md y el bloque S213 existen en la base, y la única cita con línea (`pipeline/process_modis.py:1356`, A100) cae donde dice. Comando: `python ...\rutas_claude_md.py`; control: una ruta inventada sale FALTA.

## 8. SIN DATO

- Si Aqua tomó a Isluga de noche del 3 al 5 de diciembre: requiere CMR o LANCE, que esta auditoría no consulta.
- El valor de hoy de «alertas MODIS que dependen del OCR» (A119).
- Si hay pasadas reales con las bandas 21 y 22 saturadas en la historia de la vía (702).
- Si la revisión de R8FU-105 y de R6 decisión 2 se hizo sin dejar escrito.
- Los ~290 cierres del censo que no verifiqué uno a uno (sección 1).

## 9. FUERA DE ALCANCE

El código del pipeline como tal (ya lo auditó Codex en once rondas), el tablero, las métricas de paridad y la cobertura de NASA. Los toqué sólo cuando un cierre dependía de ellos.

## 10. FORMAS DE MEJORAR (cada una atada a un hallazgo o medición)

- **Cada cierre con «revisar si pasa X» debería tener un dueño que mire X.** Hoy esas condiciones viven en una celda de tabla de un acta y nadie las vuelve a leer (707). Una lista corta, por ejemplo una sección del bloque de arranque, con disparador, dueño y fecha, y un `git grep` del ID al cerrar cada sesión.
- **Medir los cierres del tipo «hoy es limpio» en el momento de usarlos, no al escribirlos.** El `merge-tree` de `revert_simulado.sh` tarda segundos; podría correr en la vigilancia de las guardias y decir cuántos archivos chocan (701).
- **Un solo lugar dice el estado de cada divergencia.** O el encabezado se reescribe al agregar una marca que cambia el estado, o CLAUDE.md deja de mandar leer el encabezado (705). El script `encabezados_divergencias.py` sirve de control.
- **La memoria debería apuntar al catálogo y no copiar su lista de abiertas** (704): una lista copiada envejece sola.
- **Los límites que se declaran en la ficha deberían decir a qué detector aplican, con la línea de código** (702).
- **Copiar el formato del informe de cierre de la guardia MODIS**: qué dice, qué no dice, y con qué denominador (VERIFICADO LIMPIO).

## 11. COSAS QUE FALTAN

- Un registro vivo de cierres con condición (disparador, dueño, fecha). Lo sufre la sesión que hereda el loop: hoy tiene que releer once actas para saber qué quedó pendiente.
- Una prueba que mate el mutante M4 de `store.py` (NRT sobre NRT). Lo sufre quien toque `store.py` después (703).
- Una marca en D24 de que la vía MODIS también pierde el píxel doblemente saturado, y una medición de cuántas pasadas de la historia tienen `px_mir_hueco_crater` > 0 en noches con alerta. Lo sufre el operador en un paroxismo (702).
- Que el mecanismo de reversión que nombra CLAUDE.md sea el que funciona hoy (apagar el flag), con su comprobación A89. Lo sufre la sesión que tenga que revertir (701).

## 12. PRUEBAS DE CAMPO

- **Saturación en una erupción real.** Buscar en la historia de la vía las pasadas MODIS nocturnas con `px_mir_hueco_crater` > 0 en Villarrica y Chillán, y compararlas con la potencia que publicó MIROVA esa misma pasada. Decide si 702 es latente o ya ocurrió. Desbloquea la gravedad de D24 para la vía.
- **Simulacro de reversión sin publicar.** En un worktree desechable, apagar el flag de un sensor y correr el NRT de un volcán sin push; medir qué cambia en el tablero local. Decide qué mecanismo nombrar en CLAUDE.md (701) y desbloquea la condición (2) de la suspensión.
- **Isluga en Aqua.** Mirar en LANCE si hubo pasadas nocturnas de Aqua sobre Isluga del 3 al 5 de diciembre. Decide si #1196 se cierra como hueco de NASA o como guardia ciega.
- **Los 34 en abril.** Abrir en el tablero publicado un volcán de los 34 (por ejemplo Laguna del Maule) y ver si muestra pasadas del 17 al 24 de abril de 2026. Decide si los 2.843 records K de `data/mirova_equivalent/` están a la vista del operador.

## Archivos de esta auditoría

Todos en `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\e\`: `censo_e.py` (+ `censo_e_salida.txt`, `censo_e.json`), `revert_simulado.sh` (+ salida), `mutar_store_r8fu111.py` (+ salida), `encabezados_divergencias.py` (+ salida), `rutas_claude_md.py` (+ salida), `conteo_dia_y_via.py` (+ salida), `records_sin_via.py` (+ salida), `isluga_aqua_1196.py` (+ salida), `lecturas_citadas.txt` y `lecturas_citadas_2.txt` (las líneas citadas, copiadas de la base), `menciones_ids_salida.txt`, `hallazgos.py` y `hallazgos.csv`.
