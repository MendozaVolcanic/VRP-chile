# Bloque de arranque S235 (escrito por S234, 2026-12-23 18:05 UTC)

S234 coordinó desde las 03:22 UTC del 2026-12-23 y cerró por contexto. La app se reinició hacia las 17:20 UTC y cortó sus esperas y un cálculo (sección b).
Bitácora: `C:\vrp-trabajo\temporales\s234\NOTA_VIVA.md`. Informe al dueño: `C:\vrp-trabajo\temporales\s234\INFORME_NICOLAS_S234.md`.
Traspaso local, con lo que no va al repo: `C:\vrp-trabajo\temporales\s234\TRASPASO_LOCAL.md`. **Verificar todo antes de creerlo.**

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| main | ficha v1.352 | #1410 (v1.348), #1412 (v1.349), #1411 (v1.350), #1414 (v1.351), #1415 (v1.352) y #1417 (sin versión, sólo pruebas), mergeados el 2026-12-23 |
| NRT | verde en sus 30 últimas corridas hasta las 17:10 UTC; procesa primero el día más nuevo desde las 14:10 | #1411; run 51352375928 |
| **Sin comprobar** | una pasada nueva publicada con el orden nuevo, con su miniatura: entre las 13:43 y las 17:57 UTC no llegó ninguna | `C:\vrp-trabajo\temporales\s234\r9fw\comparar.py` |
| Laboratorio diario | verde en 8 volcanes, índice y ficha nocturna, sin rechazos de USGS | run 51383863502 |
| Sombra de los 34 | roja desde el 20-dic, sin huecos de VIIRS del 10 al 22-dic (#1396) | `C:\vrp-trabajo\temporales\s234\sombra\huecos.py` |
| Avisos abiertos | #1396, #1399, #1401, #1402 | los tres últimos esperan la decisión 2 |
| Disco | C: 7,9 GB, D: 11 GB | crítico bajo 3 GB |

## b. Trabajo a medias

**Variante NHI «junto a calor» y visor** (rama `s234-nhi-variante`, 48cd834d1, en el remoto; worktree `C:\vrp-trabajo\worktrees\s234-nhi`).
- Hecho: código, verificador de la variante y verificador del código (aprobar con cambios, corregidos). Recálculo de todos los volcanes salvo Láscar. **Los datos recalculados están sin commitear en ese worktree.**
- Cortado: Láscar terminó 2017 a 2022; faltan 2023 (quedó a la mitad) a 2026. Registro: `C:\vrp-trabajo\temporales\s234\nhi_variante\rec_lascar.log`.
- Después: cierre de datos, unir main, ficha v1.353, PR, merge, sitio y una corrida a mano de `laboratorio-nhi.yml`. Pasos arriba en `C:\vrp-trabajo\temporales\s234\nhi_variante\NOTA_VIVA.md`.
- Sesión local_6ebdaeb3-9af0-49aa-b09d-d5616601cc20, detenida por el reinicio. S235 inicia la continuación y la archiva.

**Plantilla para otro observatorio.** Cinco defectos corregidos y 92 pruebas en verde (repetidas por S234 en una copia). Falta el flujo en GitHub e instalar desde cero. `C:\vrp-trabajo\temporales\s232\apertura\otro_observatorio\ESTADO.md`. Nada en git.

**Consultas a mirovaweb.it del 23-dic completo.** Medir desde las 00:10 UTC del 24 (comando en el traspaso local) y corregir el README de `mirova-tif-archive`, que dice «Previsto».

**Worktrees de ramas ya mergeadas, limpios:** `nhi-datos`, `nhi-tablero`, `s234-ficha`, `s234-nrt`. Se pueden quitar. **No tocar:** `s228-diahist` (reproceso del día histórico) ni `swir-nhi` (374 cambios sin commitear de una sesión anterior: revisar antes).

## c. Decisiones del dueño

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | Las 5 alertas MODIS diurnas de MIROVA que nos dan cero | Aceptarlas como límite. No copiar el umbral de noche: sumaría 72 pasadas con alerta desde septiembre y en 67 MIROVA dijo RUTINA |
| 2 | Diurnas de Chillán (#1399, #1401, #1402) | Aceptarlas como límite, con causa desconocida |
| 3 | Día histórico, 16-ene al 31-ago (DETIENE) | No publicarlo todavía: además de MODIS, VIIRS 375 da 1,298 veces la potencia de MIROVA (tope 1,25) |
| 4 | Repositorio privado de prueba para la plantilla | Sí, con un token de NASA distinto al del NRT, que genera el dueño |
| 5 | Titular del código (`NOTICE`) | Consultarlo; sin eso no hay licencia MIT adicional ni se ofrece la plantilla |
| 6 | `CLAUDE.md` línea 56 | Corregir a 48.334 de 48.360 filas |
| 7 | Aviso al turno cuando aparece calor en un cráter | Sí, en prueba y primero sólo para el dueño. Faltan canal, umbral y destinatario |
| 8 | Un destello de partículas decide la posición en 6 de 8 pasadas perdidas | Medirlo con criterio sellado antes; toca la regla de posición radiante |
| 9 | Grilla de los 44 preliminares, corrida 1 m | No reprocesar la historia; si se adopta, hacia adelante |
| 10 | Variante NHI sin restricción | Evaluarla con el criterio escrito en `experiments/_s234_variante_nhi/CRITERIO_SIN_RESTRICCION.md` de la rama; sus umbrales los fija el dueño |
| 11 | Actas de las rondas 16 y 17; correo a USGS; pedido a GitHub Support; inicio de sesión en Google Earth Engine | Informe S232, sección 6.1; lo demás es del dueño |

Contestadas en S234: R9FW-111 (#1411), ficha nocturna de Villarrica (#1414), historia de Láscar (#1415), investigar las 5 MODIS.

## d. Resultados de S234

1. **NRT.** Del 5-nov al 22-dic cayeron 148 trabajos: 87 por 401 al descargar, 83 de ellos en archivos de 6 o 7 días, y 60 por agotar 50 minutos. La corrida iba del día más viejo al más nuevo. Publicar sólo lo parcial habría rescatado datos en unos 40. `C:\vrp-trabajo\temporales\s234\nrt_rojos\`.
2. **Latencia**, 9 al 23-dic, 6 volcanes: noche 2,3 a 2,4 h de mediana, máximo 3,7; día 2,7 a 2,9 h, máximo 12,6 (tarde del 17-dic). `latencia_pub.txt`.
3. **Láscar en NHI desde 2017:** 1.013 tomas. Calor con interrupciones hasta enero de 2023, intensidad alta sobre todo en 2019 y 2022; ninguna toma con calor de febrero de 2023 a enero de 2025; 27 píxeles en mayo de 2025. Acompaña al VRP nocturno de MIROVA.
4. **Variante NHI:** las 7 tomas que se creían nube gruesa tienen un foco caliente en el cráter (1,6 y 2,2 um entre 2 y 13 veces el entorno, 0,7 um igual). El motivo para descartar la variante sin restricción no se sostiene.
5. **5 MODIS diurnas:** `C:\vrp-trabajo\temporales\s234\modis_diurno\INFORME.md`.
6. **Centro de grilla de MIROVA:** es UTM(Volc_LAT, Volc_LON), 1 m más al sur en el hemisferio sur; comprobado en 171 de 182 entradas, sólo en VIIRS.

## e. Hipótesis

- SOSPECHA: MIROVA procesa algunos gránulos MODIS de día con el umbral de noche. Explicaría 1 de las 5 con certeza media y 2 con menos; dos de Chaitén no. Sólo MIROVA puede confirmarlo.
- SOSPECHA: la sombra de los 34 seguirá roja mientras una descarga fallida en 1 de 42 volcanes baste. Falta decidir si la alarma mira datos perdidos.
- SOSPECHA: los destellos deciden la posición en 4 a 6 de 8 pasadas (falta el M13).
- DESCARTADO: umbral de noche siempre en MODIS (88 pasadas RUTINA lo cruzarían). Banda 21 y reflejo solar como causa de las 5.
- DESCARTADO: publicar sólo lo parcial como arreglo suficiente del NRT (rescata unos 40 de 148).

## f. Cerrado, no rehacer

R9FW-111; ficha nocturna de Villarrica; historia NHI de Láscar, Chillán y Caulle; reproducción de los píxeles de la variante; veredicto del día histórico; 5 defectos de la plantilla.

## g. Lecciones

1. Medir si el arreglo pedido resuelve la falla antes de escribirlo: R9FW-111 tal como estaba planteado no la resolvía.
2. Una prueba que corre dentro de un flujo sólo puede usar lo que ese flujo instala. La CI no lo ve. Tras tocar pruebas o código de un flujo, lanzarlo a mano una vez.
3. Un paso que hace `git push origin HEAD:main` necesita candado de rama: despachado desde otra, sube código sin revisar.
4. Un nombre que no calza en un archivo externo debe avisar, no devolver vacío («Láscar» con tilde).
5. Las ramas de las sesiones hijas se suben desde el primer commit: un reinicio mata procesos y deja el trabajo sólo en disco.
6. La app no deja iniciar sesiones en turnos abiertos por otra sesión: hacerlo cuando escribe el dueño, o dejar una tarjeta.

## h. Prompt para S235

```
Eres S235, coordinadora del loop de VRP Chile y única dueña, en el primer nivel.
1. Lee tasks/BLOQUE_ARRANQUE_S235.md (rama loop/activo) y C:\vrp-trabajo\temporales\s234\TRASPASO_LOCAL.md. Comprueba: ficha de main, PR, NRT, laboratorio diario, disco y worktrees.
2. Inicia, anidada bajo ti, la continuación de la variante NHI (sección b) y archiva la sesión anterior.
3. Comprueba la primera pasada nueva del NRT con el orden nuevo (comparar.py) y mide las consultas a MIROVA del 23-dic completo.
4. Sigue con lo que no depende del dueño y llévale las decisiones de la sección c en un solo mensaje corto.
Reglas: A45, A47, git add por archivo, ficha al mergear, verificador limpio, medir el sitio tras desplegar, español de Chile, sin guiones largos ni la palabra vetada para máximos, rutas absolutas, nada de citas del dueño ni de contactos externos en git.
Bitácora: C:\vrp-trabajo\temporales\s235\NOTA_VIVA.md. Si no alcanza, escribe el bloque S236.
```
