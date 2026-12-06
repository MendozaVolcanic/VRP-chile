# VEREDICTO del verificador VA (frente A, auditoría S213)

- Fecha y hora del servidor al cerrar: 2026-12-06 12:36 UTC (`date -u` en Git Bash).
- Commit medido: código en main e956bd92364a2f460b7097304c1cad1003b9fc8d (instantánea `D:\vrp-trabajo\temporales\s213-audit\main\`; comprobé que `frontend/index.html`, `cobertura.js` y `diario.html` de la instantánea tienen el mismo sha256 que `git show e956bd923:<archivo>`). Documentos del loop: fcca5106e. El sitio publicado (https://mendozavolcanic.github.io/VRP-chile/) lo miré hoy, 12:17 a 12:33 UTC; puede ser posterior a la base y por eso lo rotulo «sitio vivo».
- Modelo y esfuerzo: modelo Sonnet 5.5 (claude-sonnet-5-5). Esfuerzo: el fija y registra quien orquesta (high); no lo declaro yo.
- CARPETA: `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\va\` · temporal: `D:\vrp-trabajo\temporales\s213-audit\va\`.
- caminos.md: escrito antes de abrir ningún archivo citado; sha256 del contenido previo a la línea final `b8ca51c09e5b37f80faa4dac149671ed4ba2c63d76bfde977030a6d597377903` (12:11:00 UTC); sha256 del archivo con su línea de cierre `aa05dda8027dd29974206c8b816bc35da4ef7c32d745aa10e307ca956c06269f` (12:11:31 UTC). No se volvió a editar.
- No abrí `_s213_audit\a\`, ni `docs/PLAN_AUDITORIA_S213.md`, ni otras carpetas `_s213_*`. Tampoco corrí pytest ni llamé a NASA. Usé 1 llamada a la API de GitHub (`gh issue view 1196`) y bajé una vez el CSV público de Mirova-v1 por `raw.githubusercontent.com` (9,9 MB, a mi temporal) para comprobar contra el remoto lo que dice el tablero.
- Qué NO miré: el tablero en móvil o con otro período que el por defecto (30 d); `mosaico.html` en vivo (sólo leí su `mirovaEqVrp`); la causa de que falte Aqua de madrugada desde el 4-dic (no se puede saber sin llamar a NASA); el comportamiento real de un navegador ante una conexión TCP colgada (lo simulé reemplazando `fetch`).

## En una pantalla

1. Los 5 hallazgos se sostienen. 301, 302, 303 y 304 CONFIRMADOS; 309 CONFIRMADO (latente: reproduje 0 de 76.078 diferencias y mi control sintético sí ve las divergencias).
2. 302 es peor de lo que dijo el auditor: en el sitio vivo a las 12:32 UTC la tarjeta de Nevados de Chillán dice «sin publicación de MIROVA» para 2,04 MW, y Mirova-v1 publicó 2,04 MW «Bajo» para esa pasada (procesado 09:16 UTC). Lo mismo con Isluga 0,39 MW y Tupungatito 0,09 MW: 3 de 5 tarjetas con ese texto estaban equivocadas. La copia de la referencia en el sitio tenía `generated_at` 07:27 UTC. Gravedad mía: 3.
3. 303 es más amplio que Copahue: 47 de los 53 volcanes del mapa dicen «Sin datos» en el popup teniendo una pasada medida en las últimas 48 h (5 de los 11 Tier A). Lo recojo como VA-01.
4. Hallazgos propios: VA-01 (alcance de 303), VA-02 (el sync de la referencia corre cada 6 a 9 h, no cada hora), VA-03 (SOSPECHA: la vigilancia por plataforma no ve la pérdida de un sensor sólo nocturno).

## Veredictos

| id | veredicto | gravedad auditor | gravedad mía | decide Nicolás |
|---|---|---|---|---|
| 301 | CONFIRMADO (la causa de la ausencia queda SIN DATO) | 2 | 2 | Sí (reponer un aviso de texto que él quitó en S178) |
| 302 | CONFIRMADO, con ejemplo vivo | 2 | 3 | Sí en la redacción del rótulo; el cron no |
| 303 | CONFIRMADO, más amplio (VA-01) | 2 | 2 | No |
| 304 | CONFIRMADO EN PARTE (mecanismo probado; probabilidad real SIN DATO) | 1 | 1 | No |
| 309 | CONFIRMADO (latente) | 1 | 1 | No |

### 301 · Un sensor entero puede dejar de llegar y el tablero sigue en «Sistema Operativo»: CONFIRMADO, gravedad 2

Los caminos que probé de `caminos.md` (C301-1, 2, 3, 4, 6) y qué dio cada uno:

- La premisa de datos es cierta. En los 11 Tier A, `MODIS_AQUA` nocturno (szn > 90) tuvo 11 records por día hasta el 2026-12-03 y 0 los días 4, 5 y 6 (`s301_sensores_salida.txt`). Control positivo del mismo script: VIIRS NOAA-20 y NOAA-21 tienen filas los tres días, y Terra pasa a 0 desde el 12-02 (cese anunciado, `scripts/ceses_esperados.json`). Si el instrumento estuviera muerto, VIIRS saldría 0 también.
- No es un problema de clasificación día/noche: las pasadas Aqua de madrugada desaparecen por completo (`s301_aqua_amanecer_salida.txt`: Villarrica, Llaima y Puyehue tienen su última de madrugada el 12-03 07:25 y ninguna el 4, 5 ni 6; Isluga, el 12-02 08:20). Sigue llegando Aqua de tarde (`s301_aqua_dia_salida.txt`: 11 el 12-03, 8 el 12-04, 11 el 12-05).
- Por qué el semáforo no lo ve: `frontend/index.html:2048-2060` (`lastEventTime`) toma la última pasada nocturna de cualquier sensor, `:3065` alimenta `monitoringFreshness` y `:2799-2808` rotula «Sistema Operativo» cuando el peor Tier A está fresco. Con VIIRS entregando cada noche, la frescura nunca baja. En el sitio vivo: `status-text` = «Sistema Operativo», punto `mon-fresh`, título «última pasada hace 6 h»; no existe `#aviso-cese-plataformas`.
- El aviso «no medido» (`cobertura.js`) tampoco lo cubre: `data/cobertura/Isluga.json` y `Villarrica.json` (e956bd923) traen `no_medidas: []` y `MODIS_AQUA` aparece en `dias_cerrados` del 12-02 al 12-05. Para ese sistema, el día se buscó y «se midió todo lo que había»; que no haya madrugada no deja marca.
- El único mecanismo de «sensor que se fue» es para ceses anunciados (`frontend/cese_plataformas.js`, Suomi NPP y Terra) y su cabecera dice «S178: el aviso de texto se quitó por pedido de Nicolás; queda la línea vertical». Aqua no está en `CESES`.
- Fenómeno físico, para el geólogo: queda sin ninguna mirada MODIS de noche. Los Tier A se vigilan de noche con dos satélites VIIRS (NOAA-20 y NOAA-21). Una anomalía débil que a veces sólo ve MODIS (A77: foco sub-píxel) tiene menos oportunidades, y el operador no se entera.
- Qué rebaja: «Sistema Operativo» sigue siendo literalmente cierto para VIIRS. Y hay un aviso interno, el issue #1196 («Guardia K de MODIS: vigilancia ciega», 2026-12-06 03:37 UTC), pero va a Nicolás, no al operador, y habla de la guardia K de Isluga, no de la pérdida de la noche MODIS.
- SIN DATO: la causa de que falte Aqua de madrugada. La memoria del proyecto dice «borde el 3, huecos de NASA el 4 y 5-dic» (project_s212_estado, sólo leída); no la comprobé porque exige llamar a NASA, que mi encargo prohíbe.
- Arreglo que propondría (sin implementar): una línea por sensor en la tarjeta y en el título del semáforo, «MODIS: sin pasadas nocturnas desde <fecha>», cuando un grupo de sensores no tiene pasada nocturna en más horas que su cadencia esperada y otro sí la tiene (umbral medido, A115). Sólo display, sin tocar potencias ni niveles. Además, que `scripts/vigilar_plataformas.py` cuente por sensor y por noche (VA-03).
- ¿Decide Nicolás? Sí: en S178 él pidió quitar el aviso de texto de cese, así que reponer un aviso por sensor es su decisión, y el umbral y la redacción son suyas.

### 302 · Sin publicación de MIROVA se afirma sobre pasadas posteriores al corte de la referencia: CONFIRMADO, gravedad 3 (auditor: 2)

- Mecanismo en el código de la base: `enrichWithMirovaConfirmation` (`frontend/index.html:1775-1815`) pone `_mirova_confirmed = false` para cualquier pasada sin fila a ±120 s, sin mirar hasta cuándo llega la referencia. La tarjeta (`:3209-3218`) y la tabla (`:5762-5770`) escriben «sin publicación de MIROVA en esta pasada». El único control de frescura de la referencia es el banner global (`:5786-5830`), que aparece recién a los 3 días. Ejecuté el código real con node (`s302_nodo.py`): una pasada nuestra 06:24 posterior a la última fila de referencia (04:48) sale `confirmado: false`; el control con fila a +60 s sale `true`, y con fila a +300 s `false` (instrumento vivo).
- El texto del tooltip dice «No significa que la detección sea falsa», pero no dice «la referencia puede no haber llegado a esta pasada».
- Ejemplo vivo, comparado con el remoto (`s302_remoto_vs_tarjeta_salida.txt`, CSV de Mirova-v1 bajado 12:30 UTC): la tarjeta de Nevados de Chillán dice «BAJO 2.04 MW VIIRS 375, 06-dic 03:24 (Chile)» con «sin publicación de MIROVA en esta pasada», pero Mirova-v1 trae VIIRS375 2,04 MW «Bajo» a las 06:24:02 UTC, procesada 09:16:16 UTC. Isluga 05:36: 0,39 MW publicado (08:50:59). Tupungatito 06:24: 0,09 MW publicado (09:16:16). Lastarria 06:24 y Chaiten 12-05 06:06 tienen 0,05 MW, que por D-9 (VIIRS 375 de 0,05 MW o menos) cuentan como «MIROVA no vio nada»: ahí el texto es correcto. Resultado: de las 5 tarjetas Tier A con ese texto, 3 estaban equivocadas.
- Causa del ejemplo: `data/mirova/Isluga.json` en el sitio tenía `generated_at` 2026-12-06T07:27:56Z, 5 h antes de mi lectura; las filas de MIROVA para esas pasadas se procesaron entre 08:50 y 09:16 UTC, o sea después de ese corte.
- Cuánto pasa en general (`s302_primera_vista_salida.txt`, ventana pasadas 11-06 a 12-05, 498 detecciones nuestras con vrp > 0 de los 11 Tier A, 380 pareadas con una fila de MIROVA a ±150 s): en 242 de 380 (64 %) la fila se procesó después de nuestra primera publicación (`first_processed_utc`), mediana 0,14 h y p90 0,75 h. Esa medida subestima el problema porque compara contra nuestra publicación, no contra la copia de la referencia que ve el navegador (ver VA-02).
- Latencia de MIROVA (`s302_latencia_referencia_salida.txt`, 4.504 filas, 11-06 a 12-06): `Fecha_Proceso_UTC` menos `Fecha_Satelite_UTC`, mediana 3,00 h en VIIRS y 1,94 h en MODIS. O sea, cualquier pasada de las últimas 3 h parte como «sin publicación» por construcción.
- Por qué gravedad 3 y no 2: es una afirmación negativa falsa sobre la única corroboración externa que el operador tiene, mostrada en una detección de 2 MW de un volcán activo, y es sistemática (depende del retraso del sync, no de un borde raro). Sigue siendo «sólo display» y no oculta la detección.
- Arreglo que propondría: que `enrichWithMirovaConfirmation` reciba el corte de la referencia (`generated_at` de `data/mirova/<volcán>.json` o la fila máxima del consolidado menos la latencia mediana de 3 h) y marque la pasada como «referencia aún no llega a esta pasada» (`_mirova_estado = "pendiente"`), con texto propio en tarjeta y tabla en vez de «sin publicación». Más: restituir la cadencia horaria del sync (VA-02).
- ¿Decide Nicolás? La redacción del rótulo sí (cambia lo que el operador lee sobre MIROVA); el cron del sync no.

### 303 · «Sin datos» de un volcán vigilado y tranquilo: CONFIRMADO, gravedad 2

- Código: el encabezado del detalle usa `level.label` directo (`index.html:3338`) y el popup del mapa `lv.label` (`:5641`); la función que corrige el rótulo, `rotuloNivel` (`:937`), sólo se aplica en la tarjeta (`:3003`), la barra y mosaico (`mosaico.html:931`). `LEVELS[0].label` es «Sin datos» (`:917`).
- Sitio vivo, Copahue (12:21 UTC): tarjeta «Sin anomalía»; detalle «Sin datos · máx 30 d»; popup del mapa «Copahue Sin datos Biobío». `allData.Copahue.records` en 30 d = 295 (284 válidas, 231 nocturnas), última pasada 2026-12-06 06:24: el 295 del auditor es el conteo de 30 d, no un denominador de otra ventana. Control del instrumento: la misma página en el mismo momento dice «Sin anomalía» en la tarjeta, así que la lectura de datos funciona.
- Alcance (VA-01): 47 de 53 volcanes del mapa tienen nivel `nd` y una pasada en las últimas 48 h (`s_navegador_salidas.txt`), 5 de los 11 Tier A.
- Rebaja: no es un error de dato; en la misma pantalla la tarjeta sí dice «Sin anomalía» y el título explica el máximo. El daño es la contradicción visible y que «Sin datos» se lea como «el sistema no mira» (el propio comentario de S192 en `:930-936` lo dice).
- Arreglo: usar `rotuloNivel(level, lastEventTime(records))` en `:3338` y `:5641` (y el popup de los preliminares), con prueba de contrato al estilo de `tests/test_tablero_f5_codex_s192.py`. ¿Decide Nicolás? No: el rótulo ya lo decidió S192; sólo falta extenderlo. Se mergea con la regla A39.

### 304 · El aviso no medido puede desaparecer toda la sesión si la red no responde: CONFIRMADO EN PARTE, gravedad 1

- Confirmado en `cobertura.js:52-59` y `:192-195`: el `fetch` no tiene `AbortController`; mientras la lectura está en curso (`t == null`) toda llamada devuelve la misma promesa (`:55`), y `repintar()` vuelve a esperar esa misma promesa. Esto contrasta con `index.html:1108-1112` y `diario.html:203-209`, que sí tienen plazo de 60 s desde R7C-105.
- Prueba en el sitio vivo (`s_navegador_salidas.txt`): con un `fetch` que nunca resuelve para `VolcanColgado`, el contenedor queda `display: none`, `fallas()` vacío (no sale «cobertura no disponible») y tras `repintar()` no hay segunda petición. Control: un 404 real sí muestra «⊗ cobertura no disponible», registra la falla y reintenta (2 peticiones).
- Las otras citas: `agua.js:183` guarda la promesa pendiente en `pendientes` para siempre (la capa de agua no carga más), `historia_34.js:98` deja el estado «cargando» sin reintento. `miniaturas.js:64` NO queda pegado para siempre (no guarda lectura en curso), sólo esa llamada espera. O sea, de las cinco citas dos son permanentes en la sesión, una (cobertura) afecta justo el aviso de pasadas no medidas y una (miniaturas) no es permanente.
- SIN DATO: con qué frecuencia un navegador deja una respuesta colgada sin rechazarla; lo simulé, no lo observé. Por eso gravedad 1.
- Arreglo: un solo `fetchConPlazo` en un módulo compartido (hoy está copiado en `index.html` y `diario.html`, A102) usado por `cobertura.js`, `miniaturas.js`, `agua.js`, `historia_34.js`; en `cargar()` tratar el aborto como «falla de red» y no guardar la promesa en curso después del plazo. ¿Decide Nicolás? No.

### 309 · Copia de `diario.html` sin `isSummitDetection` ni el tope en el camino sin cúmulo: CONFIRMADO (latente), gravedad 1

- Lectura: `diario.html:279-282` evalúa primero `distance_class` y luego, sin cúmulo, devuelve `r.vrp_mw ?? 0` sin tope de 50.000 MW y sin `vrp_mir_mw`; `index.html:1354-1380` y `mosaico.html:287-297` hacen lo contrario (sin cúmulo, aplican el tope y no miran `distance_class`). `diario.html` no define `isSummitDetection`; `index.html:1848` y `mosaico.html:464` sí.
- Medida con node sobre el código real de ambas páginas, `s309_diferencial.js` / `s309_diferencial_salida.txt` (e956bd923, `data/mirova_equivalent/`): 76.078 records de los 11 Tier A, 0 difieren en «publica» y 0 en valor (reproduce la cifra del auditor con otro camino de extracción: mismo método de extracción de funciones que `banco_paridad.py::correr_node`, pero mi propio diferencial index contra diario).
- Control positivo (el instrumento sí ve divergencias): C1 sin cúmulo con 60.000 MW: index 0, diario 60.000; C2 sin cúmulo y `far` con 2 MW: index 2, diario 0; C3 descartado con cúmulo `summit`: index no publica, diario sí; C5 sin cúmulo ni `distance_class`: index no publica, diario sí. C4 normal coincide.
- Por qué es latente: de los 76.078, 65.452 no traen cúmulo y ninguno tiene `vrp_mw > 0`, así que ninguna de las ramas divergentes se ejercita con datos reales de la vía actual. Fuera de diario: 89 de 2.843 records de los otros 34 archivos de `data/mirova_equivalent/` sí difieren, pero son datos de una semana de abril que `diario.html` no carga (sólo recorre `TIER_A`, `diario.html:162` y `:1171`), así que no cuentan.
- Es una divergencia conocida: `tests/test_tope_publicacion_s190.py:135` dice «diario no capea el fallback sin cúmulo (divergencia previa, S126 punto 2 y 3)», y el guard S147 (`tests/test_guard_predicado_tres_vistas_s147.py`) compara sólo el cuerpo de `isValidDetection` y declara que no mide que cada vista lo aplique.
- Arreglo: llevar a `diario.html` el cuerpo de `mirovaEqVrp` de `index.html` y la condición `isSummitDetection` en `eqVrpDisplay`, y que el guard S147 compare también el cuerpo de `mirovaEqVrp` (A102). ¿Decide Nicolás? No: es display y está cubierto por la regla A39.

## Hallazgos propios

Ordenados por gravedad.

### VA-02 · El sync de la referencia de MIROVA corre cada 6 a 9 h, no cada hora, y por eso la copia del sitio queda hasta 5 a 7 h atrás
- ARCHIVO:LÍNEA: `.github/workflows/sync-mirova-csv.yml` (e956bd923; su cabecera promete «cron 1h» y «refs <3h stale en máximo»); medida en `D:\vrp-trabajo\temporales\s213-audit\insumos\runs_200.json`; `s302_remoto_vs_tarjeta_salida.txt`.
- QUÉ PASA: la referencia que el navegador compara con nuestras pasadas se regenera sólo cuando corre ese workflow. En la lista de 200 corridas hay 7 del sync entre 2026-12-04 08:34 y 2026-12-06 07:26 UTC, con huecos de 9,3; 7,0; 8,1; 8,9; 6,1 y 7,5 h. A las 12:28 UTC el sitio servía `generated_at` 07:27.
- CÓMO SE VE EN EL DASHBOARD: «sin publicación de MIROVA» durante horas sobre pasadas que MIROVA ya publicó (ver 302).
- CÓMO REPRODUCIRLO: `python -c` sobre `runs_200.json` filtrando `workflowName` que contenga `sync-mirova` (ver `s302_remoto_vs_tarjeta.py` para el contraste con el remoto); en el navegador, `fetch('data/mirova/Isluga.json')` y leer `generated_at`.
- CONFIANZA: CONFIRMADO para la cadencia medida; la causa (cron programado que GitHub salta) es SOSPECHA, no la probé.
- GRAVEDAD: 3 (es la causa que agranda 302).

### VA-01 · El «Sin datos» del mapa general y del detalle alcanza a 47 de 53 volcanes con pasada medida en 48 h
- ARCHIVO:LÍNEA: `frontend/index.html:3338`, `:5641`, `:937`; `s_navegador_salidas.txt` ([303]).
- QUÉ PASA: ver 303; el rótulo corregido por S192 sólo se aplicó en tarjeta, barra y mosaico.
- CÓMO SE VE EN EL DASHBOARD: popup «Sin datos» para volcanes con pasada nocturna medida hace menos de 12 h, incluidos 5 de los 11 Tier A (Planchón-Peteroa, Copahue, Llaima, Villarrica, Puyehue-Cordón Caulle).
- CÓMO REPRODUCIRLO: abrir el sitio y en consola `for(const v of VOLCANOES){...getLevel(latestVRP(...)).key==='nd' && lastEventTime(...)<48 h}` (comando completo en `s_navegador_salidas.txt`).
- CONFIANZA: CONFIRMADO (medido en el sitio vivo, `includeFarDistance=false`, 12:2x UTC).
- GRAVEDAD: 2.

### VA-03 · SOSPECHA: la vigilancia por plataforma no puede ver la pérdida de un sensor que sólo falta de noche
- ARCHIVO:LÍNEA: `scripts/vigilar_plataformas.py` (cabecera, sección «Qué hace»: cuenta records por sensor en las últimas 72 h, sin separar noche y día). Sólo leí la cabecera, no el código que cuenta.
- QUÉ PASA: Aqua sigue entregando pasadas de tarde, así que un conteo de 72 h por sensor lo da por vivo aunque de madrugada no llegue ninguna desde el 12-04. Terra y Suomi NPP sí están cubiertos, porque están en la lista de ceses.
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: leer la función que cuenta en `vigilar_plataformas.py` y correr `python scripts/vigilar_plataformas.py --medir` sobre los datos del 12-06 (no lo corrí).
- CONFIANZA: SOSPECHA.
- GRAVEDAD: 2.

## SEGUIMIENTOS (fuera de mi eje)

- `volcanoes.yaml` tiene 55 volcanes y el sitio carga 53 en `VOLCANOES`: dos no aparecen en el tablero (no investigué cuáles ni si es intencional). Confianza baja.
- El mapa general pone «Sin datos» y marcador gris también a volcanes preliminares con detecciones en 7 d en sus contadores (por ejemplo Planchón-Peteroa con 8 pasadas «summit» en 7 d), porque `latestVRP` usa otra ventana que el conteo; no lo medí. Confianza baja.
- El tablero publicado de hoy muestra la tabla de Isluga con MODIS_AQUA sólo de día (`2026-12-05 20:45 ☀`, `2026-12-03 21:10 ☀`); sin más.

## VERIFICADO LIMPIO

- Instantánea de frontend igual a la base: `sha256sum` de `frontend/index.html`, `cobertura.js` y `diario.html` (primeros 16 caracteres dbb3241e39598391, a8e8d859df246222, c2581c5d05c4d060) idénticos a `git show e956bd923:<archivo>`. Vara: la base declarada.
- `isValidDetection` es igual en `index.html`, `diario.html` y `mosaico.html` (leí los tres cuerpos en `index.html:1834-1846` y `diario.html:453-460`; el guard S147 lo compara). Vara: el propio código de la base; no corrí el guard.
- `mosaico.html:287-297` (`mirovaEqVrp`) coincide con `index.html:1354-1380` en el camino sin cúmulo y en el tope: la divergencia de 309 es sólo de `diario.html`.
- El denominador de 309, 76.078, lo reproduje contando records de los 11 Tier A en e956bd923 (`s309_diferencial_salida.txt`, `grupos.tierA.n`).
- El 295 de 303 es el conteo de 30 d de Copahue en el sitio vivo.

## SIN DATO

- Por qué Aqua no tiene pasadas de madrugada desde el 12-04 (deriva orbital, hueco de NASA u otra causa): exige llamar a NASA o a CMR.
- Con qué frecuencia una respuesta HTTP queda colgada sin error en una red real (304).
- Si GitHub dejó de disparar el cron del sync (VA-02) o el workflow se retrasa por otra razón; `runs_200.json` muestra el síntoma, no la causa.

## FUERA DE ALCANCE

- Arreglar nada: ningún archivo fuera de `experiments\_s213_audit\va\` ni de mi temporal fue modificado. Sin commit, push ni merge.
- La fidelidad del detector contra MIROVA, el pipeline y la ficha SDA.

## Scripts y salidas en esta carpeta

`s301_sensores.py` y `s301_sensores_salida.txt` · `s301_aqua_dia.py` y `s301_aqua_dia_salida.txt` · `s301_aqua_amanecer.py` y `s301_aqua_amanecer_salida.txt` · `s302_nodo.py` y `s302_nodo_salida.txt` (con el JS generado en `D:\vrp-trabajo\temporales\s213-audit\va\s302_probe.js`) · `s302_latencia_referencia.py` y `s302_latencia_referencia_salida.txt` · `s302_primera_vista.py` y `s302_primera_vista_salida.txt` · `s302_remoto_vs_tarjeta.py` y `s302_remoto_vs_tarjeta_salida.txt` (usa `D:\vrp-trabajo\temporales\s213-audit\va\consolidado_remoto.csv`) · `s309_diferencial.js` y `s309_diferencial_salida.txt` · `s_navegador_salidas.txt` (transcrito a mano de las consolas del navegador) · `hallazgos.csv` · `caminos.md`.
