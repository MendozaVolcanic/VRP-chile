# VIIRS 375 contra MIROVA: qué reglas faltaban (S249, frente f375)

2026-12-28. Sólo lectura del repo, nada de NASA, nada en producción. Falta un verificador independiente.

## Respuesta

No era el ángulo ni el remuestreo. Faltaban tres reglas, y juntas dan la cifra de MIROVA en 382 de 396 alertas de NOAA-20 y NOAA-21 (hoy 343). Sobre 55 grados pasan de 75 a 103 de 108. Ganan 55 pasadas y no pierden ninguna.
Chillán 27-dic 19:48 da 88,041 MW; MIROVA publicó 88,04.

## Datos

655 pasadas VIIRS 375 de los 11 volcanes (1-mar a 27-dic de 2026), con los recortes ya bajados en el run 52324850508. Mi réplica da las cifras de S247 en 655 de 655. «Calza» es quedar a 1 % o a 0,01 MW.
Son pasadas elegidas, cargadas a alertas: las fracciones no son las de todo lo publicado.

## 1. La imagen ya es idéntica: CONFIRMADO

El archivo público de GeoTIFF de MIROVA trae su imagen I4 de mayo a septiembre. En NOAA-20 y NOAA-21 es la nuestra celda por celda, de 0 a 70 grados, salvo en el borde de la grilla (`tifdet.txt`). Corrido sobre su imagen, nuestro detector
da lo mismo que sobre la nuestra. La fórmula de potencia también es la misma: 252.374 detecciones de su archivo, sin excepción (`osf_coef.py`). El fondo es el mismo halo de 750.

## 2. Las tres reglas

**Techo de la muestra saturada: 367 K.** Un foco de lava llena el canal y el sensor deja de medir. Nosotros ponemos 4,65933, el máximo de escala de la guía de NASA. Despejando el valor desde la cifra de MIROVA, casi todas las pasadas
dan 4,543. Es la radiancia de un cuerpo negro a 367 K en 3,74 um con las constantes de MIROVA (4,54325), así que no es un número ajustado. De 30 saturadas calzaban 3 y calzan 28, 26 de ellas a 0,02 MW o menos (`techo.txt`). A más ángulo el píxel
es más grande y la saturada pesa más: por eso parecía un problema de ángulo.

**Caja sensible de 14 x 14 celdas centrada en (X0, Y0).** Es la caja de 7 x 7 de VIIRS 750 en los mismos metros. La nuestra es de 13 x 13, centrada en el cráter. En los ocho volcanes con la caja al centro acierta 346 de 348 pasadas de noche (hoy 334), el máximo
de 210 cuadros probados, empatada con otros dos. Elegida en la mitad par, en la impar da 177 de 178 (hoy 171) (`rectdef.py`).

**De día, 20 desviaciones fuera de la caja y 15 dentro.** Hoy usamos 15 en todas partes. Con 20 lejos, las diurnas que calzan suben de 61 a 64 de 69 (con el techo ya puesto) y las encendidas de más bajan de 10 a 2 de 71. Se probó de 17 a 24 lejos y de 14 a 16 cerca:
20 y 15 es el máximo (`dia2.py`). Explica la parte que le faltaba a Chillán 27-dic.

Marca: el techo, CONFIRMADO en estos datos. La caja, CONFIRMADO en mitades. El umbral de día, SOSPECHA fuerte: lo sostienen 11 pasadas y se eligió mirando las mismas.

## 3. Reparto de los desacuerdos de hoy

| Causa, NOAA-20 y NOAA-21 | Alertas que no calzan (53) | Encendidas de más (21) |
|---|---|---|
| Techo de la saturada | 25 | 0 |
| Techo más umbral de día (Chillán 27-dic) | 1 | 0 |
| Caja de 14 x 14 | 11 | 1 |
| Umbral de día lejos | 2 | 8 |
| Caja propia de Cordón Caulle (5 y 3) y Chaitén (2) | 7 | 3 |
| MIROVA no midió esa pasada en 375 (4-mar 05:30, 29-jul 05:18 y 05:24) | 0 | 7 |
| Sin explicar | 7 | 2 |

Por tipo, las 53 alertas: 24 con las mismas celdas y otra potencia (todas saturadas), 12 con distintas celdas, 6 que no veíamos y 11 sin resolver. No hallé ninguna que dependa de la posición en NOAA.

**Suomi NPP.** Calza 12 de 23; con las reglas, 13, y las de más bajan de 14 a 8 de 32. Sus GeoTIFF sí permiten mirarlo: misma radiancia, posiciones corridas localmente de 2 a 60 m, más en el sentido del barrido. SOSPECHA fuerte de que MIROVA usa otra versión de la posición. No es una regla.

**Cordón Caulle.** Nuestra caja no es la suya: CONFIRMADO. Elegida en una mitad, otra caja acierta 22 a 23 de 23 y 21 de 21 en la contraria (hoy 18 y 18). Cuál es exactamente no se sabe: empatan decenas. **Chaitén:** dos alertas débiles (0,16 y 0,22 MW) a 3,7 y 3,9 km piden una caja mayor; SOSPECHA.
Tupungatito sigue bien con la caja en el cráter.

**Sin explicar.** Cinco diurnas de Chillán con NOAA-21 (17-oct 17:42, 18-oct 19:06, 13-nov 17:36, 28-nov 19:36, 26-dic 17:30), dos de noche a menos de 2 % (Láscar 8-mar, Chillán 11-oct) y dos encendidas de Chillán (15 y 20-dic). Faltaría la imagen I5 de MIROVA, que no publica.

## 4. Qué se pierde y límites

- En esta cohorte no se pierde nada. La caja más ancha podría encender pasadas quietas: de las muestras en cero no se encendió ninguna nueva, pero son 236.
- Las tres reglas se hallaron en estas pasadas. No están probadas antes de marzo de 2026. En su archivo hasta 2025 hay 49 celdas solas con 4,6593: MIROVA pudo usar otro techo antes. **No aplicarlo a 2025 sin probarlo.** La primera saturada de la cohorte es del 25-oct.
- La única saturada de Suomi NPP (28-oct 19:54) no calza con ningún techo: 65,48 contra 57,20.
- Reflejo solar: MIROVA alertó en Láscar el 22 y el 25-dic con reflejo bajo 12 grados, lejos del cráter, y nosotros anulamos la pasada. Ya son cuatro casos con los de D37. SIN DATO: la cohorte no trae ninguna.

## 5. Cómo probarlo

1. Preregistrar las tres reglas tal como están, sin mover ningún número, cada una con su bandera, y la caja de Caulle y Chaitén aparte.
2. Juzgar en pasadas que no están aquí: las de la etapa 1 (1-sep a 27-dic) fuera de `objetivos.json`, y las nuevas desde el 28-dic. Hay que guardar los recortes: los records no traen las celdas que casi alertan. Necesita NASA, después de la etapa 1.
3. Pedir: suben los calces, no se pierde ninguna alerta de 1 MW o más y las de más, con su peso, no aumentan.
4. Para la historia de 2025, comparar aparte con el archivo de MIROVA, que trae número de celdas, radiancia y fondo de cada pasada.

La etapa 1 que corre ahora usa las reglas viejas: si esto se adopta, su VIIRS 375 habría que recalcularlo. Conviene decidirlo antes de reemplazar lo publicado.

## Archivos

Carpeta `C:/vrp-trabajo/temporales/s249/f375/`: `final.py` y `final.json` (resultado por pasada), `techo.py`, `rectdef.py`, `dia2.py`, `desglose.py`, `rect.py`, `extra.py`, `snpp2.py`, `tifdet.py`. `rec/` (543 MB) y `tif/` se pueden borrar y volver a bajar de GitHub.
