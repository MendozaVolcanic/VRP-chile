# Acta de la auditoría externa con Codex, ronda 11

Aprobada por Nicolás Mendoza el 2026-12-06, en el chat de la sesión S212 («Sí, apruébala»). Escrita por S212 el
2026-12-06 a partir del pase ciego y la confrontación de Codex del frente Y y de su verificador Claude de contexto
limpio. Como la ronda 10, la ronda 11 tuvo un solo frente y no hizo cierre informado aparte: esta acta lo reemplaza.
Las decisiones de la tabla «Acta», que eran propuestas, quedan aprobadas con ella; la decisión 2 la hizo #1194
(v1.158) y la 1 espera el sí de Nicolás a A45. [2026-12-08, S215: la decisión 1 la hizo #1197]

## Por qué existe este documento

Entre el 1 y el 3 de diciembre entraron a `main` ocho arreglos que nacieron de las rondas 8 a 10: qué versión de una
pasada queda publicada cuando llega la definitiva de NASA (el Standard), cómo se completa una pasada con LANCE cuando el
catálogo CMR se congela, cuándo un 401 de NASA bota la corrida, cómo se lleva la cuenta de las pasadas que MIROVA
publicó y nosotros no medimos, cuándo caduca una pasada ya juzgada, la frescura de la referencia por volcán y sensor, y el
cese de Terra. Un arreglo puede cerrar el caso que lo motivó y abrir otro al lado. El **frente Y** preguntó, sobre el
código ya arreglado, **qué cubre de verdad cada arreglo y qué puede romperse por su culpa**.

## Qué se cerró y sobre qué

| Qué | Valor |
|---|---|
| Copia auditada | main `d449a3f52` (v1.154, con #1186) |
| Registro | 9 hallazgos del auditor (R11FY-101 a 109) más 2 del verificador (R11FY-V201 y V202), `D:\codex-vrp\_salida\ronda11\fy_r11\hallazgos.csv` (fuera del repo) |
| Informe del auditor | `D:\codex-vrp\_salida\ronda11\fy_r11\INFORME.md` (GPT-6, agente Codex, sin red) |
| Veredicto | `D:\codex-vrp\_salida\ronda11\fy_r11_verificacion\VEREDICTO.md`: 7 CONFIRMADO, 2 EN PARTE, 0 REFUTADO, 2 hallazgos propios |
| Medición posterior | `D:\vrp-trabajo\temporales\s211\volteo_visible.py` y su salida `volteo_visible.txt` (S211, sobre los JSON publicados) |

## Conteo (gravedad del verificador)

| Frente | Gravedad 3 o más | Gravedad 2 | Gravedad 1 |
|---|---|---|---|
| Y, lo que rompen los arreglos | 1 | 2 | 8 |

## Lo que decide la ronda

**Ningún arreglo hizo perder ni inventó una alerta real.** Los nueve mecanismos del auditor existen en el código y las
líneas que cita dicen lo que afirma; ninguno tiene un caso real demostrado. Cinco de los ocho arreglos quedan verificados
tal como se declararon (a1, b1, d1, d2 y el cese de Terra); tres cubren menos de lo que su nombre sugiere:

- **Qué queda publicado cuando llega el Standard** (a2, R11FY-102, gravedad 3; el auditor puso 5). Desde #1185 (v1.152),
  si el Standard da vuelta la alerta del NRT se mantiene lo que MIROVA vio y el Standard queda guardado aparte
  (`standard_alternativo`). La regla mira si hay alerta, no dónde está. El tablero publica la alerta sólo si su foco cae
  en el radio del cráter; si el Standard mueve el foco de dentro a fuera de ese radio (o al revés), lo visible cambia sin
  que la regla se active. El calor no se pierde: queda como anomalía lejana. **Medido en S211:** en 1.749 pares NRT y
  Standard de la misma pasada (12-nov a 3-dic), 263 con alerta en las dos versiones, ninguna alerta se movió más de
  0,5 km y ninguna cruzó el radio. El único volteo del período es Chillán 2026-11-28 21:10, que es el caso de R8FU-103
  de abajo. Es latente: hoy no ha pasado.
- **La cuenta de pasadas no medidas** (c, R11FY-103 y R11FY-V201, gravedad 2). En `scripts/cobertura_publicada.py`, el
  aviso «MIROVA publicó esta pasada y nosotros no la medimos» puede borrarse sin que la pasada se haya medido: una
  segunda corrida parcial reemplaza la lista en vez de sumarla (103), o una corrida limpia cuyo catálogo no lista la
  pasada la borra y cierra el día (V201). Se borra un aviso, no una medición; el aviso vuelve cuando el catálogo vuelve a
  listar la pasada. Ocurrencia real: SIN DATO (los 11 archivos de cobertura están hoy sin pendientes).
- **El 401 tolerado** (b2, R11FY-101, gravedad 1; el auditor puso 3). Un archivo ya en disco cuenta como éxito del
  servidor y avala un 401 posterior. No ocurre en el NRT: `scripts/run_pipeline.py` borra la carpeta del día al
  terminar, salvo con `VRP_CONSERVAR_GRANULOS=1`, que ningún workflow pone.

## Los dos casos publicados de R8FU-103 (se dejan y se declaran)

#1185 (v1.152) hizo que, desde su merge, el Standard no dé vuelta una alerta que MIROVA vio en el NRT. Antes de eso,
dos pasadas de noviembre ya habían quedado publicadas con la alerta nacida del Standard. **Nicolás decidió en S211
dejarlas y declararlas** (no se reescribe la historia publicada). Comprobado hoy sobre `origin/main` y sobre el
consolidado de Mirova-v1:

| Volcán | Pasada (UTC) | Sensor | Publicado por VRP Chile | MIROVA |
|---|---|---|---|---|
| Láscar | 2026-11-08 08:00 | MODIS Aqua, noche | 0,246 MW, Standard, cráter | RUTINA, 0,0 MW |
| Nevados de Chillán | 2026-11-28 21:10 | MODIS Aqua, día | 16,45 MW, Standard, cráter | RUTINA, 0,0 MW |

En las dos el Standard vio un píxel caliente en el cráter que el NRT no vio. Son detecciones nuestras, no de MIROVA, y
cuentan como sobrepublicación en cualquier comparación con MIROVA de esas fechas.

## Las gravedades 2 o más y su estado

| ID | Qué | Estado | Dónde |
|---|---|---|---|
| R11FY-102 | el Standard puede dar vuelta lo visible (foco dentro o fuera del radio) sin activar `standard_alternativo` | [2026-12-08, S215: CERRADO en #1197 (5c6d0fd7f): `append_record` compara también si la alerta se publica en el cráter (`_publica_en_crater`); prueba `tests/test_store_r11fy102_foco_crater_s213.py`] ABIERTA, latente (0 de 263); arreglo propuesto de una condición (decisión 1, A45) | `pipeline/store.py`, comparación de alerta en `append_record` |
| R11FY-103 | una segunda corrida parcial borra una pasada pendiente que no midió | CERRADA en #1194 (v1.158, 2026-12-06) | `scripts/cobertura_publicada.py`, `pipeline/fetch.py` |
| R11FY-V201 | una corrida limpia cuyo catálogo no lista la pasada pendiente la borra y cierra el día | CERRADA en #1194 (v1.158) | `scripts/cobertura_publicada.py` |

Gravedad 1, sin acción propuesta: R11FY-101 (el 401 avalado por caché, no alcanzable en el NRT), R11FY-104 (un record
inválido salda la deuda de cobertura, pero el tablero rotula aparte la escena sin datos), R11FY-105
(`standard_alternativo` sin consumidor propio; 0 de 75.860 records lo tienen hoy y la corrida imprime REHUSADO),
R11FY-106 (LANCE confía la fecha de cada ítem al servidor; falta de validación, ocurrencia SIN DATO), R11FY-107 (fuera
de la ventana NRT el barrido no reconsidera un Standard; ya aceptado en el acta de la ronda 8, decisión 7), R11FY-108
(las pruebas dejan renombrar la clave diagnóstica del alternativo), R11FY-109 (el insumo histórico no guarda la
posición; se regenera desde git) y R11FY-V202 (un NRT medido sin alerta se reemplaza por un Standard no medido: la
pasada pasa de «medida, sin anomalía» a «escena sin datos»; SIN DATO).

## Acta

| # | Decisión | Propuesta | Responsable, costo, límite y revisión |
|---|---|---|---|
| 1 | R11FY-102 | comparar también si la alerta es de cráter (`distance_class == "summit"`): si el Standard cambia lo visible, se mantiene el NRT y el Standard queda en `standard_alternativo`, guardando además su clase y su distancia | Nicolás da el sí (A45, tag defensivo `pre-s212-store-r11fy102`); la sesión del loop lo hace con prueba que falle antes y verificador limpio; costo: una condición en `store.py`; si sale R11FY-V202 en el mismo cambio, mejor |
| 2 | R11FY-103 y V201 | si la búsqueda de la corrida no respondió bien, sumar las pasadas pendientes anteriores en vez de reemplazarlas; y no borrar una pasada pendiente que el catálogo de la corrida no ofreció | sesión del loop; prueba que falle antes, verificador limpio con mutaciones; sin A45. **Hecho en #1194 (v1.158)**: cada búsqueda anota lo que ofreció el catálogo; el verificador limpio encontró además que una falla sin minuto (geolocalización ausente de toda la plataforma) se tragaba una pendiente, y eso también quedó cerrado |
| 3 | Los dos casos de R8FU-103 | se dejan publicados y quedan declarados en esta acta | ya decidido por Nicolás (S211) |
| 4 | Gravedad 1 | deuda declarada | próxima ronda que toque `store.py`, la descarga o la cobertura |
| 5 | Ronda 11 | terminada al aprobar estas decisiones | aprobada por Nicolás el 2026-12-06 |

## Qué obliga a repetir parte de esta ronda

| Cambio futuro | Repetir |
|---|---|
| Cambiar qué decide la publicación en el tablero (`mirovaEqVrp`, radio del cráter) | la comparación de `store.py` debe mirar la misma decisión (R11FY-102): instrumento `v1_store.py` del verificador |
| Cambiar cómo `cobertura_publicada.py` guarda o borra pendientes | casos 1 a 4 de `v3_cobertura.py` y la ruta `p2_ruta_103.py` del verificador |
| Cambiar la tolerancia al 401 o conservar las descargas entre días | R11FY-101 deja de ser inalcanzable: `v4_fetch.py` |
