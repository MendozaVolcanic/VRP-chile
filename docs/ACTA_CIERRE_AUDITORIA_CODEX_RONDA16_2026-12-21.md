# Acta de la auditoría externa con Codex, ronda 16

**Aprobada por Nicolás el 2026-12-25 con sus recomendaciones**; en la fila 2 se aprobó que haya un criterio, y falta fijar el umbral
[antes: «Propuesta el 2026-12-21; el acta completa no tiene decisión tomada»]. Escrita por S231 a partir del pase ciego y la
confrontación de Codex del frente AD y de los veredictos de cuatro verificadores Claude de contexto limpio, y subida al repo
por S237 el 2026-12-24. Como las rondas 10 a 15, la ronda 16 tuvo un solo frente y no hizo cierre informado aparte: esta acta
lo reemplaza. Nicolás decide cada fila de la tabla «Acta»; hasta su sí, los hallazgos abiertos figuran como VIGENTES en
`docs/ESTADO_HALLAZGOS_CODEX.md`. [2026-12-24, S237: entre la propuesta y esta subida se mergearon arreglos aprobados por
separado; el estado de cada fila se comprobó contra `main` `a6c2693fb` y va al inicio de la celda, con el texto de la
propuesta conservado.]

## Por qué existe este documento

Entre la base de la ronda 15 (`2cab264a0`, ficha v1.239) y la de esta ronda (`6caad1a0e`, ficha v1.332) entraron a `main`
93 PR (#1283 a #1383). La mayoría son de tablero, vigilancia, documentación o laboratorio, pero algunos cambian lo que se
publica o lo que el operador ve: **#1378** agregó 8.696 records diurnos históricos (2026-09-01 a 11-25) en los 11
volcanes con MIROVA; **#1379, #1380 y #1383** rotulan qué es cada detección de los 42 volcanes preliminares (sin MIROVA)
y marcan «sin réplica»; **#1381** abrió una página con el archivo de detecciones en el formato del de MIROVA; **#1382**
cambió textos; y **#1327** amplió la caja de búsqueda de Copahue VIIRS 750 (cambio de detección). El riesgo de un lote
así no está en cada línea sino en la unión: un rótulo que lleva al operador a descartar una detección real, un predicado
copiado que diverge del tablero, un dato agregado que se mezcla con otro régimen en una métrica.

## Qué se cerró y sobre qué

| Qué | Valor |
|---|---|
| Copia auditada | main `6caad1a0e` (2026-12-21, ficha v1.332, #1381 dentro). Después de esa base entraron #1384, #1387 y #1388 (textos y enlace del archivo; `frontend/archivo.html`, `index.html`, `mosaico.html`, `scripts/build_archivo_json.py`); los verificadores midieron sobre `origin/main` de hoy y dicen que no cambian ningún hallazgo |
| Refresco de la copia | de `2cab264a0` a `6caad1a0e` sin tocar `_salida`: 0 archivos distintos del blob viejo, 330 borrados (miniaturas que rotan), 1.888 escritos, 0 blobs que no calzan |
| Encargos | pase ciego ( P1 #1378, P2 #1379/#1380/#1383, P3 #1381, P4 #1382, y la parte 2 con los PR que cambian producción o vigilancia) y confrontación (además, los VIGENTES y cerrados de rondas anteriores) |
| Registro | 12 hallazgos del auditor (R16FAD-101 a 112; 9 del pase ciego y 3 de la confrontación) |
| Corridas | pase ciego de 03:38 a 04:06 UTC y confrontación de 04:06 a 04:30 UTC del 2026-12-21, las dos con salida 0 y sin guardias disparadas. Señuelo del sandbox: 0 fallas de 44 en cada perfil (codex-cli 0.179.0-alpha.5.1) |
| Cupo de Codex | antes, sin lectura (los rollouts nuevos vienen comprimidos; ambos reinicios ya habían pasado); tras el ciego, ventana 28 % y semana 6 %; tras la confrontación, **ventana 53 % y semana 10 %** |
| Veredictos | cuatro verificadores Claude Sonnet 5.5 (esfuerzo alto en A, B y C, medio en D), contexto limpio, sin abrir el informe ni el CSV de Codex; cada uno escribió sus caminos con hora y sha256 antes de medir. 12 hallazgos: 8 CONFIRMADO (uno sólo como mecanismo, no alcanzable hoy), 4 CONFIRMADO EN PARTE, 0 REFUTADO, 0 SIN DATO. Agregaron 4 propios (V16-A-701, V16-A-702, V16-B-701, V16-C-701) |
| Conteos | con un script (lee el registro y la confrontación de Codex y comprueba que cada ID está en su veredicto) |

Evidencia, salidas de Codex y veredictos: en la carpeta de trabajo de la ronda, fuera del repo, como en las actas anteriores.

**Lo que no miró nadie en esta ronda**: el «antes» de #1378 (la copia no tiene historia de git, así que la invariancia de
los records previos y las 123 alertas nuevas son SIN DATO para Codex y quedan en lo que dice el PR); el sitio servido en
un navegador; la suite completa de pytest; las sustituciones exactas de los barridos de texto (#1293, #1295, #1300,
#1338): Codex no encontró enlaces rotos en lo que probó, sin certificar todo el árbol.

## Conteo

| Gravedad | Codex (final) | Verificador |
|---|---|---|
| 4 | 2 (101 y 104) | 0 |
| 3 | 5 (102, 103, 105, 108 y 109) | 2 (101 y 103) |
| 2 | 2 (106 y 107) | 6 (102, 104, 105, 106, 108 y 109) |
| 1 | 3 (110, 111 y 112) | 4 (107, 110, 111 y 112) |

El verificador **bajó 7 gravedades** (101, 102, 104, 105, 107, 108 y 109) y no subió ninguna. Por qué: Codex puntúa por
lo que el mecanismo permite, el verificador por lo alcanzable hoy. 104: el recall por noche sí mezcla día y noche, pero
hoy 0 de 52 claves MODIS con alerta nocturna de MIROVA quedan tapadas por el día; 105: el predicado de las marcas da 629
de 629 iguales al tablero hoy; 109: las 42 sombras existen y se leen.

## Lo que decide la ronda

**Ningún hallazgo muestra una alerta protegida perdida ni un valor publicado mal calculado.** Todos los de gravedad 2 o
más son de cómo el operador lee lo publicado (rótulos de los preliminares, archivo) o de lo que la vigilancia y las
métricas ven. Por tema:

- **Los rótulos de los 42 preliminares** (R16FAD-101, 102, 103, 105; V16-A-701 y 702). (101, gravedad 3) El rótulo que se
  ve en la tarjeta y el globo sale de una tabla fija en `frontend/evaluacion_preliminares.js` (la de la auditoría S230); la
  clase que `scripts/build_marcas_preliminares.py` recalcula en cada despliegue no la lee nadie en el frontend. Hoy
  discrepan 8 de 42: Mocho-Choshuenco dice «fuente repetida» y el cálculo da «aislada» (5 noches contra umbral 5), y 7 sin
  detecciones publicadas. Si un preliminar se activa, el rótulo fijo no cambia. (103, gravedad 3) La potencia sólo se copia
  al JSON y nunca entra a la clasificación: una fuente que pasa de 0,03 a 50 MW sigue «fuente dudosa». (102, gravedad 2)
  «Sin réplica» es igual para «no hubo otra pasada», «la otra no tuvo datos» y «se miró y no había»; hoy ninguna de las 599
  marcadas es falta de observación pura (mínimo 2 otras pasadas válidas). (105, gravedad 2) El predicado de las marcas
  extrae funciones del tablero pero no llama `isValidDetection`, `isSensorVisible` ni `isThermalArtifact` ni excluye el día;
  hoy da lo mismo (629 contra 629) porque la sombra no procesa de día. (V16-A-701, SOSPECHA, gravedad 2) la regla de «foco
  real» pide que la tasa de nadir triplique la de borde, así que una fuente intensa visible en todos los cenit queda
  «fuente dudosa, más propio de un artefacto» (sólo con datos sintéticos). (V16-A-702, gravedad 1) los 7 sin detecciones
  publicadas dicen «Detecciones sueltas».
- **El día en las métricas** (R16FAD-104 y 106; V16-B-701). (104, gravedad 2) `scripts/auto_audit_weekly.py` y
  `scripts/banco_paridad.py` agrupan el recall por fecha UTC y mezclan pasadas de día y de noche: una prueba sintética con
  las funciones reales pasa de 0 % a 100 % al agregar un acierto diurno. Hoy la dirección del título no se da, pero la
  inversa sí: 3 de 23 alertas diurnas de MIROVA (Chillán 11-13, 11-29 y 11-30) quedan tapadas por un acierto nocturno. Es
  pariente de R5FCD-104 y R13FAA-103. (106, gravedad 2) la clase cráter o lejana tiene dos orígenes (el cráter antes del
  2026-12-02 y el centro de la grilla después; #1378 trae el nuevo en el día histórico mientras la noche vecina usa el
  viejo) y el archivo no exporta cuál; la coexistencia es de diseño (sólo hacia adelante), el verificador estima unos 35 de
  10.263 records antiguos que cambiarían de clase. (V16-B-701, SOSPECHA) `archivo.html` dibuja el círculo en el cráter,
  no en el centro de la grilla.
- **El archivo y la vigilancia del sitio** (R16FAD-107, 108, 109; V16-C-701). (108, gravedad 2) la revisión del sitio
  servido no pedía `data/archivo/*.json` ni `marcas_preliminares.json` (se arma al desplegar): servidos vacíos, quedaba en verde. **Arreglado en
  #1393** (mergeado el 2026-12-21). (V16-C-701, gravedad 2) la revisión arma su lista desde el artefacto, así que un archivo que no se
  generó (los pasos terminan en `|| echo ::warning::`) no se detecta. (109, gravedad 2) si falta o se rompe la sombra (o la
  historia) de un preliminar, el volcán sale del archivo con código 0 y sin aviso; hoy no pasa; `build_serie_json.py` tiene
  el mismo patrón. (107, gravedad 1) la energía acumulada usa máximos diarios y medias de calendario, no integra entre
  pasadas: es la convención de MIROVA, declarada; la semanal y la mensual sólo tienen prueba sintética.
- **Documentos y preparación** (R16FAD-110, 111, 112, todos gravedad 1). (110) D36 dice que la historia de Copahue VIIRS 750
  no se reprocesó, y #1335 sí la reprocesó (la ficha lo dice). (111) el `AGENTS.md` de la copia de Codex seguía diciendo 45
  volcanes (el acta 15 pidió 55); **corregido en la copia** el 2026-12-21, fuera del repo. (112)
  `docs/ESTADO_HALLAZGOS_CODEX.md` dice que una entrada mal escrita hace caer la vigilancia, y #1294 la cambió por rechazo
  con aviso.

**Lo que la confrontación dejó en pie de rondas anteriores**: los seis VIGENTES siguen en el código de
hoy (R7VT-101, R8FV-104, R8FV-108, R9FW-111, R12FZ-105 latente y R15FAC-107). Los cerrados de las rondas 5, 7, 8, 14 y 15
siguen con su arreglo presente: ningún barrido de texto deshizo uno. Lectura de Codex; ningún verificador la repitió
fila por fila.

**Lo que Codex dio por limpio** (lectura de Codex, sin verificador): #1327 sólo cambia la caja de Copahue VIIRS 750; la
segunda corrida de #1315 sólo escribe `vrp_mw_valor_archivo`; #1361 exporta sólo con el mismo gránulo; el barrido NRT a
Standard (#1303, #1312) elige por plataforma y minuto y sólo Standard; las tres copias del predicado del tablero dan lo
mismo en 317.961 records (index y mosaico) y 87.483 (diario). Mutaciones que sobreviven: el extremo de las franjas de cenit
en las marcas (`<` por `<=`) y el respaldo solar del archivo que siempre dice noche.

## Los hallazgos y su estado

Gravedad del verificador; entre paréntesis, la de Codex. Líneas de la base `6caad1a0e`, según los dos.

| ID | Qué | Gravedad | Estado | Dónde |
|---|---|---|---|---|
| R16FAD-101 | el rótulo visible de cada preliminar sale de una tabla fija y no de la clase recalculada; hoy discrepan 8 de 42 | 3 (4) | [2026-12-24, S237: CERRADO en #1405 (f0b71076c, d638b6808, 4b55fddcf), mergeado el 2026-12-22: la tarjeta y el globo leen la clase de `marcas_preliminares.json` (se arma al desplegar) y la tabla fija queda de respaldo] VIGENTE; decisión 1 | `frontend/evaluacion_preliminares.js:21`; `scripts/build_marcas_preliminares.py:335` |
| R16FAD-103 | la potencia y su crecimiento no entran a la clasificación de un preliminar | 3 (3) | [2026-12-24, S237: sigue VIGENTE] VIGENTE; decisión 2 | `scripts/build_marcas_preliminares.py:185`, `:206` |
| R16FAD-102 | «sin réplica» no distingue falta de observación de observación negativa | 2 (3) | [2026-12-24, S237: sigue VIGENTE] VIGENTE; decisión 3 | `scripts/build_marcas_preliminares.py:243` |
| R16FAD-105 | el predicado de las marcas no aplica los filtros de validez, visibilidad, artefacto ni día del tablero | 2 (3) | [2026-12-24, S237: sigue VIGENTE] VIGENTE; decisión 4 | `scripts/marcas_preliminares_predicado.js:83` |
| R16FAD-104 | el recall por noche mezcla pasadas de día y de noche | 2 (4) | [2026-12-24, S237: sigue VIGENTE en parte: #1420 separa día y noche en la auditoría semanal y #1437 avisa sólo con las nocturnas; el banco de paridad los sigue juntando] VIGENTE; decisión 5 | `scripts/auto_audit_weekly.py:417`, `:1233`; `scripts/banco_paridad.py:347` |
| R16FAD-108 | la revisión del sitio no pedía el archivo ni las marcas | 2 (3) | CERRADO en #1393 (mergeado el 2026-12-21 06:28 UTC, ficha v1.338; la revisión siguiente, 50744157412, pasó de 260 a 315 archivos y dio ok) | `scripts/vigilar_pages_servido.py:51` |
| R16FAD-109 | un preliminar sin sombra legible sale del archivo sin aviso | 2 (3) | [2026-12-24, S237: sigue VIGENTE] VIGENTE; decisión 7 | `scripts/build_archivo_json.py:124`, `:154`; `scripts/build_serie_json.py:96` |
| R16FAD-106 | dos orígenes de la clase cráter o lejana sin columna en el archivo | 2 (2) | [2026-12-24, S237: sigue VIGENTE en esa parte] [2026-12-21: #1392 midió toda la serie publicada desde el centro de la grilla (35 pasadas cambian de clase); el doble origen deja de existir en lo publicado y queda sólo la parte de mostrar el origen en el archivo y el círculo de V16-B-701] VIGENTE; decisión 8 | `scripts/build_archivo_json.py:61`, `:81` |
| R16FAD-107 | la energía acumulada no integra entre pasadas (convención de MIROVA) | 1 (2) | [2026-12-24, S237: sin decisión, sigue VIGENTE] VIGENTE; propuesto LÍMITE (decisión 9) | `frontend/archivo.js:75` a `:127` |
| R16FAD-110 | D36 no dice que #1335 reprocesó Copahue | 1 (1) | [2026-12-24, S237: CERRADO en el PR de esta acta, con nota fechada] VIGENTE; PR del acta (decisión 10) | `docs/MIROVA_DIVERGENCES.md:3810` |
| R16FAD-112 | el estado de hallazgos no registra #1294 | 1 (1) | [2026-12-24, S237: CERRADO en el PR de esta acta, con nota fechada] VIGENTE; PR del acta (decisión 10) | `docs/ESTADO_HALLAZGOS_CODEX.md:181`, `:185` |
| R16FAD-111 | `AGENTS.md` de la copia decía 45 volcanes | 1 (1) | corregido en la copia, fuera del repo (decisión 11) | `AGENTS.md` de la copia de Codex (fuera del repo) |

Hallazgos propios de los verificadores: **V16-A-701** (SOSPECHA, gravedad 2) entra en la decisión 2; **V16-A-702**
(gravedad 1) en la 1 [2026-12-24, S237: CERRADO en #1405: «Sin detecciones publicadas»]; **V16-B-701** (SOSPECHA, gravedad 2) en la 8; **V16-C-701** (gravedad 2) en la 6.

## Acta

Propuesta el 2026-12-21. [2026-12-24, S237: la 1 se aprobó el 2026-12-21 y quedó hecha en #1405; la 6 tiene #1393 mergeado y V16-C-701 sin decidir; la 10 va en el PR de esta acta; la 11 está hecha. Las demás siguen sin decisión.] [2026-12-25, S238: aprobada con sus recomendaciones; en la 2 falta fijar el umbral. El estado de cada hallazgo desde hoy está en `docs/ESTADO_HALLAZGOS_CODEX.md`.] Ninguna decisión toca `pipeline/process_*.py`, `pipeline/store.py` ni
`pipeline/profiles/mirova_equivalent.yaml` (ninguna pide A45) y ninguna cambia la detección ni un valor publicado. Las 1 a
4 cambian cómo se rotula a los preliminares, cuyos textos y criterios se aprobaron el 2026-12-20: por eso son decisiones
y no arreglos directos. Cada arreglo va en su PR con prueba que falla antes y verificador limpio. Los costos son
estimaciones del tamaño del cambio, no mediciones.

| # | Decisión | Recomendación | Propuesta | Responsable, costo, límite y revisión |
|---|---|---|---|---|
| 1 | R16FAD-101 (con V16-A-702) | arreglar con prueba | que el rótulo visible use la clase del volcán que publica `marcas_preliminares.json` (se arma al desplegar) y caiga a la tabla fija sólo si el JSON no carga; y que un volcán sin detecciones publicadas diga eso y no «detecciones sueltas». Alternativa: dejar la tabla como foto fechada y escribir la fecha en el rótulo | sesión del loop; sólo display (`evaluacion_preliminares.js`, más la prueba de #1379); hoy cambiaría Mocho-Choshuenco y los 7 sin publicadas; ver en el tablero real |
| 2 | R16FAD-103 y V16-A-701 | decidir el criterio | que una fuente que crece (por ejemplo, potencia de la última noche varias veces la mediana previa, o sobre 1 MW) no pueda quedar «fuente dudosa» o «aislada» sin una marca que lo diga; y revisar si la regla de nadir contra borde debe exigir el triple cuando la fuente se ve en todos los cenit. El umbral lo fija Nicolás; medir antes cuántas de las 629 cambian | sesión del loop, tras la decisión; sólo rotulado; es el riesgo más directo para un preliminar que despierte |
| 3 | R16FAD-102 | arreglar con prueba | separar en el JSON «sin otra pasada válida» de «otra pasada sin calor» y que el tablero diga «sin réplica» sólo en el segundo caso (el primero, «sin otra pasada esa noche») | sesión del loop; pocas líneas en `build_marcas_preliminares.py` y en `evaluacion_preliminares.js`; hoy no cambia ninguna de las 599 |
| 4 | R16FAD-105 | arreglar con prueba | que el predicado de las marcas llame los mismos filtros que el tablero (validez, visibilidad, artefacto, día) o que el despliegue falle si la extracción no los encuentra; agregar el mutante «ocultar todo con `isThermalArtifact`» a los controles C+ y C- | sesión del loop; `marcas_preliminares_predicado.js` y su prueba; hoy 0 diferencias; latente si la sombra empieza a procesar de día |
| 5 | R16FAD-104 | arreglar con prueba | estratificar día y noche en el recall de `auto_audit_weekly.py` y en `metricas()` de `banco_paridad.py` (o contar por pasada), y medir antes y después sobre la referencia | sesión del loop; dos scripts de evaluación, sin tocar la vía; cambia cifras de la auditoría semanal, no de producción |
| 6 | R16FAD-108 y V16-C-701 | mergear #1393; decidir V16-C-701 | #1393 hace que la revisión del sitio pida también el archivo y las marcas. Para V16-C-701: que la revisión exija esos archivos en el artefacto (su ausencia pasa a «mal» y abre issue) aunque el despliegue publique igual | #1393: verificador limpio APROBAR CON REPAROS (5 de 5 mutantes muertos; 55 archivos más en la revisión, por cabecera; reparo cosmético del docstring ya corregido en `cedf78472`); mergeado con ficha v1.338; la revisión siguiente dio ok. V16-C-701: un cambio chico en el mismo script; decide si una salida que falta debe abrir issue |
| 7 | R16FAD-109 | arreglar con prueba | que `build_archivo_json.py` y `build_serie_json.py` dejen al preliminar con sombra o historia ilegible en el índice como «sin dato» (o salgan con código distinto de 0) en vez de omitirlo | sesión del loop; sólo display; hoy no ocurre |
| 8 | R16FAD-106 y V16-B-701 | arreglar con prueba | agregar al archivo una columna con el origen de la clase (`origen_dist_clase`) y dibujar el círculo en el centro de la grilla cuando el record lo trae; no se reclasifica la historia | sesión del loop; sólo display; reclasificar los unos 35 records viejos sería otra decisión |
| 9 | R16FAD-107 | aceptar como límite (documentar) | es la convención de MIROVA; aclarar en el panel que la energía suma máximos diarios y medias de calendario | sin costo de código; una línea de texto si se quiere |
| 10 | R16FAD-110 y 112 | arreglar en el PR del acta | nota fechada al inicio de la fila 8 de D36 (#1335 reprocesó Copahue VIIRS 750, una sola pasada distinta) y en las filas de R14FAB-101 y 103 del estado (#1294 cambió la caída por rechazo con aviso), con el texto viejo conservado (A113) | PR del acta; sin código |
| 11 | R16FAD-111 | cerrar sin cambio en el repo | corregido en el `AGENTS.md` de la copia de Codex | sin costo |
| 12 | Ronda 16 | terminarla | terminada al aprobar estas decisiones | Nicolás |

## Qué obliga a repetir parte de esta ronda

| Cambio futuro | Repetir |
|---|---|
| Cambiar la clasificación o las marcas de los preliminares (`build_marcas_preliminares.py`, `evaluacion_preliminares.js`, el predicado) | R16FAD-101, 102, 103 y 105: `medir_extraccion.py` y las mutaciones de Codex; las mediciones del verificador A |
| Que la sombra procese de día, o agregar más records diurnos | R16FAD-104 y 105: `medir_records.py` de Codex; los scripts del verificador B |
| Agregar otra salida al despliegue de Pages | R16FAD-108 y V16-C-701: `medir_publicacion.py` de Codex y la prueba de #1393 |
| Cambiar `build_archivo_json.py` o `build_serie_json.py` | R16FAD-106, 107 y 109: los scripts del verificador C |
