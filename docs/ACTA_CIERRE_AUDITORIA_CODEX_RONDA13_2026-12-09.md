# Acta de la auditoría externa con Codex, ronda 13

**Aprobada por Nicolás el 2026-12-09 con todas las recomendaciones** (antes: «Propuesta, no aprobada»). Escrita por S216 el 2026-12-09 a partir del pase ciego y la confrontación de Codex del
frente AA y del veredicto de su verificador Claude de contexto limpio. Como las rondas 10 a 12, la ronda 13 tuvo un solo
frente y no hizo cierre informado aparte: esta acta lo reemplaza. Nicolás decide cada fila de la tabla «Acta»; hasta su
sí, los hallazgos de esta ronda figuran como VIGENTES en `docs/ESTADO_HALLAZGOS_CODEX.md`.

## Por qué existe este documento

Entre la copia auditada en la ronda 12 (`af8fd6368`) y el 9 de diciembre entraron a `main` 18 PR (#1237 a #1254, 17
de ellos mergeados el 9; `git log af8fd6368..4accd1870 --merges`): el día de VIIRS encendido en producción (#1254),
la clase de la detección medida desde el centro X0,Y0 de MIROVA (#1251), la historia de San Pedro empalmada con la
sombra (#1248), y los arreglos que pidió el acta de la ronda 12 (el inventario de alertas perdidas que no puede leer el
antes, la guarda de `reproc-chunked.yml`, la regeneración del tablero cuando cambia sólo el OCR de MIROVA) junto con
cinco hallazgos viejos que seguían vigentes. Cada uno dice arreglar algo. Lo que importa al operador es si por culpa de
esos cambios se pierde una alerta publicada, se publica lo que no se debe o una vigilancia queda muda. El **frente AA**
preguntó eso sobre el código ya mergeado, con atención a los tres cambios delicados: #1254, #1251 y #1248.

## Qué se cerró y sobre qué

| Qué | Valor |
|---|---|
| Copia auditada | main `4accd1870` (ficha v1.213, merges hasta #1254). Entre esa copia y `origin/main` `50ad8b8ea` sólo cambió `latest_consolidado.csv` fuera de `data/`, así que las líneas citadas valen hoy |
| Registro | 8 hallazgos del auditor (R13FAA-101 a 108; 7 del pase ciego y uno, 108, de la confrontación): `D:\codex-vrp\_salida\ronda13\faa_r13\hallazgos.csv` y `hallazgos_pase_ciego.csv` (fuera del repo) |
| Informe del auditor | `D:\codex-vrp\_salida\ronda13\faa_r13\INFORME.md` (agente Codex, sin red); lectura en `cobertura_lectura.md`; cruce con las rondas anteriores en `confrontacion.csv` |
| Corridas | pase ciego de 20:41 a 21:08 UTC y confrontación de 21:08 a 21:28 UTC del 2026-12-09, las dos con salida 0 y sin guardias disparadas (`D:\vrp-trabajo\temporales\s216\r13\corridas\`); señuelo del sandbox: 0 fallas de 26 en cada perfil antes y después de refrescar la copia; cupo de Codex al terminar: ventana 46 %, semana 28 % (`D:\vrp-trabajo\temporales\s216\r13\INFORME.md`) |
| Veredicto | `D:\vrp-trabajo\temporales\s216\verif_r13\VEREDICTO.md`: 1 CONFIRMADO, 7 EN PARTE, 0 REFUTADO, más una observación propia (R13FAA-V301); sus sondas y salidas están en la misma carpeta |
| Conteos de esta acta | `D:\vrp-trabajo\temporales\s216\acta13\contar_r13.py` y su salida `contar_r13_salida.txt` (lee el registro y el veredicto, comprueba que la gravedad de Codex que cita el verificador es la del registro y que el código no cambió desde `4accd1870`); líneas de hoy: `contar_estado.py` en la misma carpeta |

## Conteo

| Gravedad | Codex | Verificador |
|---|---|---|
| 3 o más | 4 (101, 102, 103 y 108) | 0 |
| 2 | 4 (104, 105, 106 y 107) | 5 (101, 102, 103, 106 y 108) |
| 1 | 0 | 3 (104, 105 y 107) |

Ninguno de gravedad 4 o 5 en ninguna de las dos lecturas. El verificador bajó 7 de los 8 y dejó igual sólo el 106.
La confrontación de Codex marca 102, 104 y 107 como arreglos incompletos de #1254, #1245 y #1244, no como regresiones.

## Lo que decide la ronda

**Ningún cambio del 9 de diciembre hizo perder ni inventó una alerta en los datos publicados que se midieron, y ningún
hallazgo llega a gravedad 3.** Los 8 mecanismos existen (el verificador reprodujo o confirmó los 8, ninguno refutado);
ninguno sube a gravedad 3 porque no hay caso real en lo publicado, porque el límite ya estaba declarado en el código o
en una prueba, o porque lo que falla es una alarma de la auditoría y no el tablero. Lo que la ronda encontró, por tema:

- **El día de VIIRS en la auditoría semanal** (R13FAA-102 y 103). Para no contar como pérdida cada alerta diurna de
  MIROVA anterior al encendido, la semanal descarta el VIIRS de día antes de una frontera: el primer record VIIRS
  diurno de toda la serie. Es un mínimo global: un solo record diurno antiguo de cualquier volcán (por ejemplo, de un
  reproceso de una ventana vieja con el día encendido) adelanta la frontera para todos y para los dos sensores, y las
  alertas diurnas de MIROVA de ese tramo pasarían a contar como pérdidas de recall (102). Sería una alarma falsa de la
  semanal, no una alerta perdida en el tablero. Hoy no pasa: los 11 Tier A tienen su primer record diurno el 2-dic
  entre 17:36 y 18:18 (456 de 60.754 records VIIRS con sol sobre el horizonte, todos del 2 al 9 de diciembre;
  `m102_real.txt` del verificador). MODIS tiene el mismo diseño desde S193. Aparte, la razón de magnitud «por noche»
  junta las pasadas de día y de noche de la misma fecha UTC (103), el mismo mecanismo que el acta de la ronda 5 aceptó
  para MODIS (R5FCD-104); con 60 días reales cambian 4 claves de unas 350 y ninguna mediana por volcán y sensor se
  mueve más de 0,005, así que el aviso de magnitud no cambia (`m103b_real.txt`).
- **El reflejo solar de día** (R13FAA-106, el único que el verificador deja igual). La vía rechaza una pasada diurna
  si el ángulo de reflejo especular es menor que 12° (`pipeline/mirova_v750_codigo.py:568`, línea 87 a 89 del código
  de MIROVA). Ninguna prueba fija ese número: con el corte en 11° pasan las 250 pruebas de los 7 archivos que nombran
  `sunglint` (`pytest_mutante_glint11.txt`). No es teórico: de las 13 pasadas diurnas VIIRS rechazadas por reflejo en
  los datos reales, dos tienen 11,5° y entrarían a detección con ese mutante. La prueba de #1238 (R8FV-113) fija los
  números del detector de día, pero no este.
- **La descarga de respaldo de LANCE** (R13FAA-101). Desde #1241 y #1249, si LANCE responde y no se puede leer ningún
  ítem, queda una falla de cobertura. Si se lee al menos uno, un ítem roto suelto se salta sin falla, y su pasada se
  pierde en silencio cuando CMR está congelado o incompleto. Es el límite que el código declara (`pipeline/fetch.py`,
  comentario sobre la línea 1501) y que fija una prueba de #1241. No hay disparador real conocido: ningún JSON de
  `data/` guarda un ítem ilegible, y CMR congelado ocurrió una vez (26-nov a 2-dic).
- **La copia de la referencia de MIROVA** (R13FAA-108). Si el rebuild de un volcán falla en un sync que sólo trajo OCR
  nuevo, el script sale 0 (`|| echo WARN`, de S77), el workflow commitea el OCR y deja el JSON viejo, y el sync
  siguiente, sin cambios, no lo regenera: el tablero muestra la referencia de MIROVA atrasada hasta el siguiente cambio
  del consolidado (uno cada 5,8 h en promedio desde el 1-nov). El verificador lo reprodujo con el script real
  (`rep_108.txt`); no hay caso real.
- **Bordes de los arreglos de la ronda 12** (R13FAA-104 y 107). La guarda de `reproc-chunked.yml` (#1245) compara
  texto, y un `data_subdir` absoluto a una carpeta publicada pasaría el plan; pero el `data_subdir` sale de un perfil
  versionado (ninguno es absoluto) y la subida y el merge leen la carpeta por el nombre del perfil, así que nada se
  publicaría (104). El inventario de alertas perdidas (#1244) sale con 2 si el antes o el después es inválido, salvo
  si los dos son idénticos e inválidos: ahí da 0 pérdidas (107). El 0 es verdadero (un archivo que no cambió no pierde
  alertas) y los 119 JSON de las tres carpetas publicadas son válidos hoy, pero la decisión 1 del acta de la ronda 12
  pedía el código 2 también en ese caso.
- **San Pedro** (R13FAA-105). 6 de 28 píxeles de la sombra del 2 al 14 de noviembre guardan `fila,col` de la grilla
  anterior. Ya conocido (R5FB-102, decisión 15 del acta S213); el tablero usa `lat,lon`, correctos para su época, y
  nada en `frontend/` lee `fila,col`.

**Observación del verificador sobre el primer día de VIIRS** (R13FAA-V301, no es hallazgo). Desde el 2-dic 17:36, de
9 alertas diurnas de MIROVA en los 11 Tier A, 8 tienen alerta nuestra (Chillán 14,39 contra 14,4 MW y 7,26 contra
7,26 MW, entre otras). La que falta es Láscar VIIRS 375 del 9-dic 17:54, 14,26 MW: en MIROVA es una fila
`ALERTA_TERMICA_OCR` cuya imagen es `VRP_VERIFICAR.png` (sale de la lectura de un gráfico, no de la tabla), y nuestro
record de esa pasada dice `motivo_vacio: sunglint` con 5,41°, muy bajo el corte de 12°. Probablemente es reflejo y no
volcán, pero la semanal la contará como pérdida. Además hubo 15 alertas diurnas nuestras lejanas (`far`) en 9 volcanes;
sólo una tiene alerta de MIROVA, y las mayores son Isluga 14,63 MW a 23,6 km y Tupungatito 9,7 MW a 11,3 km. El
tablero declara que las lejanas no se publican con «Solo cráter» (`frontend/index.html:2137`); el verificador no
comprobó el nivel de alerta con una de ellas.

## Los hallazgos y su estado

Gravedad del verificador; entre paréntesis, la de Codex. Las líneas son las de `origin/main` `50ad8b8ea`, dadas por
`contar_estado.py` (busca un patrón del código, no se copian a mano).

| ID | Qué | Gravedad | Estado | Dónde |
|---|---|---|---|---|
| R13FAA-102 | un record VIIRS diurno antiguo de cualquier volcán adelanta para todos la frontera del día en la auditoría semanal | 2 (3) | [2026-12-10, S217: CERRADO en VIIRS en #1257; MODIS sin piso a propósito, decisión 8 del acta r14, aprobada el 2026-12-10: LÍMITE] ABIERTA, sin caso hoy; decisión 4 | `scripts/auto_audit_weekly.py:465` |
| R13FAA-103 | la razón de magnitud «por noche» de VIIRS junta día y noche de la misma fecha UTC | 2 (3) | ABIERTA, sin efecto medido; propuesto aceptarla (decisión 6) | `scripts/auto_audit_weekly.py:1135` |
| R13FAA-101 | un ítem roto suelto de LANCE entre legibles se salta sin falla de cobertura | 2 (3) | límite declarado en el código y en una prueba de #1241; decisión 5 | `pipeline/fetch.py:1501` |
| R13FAA-108 | un rebuild fallido en un sync de sólo OCR deja el JSON viejo sin aviso ni reintento | 2 (3, SOSPECHA) | [2026-12-10, S217: CERRADO en #1259] ABIERTA, reproducida sin caso real; arreglo propuesto (decisión 3) | `scripts/sync_mirova_csv.sh:121` |
| R13FAA-106 | ninguna prueba fija el corte de reflejo de 12° | 2 (2) | [2026-12-10, S217: CERRADO en #1256] ABIERTA; arreglo propuesto (decisión 1) | `pipeline/mirova_v750_codigo.py:568` |
| R13FAA-107 | el inventario da 0 pérdidas si el antes y el después son idénticos e inválidos | 1 (2) | [2026-12-10, S217: CERRADO en #1258] ABIERTA; arreglo propuesto (decisión 2) | `scripts/inventario_alertas_reemplazo.py:322` |
| R13FAA-104 | un `data_subdir` absoluto a una carpeta publicada pasa el plan de `reproc-chunked.yml` | 1 (2) | propuesto aceptarlo (decisión 6) | `.github/workflows/reproc-chunked.yml:108` |
| R13FAA-105 | 6 de 28 píxeles de la sombra de San Pedro guardan `fila,col` de la grilla anterior | 1 (2) | conocido (R5FB-102); propuesto aceptarlo (decisión 6) | `pipeline/grillas_mirova.yaml:76` |

## Acta

Aprobada el 2026-12-09. Ninguna decisión toca `pipeline/process_*.py`, `pipeline/store.py` ni
`pipeline/profiles/mirova_equivalent.yaml`: ninguna pide A45. Cada arreglo va en su propio PR con prueba que falla antes
y verificador limpio con mutaciones. Los costos son estimaciones del tamaño del cambio, no mediciones.

| # | Decisión | Recomendación | Propuesta | Responsable, costo, límite y revisión |
|---|---|---|---|---|
| 1 | R13FAA-106 | arreglar | una prueba que fije el corte de reflejo en 12° (`sunglint < 12`): una pasada a 11,9° se rechaza y una a 12,0° no; mata los mutantes de 11 y de 13 | sesión del loop; sólo pruebas, no cambia `pipeline/mirova_v750_codigo.py`; costo: un archivo de prueba chico; el mutante de 11 del verificador sirve de rojo |
| 2 | R13FAA-107 | arreglar (completa la decisión 1 de la ronda 12) | en `pares` de `scripts/inventario_alertas_reemplazo.py`, si el antes y el después son idénticos, validar igual el esquema y salir con 2 si es inválido | sesión del loop; costo: unas tres líneas y una prueba con el caso de `t107/` del verificador |
| 3 | R13FAA-108 | arreglar | que `scripts/sync_mirova_csv.sh` escriba `rebuild_fallo=true` en `GITHUB_OUTPUT` si falla algún rebuild y que el workflow termine en rojo en un paso final, sin dejar de commitear (el mismo patrón de `ocr_bad`, `sync-mirova-csv.yml:185`) | sesión del loop; costo: unas cinco líneas en el script, un paso en el workflow y ampliar `tests/test_sync_mirova_ocr_regenera_s216.py` con el caso de `rep_108`; el corrido rojo avisa y el siguiente sync que cambie el consolidado regenera |
| 4 | R13FAA-102: ¿frontera del día de VIIRS por volcán o global? | global, con piso | mantener una frontera global, pero nunca anterior a la fecha de encendido registrada (`DIA_DESDE` de `scripts/corte_dia_barrido.py`) menos los 7 días que rellena el NRT; lo mismo para MODIS. Un record diurno antiguo deja de mover la frontera y la frontera sigue saliendo de los datos (S155) | Nicolás decide. Costo del piso: unas seis líneas en `scripts/auto_audit_weekly.py` y dos pruebas (los casos de `rep_102` del verificador); antes de mergear, medir la frontera MODIS real: si cae antes de su piso, el piso cambia la semanal de MODIS y se pregunta. Costo de la frontera por volcán y sensor: `es_pasada_diurna_descartada` no recibe el volcán, así que cambia su firma y sus 9 llamadas en 5 scripts (`auto_audit_weekly.py`, `banco_paridad.py`, `clasificacion_referencia.py`, `evaluador_comun.py`, `vigilancia_sombra.py`) y dos archivos de prueba; no lo recomiendo mientras el único camino a la falla sea un reproceso con el día encendido |
| 5 | R13FAA-101: ¿registrar falla ante un ítem roto de LANCE entre legibles? | no; aceptarlo como límite declarado | se mantiene lo que hace hoy `pipeline/fetch.py` (falla sólo si ningún ítem es legible) | Nicolás decide. Registrar falla por un ítem roto suelto dejaría el día abierto mientras ese ítem siga roto en LANCE (fallas de cobertura sin pasada perdida, reintentos cada corrida) y no hay disparador real conocido. La alternativa del verificador (falla sólo si el ítem roto no se puede descartar por no tocar la caja) cuesta una condición más y una prueba. Revisar si alguna vez aparece `LANCE_RESPALDO_ITEM_ILEGIBLE` en el registro del NRT |
| 6 | R13FAA-103, 104 y 105 | aceptar como límites | no se tocan. 103: mismo mecanismo que R5FCD-104, aceptado para MODIS en la ronda 5, sin efecto en el aviso con 60 días reales. 104: el `data_subdir` sale de un perfil versionado y la subida y el merge leen por el nombre del perfil. 105: nadie lee `fila,col` | sin costo; se repiten según la tabla de abajo. 104 se cierra con una condición si se vuelve a tocar la guarda |
| 7 | Láscar VIIRS 375 del 2026-12-09 17:54 (R13FAA-V301): ¿investigar el filtro de reflejo o aceptarlo como diferencia con MIROVA? | investigar en sólo lectura, sin tocar el filtro | el corte de 12° es la línea literal del código de MIROVA; lo que hay que saber es (a) si la fila de MIROVA es de esa misma pasada (es OCR con `VRP_VERIFICAR`, no de la tabla; A109) y (b) qué ángulo de reflejo da la fórmula de MIROVA con los ángulos de ese gránulo. Si es reflejo, se juzga en la semanal como diferencia declarada y no como pérdida; si nuestro ángulo no calza con el de MIROVA, es un hallazgo del port (D36) y va a Nicolás | sesión del loop; costo: leer el gránulo de esa pasada y el `.m`; sin cambio de código ni de datos |
| 8 | Alertas diurnas lejanas sin MIROVA (Isluga 14,63 MW a 23,6 km, Tupungatito 9,7 MW a 11,3 km) | comprobar en sólo lectura | confirmar en el tablero que una alerta `far` de día no sube el nivel del volcán con «Solo cráter», como declara `frontend/index.html:2137` | sesión del loop; costo: una lectura en el navegador; si sube el nivel, es hallazgo nuevo y va a Nicolás |
| 9 | Ronda 13 | terminarla | terminada al aprobar estas decisiones | Nicolás |

## Qué obliga a repetir parte de esta ronda

| Cambio futuro | Repetir |
|---|---|
| Reprocesar una ventana anterior al encendido del día con el día encendido, o cambiar cómo se calcula la frontera del día | R13FAA-102: `rep_102.txt` y `m102_real.txt` del verificador |
| Que la semanal decida algo por noche de VIIRS o cambie la clave `(volcán, sensor, fecha)` | R13FAA-103: `m103b_real.txt` |
| Cambiar cómo se leen los ítems de LANCE o cuándo el respaldo registra falla | R13FAA-101: la prueba `test_un_item_legible_entre_ilegibles_entra_y_no_deja_falla` y el caso de CMR congelado de R9FW-102 |
| Cambiar cuándo `sync_mirova_csv.sh` regenera los JSON o cómo trata un rebuild fallido | R13FAA-108: `rep_108.txt` |
| Cambiar el corte de reflejo o la detección de día | R13FAA-106: el mutante de 11° (`pytest_mutante_glint11.txt`) y las 13 pasadas rechazadas por reflejo |
| Cambiar cómo el inventario lee el antes o el después | R13FAA-107 y R12FZ-101 y 112: `t107/` del verificador y `rep_101_112.py` de la ronda 12 |
| Agregar perfiles con `data_subdir` fuera de `data/` o cambiar qué carpeta sube `reproc-chunked.yml` | R13FAA-104: la guarda y el paso «Guardar el trozo» |
