# VEREDICTO del verificador del frente B (auditoria S213)

## 1. Encabezado

- Fecha y hora del servidor: domingo 2026-12-06. Header Date de `gh api` 11:55:01 GMT al abrir; reloj local 12:28 UTC al cerrar (coinciden dentro del minuto).
- Commit medido: codigo en main `e956bd92364a2f460b7097304c1cad1003b9fc8d` (instantanea `D:\vrp-trabajo\temporales\s213-audit\main\`, comprobada IGUAL a e956bd923 con `git hash-object` en los 9 archivos citados; salida en `vb_s7_comprobaciones.sh`). Datos de `data/mirova_equivalent/` extraidos con `git archive e956bd923` a `D:\vrp-trabajo\temporales\s213-audit\vb\base\` (176 MB). Documentos del loop `fcca5106e906655bef75194ce1f3429c4a8586dd`: no sirven para estos hallazgos (ver SEGUIMIENTOS 1).
- Modelo: Sonnet 5.5 (`claude-sonnet-5-5`). Esfuerzo: lo fija y registra quien orquesta (me indico high); no lo declaro yo.
- CARPETA: `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\vb\`. Temporal: `D:\vrp-trabajo\temporales\s213-audit\vb\`.
- caminos.md escrito antes de abrir ningun archivo citado: `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\vb\caminos.md`, sha256 del archivo completo (con su linea de cierre) `1103fc09f116d75f75686911161a39b86162fbcd89e01e3b8abfb842f812d6f4`, hora 2026-12-06 11:58 UTC. El sha256 del contenido anterior a la linea de cierre es `430abda059b413b93f92d0d2a2b370c9712d874819be512dff8bdb095fb6b81f`. No se volvio a editar.
- No abri: `experiments\_s213_audit\b\`, `docs/PLAN_AUDITORIA_S213.md`, otras carpetas `experiments\_s213_*`. Verifique el sha256 del encargo VB (74c9744b...1e5a) contra SHA256_VERIFICADORES.txt: coincide.
- Que NO mire (para que mi silencio no se lea como "todo bien"): (a) si el tablero (predicado `isValidDetection` ejecutado con node, `scripts/banco_paridad.py::correr_node`) publica las 11 alertas diurnas de 402; (b) los 518 records MODIS sin `solar_zenith_deg` (no se pueden clasificar dia/noche); (c) la copia viva en main posterior a la base (no se midio nada posterior a e956bd923); (d) las imagenes de MIROVA o su CSV (no se uso la referencia); (e) no corri pytest. Llamadas a la API de GitHub: 1 de 8.

## 2. En una pantalla

- 401 CONFIRMADO (g2), 402 CONFIRMADO (g2, con una correccion de fechas), 404 CONFIRMADO (g2): una sola causa, el encendido del dia MODIS del 2026-11-21 (S193) no llego a CLAUDE.md:76, a la ficha ni a D27. Efectivo medido: `mirova_equivalent` True, los otros 5 perfiles False.
- 403 CONFIRMADO EN PARTE (g1): el titulo de D23 es falso para la via en los 3 sensores, pero D23 ya lleva dos marcas que lo dicen (global S186 y local S158 para VIIRS 750).
- 409 CONFIRMADO EN PARTE (g1): enlace, canal y acto son marcadores `<...>` declarados pendientes de SERNAGEOMIN; la parte "sin campo de datos personales" esta REFUTADA (ficha l.29 y l.37).
- 411 CONFIRMADO EN PARTE (g1): geo_utils, scan_geometry y profile no tienen cabecera; banderas_viirs_l1b SI la tiene (con otro rotulo); la cabecera de la via omite VIIRS 375 y fecha mal el encendido (S186 en vez de 2026-11-11). 415 CONFIRMADO (g1) pero ya registrado en MIROVA_DIVERGENCES.md l.3740.
- Hallazgos propios: VB-01 a VB-03 (g1, g1, g2).

## 3. Veredictos por afirmacion

Convencion de cada medicion: pregunta 1 (si lo medido estuviera roto, lo veria la medicion) y pregunta 2 (si el instrumento estuviera muerto, el resultado se veria distinto) van en cada bloque; denominadores y ventana declarados.

### 401. "CLAUDE.md declara MIR solo nocturno; produccion procesa MODIS de dia desde 2026-11-21". Auditor g3. VEREDICTO: CONFIRMADO. Mi gravedad: 2.

- Evidencia, texto: `CLAUDE.md` l.76 (e956bd923, TEXTO): "MIR sólo nocturno." dentro de "Reglas científicas (no negociables)". `pipeline/profiles/mirova_equivalent.yaml` l.539: `enable_daytime_modis: true`, con el comentario de l.530-538 que fecha la decision de Nicolas el 2026-11-21 (S193).
- Efectivo, no solo escrito: `vb_s7_salida.txt` bloque A, carga real de `pipeline.profile` por perfil: mirova_equivalent DAY_MODIS=True; guardia_k_modis, guardia_k_viirs, experimental, sombra_34 y sombra_codigo_mirova False (control: la medicion distingue perfiles, no devuelve siempre lo mismo). Bloque B: `nrt.yml` corre `--profile mirova_equivalent`.
- En los datos (`vb_s1_salida.txt`, denominador: 16.482 records MODIS de los 45 JSON de `data/mirova_equivalent` en e956bd923, `max processed_utc` 2026-12-06T08:14:16Z): 776 pasadas MODIS con `solar_zenith_deg` < 90 y dayflag 1 (coinciden 776 de 776 contra `dayflag`; 75.302 con cenit >= 90 tienen dayflag 0, ninguna discrepancia). Con VRP > 0 de dia: 19 (17 en noviembre y 2 en diciembre en `MODIS_dia_por_mes`), de las cuales 11 son del barrido de 402 y 8 llegaron por el NRT desde el 2026-11-22 (`vb_s2_salida.txt`). Control positivo: las columnas de noche existen y son >0; control de borde: VIIRS tiene 0 pasadas con cenit < 90, como exige su flag en False.
- Caminos de caminos.md: C1 ("MIR solo nocturno" como definicion fisica del VRP): no lo salva, porque el pipeline publica VRP MIR de dia (p. ej. 34,856 MW de Chillan MODIS_AQUA 2026-11-10 21:15); el propio codigo usa la misma expresion con otro alcance (`mirova_v750_codigo.py` l.526: "MIR sólo es nocturno", para la zona A del laboratorio). C2/C3 (otro perfil, el caller transforma el flag): descartados por el bloque A y B. C6 (publica vs procesa): el record se escribe en el JSON que lee el tablero; el predicado no lo corri (SIN DATO).
- Por que baje de 3 a 2: la contradiccion es de un documento interno, no de lo que ve el operador: `frontend/index.html` l.463-464 ya dice "MODIS se procesa también de día en los 11 volcanes con MIROVA" y las pasadas diurnas se marcan (l.1255, `diurno.js`). El riesgo real es el de una sesion que lea CLAUDE.md y aplique un filtro nocturno a MODIS o desconfie de un record diurno, mas que una alerta mal decidida. Lo que si pesa: `pipeline/diurno.py` (seccion PREGUNTAS, "MAGNITUD diurna") deja escrito que la magnitud diurna no tiene correccion de reflejo; CLAUDE.md es el lugar donde esa cautela debia vivir.
- Arreglo propuesto: reemplazar l.76 por "MIR de dia solo en MODIS desde el 2026-11-21 (decision de Nicolas, S193, flag `enable_daytime_modis`); VIIRS solo de noche; la magnitud diurna no corrige reflejo solar (pipeline/diurno.py, PREGUNTAS)". Decision de Nicolas: la regla es suya y figura como "no negociable"; el texto nuevo solo registra lo que ya decidio, pero conviene que lo vea. Si quisiera volver a noche, es decision suya y A45 (yaml).

### 402. "Ficha v1.71 dice que el dia MODIS no reprocesa la historia; el barrido del 2026-11-30 publico 350 pasadas diurnas del 31-oct al 21-nov (11 alertas)". Auditor g2. VEREDICTO: CONFIRMADO, con una correccion de fechas. Mi gravedad: 2.

- Evidencia, texto: `docs/FICHA_SDA_VRP_CHILE.md` l.139 (e956bd923, TEXTO): "La historia no se reprocesa de día: el NRT procesa hacia adelante y rellena sólo sus 7 días hacia atrás." (fila v1.71, 2026-11-22). Citada de la capa de texto de un Markdown, fraseo parcial entre comillas.
- Conteo por dos caminos independientes:
  1. `vb_s2_salida.txt` y `vb_s3_salida.txt` (por el campo `first_processed_utc`): 350 records MODIS con cenit < 90 y `datetime_utc` entre 2026-10-31 y 2026-11-21 tienen `first_processed_utc` el 2026-11-30 (02:17 a 02:31 UTC); 11 con vrp > 0. Son 177 Terra y 173 Aqua, en los 11 volcanes del NRT (28 a 37 cada uno).
  2. `vb_s6_salida.txt` (por git, sin usar ese campo): los 11 commits "Barrido de huecos ... 2026-11-30" (`66c908cd2 ecdc4eecd c087c31d4 155ee34ee 9fa9d593b 1462e9714 00460680f 2a8ef981d 15751e38c b41eb2d91 979d76090`) agregaron, comparando cada JSON con el de su padre, exactamente 350 records, todos MODIS de dia (cenit < 90), ninguno nocturno ni VIIRS; 11 con vrp > 0.
- Las 11 alertas: 10 de Nevados de Chillan (4,784 a 34,856 MW; 2026-11-02 a 2026-11-14) y 1 de Planchon-Peteroa (2,506 MW, 2026-11-09 20:40 UTC). Lista completa en `vb_s2_salida.txt`.
- Correccion al titulo: el rango real de las 350 es 2026-10-31 12:35 a 2026-11-14 22:05 UTC (`vb_s3_salida.txt`, min/max), no hasta el 21-nov. Del 15 al 21-nov hay otras 160 pasadas diurnas, pero las publico el NRT hacia atras el 22 al 24-nov (135, 23 y 2), que es lo que la ficha dice y sin alertas. Total diurnas MODIS entre el 31-oct y el 21-nov: 510 (350 + 160).
- Mecanismo (leido): `.github/workflows/barrido-huecos.yml` l.1-27 (domingo 20:43 UTC, dias 9 a 30 hacia atras, `--solo-sin-record`, perfil mirova_equivalent): procesa toda pasada sin record. Antes del encendido las pasadas diurnas de MODIS no tenian record, asi que desde el 2026-11-21 eran "huecos" y el barrido las relleno con el dia ya encendido. No hay en `scripts/run_pipeline.py` (l.706-719, 783) ni en `tests/test_barrido_huecos_s198.py` ninguna condicion de fecha para el dia.
- Por que importa: las filas de ficha de ese dia (v1.133, v1.134, v1.135) dicen "sin cambio de lógica de detección ni de valores publicados" mientras el barrido agregaba 350 pasadas y 11 alertas con VRP hasta 34,9 MW. Ninguna fila de la ficha menciona el barrido sobre el dia (busque "barrido" junto a "diurn" o "de día" en todo `docs/` y `tasks/` de las dos instantaneas: 1 coincidencia, que habla de otra cosa).
- Caminos de caminos.md: C1 (otro sentido de "no reprocesa"): la ficha dice historia y el barrido es historia anterior al 2026-11-21: mismo sentido. C2 (instrumento): los dos caminos coinciden. C3 (reemision): las 350 no existian antes (el padre de cada commit no las tiene). C6 (doble conteo): clave `datetime_utc+sensor` unica por JSON. C7: las 11 alertas estan en el JSON publicado; si el tablero las dibuja es SIN DATO.
- Arreglo propuesto: (a) fila de ficha (version al mergear, regla S185) que declare el barrido del 2026-11-30 y las 350 pasadas; nota en la fila v1.71; (b) tarea aparte: decidir si el barrido necesita un corte de fecha para el dia. Decision de Nicolas: SI. El dijo "la historia no se reprocesa de dia" y el barrido la contradice en la practica; solo el puede elegir entre conservar las 350 (aportan las 10 alertas diurnas de Chillan en erupcion que MIROVA tambien vio) o retirarlas, y esto ultimo tocaria `store.py` o los JSON (A45).

### 403. "D23 dice que el Test 1 no detecta en produccion; con la via es alerta directa". Auditor g2. VEREDICTO: CONFIRMADO EN PARTE. Mi gravedad: 1.

- Parte confirmada: `docs/MIROVA_DIVERGENCES.md` l.2970 (TEXTO): "## D23: El Test 1 (NTI > K1) del paper no es un camino de detección en producción; sus píxeles sólo cuentan si además pasan los Tests 2 y 3. **ABIERTA**". En la via: `pipeline/mirova_v750_codigo.py` l.519 (docstring): "el Test 1 (NTI > -0,7 de noche) es una alerta directa", l.571 `absol = nti_roi > u_abs` y l.577 `mask = ctx1 | absol | p2[0] | p2[1] | p2[2]`; `detectar_mirova` es la misma funcion para los tres sensores (la llama `procesar_grilla`, l.911), con u_abs -0,7 de noche y -0,5 de dia (l.562, 564).
- Medicion (`vb_s5_salida.txt`, denominador: records con `via_codigo_mirova` True en e956bd923: MODIS 15.964, V375 29.388, V750 30.726): `diag_codigo_mirova.n_abs > 0` en 3, 177 y 45 records, todos con vrp > 0. Control: `n_p1 > 0` (contextual) da 517, 8.029 y 2.086, o sea el instrumento ve las dos cosas por separado. Ningun record tiene alerta solo por el Test 1 (n_p1 = n_p2 = 0 y n_abs > 0: lista vacia): el Test 1 suma celdas y VRP, pero en estos datos nunca es el unico disparador del record. 211, 241 y 1.594 records via no traen `n_abs` (campo ausente, no 0; SIN DATO para ellos).
- Parte que cambia: el documento ya lo dice dos veces. Marca global S186 (l.24-33): "Toda divergencia de este catálogo que describa K (detector, fondo de anillo, Test 1 integrado, ...) describe hoy la guardia K ... no lo que se publica." Y D23 l.2972 (marca S158): en VIIRS 750 los pixeles con NTI sobre K1 "son alerta directa y salen del fondo de los tests contextuales. Confirma D23 y el GAP #A". Lo que falta es que la marca local nombre MODIS y VIIRS 375 (el codigo es el mismo) y que el titulo diga que describe la guardia. Cifras de la seccion (0,09 / 1,34 / 0,12 %) son de K: la via da 0,02 / 0,60 / 0,15 % (n_abs>0 sobre records via).
- Caminos: C1 (dos sentidos de "Test 1"): D23 habla del NTI > K1 del paper, igual que la via. C3 (marcada obsoleta): marcada por las dos marcas, no por el titulo. C5 (describe la guardia): cierto y es lo que hace que sea 1 y no 2.
- Arreglo propuesto: una marca A113 en D23 que diga "en produccion (via, los tres sensores) el Test 1 es alerta directa; el titulo describe la guardia K" y reemplace las frecuencias. No es decision de Nicolas.

### 404. "D27 dice que el dia no existe y cita ENABLE_DAYTIME_MODIS = False; efectivo True". Auditor g2. VEREDICTO: CONFIRMADO. Mi gravedad: 2.

- Evidencia, texto: `docs/MIROVA_DIVERGENCES.md` l.3102 (TEXTO): "## D27: El día no existe: la Tabla 1 diurna (K1 = -0,6, C1 = 0,02, C2 = 15) está escrita y nunca se ejecuta. **DELIBERADA (MISSION: sólo noche)**". L.3176 (TEXTO, texto conservado por historia): "`ENABLE_DAYTIME_MODIS = False`". `vb_s7_salida.txt` bloque F: 0 menciones de S193 dentro de D27 (l.3102-3178); bloque A: efectivo True en produccion (ver 401). Las marcas de D27 (S151 x3, S160, l.3105-3172) dicen "pendiente de A/B" y "encendiendo hoy daria una rama a medias": ninguna registra el encendido de S193.
- Parte que sigue siendo cierta: para VIIRS D27 sigue vigente (ENABLE_DAYTIME_VIIRS False en los 6 perfiles; 0 pasadas VIIRS diurnas en los datos). El encendido de MODIS si aparece en el documento, pero lejos: l.3743 (marca S208, bajo "MODIS de día: K1 y corte de reflejo") y la linea de producto del yaml; D27 no se enteró. `docs/MISSION.md` l.209-213 ya habla de "desde el encendido de un sensor".
- Las dos "caras latentes" que D27 describe (C2 diurno no llega a los Tests 2 y 3; flag no abre las compuertas previas) las cerro S190 adenda V (`pipeline/diurno.py` `aplica_filtro_nocturno` extendida a MODIS, citada en su docstring); no las re-medi: SIN DATO.
- Caminos: C1/C3 (constante vs perfil): cubierto por el bloque A. C2 (marca A113 en otra parte): busque "D27" en todo docs/ y CLAUDE.md: solo MISSION.md l.209, que usa D27 de forma condicional (correcta). C5 (duplicado con 401 y 402): fundido, ver Seccion 6.
- Arreglo propuesto: marca A113 al inicio de D27: "S193: MODIS de produccion procesa de dia desde el 2026-11-21 (`enable_daytime_modis: true` en mirova_equivalent); D27 sigue vigente solo para VIIRS". No es decision de Nicolas (ya la tomo).

### 409. "Ficha SDA sin enlace publico, canal ni acto, y sin campo explicito de datos personales". Auditor g1. VEREDICTO: CONFIRMADO EN PARTE (la ultima parte, REFUTADA). Mi gravedad: 1.

- Confirmado: `docs/FICHA_SDA_VRP_CHILE.md` l.12 (TEXTO) "Canal de consulta/reclamación: `<completar: sí/no; vía OVDAS u otra>`"; l.16 "Más información: `<enlace institucional>`"; l.21 "Acto que lo estableció: `<tipo, número, fecha, enlace>` seguido de "Información no disponible."" Son marcadores sin llenar.
- Contexto que el hallazgo omite: l.4-5 (TEXTO) declaran que "los campos legales/institucionales marcados `<completar>` los debe validar SERNAGEOMIN antes de cualquier publicación", la plantilla (`GUIA_MAESTRA_TRANSPARENCIA_ALGORITMICA.md` l.156, TEXTO) admite "Acto que lo estableció: <tipo, número, fecha, enlace o vacío>", y la Guia (l.40) dice que las Recomendaciones son "buenas prácticas voluntarias". La misma Guia (l.52) dice que la URL publica del despliegue es "el enlace con más información del SDA": `https://mendozavolcanic.github.io/VRP-chile/` (l.56, tabla 2.1), que la ficha podria poner en l.16 sin esperar a nadie.
- REFUTADO: "sin campo explícito de datos personales". L.29 contiene "¿Datos personales?: No." y "¿Sensibles?: No." (`vb_s7_salida.txt` bloque I, `contiene "Datos personales": True`), y l.37 "Política de privacidad: No aplica (sin datos personales)". La plantilla pide exactamente ese campo (Guia l.164) y esta.
- Caminos: C1 (otro nombre/palabra buscada): era el caso. C2 (la vara): la plantilla de la Guia es la vara, y permite el acto vacio. C3 (el enlace vive en otro lado): lo nombra la Guia, no la ficha.
- Arreglo propuesto: poner la URL publica en l.16; canal y acto quedan para quien represente a SERNAGEOMIN. Decision de Nicolas/SERNAGEOMIN: SI para canal y acto (la ficha dice que el organismo valida); NO para el enlace si el acepta la URL de la Guia.

### 411. "Modulos de decision sin cabecera FICHA; la de la via omite VIIRS 375 y fecha mal el encendido". Auditor g1. VEREDICTO: CONFIRMADO EN PARTE. Mi gravedad: 1.

- Confirmado: `pipeline/geo_utils.py`, `pipeline/scan_geometry.py` y `pipeline/profile.py` no contienen la palabra "ficha" en ningun caso (`vb_s7_salida.txt` bloque J, 36 archivos de pipeline/, 13 sin cabecera). La convencion (GUIA_MAESTRA_TRANSPARENCIA_ALGORITMICA.md l.98-100) exige cabecera en "cada archivo que clasifique/prediga/decida". geo_utils fija el ancla de deteccion de la que sale `distance_class` (lo usa `scripts/run_pipeline.py` l.84), asi que cae en la regla; profile.py carga los umbrales (es el origen de cada decision, aunque no decide); scan_geometry describe una correccion de area que produccion no ejecuta (su propio docstring, nadir fija), asi que alli la cabecera pesa menos.
- REFUTADO para `pipeline/banderas_viirs_l1b.py`: l.1-4 abren con "# FICHA (SDA, CPLT 372): lectura de radiancias del L1B de VIIRS ..." con Que decide / No detecta ni clasifica. Usa otro rotulo que el "FICHA SDA" de la plantilla, por eso un grep literal de "FICHA SDA" no lo ve. Nota: no hay prueba que exija la cabecera (`grep -rl "FICHA SDA" tests`: 2 archivos, ninguno es un guard de cabeceras).
- Confirmado, `pipeline/mirova_v750_codigo.py` l.3-8 (TEXTO): el Objetivo nombra "VIIRS 750 m (M13/M15) y para MODIS" y la lista de flags solo `enable_v750_codigo_mirova` y `enable_modis_codigo_mirova`; VIIRS 375 aparece recien en la nota S190 de l.7-8, que dice "MODIS desde S172, VIIRS 375 y 750 desde S186". Fecha mal: los flags de VIIRS se mergearon el 2026-11-11 (#974 a las 13:09:21 UTC y #983 a las 13:22:12 UTC, `git log` con `--since` al 2026-11-11, mis comandos en esta sesion), en las sesiones S177 B1 y B2; S186 es la sesion que lo marco en los documentos (2026-11-15). La ficha (l.25) y MIROVA_DIVERGENCES (l.24-26) dicen "desde el 2026-11-11" y estan bien. Los commits de borrador `f3350b759` y `60411e3ce` son del 2026-11-09 y no estan en produccion hasta el merge.
- Arreglo propuesto: cabecera FICHA en geo_utils.py (y en clustering.py y vrptir.py, ver VB-02); reescribir l.3-8 de la via con V375 (I04/I05, `enable_v375_codigo_mirova`) y las fechas 2026-11-02 (#934), 2026-11-11 (#974, #983). Son comentarios; `pipeline/mirova_v750_codigo.py` no esta en la lista A45 de CLAUDE.md (`process_*.py`, `store.py`, `mirova_equivalent.yaml`), pero quien orquesta decide si exige tag igual. No es decision de Nicolas.

### 415. "Cinco pasadas MODIS crepusculares de junio y julio procesadas con umbrales diurnos del .m antes del encendido (0 MW)". Auditor g1. VEREDICTO: CONFIRMADO. Mi gravedad: 1.

- `vb_s4_salida.txt` (denominador: 16.482 records MODIS; 518 sin `solar_zenith_deg` no clasificables): hay exactamente 5 records MODIS con cenit < 90 y fecha anterior al 2026-10-31, y no estan solo en Chaiten.json: Chaiten Terra 2026-06-09 12:20 (cenit 89,96), Chaiten Aqua 2026-07-17 21:30 (89,71), Llaima Aqua 2026-07-25 21:40 (89,0), PuyehueCordonCaulle Aqua 2026-07-25 21:40 (89,49), Villarrica Aqua 2026-07-25 21:40 (89,14). Los 5: `dayflag` 1, umbrales diurnos (u_nti2 0,02 y u_eti2 0,02 en la pasada 1, contra 0,003 de noche), `motivo_vacio` None (se midieron, no son "no medida"), vrp 0, `regimen.perfil` `_s172_retro_paquete`, `via_codigo_mirova` True.
- Control (pregunta 1): los 7 records MODIS con cenit entre 90 y 90,5 tienen dayflag 0, o sea el criterio `dayflag = 0 si cenit > 90` separa donde dice. Pregunta 2: el script imprime el total de MODIS (16.482) junto al conteo, un 0 no pasa por "no medi".
- Ya registrado: `docs/MIROVA_DIVERGENCES.md` l.3740 (TEXTO): "5 pasadas MODIS de crepúsculo (cenit 89,0 a 89,96°) se procesaron con los umbrales diurnos, ninguna con alerta. CONFIRMADO; efecto observado nulo." El hallazgo coincide con un hecho que el proyecto ya conocia (D36, tabla "Día o noche"); no es nuevo, y la gravedad 1 es la que el documento ya asigna.
- Caminos: C1 (definicion de crepuscular): usa el cenit del propio record, igual que el `.m` y que `pasada_es_diurna`. C3 (orden de gates): el record muestra los umbrales diurnos aplicados. C5 (JSON del vivo): leí e956bd923, no el vivo.
- Arreglo propuesto: ninguno de producto. Si se quiere un solo criterio de dia entre `store.py` (elevacion en lat/lon del volcan) y la via (cenit del pixel central), es cambio de `store.py`: A45 y decision de Nicolas. Para MODIS el desajuste ya no importa desde el 2026-11-21 (el dia se acepta en ambos); queda para VIIRS.

## 4. Hallazgos propios

### VB-01. ENABLE_DAYTIME_MODIS se enlaza por valor al importar en store.py y process_modis.py, y diurno.py lo lee vivo
- TÍTULO: ENABLE_DAYTIME_MODIS se copia al importar en dos consumidores; el tercero lo lee vivo
- ARCHIVO:LÍNEA: `pipeline/store.py:57` y `:681`; `pipeline/process_modis.py:142` y `:618`; contra `pipeline/diurno.py:96-99` (e956bd923)
- QUÉ PASA: el dia de MODIS lo deciden tres consumidores. `diurno.modis_diurno_habilitado` (filtro previo a la descarga y salto del gránulo) lee `pipeline.profile.ENABLE_DAYTIME_MODIS` en cada llamada; `store.py` y `process_modis.py` lo importan con `from pipeline.profile import ENABLE_DAYTIME_MODIS`, o sea lo congelan al importar. Es la clase "el flag no llega a todos sus consumidores" (A118/A89) que S192 cerro para VIIRS, que lee vivo.
- CÓMO SE VE EN EL DASHBOARD: invisible. En produccion el perfil se fija antes de importar (`run_pipeline.py` l.68-83), asi que los tres coinciden (`vb_s7_salida.txt` bloque A).
- CÓMO REPRODUCIRLO: `bash vb_s7_comprobaciones.sh` bloque O; con `monkeypatch` de `pipeline.profile.ENABLE_DAYTIME_MODIS` en un test, `diurno` cambia y `store` no (no lo corri: pytest vetado, SOSPECHA del efecto).
- CONFIANZA: CONFIRMADO (lectura del enlace por valor); el efecto bajo parche, SOSPECHA.
- GRAVEDAD: 1. Solo muerde a un test o un A/B que parchee el modulo (el error de S92 que `diurno.py` cita).

### VB-02. Diez modulos mas de pipeline/ sin cabecera FICHA, entre ellos clustering.py y vrptir.py
- TÍTULO: Faltan cabeceras FICHA en 13 de 36 archivos de pipeline/, no solo en 3
- ARCHIVO:LÍNEA: `vb_s7_salida.txt` bloque J (SIN: `anomaly_pixels.py`, `audit_metrics.py`, `clustering.py`, `constants.py`, `detect_tirvolch.py`, `diag_fondo.py`, `geo_utils.py`, `mirova_csv_loader.py`, `product_version.py`, `profile.py`, `scan_geometry.py`, `vrptir.py`, `__init__.py`)
- QUÉ PASA: el hallazgo 411 cita 4 archivos; el mismo grep encuentra 13 sin ninguna cabecera, incluidos `clustering.py` (elige el cumulo principal en la guardia K) y `vrptir.py` (VRP TIR, camino distinto del MIR). Cuales de ellos "deciden" es juicio; `__init__.py` esta vacio.
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `bash "C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\vb\vb_s7_comprobaciones.sh"`, bloque J.
- CONFIANZA: CONFIRMADO (ausencia); que cada uno sea modulo de decision, SOSPECHA.
- GRAVEDAD: 1.

### VB-03. El barrido semanal de huecos no tiene guarda contra rellenar historia diurna cuando se encienda el dia de un sensor
- TÍTULO: Sin corte de fecha para el dia en el barrido de huecos: la regla "la historia no se reprocesa de dia" depende de que no queden huecos
- ARCHIVO:LÍNEA: `.github/workflows/barrido-huecos.yml` l.1-27 (cron `43 20 * * 0` en l.27); `scripts/run_pipeline.py:706-719,783`; `tests/test_barrido_huecos_s198.py` (sin condicion de dia)
- QUÉ PASA: el barrido procesa "sólo las pasadas que todavía no tienen record" de los dias 9 a 30; cualquier pasada diurna anterior al encendido es un hueco. Ocurrio una vez (350 pasadas, 402). Si en el futuro se enciende `enable_daytime_viirs` (D-10, issue #813), el barrido rellenara hasta 22 dias de dia VIIRS sin avisar, y la ficha dira "sin cambio de valores publicados" como el 2026-11-30.
- CÓMO SE VE EN EL DASHBOARD: en el primer domingo tras el encendido, pasadas diurnas y alertas aparecen con fecha de hasta 30 dias atras sin marca de reproceso.
- CÓMO REPRODUCIRLO: `python -I vb_s6_barrido_git.py` (cuenta lo que agrego cada commit "Barrido de huecos") y leer los archivos citados; la extension a VIIRS es inferencia por lectura, no medida.
- CONFIANZA: CONFIRMADO para el incidente y la ausencia de guarda; SOSPECHA para la repeticion con VIIRS.
- GRAVEDAD: 2.

## 5. SEGUIMIENTOS (visto fuera de mi eje)

1. Los documentos de la rama `loop/activo` en `fcca5106e` no son los que citan los hallazgos: `docs/FICHA_SDA_VRP_CHILE.md` tiene 69 lineas (v1.19) y `docs/MIROVA_DIVERGENCES.md` 3.502 lineas, contra 211 y 3.821 en main e956bd923 (`vb_s7_salida.txt` bloque P). Los numeros de linea de 402, 404, 409 y 403 solo existen en la version de main. La vara dice "documentos del loop en fcca5106e"; para estos hallazgos la vara correcta es main. Confianza CONFIRMADO. Lo senalo para que quien orquesta aclare la vara en el plan.
2. Guiones largos y medios en documentos del repo, contra la regla de Nicolas (`grep -c` debe dar 0): `docs/FICHA_SDA_VRP_CHILE.md` 16 largos y 1 medio, `docs/MIROVA_DIVERGENCES.md` 292 largos y 14 medios, `CLAUDE.md` 0 (`vb_s7_salida.txt` bloque N). La ficha es la que se publica. CONFIRMADO. No lo toque.
3. La ficha de transparencia lleva el titulo con raya larga (l.1: "Ficha de Transparencia Algorítmica" y "VRP Chile" separados por una raya larga), mismo punto que el anterior.

## 6. Fusiones de duplicados

- 401, 402 y 404 comparten causa raiz: el encendido del dia MODIS (S193, decision de Nicolas del 2026-11-21) no se propago por completo (A113) a CLAUDE.md, a la ficha y a D27. 402 agrega un mecanismo propio (el barrido) y por eso va aparte; VB-03 es su generalizacion.
- 403 y 404 comparten el patron "divergencia descrita sobre K sin marca local de la via"; la marca global S186 las cubre en general.
- 415 duplica un hecho ya registrado en `docs/MIROVA_DIVERGENCES.md` l.3740.

## 7. VERIFICADO LIMPIO (que mire, con el comando y contra que vara)

- Flag efectivo del dia MODIS por perfil: `bash vb_s7_comprobaciones.sh`, bloque A (carga real de `pipeline.profile`, 6 perfiles). Vara: el valor que el codigo lee, no el texto del yaml; control: 5 perfiles dan False.
- `dayflag` del record = (cenit > 90 ? 0 : 1): `python -I vb_s1_dia_modis.py <base>`, 776 de 776 pasadas con cenit < 90 tienen dayflag 1 y 75.302 de 75.302 con cenit >= 90 tienen 0 (`vb_s1_salida.txt`, ultima linea). Vara: el campo del propio record.
- El barrido del 2026-11-30 agrego solo MODIS diurno (350) y ningun record nocturno ni VIIRS: `python -I vb_s6_barrido_git.py` (vara: diferencia contra el commit padre). Control positivo implicito: el mismo script cuenta las claves nuevas por commit y da 28 a 37 por volcan, igual al otro camino (`vb_s3_salida.txt`).
- Las 160 diurnas del 15 al 21-nov publicadas el 22 al 24-nov son las que la ficha declara (NRT 7 dias hacia atras): `vb_s3_salida.txt`, grupo `nrt_1122_24`, 0 con vrp > 0.
- Merges de VIIRS 375 y 750: #974 2026-11-11 13:09:21 UTC y #983 13:22:12 UTC, `git log e956bd923 --since=2026-11-11T12:00:00Z --until=2026-11-11T15:00:00Z` (vara: fecha de commit del merge).
- La instantanea `D:\vrp-trabajo\temporales\s213-audit\main\` es e956bd923 para los 9 archivos citados (`git hash-object` contra `git rev-parse e956bd923:<ruta>`).

## 8. SIN DATO

- Si el tablero publica las 11 alertas diurnas de 402 (no ejecute `correr_node` ni `isValidDetection`; el JSON las contiene, pero "publica" se define por el predicado del tablero).
- Los 518 records MODIS anteriores a la via sin `solar_zenith_deg`: no se puede decir cuantos son diurnos.
- Los 211, 241 y 1.594 records via sin `n_abs`: el Test 1 no se puede medir en ellos.
- Si la cara latente de D27 (C2 diurno, compuertas previas) quedo cerrada en el codigo: la cita de `diurno.py` dice que si, no lo re-medi.
- Efecto bajo parche de VB-01 (sin pytest).

## 9. FUERA DE ALCANCE

El fondo de la decision de Nicolas de encender el dia MODIS (A/B de S190, `experiments/_s190_diurno/`), la calidad cientifica de las magnitudes diurnas, cualquier cambio posterior a e956bd923, la referencia de MIROVA, y todo lo que toque `pipeline/` (A45).

## 10. Scripts y salidas en la carpeta (no se borran)

`vb_s1_dia_modis.py` / `vb_s1_salida.txt`, `vb_s2_dia_historia.py` / `vb_s2_salida.txt`, `vb_s3_barrido350.py` / `vb_s3_salida.txt`, `vb_s4_crepusculo.py` / `vb_s4_salida.txt`, `vb_s5_test1_via.py` / `vb_s5_salida.txt`, `vb_s6_barrido_git.py` / `vb_s6_salida.txt`, `vb_s7_comprobaciones.sh` / `vb_s7_salida.txt`. Comando general: `python -I <script> D:/vrp-trabajo/temporales/s213-audit/vb/base` (s6 no lleva argumento). Todos de solo lectura. `hallazgos.csv` lista mis 3 hallazgos propios y, con prefijo `V`, el veredicto de cada uno de los 7 verificados.
