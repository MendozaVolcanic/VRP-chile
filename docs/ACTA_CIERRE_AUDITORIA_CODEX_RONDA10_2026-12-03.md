# Acta de la auditoría externa con Codex, ronda 10

Aprobada por Nicolás Mendoza el 2026-12-03, en el chat de la sesión S210 («Sí, apruébala»). Escrita por S210 el
2026-12-03 a partir del pase ciego y la confrontación de Codex del frente X y de su verificador Claude de contexto
limpio. La ronda 10 tuvo un solo frente y no hizo cierre informado aparte: esta acta lo reemplaza. Las decisiones de la
tabla «Acta», que eran propuestas, quedan aprobadas con ella; la decisión 3 la hace #1182.

## Por qué existe este documento

VRP Chile no tiene un operador mirando cada pasada: confía en que, si algo deja de funcionar o se aparta de MIROVA, una
vigilancia lo diga (un issue, un aviso del workflow, una marca en el tablero). Si una vigilancia sale verde sin haber
mirado nada, o descarta para siempre un caso que después cambió, el sistema queda ciego con cara de sano. La ronda 9
buscó las pasadas que se pierden en silencio; la ronda 10 preguntó lo complementario: **quién avisa cuando algo falla, y
en qué casos calla**. El **frente X** revisó la sombra de los 34 volcanes fuera del NRT (`sombra-34.yml`,
`scripts/ventana_sombra.py`, `data/sombra_34/`, `data/historia_34/`), las vigilancias contra MIROVA y contra la guardia K
(`scripts/vigilancia_sombra.py`, `vigilancia_guardia_modis.py`, `vigilancia_guardia_viirs.py`, `auto_audit_weekly.py`,
`vigilar_plataformas.py` y sus workflows) con sus listas de casos juzgados o aceptados, y la referencia de MIROVA que
leen.

## Qué se cerró y sobre qué

| Qué | Valor |
|---|---|
| Copia auditada | main `c63288102` (v1.148, con #1179 y #1180) |
| Registro | 625 filas (12 del frente X-r10), `D:\codex-vrp\_salida\ronda10\hallazgos_verificados.csv` (fuera del repo) |
| Veredicto | `D:\codex-vrp\_salida\ronda10\fx_r10_verificacion\VEREDICTO.md`: 11 CONFIRMADO, 0 EN PARTE, 0 REFUTADO, 1 hallazgo propio |
| Decisión de lanzarla | traspaso S210 aprobado por Nicolás («continua con todo», 2026-12-03), candidatos R9FW-109 y R8FU-106 |

## Conteo (gravedad del verificador)

| Frente | Gravedad 3 o más | Gravedad 2 | Gravedad 1 |
|---|---|---|---|
| X, vigilancias que callan | 0 | 6 | 6 |

## Lo que decide la ronda

**Hoy ninguna vigilancia calló una alerta de MIROVA ni un día perdido de la sombra.** El pase ciego de Codex puso tres
hallazgos en gravedad 5; su propia confrontación y el verificador los bajaron a 2, porque los mecanismos existen en el
código pero ninguno tapó algo real:

- **Juzgadas y pérdidas aceptadas** (R10FX-101 y 105, un solo defecto, el mismo R8FU-106 abierto desde la ronda 8): la
  clave es volcán, sensor y minuto, sin el VRP ni el tipo juzgados, así que una relectura de MIROVA que suba esa pasada
  de 1 a 50 MW seguiría juzgada. Las cinco juzgadas y las cinco aceptadas reales tienen hoy en la referencia el mismo VRP
  que dice su decisión (por ejemplo, Chillán MODIS 10,26, 3,46 y 8 MW según el OCR).
- **Sombra de los 34** (R10FX-102): la vigilancia mira frescura, no días ni sensores. En los datos, del 2026-11-03 al
  2026-12-02 no falta ningún día por volcán y familia de sensor en los 32 volcanes activos; por plataforma faltan 17
  volcán-día de Aqua, todos entre 18 y 22 °S, donde los vecinos que sí tienen record se ven a 60 a 65° de cenit (hueco de
  órbita, no de proceso), y 33 de Terra, que son su cese del 2026-12-01.
- **Sobrepublicación compartida con K** (R10FX-106): ninguna capa la alarma, por diseño. En los datos, MODIS 0, VIIRS 750
  0 y VIIRS 375 2 casos, y los dos (Lastarria, 2026-11-12 05:30 y 2026-11-20 06:24) son alertas de MIROVA de 0,04 y
  0,05 MW (R10FX-111 y R10FX-V201): con la lectura A son aciertos.
- **Chillán, 2026-12-01 02:05, 29,42 MW** (la pasada de #1173): la guardia MODIS del 2-dic salió VERDE pero la listó
  aparte, y esa lista abre su propio issue (`vigilancia-guardia-modis.yml`). Lo abrió: #1173, el 2026-12-02 17:51 UTC
  (el verificador lo dejó SIN DATO por no tener red; lo comprobó S210 con `gh issue view 1173`).

## Las gravedades 2 y su estado

| ID | Qué | Estado | Dónde |
|---|---|---|---|
| R10FX-101 = R10FX-105 (R8FU-106) | una juzgada o una pérdida aceptada no caduca si cambia la fila de MIROVA, la versión o el detector | [2026-12-08, S215: CERRADO en #1184 (ff857622e, c51aece3a), decisión 1] ABIERTA; arreglo propuesto (decisión 1) | `scripts/vigilancia_sombra.py`, `vigilancia_guardia_modis.py`, `vigilancia_guardia_viirs.py`, `auto_audit_weekly.py` |
| R10FX-102 | la frescura de los 34 no comprueba días ni sensores | [2026-12-08, S215: EN PARTE: #1204 (6f15fbbe5, F-801) mide la hora de la pasada por familia de sensor y #1215 barre los huecos de la sombra; la vigilancia sigue sin censo de días] ABIERTA, límite conocido (F11-103, F6-116, R9FW-109) | `vigilancia-sombra-34.yml`, `scripts/ventana_sombra.py` |
| R10FX-106 | la sobrepublicación compartida con K no alarma | ABIERTA, regla diferencial declarada | `vigilancia_guardia_*.py`, `auto_audit_weekly.py` |
| R10FX-107 | la guardia puede quedar verde sin un par posterior al encendido | ABIERTA, latente (hay pares reales en los tres sensores) | `vigilancia_guardia_*.py` |
| R10FX-108 | una referencia parcial por volcán pasa las guardas de frescura | [2026-12-08, S215: CERRADO en #1186 (b30e86329, f593ba129), decisión 2] ABIERTA, latente; arreglo: frescura por volcán y sensor | vigilancias contra MIROVA |

Gravedad 1, sin acción propuesta: R10FX-103 (el aviso preventivo del token, con un token ausente el NRT y la sombra ya
salen rojos), R10FX-104 (OSF sin logs se lee sin novedades; vigilancia científica, no de alertas), R10FX-109 (guardia y
semanal resuelven distinto tabla contra OCR; la guardia es la más sensible, el riesgo es una alarma de más, F7-305),
R10FX-110 (las pruebas dejan pasar 11 a 59 h de frescura; decisión 3), R10FX-111 y R10FX-V201 (aciertos con lectura A).

## Acta

| # | Decisión | Propuesta | Responsable, costo, límite y revisión |
|---|---|---|---|
| 1 | R10FX-101 y 105 (R8FU-106) | guardar en cada juzgada y pérdida aceptada el VRP y el tipo de MIROVA juzgados, y reabrirla si la fila de hoy los supera (o cambia de tipo) | sesión del loop; prueba que falle antes, verificador limpio con mutaciones; costo: una columna más en cada lista; las juzgadas viejas sin VRP se completan con el valor de hoy (que es el juzgado, medido en esta ronda) |
| 2 | R10FX-108 | frescura de la referencia por volcán y sensor, no global | sesión del loop, junto con la decisión 1 si cabe; si no, deuda declarada |
| 3 | R10FX-110 | prueba que fije la ventana de frescura de la vigilancia (cae con 49 h) | sesión del loop; sólo pruebas |
| 4 | R10FX-102, 106, 107 y las de gravedad 1 | deuda declarada; R10FX-102 se revisa junto con R9FW-109 si la sombra salta un día | próxima ronda que toque las vigilancias |
| 5 | Ronda 10 | terminada al aprobar estas decisiones | Nicolás aprueba |

## Qué obliga a repetir parte de esta ronda

| Cambio futuro | Repetir |
|---|---|
| Una juzgada o una pérdida aceptada nueva | comprobar que su VRP y su tipo coinciden con la referencia del día (instrumento del verificador, `v_juzgadas*`) |
| Cambiar una vigilancia, su referencia o su ventana | pregunta 1 del frente X: el caso malo debe dar rojo con el script real |
| Cambiar la ventana o el workflow de la sombra | pregunta 3 del frente X (censo de días por volcán y plataforma) |
