# Auditoría S213, frente A: el producto que mira el geólogo (promesa, supuesto, control)

## 1. Encabezado

- Hora del servidor: inicio Sun, 06 Dec 2026 09:31:40 GMT (D:\vrp-trabajo\temporales\s213-audit\insumos\HORA_SERVIDOR.txt); cierre Sun, 06 Dec 2026 11:33:55 GMT (cabecera Date de GitHub Pages).
- Commit medido: código de main e956bd92364a2f460b7097304c1cad1003b9fc8d (ficha v1.160), leído desde D:\vrp-trabajo\temporales\s213-audit\main\; documentos del loop en fcca5106e (D:\vrp-trabajo\temporales\s213-audit\loop\); datos con `git show e956bd923:<ruta>`. El sitio publicado se comparó byte a byte con la base: index.html, diario.html, mosaico.html, comparacion.html y 7 módulos .js son IGUALES a e956bd923 (curl a las 10:35 UTC). Los datos del sitio son posteriores a la base (se publican cada hora); cada número dice de dónde sale.
- Modelo y esfuerzo: Claude Opus 5.5 (claude-opus-5-5), esfuerzo de razonamiento bajo, que es el que fijó la sesión.
- CARPETA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\a\ (scripts m01 a m12 con su salida al lado). Temporal: D:\vrp-trabajo\temporales\s213-audit\a\ (copias de JSON y del sitio vivo).
- Qué NO miré, para que mi silencio no se lea como «todo bien»: la pestaña «Beyond MIROVA» del laboratorio; los gráficos con la vara de dataviz (no invoqué esa skill: no alcancé a juzgar colores, escalas ni legibilidad, sólo números); la vista de celular de diario y mosaico (la emulación se perdió a mitad de la prueba; sólo la de index quedó medida); capturas de pantalla (el panel del navegador estaba oculto y no dibuja); el KMZ abierto en Google Earth (leí su código, no bajé un archivo); el contenido de las capas de agua (sólo que cargan y cómo se rotulan); los 87 archivos del visor de radios (leí su código de presentación y una entrada de datos); las pruebas del repositorio (no corrí pytest, por la regla de memoria); las R7FT-105 y R7VT-101 (ver SIN DATO).

## 2. En una pantalla

1. Lo que se publica es coherente: las tres copias de la magnitud (tablero, diario, mosaico) dan el mismo valor en 76.078 records de los 11 (0 diferencias, control positivo vivo), y las 330 miniaturas calzan con su record.
2. El producto no le dice al turno cuándo le falta un sensor ni cuándo la referencia de MIROVA está atrasada: Aqua de noche no llega desde el 2026-12-03 (74 h) y todo sigue verde; las 9 pasadas posteriores al corte de MIROVA salen «sin publicación de MIROVA», incluidas 4 de Chillán de 0,8 a 6,8 MW.
3. El detalle de un volcán tranquilo y vigilado dice «SIN DATOS» (Copahue, 295 pasadas en 30 días), mientras su tarjeta dice «SIN ANOMALÍA».
4. Hay 13 hallazgos más de gravedad 1 (rótulos viejos, nombres que chocan, orden, laboratorio que dice «Sistema Operativo», plazos de red ausentes, CSV sin lo publicado).
5. De las 15 filas heredadas con frente A: 7 VIGENTES, 3 EN PARTE, 4 SIN DATO y 1 mixta (la lista sin verificar de S179, con 2 ítems YA CORREGIDOS); las 16 SIN_FRENTE y 2 asignadas a E no son de este eje y van con una línea.

## 3. Hallazgos (ordenados por gravedad)

### 301. Un sensor entero puede dejar de llegar y el tablero sigue en «Sistema Operativo»

- ARCHIVO:LÍNEA: frontend/index.html:2469-2483 (`monitoringFreshness`, frescura de la última pasada de cualquier sensor) y :2799-2808 (encabezado); frontend/cobertura.js:1-21 (qué avisa el «no medido»); datos data/cobertura/*.json en e956bd923.
- QUÉ PASA: con Terra apagado (su última pasada nocturna en los datos es del 2026-12-01), MODIS de noche depende sólo de Aqua, y Aqua no tomó ninguna pasada nocturna de los 11 volcanes desde el 2026-12-03 07:25 UTC (Isluga desde el 12-02). En el código, la frescura mira la última pasada de cualquier sensor, así que mientras NOAA-20 y NOAA-21 lleguen todo sale verde; y el aviso «no medido» sólo cubre una búsqueda caída o una pasada que no se pudo bajar: si NASA nunca publica la pasada, el día se cierra «medido» (los 11 archivos de cobertura dan los días 4 y 5 de diciembre cerrados para MODIS_AQUA, con no_medidas vacío).
- CÓMO SE VE EN EL DASHBOARD: «Sistema Operativo», «● monitoreado · última pasada hace 4 h» en las 11 tarjetas y la pestaña MODIS con «(0)» como si fuera calma. Nada dice que MODIS de noche lleva 3 días sin datos.
- CÓMO REPRODUCIRLO: `python "C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\a\m05_frescura_por_sensor.py"` (última pasada por sensor y turno), `python ...\a\m11_cobertura_estado.py` (cobertura sin avisos) y `node ...\a\m12_cobertura_sintetica.js` (control: el aviso sí sale con una búsqueda fallida sintética y calla ante el hueco de NASA). Volcán: Láscar, MODIS_AQUA nocturna, última 2026-12-03 07:25 UTC.
- CONFIANZA: CONFIRMADO (medido en la base; el hueco de NASA en sí ya estaba diagnosticado en tasks/BLOQUE_ARRANQUE_S213.md §d, lo nuevo es que el producto no lo muestra).
- GRAVEDAD 1-5: 2. Hoy VIIRS cubre la noche; pero si se cae un VIIRS, el turno no ve que perdió redundancia, y una erupción que sólo resuelve MODIS (A77, A78) pasaría sin que nadie sepa que MODIS no miraba.

### 302. «Sin publicación de MIROVA en esta pasada» se afirma sobre pasadas que la referencia todavía no cubre

- ARCHIVO:LÍNEA: frontend/index.html:3209-3218 (tarjeta) y :5762-5770 (columna MIROVA de «Últimas detecciones»); :1774-1815 (`enrichWithMirovaConfirmation`, que marca falso todo lo que no encuentra, sin horizonte).
- QUÉ PASA: MIROVA publica con horas de atraso y data/mirova/<v>.json trae sólo alertas, no hasta cuándo se revisó. El tablero no sabe dónde termina la referencia y rotula toda pasada nueva como «sin publicación de MIROVA». La página comparacion.html sí lo sabe y lo dice («última pasada en la tabla de MIROVA: 2026-12-05 20:45»).
- CÓMO SE VE EN EL DASHBOARD: Nevados de Chillán, 2026-12-06 05:42 UTC, VIIRS 375 a 5,99 MW y VIIRS 750 a 6,77 MW: la raya de celda vacía (U+2014) en la tabla y «sin publicación de MIROVA en esta pasada» en la tarjeta. En el mismo período, 105 de 117 publicaciones de Chillán tienen la marca de MIROVA: el «sin» casi seguro es «todavía no sé». Y si MIROVA se cae, el turno ve exactamente lo mismo.
- CÓMO REPRODUCIRLO: `python ...\a\m06_mirova_ref_frescura.py` (corte de la referencia: 2026-12-05 06:48 en la base y en el sitio vivo a las 10:42 UTC) y `bash ...\a\m07_correr.sh` más el resumen ...\a\m07_resumen.txt (desde 2026-11-20: 245 publicadas, 215 con marca, 9 posteriores al corte, todas sin marca).
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 2. Puede hacer dudar de una anomalía real («MIROVA no la vio») y esconde una caída de MIROVA.

### 303. El detalle dice «SIN DATOS» de un volcán vigilado y tranquilo

- ARCHIVO:LÍNEA: frontend/index.html:3326-3338 (`badge.textContent = level.label + " · máx " ...`, sin `rotuloNivel`); :5611 y :5641 (popup del mapa general con `lv.label`); la tarjeta sí usa `rotuloNivel` (:3003).
- QUÉ PASA: «Sin datos» es la etiqueta del nivel cero. En S192 (F5-101) se cambió a «Sin anomalía» en la tarjeta, la barra y el mosaico cuando hay pasadas medidas, pero el encabezado del detalle, el popup del mapa general y la leyenda «Escala MIROVA: Sin datos» siguieron con la etiqueta vieja.
- CÓMO SE VE EN EL DASHBOARD: Copahue (sitio, 10:41 UTC): tarjeta «SIN ANOMALÍA»; detalle «SIN DATOS · MÁX 30 D» con «Total granules 295 procesados». Igual Fui (51 pasadas) y Taapaca (185).
- CÓMO REPRODUCIRLO: abrir https://mendozavolcanic.github.io/VRP-chile/?volcano=Copahue y leer el rótulo junto al nombre del volcán en el detalle.
- CONFIANZA: CONFIRMADO (leído y visto en el sitio).
- GRAVEDAD 1-5: 2. Un turno puede leer «no hay datos de Copahue» y buscar otra fuente o desconfiar de la tarjeta.

### 304. El aviso «no medido» puede desaparecer para toda la sesión si la red no responde

- ARCHIVO:LÍNEA: frontend/cobertura.js:56-59 (fetch sin plazo) y :52-53 (una lectura en curso, `t == null`, se devuelve tal cual en cada llamada) y :192-195 (`pintar` esconde el aviso y espera).
- QUÉ PASA: si el pedido de data/cobertura/<v>.json queda colgado (ni responde ni falla), la promesa nunca termina; el aviso queda oculto, que es lo mismo que «todo medido», y como la entrada en curso queda en caché, nunca se reintenta. Lo mismo vale para miniaturas.js:64, agua.js:183 e historia_34.js:98. El plazo de 60 s de R7C-105 se puso sólo en la carga principal.
- CÓMO SE VE EN EL DASHBOARD: invisible: el aviso «⊗ no medido» simplemente no aparece y el encabezado no cambia.
- CÓMO REPRODUCIRLO: en el navegador, bloquear o retener la URL data/cobertura/Lascar.json (herramientas de red) y abrir ?volcano=Lascar; no lo reproduje, lo leí.
- CONFIANZA: CONFIRMADO por lectura del código; el efecto no lo provoqué.
- GRAVEDAD 1-5: 1. Raro, pero es la falla que el aviso venía a cubrir (R4FEF-106).

### 305. Rótulos que siguen diciendo «34» cuando los preliminares son 42

- ARCHIVO:LÍNEA: frontend/index.html:814 («los otros 34, una vez al día») y :2186 (`TXT_PRELIMINAR`, «la sombra de los 34»).
- QUÉ PASA: con la etapa 1 de los 87 (#1195) la sombra pasó a 42 volcanes; el bloque plegable ya dice «Otros 42 volcanes», pero el texto bajo el selector de orden y el título de cada preliminar dicen 34.
- CÓMO SE VE EN EL DASHBOARD: «Los 11 con referencia de MIROVA se actualizan cada 2 h; los otros 34, una vez al día» justo encima de «Otros 42 volcanes».
- CÓMO REPRODUCIRLO: abrir https://mendozavolcanic.github.io/VRP-chile/ y leer el texto bajo «Ordenar volcanes».
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 1.

### 306. Nombres que chocan entre volcanes vecinos

- ARCHIVO:LÍNEA: frontend/index.html:890 (YateHornopiren «Yate-Hornopirén» y Hornopiren «Hornopirén» en la misma línea) y :895 (CorcovadoYanteles «Corcovado-Yanteles» y Yanteles «Yanteles»); volcanoes.yaml trae los mismos nombres.
- QUÉ PASA: dos entradas antiguas llevan nombres compuestos que hoy incluyen el de una entrada nueva: «Yate-Hornopirén» (en -41,76, -72,39) y «Hornopirén» (en -41,876, -72,431) están a 13,3 km; «Corcovado-Yanteles» (-43,19) y «Yanteles» (-43,5) a unos 35 km. Si la entrada compuesta representa sólo a Yate y sólo a Corcovado (por sus coordenadas así parece), su nombre ya no corresponde.
- CÓMO SE VE EN EL DASHBOARD: dos tarjetas seguidas con «Hornopirén» en el nombre y dos con «Yanteles»; un aviso telefónico «hay calor en Hornopirén» es ambiguo.
- CÓMO REPRODUCIRLO: `python ...\a\m01_lista_volcanes.py` (lista con coordenadas) y `python ...\a\m02_vecinos.py` (distancias).
- CONFIANZA: CONFIRMADO en los nombres y distancias; SOSPECHA en qué volcán representa cada entrada compuesta (no lo comparé con el catálogo de SERNAGEOMIN).
- GRAVEDAD 1-5: 1.

### 307. Cumbres de 5 km que se tocan entre vecinos

- ARCHIVO:LÍNEA: frontend/index.html:906 (`inner_radius_km: 5` para toda la sombra) y :2218-2227 (`derivarClaseSombra`).
- QUÉ PASA: Descabezado Grande y Cerro Azul-Quizapu están a 8,2 km; Fui y Mocho-Choshuenco a 8,9; Lonquimay y Tolhuaca a 9,6; Puyehue-Cordón Caulle (cumbre de 20 km) y Antillanca a 21,4. Un píxel entre ambos puede quedar «en cumbre» en las dos tarjetas a la vez. En la base no pasó ninguna vez; sí hay el mismo píxel en dos archivos (Villarrica y Quetrupillán, 2 pasadas), rotulado «fuera» en el vecino.
- CÓMO SE VE EN EL DASHBOARD: hoy, nada; cuando pase, la misma anomalía titula dos tarjetas y suma dos en «Preliminares con anomalía».
- CÓMO REPRODUCIRLO: `python ...\a\m03_doble_conteo.py` (cruce por gránulo y píxel pico a menos de 1,5 km).
- CONFIANZA: SOSPECHA (latente; 0 casos en la base, denominador corto: los nuevos tienen unos 50 records).
- GRAVEDAD 1-5: 1.

### 308. Orden norte a sur roto en dos vistas

- ARCHIVO:LÍNEA: frontend/index.html:877-878 (Lonquimay -38,38 antes que Tolhuaca -38,31); frontend/diario.html:162-173 (`TIER_A` termina en Isluga, el volcán más al norte).
- QUÉ PASA: el tablero promete «Norte a sur» y la vista diaria pone a Isluga al final, después de Chaitén.
- CÓMO SE VE EN EL DASHBOARD: en diario.html, Isluga es la última tarjeta; en el tablero Tolhuaca aparece después de Lonquimay.
- CÓMO REPRODUCIRLO: `python ...\a\m01_lista_volcanes.py` (pares fuera de orden; control positivo incluido) y abrir https://mendozavolcanic.github.io/VRP-chile/diario.html.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 1.

### 309. La copia de diario.html del predicado no tiene `isSummitDetection` ni el tope en el camino sin cúmulo

- ARCHIVO:LÍNEA: frontend/diario.html:279-298 (`mirovaEqVrp`: sin cúmulo devuelve `r.vrp_mw` sin tope de 50.000 MW y mira `distance_class` antes) y :474-478 (`eqVrpDisplay` sin `isSummitDetection`); comparar con index.html:1354-1381 y :1848-1856.
- QUÉ PASA: hoy las tres copias dan lo mismo en los 76.078 records de los 11, porque ningún record cae en los casos distintos. Un record sin cúmulo sobre el tope, o uno con clase vacía y cúmulo cerca, saldría distinto en diario.
- CÓMO SE VE EN EL DASHBOARD: hoy, nada.
- CÓMO REPRODUCIRLO: `bash ...\a\m04_correr.sh` (salida ...\a\m04_tres_copias_salida.txt: 0 diferencias; el control positivo, magnitud por 2 en una copia, cambia todos los publicados).
- CONFIANZA: CONFIRMADO en el código; el efecto es latente.
- GRAVEDAD 1-5: 1.

### 310. La exportación «CSV del período» no dice qué se publicó

- ARCHIVO:LÍNEA: frontend/index.html:6151-6195 (`exportCSV`).
- QUÉ PASA: el CSV trae `vrp_mw` crudo y la clase de distancia, pero ninguna columna con el valor publicado, ni la marca preliminar, ni el motivo de escena sin datos, ni la marca de MIROVA. En 30 días (desde el 2026-11-06, 3.194 records de los 11), 48 records tienen `vrp_mw` mayor que cero y el tablero no los publica (todos «far»). Las comillas internas de un texto no se escapan.
- CÓMO SE VE EN EL DASHBOARD: invisible en pantalla; quien arma un informe con el CSV puede sumar anomalías que el tablero no mostró.
- CÓMO REPRODUCIRLO: `bash ...\a\m09_correr.sh` (salida ...\a\m09_csv_vs_publicado_salida.txt).
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 1 (la columna `distance_class` permite filtrar a quien sabe).

### 311. El laboratorio dice «Sistema Operativo» sobre una serie congelada

- ARCHIVO:LÍNEA: frontend/experimental/index.html:253-258 (texto fijo «Sistema Operativo» con el punto verde), :442 («Serie incompleta»), :314 y :316 (regiones).
- QUÉ PASA: la serie se congeló el 2026-11-23 y la franja roja lo dice, pero el encabezado sigue con el punto verde y «Sistema Operativo»; el aviso «no se pudo cargar el dato de 34 de 45 volcanes» describe como falla lo que es ausencia de datos; y Lastarria sale en «Atacama» y Tupungatito en «Valparaíso», distinto del tablero (Antofagasta, Metropolitana).
- CÓMO SE VE EN EL DASHBOARD: https://mendozavolcanic.github.io/VRP-chile/experimental/ a las 11:04 UTC: franja «SERIE CONGELADA» y, debajo, «Sistema Operativo».
- CÓMO REPRODUCIRLO: abrir esa página.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 1 (página marcada «no operacional»).

### 312. La leyenda del mapa describe el píxel de barrido, pero se dibuja la celda de la grilla

- ARCHIVO:LÍNEA: frontend/index.html:4296-4320 (cuadro norte-sur con el lado nominal y el texto «tamaño en el nadir; hacia el borde de la pasada es mayor»); frontend/kmz_pixeles.js:10-16 (la vía guarda el centro de la celda UTM fija, y el KMZ la dibuja girada).
- QUÉ PASA: para la vía, el cuadro es la celda fija de la grilla de MIROVA (375, 750 o 1000 m), no el píxel del satélite; el texto sugiere que el cuadro es el tamaño real en el nadir. El mapa tampoco gira la celda (el KMZ sí), una diferencia de unos 15 m por esquina según el propio módulo.
- CÓMO SE VE EN EL DASHBOARD: «Cada cuadro es un píxel de 375 m (tamaño en el nadir; hacia el borde de la pasada es mayor)» bajo el mapa de una pasada con cenit 55°.
- CÓMO REPRODUCIRLO: ?volcano=Isluga, leer la nota bajo «Mapa de anomalías térmicas».
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 1.

### 313. Un índice de miniaturas que falta se ve igual que «este volcán no tiene miniaturas», también en los 11

- ARCHIVO:LÍNEA: frontend/miniaturas.js:50-51 y :64-66 (`else if (r.status !== 404) falla = ...`).
- QUÉ PASA: el 404 se trata como «sin miniaturas» para cualquier volcán; para los preliminares es lo correcto, pero si el índice de uno de los 11 desaparece, el panel «Últimas 10 pasadas» se esconde sin aviso y el encabezado no lo cuenta como archivo sin leer.
- CÓMO SE VE EN EL DASHBOARD: el panel no aparece; el resto igual. Así se ve hoy Fui (404 medido en el sitio, esperado).
- CÓMO REPRODUCIRLO: lectura; no hay hoy un Tier A sin índice.
- CONFIANZA: CONFIRMADO en el código; el caso en los 11 es SOSPECHA.
- GRAVEDAD 1-5: 1.

### 314. Guiones largos y medios en texto visible

- ARCHIVO:LÍNEA: frontend/index.html:886 («Puyehue», guion medio U+2013, «Cordón Caulle»), :5641 (`" \u2014 "` en el popup del mapa general), rangos de la escala («1», guion medio, «10 MW»); diario.html:171 usa «Puyehue-Cordón Caulle» con guion corto, así que el nombre difiere entre vistas.
- QUÉ PASA: la regla de estilo de Nicolás prohíbe esos guiones en texto que se proyecta; el tablero tiene 45 en la página de Puyehue-Cordón Caulle (muchos son la raya U+2014 de celda vacía).
- CÓMO SE VE EN EL DASHBOARD: el nombre del volcán y la escala, en pantalla.
- CÓMO REPRODUCIRLO: en el navegador, `document.body.innerText.match(/[\u2013\u2014]/g).length` en ?volcano=PuyehueCordonCaulle (dio 45 a las ~11:20 UTC).
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 1.

### 315. Horas de Chile y UTC mezcladas en la misma tarjeta

- ARCHIVO:LÍNEA: frontend/index.html:2758-2765 (`fmtLocalCL`, «(Chile)») junto a los avisos que usan UTC (por ejemplo `pixelEnCumbreSombra` y la marca de cumbre).
- QUÉ PASA: cada hora tiene su rótulo, pero una misma tarjeta da «última pasada 06-dic 03:24 (Chile)» y «Pasada lejana del 2026-12-06 05:42 UTC»; la vista diaria es toda en UTC y el mosaico en «hace N h».
- CÓMO SE VE EN EL DASHBOARD: tarjeta de Planchón-Peteroa a las 10:36 UTC.
- CÓMO REPRODUCIRLO: abrir el tablero y leer la tarjeta de Planchón-Peteroa.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 1.

### 316. La vista diaria tiene un subtítulo del detector anterior

- ARCHIVO:LÍNEA: frontend/diario.html:102 («Driver A + Driver B Phase 1 (Coppola 2016a Tabla 1)»).
- QUÉ PASA: describe el detector fiel al paper, que ya no es producción; la vía «código MIROVA» corre en los tres sensores.
- CÓMO SE VE EN EL DASHBOARD: bajo el título de diario.html.
- CÓMO REPRODUCIRLO: abrir https://mendozavolcanic.github.io/VRP-chile/diario.html.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 1.

## 4. Pendientes heredados (puerta de entrada, filas A, filas con A en la regla y SIN_FRENTE)

Filas con frente A:

- S179-2.8 (confirmar tres decisiones sin frase): EN PARTE. #937: VIGENTE, la bitácora no registra frase de merge (tasks/LOOP_OBJETIVOS.md:2405-2412 dice «merge pendiente de frase»; el PR se mergeó el 2026-11-03 06:15 UTC sin comentarios, `gh pr view 937`). #972: la bitácora dice «con la frase de Nicolás» (LOOP_OBJETIVOS.md:1705) pero no la copia ni da la hora; el PR no tiene comentarios; la página se absorbió después en el tablero (index.html:2229, «S183 (Nicolás aprobó, 2026-11-13)», decisión citada sólo en el código). Fila 4 de VIIRS 750: SIN DATO, no es de este eje.
- S179-3.sin_verificar (A 404, 406 a 409, 411, 413 a 416): eran de otro eje (vigilancia, adopción, documentos). Verifiqué los que tocan datos o documentos con un comando: 415 YA CORREGIDO (docs/AUDIT_S175.md existe en e956bd923); 416 YA CORREGIDO (ya no hay record MODIS_TERRA de Planchón-Peteroa a las 2026-11-02 01:15 en la base); 411 VIGENTE como dato (Láscar 2026-11-08 08:00 MODIS_AQUA, 0,246 MW, «summit», se sigue publicando; si MIROVA dio 0 es del frente de paridad); 414 = #937 de arriba. 404, 406 a 409 y 413: no son de este eje, sin revisar.
- R11FY-104 (record inválido salda la deuda de cobertura, el tablero rotula aparte la escena sin datos): VIGENTE como deuda declarada; en el sitio, Isluga 2026-12-06 06:18 VIIRS_NOAA21_750 sale «escena sin datos» con «⊘ cráter no medido», y el archivo de cobertura no la lista. Lo que el turno ve es correcto.
- R4FB-101, 102, 107 (miniaturas): EN PARTE (latente, sin caso hoy). En la base, 0 de 330 miniaturas difieren de su record en gránulo, versión, VRP o píxeles; 0 sin record (m10, control positivo incluido).
- R4FEF-V201 (la sombra no tiene marca «no medida»): VIGENTE. data/cobertura tiene 11 archivos (m11); index.html:3128 y :3639 llaman la cobertura sólo si `!esPreliminar(v)`.
- R4FEF-102 a 105, 108, 111, 112, 114 (rótulos): SIN DATO por ítem: el texto de cada uno no está en el repositorio (sólo la fila resumida del acta) ni en D:\vrp-trabajo\temporales como .md. El hallazgo 303 es un caso nuevo de la misma familia.
- R5FB-101 (historia de los 32): YA CORREGIDO para los 32: Taapaca con «2 años» carga «datos desde el 2025-02-15». EN PARTE para los 10 nuevos: no tienen historia (404 medido en Fui); el gráfico lo dice («datos desde el 2026-11-29») y no muestra calma falsa.
- R5FB-105 (CSV sin motivo vacío ni marca preliminar): VIGENTE (hallazgo 310).
- R5FB-106, R5FB-110 (mapa general sin rótulo preliminar; sombra sin aviso persistido): VIGENTE. index.html:5556-5566 (popup de anomalía) y :5639-5643 (popup del volcán) no mencionan «preliminar»; el segundo es R4FEF-V201.
- R7FT-102 = R7C-103 (historia promete reintento al minuto sin programarlo): VIGENTE. historia_34.js:60 dice «se reintenta en un minuto»; :97 sólo anota `reintentarMs`; no hay temporizador: reintenta la próxima vez que algo llame `pedir`.
- R7FT-105 = R7C-104 (tres alteraciones sobreviven las pruebas): SIN DATO (exige correr mutaciones con pytest; prohibido en esta auditoría).
- R7VT-101 = R7C-106 (gráfico inicial sin un período antiguo pedido): SIN DATO (no lo probé).
- R7 decisión 3 (agua.js e historia_34.js sin plazo): VIGENTE (agua.js:183 e historia_34.js:98 sin plazo) y se extiende a cobertura.js:59 y miniaturas.js:64 (hallazgo 304).
- R7 decisión 4 (deuda menor aceptada; R7C-103 con el PR de la decisión 3 si cabía): R7C-103 sigue VIGENTE, no cupo.
- S213-d.4 (D2 y D3 de cobertura, transitorios): SIN DATO hoy: en la base los 11 archivos tienen no_medidas vacío (m11), así que no hay ninguna pendiente con motivo «búsqueda fallida» que mirar.

Filas SIN_FRENTE y filas con A en la regla que no son de este eje (una línea cada una):

- S179-2.5 (mecanismo de reversión): pipeline y proceso, no producto.
- R10FX-108 (frescura de la referencia en las vigilancias): es de los scripts de vigilancia; su equivalente en el tablero es mi hallazgo 302.
- R10FX-110, R10FX-111, R10FX-V201: pruebas de la vigilancia y lectura A de métricas.
- R11FY-108: pruebas del alternativo.
- R4FD-110, R4C-V201: artefactos de GitHub y copia de Codex.
- R5C-106: unión de tandas de la historia.
- R5 g1 (línea 95): frase genérica del acta, sin ítem.
- R8FU-111, R8FU-105, R8C-V201, R8C-V203: identidad, versiones, insumo diario, CRLF.
- MD S105 (gates intra-radio): detección, no presentación.
- S213-d.3 (R11FY-102, store.py) y S213-d.8 (#1161, barrido): pipeline y fecha.
- S179-2.2 (plazo de la reversión) y D13 (cerca del frontend y 31 % de la magnitud): asignadas a E; D13 toca el frontend, pero es una decisión de método, no de rótulo.

## 5. SEGUIMIENTOS (fuera de mi eje)

- Aqua sin pasadas nocturnas en NASA desde el 2026-12-03 (m05): ya está en tasks/BLOQUE_ARRANQUE_S213.md §d como SOSPECHA de degradación; mi medición en la base confirma que siguen faltando el 4 y el 5 en los 11. Confianza CONFIRMADO para el hueco en nuestros datos.
- Comparación MODIS de día (comparacion.html, sitio a las ~10:50 UTC): 3 de 16 protegidas perdidas por la vía de día (Chillán 2026-11-30 20:50, 2026-11-29 20:10 y 21:50, 2026-11-13 12:55). Es del frente de paridad; lo dejo anotado.
- Chillán 2026-12-04 06:18 VIIRS_NOAA20_750 a 29,93 MW sin marca de MIROVA: data/mirova/NevadosDeChillan.json en e956bd923 no trae fila de VIIRS 750 a esa hora (sí la de VIIRS 375, 15,53 MW, que calza con la nuestra). Puede ser que MIROVA no la publicó o que el scraper no la tomó. Frente de paridad o de referencia.
- Visor de radios del edificio (artifact YaZuZ3pWuxfAZQG2UJY7PL, sólo leído): sus datos terminan en la pasada del 2026-11-22 08:45 (entrada de Hudson: «primera_noche 2026-11-02», «ultima_pasada_utc 2026-11-22 08:45») y salen de data/sombra_34 de esa fecha; no verifiqué si trae los 10 nuevos (probablemente no, por la fecha). Es herramienta de laboratorio; la nota de ventana se muestra en pantalla.
- El disco C: bajó de 15 GB a 6,0 GB libres durante la sesión (no por mí: mi temporal es D:); sigue sobre el tope de 3 GB.

## 6. VERIFICADO LIMPIO

- Las tres copias de la magnitud publicada (index, diario, mosaico): mismo valor en 76.078 records de los 11 en e956bd923 (vara: el predicado de banco_paridad, `isSummitDetection && isValidDetection && !isThermalArtifact && mirovaEqVrpDisplay > 0`, extraído de cada página y ejecutado por node). Comando: `bash ...\a\m04_correr.sh`. Control positivo: magnitud por 2 en una copia de mosaico cambia los 8.825 publicados. Un primer control (quitar la validación de centroide) dio 0 y lo descarté como control.
- Código publicado = código de la base: 11 archivos del frontend iguales byte a byte (curl, 10:35 UTC).
- Lista de volcanes: 53 tarjetas (11 + 42), sin duplicados, todos los archivos de sombra con tarjeta, todos los activos del yaml en el tablero, radios internos de los 11 iguales al yaml. Comando: m01. Villarrica difiere 0,85 km del yaml a propósito (cráter de Google Maps, comentario S51 en index.html:881).
- Miniaturas contra records: 330 de 330 iguales (m10, control incluido).
- La versión Standard no apagó ninguna alerta publicada en NRT entre el 2026-11-22 y el 2026-11-29 06:00: 281 cambios de versión NRT a Standard en los 11, 0 apagadas, 1 encendida (Chillán 2026-11-28 21:10 MODIS_AQUA de día, 16,45 MW, publicada recién con Standard). Comando: `bash ...\a\m08_correr.sh` (viejo c8357fdc3, nuevo e956bd923). Control: el mismo archivo contra sí mismo da 0 cambios.
- Barra «Estado actual» contra tarjetas (sitio, 10:36 UTC): 1 Bajo (Chillán 2,04), 5 Muy bajo, 5 Sin anomalía, coherente con las 11 tarjetas leídas.
- Vista de celular de index.html (375 px): el documento no se desborda (ancho 375); las tablas anchas quedan dentro de contenedores con desplazamiento propio.
- Historia de 2 años de un preliminar antiguo (Taapaca): carga y rotula «datos desde el 2025-02-15»; la de un nuevo (Fui) rotula «datos desde el 2026-11-29».
- Aviso «no medido» con datos sintéticos: el texto sale bien con una búsqueda fallida y una pasada sin bajar (m12).
- La consola del navegador no mostró errores en index.html salvo los dos 404 esperados de Fui (historia_34 y miniaturas).

## 7. SIN DATO

- El aviso «pasada no medida» en vivo: en la base y en el sitio no hay ningún caso (no_medidas vacío en los 11); sólo lo probé con datos sintéticos.
- R7FT-105 (mutaciones) y R7VT-101 (período antiguo en el gráfico inicial): no corrí pytest ni probé ese período.
- Vista de celular de diario y mosaico: la emulación se perdió a mitad de prueba (ancho 449 en vez de 375).
- Capturas de pantalla: el panel del navegador estaba oculto y las capturas no dibujan.
- Gráficos juzgados con la vara de dataviz: no los revisé.

## 8. FUERA DE ALCANCE

- Detección, paridad con MIROVA, vigilancias, guardias, pipeline y CI (otros frentes).
- Arreglar nada de lo encontrado.

## 9. FORMAS DE MEJORAR (cada una atada a un hallazgo o medición)

- Frescura por sensor (301, m05): en la tarjeta o en el título del semáforo, «MODIS de noche: última hace 74 h»; y en cobertura, un tercer motivo «NASA no publicó la pasada esperada» cuando un día se cierra sin la pasada nocturna de una plataforma que pasa todos los días.
- Horizonte de MIROVA (302, m06, m07): mostrar en el tablero la misma línea que comparacion.html («última pasada en la tabla de MIROVA: ...») y rotular «MIROVA aún no revisada» en vez de «sin publicación» para las pasadas posteriores.
- Un solo rótulo del nivel cero (303): usar `rotuloNivel` también en el detalle, el popup del mapa general y la leyenda.
- Plazo en todas las lecturas de red (304, R7 decisión 3): reutilizar `fetchConPlazo` en cobertura, miniaturas, agua e historia, y no guardar en caché una lectura en curso más allá del plazo.
- Una columna «publicado» en el CSV (310) con el valor de `mirovaEqVrpDisplay`, más la marca preliminar, el motivo vacío y la marca de MIROVA.
- Nombres (306): revisar con el catálogo de SERNAGEOMIN si «Yate-Hornopirén» y «Corcovado-Yanteles» deben quedar como «Yate» y «Corcovado».

## 10. COSAS QUE FALTAN

- Rastro del cambio NRT a Standard en el tablero: hoy sólo la miniatura dice «· NRT»; si una alerta se apaga con el Standard, desaparece sin rastro. Medí 0 casos en una semana (m08), pero el turno que vio la alerta a las 3 de la mañana no tiene cómo saber que después se fue. Lo sufre el geólogo de turno y quien escribe el reporte del día siguiente.
- Aviso de sensor ausente (301): lo sufre el turno nocturno.
- Cobertura de la sombra (R4FEF-V201): los 42 preliminares no tienen marca «no medida»; lo sufrirá quien publique esos volcanes sin rótulo.
- Una prueba automática que compare la lista de volcanes del tablero, el orden y los nombres contra volcanoes.yaml (m01 lo hace en segundos); lo sufre la próxima etapa de los 87.

## 11. PRUEBAS DE CAMPO

- Esta noche (2026-12-06 a 12-07), mirar si llega una pasada nocturna de Aqua para los 11: decide si 301 es un hueco pasajero o un sensor perdido, y desbloquea si hace falta el aviso por sensor.
- Mañana a las 09:00 UTC, abrir la tarjeta de Chillán y anotar si las pasadas del 2026-12-06 05:42 y 06:24 ya tienen «▲»: mide cuántas horas el rótulo de 302 miente y decide el texto del horizonte.
- Con un geólogo del OVDAS, abrir Copahue y preguntar qué entiende por «SIN DATOS · MÁX 30 D»: decide si 303 se arregla sólo con el texto.
- Preguntar al turno si alguna vez exportó el CSV para un informe: decide la prioridad de 310.
