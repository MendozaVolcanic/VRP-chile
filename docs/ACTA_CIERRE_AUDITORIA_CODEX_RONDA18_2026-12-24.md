# Acta de la auditoría externa con Codex, ronda 18

**Aprobada por Nicolás el 2026-12-24** en las filas 1, 2, 4 a 7 y 10 de la tabla «Acta», con su recomendación. La 3 está
aprobada sólo en lo que no toca `pipeline/process_*.py`. De la 8 se aprobó medir primero cuántos avisos daría; aplicar la
alarma está sin decidir. La 9 (menores) no tiene decisión propia; sus pruebas
entraron en #1428. Escrita por S235 a partir de los pases ciegos y las
confrontaciones de Codex de los frentes A y B y de los veredictos de seis verificadores Claude de contexto limpio, y subida al
repo por S237 el mismo día. En `docs/ESTADO_HALLAZGOS_CODEX.md` sus hallazgos llevan el prefijo de la ronda (R18-A-01 es el
A-01 de esta acta), porque la ronda 17 usó los mismos números. El estado de cada hallazgo se comprobó contra `main`
`a6c2693fb` (ficha v1.371, 2026-12-25), con #1428, #1429, #1430, #1431 y #1434 dentro.

## Por qué existe este documento

Las rondas anteriores enseñaron que cada arreglo cierra el caso que lo motivó y puede abrir otro al lado. Entre el 21 y el 24 de diciembre cambió cómo llegan las pasadas al tablero y quién avisa cuando faltan, y el laboratorio pasó a tener productos que una persona de turno puede mirar. La ronda hizo dos preguntas:

- **Frente A, los arreglos de los últimos días.** ¿Qué pasada se puede perder, o publicar tarde, sin que nadie avise, y qué hueco abrió cada arreglo (#1406, #1411, #1417, #1418)?
- **Frente B, el laboratorio frente al operador.** ¿Puede alguien de turno leer calma, o una alerta, donde el laboratorio sólo no pudo mirar? ¿Puede una toma perderse en silencio?

## Qué se cerró y sobre qué

| Qué | Valor |
|---|---|
| Copia auditada | A: main `2969b2261` (ficha v1.353). B: main `b7e228788` (v1.355, con la variante NHI de #1419 y los arreglos de tablero de #1421). Base anterior: `2cffa9929` |
| Encargos | uno por frente y por pase (cuatro), con un preámbulo por frente |
| Registro | A: 9 hallazgos del ciego y 3 de la confrontación. B: 12 del ciego y 6 de la confrontación. Total: 30 |
| Corridas (UTC, 2026-12-24) | A: ciego hasta las 16:09 y confrontación hasta las 16:35. B: ciego de 16:36 a 17:00 y confrontación de 20:47 a 21:11. Las cuatro con salida 0 y sin guardias |
| Señuelos | 0 fallas de 32 en los perfiles ciegos y 0 de 33 en los de confrontación, en los dos frentes |
| Cupo de Codex | Ventana: A de 0 a 47 %, ciego de B de 47 a 67 %, confrontación de B de 0 a 22 % en la ventana siguiente. Semana: de 20 a 35 %. Se repone el 2026-12-26 a las 22:48 UTC |
| Veredictos | Seis verificadores Claude Sonnet, esfuerzo alto, contexto limpio (A1, A2, A3, B1, B2 y B3), que recibieron sólo el título y el ancla de cada hallazgo. De los 30: 26 CONFIRMADO, 4 CONFIRMADO EN PARTE, 0 refutados. Agregaron 9 propios |
| Conteos | con un script que lee el registro de Codex y los veredictos |

Evidencia, salidas de Codex y veredictos: en la carpeta de trabajo de la ronda, fuera del repo, como en las actas anteriores.

**Lo que no miró nadie en esta ronda**
- Una publicación parcial real del NRT. Entre el merge de #1411 y el 2026-12-24 a las 16:40 UTC el NRT no falló (32 corridas), así que en esa ventana el camino no corrió en producción: está probado sólo con repositorios de juguete.
- Las radiancias: ni L1B ni escenas crudas de Landsat o Sentinel-2. Por eso no se sabe si alguna pasada perdida tenía calor, ni si el hueco de un control nocturno ocurre en una escena real.
- 6 de los 9 registros de preliminares caídos entre el 8 y el 24 de diciembre (en los 3 abiertos la causa fue el rechazo 401).
- La configuración de cron-job.org y si alguien recibe los avisos.
- El portal del laboratorio en un navegador, y los pares de corridas NRT contra NRT en el choque de publicación (los serializa `push-main`).

## Conteo

| Gravedad | Codex, peor caso | Codex, alcanzable hoy | Verificador, peor caso | Verificador, alcanzable hoy |
|---|---|---|---|---|
| 5 | 9 | 0 | 0 | 0 |
| 4 | 12 | 0 | 14 | 0 |
| 3 | 6 | 8 | 13 | 2 |
| 2 | 3 | 11 | 3 | 12 |
| 1 | 0 | 3 | 0 | 16 |
| Sin dato | 0 | 8 | 0 | 0 |

**Las dos columnas de gravedad sirvieron a medias.** Codex dejó de calificar todo por lo peor posible: en «alcanzable hoy» no puso ningún 4 ni 5. Igual quedó por sobre el verificador en 13 de los 22 casos comparables, igual en 7 y por debajo en 2 (B-01 y B-09).

## Lo que decide la ronda

**Ningún hallazgo muestra una alerta protegida perdida ni un VRP publicado mal calculado.** Lo que apareció es otra vez el borde entre «no se miró» y «se miró y no hay nada».

**Los tres que más importan (gravedad 3 alcanzable hoy)**

1. **Una corrida cortada por un rechazo de NASA no dejaba escrito qué faltó medir** (V18-A1-703, con A-02, A-05 y A-06). El procesamiento parte cuando el día entero está bajado. Con un 401 se perdían la pasada rechazada y las ya bajadas, y el tablero mostraba ese día sin anomalía hasta que otra corrida lo recuperara. Ocurrió: el pipeline cayó en 9 de 1.428 volcán-corridas de los preliminares entre el 8 y el 24 de diciembre; en el NRT, 8 de 148 trabajos caídos desde el 5 de noviembre botaron 29 pares ya bajados. **#1423 (mergeado el 2026-12-24)**.
2. **El gráfico de VRP del visor NHI se cortaba en la última toma visible** (V18-B2-702). Con el filtro «sólo tomas con píxeles NHI», Planchón-Peteroa terminaba el 2025-12-02, sin año en el eje, y escondía 587 puntos de hasta 9,2 MW. Quien lo mirara leía calma donde el propio sitio publica calor. **#1424 (mergeado el 2026-12-24)**.
3. **Un cero con parte del cráter tapado se veía igual que uno despejado** (B-01). 1.506 de 2.084 ceros graficados tenían algo tapado. No se sabe cuántos son calma falsa. **#1424 (mergeado el 2026-12-24)**.

A-02, también de gravedad 3, quedó cubierto por #1422 (mergeado) y #1423.

**Frente A, el resto.** El orden «día más nuevo primero» funciona y no abrió una pérdida: difiere los días viejos, que recuperan la corrida siguiente o el barrido semanal (A-05). La alarma de los preliminares mira pérdidas anotadas; no ve una pasada que nunca llegó a anotarse (A-01: 71 de 14.220 pasadas faltan frente a volcanes vecinos, todas de borde de franja, 0 sin explicación), ni una anotada cuando al día le quedan menos de 30 horas de ventana (V18-A3-701: 0 de 52). Una pasada ofrecida sin producir record se da por medida y reinicia su reloj (A-03: 44 de 80 retiros reingresaron con reloj nuevo; 13 nocturnas sin clasificar). El issue se cierra al día 8 aunque la pasada siga sin medirse (A-04: 0 de 52). Dos escritores del mismo volcán que insertan pasadas muy juntas pueden perder una, con el JSON válido (A-09, demostrado con git de juguete; 0 choques accidentales en 275 pares, porque escriben días distintos). Los 11 volcanes con MIROVA no tienen alarma de pasada no medida: sólo la marca del tablero (V18-A1-702; la pasada de MODIS Aqua del 2026-12-11 21:15 UTC en Tupungatito, anotada como no medida desde el 18 de diciembre, seguía abierta el 24).

**Frente B, el resto.** El visor podía mostrar un volcán con las cifras de otro (B-02 y B-03) o la imagen de otra fecha (B-04). Una toma incompleta se da por vista para siempre, sin fila ni causa (B-05: 4 pasadas de Landsat hoy; antes, 27 de Cordón Caulle recuperadas a mano). La toma ilegible ya deja rastro y avisa a los 5 días (B-06, #1425 mergeado); el visor la muestra desde #1434. La ficha nocturna de Villarrica tiene tres bordes con la misma raíz, **datos que faltan y no se exigen** (B-07, B-16 y V18-B2-701): 0 de 320 tomas publicadas traen un valor inválido, pero no se guarda cuántos controles tenían dato, así que no se puede descartar.

## Los hallazgos y su estado

Gravedad del verificador, peor caso / alcanzable hoy; entre paréntesis, la de Codex (SD: sin dato).

| ID | Qué | Gravedad | Estado | Dónde (main de hoy) |
|---|---|---|---|---|
| A-01 | Una pasada que quedó sin medir y sin anotar no cambia el «OK» del día. Medido: 71 de 14.220 pasadas faltan frente a volcanes vecinos, todas de borde de franja. | 4/2 (5/SD) | VIGENTE; anotarla fuera de `pipeline/process_*.py` está aprobado por Nicolás el 2026-12-24, sin PR | `scripts/vigilar_sombra_34.py:167` |
| A-02 | En los preliminares, un registro de cobertura ausente o ilegible terminaba en verde y el volcán seguía mostrando el anterior. | 4/3 (5/3) | CERRADO en #1422 (fbc43e6b3); el volcán cuyo pipeline cae publica lo no medido desde #1423 | `scripts/cobertura_sombra_34.py:179` |
| A-03 | Una pasada ofrecida que no deja record se da por medida, y si vuelve a fallar su reloj parte de cero. 44 de 80 retiros reingresaron con reloj nuevo. | 4/2 (5/3) | VIGENTE; anotarla fuera de `pipeline/process_*.py` está aprobado por Nicolás el 2026-12-24, sin PR | `scripts/cobertura_publicada.py:167`; `scripts/run_pipeline.py:438` |
| A-04 | El aviso de pasadas perdidas de los preliminares se cierra al día 8 aunque la pasada siga sin medirse. 0 de 52 entradas llegaron a eso. | 4/2 (5/3) | CERRADO en #1431 (c80ef955f, c765b7fb5), mergeado el 2026-12-25; la vigilancia de cadencia del barrido, en #1422 (fbc43e6b3). Límites: un volcán que sale de la lista se da por medido y el aviso se cierra; en «Medidas» sobra el rótulo del barrido del domingo | `.github/workflows/vigilancia-sombra-34.yml:100`; `scripts/vigilar_sombra_34.py:141` |
| A-05 | Un corte de la corrida deja días sin intentar y sin anotar; la corrida siguiente los recupera. | 3/1 (5/3) | LÍMITE (aprobado por Nicolás el 2026-12-24); #1423 redujo el caso del rechazo de credencial | `scripts/run_pipeline.py:878` |
| A-06 | Un corte bota las pasadas ya bajadas de ese día; desde #1423 quedan anotadas como no medidas. 8 de 148 trabajos caídos botaron 29 pares. | 4/2 (5/3) | LÍMITE (aprobado por Nicolás el 2026-12-24) | `pipeline/fetch.py:2126` |
| A-07 | Un record puede publicarse sin su miniatura si la corrida se corta durante el procesamiento. 0 casos en 148 trabajos caídos. | 2/1 (2/2) | LÍMITE (aprobado por Nicolás el 2026-12-24) | `scripts/run_pipeline.py:709` |
| A-08 | La revisión del sitio puede dar «ok» sin comparar el largo de ningún JSON si ya hay un despliegue posterior: 8 de 80 revisiones; hueco máximo, 1,9 h. | 3/1 (5/SD) | LÍMITE (aprobado por Nicolás el 2026-12-24) | `scripts/vigilar_pages_servido.py:166` |
| A-09 | Dos procesos que suben el mismo volcán a la vez pueden borrar una pasada, con el JSON válido. 0 choques accidentales en 275 pares. | 4/1 (5/SD) | CERRADO en el NRT, el barrido de huecos y el barrido a Standard en #1430 (25be6f77e), mergeado el 2026-12-25. No cubre `sombra-34.yml` (el verificador reprodujo la pérdida ahí) ni la mezcla de `data/cobertura`, que sigue como texto | `scripts/publicar_parcial_nrt.sh:27`; `.github/workflows/nrt.yml:449`; sin cubrir: `.github/workflows/sombra-34.yml:168` |
| A-10 | Cuatro roturas de la vigilancia pasan todas las pruebas. | 3/1 (3/1) | CERRADO con pruebas en #1428 (c532f2239), mergeado el 2026-12-25 | `.github/workflows/nrt.yml:69`; `scripts/vigilar_pages_servido.py:69` |
| A-11 | El monitor acepta como completo un recuento de 30 de los 42 preliminares. 0 de 15 corridas rojas listaron menos de 42. | 3/1 (3/SD) | CERRADO con una prueba en #1428 (c532f2239), mergeado el 2026-12-25: el mínimo no puede bajar del 70 % de la matriz (el 30 sigue igual) | `scripts/nrt_monitor_decision.js:154` |
| A-12 | Un usuario hecho sólo de espacios acreditaría al disparador del NRT. 0 de 100 despachos. | 2/1 (2/SD) | LÍMITE (aprobado por Nicolás el 2026-12-24) | `scripts/nrt_monitor_decision.js:215` |
| B-01 | En el visor NHI, un cero con parte del cráter tapado se veía igual que uno despejado: 1.506 de 2.084 ceros. | 4/3 (4/2) | CERRADO en #1424 (3eb3f13c6) | `frontend/experimental/nhi.js:232` |
| B-02 | Si la serie de un volcán no carga, el visor NHI mostraba las cifras del anterior. | 4/2 (4/3) | CERRADO en #1424 (3eb3f13c6) | `frontend/experimental/nhi.js:293` |
| B-03 | Dos cambios de volcán que llegan en desorden mezclaban selector, cifras e imagen. | 4/2 (4/3) | CERRADO en #1424 (3eb3f13c6) | `frontend/experimental/nhi.js:293` |
| B-04 | Si un recorte no carga, el detalle dejaba la imagen de otra toma. | 4/2 (4/3) | CERRADO en #1424 (3eb3f13c6) | `frontend/experimental/nhi.js` |
| B-05 | Una toma incompleta del laboratorio NHI se da por vista para siempre, sin fila ni causa: 4 pasadas de Landsat hoy. | 4/2 (4/2) | VIGENTE en parte: desde #1434 (a293e4b59) queda guardada con su causa y el visor la muestra como «sin medición»; no se vuelve a leer, salvo que llegue otra versión de la toma | `swir/laboratorio_nhi.py:631` |
| B-06 | Una toma ilegible del laboratorio NHI no dejaba rastro. | 4/2 (4/2) | CERRADO: el rastro y el aviso en #1425 (22cf467ff, 9c8d398df), y el visor la muestra con su causa desde #1434 (a293e4b59) | `swir/laboratorio_nhi.py:574` |
| B-07 | La ficha nocturna de Villarrica responde aunque falten círculos de control: 0 casos demostrados en 320 tomas. | 3/1 (5/SD) | CERRADO en #1429 (8969392a6), mergeado el 2026-12-25 | `swir/noche_landsat.py:123` |
| B-08 | «90 días» contaba desde la última toma, y una serie detenida parecía al día. | 4/2 (4/2) | CERRADO en #1424 (3eb3f13c6) | `frontend/experimental/nhi.js` |
| B-09 | Las líneas de los gráficos NHI cruzan noches de nube: 962 de 3.019 segmentos. | 3/2 (3/1) | VIGENTE en parte: #1424 marca lo no observable en los dos gráficos; la línea sigue cruzando | `frontend/experimental/nhi.js:198` |
| B-10 | Las flechas del detalle NHI recorren también las tomas que el filtro oculta. | 2/1 (2/1) | LÍMITE (aprobado por Nicolás el 2026-12-24) | `frontend/experimental/nhi.js:340` |
| B-11 | El portal del laboratorio decía «sin detección» cuando no había datos. | 4/2 (3/2) | CERRADO en #1424 (3eb3f13c6, c3535bb6a) | `frontend/experimental/index.html:540` |
| B-12 | Un JSON cortado dejaba el portal sin tarjetas ni aviso. | 3/1 (3/2) | CERRADO en #1424 (3eb3f13c6) | `frontend/experimental/index.html:538` |
| B-13 (= V18-B2-703) | El aviso de disponibilidad del portal quedaba viejo tras el refresco. | 3/1 (3/2) | CERRADO en #1424 (3eb3f13c6) | `frontend/experimental/index.html` |
| B-14 | Cuando dos escenas Landsat cubren el mismo paso, la que no se eligió se da por vista sin leerla. 0 de 510 pasos perdidos. | 3/1 (4/2) | VIGENTE; desde #1434 (a293e4b59) el hueco se ve como «sin medición», pero la toma sigue sin leerse | `swir/laboratorio_nhi.py:676` |
| B-15 | Una toma nocturna de Villarrica sin datos no se vuelve a leer. 0 de 320. | 3/1 (4/SD) | CERRADO en #1429 (8969392a6), mergeado el 2026-12-25 | `swir/noche_landsat.py:149` |
| B-16 | Una corona vacía escribe un valor inválido que tumba la ficha nocturna entera. 0 de 320. | 3/1 (4/SD) | CERRADO en #1429 (8969392a6), mergeado el 2026-12-25 | `swir/noche_landsat.py:121` |
| B-17 | Las pruebas del laboratorio dejan pasar roturas. | 3/1 (4/2) | CERRADO con pruebas en #1424 (3eb3f13c6) y en #1428 (c532f2239), mergeado el 2026-12-25 | `tests/test_lab_nhi_visor_no_mezcla_r18_s235.py` |
| B-18 | Un área hermana que ya tiene la toma impide completar Landsat en otra. 0 casos atribuibles. | 3/1 (4/2) | VIGENTE; desde #1434 (a293e4b59) el hueco se ve como «sin medición», pero la toma sigue sin leerse | `swir/laboratorio_nhi.py:676` |
| V18-A1-701 | En los preliminares, un día sin ningún record VIIRS sale de la ventana sin quedar en ninguna parte. 0 de 4.064 días. | 4/1 | CERRADO en #1431 (c80ef955f, c765b7fb5), mergeado el 2026-12-25: queda en el aviso, no en el tablero. Límite: si el JSON del volcán se rehace con pocos días, los días anteriores dejan de contar | `scripts/vigilar_sombra_34.py:145` |
| V18-A1-702 | Los 11 volcanes con MIROVA no tienen alarma de pasada no medida, sólo la marca del tablero. | 3/2 | VIGENTE; medir antes de aplicarla está aprobado por Nicolás el 2026-12-24. Medido en diciembre: 9 de 336 pasadas anotadas pasaron de 30 h y habría habido 1 aviso | `scripts/vigilar_sombra_34.py:167` (la regla de los preliminares; para los 11 no existe) |
| V18-A1-703 | Una corrida cortada por un rechazo de NASA no dejaba escrito qué faltó medir. | 4/3 | CERRADO en #1423 (dd0186f47, 1fc9496cb); el corte por tiempo del paso puede no alcanzar a escribirlo | `pipeline/fetch.py:1081` |
| V18-A2-701 | Dos comentarios de `nrt.yml` dicen al revés quién gana en un choque de publicación. | 2/2 | CERRADO en #1430 (25be6f77e), mergeado el 2026-12-25 | `.github/workflows/nrt.yml:447` |
| V18-A3-701 | Una pérdida anotada cuando al día le quedan menos de 30 h de ventana no abre aviso. 0 de 52. | 3/1 | CERRADO en #1431 (c80ef955f, c765b7fb5), mergeado el 2026-12-25 | `scripts/vigilar_sombra_34.py:187` |
| V18-A3-702 | En un corte general de 3 días, el cuerpo del aviso podría pasar el límite de GitHub (sospecha). | 2/1 | CERRADO en #1431 (c80ef955f, c765b7fb5), mergeado el 2026-12-25: el texto se recorta a 60.000 caracteres. Límite: con un corte total de unas dos semanas el estado guardado en el cuerpo puede pasar el máximo y el paso queda en rojo | `scripts/vigilar_sombra_34.py:142` |
| V18-B2-701 (= V18-B3-701) | Si falta el primer control, la ficha nocturna diría «sin luz» con el cráter brillando. 0 de 320. | 3/1 (4/1 según B3) | CERRADO en #1429 (8969392a6), mergeado el 2026-12-25 | `swir/noche_landsat.py:123` |
| V18-B2-702 | El gráfico de VRP del visor NHI se cortaba en la última toma visible: Planchón-Peteroa escondía 587 puntos, de hasta 9,2 MW. | 4/3 | CERRADO en #1424 (3eb3f13c6) | `frontend/experimental/nhi.js` |
| V18-B3-702 | `--rehacer` no relee los pasos Landsat ya vistos (sólo uso local). | 1/1 | LÍMITE (aprobado por Nicolás el 2026-12-24) | `swir/laboratorio_nhi.py:676` |

Los que empiezan con V18 son propios de los verificadores. V18-B2-703 es el mismo B-13 y V18-B3-701 el mismo V18-B2-701.

**Lo dado por limpio.** Codex confirmó en la confrontación las 16 afirmaciones limpias de sus ciegos. Los verificadores revisaron 4 por su cuenta (L-02 y L-05 de A, L-06 y L-07 de B) y las confirmaron, con dos bordes: V18-A3-701, y una respuesta `{}` de USGS que se aceptaría como catálogo vacío.

## Acta

Aprobadas el 2026-12-24 las filas 1, 2, 4 a 7 y 10; la 3, sin la parte que toca `pipeline/process_*.py`, que se presenta aparte; de la 8, sólo medir. La 9 no tiene decisión propia. La columna «Estado» es del 2026-12-25. Ninguna fila cambia la detección ni un VRP publicado. Sólo la parte de la 3 que separa el borde de franja toca `pipeline/process_*.py` (A45).

| # | Decisión | Recomendación | Qué implica | Estado |
|---|---|---|---|---|
| 1 | #1423 y #1424 | mergear cuando pasen su verificador | Con #1423 el tablero dirá «no medido» en más días: es lo correcto. Con #1424 hay que mirar el laboratorio publicado | aprobada y hecha: los dos mergeados el 2026-12-24 |
| 2 | Ficha nocturna de Villarrica (B-07, B-15, B-16, V18-B2-701) | **exigir corona y 21 controles con dato; si falta uno, «sin datos», y reintentar** | Cambia la regla de validez, que está sellada: la decide Nicolás. Un solo PR. No basta cambiar el valor inválido por vacío: hoy ese valor rompe la página y eso tapa la falsa calma | hecha en #1429, mergeado el 2026-12-25 |
| 3 | Pasada ofrecida que no deja record (A-01, A-03) | anotar cada una con su minuto y motivo, y conservar la hora de la primera falla | Separar el borde de franja de los demás casos pide tocar `process_*.py` | sin PR; aprobado sólo lo que no toca `pipeline/process_*.py` |
| 4 | Cierre del issue de pasadas perdidas (A-04, V18-A1-701, V18-A3-701) | no cerrarlo mientras quede algo sin medir dentro de los 30 días que mira el barrido | Revierte un diseño de #1418; el issue puede quedar abierto semanas | hecha en #1431, mergeado el 2026-12-25 |
| 5 | Rescatar lo ya bajado cuando la corrida se corta (A-06) | aceptar como límite por ahora | Pide procesar por plataforma; 8 de 148 trabajos caídos, y la corrida siguiente lo recupera | LÍMITE |
| 6 | Choque entre dos escritores (A-09, V18-A2-701) | validar contra main después del rebase y corregir los dos comentarios | PR chico en el guion parcial y en `nrt.yml`; 0 casos reales | hecha en #1430, mergeado el 2026-12-25, para el NRT y los dos barridos; no cubre `sombra-34.yml` ni `data/cobertura` |
| 7 | Tomas del laboratorio que desaparecen (B-05, B-14, B-18 y mostrar las de B-06) | guardar las descartadas con su causa, reintentarlas dentro de la ventana y mostrarlas | Cambia el esquema de la serie; continúa #1425 | en parte en #1434: guardar y mostrar, sí; reintentar y leer la alternativa, no |
| 8 | Alarma de pasada no medida para los 11 (V18-A1-702) | aplicarles la misma regla de 30 horas | Puede abrir issues con los cortes de NASA; conviene medir antes cuántos habría abierto en diciembre | medido; aplicarla está sin decidir |
| 9 | Menores (A-10, A-11, B-17, V18-A3-702) | un PR de pruebas cuando haya espacio | Sin efecto hoy | pruebas en #1428 y V18-A3-702 en #1431, mergeados el 2026-12-25 |
| 10 | Límites (A-05, A-07, A-08, A-12, B-10, V18-B3-702) | aceptar y anotar en `ESTADO_HALLAZGOS_CODEX.md` | Sin código | LÍMITES anotados en el PR de esta acta |

## Qué obliga a repetir parte de esta ronda

| Cambio futuro | Repetir |
|---|---|
| La primera falla real del NRT | comprobar que la publicación parcial y la cobertura del corte salieron, y que la corrida siguiente completó el día |
| Cambiar la cobertura o la alarma de los preliminares | los guiones del verificador A1 y las pruebas de #1422 y #1423 |
| Cambiar los pasos de commit del NRT o de los barridos | el ensayo de git del verificador A2 |
| Cambiar la regla de la ficha nocturna | las mediciones de B-07, B-15 y B-16 de los verificadores B2 y B3 |
| Cambiar la serie o el visor NHI | `tests/test_lab_nhi_visor_no_mezcla_r18_s235.py` y las pruebas del verificador B1 |
