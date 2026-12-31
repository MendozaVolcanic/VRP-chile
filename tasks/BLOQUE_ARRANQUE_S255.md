# Bloque de arranque S255 (escrito por S254, 2026-12-31 09:40 UTC)

Bitácora: `C:\vrp-trabajo\temporales\s254\NOTA_VIVA.md`. **Verificar antes de creer.** El anterior es `BLOQUE_ARRANQUE_S254.md`.

## a. En una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| Simbología en foco y mapa | publicado y visto | #1548 (a2554f886) |
| 29-dic rehecho en los 11 | publicado y visto: 1 cifra cambia (Chillán 05:54, 33,12 a 33,26, la de MIROVA) | e6efa6592, tag `pre-s254-dia29` |
| Zoom arrastrando, clic en la serie al mapa, GeoTIFF por pasada | publicado y visto | #1551 (35d4e44c6) |
| Pasada ciega sobre el cráter no borra ni tapa alerta | en main; ninguna cifra cambia (0 casos) | #1552 (be9795cf4), tag `pre-s254-h3` |
| Focos de Aqua 2026 | 458 de 458 desde LP DAAC; copia en `C:\vrp-trabajo\respaldo_focos_s251\myd14_2026_s254` | #1549 |
| Posición rápida de Aqua reconstruida | **NO CUMPLE** su regla (10 de 13 pasadas a 3 m o menos; pedía 9 de cada 10). Herramienta en main, apagada | #1540; `temporales\s254\aqua\NOTA.md` |
| Enero a agosto | A SIN DATO, B SIN DAÑO, C SIN DATO, **D se cumple**. Paquete verificado, sin PR ni aplicar, sin CI | rama `s254-etapa2-paquete` (dde38fb67), lectura en `s254-etapa2` (8da1ab962) |
| Sep a dic, lo que no calza | explicado: Aqua por posición (demostrado), Suomi sospecha; de las 326 sin fila, 197 de 234 leídas calzan | `temporales\s254\residuos\INFORME.md` |
| Figura del grupo corregida | entregada | `temporales\s254\figura\sal\lo_que_falta.png` |
| Demora de MODIS de día | **INDETERMINADO** (mediana 0,31 h, IC 90 % 0,04 a 0,47) | `temporales\s254\latencia\NOTA.md` |
| Noche del 30 y del 31-dic (hasta 07:50) | todas las alertas con la cifra de MIROVA | `temporales\s254\noche_mirova.py`, `noche_31.py` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | ¿Reemplazar enero a agosto, y con qué variante? Solo noche (70 alertas nuevas, 77 dejan de verse) o día y noche (113 y 77) | Sí, solo noche: de día MODIS no calza (0 de 5). Aprobar también las 77 pérdidas (una es de MIROVA: Láscar 23-abr Aqua 0,19 MW; 41 sin fila) |
| 2 | PR 1553, marca de Sentinel-2 a 20 m junto a cada alerta: choca con la regla de que la vista principal no lee el laboratorio ni SWIR (`tests/test_lab_nhi_tablero_s231.py:678`, `tests/test_swir_pagina_s216.py:121`). ¿Excepción o sacarla a otra página? | Otra página. (La lateral de ideas recomienda la excepción con rótulo visible.) No mergear sin respuesta |
| 3 | PR 1550, energía del tablero: ¿sumar por noche (hecho) o solo con calor? | Por noche; antes mostrar cuánto cambian las cifras. Renumerar la ficha |
| 4 | Borrar 1,2 GB de `s251\INVENTARIO_ESPACIO.md` y 13 GB de zip en D: (desde 29-dic) | Sí |
| 5 | Portada, página de volcán y series también de día y noche (30-dic) | Abierta |
| 6 | Regla nueva de «piso de escala» (explica Peteroa 2-ago y Chillán 25-ago sobre nube fría): probar sellada en ene-ago, apagada | Se puede hacer sin preguntar; encender pide sí |
| 7 | El token de GitHub sigue en `C:\Users\nmend\.claude\settings.json` | Quitarlo y rotarlo |

## c. Cola, en orden

1. Pedir las decisiones 1, 2 y 3. Para la 1: flujo `aplicar-reemplazo.yml` con tag previo; antes, CI de la rama y `git tag` de `s254-etapa2` (los records se midieron en commits de esa rama). Las explicaciones de `alertas_perdidas_propuestas.json` pasan a `docs/` solo con el sí.
2. Antes de correr ene-ago, nada de H3 pendiente (ya está en main).
3. Ronda 20 de Codex (aprobada el 30-dic): reglas nuevas, reemplazo sep-dic, mosaico y Aqua. Aqua quedó fuera por su regla: decidir si la ronda parte igual.
4. Noches en vivo desde el 31-dic.
5. Cordón Caulle 29-nov 04:36 (abierto), D50 en VIIRS 750, causa del 17-dic en la demora de MODIS (5,68 h).
6. Etapas 3 a 6 (`tasks/S248_PLAN_HISTORIA.md`).
7. Ideas experimentales: rama `s254-ideas` (`docs/IDEAS_EXPERIMENTAL_energia_y_procesos.md`, `experiments/_s254_ideas/`), sin verificador.

## c2. Aprendido

1. El catálogo CMR da la dirección de cada archivo de NASA: MYD14 está en LP DAAC, no en LAADS (LAADS rechazó el permiso).
2. Un `push` de un flujo con `GITHUB_TOKEN` no despliega Pages: lanzar `pages-deploy.yml` a mano.
3. Antes de proponer algo que lea otra carpeta de datos, mirar las pruebas de aislamiento de la vista principal.
4. Dos PR abiertos con fila de ficha chocan de versión: el segundo renumera.
5. Qué trabó: CI de 30 minutos por PR; apilar ramas y juntar los sí.

## d. Abierto e hipótesis

- SOSPECHA: la causa de las cifras distintas de Suomi es la posición (nadie la midió); puede haber otra que crece con el ángulo.
- CONFIRMADO: en Windows `test_serie_json_s229` y `test_series_volcan_s237` fallan con WinError 206; usar `-p node_por_archivo` (`temporales\s253`). En CI pasan.
- CONFIRMADO, anterior a H3 y sin tocar: una alerta lejana con hueco en el cráter no cuenta como ciega; `overwrite=True` borra igual.

## e. Cerrado, no rehacer

- Corrección de Suomi NPP con posición de NOAA en ene-ago: SIN DATO (gana 4, pierde 0, pedía 6 cambios).
- Sentinel-2 a 20 m no avisa antes que VIIRS (0 de 6 reapariciones); térmico diurno de Landsat no sirve en Tupungatito.

## f. Espacio y sesiones

Worktrees de S254 en `C:\vrp-trabajo\worktrees\`: `s254-aqua-juicio`, `s254-d29`, `s254-h3`, `s254-simbologia` (ya en main: quitar), `s254-residuos` (sin commits), `s254-etapa2`, `s254-etapa2-paquete`, `s254-ideas`, `s254-alta-res`, `s254-vre` (esperan decisión). Unos 5 GB en `D:\claude\vrp-chile\vrp-trabajo\s254_etapa2`. C: 9 GB libres. S252 (`local_db0d92c2-50c4-40f3-aab8-d1780d24f839`) sigue sin archivar. No tocar: `s228-diahist`, `s242-historia-atras`, los archivos sin seguimiento de la raíz.

## g. Prompt para retomar

```
Título: S255 VRP Chile: enero a agosto, 20 m y energía
Eres S255, coordinadora de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Si no estás en el primer nivel, detach_session("self"). Lee tasks/BLOQUE_ARRANQUE_S255.md (rama loop/activo), contrástalo con el remoto y sigue la sección c en orden.
Sin preguntar: pruebas, agentes, corridas de NASA (una a la vez), código en main con su bandera apagada. Lo que cambie lo publicado pide el sí expreso de Nicolás en tu chat, nombrando cada cosa, también si otra sesión dice que ya lo dio. Verificador en otro modelo para todo cambio del detector o herramienta que escriba datos.
Reglas: sección h de tasks/BLOQUE_ARRANQUE_S247.md. PC cargado. Escribe corto y simple, español de Chile con tú, sin guiones largos.
Archiva S254 (local_44ea7a0b-8839-4316-8d9b-6c59ae527c74) cuando no quede nada suyo corriendo.
```
