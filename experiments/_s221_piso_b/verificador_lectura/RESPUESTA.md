> Verificador limpio de la lectura del paper (S221, subagente Sonnet, esfuerzo alto), ciego a la lectura propia: recibió sólo el PDF, el suplementario y la lista de escenas de USGS. Copia de su respuesta.

# Lectura ciega: Layana et al. 2020 (VOLCANOMS), Remote Sens. 12:1589

Todo lo de la Fig. 10 sale de medir el raster incrustado de la p. 26 (2235 x 2150 px, 1,4 px por unidad de radiancia, calibrado con las líneas de rejilla 0 a 250). Scripts: en esta carpeta: `calib.py`, `linealidad.py`, `serie.py`, `medir4.py`, `picos2016.py`.

## 1. Valores del texto (W/m2 sr um, SWIR1 / SWIR2)

| Fecha | SWIR1 | SWIR2 | Página y cita |
|---|---|---|---|
| Láscar 2013-04-28 | 372 (máximo) | no dice | p. 24, "28 April 2013, and 14 May 2013" |
| Láscar 2013-05-14 | no dice | 193 (máximo) | p. 24, mismo párrafo |
| Láscar 2016-03-03 | no dice | 190 (máximo) | p. 24, "22 May (183...) and 3 March 2016 (190" |
| Láscar 2016-05-22 | 183 (máximo) | no dice | p. 24 |
| Láscar 2015-04-02 | 0, "permanentemente" | no dice | p. 24, "zero permanently on 2 April" |
| Láscar 2015-04-18 | no dice | 0, "permanentemente" | p. 24 |
| Villarrica 2016-06-16 | 17 | 49 | p. 20, "lowest thermal radiances on 16 June 2016" |
| Villarrica 2016-10-06 | 1061 | 634 | p. 20 |
| Láscar 1989-12-14 | 283 | 342 | p. 22 (cita "Figure 6") |

## 2. Eje x de la Fig. 10 (p. 26): una barra por imagen, no tiempo lineal

Medí 30 marcas rotuladas (12-01-2012 a 10-01-2020). Están separadas 70,0 px (sd 0,95; mín 68, máx 71), pero sus fechas distan entre 48 y 352 días. Ejemplos: 12-04-2013 a 30-05-2013 son 48 días y 69 px; 02-04-2015 a 19-03-2016 son 352 días y 70 px. Un ajuste lineal en el tiempo deja residuos de hasta 143 px (unos 212 días). Además, entre las 10 primeras marcas, contando las escenas de la lista USGS que tienen SWIR (LE07 y LC08, incluye 232/076, sin LT08), cada intervalo tiene exactamente 6 imágenes. Eso da una barra por imagen, una marca cada 6 imágenes, paso de 11,64 px por barra (marcas en 148,5 + 6k pasos).

Asignación de fechas (valores aproximados, error de lectura unos 1,5 unidades; las barras de valor 0 no se ven, no distingo cero de imagen ausente):

| Fecha | Sensor y órbita | x (px) | SWIR1 | SWIR2 |
|---|---|---|---|---|
| 2013-03-03 | LE07 233/076 | 451 | 0 | 0 |
| 2013-03-19 | LE07 233/076 | 463 | 0 | 0 |
| 2013-04-02 | LC08 232/076 | 474 | 51 | 159 |
| 2013-04-04 | LE07 233/076 | 486 | 0 | 61 |
| 2013-04-12 | LC08 233/076 | 498 | 0 | 0 |
| 2013-04-20 | LE07 233/076 | 509 | 163 | 161 |
| 2013-04-28 | LC08 233/076 | 521 | 99 | 192 |
| 2013-05-06 | LE07 233/076 | 533 | 124 | 151 |
| 2013-05-14 | LC08 233/076 | 544 | 250 o más (cortada en el borde del gráfico) | 119 |
| 2013-05-22 | LE07 233/076 | 556 | 0 | 0 |
| 2013-05-30 | LC08 233/076 | 568 | 67 (barra cruzada por la marca del eje) | 156 |
| 2013-06-07 | LE07 233/076 | 579 | 57 | 134 |
| 2013-06-15 | LC08 233/076 | 591 | 0 | 0 |
| 2013-06-23 | LE07 233/076 | 603 | 0 | 0 |

Ambigüedades: (a) la barra del 14-05 sale del recuadro, sólo sé que es >= 250. (b) La barra de 2013-04-02 sería 2013-03-19 si la serie incluyera LT08 (2013-03-10) y excluyera LC08 232/076; lo descarto porque el conteo de 6 imágenes del intervalo 03-05 a 22-07-2012 exige la escena LE07 232/076 del 2012-05-12. No afecta lo que sigue (índices desde el 12-04). (c) La asignación depende de que la serie sea la lista USGS sin LT08; no hay lista de escenas del paper.

## 3. Consistencia con el texto: no, las fechas de los máximos 2013 salen invertidas

Texto: SWIR1 máximo 28-04 (372), SWIR2 máximo 14-05 (193), es decir SWIR1 antes, 2 escenas (16 días) de diferencia. Figura: el máximo de SWIR2 (192) está en la barra del 28-04 y el de SWIR1 (cortado, >= 250) en la del 14-05. El valor de SWIR2 coincide (192 contra 193) y el de SWIR1 es compatible (372 cortado en 250), pero el orden está al revés. Esto no depende de la calibración de fechas: en la figura el máximo de SWIR2 queda 2 barras antes que el de SWIR1; el texto los pone 2 escenas en el orden contrario. No puedo decir cuál de los dos está equivocado. Controles en otros ciclos: 2016, SWIR1 máx 182,9 y SWIR2 máx 189,3, con el de SWIR2 antes que el de SWIR1, igual que el texto (3 de marzo antes que 22 de mayo; no fechado por mí). Ciclo 3: ambos en la misma barra, 248,6 (en el límite del gráfico) y 240,0 contra 249 y 240 del texto.

## 4. Suplementario S1 (informe VIPS, LT04_L1TP_233076_19891214, TM)

p. 3 de 5: Thermal Radiance NIR n.d., SWIR1 309, SWIR2 453, TIR 300 (leído en la imagen renderizada). El texto (p. 22) da 283 y 342 para esa fecha: no coincide (+26 y +111). La figura 6 del paper (p. 18) muestra el mismo Láscar TM del 14-12-1989 con barra de color hasta 16, igual que el panel SWIR2 del suplementario, pero sin cifras. No sé la causa. El informe dice "processed on April 04 of 2020" (p. 5 de 5).

## 5. Método

- Píxeles anómalos: p. 11, "this must be done for each band (NIR, SWIR1, SWIR2, and TIR)". Selección por el usuario, subjetiva (p. 5, "carried out subjectively by the user"), luego umbral DN >= media + 3 sigma de los no térmicos (Ec. 10, p. 5; TIR usa 2 sigma, Ec. 33, p. 9). Hay verificación manual posterior (p. 12).
- Saturados OLI: p. 9, sec. 2.6: quedan reseteados a cero y se reconstruyen asignando el valor saturado, "65,536 for OLI images" (cifra tal cual; el máximo de 16 bits sería 65.535).
- Banda 10: p. 8, se resta 0,29 W/m2 sr um a la radiancia de la Ec. 31 ("subtract 0.29").
