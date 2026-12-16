# Bloque de arranque S229 (escrito por S228, 2026-12-16 ~13:15 UTC)

S228 coordinó el loop del 15-dic 05:33 UTC al 16-dic 13:15 UTC. Acompañó la charla AT8.7 (15-dic), mergeó cinco PR, dejó
los GeoTIFF en producción y corrió la primera tanda del día histórico. Bitácora:
`D:\vrp-trabajo\temporales\s223\s223_nota_viva.md` (entradas S228).

**ESTADO FIJADO SIN TRABAJO EN VUELO propio.** El verificador de #1366 se cortó al reiniciarse la app: no hay veredicto. La
sesión de la charla AT3.6 (`local_fa9e24b4-9aae-4c95-9545-e456f184c96f`, jueves 17-dic 11:00 de Chile) puede pedir datos.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.320** | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| #1361 v1.317 | MERGEADO 15-dic 08:49Z: el NRT entrega la grilla de cada pasada y vrp-chile-geotiff la publica como GeoTIFF | 9 TIF contra su record: alertados y posición iguales (`C:\vrp-trabajo\temporales\s228\tif_check.py`) |
| #1364 v1.318 | MERGEADO 12:21Z: la auditoría semanal no cuenta como noche las pasadas de día propias antiguas | verificador: 366 saltadas, ninguna alerta nocturna tapada (`s228\verifaudit\VEREDICTO.md`) |
| #1362 v1.319 | MERGEADO 12:40Z: avisos completos de la licencia MIT de MIROVA (F1 a F5) | CI verde |
| #1363 v1.320 | MERGEADO 18:46Z: botones de sensor y Día en el gráfico del volcán, órdenes en el mosaico, CSV de todos los volcanes | verificador apto; medido en línea (34 archivos en 200) |
| **#1366** | BORRADOR, CI verde (cbc28f7e1): hallazgos chicos de Codex (R5FB-105, R5FB-106, R7FT-105, R8FU-118) y estados de la ronda 15 | **falta verificador limpio** y ficha v1.321; worktree `C:\vrp-trabajo\worktrees\s228-codex` |
| **Día histórico, tanda 1** (17-oct a 25-nov) | TERMINADA 16-dic 00:42Z, 25 de 25 jobs en verde (run 49618672733); humo 49534526629 también | artefactos hasta el ~14-ene; **sin bajar ni revisar** |
| **Día histórico, tanda 2** (1-sep a 16-oct) | SIN DESPACHAR | comando y criterio en `C:\vrp-trabajo\temporales\s228\diahist\INFORME.md` §4 y `CRITERIO.md`; rama `s228-diahist` y tag `s228-dia-historico-codigo` (6c0d58d47): conservar |
| Calor de cráter tapado por un punto lejano | CERRADO: se mantiene «radiante» | `s228\crater\INFORME.md`: recupera 9 y agrega 128 a 135 |
| Estudio de diferencias con MIROVA | ACOTADO a 8 puntos; gran parte estaba hecha en S183 a S227 | `tasks/backlog_estudio_discrepancias_mirova.md` |
| Charla AT3.6 | respondida; capturas en `C:\vrp-trabajo\temporales\s228\at36\` | mensaje a `local_fa9e24b4` |
| Recolector de GeoTIFF | por horario sólo partió 1 vez en más de un día (16-dic 02:40Z) | `gh run list -R MendozaVolcanic/vrp-chile-geotiff` |
| Worktrees | quitados s228-audit, s228-licencias, s228-botones y s228-verif1366; quedan s228-codex, s228-diahist y s227-geotiff (ya en main, limpio: se puede quitar) | `git worktree list` |
| Sin seguimiento en la raíz | los mismos de siempre: `experiments/_s140/`, `_s160_espacial/_censo_s159/` y `data/`, restos de `_s176_codex/` | `git status` |
| Disco | C: 23 GB, D: 3,1 GB (umbral de parada: 3 GB) | `df -h` |

Rutas `s228\...` = `C:\vrp-trabajo\temporales\s228\...`

## b. Decisiones que espera Nicolás

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | Ronda 16 de Codex sobre lo nuevo desde 2cab264a0 (80 PR) | sí; gasta su cupo, y la pregunta quedó sin respuesta |
| 2 | Que el calor de día en la cumbre encienda la tarjeta 24 h, con sol | sí, sólo cumbre (41 de 50 coinciden con MIROVA; lejanas 0 de 39). Plan: `s226\preguntas_r39b\parte_3_4.md`. Se hizo dos veces sin respuesta |
| 3 | cron-job.org: auditoría semanal (`0 9 * * 1`, `.../VRP-chile/actions/workflows/audit-weekly.yml/dispatches`) y recolector (`47 * * * *`, `.../vrp-chile-geotiff/actions/workflows/recoger.yml/dispatches`), cuerpo `{"ref":"main"}` | los agrega Nicolás; para el segundo hay que sumar el repositorio a la clave `vrp-chile-cron-externo` |
| 4 | 37 PDF de `documentacion/` | los baja Nicolás (`s226\pdfs\SIGUEN_FALTANDO.md`) |
| 5 | Abrir un GeoTIFF en QGIS | sólo se comprobaron con programas |

## c. Pedido nuevo: tarjetas del mosaico como el tablero Mirova-v1 (primera tarea de S229)

Pedido por Nicolás el 2026-12-16. Referencia: https://mendozavolcanic.github.io/Mirova-v1/ (código en `MendozaVolcanic/Mirova-v1`,
`index.html` y los gráficos por volcán; copia en `s228\mirova_v1_index.html`). Tarjeta de hoy:
`s228\tarjeta_mosaico_pcc_2026-12-16.png`. Lo que le falta a la tarjeta: ejes X e Y de verdad y escala lineal o logarítmica.

Lo que tiene Mirova-v1 (mirado el 2026-12-16):
- Por tarjeta: 1M, 3M, 6M y Todo; botón CSV; ampliar (⛶).
- Arriba: «Escala: Lineal / Log» para todas, «Foco» (sin cabecera ni pie, grilla fija de 4, 3 o 2 columnas que llena la
  pantalla; se recuerda al recargar), pantalla completa y sonido.
- Gráfico: eje Y en MW con marcas, eje X con fechas, fondo con franjas de color por nivel (Muy Bajo a Muy Alto), una forma por
  sensor (cuadrado VIIRS 375, círculo VIIRS 750, triángulo MODIS), leyenda que apaga series, y rótulos con flecha de la
  máxima («MÁX: 15.81 MW») y de la última («ÚLTIMA: 0.23 MW · 1.1 km»).
- Indicador de sistema operativo y hora de actualización.

Cuidados: el mosaico ya tiene sonido, recuadro de dato nuevo, período y orden (no duplicar); 53 tarjetas contra 11 (rendimiento y
foco); en logarítmico el 0 no se dibuja; los soles de día van aparte; el color de confianza de Mirova-v1 no aplica aquí; «Max VRP»
sigue siendo de la noche. Proponer primero una maqueta con datos reales a Nicolás y después construir.

## d. Lo aprendido (memoria `feedback_s228_lecciones.md`)

- REGLA GENERAL: un dato que pasó por un banco o evaluador trae sus reglas. Antes de afirmar qué publicó la fuente, abrir el
  archivo original. Aquí la regla D-9 convierte en 0 las alertas VIIRS 375 de MIROVA de 0,05 MW o menos, y S228 afirmó en
  público que MIROVA daba 0 en 5 noches de Nevados de Chillán en que sí alertó.
- REGLA GENERAL: antes de abrir un estudio, buscar si ya se hizo. El de discrepancias estaba en gran parte en S183 a S227.
- REGLA GENERAL: una espera con hora en el PC no corre si el equipo se suspende (12:55 a 18:43 UTC). Lo que tiene hora va en la nube.
- Proyecto: una rama puede pasar sus pruebas y `main` salir rojo por descarga (`index-pack failed`): leer el log antes de alarmar.
- Proyecto: `SOMBRA_34_BASE` se arma en un solo lugar de index.html; lo vigila test_vista_preliminar_34_s177.

## e. Problemas abiertos e hipótesis

- **CONFIRMADO:** MODIS es más disperso (0,87 a 1,14) a toda potencia, ángulo y número de píxeles, también sólo en Láscar.
  **SOSPECHA:** adaptación y remuestreo.
- **CONFIRMADO:** sin D-9, Láscar (1-mar a 1-nov) 165 noches contra 161 de MIROVA, 159 comunes; Nevados de Chillán (1-abr a 10-dic) 75
  contra 76, 75 comunes (`s228\sin_d9.py`). Las leyendas de L8 y L9 dicen 156 y 70, sin aclarar el corte de 0,05 MW.
- **CONFIRMADO:** de 41 pasadas que publicamos y cuya tabla dice 0 de verdad, 7 llegan a 0,5 MW (conteo sin verificador).
- **SOSPECHA:** Nevados de Chillán 15-jul y 26-ago (0,02 y 0,03 MW a 2,5 y 2,9 km, píxeles a 235 y 238 K) son nube o nieve.
- **SOSPECHA:** el día histórico subiría la carga inicial del tablero de 13,2 a unos 22,6 MB (medido con datos sintéticos).
- «Mayor VRP» del mosaico no sigue «Incluir lejanas» ni los sensores apagados (a propósito: sus tarjetas tampoco).
- Codex: quedan vigentes R7VT-101, R8FV-104, R8FV-108, R9FW-111 y R15FAC-107, según el autor de #1366.

## f. Ya cerrado, no rehacer

- Publicar el cráter en pasadas con un punto lejano más radiante: descartado dos veces (S193, 9 contra 114; S228, 9 contra 128 a 135).
- Los puntos naranjos no entran en la energía acumulada; las 4 alertas de Láscar sin publicar pesan 0,04 TJ (`s228\energia.py`).
- Láscar 4-mar 05:30: calor real, MIROVA alertó en VIIRS 750 en la misma pasada. 29-mar, 15-abr y 20-may: distancia del píxel más lejano.
- Codex: 15 rondas con acta; ninguna en curso.
- Intermedios borrados de D:: cinco `pix_*.npz` (se regeneran con `s224\limite_deteccion\scripts\extraer_a.py`) y temporales de pytest.

## g. Prompt para S229

```
Eres S229, la coordinadora del loop de VRP Chile y la ÚNICA dueña, sesión de primer nivel (si naciste anidada:
mcp__ccd_session_mgmt__detach_session("self")). Español de Chile, sin guiones largos, rutas absolutas, nunca la
palabra retirada (memoria feedback_s222_no_decir_pico.md), nunca citas ni paráfrasis de Nicolás en git o GitHub.
Nicolás autoriza seguir sin preguntar cada paso (cierre a los 550 mil tokens). date -u antes de anotar horas.

1. Lee tasks/BLOQUE_ARRANQUE_S229.md (loop/activo). Verifica antes de creer: git fetch --prune, ficha de main (v1.320),
   gh pr list, git worktree list, df -h de C: y D:.
2. PRIMERA TAREA: §c, las tarjetas del mosaico como Mirova-v1 (ejes X e Y, lineal o log, 1M/3M/6M/Todo, foco,
   simbología por sensor, franjas por nivel, rótulos de máxima y última, CSV y ampliar por tarjeta). Mira el tablero y
   el código de referencia, haz una maqueta con datos reales, muéstrasela a Nicolás y después constrúyela con pruebas
   y verificador limpio.
3. #1366: relanza el verificador limpio (Sonnet); apto: ficha v1.321 y merge (guiones: C:\vrp-trabajo\temporales\s228\merge\
   empujar_ci.sh y D:\vrp-trabajo\temporales\s190\mergear_verdes.sh). Toca index.html igual que la tarea 2: mergearlo antes.
4. Día histórico: baja y revisa la tanda 1; despacha la 2 (INFORME §4) fuera del miércoles 21:17 UTC y del domingo, una
   tanda a la vez. Después aplica CRITERIO.md tal cual, sin mover cotas, y mide el peso del tablero antes de publicar.
5. Recolector de GeoTIFF: si no parte solo, lánzalo a mano una vez al día hasta que exista el disparo externo
   (los artefactos duran 7 días).
6. Decisiones §b: plantéalas con recomendación, una a la vez. Codex ronda 16 sólo con el sí de Nicolás.
7. Con fecha: 19-dic p3/p5 de swir_pcc_b10; 25-dic tanda 2 de umbrales; 30-dic preregistro MODIS de día (#1339).
   Después: tasks/backlog_estudio_discrepancias_mirova.md.
8. Reglas duras: A45; git add por archivo; nunca experiments/_s176_codex/; verificador limpio en otro modelo en todo PR
   de pipeline, evaluador, tablero o workflows; ficha al mergear; tras cada despliegue, medir que los .js no lleguen en
   0 bytes; worktrees en C:\vrp-trabajo\worktrees, sparse sólo con git -C a esa ruta; D-9 borra alertas de 0,05 MW o menos.
9. Si la sesión no alcanza: bloque S230 en loop/activo, memoria y prompt.
```
