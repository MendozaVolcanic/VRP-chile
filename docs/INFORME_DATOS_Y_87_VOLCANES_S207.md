# Cómo obtenemos los datos y si podemos vigilar los 87 volcanes (S207, 2026-11-30)

Pedido de Nicolás después del cierre de S206: (g) revisar cómo obtenemos los datos, porque la cola de nuestra demora
era peor que la de MIROVA; (h) analizar si se puede subir la vigilancia a 87 volcanes. Ninguna de las dos cosas está
hecha en producción: esto es el análisis y la recomendación. Todos los números salen de scripts en
`D:\vrp-trabajo\temporales\s207\latencia\` y `D:\vrp-trabajo\temporales\s207\v87\` (salidas `salida_*.txt` al lado).

## g. Cómo obtenemos los datos

### Qué pasa en el mundo

Un satélite pasa sobre el volcán, baja sus datos a tierra y NASA los deja en LANCE (servidor de tiempo casi real) una a
dos horas después. Unos segundos más tarde los anota en su catálogo (CMR). MIROVA mira las carpetas de LANCE cada 5
minutos. Nosotros preguntamos al catálogo CMR, en corridas que dispara cron-job.org cada hora de 01:10 a 12:10 UTC (y
el cron de GitHub cada 2 h, que en la práctica corre unas 3 veces al día y a horas irregulares: 58 corridas en 19 días).

### La cola no era del disparador: eran tres días con el catálogo de NASA caído

Medido en S206: 255 pasadas nocturnas con alerta de MIROVA desde el 12-nov. Nuestra mediana es igual o mejor que la de
MIROVA, pero el 10 % más lento (p90) llegaba a 5,3 a 9,6 h contra 2,7 a 3,4 h.

Para cada pasada miré qué corridas del NRT hubo entre que MIROVA ya la tenía y que nosotros la guardamos
(`cola_latencia.py`, `por_fecha.py`):

- 30 de 255 pasadas llegaron más de 1 h después que MIROVA. En 29 hubo corridas del NRT, terminadas en verde, que no
  la tomaron: la pasada estaba en LANCE y el catálogo CMR no la listaba. Sólo 1 cayó en un hueco del disparador.
- 28 de esas 30 son del 24, 26 y 27-nov: el 24 CMR respondía «Internal Error» desde ~07:15 UTC; el 26 y 27 su
  indexador estuvo caído o congelado (aviso 3294 de NASA). Las otras dos son del 13 y 18-nov.

| Sensor | Todo (med / p90) | Sin 24, 26 y 27-nov | Desde el 28-nov (con respaldo LANCE) | MIROVA desde el 28-nov |
|---|---|---|---|---|
| MODIS | 1,9 / 9,6 h | 1,9 / 2,6 h | 1,5 / 2,7 h (n=6) | 1,7 / 2,5 h |
| VIIRS 375 | 2,7 / 5,3 h | 2,7 / 3,4 h | 2,8 / 3,6 h (n=39) | 3,0 / 3,4 h |
| VIIRS 750 | 2,7 / 8,7 h | 2,6 / 3,1 h | 2,9 / 3,5 h (n=10) | 3,0 / 3,4 h |

Desde el 28-nov corre el respaldo LANCE (#1147, que busca en las carpetas de LANCE cuando CMR falla o está congelado) y
nuestro p90 quedó al nivel del de MIROVA. Publicamos antes que MIROVA en 41 de 55 pasadas de ese tramo. La ventana es
corta (3 días, 55 pasadas): conviene volver a medir en dos semanas.

### Donde sí perdemos horas: las pasadas MODIS de día

De noche el disparador externo está activo y la demora normal (sin incidente) es mediana 2,5 h, p90 3,1 h (429
pasadas, 22 al 29-nov, `demora_todas.py`). Las pasadas MODIS de día llegan cuando sólo queda el cron de GitHub:
mediana 4,0 h, p90 8,8 h (85 pasadas). Caen a las 12 a 13 UTC (Terra) y a las 20 a 21 UTC (Aqua)
(`horas_dia.py`). Terra deja de observar el 1-dic: quedan las de Aqua, listas en LANCE hacia las 22 a 23 UTC.

### Las tres propuestas, con números

1. **NRT las 24 h.** Arregla lo de día: llevaría las pasadas de Aqua de ~4 h a ~2,5 h. Costo: el repositorio es
   público, así que GitHub no cobra minutos; cada corrida son 11 trabajos de ~10 min. Una corrida sin pasadas nuevas no
   reescribe el JSON del volcán (el 30-nov, entre 01:00 y 12:30 UTC, Láscar cambió en 4 de 13 corridas del NRT, siempre con records nuevos), así que
   no infla el repositorio. **Versión mínima recomendada:** tres disparos más en cron-job.org, a las 22:10, 23:10 y
   00:10 UTC (las pasadas de Aqua), unos 345 minutos de Actions más al día. Ese cambio es en tu cuenta de
   cron-job.org.
2. **LANCE primero, como MIROVA.** Hoy ganaría poco: en condiciones normales CMR cataloga segundos después de LANCE y
   la mediana ya es igual o mejor que la de MIROVA; en los incidentes, el respaldo LANCE ya llena el hueco. Tiene
   costo (otra fuente de verdad para hoy y ayer, el presupuesto de consultas a LANCE). **No lo recomiendo ahora**;
   volver a mirarlo si el p90 de las próximas dos semanas se despega del de MIROVA.
3. **Procesar sólo las pasadas nuevas en los días viejos.** En un trabajo típico (Láscar, 30-nov 12:10) 1,3 min son de
   instalación, 6,6 min de volver a bajar y procesar los 7 días anteriores (66 descargas) y 1,2 min del día de
   hoy, que va al final. Saltarse las pasadas que ya tienen record Standard acortaría el trabajo a unos 3 a 4 min (estimación) y adelantaría
   ~6 min las pasadas de hoy; también baja la carga sobre NASA. Ojo: el reproceso de los días viejos es lo que
   reemplaza un record NRT por su versión Standard (calibrada) cuando NASA la publica; el filtro tiene que dejar pasar
   esos casos (el mecanismo ya existe para el barrido, `--solo-sin-record`). Ganancia chica frente a la espera de hasta
   1 h entre corridas: **prioridad baja**.

## h. Vigilancia de los 87 volcanes

### De dónde sale el 87

Es el **Ranking de riesgo específico de volcanes activos de Chile 2023** de SERNAGEOMIN (tabloide del 12-oct-2023,
PDF en tus Descargas): 87 sistemas, posiciones 1 a 87, en 5 categorías (14, 17, 23, 17 y 16). El texto de la tabla
está en `D:\vrp-trabajo\temporales\s207\v87\ranking2023.json`.

### Cuáles ya vigilamos y cuáles faltan

Cruce por distancia con `volcanoes.yaml` (`cruce_ranking.py`):

- **42 del ranking ya están como volcán propio y activo** (11 con MIROVA y 31 preliminares), más Descabezado Grande,
  que el ranking agrupa en «Grupo Descabezados». Olca-Paruma y Putana están en el yaml pero inactivos desde el 17-nov.
- **Faltan 45**: 2 de categoría 2 (Puntiagudo-Cordón Cenizos, Apagado o Hualaihué), 12 de categoría 3, 8 de la 4 (más
  Olca-Paruma y Putana), 15 de la 5, y 6 que están a menos de 15 km de uno vigilado pero no tienen entrada propia
  (Hornopirén, Fui, Barranco Colorado, Llizán, Palvitad, Acamarachi).
- Casos especiales: 4 en la Antártica (Decepción, Pingüino, Paulet, Orca), donde en verano no hay noche y el método
  nocturno queda ciego de noviembre a febrero; Isla de Pascua; y campos o grupos monogenéticos (Grupo Aysén, Caburgua,
  Alto Palena, Pali-Aike, Cayutué-Ralún) sin un cráter único al que apuntar la caja.

### Costo

| Qué | Medido | Por volcán nuevo | Para 45 más |
|---|---|---|---|
| Actions (sombra diaria) | 291 a 307 min por corrida de 32 (3 corridas) | ~9,3 min al día | ~420 min al día; gratis en repo público |
| Duración de la corrida | 38 a 40 min con 8 en paralelo | | ~95 min (cabe: el límite es por trabajo, 100 min) |
| Crecimiento del repo | la sombra de 32: 4,4 MB por semana empaquetado | ~0,14 MB por semana | ~6 MB por semana |
| Historia de 2 años | `data/historia_34`: 414 MB para 32 | ~13 MB | ~585 MB, una vez |
| CMR y LANCE | sin límite publicado que conozcamos (SIN VERIFICAR) | | |

El problema de fondo no son los 45: el repositorio ya pesa **13,7 GB en GitHub** y crece ~264 MB por semana, casi todo
(248 MB) por el NRT de los 11. La documentación de GitHub recomienda mantener los repositorios bajo 1 GB y, con fuerza, bajo 5 GB (SIN VERIFICAR hoy contra la página). Eso conviene resolverlo aparte
(sacar `data/` a otro repositorio o a una rama sin historia), con o sin los 87.

### Rótulo

El mismo de los 32: «Preliminar, sin referencia de MIROVA», una vez al día, en el bloque plegable. MIROVA no publica
ninguno de los 45 que faltan (SIN VERIFICAR contra su lista completa de volcanes).

### Recomendación

1. **Sí, por etapas**, empezando por las categorías 2 y 3 del ranking que tienen un cráter definido y están en el continente (unos 10: Puntiagudo-Cordón Cenizos, Apagado o Hualaihué, Hornopirén, Fui, Monte Burney, Reclus, Yanteles, Socompa, Maipo, Lautaro),
   después la 4 y la 5. Los antárticos, Isla de Pascua y los campos monogenéticos, al final y con su propia decisión.
2. Antes de sumar volcanes: pasar el disparador de la sombra a cron-job.org. Hoy el cron de GitHub de las 13:07 UTC
   arranca entre las 20:00 y las 23:00 UTC, y una vez pasada la medianoche (10 corridas programadas, 20 al 29-nov): con 77 volcanes los datos del día llegarían
   pasada la medianoche UTC.
3. En paralelo, decidir qué hacer con el peso del repositorio (13,7 GB).

Ninguno de estos cambios está hecho. Agregar volcanes, mover el disparador o cambiar el orden de búsqueda esperan tu sí.
