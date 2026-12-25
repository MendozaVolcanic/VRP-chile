# Acta de la auditoría externa con Codex, ronda 17

**Aprobada por Nicolás el 2026-12-25 con sus recomendaciones** [antes: «Propuesta el 2026-12-22; el acta completa no
tiene decisión tomada»]. Escrita por S231 a partir de los pases ciegos y las
confrontaciones de Codex de los frentes A y B, de la corrida sin encargo de las 11:02 y de los veredictos de seis
verificadores Claude de contexto limpio, y subida al repo por S237 el 2026-12-24. Nicolás decide cada fila de la tabla «Acta»;
hasta su sí, los hallazgos abiertos figuran como VIGENTES en `docs/ESTADO_HALLAZGOS_CODEX.md`, donde llevan el prefijo de la
ronda (R17-A-01 es el A-01 de esta acta), porque la ronda 18 repite los números. [2026-12-24, S237: entre la propuesta y esta
subida se mergearon arreglos aprobados por separado; el estado de cada fila se comprobó contra `main` `a6c2693fb` y va al
inicio de la celda, con el texto de la propuesta conservado.]

## Por qué existe este documento

Las rondas 1 a 16 auditaron sobre todo lo que entraba en cada lote de PR. Las lecciones de esas 16 rondas
dicen que lo que se rompe sin que nadie toque el código no lo mira nadie (la pérdida de Terra no
la vio ninguna de las ocho rondas anteriores) y que las rondas rinden cuando preguntan qué ve el operador y quién avisa si
algo falla. Por eso esta ronda no partió de los PR: partió de dos preguntas que Codex propuso en la consulta previa.

- **Frente A, continuidad de observación y entrega.** Si mañana falta una parte de la observación (NASA cambia lo que
  ofrece, no llega una corrida, se corta una entrega), ¿se distingue «no se miró» de «se miró y no hay nada», se recupera
  lo pendiente y queda un aviso verificable? Un volcán activo con el satélite caído no debe verse como un volcán tranquilo.
- **Frente B, unidad de comparación con MIROVA y número que llega al operador.** ¿Un acierto en otra pasada puede esconder
  la que faltó, y la potencia que se evalúa es la que se publica? La vara vigente es pasada a pasada, de día y de noche,
  con el mismo satélite y el mismo sensor (decisión del 2026-12-21); el agregado por noche queda como diagnóstico.

## Qué se cerró y sobre qué

| Qué | Valor |
|---|---|
| Copia auditada | main `2cffa9929` (2026-12-21, ficha v1.338). Los verificadores midieron sobre `origin/main` de hoy (`52fb60810`); entre las dos no cambió ninguno de los archivos de los hallazgos |
| Encargos | uno por frente y por pase (cuatro), con un preámbulo común |
| Registro | frente A: 5 hallazgos del ciego y 10 al cierre de la confrontación; frente B: 8 del ciego, confrontados uno a uno; corrida sin encargo: 4 |
| Corridas | A ciego de 12:36 a 12:52 y confrontación de 12:52 a 13:02 UTC; B ciego de 13:04 a 13:20 y confrontación de 13:20 a 13:31 UTC del 2026-12-21, las cuatro con salida 0 y sin guardias disparadas. Señuelos: 0 fallas de 27 en el perfil ciego y 0 de 28 en la confrontación |
| Dos tropiezos | 11:02 UTC: la consulta salió sin encargo por una ruta relativa y Codex hizo una mini auditoría por su cuenta (anexo, 4 hallazgos verificados); 12:35 UTC: el primer ciego de A se bloqueó porque el encargo le pedía leer su propio cupo |
| Cupo de Codex | A: ventana de 22 a 45 % y semana de 13 a 17 %; B: ventana de 45 a 64 % y semana de 17 a 20 %; la corrida sin encargo, cerca de 8 puntos de ventana. Reinicio semanal el 2026-12-26 22:48 UTC |
| Veredictos | seis verificadores Claude Sonnet de contexto limpio (A1, A2, A3, B1, B2 y S), sin abrir el informe ni el CSV de Codex; cada uno escribió sus caminos con hora y sha256 antes de medir. 20 hallazgos de Codex verificados: 11 CONFIRMADO, 8 CONFIRMADO EN PARTE, 1 REFUTADO, 0 SIN DATO. Agregaron 8 propios |
| Conteos | con un script (lee los registros de Codex, comprueba que cada ID está en su veredicto y cuenta) |

Evidencia, salidas de Codex y veredictos: en la carpeta de trabajo de la ronda, fuera del repo, como en las actas anteriores.

**Lo que no miró nadie en esta ronda**: los L1B y las órbitas (ninguna causa física de un desacuerdo con MIROVA se estudió:
eso es el frente D, condicionado a lo que dejara B); el panel del tablero en un navegador (los verificadores corrieron sus
funciones en node); la sombra de los 34 y las copias del predicado en `diario.html` y `mosaico.html` en el censo de B; la
suite completa de pytest; la cobertura de días de `barrido-huecos.yml`; P4-DIA y R16FAD-108 no tuvieron verificador (ver
abajo).

## Conteo

| Gravedad | Codex (final) | Verificador |
|---|---|---|
| 4 | 4 (B-01, B-04, B-06, R17-01) | 0 |
| 3 | 6 (A-02, A-04, OP-01, B-03, B-05, R17-02) | 1 (R9FW-111) |
| 2 | 10 | 8 (A-01, A-02, A-03, A-05, C-06, B-01, B-05, R17-02) |
| 1 | 2 (P4-DIA, R17-04) | 11 |

Codex cuenta 22 filas (incluye R16FAD-108, que confirma cerrado por #1393, y P4-DIA, sin verificador); el verificador, los
20 verificados. **El verificador bajó 14 gravedades y subió una (R9FW-111, de 2 a 3).** Por qué bajan: Codex puntúa por lo
que el mecanismo permite y el verificador por lo alcanzable hoy. B-04: el panel acepta otra pasada a 59 minutos, pero hay 0
casos en 90 días; B-06: 0 records sobre el tope en `data/`; R17-01: la excepción no se alcanza con la geometría de
producción. Por qué sube R9FW-111: el límite aceptado en la ronda 9 **ocurrió de verdad en la ventana**.

## Lo que decide la ronda

**Ningún hallazgo muestra una alerta protegida perdida ni un VRP publicado mal calculado.** El número es el que se publica:
la potencia del tablero y la que usa la auditoría semanal coinciden en los 85.214 records elegibles (9.145 publicaciones,
0 diferencias, y el instrumento sí ve una diferencia de 1 MW), y el VRP de la vía es la suma de todos los alertados en los
11.350 records publicados (S-N1 y S-N2, confirmados por B2). Lo que la ronda encontró está en dos lugares: cuándo llega lo
publicado y cómo se mide la paridad.

- **Lo que más importa: R9FW-111, publicación retrasada cuando el NRT falla (gravedad 3).** En `.github/workflows/nrt.yml`
  el paso `Commit updated data files` (línea 403) sólo corre si el paso del pipeline terminó bien. Si el pipeline de un
  volcán sale con error o lo corta su `timeout-minutes: 50`, lo que ya procesó en esa corrida queda en el disco del runner
  (`store.py` escribe cada record de forma atómica) y se pierde con el job: nadie lo commitea. Se recupera solo en la
  siguiente corrida verde de ese volcán, que vuelve a procesar los últimos 8 días. La ronda 9 lo aceptó como límite. **El
  17 y 18 de diciembre ocurrió**: 7 corridas seguidas (de las 23:10 del 17 a las 05:10 del 18) fallaron en todo o en
  parte; Láscar, Lastarria, Puyehue-Cordón Caulle y Copahue no tuvieron ningún commit exitoso y publicaron recién a las
  06:34 UTC del 18, es decir **7 h 41 min o más sin publicar**, en plena madrugada, que es cuando pasan las órbitas
  nocturnas que más valen para el MIR. Las pasadas no se perdieron (la corrida de las 06:10 las recuperó), pero durante esas
  horas un operador veía el volcán sin novedades con pasadas ya procesadas sin publicar. El monitor de 3 fallas seguidas sí
  alertó; el chequeo de datos viejos (48 h) no alcanza a verlo. **Arreglo propuesto (lo decide el dueño, decisión 1)**: un
  paso más en `nrt.yml`, `if: failure() && steps.<pipeline>.outcome == 'failure' && steps.filter.outputs.skip != 'true'`,
  que compruebe que `data/mirova_equivalent/<volcán>.json` se lee como JSON y haga el mismo commit y push. El verificador
  comprobó en la corrida 50180368814 que, tras el corte por `timeout-minutes` del paso, los pasos con `failure()` sí corren;
  sólo el tope del job (80 min) los impide. **Efecto**: en el episodio del 17 y 18, cada corrida fallida habría publicado lo
  que alcanzó a procesar, y el retraso habría bajado de casi 8 horas a la cadencia de las corridas (una hora). **Riesgo**: el
  comentario de las líneas 337 a 343 dice que el commit no corre tras una falla a propósito, para no publicar un JSON roto;
  la escritura atómica y la lectura de control lo reducen, pero un pipeline que falla a mitad podría dejar un día procesado
  en parte, que la corrida verde siguiente completa (`--omitir-repetidos` sólo salta lo ya escrito). No toca
  `pipeline/process_*.py`, `store.py` ni `mirova_equivalent.yaml`.
- **La vigilancia del sitio y del NRT** (A-02, A-03, A-04, C-06, OP-01; V16-A2-701, 702 y V16-A3-701 a 703). (C-06,
  gravedad 2) la revisión del sitio sólo exigía que un JSON del tablero no llegara vacío: uno cortado, una versión vieja de
  otro tamaño o una página de error servida con 200 pasaban; si le pasara a `<volcán>_recent.json` el operador vería
  detecciones atrasadas sin aviso. Hoy no se ha visto. **#1406, mergeado**. (A-02, gravedad 2) el monitor del disparador externo
  aceptaba como prueba de vida un despacho a mano del NRT en otra rama (o sin actor), y (V16-A2-701, gravedad 1) tres verdes
  de otra rama podían cerrar el issue del apagón de main; 0 casos reales en la ventana. **#1406, mergeado**. (A-03, gravedad 2) es
  V16-C-701 de la ronda 16: un producto que el build no generó no entra a la revisión; sigue en la decisión 6 del acta 16.
  (A-04, gravedad 1) 0 bytes en el artefacto y 0 servidos dan «ok» a propósito; ningún generador escribe 0 bytes sin
  fallar. (OP-01) el despliegue «cancelado» tras el NRT de las 11:10 lo reemplazó otro con todos los commits: REFUTADO como
  defecto; el 80 % de los despliegues por `workflow_run` se cancelan por diseño y el siguiente verde llega en una mediana de
  3,7 minutos. (V16-A3-702) `audit_continuous` y `laboratorio_nhi` no están en la lista de carpetas revisadas; (V16-A3-703)
  `build_recent_json.py` salta con código 0 un JSON ilegible; (V16-A2-702) con 3 `startup_failure` el issue dice «las
  últimas 0 corridas fallaron»: los tres de gravedad 1.
- **La disponibilidad externa** (A-01, A-05; V16-A1-701). (A-01, gravedad 2) es R13FAA-101 (aceptado como límite en la
  decisión 5 del acta 13) más una rama que esa acta no nombra: con CMR en falla, `pipeline/fetch.py:1404` borra la falla de
  CMR aunque haya un ítem del respaldo roto; reproducido, 0 apariciones en los logs; reabrirlo revierte una decisión
  aprobada. (A-05, gravedad 2) la alarma por plataforma tarda de 77 a 89 horas medidas (unas 113 si se pierde un chequeo),
  no 24; es el diseño. Como no hay plazo fijo de horas, se informa como demora medida, no como incumplimiento.
  (V16-A1-701, gravedad 1) tras un cese, la nota «sigue entregando» sale unas 72 horas con records anteriores al cese.
- **La unidad de comparación con MIROVA** (B-01 a B-08; V17-B1-701 y 702). Los ocho comportamientos se reproducen, y casi
  todos son de cómo se cuenta, no de lo que se publica. Contra la vara pasada a pasada hay cuatro diferencias:
  (B-01 y V17-B1-701, gravedad 2) el recall que decide la banda de la auditoría semanal es por fecha UTC: cualquier pasada
  publicada del día, también una diurna, da por vista una alerta de otra hora; hay 1 caso real en 60 días (Puyehue-Cordón
  Caulle VIIRS 375, 2026-11-04 05:42, 0,09 MW, con crédito por la publicación de las 18:00), y el recall por pasada ya se
  calcula al lado (99,1 % contra 99,6 %) pero no decide; las alertas de 1 MW o más sí se juzgan pasada a pasada.
  (B-05, gravedad 2) la razón de magnitud es de máximos por fecha: si se intercambian las potencias de dos pasadas, la
  mediana sigue en 1; en 60 días, 4 de 399 noches en banda tienen una pasada fuera de 0,5 a 2 (Chillán MODIS 2026-11-14
  13:35: 20,1 contra 3,42 MW con razón de noche 1,03); ningún aviso cambia. (B-04 y V17-B1-702, gravedad 1) el panel
  «Métricas propias» del tablero acepta un acierto a 60 minutos y reutiliza un record para dos referencias; 0 casos en 90
  días y 8 en 400 (marzo de 2026), y no cuenta como falso positivo una publicación con alerta de otra pasada (5 en 60 días
  serían falsos positivos pasada a pasada). (B-06, gravedad 1) un record sobre 50.000 MW que `store.py` conserva y marca lo
  publica el tablero, pero la auditoría lo saca de la magnitud y además lo cuenta como pérdida; 0 casos en `data/`. Los
  demás son reglas declaradas o inalcanzables hoy: (B-02) la pasada sin record sale del denominador pero se informa aparte
  y avisa; (B-03) un record puede cubrir dos referencias (0 casos) y no se puede exigir el satélite porque la referencia de
  MIROVA no lo trae (columna `Sensor`: MODIS, VIIRS375, VIIRS): **la vara «mismo satélite» no se puede aplicar hoy con la
  referencia que tenemos**; (B-07) el panel descarta una referencia NULO de 2 MW, pero el generador no deja pasar ningún
  NULO; (B-08) un negativo más cercano tapa una publicación en el panel, no en la auditoría semanal.
- **La corrida sin encargo** (anexo). (R17-02, gravedad 2) es R16FAD-109 más una cara nueva
  (V16-S-702): un preliminar sin sombra legible sale del archivo y de las tarjetas del mosaico sin aviso; sigue en la
  decisión 7 del acta 16. (R17-01, gravedad 1) el fondo bajo un halo colineal tiene una excepción que deja una pasada con
  alertados sin record, pero no se alcanza con la geometría real y no es silenciosa. (R17-03, gravedad 1) toca
  `pipeline/store.py`: sólo se propone (A45); el cero sale con el flag apagado y nadie lo consume. (R17-04, gravedad 1) las
  convenciones de ángulo difieren en 90 grados en un respaldo que no corre en ningún record real.
- **Sin verificador**: (P4-DIA, gravedad 1 de Codex) Codex lee que `docs/MISSION.md:209` a `:214` deja fuera las
  protegidas diurnas mientras un sensor procese sólo de noche; el texto ya dice que desde el encendido cuentan como
  cualquier otra; queda para revisar la redacción en la ronda C. (R16FAD-108) Codex confirma el cierre por #1393.

## Los hallazgos y su estado

Gravedad del verificador; entre paréntesis, la de Codex. Líneas de `origin/main` del 2026-12-22, según el verificador; las de hoy están en `docs/ESTADO_HALLAZGOS_CODEX.md`.

| ID | Qué | Gravedad | Estado | Dónde |
|---|---|---|---|---|
| R9FW-111 | si el pipeline del NRT falla o se corta, lo procesado no se publica hasta la corrida verde siguiente; ocurrió el 17 y 18 de diciembre (4 volcanes 7 h 41 min o más) | 3 (2) | [2026-12-24, S237: CERRADO en #1411 (0ecaf5ee2, 02e819c89), mergeado el 2026-12-23, ficha v1.350: el NRT parte por el día más nuevo y, si falla, publica lo procesado tras validarlo] VIGENTE (límite de la ronda 9); decisión 1 | `.github/workflows/nrt.yml:403`, `:193`, `:337` |
| C-06 | la revisión del sitio no compara el largo de los JSON con el artefacto | 2 (2) | CERRADO en #1406 (mergeado el 2026-12-22 11:53 UTC, ficha v1.342; la primera revisión del sitio, 51057845352, dio ok con 273 JSON comparados por largo) | `scripts/vigilar_pages_servido.py:88`, `:111` |
| A-02 | un despacho de otra rama o sin actor acredita al disparador externo | 2 (3) | CERRADO en #1406 (mergeado el 2026-12-22, ficha v1.342) | `scripts/nrt_monitor_decision.js:194`, `:170` |
| B-01 | el recall que decide la banda es por fecha UTC, no por pasada | 2 (4) | [2026-12-24, S237: CERRADO de noche en #1437 (e1451807d, 94dbe9f9d): la auditoría semanal avisa por pérdidas contadas pasada a pasada, contra la tabla de MIROVA; la banda por fecha sigue al lado y de día no hay aviso por pasada] VIGENTE; decisión 3 | `scripts/auto_audit_weekly.py:1261`, `:802`, `:1557` |
| B-05 | la razón de magnitud es de máximos por fecha, no por pasada | 2 (3) | [2026-12-24, S237: sigue VIGENTE: #1420 informa la razón por pasada pareada, sin decidir con ella] VIGENTE; decisión 3 | `scripts/auto_audit_weekly.py:1346`, `:1564` |
| A-01 | con CMR en falla, el respaldo parcialmente ilegible cierra la búsqueda y borra la falla de CMR | 2 (2) | [2026-12-24, S237: sigue VIGENTE] VIGENTE (R13FAA-101, límite del acta 13); decisión 6 | `pipeline/fetch.py:1403`, `:1404` (hoy `:1430`, `:1431`) |
| A-05 | la alarma por plataforma tarda 77 a 89 horas | 2 (2) | [2026-12-24, S237: sigue VIGENTE] VIGENTE; propuesto LÍMITE medido (decisión 7) | `scripts/vigilar_plataformas.py` |
| A-03 | un producto que el build no genera no se revisa | 2 (2) | [2026-12-24, S237: sigue VIGENTE] VIGENTE (= V16-C-701; decisión 6 del acta 16) | `scripts/vigilar_pages_servido.py:75` a `:89`; `.github/workflows/pages-deploy.yml:111` |
| R17-02 | un preliminar sin sombra legible sale del archivo y del mosaico sin aviso | 2 (3) | [2026-12-24, S237: sigue VIGENTE] VIGENTE (= R16FAD-109; decisión 7 del acta 16) | `scripts/build_archivo_json.py:124`, `:154` |
| B-04 | el panel acepta otra pasada a 60 minutos y reutiliza records | 1 (4) | [2026-12-24, S237: sigue VIGENTE] VIGENTE; decisión 4 | `frontend/index.html:1529`, `:1573` |
| B-06 | un record sobre el tope marcado sale de la magnitud y cuenta como pérdida en la auditoría | 1 (4) | [2026-12-24, S237: sigue VIGENTE] VIGENTE; decisión 5 | `scripts/auto_audit_weekly.py:1268`, `:1270` |
| B-02 | la pasada sin record sale del denominador del recall por pasada | 1 (2) | [2026-12-24, S237: sin decisión, sigue VIGENTE] propuesto LÍMITE (regla declarada, se informa aparte) | `scripts/auto_audit_weekly.py:737`, `:752` |
| B-03 | el pareo no consume records ni identifica satélite | 1 (3) | [2026-12-24, S237: sigue VIGENTE en parte: el aviso de #1437 usa cada record una sola vez; el satélite sigue sin poder identificarse] VIGENTE en parte; decisión 3 (consumo) y decisión 8 (satélite) | `scripts/auto_audit_weekly.py:735`, `:1617`; `scripts/banco_paridad.py:300` |
| B-07 | el panel descarta una referencia NULO de 2 MW | 1 (2) | [2026-12-24, S237: sin decisión, sigue VIGENTE] propuesto LÍMITE (inalcanzable: el generador no deja pasar NULO) | `frontend/index.html:1517` |
| B-08 | un negativo más cercano tapa una publicación en el panel | 1 (2) | [2026-12-24, S237: sigue VIGENTE] VIGENTE; se corrige con la decisión 4 | `frontend/index.html:1573`, `:1574` |
| A-04 | 0 bytes en artefacto y sitio da «ok» | 1 (3) | [2026-12-24, S237: sin decisión, sigue VIGENTE] propuesto LÍMITE (a propósito; documentar el porqué en la prueba) | `scripts/vigilar_pages_servido.py:117` |
| OP-01 | despliegue de Pages cancelado tras el NRT | 1 (3) | REFUTADO como defecto; cerrar | `.github/workflows/pages-deploy.yml:56` a `:58` |
| R17-01 | excepción del fondo bajo halo colineal | 1 (4) | [2026-12-24, S237: sin decisión, sigue VIGENTE] propuesto LÍMITE (inalcanzable con la geometría real) | `pipeline/mirova_v750_codigo.py` |
| R17-03 | cero que sale con el flag apagado | 1 (2) | [2026-12-24, S237: sigue VIGENTE] VIGENTE; sólo propuesta (A45) | `pipeline/store.py` |
| R17-04 | convenciones de ángulo distintas en un respaldo que no corre | 1 (1) | [2026-12-24, S237: sin decisión, sigue VIGENTE] propuesto LÍMITE | `scripts/build_archivo_json.py` (respaldo de día y noche) |
| P4-DIA | redacción de MISSION sobre las protegidas diurnas | sin verificar (1) | a la ronda C | `docs/MISSION.md:209` a `:214` |
| R16FAD-108 | revisión del archivo y las marcas | sin verificar (2) | CERRADO en #1393 (lectura de Codex) | `scripts/vigilar_pages_servido.py:54` |

Hallazgos propios de los verificadores, todos de gravedad 1: **V16-A2-701** (en #1406), **V16-A2-702** (decisión 9),
**V16-A3-701** (lo cierra #1406: el vacío comprimido ahora se ve en el largo sin comprimir), **V16-A3-702** y **V16-A3-703**
(decisión 9), **V16-A1-701** (decisión 9), **V17-B1-701** (con B-01, decisión 3) y **V17-B1-702** (con B-04, decisión 4).
Los verificadores de A numeraron sus hallazgos con el prefijo V16 del encargo heredado: son de esta ronda.

## Acta

Propuesta el 2026-12-22. [2026-12-24, S237: la 1 se aprobó el 2026-12-23 y quedó hecha en #1411; la 2 ya estaba mergeada (#1406); de la 3, #1420 calcula la paridad por pasada sin decidir, y que el aviso la use quedó aprobado por Nicolás el 2026-12-24: lo hace #1437, de noche. Las demás siguen sin decisión.] [2026-12-25, S238: aprobada con sus recomendaciones; R17-03 queda sólo como propuesta, porque tocar `pipeline/store.py` pide un permiso aparte (A45). El estado de cada hallazgo desde hoy está en `docs/ESTADO_HALLAZGOS_CODEX.md`.] Sólo R17-03 toca `pipeline/store.py` (A45, sólo propuesta). Ninguna otra
decisión cambia la detección ni un VRP publicado: la 1 cambia **cuándo** llega lo publicado; las 3 a 5 cambian cifras de la
auditoría semanal y del panel de métricas, no de producción. Cada arreglo va en su PR con prueba que falla antes y
verificador limpio. Los costos son estimaciones del tamaño del cambio, no mediciones.

| # | Decisión | Recomendación | Propuesta | Responsable, costo, límite y revisión |
|---|---|---|---|---|
| 1 | R9FW-111 | **reabrir y arreglar** | paso con `failure()` en `nrt.yml` que valide el JSON del volcán y publique lo ya procesado cuando el pipeline falla o se corta (mecanismo y efecto arriba). Alternativa: dejarlo como límite y agregar un aviso cuando un volcán pase N horas sin commit habiendo corridas | el dueño decide (revierte un límite aprobado en la ronda 9 y toca la decisión de diseño de las líneas 337 a 343); unas 15 líneas de workflow y una prueba que lea el YAML; revisar en la primera corrida fallida que el commit parcial salga y que la verde siguiente complete el día |
| 2 | C-06, A-02 y V16-A2-701 | ya mergeado (#1406, v1.342); sólo ratificar | la revisión del sitio compara el largo sin comprimir de cada JSON con el artefacto (segunda cabecera con `identity`); el monitor sólo cuenta corridas de main con actor | sesión del loop; pruebas rojas antes (8 de 10 y 8 de 11); verificador limpio en otro modelo (APROBAR; su H1, revisiones que coinciden con un despliegue posterior, 21 de 62, se corrigió en `615d7546f`: no se compara el largo de un JSON con Last-Modified posterior al fin del job deploy revisado; segunda verificación de ese commit); ficha al mergear; mirar la primera revisión del sitio después del merge (que no dé «mal» con el sitio sano y que no pase los 30 min) |
| 3 | B-01, B-05, V17-B1-701 y B-03 (consumo) | arreglar con prueba | que la auditoría semanal decida con el recall por pasada (ya calculado) y agregue la razón de magnitud por pasada pareada, primero sin aviso; consumo uno a uno en el pareo. Es la vara vigente pasada a pasada | sesión del loop; `scripts/auto_audit_weekly.py` y su prueba; recalibrar `RECALL_MIN` con datos (A115) antes de que decida; cambia cifras de la auditoría, no de producción |
| 4 | B-04, B-08 y V17-B1-702 | arreglar con prueba | que `computeMetrics` del panel use la tolerancia de pasada (120 s), consuma el record y cuente «sin record» aparte | sesión del loop; sólo display, en las tres copias si aplica; hoy 0 casos en 90 días |
| 5 | B-06 | arreglar con prueba | en la auditoría, admitir los records con `vrp_exceeds_sanity_cap` en la magnitud y en el recall, igual que el tablero | sesión del loop; dos líneas y una prueba; hoy 0 casos |
| 6 | A-01 y A-03 | mantener las decisiones previas | A-01 es el límite R13FAA-101 (acta 13): reabrirlo sólo si el dueño quiere cubrir la rama «CMR en falla»; A-03 sigue en la decisión 6 del acta 16 | sin costo nuevo |
| 7 | A-05 | aceptar como demora medida | anotar en `ESTADO_HALLAZGOS_CODEX.md` el plazo real de 77 a 89 horas (113 si se pierde un chequeo); no hay plazo fijo que incumpla | sin código |
| 8 | B-03 (satélite) | aceptar como límite de la referencia | la referencia de MIROVA no trae satélite, así que la vara «mismo satélite» no se puede aplicar con ella; lo sustituye la tolerancia de 120 s. Si se quiere aplicar, hace falta otra fuente con plataforma (por ejemplo el GeoTIFF por pasada) | el dueño decide si vale buscarla |
| 9 | Menores de gravedad 1 (V16-A1-701, V16-A2-702, V16-A3-702, V16-A3-703, A-04, B-02, B-07, R17-01, R17-04) | aceptar como límites o arreglo chico | V16-A3-702: agregar `audit_continuous` y `laboratorio_nhi` a la lista de la revisión si el tablero los lee; V16-A3-703: código distinto de 0 o aviso; V16-A2-702: el texto del issue con `startup_failure`; los demás, límites documentados | sesión del loop, en un PR chico si se quieren |
| 10 | R17-03 | decidir con A45 | no sumar por píxel en un record de la vía, o retirar el flag, que nadie usa; sólo se propone | el dueño |
| 11 | OP-01 | cerrar | REFUTADO como defecto | sin costo |
| 12 | Ronda 17 | terminar A y B; decidir C y D | C (arreglos de la ronda 16 y contrato de identidad hasta la pantalla, 14 puntos) espera las decisiones del acta 16. D (explicación física, hasta 48 puntos) se abría sólo si B dejaba pérdidas, falsas publicaciones o diferencias de magnitud sin explicar: B dejó diferencias sueltas de magnitud por pasada (B-05: 7 pares fuera de 0,5 a 2 en 60 días) y ninguna pérdida; recomiendo no abrir D completo y pasar esos 7 pares a la revisión humana con Sentinel y Landsat | Nicolás |

## Qué obliga a repetir parte de esta ronda

| Cambio futuro | Repetir |
|---|---|
| Arreglar R9FW-111 o cambiar los pasos de commit de `nrt.yml` | el recuento de corridas y commits del verificador A2 sobre una ventana con fallas |
| Cambiar la revisión del sitio o agregar salidas al despliegue | el experimento del verificador A3 y las pruebas de #1406 |
| Cambiar el pareo, el recall o la razón de magnitud de la auditoría semanal o del panel | las mediciones de los verificadores B1 y B2 |
| Cambiar el predicado del tablero o `nuestros_por_noche` | la medición S-N1 del verificador B2 |
| Cambiar la referencia de MIROVA (agregar plataforma) | B-03 y la decisión 8 |
