# S238: por qué ocho pasadas difieren en más del doble con MIROVA, y desde qué celda mide su distancia

2026-12-25. Sólo mide: no cambia la detección ni ningún valor publicado. Verificado por un revisor limpio en otro modelo
(Sonnet): aprobar con cambios, aplicados. Salidas: `ocho_pares_salidas.txt` y `origen_km_salida.txt`.

## 1. La distancia de MIROVA dice qué celda alertó

MIROVA no publica qué celdas alertó, pero sí una distancia. En 553 pares de la misma pasada con potencia igual (3 % o
menos; 2026-09-01 a 2026-12-25) se supone que los dos alertaron las mismas celdas, y se busca la celda entera desde la que
la distancia calza. Guion: `origen_km.py`; datos: `pares_iguales.json`.

| Sensor | Celda de origen (fila, columna; desde cero, fila 0 al norte) | Calzan a menos de 0,02 km | Más lejana / más caliente, donde difieren |
|---|---|---|---|
| MODIS | (25, 25) | 15 de 17 | 14 / 1 de 16 |
| VIIRS 375 | (67, 66) | 385 de 391 | 228 / 1 de 233 |
| VIIRS 750 | (33, 33) | 139 de 145 | 74 / 1 de 79 |

- El origen sale igual en cada volcán con seis pares o más (uno en MODIS, nueve en VIIRS 375, tres en VIIRS 750), ajustado por
  separado. Ajustado con la mitad de los pares, acierta en 259 de los 269 de la otra mitad.
- La distancia es la de la celda alertada **más lejana**, no la de la más caliente.
- Los 14 que no calzan son casi todos focos de varias celdas, donde se puede tener igual potencia con otra celda del borde.
- Límites: supone celdas iguales cuando la potencia es igual; varias celdas pueden estar a la misma distancia (una distancia
  descarta, no siempre identifica); no hay pares suficientes en Copahue ni Llaima, ni en MODIS fuera de Chillán.

## 2. Los ocho pares

Un foco chico cae entre dos o tres celdas y reparte su calor. Una celda en el borde del umbral entra o queda fuera por una
diferencia mínima. Con dos celdas, quitar la más débil cambia la potencia 1,3 a 2,9 veces, porque la que sale queda como
vecina caliente y sube el fondo; con cinco a nueve, 1,01 a 1,15.

| Par (UTC, 2026) | MIROVA / nosotros (MW) | Causa |
|---|---|---|
| Cordón Caulle VIIRS 750, 10-nov 05:30 | 0,26 / 1,06 | Probada: MIROVA alertó sólo la (23, 31), a 7,65 km; nosotros, dos celdas |
| Cordón Caulle VIIRS 750, 12-nov 04:54 | 0,87 / 0,41 | Probable: una celda más en MIROVA, la (22, 30), a 8,55 km; nos quedó al 99 % del umbral |
| Isluga VIIRS 375, 15-dic 05:12 | 0,21 / 0,10 | Probable: una celda más en MIROVA, la (57, 72), a 4,37 km. Tiene la firma de un destello de partícula, no de calor |
| Nevados de Chillán MODIS, 21-dic 21:00 | 10,3 / 22,6 | Probable: una celda contra dos; la segunda nuestra entró al llegar el producto Standard (con el NRT, 9,66 MW) |
| Nevados de Chillán MODIS, 14-nov 13:35 | 3,42 / 20,1 | Probable: una celda contra cuatro, todas entre 103 y 111 % del umbral |
| Cordón Caulle VIIRS 375, 1-nov 05:00 | 0,60 / 0,29 | Desconocida: ninguna combinación de nuestras celdas llega a su valor (0,09 a 0,38 MW). Correr la grilla 100 m da hasta 0,59, lo que sugiere otro reparto del foco. Valor sólo del OCR, con una distancia (3,92 km) que no calza con nuestra celda (8,02 km) |
| Nevados de Chillán MODIS, 7-nov 12:15 | 2,78 / 8,78 | Desconocida: una sola de nuestras celdas ya da más que MIROVA |
| Nevados de Chillán MODIS, 29-nov 02:25 | 9,77 / 23,0 | Desconocida: 62° de cenit, 14 celdas |

Descartado: otra pasada o satélite (el cenit de su imagen es el nuestro) y saturación o paso a la banda 21 (sección «Banda 22» de las salidas).

## 3. Qué tan común es

De 1.142 pares desde el 1-sep, 17 (1,5 %) salen de 0,5 a 2, en una cola continua. Dieciséis tienen cuatro celdas o menos y ocho
son de Cordón Caulle. El cenit no es la causa principal: a igual sensor, luz, volcán, celdas y potencia, la dispersión no
crece con 50° o más (`[e]`, |log2 de la razón|, p 0,46) y la fracción de pares fuera de rango queda en el límite (`[f]`, p 0,05). Al pasar de NRT a Standard cambian de celdas 14 de 59 pares MODIS, 1 de 111 VIIRS 750 y 5 de 299 VIIRS 375;
en esos casos el Standard queda más cerca de MIROVA en 14 y el NRT en 6.

No se propone cambiar nada. Sin comprobar: por qué MIROVA y la vía eligen celdas distintas, y los otros nueve pares fuera de rango. De `ocho_pares_salidas.txt` va la salida, no los guiones: leen gránulos de NASA e imágenes de
MIROVA que no están en el repositorio.
