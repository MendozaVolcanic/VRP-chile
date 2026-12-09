# Acta de la auditoría externa con Codex, ronda 9

Aprobada por Nicolás Mendoza el 2026-12-02, en el chat de la sesión S209 («Sí, apruébalas»). Escrita por S209 el
2026-12-02 a partir del pase ciego y la confrontación de Codex del frente W y de su verificador Claude de contexto
limpio. La ronda 9 tuvo un solo frente y no hizo cierre informado aparte: esta acta lo reemplaza. Las decisiones de la
tabla «Acta», que eran propuestas, quedan aprobadas con ella; en particular la decisión 1 (aplicar la línea de
R9FW-102 en `pipeline/fetch.py`, que revierte en parte H2 de S203) queda autorizada para la próxima sesión. La
decisión 3 ya está hecha: #1178 (ficha v1.145). [Nota del 2026-12-06 (S214; auditoría integral S213, hallazgo E-708
confirmado y VE-02 de su verificador): las decisiones 1, 2 y 4 se hicieron el 2026-12-03 (#1179 y #1180) y las
filas de R9FW-102, R9FW-113 y R9FW-103 decían ABIERTA; se marcan en su lugar, con el texto viejo conservado, como se
hizo en el acta de la ronda 8 con #1177.]

## Por qué existe este documento

El 2026-12-01, la regla de cese de Terra (`scripts/ceses_esperados.json`, con hora 00:00) hizo que el NRT saltara el día
entero de un satélite que todavía entregaba datos. Se perdió la pasada nocturna de las 02:05 UTC sobre Nevados de
Chillán, que MIROVA publicó con 29,42 MW (issue #1173). La regla se corrigió con #1174 (ficha v1.142) y la pasada se
recuperó con 32,27 MW. Ninguna de las ocho rondas anteriores había visto esa puerta. La ronda 9 buscó las demás: el
**frente W** pregunta qué pasadas producción nunca busca, descarta o deja sin record sin que nadie se entere. Revisó
`pipeline/fetch.py`, `lance_respaldo.py`, `scripts/run_pipeline.py`, `scripts/ventana_sombra.py`, los ceses, la
vigilancia por plataforma y los workflows `nrt*.yml`, `sombra-34.yml` y `barrido-huecos.yml`.

## Qué se cerró y sobre qué

| Qué | Valor |
|---|---|
| Copia auditada | main `60eefaca9` (v1.143, con #1174 y #1175) |
| Insumo | 6.312 gránulos L1B que CMR tenía del 2026-11-01 al 2026-12-02 para los 11 Tier A (`D:\codex-vrp\_salida\ronda9\_insumos\W\`) |
| Registro | 613 filas (14 del frente W-r9), `D:\codex-vrp\_salida\ronda9\hallazgos_verificados.csv` (fuera del repo) |
| Veredicto | `D:\codex-vrp\_salida\ronda9\fw_r9_verificacion\VEREDICTO.md`: 12 CONFIRMADO, 1 EN PARTE, 0 REFUTADO, 1 hallazgo propio |
| Decisión de lanzarla | Nicolás, 2026-12-02: «continua tambien con codex» |

## Conteo (gravedad del verificador)

| Frente | Gravedad 3 | Gravedad 2 | Gravedad 1 |
|---|---|---|---|
| W, pasadas perdidas en silencio | 1 (R9FW-102) | 8 | 5 |

## Lo que decide la ronda

**Hoy no se pierde ninguna alerta de MIROVA por estas puertas.** El cruce del insumo con los records da 28 pasadas
nocturnas que NASA tenía y nosotros no. Codex y el verificador llegaron a las mismas 28 por separado; el verificador
juzgó la noche con la regla de producción (sol bajo el horizonte en el volcán). Ninguna es alerta de MIROVA (lectura
A): 19 son RUTINA y 9 no tienen fila. El control funciona: si se quita el record de Terra del 1-dic 02:05, el cruce lo
encuentra con sus 29,42 MW. Las 28 sí se buscaron:
- 23 tienen record de la guardia K, o sea que el gránulo se buscó y se bajó.
- 8 de las 18 MODIS tienen record en el gránulo vecino de la misma órbita.
- Las otras 20 están en el borde del barrido (cenit de 65° en MODIS y de 69,5 a 69,8° en VIIRS 375), donde la vía
  descarta la escena (171-01, D36).

**R9FW-102 (gravedad 3): con el Standard a medias y CMR congelado, LANCE no se consulta y no queda falla.** Es el
límite H2 de la ronda 7, que se aceptó creyendo que dejaba falla de cobertura y que la corrida siguiente recuperaba. No
es así (R9FW-113: el acta de la ronda 7 lo dice mal). El verificador lo sube de 2 a 3. El Standard puede seguir a medias
7 días: el 2-dic vio 118 minutos de los días 25 a 27 de noviembre que sólo tenía el NRT. El arreglo mínimo es una línea
en `pipeline/fetch.py` (bloque de `_completar_con_lance`, hoy l. 1338): no devolver antes de consultar LANCE si
`catalogo_congelado()` es verdadero. Revierte en parte la decisión H2 sellada en S203: es de Nicolás.

## Las gravedades 2 o más y su estado

| ID | Qué | Estado | Dónde |
|---|---|---|---|
| R9FW-102 (g3) | Standard parcial bloquea LANCE con CMR congelado, sin falla | [2026-12-03: CORREGIDA, #1179 (S210), comentario R9FW-102 en `_completar_con_lance` y `tests/test_r9fw102_estandar_congelado_s210.py`] ABIERTA, arreglo de una línea que espera a Nicolás | `pipeline/fetch.py`, `_completar_con_lance` |
| R9FW-113 | el acta de la ronda 7 promete falla y recuperación para H2 | [2026-12-03: CORREGIDA, nota fechada bajo el acta de la ronda 7 (`docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA7_2026-12-01.md`), en el PR de R9FW-102] ABIERTA, documental | acta r7, decisión 2 |
| R9FW-103 | un día cerrado por `--solo-sin-record` oculta fallas posteriores | [2026-12-03: CORREGIDA, #1180 (S210), comentario R9FW-103 en `scripts/cobertura_publicada.py` y `tests/test_r9fw103_dia_cerrado_s210.py`] ABIERTA, arreglo propuesto | `scripts/cobertura_publicada.py` (saltar el día cerrado sólo si la corrida nueva no trae fallas) |
| R9FW-110 | el umbral del sol que separa noche y crepúsculo sobrevive 316 pruebas | [2026-12-08, S215: CERRADO en #1178 (b6be32625): la prueba que fija el umbral del sol falla con -6° y -12° (decisión 3)] ABIERTA, brecha de pruebas | a -12° se perderían 99 pasadas del mes y 5 alertas de MIROVA (Aqua en Chillán, 08:25 a 08:55 UTC) |
| R9FW-107 | un ítem ilegible de LANCE queda como catálogo vacío sin falla | [2026-12-09, S216: CERRADO en #1241 (b4d107884, c291292d0) y #1249 (f833f404c): sin ningún ítem legible, o con una respuesta de forma rara, queda falla de cobertura; un ítem roto suelto entre legibles sigue saltándose (R13FAA-101)] ABIERTA sin dueño | `pipeline/lance_respaldo.py` |
| R9FW-108 | la vigilancia por plataforma no ve una pérdida parcial por volcán | ABIERTA, límite de alcance | `scripts/vigilar_plataformas.py` |
| R9FW-109 | un día que la sombra salta sale de su ventana a los 8 días y el barrido semanal sólo cubre los 11 | [2026-12-08, S215: CERRADO en #1215 (d29744baf, 44b36851f): el barrido semanal de huecos corre también para los 42 de la sombra (días 9 a 30) y publica sus pasadas no medidas] ABIERTA sin dueño | `sombra-34.yml`, `barrido-huecos.yml` |
| R9FW-111 | un corte del NRT pierde la publicación del progreso parcial | EN PARTE (sin GitHub Actions) | `nrt.yml` |
| R9FW-101 | 28 pasadas CMR nocturnas sin record | CORREGIDA EN LA LECTURA: ninguna alerta; se buscaron | arriba |

Las de gravedad 1 (R9FW-104, 105, 106, 112 y V201) quedan en el registro. R9FW-112: el monitor dice que Terra sigue
entregando porque cuenta records anteriores al cese.

## Acta (aprobada el 2026-12-02)

| # | Decisión | Propuesta | Responsable, costo, límite y revisión |
|---|---|---|---|
| 1 | R9FW-102 | [2026-12-03: **hecho**, #1179] **aplicar la línea**: con el catálogo congelado, un Standard a medias no bloquea LANCE | sesión del loop tras el sí de Nicolás; prueba que falle antes y verificador limpio; costo: una consulta de salud de CMR más por día con Standard a medias |
| 2 | R9FW-113 | [2026-12-03: **hecho**, nota en el acta de la ronda 7, en el PR de #1179] corregir la decisión 2 del acta de la ronda 7 con una nota fechada (el texto viejo se conserva) | sesión del loop, junto con la decisión 1 |
| 3 | R9FW-110 | **hecho**: #1178 (v1.145), la prueba falla con -6° y -12° | sesión del loop; sólo pruebas |
| 4 | R9FW-103 | [2026-12-03: **hecho**, #1180] aplicar el arreglo de `cobertura_publicada.py` con prueba | sesión del loop; verificador limpio |
| 5 | R9FW-107, 108, 109, 111 y las de gravedad 1 | deuda declarada; R9FW-109 se revisa si la sombra salta un día | próxima ronda que toque la búsqueda |
| 6 | Ronda 9 | terminada al aprobar estas decisiones | Nicolás aprueba |

## Qué obliga a repetir parte de esta ronda

| Cambio futuro | Repetir |
|---|---|
| Un cese nuevo en `scripts/ceses_esperados.json` | comprobar en CMR el último gránulo antes de fijar la hora (lección S209) y el cruce del insumo W |
| Cambiar la ventana del NRT, de la sombra o del barrido | pregunta 3 del frente W |
| Cambiar `_completar_con_lance` o el respaldo LANCE | R9FW-102 y R9FW-107 con CMR congelado simulado |
