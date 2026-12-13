# Tarjetas de index.html: textos antes y después, por estado (S222)

Cambio de display aprobado por Nicolás el 2026-12-13. No cambia qué se calcula ni lo que publica cada tarjeta: el
número, el nivel, la hora, el sensor y los avisos salen de las mismas funciones (`latestDetection`, `rotuloNivel`,
`monitoringFreshness`, `proximaPasadaEsperada`, `avisoCraterTarjeta`, `CoberturaTablero`). Sólo cambia qué línea dice
cada dato, para que cada uno aparezca una vez.

Ejemplos tomados de la página servida en local con los datos publicados del 2026-12-13 (horas de Chile). «Pie» es la
línea de frescura (`vc-monitor`); «gráfico» es el rótulo del minigráfico (`vc-spark-lbl`).

| Estado | Línea | Antes | Después | Por qué |
|---|---|---|---|---|
| Con detección (Láscar) | rótulo | `MUY BAJO` a la derecha del nombre | `MUY BAJO` (baja bajo el nombre si no cabe) | se cortaba con nombres largos |
| | número | `0.17` / `MW` | igual | |
| | hora | `VIIRS 375 · 13-dic 02:48 (Chile)` | igual | es la hora de la detección |
| | pie | `● monitoreado · última pasada hace 5 h · sin pasadas nocturnas hasta la noche` | `● monitoreado · última pasada hace 5 h · próxima pasada: de noche` | «sin pasadas nocturnas hasta la noche» no decía nada; lo útil es que el silencio es el esperado y cuándo vuelve el dato |
| | gráfico | `máx. diario · 30 d` (barras del color del nivel de 48 h) | `máx. diario · 30 d` (cada barra del color de su nivel) | el gráfico entero pasaba a gris al vencer las 48 h |
| | borde | verde (o el color del nivel) | fijo; rojo parpadeante sólo con dato nuevo | se apagaba solo al vencer la ventana |
| Sin detección en 48 h, con pasadas (Planchón-Peteroa) | rótulo | `SIN ANOMALÍ` (cortado) | `SIN ANOMALÍA` (globo: «Sin detección en las últimas 48 h...») | |
| | número | `·` / `sin detección en 48 h` | (nada) | repetía el rótulo; las 48 h quedan en el globo del rótulo |
| | hora | `última pasada 13-dic 05:50 (Chile)` | (nada) | la última pasada salía dos veces |
| | pie | `● monitoreado · última pasada hace 5 h · sin pasadas nocturnas hasta la noche` | `● monitoreado · última pasada hace 5 h, 13-dic 05:50 (Chile) · próxima pasada: de noche` | la hora absoluta pasa aquí, junto a la relativa |
| Sin detecciones en 30 días (Copahue) | gráfico | `sin detecciones · 30 d` (sin gráfico) | `máx. diario · 30 d: ninguno` | se leía como el rótulo repetido; es el pie del gráfico |
| Sin pasadas en 48 h (archivo leído, pasadas viejas) | rótulo | `SIN DATOS` | igual | |
| | número | `·` / `sin detección en 48 h` | (nada) | sin pasada en 48 h no hay detección en 48 h |
| | hora | `última pasada 11-dic 05:50 (Chile)` | (nada) | |
| | pie | `● datos atrasados · última pasada hace 2 d` | `● datos atrasados · última pasada hace 2 d, 11-dic 05:50 (Chile)` | |
| Sin ningún record (o falla de carga sin lectura previa) | número | `·` | (nada) | |
| | aviso | `⚠ <falla de carga>` | igual | |
| | pie | `● sin datos en este tablero` | igual | |
| Pasada nocturna en racimo | pie | `· próxima ~13-dic 03:20 (Chile)` | igual | |
| Pasada vencida | pie | `· pasada vencida hace N h` | igual | |
| De día con detección diurna | línea ☀ | `☀ de día: 1.20 MW · MODIS · 13-dic 14:05 (Chile)` | igual | |
| | pie | `· ☀ pasada de día hace 3 h` | (nada, si esa pasada de día es la misma de la línea ☀) | la misma pasada salía dos veces; si la última de día es otra, sigue |
| De día sin detección diurna | pie | `· ☀ pasada de día hace 3 h` | igual | |
| Provisorio (NRT) | hora | `MODIS · 12-dic 05:10 (Chile) · provisorio (NRT)` | igual | |
| Saturada | aviso | `⊘ ... publicada X MW con el techo del sensor (no es una medición); con el valor del archivo, Y MW (...)` (#1321) | igual | |
| Valor censurado (tope D9) | número | `N *` / `MW (tope)` | igual | |
| Cráter no medido | rótulo y aviso | `CRÁTER NO MEDIDO` y `⊘ Pasada del ...: cráter no medido: ...` | igual | |
| Preliminar (los 42) | rótulo | `Preliminar · paridad no medida` | igual (oculto en la tarjeta compacta; el título del bloque lo dice una vez) | |
| | pie | `● monitoreado · última pasada hace 5 h · se actualiza 1 vez al día` | `● monitoreado · última pasada hace 5 h, 13-dic 05:45 (Chile) · se actualiza 1 vez al día` sin detección (oculto en la tarjeta compacta si está al día) | |
| Dato nuevo (cualquiera) | fila nueva | (no había) | `● dato nuevo [visto]` bajo el rótulo, recuadro rojo, y junto a «Ordenar volcanes»: `● Dato nuevo: Láscar, San Pedro [visto todo]` | |

Lo que salió de una línea está en otra: «sin detección en 48 h» en el rótulo («Sin anomalía», «Cráter no medido» o
«Sin datos», con las 48 h en su globo); la hora absoluta de la última pasada en el pie; «sin detecciones en 30 d» en el
pie del gráfico («ninguno»); la pasada de día repetida, en su línea ☀.
