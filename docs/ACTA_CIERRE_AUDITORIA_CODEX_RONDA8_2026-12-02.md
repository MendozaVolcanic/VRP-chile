# Acta de cierre de la auditoría externa con Codex, ronda 8

Aprobada por Nicolás Mendoza el 2026-12-02. Escrita por S209 el
2026-12-02 a partir del cierre informado de Codex y de su verificador Claude de contexto limpio; las decisiones de la
tabla «Acta», que eran propuestas, quedan aprobadas con ella. La ronda 8 queda terminada. La decisión 3 (política
R8FU-103) sigue abierta: el acta la deja para decidir aparte. [2026-12-08, S215: decidida el 2026-12-03, «Conservadora», y hecha en #1185]

## Por qué existe este documento

La ronda 8 (2026-12-01 y 2026-12-02) revisó dos frentes que el acta de la ronda 7
(`docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA7_2026-12-01.md`) no cubría:

- **V**, la vía «código MIROVA» en MODIS de día: K1, 15 sigma, pisos, corte de reflejo bajo 12°, fusión de las bandas
  22 y 21. Nació de #1166: de día, MODIS perdía alertas de Chillán que MIROVA publicaba.
- **U**, qué le pasa a una pasada ya publicada cuando llega la versión definitiva de su gránulo. NASA entrega primero el
  NRT y días después el Standard, y `pipeline/store.py` (`append_record`) reemplaza el record sin que nadie lo pida.

Cada frente tuvo pase ciego de Codex, confrontación con las rondas anteriores y un verificador Claude de contexto
limpio; el cierre informado de Codex tuvo el suyo. Como las actas anteriores: **cerrada con límites explícitos**, no
«todo está bien».

## Qué se cerró y sobre qué

| Qué | Valor |
|---|---|
| Copias auditadas | main `1d4cb57a4` (v1.136) para los frentes; `d72cb2867` (v1.141) para el cierre |
| Registro de hallazgos verificados | 599 filas (64 de la ronda 8: 19 del frente V, 20 del U y 25 del cierre), `D:\codex-vrp\_salida\ronda8\hallazgos_verificados.csv` (fuera del repo) |
| Veredictos | `D:\codex-vrp\_salida\ronda8\fv_r8_verificacion\`, `fu_r8_verificacion\`, `cierre_verificacion\` (`VEREDICTO.md`) |
| Cierre de Codex | `D:\codex-vrp\_salida\ronda8\cierre\INFORME.md` (terminado 2026-12-02 18:56 UTC) |
| Decisión de lanzarla | Nicolás, 2026-12-01: usar el cupo de Codex para seguir auditando |

Los archivos de `D:\codex-vrp\` están fuera del repo a propósito. Si se pierden, esta acta y la ficha conservan lo
decidido, no la evidencia.

## Conteo del registro (gravedad del verificador)

| Frente | Gravedad 3 | Gravedad 2 | Gravedad 1 |
|---|---|---|---|
| V, MODIS de día | 0 | 10 | 9 |
| U, reemplazo NRT por Standard | 3 (101, 103, 105) | 8 | 9 |
| Cierre (R8C-101 a 125) | 0 | 20 | 5 |

El verificador del cierre rebajó las tres de gravedad 3 del frente U a 2. R8FU-101 es latente y no ocurrió en lo
visible. R8FU-103 es una decisión de política: 2 casos de 1.391. Para R8FU-105, la versión sustituida queda en la
historia de git, commit por commit. **Ninguna afirmación de gravedad 3 o más queda en pie.**

## Lo que decide el cierre

**Frente V: el código de día de la vía es el del `.m` de MIROVA.** Con la lectura A (alerta de MIROVA = fila
ALERTA_TERMICA con VRP mayor que 0), MODIS de día desde el 31-oct da 12 coincidencias, 3 pérdidas y 3 publicaciones de
más, todas en Chillán y al borde del umbral. Las tres pérdidas ya están juzgadas por Nicolás: la del 30-nov 20:50 con
#1168, y las del 13-nov y 29-nov con #1163. Las «diez» del ciego eran tres, porque contaba filas FALSO_POSITIVO.
Ningún defecto de código calla o inventa una alerta de hoy. El K1 diurno (-0,5 del `.m` de VIIRS 750 contra -0,6 de la
Tabla 1 de MODIS) y el corte de reflejo de 12° quedaron declarados en D36 con #1168.

**Frente U: el reemplazo automático cambia lo publicado mirando sólo la etiqueta de versión.** El verificador del
cierre lo reprodujo con el `append_record` real. Una alerta NRT de la vía se borra cuando llega un Standard sin medir
(R8FU-101), y un NRT de la vía baja a un Standard calculado con K (R8FU-114). En las 1.391 transiciones de noviembre
ninguna de las dos ocurrió. El punto ciego del insumo (reescrituras del mismo día) quedó acotado en 19 escenas sin
medir: ninguna es alerta de MIROVA (R8C-V201). Lo que sí ocurrió (R8FU-103): con el Standard aparecieron dos alertas
donde MIROVA dice RUTINA, Láscar con 0,246 MW y Chillán con 16,45 MW de día.

**El arreglo mínimo de `store.py`.** Rehúsa el reemplazo cuando borraría una alerta medida con una escena no medida o
cuando bajaría de la vía a K. Codex y el verificador lo escribieron por separado y salió lógicamente idéntico. Sus
pruebas fallan hoy y pasan con él, las 476 pruebas de las 34 rutas que llaman `append_record` pasan con los dos stores,
y ninguna de las 1.391 transiciones reales habría cambiado. Lo que cuesta (R8C-122, gravedad 1): un NRT de la vía sin
medir, seguido sólo de un Standard K, queda pegado hasta que llegue un Standard de la vía o un reproceso con overwrite.
En noviembre ocurrió 0 veces, porque no hay ningún record K en `data/mirova_equivalent`. Sin el arreglo es peor: el
Standard K entra y bloquea al Standard de la vía que llegue después. El verificador pide dos cambios: aplicarlo desde el
diff (el archivo de Codex trae CRLF y reescribiría las 751 líneas) con un mensaje que diga la causa en vez de «(...)»,
y llevar sus pruebas a `tests/`. Tocar `store.py` es A45.

## Las gravedades 2 o más y su estado

| ID | Qué | Estado | Dónde |
|---|---|---|---|
| R8FU-101 = R8C-111 | un Standard no medido borra una alerta NRT | CORREGIDA: #1177 (A45, sí de Nicolás del 2026-12-02, tag `pre-s209-store-r8fu101`) | `pipeline/store.py`, `append_record`; `tests/test_store_reemplazo_r8fu101_s209.py` (12 de 24 fallan con el store anterior; 7 de 7 mutaciones mueren) |
| R8FU-114 = R8C-118 | el reemplazo pasa un record de la vía a K | CORREGIDA: #1177 | idem |
| R8FU-102 = R8C-112 | el Standard que anuló una alerta queda fijo | [2026-12-08, S215: CERRADO por #1177 (bb0517770) y #1185 (f45a779db): un Standard ya no puede anular una alerta NRT medida (el no medido lo rehúsa #1177; el medido que la da vuelta, #1185); sólo un overwrite lo hace. Lo que ahora queda fijo es la alerta NRT, aceptado como R8C-122 (decisión 2)] ABIERTA, misma raíz; se repara con overwrite | idem |
| R8FU-103 = R8C-113 | alertas que nacen con el Standard donde MIROVA dice RUTINA | [2026-12-08, S215: CERRADO en #1185 (f45a779db): Nicolás eligió la opción conservadora el 2026-12-03; el Standard que da vuelta la alerta queda en `standard_alternativo`. Los 2 casos anteriores quedan publicados y declarados (acta de la ronda 11, decisión 3); #1197 extendió la regla al cráter (R11FY-102)] ABIERTA, decisión de política de Nicolás | acta, decisión 3 |
| R8FU-105 = R8C-114 | el JSON no guarda la versión sustituida | **[2026-12-07, S215: revisión hecha (decisión 13 del acta S213). ACEPTADA COMO LÍMITE, sin código: git conserva 5.211 de 5.211 versiones sustituidas y, con la opción conservadora, ninguna cambia una alerta; se reabre si se reescribe la historia del repo. Ver la decisión 4]** Texto anterior: [2026-12-06, auditoría S213 E-707: el disparador de la revisión ya ocurrió y la revisión no está hecha; ver la decisión 4] ABIERTA, límite: git la conserva | acta, decisión 4 |
| R8FU-106 = R8C-115 | una juzgada queda pegada aunque cambie la versión | [2026-12-08, S215: CERRADO en #1184 (ff857622e, c51aece3a): cada juzgada guarda el VRP y el tipo de MIROVA juzgados y vuelve a avisar si la referencia los supera (R10FX-101 y 105, acta de la ronda 10)] ABIERTA sin dueño (3 de 4 juzgadas cambiaron de versión después del juicio) | `scripts/vigilancia_guardia_modis.py:284-289` |
| R8FU-109 = R8C-116 | la primera aparición del record antecede a la primera alerta | ABIERTA, semántica declarada | `pipeline/store.py` |
| R8FU-111 = R8C-117 | dos mutaciones de identidad sobreviven las pruebas | [2026-12-06: CERRADA. #1177 mató sólo la clave sin sensor (M1); el reemplazo NRT sobre NRT (M4) siguió vivo en 20 archivos de prueba (auditoría S213, E-703, confirmado por su verificador) y lo mató #1202 (`tests/test_store_nrt_sobre_nrt_r8fu111_s214.py`)] ABIERTA, se cierra con las pruebas del arreglo | `tests/` |
| R8FU-117 = R8C-119 | la aparición de 16,45 MW no cuenta como publicación falsa | ABIERTA, métrica por noche declarada | `scripts/banco_paridad.py:349` |
| R8FU-118 = R8C-120 | la lección S12 minimiza el cambio de producto | [2026-12-15, S228: CERRADO en #1366: nota fechada en la lección L12.1] ABIERTA, documental | `tasks/lessons.md:426-428` |
| R8FV-103 = R8C-101 | «diez» pérdidas diurnas | CORREGIDA EN LA LECTURA: son tres, juzgadas | #1163, #1168 |
| R8FV-109, V201 = R8C-104, 109 | K1 diurno -0,5 contra -0,6 | DECLARADA | D36 (`docs/MIROVA_DIVERGENCES.md`), #1168 |
| R8FV-V202 = R8C-110 | MIROVA publica calor que la vía anula por reflejo | DECLARADA, hoy sin alertas perdidas | D36 |
| R8FV-104, 108, 110, 112, 113, 115 = R8C-102, 103, 105, 106, 107, 108 | saturación no localizable, fusión de bandas, MIR perdida, referencia 0 MW, mutantes diurnos, magnitud 5,88 veces | [2026-12-09, S216: R8FV-113 CERRADO en #1238 (ecbdda706, 71e8c1640): una prueba fija los números del detector de día y de noche. R8FV-110 CERRADO en #1250 (32078b03b, 0b6a7c026): el tablero rotula «Cráter no medido», la vía no cambia. Los otros cuatro siguen como en `docs/ESTADO_HALLAZGOS_CODEX.md`] ABIERTAS sin dueño, gravedad 2, sin alerta perdida hoy | veredicto del frente V |

Hallazgos nuevos del verificador del cierre, todos de gravedad 1:
- **R8C-V201:** acota el punto ciego del insumo diario.
- **R8C-V202:** quedar pegado ya ocurre hoy sin el arreglo. 20 NRT MODIS Aqua del 2026-11-23 quedaron fuera de la
  ventana del cron sin su Standard.
- **R8C-V203:** el CRLF del parche y su mensaje literal «(...)».

## Acta (aprobada el 2026-12-02)

| # | Decisión | Propuesta | Responsable, costo, límite y revisión |
|---|---|---|---|
| 1 | Arreglo mínimo de `store.py` (R8FU-101 y 114) | **hecho**: #1177, aprobado por Nicolás el 2026-12-02, con los dos cambios del verificador, tag defensivo y verificador limpio APROBAR (sus H1 y H2 arreglados) | revisar en el primer log con `REHUSADO` |
| 2 | R8C-122 y su gemelo | **aceptar** como expectativa aprobada: un NRT de la vía sin medir seguido sólo de un Standard K, y una alerta NRT (aunque fuera falsa) seguida sólo de un Standard no medido, quedan hasta un Standard medido de la vía o un overwrite; el aviso `REHUSADO` se repite en cada corrida mientras la fecha siga en la ventana | 0 casos en noviembre; revisar si aparece un record K en `data/mirova_equivalent` o un `REHUSADO` en el log |
| 3 | R8FU-103 (el Standard cambia la alerta que MIROVA vio en el NRT) | [2026-12-08, S215: decidida, opción conservadora (Nicolás, 2026-12-03), hecha en #1185] decidir aparte. Opción conservadora: mantener lo publicado del NRT y guardar el Standard como versión alternativa | Nicolás; 2 casos de 1.391 en noviembre |
| 4 | R8FU-105 (versión sustituida) | aceptar como límite: la historia de git conserva cada versión | revisar si se decide la opción conservadora de la decisión 3 [2026-12-06, auditoría S213 E-707, confirmado por su verificador: se decidió (Nicolás, 2026-12-03, opción conservadora, #1185) y la revisión no se registró. No es trivial: con esa opción `store.py` guarda `standard_alternativo` sólo cuando el Standard da vuelta la alerta o su publicación en el cráter (#1197); una corrección de valor que no la da vuelta sigue reemplazando sin guardar la versión sustituida, así que el límite sigue vigente en ese caso. La revisión es la decisión 13 del acta `docs/ACTA_AUDITORIA_S213_2026-12-06.md` (rama `loop/activo`)] [2026-12-07, S215, decisión 13 del acta S213: **revisión hecha; el límite se mantiene y no hace falta código.** Medido sobre `origin/main` deb309ddb con `experiments/_s215_r8fu105/medir_version_sustituida.py` (salida `medir_version_sustituida_salida.txt`, al lado), en los records cuya primera aparición cae del 2026-11-12 al 2026-12-06, 11 principales y 42 de la sombra. (1) **Git las conserva todas**: 5.211 records tuvieron una versión anterior que el JSON ya no guarda, y git la tiene en 5.211 de 5.211, en un commit entre la primera aparición y el reemplazo (5.154 eran NRT reemplazadas por el Standard y 57 versiones previas a un reproceso). El instrumento puede dar otra cosa: buscando sólo en commits anteriores a la primera aparición da 84 de 84 sin commit (`control_negativo_salida.txt`). (2) **Con la opción conservadora lo sustituido ya no cambia ninguna alerta ni su publicación en el cráter** (#1185, #1197): en la ventana hubo 1 volteo, Chillán MODIS Aqua 2026-11-28 21:10, anterior a #1185 (uno de los 2 casos que ese PR dejó publicados). (3) **Lo que el operador deja de ver en el JSON es la potencia NRT en las correcciones de valor**: de 334 alertas publicadas en el cráter que cambiaron al llegar el Standard, 14 cambiaron más de 1 %, 1 más de 10 % (Chillán MODIS Aqua 2026-11-27 08:35, 23,40 a 20,06 MW) y ninguna más de 25 %; las 14 son MODIS de Chillán. Sólo importa al comparar la potencia con la de MIROVA, que publica el NRT; la alerta que ve el operador es la misma. `standard_alternativo` tampoco se muestra en el tablero (ningún archivo de `frontend/` lo lee): queda para auditoría, como la historia de git. **Nuevo disparador de revisión**: si se reescribe la historia del repo (decisión 11 del acta S213, a medir en 3 meses), git deja de conservar las versiones sustituidas y R8FU-105 se reabre. Primeras apariciones anteriores al 2026-11-12: no medidas, SIN DATO] |
| 5 | R8FU-106, 111, 118 | 111 se cierra con las pruebas de la decisión 1; 118 se corrige en `tasks/lessons.md` en el mismo PR; 106 queda como deuda de la guardia (juzgar por versión) [2026-12-06: las pruebas de la decisión 1 (#1177) cerraron 111 sólo a medias; la otra mitad la cerró #1202 (E-703 de la auditoría S213). 118 no se corrigió: `tasks/lessons.md` no cambia en main desde el 2026-04-14 (`git log -1 -- tasks/lessons.md`: `0108852aa`; hallazgo B-412 de la auditoría S213, sin verificador)] | sesión del loop |
| 6 | Frente V (gravedad 2) | aceptarlas como deuda declarada: ninguna calla o inventa una alerta de hoy; un cambio de K1 diurno sólo con A/B (A45) | revisar con la próxima pérdida diurna |
| 7 | R8C-V202 (20 NRT del 23-nov sin Standard) | aceptar: lo publicado es el NRT, que es lo que leyó MIROVA | revisar con la decisión 3 |
| 8 | Ronda 8 | **terminada** al aprobar estas decisiones | Nicolás aprueba |

## Qué obliga a repetir parte de esta ronda

| Cambio futuro | Repetir |
|---|---|
| Aplicar el arreglo de `store.py` o cambiar `append_record` | frente U: las 35 rutas que llaman `append_record`, los sintéticos de 101, 102 y 114 y el cruce con las transiciones reales |
| Cambiar K1, pisos, sigma o el corte de reflejo de MODIS de día | frente V: las pasadas diurnas desde el 31-oct contra la lectura A de MIROVA |
| Decidir la opción conservadora de R8FU-103 | frente U, preguntas 1, 4 y 5 (qué se publica, quién se entera, primera aparición) |
