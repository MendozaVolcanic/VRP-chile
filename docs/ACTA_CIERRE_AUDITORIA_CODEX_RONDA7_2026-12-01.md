# Acta de cierre de la auditoría externa con Codex, ronda 7

Aprobada por Nicolás Mendoza el 2026-12-02 (S208), con todas las recomendaciones. Escrita
por S208 el 2026-12-01 a partir del cierre informado de Codex y de su verificador Claude de contexto limpio; las
decisiones de la tabla «Acta», que eran propuestas, quedan aprobadas con ella. La ronda 7 queda terminada.

## Por qué existe este documento

La ronda 7 (2026-11-30 y 2026-12-01) revisó dos frentes que el acta de la ronda 6
(`docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA6_2026-11-28.md`) no cubría: **S**, qué pasadas entran al detector cuando NASA
publica a medias o responde lento (complemento NRT por minuto #1154, plazo de red para CMR #1157, residuales del respaldo
LANCE #1151; código de producción), y **T**, lo que el tablero muestra y descarga tras su rediseño (#1153, #1155,
#1156). Cada frente tuvo pase ciego de Codex, confrontación con las rondas anteriores y un verificador Claude de contexto
limpio; el cierre informado de Codex tuvo el suyo. Como las actas anteriores: **cerrada con límites explícitos**, no
«todo está bien».

## Qué se cerró y sobre qué

| Qué | Valor |
|---|---|
| Copias auditadas | main `cc67660c5` (v1.132) para los frentes; `1d4cb57a4` (v1.136) para el cierre |
| Registro de hallazgos verificados | 535 filas (28 de los frentes de la ronda 7, ninguna refutada), `D:\codex-vrp\_salida\ronda7\hallazgos_verificados.csv` (fuera del repo) |
| Veredictos | `D:\codex-vrp\_salida\ronda7\fs_r7_verificacion\`, `ft_r7_verificacion\`, `cierre_verificacion\` (`VEREDICTO.md`) |
| Cierre de Codex | `D:\codex-vrp\_salida\ronda7\cierre\INFORME.md` (terminado 2026-12-01 20:36 UTC) |
| Decisión de lanzarla | Nicolás, 2026-11-30: continuar las auditorías con la cuota restante de Codex |

Los archivos de `D:\codex-vrp\` están fuera del repo a propósito. Si se pierden, esta acta y la ficha conservan lo
decidido, no la evidencia.

## Conteo del registro (gravedad del verificador)

| Frente | Gravedad 3 | Gravedad 2 | Gravedad 1 |
|---|---|---|---|
| S, búsqueda | 0 | 6 | 7 |
| T, tablero | 1 | 4 | 10 |
| Cierre (R7C-101 a 110 y V201 a V203) | 0 | 6 | 7 |

## Lo que decide el cierre

**R7C-101, regresión de #1161 (gravedad de Codex 4; del verificador 2).** El caso es un día de 2 a 7 días de edad con
el Standard a medias. Si la consulta NRT que lo complementa falla (plazo agotado, 503 o ReadTimeout), #1161 conservaba el
Standard pero ya no consultaba LANCE: las pasadas que sólo estaban en NRT se perdían en esa corrida. Antes de #1161,
LANCE las traía. El verificador lo reprodujo con el código real anterior y actual (10 pares contra 5). En 176 procesos de
producción del 26 al 30-nov el gatillo no ocurrió, y el daño habría sido un atraso de una corrida (el día queda con
falla de cobertura y no se cierra). **Arreglo: PR #1169, mergeado el 2026-12-01 22:09 UTC (ficha v1.137)** (`if not fallo and ...` en `_completar_con_lance`; prueba
`tests/test_r7c101_lance_tras_complemento_fallido_s208.py`, que cae con main y corre con LANCE encendido, lo que responde
también a R7C-V201). Con CMR sano nada cambia: siguen la decisión de S203 y el límite H2 aceptado el 2026-11-30.

## Las gravedades 2 o más y su estado

| ID | Qué | Estado | Dónde |
|---|---|---|---|
| R7FT-110 (g3) | tarjetas compactas escondían el aviso de atraso y conservaban «Sin anomalía» | CORREGIDA | #1160 (v1.134); `tests/test_tablero_sombra_detenida_r7ft110_s207.py`; reversión de 4 archivos: 6 fallas (cierre) |
| R7FS-101 | la ventana perdía el Standard ya recibido | CORREGIDA | #1161 (v1.135); su regresión R7C-101, en #1169 (v1.137) |
| R7FS-102 | LANCE sin presupuesto fuera del registro de fallas | CORREGIDA | #1161 |
| R7VS-101 | barrido de huecos: el plazo apagaba la ventana | CORREGIDA | #1161; verificar en el barrido del 6-dic |
| R7C-101 | regresión de #1161 | CORREGIDA | #1169 (v1.137); verificador limpio APROBAR |
| R7FS-103 = R7C-110 | el plazo corta un CMR sano que responde lento | ABIERTA, costo declarado | `pipeline/fetch.py` (bloque del plazo, aprobado como opción (a) de R6C-105) |
| R7FS-104 = R7C-109 | Standard a medias sin falla: LANCE no se consulta | [2026-12-03: CORREGIDA con catálogo congelado por R9FW-102, ver la nota bajo el acta] ABIERTA, límite H2 aceptado el 2026-11-30 | comentario en `_completar_con_lance` |
| R7FS-109 = R7C-108 | el plazo no interrumpe una consulta en curso ni cubre auth y descarga | ABIERTA, límite declarado | veredicto del frente S |
| R7FT-102 = R7C-103 | la historia de los 32 promete reintento al minuto sin programarlo | [2026-12-09, S216: CERRADO en #1239 (87330639f, 4099b4878): el aviso ya no promete un reintento que no ocurre] ABIERTA sin dueño | `frontend/historia_34.js` |
| R7FT-105 = R7C-104 | tres alteraciones de datos visibles sobreviven las pruebas de sus módulos | [2026-12-15, S228: CERRADO en #1366: pruebas nuevas en los tres módulos] ABIERTA sin dueño (brecha de pruebas, no dato malo) | `frontend/descargas.js`, `grilla_preliminares.js`, `historia_34.js` |
| R7FT-106 = R7C-105 | un archivo que no responde bloquea el montaje de las tarjetas | CORREGIDA | #1171 (v1.138): plazo de 60 s hasta la respuesta (300 s en la historia completa); verificador limpio APROBAR CON CAMBIOS, H1 y H2 arreglados; verificado en vivo (43 tarjetas) |
| R7C-V203 | con esa carga pendiente el encabezado dice «Sistema Operativo» en verde sobre cero tarjetas | CORREGIDA | #1171: «Cargando datos» con punto gris; si la carga falla, «No se pudo cargar el tablero» |
| R7VT-101 = R7C-106 | el gráfico inicial no contiene un período antiguo pedido | ABIERTA sin dueño, cosmética | `frontend/vista_grafico.js` |
| R7C-V201 | las pruebas de #1161 apagaban LANCE | CORREGIDA en la lectura por la prueba de #1169 | |

## Acta (aprobada el 2026-12-02)

| # | Decisión | Propuesta | Responsable, costo, límite y revisión |
|---|---|---|---|
| 1 | R7C-101 | hecho: #1169 mergeado con su verificador limpio | sesión del loop; revisar en el primer log de NRT con `LANCE_RESPALDO` y Standard a medias |
| 2 | R7FS-103, R7FS-104, R7FS-109 (búsqueda) | aceptarlos como límites declarados: ninguno quita lo que CMR entrega; los tres dejan falla de cobertura y la corrida siguiente recupera | revisar si un log muestra un paso cortado por tiempo o `SEARCH_SIN_PLAZO` con CMR sano |
| 3 | R7C-105 y R7C-V203 (tablero bloqueado y verde) | hecho: #1171 mergeado; quedan sin plazo `frontend/agua.js` y `historia_34.js` (H4 del verificador, límite declarado) | sesión del loop; un PR con pruebas y verificador limpio; mientras tanto, un archivo de datos que no responde deja el tablero en blanco con encabezado verde |
| 4 | R7C-103, R7C-104, R7C-106 | aceptarlos como deuda menor del tablero; R7C-103 se arregla con el PR de la decisión 3 si cabe | revisar en la próxima ronda que toque el tablero |
| 5 | Ronda 7 | **terminada** al aprobar estas decisiones (#1169 y #1171 ya están en main) | Nicolás aprueba |

**Nota del 2026-12-03 (S210; R9FW-113 de la ronda 9, acta de la ronda 9 aprobada el 2026-12-02, decisión 2).** La
decisión 2 dice mal una parte: R7FS-104 (límite H2) **no** dejaba falla de cobertura ni la corrida siguiente lo
recuperaba. Con el Standard a medias y el catálogo CMR congelado, `_completar_con_lance` devolvía antes de consultar LANCE,
la búsqueda quedaba «ok» y `scripts/cobertura_publicada.py` cerraba el día como medido; el Standard puede seguir a medias
hasta 7 días (el 2-dic hubo 118 minutos de los días 25 a 27-nov sólo en NRT). Lo confirmó el verificador limpio de la
ronda 9 (R9FW-102, gravedad 3). Desde el PR de S210 que arregla R9FW-102, con el catálogo congelado LANCE completa los
minutos que el Standard no tiene, o queda falla si LANCE no responde
(`tests/test_r9fw102_estandar_congelado_s210.py`), con su propia bolsa de tiempo para no quitársela a los días sin
Standard. Queda un resto declarado: cuando el catálogo vuelve a estar sano, los huecos del congelamiento no vuelven a CMR
(`pipeline/lance_respaldo.py`, comentario del segundo disparador); para hoy y ayer lo cubre la comparación de LANCE con
CMR (`catalogo_incompleto`), pero en los días 2 a 7 con Standard a medias LANCE no se consulta ni queda falla. Las
corridas del NRT hechas durante el congelamiento sí buscaron esas pasadas en LANCE. Lo dicho de R7FS-103 y R7FS-109 no
cambia. El texto de la decisión 2 se conserva tal cual arriba.

## Qué obliga a repetir parte de esta ronda

| Cambio futuro | Repetir |
|---|---|
| Cambiar la búsqueda de `pipeline/fetch.py` (complemento, plazo, ventana) o `pipeline/lance_respaldo.py` | frente S, escenarios de falla parcial con LANCE encendido |
| Cambiar el tope del paso o del job en `.github/workflows/nrt.yml` | la cuenta de minutos del plazo (R7FS-109) |
| Cambiar cómo el tablero carga sus archivos o decide el estado del encabezado | frente T, cargas pendientes y sombra detenida |
