# Qué mejorar, qué aclarar y qué retirar en VRP Chile (S240, 2026-12-26)

> Aprobado por Nicolás el 2026-12-26: paso 0 y grupos A, B y C. El grupo D no: cada parte pide su propia aprobación.

Junta los informes de tres revisores que trabajaron por separado. Están en `C:/vrp-trabajo/temporales/s240/revision/`: `tecnicas/INFORME.md`,
`claridad/INFORME.md` y `sobrante/INFORME.md`. S240 comprobó en el código las afirmaciones marcadas con (c).

## La respuesta en tres frases

La réplica funciona: en 90 días vio 817 de las 833 alertas nocturnas que publicó MIROVA, con la misma potencia. El tablero dice bien dónde hubo calor,
pero cuesta saber cuánto, si es normal y cómo citarlo. Sobran controles y pruebas que ya cumplieron y que nadie apagó, porque ninguno tenía fecha de término.

## Paso 0: comprobar los 101,8 MW de Nevados de Chillán (26-dic, 06:06 UTC)

VIIRS 750 dio 101,8 MW y VIIRS 375, del mismo satélite y minuto, 10,4 (c). Hay que leer el dato original de NASA. Va primero porque decide cómo se hace el
paso A2: mostrar la mayor de la noche sin avisar que otra banda no la respalda publicaría un valor dudoso en grande.

## A. Arreglar y aclarar

| # | Qué | Por qué |
|---|---|---|
| A1 | «CSV de toda la serie» entrega sólo unos 100 días (c) | Quien lo baje creerá que tiene todo: en Chillán, 1.778 filas de 8.230 |
| A2 | Portada: la mayor detección de la noche con su nivel, y un aviso si otra banda no la respalda | En 37 de 423 noches con calor, el nivel de la última no era el de la mayor |
| A3 | Subir «¿es normal para este volcán?» al comienzo de su página | Ya está calculado, plegado al final |
| A4 | Cambiar «sin réplica» por «no se repitió esa noche», y un solo nombre para los preliminares, el detector y la portada | Se confunde con la réplica de MIROVA |
| A5 | Laboratorio: portada que muestre lo que está vivo | Abre con una serie detenida en noviembre |
| A6 | Una página corta con el método y cómo citar un dato | Es la única de diez tareas que no se logra |
| A7 | Documentos: una sola entrada y corregir el comando que lleva a un traspaso viejo | Hay 116 documentos declarados «canónicos» |

## B. Apagar lo que ya cumplió (nada de esto cambia lo publicado)

| # | Qué | Evidencia | Cuidado |
|---|---|---|---|
| B1 | Copia diaria de los 11 | 4.234 de 4.253 pasadas iguales a producción; en las 19 distintas, producción tenía la correcta | NHI y sectores parten detrás de ella (c): reconectarlos antes |
| B2 | Guardia con el detector anterior, tres sensores | 0 casos | La de MODIS estaba aprobada hasta el 2027-03-02. Conservar su aviso de alerta no publicada |
| B3 | Prueba «batería V750» en cada cambio (c) | Vigila una decisión del 2026-11-11 | Queda en el historial |
| B4 | Segunda corrida diaria de los 42 preliminares | Aporta 1,5 % de las pasadas | Confirmar que la primera las recupera al día siguiente |

## C. Ordenar (con inventario y tag de respaldo; se puede volver atrás)

| # | Qué | Se gana |
|---|---|---|
| C1 | El NRT copia sólo lo que usa (c: hoy pide todo) | 37 MB en vez de 381, y más de un minuto por trabajo |
| C2 | Archivar 64 archivos sin uso, ya ensayado en una copia | 14.250 líneas menos que mantener |
| C3 | Sacar del camino los datos de experimentos cerrados | 600 MB, 40 % de `data/` |

## D. Después, con su propia aprobación

- Código apagado del detector (unas 1.980 líneas): toca el detector, así que va aparte y al final.
- Juntar los visores de SWIR y de superficie caliente: leen las mismas 189 escenas.
- Aclarar la zona sensible de Cordón Caulle y Tupungatito, que explica 15 de las 19 pérdidas de VIIRS 750 desde marzo, y la regla de día.
- Marcha blanca con el turno: nadie ha probado el tablero con personas.

## Fechas que se habían perdido

- 30-dic: lectura sellada de la demora de MODIS de día. No abrir antes `latencia_14dic_salida.txt` ni `latencia_salida.txt`.
- Desde el 25-dic: tanda 2 del umbral más sensible. El revisor recomienda cerrarla sin mirar resultados, porque no alcanza el poder. Lo decide Nicolás.

## Regla para que no vuelva a pasar

Todo control, corrida de respaldo o experimento nuevo nace con fecha de término y con la condición que lo apaga.

## No comprobado

Personas reales usando el tablero, visitas al sitio, cron-job.org, y los minutos de máquina, que son estimaciones por muestra.
