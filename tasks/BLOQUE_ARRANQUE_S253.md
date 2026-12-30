# Bloque de arranque S253 (escrito por S252, 2026-12-30 10:55 UTC)

Bitácora con horas: `C:\vrp-trabajo\temporales\s252\NOTA_VIVA.md`. **Verificar todo antes de creerlo.** Rutas cortas: `C:\vrp-trabajo\temporales\`.

## a. En una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| Los 42 preliminares con las reglas generales | en main, v1.457 | PR 1538 (lleva dentro el 1539), merge e6bbcf599. **Falta ver la primera corrida de `sombra-34.yml`** (11:01 UTC del 30-dic) |
| Regla del borde en MODIS y VIIRS 375 | encendida en los 11, v1.459 | PR 1542, merge 0c7acbd01, 30-dic 01:02 UTC; tag `pre-s251-encender-recorte` |
| Historia de septiembre a diciembre de los 11 | **reemplazada y publicada** | commit 81de2ee28, run 52652798070; tag `pre-s252-reemplazo-etapa1` (c969aadd9). 11 de 11 iguales al ensayo; fuera de la ventana, idénticos al respaldo |
| Primera noche en vivo con todo encendido | **73 pasadas pareadas, 18 con calor, 18 con la cifra de MIROVA, ninguna diferencia** | 30-dic; `experiments/_s252_paridad/noche_mirova.py` contra el CSV vivo de Mirova-v1 |
| Línea falsa del 11-dic en los gráficos | PR 1544 verde y CLEAN (10:43 UTC), en borrador, v1.461 | cabeza a0a633363; **espera el sí de Nicolás** |
| Etapa 2, enero a agosto de 2026 | 50 de 54 trabajos listos a las 10:43 UTC, 4 corriendo | run 52588700314, perfil `_s172_retro_s250` |
| Posición rápida de Aqua | código listo y apagado, sin lanzar | PR 1540 (adcf80389) y 1541 (4a0dea3b4) |

## b. Decisiones que espera Nicolás

1. **¿Mergear el PR 1544, que quita la línea falsa, si sus pruebas salen verdes?** (30-dic; ya están verdes). Recomendado: sí. No cambia cifras.
2. **¿Cómo mostrar la paridad al grupo?** (30-dic). Propuesta en la sección c, punto 2.
3. ¿Borrar 1,2 GB de copias viejas (`s251\INVENTARIO_ESPACIO.md`)? (29-dic). Y 13 GB de zip en D:, si ya están en Drive.
4. El token de GitHub sigue en `C:\Users\nmend\.claude\settings.json`: sólo él puede revocarlo.

**Permisos:** el modo automático bloquea cada merge y cada despacho que cambia lo publicado hasta que Nicolás dice que sí **en el chat de esa misma sesión**, después de nombrárselo. A un subagente lo bloquea igual: lo hace la sesión principal.

## c. Cola, en orden

1. PR 1544: pedir el sí y mergear (sin NRT corriendo, minutos 05 a 14 no). Después, mirar en el navegador Chillán y Láscar: no debe quedar ninguna línea de MODIS en diciembre, y «VIIRS 375: vuelve el borde anterior» tendría que haberse ido sola.
2. **Presentar la paridad al grupo.** Nicolás propuso los gráficos del congreso de Nevados de Chillán y Láscar, regenerados con los datos nuevos.
   - Carpeta: `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\congreso geologico 2026\2_PRESENTACIONES`. Figuras: `figuras\fig_serie_chillan.png` (y `.json`), `fig_lascar_multisensor.png`, `fig_dispersion_vrp_mirova.png`. Guiones en `scripts\`: `generar_figuras_via_s199.py` (serie), `generar_dispersion_s199.py`, `generar_fig_lascar_s200.py`. Leer su `ESTADO.md` antes. No pisar las figuras presentadas: salida nueva con otro nombre.
   - **Cuidado con la ventana.** La serie de Chillán del congreso va de marzo a octubre; enero a agosto sigue publicado con el método anterior hasta reemplazar la etapa 2. Hoy la ventana limpia es del 1-sep en adelante.
   - Decir siempre tres números juntos, no la mediana sola: cuántas alertas vemos, en cuántas damos la misma cifra (1 % o 0,01 MW) y cuántas mostramos con MIROVA en 0.
   - Separar lo que sirvió para hallar las reglas (parte de sep a dic) de lo independiente: las noches en vivo desde el 30-dic y, cuando se lea, enero a agosto. Acumular noches con `noche_mirova.py`.
   - No llamarlo «paridad total»: Aqua histórico y Suomi NPP siguen abajo.
3. **Etapa 2:** al terminar, relanzar lo que falte con el mismo tag. Antes de abrir nada, armar y sellar la lista de pasadas ya miradas; leer con `tasks/S251_PREREG_ETAPA2.md` (A, B, C, D). Lo calculado es s250: hay que rehacerlo con `_s172_retro_s251` desde los recortes (`scripts/rehacer_desde_recortes.py`, ya corregido H1). Reemplazar pide el sí expreso de Nicolás.
4. **29-dic:** 22 pasadas VIIRS 375, 23 de 750 y 11 MODIS sin reglas nuevas, y 14 de 375 sin la del borde. Recalcular con `_s172_retro_s251` cuando NASA quede libre, **antes del 5-ene** (la rápida de Aqua se borra). Mismo camino que `experiments/_s252_etapa1/`.
5. **Aqua:** sesión nueva con `s251\aqua\ENTREGA2.md` e `INFORME.md`. Verificador de los últimos arreglos, unir main al 1540, lanzar el 1541 con máximo 3, revisar, después 0.
6. **Lectura sellada de la demora de MODIS de día** (tocaba el 30-dic): un agente que no haya leído `s246\causas.txt`, `latencia_14dic_salida.txt` ni `latencia_salida.txt`.
7. H3: `pipeline/store.py:729` y `aplicar_historia.py:220` tratan como medida una pasada que no vio el cráter y podría pisar una alerta. En la etapa 1 son 37 y ninguna lo hace (`experiments/_s252_paridad/ciegas.py`); contarlo en cada reemplazo. Tocar `store.py` pide A45.
8. D50, última columna en VIIRS 750 (`s251\sinfondo\INFORME.md`), se juzga con enero a agosto. Cuatro focos nocturnos de VIIRS 375 sin explicar (`s251\constantes\INFORME.md`).
9. Etapas 3 a 6 (`tasks/S248_PLAN_HISTORIA.md`). La cola (`scripts/cola_historia.py:40`) sigue pausada: usa el método anterior.

## d. Paridad, 1-sep a 28-dic: alertas con la cifra de MIROVA (`experiments/_s252_paridad/faltan.py`)

| Satélite | Antes | Publicado hoy |
|---|---|---|
| VIIRS NOAA-20 y 21 | 609 de 1.051 | 1.048 |
| Terra | 2 de 42 | 41 |
| VIIRS Suomi NPP | 27 de 65 | 46 |
| Aqua | 6 de 78 | 37 (67 a 10 % o menos) |
| Todo | 644 de 1.236 | 1.172 |

Dejamos en 0: de 37 a 6. Publicamos con MIROVA en 0: de 42 pasadas a 11. Salieron 43 alertas (explicadas en `docs/alertas_perdidas_explicadas.json`, aprobado por Nicolás el 2026-12-29) y entraron 43. No dan la cifra fuera de Aqua y Suomi: Chaitén 11-oct 06:36 y 19-nov 02:30, Chillán 17-oct 17:42, Cordón Caulle 29-nov 04:36.

## e. Lo aprendido

1. Un CI cortado por tiempo tapa fallas: el 1539 parecía sólo lento y tenía una prueba en rojo. REGLA GENERAL.
2. Antes de reemplazar datos, correr las pruebas del repo contra la serie ya reemplazada: una se habría puesto roja en main. REGLA GENERAL.
3. Después de publicar, mirar los gráficos: 22 pasadas en 0 MW dibujaban un cambio de método falso, y ningún control de datos lo veía. REGLA GENERAL.
4. `data/mirova_reference/mirova_v1_snapshot` llega al 28-dic 08:30 y se renueva aparte: para noches recientes usar el CSV vivo de Mirova-v1.
5. Despachar el reemplazo justo al terminar el NRT, no antes: escriben los mismos archivos.

**Qué trabó:** los bloqueos de merge (tres esperas por el sí) y los 30 minutos de cada CI. Se evita pidiendo juntos los sí de una secuencia y apilando ramas.

## f. Cerrado, no rehacer

- H2, S192 por vecinas: Cordón Caulle 16-mar 03:10 da 0 MW con las reglas nuevas, margen 0,02 de 1.
- Encender el recorte en VIIRS 750: no cumplió (Láscar 14-dic 17:18, 5,161 MW con MIROVA en 0).
- Suomi con la posición de NOAA en toda la franja: no cumplió (+2/-2 en la sellada).

## g. Espacio y sesiones

`s252` ocupa 1,3 GB (`ens`, `ens2`, `inv` se pueden rehacer). Worktrees fusionados y limpios que se pueden quitar tras el 1544: `s252-reemplazo`, `s252-linea-suelta`, `s251-encender-42`, `s251-encender-recorte`, `s251-recorte`, `s251-preliminares-perfil`, `s251-prueba-preliminares`; `s252-apilar` tiene datos de prueba modificados a propósito, sin valor. `s251-medir` se usa en la etapa 2. No borrar `s251\rec_sellados` ni los recortes de D:. Sesiones S251 y sus tres laterales: archivadas.

**Reglas:** sección h de `tasks/BLOQUE_ARRANQUE_S247.md`.

## h. Prompt para retomar

```
Título: S253 VRP Chile: paridad para el grupo y enero a agosto
Eres S253, coordinadora de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Lee tasks/BLOQUE_ARRANQUE_S253.md (rama loop/activo) y contrástalo con el remoto. Sigue la sección c en orden: primero el sí para el PR 1544, después cómo mostrar la paridad al grupo.
Archiva S252 (local_db0d92c2-50c4-40f3-aab8-d1780d24f839) si nada suyo corre.
```
