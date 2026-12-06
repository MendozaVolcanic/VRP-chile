# Auditoría S213, frente B: lo que el sistema declara de sí mismo contra lo que hace

## 1. Encabezado

- Hora del servidor de GitHub al cerrar: `Date: Sun, 06 Dec 2026 11:20:56 GMT` (`gh api -i repos/MendozaVolcanic/VRP-chile`). Los insumos de la tarea se bajaron a las 09:31:40 GMT (`D:\vrp-trabajo\temporales\s213-audit\insumos\HORA_SERVIDOR.txt`).
- Commit medido: código y documentos de main en `e956bd92364a2f460b7097304c1cad1003b9fc8d` (ficha v1.160), leídos con `git show e956bd923:<ruta>` y desde la instantánea `D:\vrp-trabajo\temporales\s213-audit\main\`. Documentos del loop en `fcca5106e906655bef75194ce1f3429c4a8586dd`. Al cerrar, `origin/main` local apunta a `47eec6776`: todo lo de este informe es de la base, nada posterior.
- Modelo y esfuerzo: Claude Opus 5.5 (`claude-opus-5-5`), esfuerzo bajo (el que fijó la sesión). Las skills que pedía la tarea (verify-claims, code-review, systematic-debugging) no las invoqué como herramienta: apliqué a mano su método (verificar cada afirmación con un comando propio, controles, instrumento con autotest). Lo dejo dicho para que nadie lea que pasaron.
- CARPETA: `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\b\` (scripts, salidas, este informe y `hallazgos.csv`). Temporal: `D:\vrp-trabajo\temporales\s213-audit\b\` (copia de los 11 JSON de producción de la base, 166 MB, para dos mediciones).
- Disco al cerrar: C: con 4,9 GB libres (bajó desde 15 GB al empezar, por otras sesiones; sigue sobre el umbral de 3 GB), D: con 16 GB.
- Qué NO miré, para que mi silencio no se lea como «todo bien»:
  - Afirmaciones en prosa sin forma de patrón (sin ruta, sin cita archivo:línea, sin flag con valor, sin número que una regex pueda leer). El inventario automático no las ve; sólo las que leí a mano (sección 3).
  - `docs/CLAUDE_HISTORIA.md`, las actas de Codex enteras, `docs/INDEX.md`, los bloques de arranque y `tasks/LOOP_OBJETIVOS.md`: sólo los leí donde un pendiente heredado lo pedía.
  - La comparación contra MIROVA (banco de paridad, `etiquetar`, `correr_node`): este frente no mide paridad, así que no usé esa vara.
  - Los workflows distintos de `nrt.yml` sólo en la regla de concurrencia; el tablero sólo en las cuatro afirmaciones de CLAUDE.md que lo nombran.
  - Las citas a `documentacion/sp426_5.txt` y otros textos locales: existen en el disco de Nicolás (carpeta fuera de git por `.gitignore`), pero no cotejé qué dicen esas líneas.
  - `scripts/remapear_citas.py` no lo pude correr como instrumento (ver SIN DATO).

## 2. En una pantalla

1. La regla científica «MIR sólo nocturno» de CLAUDE.md y el encabezado de D27 («el día no existe») son falsos para producción: MODIS procesa de día desde el 2026-11-21 y hay 776 pasadas MODIS diurnas publicadas en los 11 volcanes, con alertas.
2. La ficha SDA (v1.71) declara que el día MODIS «no reprocesa la historia» y sólo rellena 7 días hacia atrás; el barrido semanal de huecos del 2026-11-30 publicó 350 pasadas diurnas del 31-oct al 21-nov, con 11 alertas. La auditoría semanal quedó coherente (frontera en el 31-oct), pero la historia publicada cambió sin declararlo.
3. D23 sigue diciendo que el Test 1 de MIROVA «no es un camino de detección en producción»; con la vía lo es (alerta directa, `pipeline/mirova_v750_codigo.py:519`).
4. Lo demás es deuda documental: CLAUDE.md con max-parallel 8 (es 11), una prueba citada con nombre inexistente y una regla de concurrencia que el propio `nrt.yml` incumple; 24 citas archivo:línea corridas; CLAUDE.md de loop/activo con 45 volcanes (main tiene 55); dos decisiones de actas aprobadas sin ejecutar.
5. Instrumento: 1.427 afirmaciones verificables en la base (1.221 CUMPLE, 83 NO CUMPLE, 106 SIN EVIDENCIA, 17 históricas), con autotest y control positivo que ve desajustes en 2 de 3 commits de control.

## 3. Cómo medí (las dos preguntas del instrumento)

**Instrumento central** (`02_inventario.py`, salida `base_inventario.csv`, `02_base_salida.txt`). Extrae de CLAUDE.md, `docs/MIROVA_DIVERGENCES.md`, `docs/FICHA_SDA_VRP_CHILE.md`, `docs/MISSION.md` y de los comentarios y docstrings de `pipeline/*.py` cuatro tipos de afirmación con forma comprobable: rutas del repo, citas `archivo:línea`, pruebas `tests/x.py::nombre` y flags con valor (`clave: valor`, `CLAVE = valor`). Las decide contra el árbol del commit (no contra el disco). Además, 21 comprobaciones explícitas de CLAUDE.md (E01 a E21) leen el valor declarado del propio texto con una regex y calculan el efectivo del árbol: nadie transcribe números.
- Pregunta 1 (¿vería lo roto?): sí para esos cuatro tipos; no para la prosa (límite declarado arriba).
- Pregunta 2 (¿un instrumento muerto se vería distinto?): `--autotest` inyecta un documento con siete afirmaciones falsas conocidas y exige NO CUMPLE en las siete (`02_autotest_salida.txt`: `AUTOTEST OK`).
- Control positivo (`03_comparar_controles.py`, salida `03_comparar_controles_salida.txt`):
  - `33927d5d8`, el control que pidió la tarea: 15 NO CUMPLE que la base ya no tiene (E03 «34 (32 activos)» contra 34 activos, E17 sin `BIT_SATURACION_VIIRS`, E20 Cordón Caulle en `sens`, dos rutas de CLAUDE.md que no existían). Ojo: **`33927d5d8` no es main**: es un commit de `loop/activo` (`git merge-base --is-ancestor 33927d5d8 e956bd923` falla; la base común con main es `d81d01503`, S175). Su árbol mezcla un CLAUDE.md copiado de main el 2026-12-02 con código de S175, así que el control «funciona» por una razón distinta a la que la tarea suponía.
  - `a66b53942` (main real al cierre del 2026-12-04, merge de #1190): 0 desajustes que no estén en la base. Lo único que cambió entre ese commit y la base en mi eje (34 a 44 volcanes) cambió a la vez en el documento y en `volcanoes.yaml`, así que no había desajuste que ver. Este control no prueba sensibilidad.
  - documentos de `loop/activo` (`fcca5106e`) contra código de la base: ve E01, E02 y E03 (45 volcanes y `{25: 11, 5: 34}` contra 55 y `{25: 11, 5: 44}`). Es un desajuste real de hoy (hallazgo 407).
  - Asimetría declarada: sólo en la base las claves FLAG se resuelven también con los valores efectivos de `pipeline.profile` (`01_perfil_efectivo.py`, que importa el módulo con `VRP_PROFILE` por perfil); por eso tres NO CUMPLE de FLAG aparecen «sólo en la base».
- Defectos del instrumento encontrados y corregidos durante la sesión (quedan anotados en el código): `lstrip("./")` se comía el punto de `.github` (falso NO CUMPLE de un workflow que existe); la cadena `vrpTablero` es una función flecha y la primera regex sólo veía `function`; «Cordon» capturaba también `PuntiagudoCordonCenizos`. Las cifras del informe son de la corrida posterior a las tres correcciones.

**Mediciones sobre datos publicados** (denominador y ventana en cada una):
- `05_historia_via_y_dia.py`: los 11 JSON de producción de la base, records con `datetime_utc >= 2025-02-15` (76.078 records: MODIS 15.964, VIIRS 375 29.388, VIIRS 750 30.726).
- `06_modis_dia_por_fecha.py`, `07_modis_dia_tempranos.py`, `10_numeros_auxiliares.py`: records MODIS de los 11 en la base, todo el archivo.
- `08_frontera_dia_modis.py`: importa `scripts/auto_audit_weekly.py` de la instantánea y llama a su `inicio_dia_modis` sobre la copia de los 11 JSON. Control positivo: con la frontera fijada a mano al 2026-11-22, la pasada de Chillán del 2026-10-14 13:05 sale descartada por diurna (`True`).
- `04_casos_r8fu103.py`: los dos records que el acta 11 declara publicados.

## 4. Hallazgos (lo peor primero)

### 401
- TÍTULO: CLAUDE.md declara «MIR sólo nocturno» como regla científica no negociable; producción procesa MODIS de día desde el 2026-11-21
- ARCHIVO:LÍNEA: `CLAUDE.md:76` (e956bd923, «MIR sólo nocturno»); `pipeline/profiles/mirova_equivalent.yaml:539` (`enable_daytime_modis: true`, entra con `f73ba3dba`, 2026-11-21 21:54 -0300)
- QUÉ PASA: de día el Sol calienta el terreno y se refleja en nubes y lagos, por eso MIROVA y este proyecto miraban sólo de noche en el infrarrojo medio. Desde la v1.71 la vía procesa MODIS también de día con la rama diurna del código de MIROVA (umbrales más altos), y lo publica. La regla de CLAUDE.md, que toda sesión nueva lee como vinculante, dice lo contrario y no tiene marca.
- CÓMO SE VE EN EL DASHBOARD: invisible para el operador hoy. El riesgo es de proceso: una sesión que obedezca la regla puede apagar el día o descartar alertas diurnas como «violación», y con eso perder las alertas protegidas diurnas que la v1.71 recuperó (7 de 7 según la ficha).
- CÓMO REPRODUCIRLO: `python "C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\b\05_historia_via_y_dia.py"` (MODIS `dayflag=1: 776`; VIIRS 0) y `01_perfil_efectivo.json` (`mirova_equivalent.ENABLE_DAYTIME_MODIS = true`). Ejemplo: Nevados de Chillán MODIS 2026-11-28 21:10 UTC, de día, 16,45 MW publicado.
- CONFIANZA: CONFIRMADO
- GRAVEDAD 1-5: 3

### 402
- TÍTULO: la ficha dice que el día MODIS no reprocesa la historia; el barrido semanal publicó tres semanas de pasadas diurnas hacia atrás
- ARCHIVO:LÍNEA: `docs/FICHA_SDA_VRP_CHILE.md:139` (fila v1.71: «La historia no se reprocesa de día: el NRT procesa hacia adelante y rellena sólo sus 7 días hacia atrás»); efectivo en `data/mirova_equivalent/*.json` de e956bd923
- QUÉ PASA: al encender el día, la ficha promete que sólo se agregan los 7 días que el NRT siempre rellena. Pero el barrido semanal de huecos (v1.92, ficha l. 7: «un barrido semanal procesa las pasadas sin record de los días 9 a 30») trata cada pasada diurna vieja como un hueco: el 2026-11-30 escribió 350 pasadas MODIS diurnas del 31-oct al 21-nov, 11 de ellas con alerta (por ejemplo Chillán 2026-11-08 21:40, 28,9 MW, y 2026-11-10 21:15, 34,9 MW). La ventana coincide exactamente con 30 días antes del barrido. La historia publicada cambió el 30-nov sin entrada en la ficha.
- CÓMO SE VE EN EL DASHBOARD: el 30-nov aparecieron en los gráficos de MODIS, con fecha de principios de noviembre, alertas diurnas que el operador no había visto antes en esas fechas. La auditoría semanal quedó coherente: su frontera del día (primer record MODIS diurno) es el 2026-10-31 12:35 UTC, y las pasadas diurnas existen desde ese día en los 11, así que no inventa pérdidas.
- CÓMO REPRODUCIRLO: `python ...\b\06_modis_dia_por_fecha.py` (por fecha de primer proceso: 2026-11-22: 153, 2026-11-30: 378), `python ...\b\10_numeros_auxiliares.py` (515 diurnas anteriores al 22-nov, 11 con alerta, 350 escritas el 30-nov), `python ...\b\08_frontera_dia_modis.py` (frontera 2026-10-31 12:35).
- CONFIANZA: CONFIRMADO lo publicado y la ventana; el mecanismo (barrido de huecos) es SOSPECHA fuerte por coincidencia de fechas, no lo leí en el log de esa corrida.
- GRAVEDAD 1-5: 2

### 403
- TÍTULO: D23 dice que el Test 1 de MIROVA no detecta en producción; con la vía es una alerta directa
- ARCHIVO:LÍNEA: `docs/MIROVA_DIVERGENCES.md:2970` (encabezado de D23) contra `pipeline/mirova_v750_codigo.py:519` («el Test 1 (NTI > -0,7 de noche) es una alerta directa»)
- QUÉ PASA: en un lago o colada de lava de varios píxeles, los del interior no destacan contra sus vecinos igual de calientes; el paper y el código de MIROVA los capturan por el índice absoluto (Test 1). D23 registraba que nuestro K no lo hacía. La vía, que es producción en los tres sensores desde noviembre, sí lo hace, pero el encabezado sigue en presente («no es un camino de detección en producción») y la sección no tiene marca de la vía. CLAUDE.md lista qué D describen la guardia K (D11, D12, D21, D22, D25, D26, D32) y D23 no está en esa lista, así que se lee como estado de producción.
- CÓMO SE VE EN EL DASHBOARD: invisible. Un lector concluiría que la magnitud de una erupción efusiva está subestimada en producción, cuando eso es de la guardia.
- CÓMO REPRODUCIRLO: `python ...\b\02_inventario.py --doc-ref e956bd923 --code-ref e956bd923 --out base` y abrir `base_estado_D.json` (D23: «prod», «SIN MARCA VIA»); leer `mirova_v750_codigo.py:519` y `:562`.
- CONFIANZA: CONFIRMADO
- GRAVEDAD 1-5: 2

### 404
- TÍTULO: D27 dice «el día no existe … nunca se ejecuta» y cita `ENABLE_DAYTIME_MODIS = False`; en producción es `True`
- ARCHIVO:LÍNEA: `docs/MIROVA_DIVERGENCES.md:3102` (encabezado, «DELIBERADA (MISSION: sólo noche)») y `:3176` (`ENABLE_DAYTIME_MODIS = False`)
- QUÉ PASA: la sección tiene marcas S151 y S158 sobre VIIRS diurno, pero ninguna sobre la v1.71 (MODIS de día encendido). Lo declarado contradice el valor efectivo del perfil. `docs/MISSION.md:209-214` sí lo maneja bien («desde el encendido de un sensor sus protegidas diurnas cuentan aquí»).
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `base_inventario.csv`, fila FLAG de `docs/MIROVA_DIVERGENCES.md` línea 3176 (NO CUMPLE, efectivo `True`); `awk 'NR>=3102 && NR<=3179' docs/MIROVA_DIVERGENCES.md | grep -n "v1.71\|S19\|S20"` en la instantánea (sin resultados de día MODIS).
- CONFIANZA: CONFIRMADO
- GRAVEDAD 1-5: 2

### 405
- TÍTULO: la regla de concurrencia de CLAUDE.md cita una prueba que no existe y su «no ambos» lo incumple el propio `nrt.yml`
- ARCHIVO:LÍNEA: `CLAUDE.md:281-283` (e956bd923); `tests/test_guard_declarado_vs_efectivo_s131.py:93` (la prueba real se llama `test_g4_pusher_a_main_tiene_push_main_o_retry`); `.github/workflows/nrt.yml:63` (`group: push-main`) y `:426` (`for attempt in 1 2 3 4 5 6 7 8`)
- QUÉ PASA: CLAUDE.md dice que quien empuja a main lleva el grupo `push-main` o su propio reintento, «no ambos», y da como contrato `test_g4_pusher_push_main_o_retry`. Ese nombre no existe (correrlo con pytest daría «not found»). La prueba real sólo exige uno de los dos y no mide el «no ambos». La historia (`docs/CLAUDE_HISTORIA.md:1945-1946`) explica por qué importa: GitHub guarda un solo run pendiente por grupo, y «las dos cosas juntas sólo agregan el riesgo de perder corridas». Hoy `nrt.yml`, `backfill-geometry.yml`, `backfill-tier-a.yml` y `reproc-s120-eq16-villarrica.yml` tienen las dos.
- CÓMO SE VE EN EL DASHBOARD: invisible salvo que una corrida del NRT quede desplazada en la cola (no lo medí: ver SEGUIMIENTOS).
- CÓMO REPRODUCIRLO: `base_inventario.csv`, filas TEST de CLAUDE.md línea 283 y EXP E12.
- CONFIANZA: CONFIRMADO lo declarado contra lo efectivo; el efecto en corridas perdidas es SOSPECHA.
- GRAVEDAD 1-5: 1

### 406
- TÍTULO: CLAUDE.md dice max-parallel=8 en el NRT; es 11 desde S211
- ARCHIVO:LÍNEA: `CLAUDE.md:279` contra `.github/workflows/nrt.yml:83` (`max-parallel: 11`); el comentario de `nrt.yml:77-79` también dice «8 at a time … 2 batches», y el de `:53` dice timeout de 60 min (es 80, `:69`)
- QUÉ PASA: dato operacional desactualizado; los 11 volcanes corren a la vez para que Pages publique antes.
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `base_inventario.csv`, fila EXP E07.
- CONFIANZA: CONFIRMADO
- GRAVEDAD 1-5: 1

### 407
- TÍTULO: el CLAUDE.md de loop/activo (el que lee toda sesión abierta en el checkout compartido) dice 45 volcanes; main tiene 55
- ARCHIVO:LÍNEA: `fcca5106e:CLAUDE.md` (secciones «Reglas geométricas» y «Arquitectura») contra `e956bd923:volcanoes.yaml`
- QUÉ PASA: #1195 sumó diez volcanes a main y actualizó su CLAUDE.md; la rama del loop conserva la copia del 2026-12-02. El contexto con que arrancan las sesiones en `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile` dice `{25: 11, 5: 34}` y «los otros 34 (32 activos)».
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `python ...\b\02_inventario.py --doc-ref fcca5106e --code-ref e956bd923 --out ctl_loopdoc_basecode` (E01, E02, E03 NO CUMPLE); `git diff fcca5106e e956bd923 -- CLAUDE.md`.
- CONFIANZA: CONFIRMADO
- GRAVEDAD 1-5: 1

### 408
- TÍTULO: 24 citas archivo:línea de código apuntan a una línea que ya no tiene lo que la frase nombra
- ARCHIVO:LÍNEA: 18 en `docs/MIROVA_DIVERGENCES.md` (por ejemplo l. 2976, D23: `process_modis.py:662-668` es hoy `return _rec`; `combine_hot_paths` está en l. 1015), 2 en `docs/MISSION.md` (l. 462, `process_viirs.py:1695`, el flag está en l. 1830; l. 464, `store.py:497`, `_apply_vrp_floor` está en l. 588) y 4 en comentarios de `pipeline/` (`path_d_cap.py:18`, `process_viirs.py:855`, `process_viirs_mod.py:472` y `:1562`)
- QUÉ PASA: el código creció y las citas quedaron atrás. `scripts/remapear_citas.py` (regla A101) sólo remapea CLAUDE.md, `MIROVA_DIVERGENCES.md` y un guard, y sólo cuando alguien lo corre; MISSION y los comentarios de `pipeline/` no están en su lista. La comparación de símbolo es heurística (busca el símbolo en backticks de la misma frase ±3 líneas): la lista completa está en `09_resumen_citas_salida.txt`, y revisé a ojo cuatro de ellas.
- CÓMO SE VE EN EL DASHBOARD: invisible. Cuesta tiempo y puede llevar a conclusiones falsas sobre qué hace una línea.
- CÓMO REPRODUCIRLO: `python ...\b\09_resumen_citas.py`
- CONFIANZA: CONFIRMADO que la línea no contiene el símbolo; que cada una sea deriva y no un símbolo mal elegido por el instrumento, SOSPECHA en las que no revisé a ojo.
- GRAVEDAD 1-5: 1

### 409
- TÍTULO: la ficha SDA deja sin completar campos que el CPLT pide y que el proyecto ya puede llenar
- ARCHIVO:LÍNEA: `docs/FICHA_SDA_VRP_CHILE.md:16` («Más información: `<enlace institucional>`»), `:12` (canal de consulta), `:21` (acto que lo estableció); la guía `C:\Users\nmend\OneDrive\Escritorio\claude\GUIA_MAESTRA_TRANSPARENCIA_ALGORITMICA.md` §2.1, l. 51-52, dice, en TEXTO: «La URL pública es además el "enlace con más información del SDA" que pide el subítem 6.5 del CPLT»
- QUÉ PASA: el tablero público existe, pero la ficha no lo pone como enlace. Tampoco trae el campo «¿Datos personales? / ¿Sensibles?» de la plantilla (§4 de la guía); lo dice sólo de forma indirecta («Política de privacidad: No aplica (sin datos personales)»). Canal de consulta y acto administrativo son de SERNAGEOMIN y están marcados para validar.
- CÓMO SE VE EN EL DASHBOARD: invisible; lo vería quien lea la ficha publicada.
- CÓMO REPRODUCIRLO: `sed -n 11,22p` de la ficha en la instantánea.
- CONFIANZA: CONFIRMADO
- GRAVEDAD 1-5: 1

### 410
- TÍTULO: la cabecera de versión de la ficha ocupa 30.492 caracteres en una sola línea, con 136 «Versión anterior»
- ARCHIVO:LÍNEA: `docs/FICHA_SDA_VRP_CHILE.md:7`; además `:42` («Actualización: revisar … las ecuaciones de régimen», que la vía no usa, según la propia ficha en `:27`)
- QUÉ PASA: la regla de S185 (cada merge corre la cabecera) acumula todas las versiones en el encabezado en vez de dejarlas en el historial; la frase «ver el historial; ver el historial» aparece repetida tres veces. Un lector público no encuentra qué versión rige ni qué cambió.
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `python ...\b\10_numeros_auxiliares.py` (parte b).
- CONFIANZA: CONFIRMADO
- GRAVEDAD 1-5: 1

### 411
- TÍTULO: módulos que deciden qué se publica no tienen la cabecera FICHA que exige la guía, y la de la vía omite VIIRS 375 y fecha mal el encendido
- ARCHIVO:LÍNEA: sin cabecera: `pipeline/geo_utils.py` (`get_detection_anchor`, que fija desde dónde se mide la distancia y con eso «cumbre» o «lejana»; lo importa `scripts/run_pipeline.py:84`), `pipeline/banderas_viirs_l1b.py` (decide qué DN son dato; `process_viirs_mod.py:51`), `pipeline/scan_geometry.py` (distancias `haversine_km`), `pipeline/profile.py` (todos los umbrales y flags). En la vía: `pipeline/mirova_v750_codigo.py:3-8` dice «para VIIRS 750 m … y para MODIS» y «VIIRS 375 y 750 desde S186»
- QUÉ PASA: la guía (§3, Nivel 1) pide la cabecera en todo archivo que clasifique o decida. La cabecera de la vía no nombra VIIRS 375, que también corre por ese archivo (`FAMILIAS["VIIRS375"]`, l. 178), y los flags de VIIRS se encendieron con los commits de S177 (`f3350b759` y `60411e3ce`, 2026-11-09) y rigen desde los merges del 2026-11-11 (ficha v1.23 y v1.24), no desde S186.
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `head -40 <archivo> | grep -c "FICHA SDA"` en la instantánea; `git log -S"enable_v750_codigo_mirova: true" -- pipeline/profiles/mirova_equivalent.yaml`.
- CONFIANZA: CONFIRMADO
- GRAVEDAD 1-5: 1

### 412
- TÍTULO: el acta de la ronda 8 decidió corregir `tasks/lessons.md` (R8FU-118) «en el mismo PR»; no se hizo
- ARCHIVO:LÍNEA: `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA8_2026-12-02.md:106` (decisión 5) contra `tasks/lessons.md:426-428`, sin cambios desde `0108852aa` (2026-04-14) en main y en loop/activo
- QUÉ PASA: la lección de S12 sigue diciendo que la diferencia NRT contra Standard es «despreciable» (<1 %), cuando las rondas 8 a 11 mostraron que el Standard puede dar vuelta una alerta (R8FU-103, dos casos publicados).
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `git log -1 --format=%h%x20%cs e956bd923 -- tasks/lessons.md`
- CONFIANZA: CONFIRMADO
- GRAVEDAD 1-5: 1

### 413
- TÍTULO: rutas citadas que no existen en main
- ARCHIVO:LÍNEA: `docs/MIROVA_DIVERGENCES.md:1603` (`docs/D9_PATH_D_CIRRUS_FP.md`, no existe en ninguna rama), `:845` (`experiments/65_audit`, no existe en ninguna rama); `pipeline/profile.py:152`, `pipeline/path_d_intra_radio.py:12` y `:20` (`docs/F_S81_A_FASE1_DIAGNOSIS.md`, sólo en otra rama, último commit `bfaf1baea`); `docs/MIROVA_DIVERGENCES.md:3707` y `:3447` (sólo en loop/activo); `CLAUDE.md:49` (`documentacion/BIBLIOGRAPHY_SYNTHESIS.md`, «source of truth», fuera de git por `.gitignore:2`, existe sólo en el disco de este computador)
- QUÉ PASA: punteros que no llevan a nada desde main. La síntesis bibliográfica es texto propio (no un PDF con licencia) y no tiene historial.
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `git log --all --format=%h -1 -- <ruta>`; `git check-ignore -v documentacion/BIBLIOGRAPHY_SYNTHESIS.md`
- CONFIANZA: CONFIRMADO
- GRAVEDAD 1-5: 1

### 414
- TÍTULO: encabezados que dicen «pendiente» o «ABIERTA» sobre cosas ya cerradas
- ARCHIVO:LÍNEA: `docs/MIROVA_DIVERGENCES.md:1898` («Nota de decisión pendiente: gates intra-radio») con el cuerpo «RESUELTO S118 … cerrado» (`:1921-1934`) y los dos flags en `false` (`mirova_equivalent.yaml:273` y `:301`); `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA9_2026-12-02.md:60` (R9FW-113 «ABIERTA») con la corrección ya hecha en `ACTA_CIERRE_AUDITORIA_CODEX_RONDA7_2026-12-01.md:78` (nota del 2026-12-03)
- QUÉ PASA: quien lee sólo encabezados o tablas de estado ve trabajo pendiente que no existe (es la fuga «cerrar con prosa» del protocolo).
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: leer las líneas citadas en la instantánea.
- CONFIANZA: CONFIRMADO
- GRAVEDAD 1-5: 1

### 415
- TÍTULO: cinco pasadas MODIS crepusculares de junio y julio se procesaron con los umbrales diurnos del código antes de encender el día
- ARCHIVO:LÍNEA: records de `data/mirova_equivalent/{Chaiten,PuyehueCordonCaulle,Villarrica,Llaima}.json` en e956bd923 con `diag_codigo_mirova.dayflag = 1` y cenit solar entre 89,0 y 89,96 grados
- QUÉ PASA: con el Sol justo en el horizonte, el filtro nocturno del pipeline las dejó pasar como noche, pero el `.m` las clasifica como día (`dayflag` 1) y les aplica K1 -0,5 y s = 15. Las cinco dieron 0 MW. La frontera de la auditoría no se movió por ellas (usa elevación solar > 0 y estas quedan bajo cero).
- CÓMO SE VE EN EL DASHBOARD: invisible (0 MW).
- CÓMO REPRODUCIRLO: `python ...\b\07_modis_dia_tempranos.py`
- CONFIANZA: CONFIRMADO el hecho; que los dos criterios de día distintos puedan esconder una alerta crepuscular, SOSPECHA.
- GRAVEDAD 1-5: 1

## 5. Pendientes heredados (puerta de entrada)

Filas con frente B y las SIN_FRENTE, con mi veredicto de hoy:

| fila | veredicto | evidencia |
|---|---|---|
| R3F3-104 y C2-V201 (23 escenas viejas sin marca «no medido») | VIGENTE como límite, YA DECLARADO | ficha l. 36 (límite (i)) y D36 (`MIROVA_DIVERGENCES.md` l. 3785, entrada «Historia sin reprocesar»); las fuentes externas existen (`D:\codex-vrp\_salida\ronda3\f3_r3_verificacion\VEREDICTO.md`, `...\cierre2_verificacion\VEREDICTO.md`). El 23 no lo recontaré: SIN DATO |
| R11 decisión 3 (dos casos de R8FU-103) | VIGENTE, declarado y efectivo coinciden | `04_casos_r8fu103_salida.txt`: Láscar 2026-11-08 08:00 MODIS_AQUA standard 0,246 MW cumbre; Chillán 2026-11-28 21:10 MODIS_AQUA standard 16,45 MW cumbre; los dos sin `standard_alternativo` |
| R8FU-105 (el JSON no guarda la versión sustituida) | EN PARTE | desde #1185 se guarda `standard_alternativo` cuando el Standard daría vuelta la alerta (`pipeline/store.py:744-769`); en el reemplazo normal NRT por Standard la versión NRT sigue sin guardarse (`store.py:770-775`) |
| R8FU-118 | VIGENTE | hallazgo 412 |
| R8 decisión 5 (106, 111, 118) | EN PARTE | 118 sin hacer (412); 106 sigue como deuda de la guardia (no medido); 111 es de pruebas, fuera de mi eje |
| R9FW-113 | YA CORREGIDO en el acta 7, pero la tabla del acta 9 sigue diciendo ABIERTA | hallazgo 414 |
| D36 (ABIERTA, documental) | VIGENTE, y lo que declara coincide con el código en lo que revisé | filas 1, 2, 3 y 6 contra `mirova_v750_codigo.py:120`, `:169-181`, `:562`, `:1137-1140`; «suma negativa a 0 en `vrp_mw`» contra `pipeline/store.py:491` (`max(vrp_eruption, vrp_vent)`) |
| S105 nota pendiente (gates intra-radio) | YA CORREGIDO (el encabezado no) | hallazgo 414 |
| R10FX-108 (frescura por volcán y sensor) | YA CORREGIDO (por existencia) | `tests/test_r10fx108_referencia_por_volcan_s211.py` y tres scripts que lo nombran; no corrí la prueba |
| S179-2.5 (mecanismo de reversión) | no es de B: es una decisión de Nicolás; CLAUDE.md declara la reversión SUSPENDIDA desde S192, coherente | |
| R10FX-110, R10FX-111, R11FY-108, R8FU-111, R8C-V201, R8C-V203, R5C-106, R5 g1 | no son de B: pruebas, tandas o el insumo diario | |
| R4FD-110, R4C-V201 | no son de B: artefactos de GitHub y copia de Codex | |
| S213-d.3 (R11FY-102), S213-d.8 (#1161) | no son de B: se arreglan o se miden en paralelo | |

## 6. SEGUIMIENTOS (vistos fuera de mi eje)

- Concurrencia: medir si alguna corrida del NRT quedó desplazada por el grupo `push-main` (GitHub cancela el pendiente anterior). Los insumos `runs_200.json` traen `name` vacío y no lo pude separar por workflow. Confianza: SOSPECHA.
- Los records de la vía guardan `triggered_test1: False` fijo (`pipeline/mirova_v750_codigo.py:922`) aunque el Test 1 del `.m` dispare como alerta directa. El tablero lee ese campo (`frontend/index.html:1844`) con otro significado (Test 1 integrado de K). Hoy no cambia nada porque la vía siempre tiene `vrp_mw` cuando alerta, pero el nombre engaña. Confianza: CONFIRMADO el valor fijo; efecto, SOSPECHA.
- El tablero lee `vrp_mir_mw` como respaldo (`frontend/index.html:1358`, `:1875-1895`, `:3741`, `:4226`) y en el mapa de resumen (`:5535`); CLAUDE.md dice «nunca `vrp_mir_mw`». Los records de la vía no traen ese campo y el mapa dibuja con `vrpTablero` primero (`:5542`), así que no vi efecto. EN PARTE.
- D9 ocupa 1.088 líneas del catálogo (`base_estado_D.json`); D28 y D29 hablan del perfil operacional sin marca de la vía y no verifiqué si la vía trata el bow tie (D28).

## 7. VERIFICADO LIMPIO (con su comando y su vara)

Vara: el árbol de e956bd923 y los valores efectivos de `pipeline.profile` (no otro documento).
- Los tres flags de la vía en producción encendidos y apagados en la guardia: `01_perfil_efectivo.py` (control `produccion=True`, `guardia_k_modis=False` en los tres).
- Historia de los 11 con la vía desde el 2025-02-15: 76.078 de 76.078 records con `via_codigo_mirova` (`05_historia_via_y_dia.py`).
- VIIRS sólo de noche: 0 records VIIRS 375 o 750 con `dayflag` 1 (mismo script).
- Coeficientes de Wooster 18,9 / 19,7 / 18,0 en K y en la vía (E05); K1 -0,7 y piso 0,02 de la vía (E06); 55 volcanes, `{25: 11, 5: 44}`, 44 otros y 42 activos (E01 a E03); tabla de `inner_radius_km` de 11 volcanes (E04); matriz del NRT igual a los 11 `mirova_monitored` (E11); cron cada 2 h, `fail-fast: false`, pasos de 50 min (E08 a E10); `mirovaEqVrp` en index, diario y mosaico y no en comparación (E13); cadena `vrpTablero → mirovaEqVrpDisplay → mirovaEqVrp` (E15); nombres A14 en el CSV (E16); saturación A37 (E17); detector anterior en `experimental` (N·σ 5/10/15, C1 0,003/0,010/0,02, banda 21; E18 leído a mano en `01_perfil_efectivo.json`); `sombra-34.yml` y `data/sombra_34/` (E19); `roi_v750` de Cordón Caulle `crater` y de Tupungatito `sens` (E20). Todo en `base_inventario.csv`, filas EXP.
- Suma negativa a 0 en `vrp_mw` (A10): `pipeline/store.py:491`; en la vía `vrp_mirova` no recorta (`mirova_v750_codigo.py:736`), como declara D36.
- Pisos VRP retirados y máscara de nube apagada en producción: `CLOUD_MASK_BT_K = 0.0`, `MODIS_VENT_VRP_FLOOR_MW = 0.0` (`01_perfil_efectivo.json`).
- 1.221 de 1.427 afirmaciones automáticas CUMPLE (`02_base_salida.txt`), entre ellas 1.153 rutas que existen.

## 8. SIN DATO

- `scripts/remapear_citas.py` como instrumento: necesita un árbol de trabajo con git en la versión nueva; la instantánea no tiene `.git` y el checkout compartido está en loop/activo (código de S175). Correrlo pedía un worktree nuevo, que la tarea prohíbe. En su lugar, mi propia comparación de símbolos (hallazgo 408).
- El 23 de R3F3-104: recontarlo exige reproducir el criterio «cráter no evaluado» sobre records viejos que no lo guardan.
- Si el NRT perdió corridas por el grupo de concurrencia (ver SEGUIMIENTOS).
- Las 106 afirmaciones SIN EVIDENCIA del inventario: casi todas son citas a líneas que existen pero cuya frase no nombra un símbolo para cotejar, y rutas a datos o salidas fuera del árbol.

## 9. FUERA DE ALCANCE

Paridad con MIROVA, el predicado del tablero ejecutado con node, la vigilancia diaria, los workflows de la sombra, Codex y sus pruebas, R11FY-102 en `store.py` (posterior a la base).

## 10. FORMAS DE MEJORAR (cada una atada a un hallazgo)

- 401, 403, 404: extender la lista de CLAUDE.md «lo que un documento diga de la producción con K describe la guardia» con D23 y D27, o mejor marcar cada D con una línea «Estado en la vía: …»; y reescribir «MIR sólo nocturno» como «VIIRS sólo nocturno; MODIS de día desde la v1.71, aparte de la serie nocturna».
- 402: agregar una fila a la ficha que diga que el barrido de huecos del 2026-11-30 publicó el día MODIS del 31-oct al 21-nov, y decidir si el barrido debe saltar las pasadas diurnas anteriores a la frontera o si así está bien (es más completo).
- 405: arreglar el nombre de la prueba en CLAUDE.md y decidir si «no ambos» sigue siendo regla; si sí, que la prueba G4 lo mida.
- 408: agregar `docs/MISSION.md` y los comentarios de `pipeline/` a `DOCS_POR_DEFECTO` de `scripts/remapear_citas.py`, o una prueba que falle cuando una cita `archivo:línea` de un documento vivo no contiene el símbolo que su frase nombra (como hace `02_inventario.py`).
- 410: dejar en la cabecera de la ficha sólo la versión vigente y la anterior; el resto ya está en el historial.
- Instrumento: `02_inventario.py` puede correr en CI sobre cada PR que toque `docs/` o `CLAUDE.md`, mirando sólo los NO CUMPLE nuevos.

## 11. COSAS QUE FALTAN

- Una sola fuente del estado de cada D con respecto a la vía y a la guardia (lo sufre cualquier sesión nueva y cualquier auditor externo: hoy hay que leer marcas apiladas en 3.800 líneas).
- Una prueba que compare el CLAUDE.md de loop/activo con el de main (lo sufre el loop: arranca con reglas viejas).
- Enlace público, canal de consulta y acto administrativo en la ficha (lo sufre SERNAGEOMIN al publicarla; dos de los tres sólo los puede llenar la institución).
- Historial git de `documentacion/BIBLIOGRAPHY_SYNTHESIS.md` (lo sufre otro computador o una sesión en la nube).

## 12. PRUEBAS DE CAMPO

- Abrir en el tablero Nevados de Chillán MODIS, 1 al 21 de noviembre, y ver que las alertas diurnas aparecen como pasadas de día y aparte de la serie nocturna. Decide si el relleno del hallazgo 402 confunde al operador. Desbloquea la decisión sobre el barrido.
- Revisar en el log del barrido de huecos del 2026-11-30 (Actions) que fue esa corrida la que escribió las 350 pasadas. Decide si el mecanismo del 402 es el barrido. Desbloquea su arreglo o su declaración.
- Buscar en las corridas del NRT de la última semana si alguna quedó «cancelled» por el grupo `push-main`. Decide si el «no ambos» importa en la práctica.
