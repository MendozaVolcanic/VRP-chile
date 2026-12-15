# Pendiente: estudio de todas las pasadas que difieren de MIROVA

Abierto por S228 el 2026-12-15, pedido por Nicolás el 2026-12-15. Sin fecha. Sólo lectura: no cambia la detección.

> **Al día el 2026-12-15 (S228, revisión de lo anterior, sin verificador aparte): gran parte ya estaba hecha.** Manda esta
> sección; lo de abajo es el planteo original y se conserva.
>
> **Ya hecho con el detector de hoy (no repetir):** conteo y potencia de marzo al 1-nov (`s224\\L8\\RESPUESTA_L8.md`); causas de
> las no publicadas (S220, `sin_pixel_46` y `sin_publicar_114`); regla de posición (S193 y `s228\\crater`); imágenes que MIROVA
> no mostró en Láscar y Nevados de Chillán (`s227\\grises`); NRT contra Standard. Lo medido con K no sirve: `_s147_residual`,
> `_s151_ocr_perdidas`, `R3_RESIDUAL_BY_PATH`, `S124_LA_PARIDAD...`, `PLAN_PARIDAD...S146` y casi todo `_s179_perdidas`.
>
> **Queda:** (1) unir todo en una tabla y extenderla desde el 1-nov; (2) explicar las 41 pasadas que publicamos y cuya tabla
> dice 0 de verdad (23 VIIRS 375, 14 VIIRS 750 y 4 MODIS; 7 llegan a 0,5 MW); (3) las 14 lejanas que publicamos; (4) las
> imágenes no mostradas en los otros 9 volcanes, MODIS y VIIRS 750; (5) la causa de la dispersión de MODIS, con los
> GeoTIFF; (6) las 9 sin determinar y Villarrica 2026-09-25 (S185 la da por detector y S220 por costura); (7) inventario del día;
> (8) un verificador para S220, S227 y S228.
>
> **Casos de la tabla de abajo que cambian:** Láscar 2026-03-04 05:30 es calor real: en la misma pasada MIROVA alertó en VIIRS 750
> (2,3 MW; nosotros 2,70), y falta saber por qué su VIIRS 375 dio 0. Láscar 03-29, 04-15 y 05-20 quedan explicadas: MIROVA
> publica la distancia del píxel alertado más lejano, y nosotros tenemos ese mismo píxel. Láscar 09-04 no es un punto lejano:
> es el mismo píxel con otro origen de distancia.

## Por qué
La mediana coincide (1,00 en los tres sensores), pero cada diferencia se ha explicado caso a caso, al prepararla para una
lámina. Falta una tabla única que diga, para cada pasada distinta, qué tipo de diferencia es y cuál es su causa, con su
grado de certeza. Sin ella no se sabe si quedan errores nuestros escondidos en la mediana.

## Antes de empezar
- **Ojo con la regla D-9:** los bancos pasan a 0 las alertas VIIRS 375 de MIROVA de 0,05 MW o menos, así que `mir_filas` dice
  RUTINA y 0 donde la tabla tiene una alerta. Para decir que MIROVA dio 0 hay que abrir el CSV original. Corregido en S228: las 5
  noches de Nevados de Chillán y 5 de las 11 de Láscar que parecían sólo nuestras tienen alerta de MIROVA, con casi el mismo valor.
- **Partir por lo ya hecho en sesiones anteriores** y hacer sólo lo que falte: `experiments/_s147_residual`,
  `experiments/_s151_ocr_perdidas`, `experiments/_s179_perdidas`, `docs/R3_RESIDUAL_BY_PATH.md`,
  `docs/S124_LA_PARIDAD_ESCONDE_UN_PROBLEMA.md` y `docs/PLAN_PARIDAD_POST_AUDITORIA_S146.md`.

## Qué entra
Los 11 volcanes con MIROVA, los tres sensores, desde que hay referencia utilizable (A119), noche y día por separado:

1. MIROVA alerta y nosotros no publicamos.
2. Publicamos y la tabla de MIROVA dice 0.
3. Los dos miden calor, pero uno lo ubica en el cráter y el otro lejos (falso positivo en su tabla).
4. Los dos publican con potencia distinta (fijar el corte antes de mirar; referencia: cuartiles por sensor).
5. Imágenes nuestras que MIROVA no mostró en ninguna parte, y al revés.
6. Valores dudosos aunque coincidan: saturados, escenas con muchas celdas sin dato, píxeles muy fríos.

## Casos ya vistos, para empezar
| Caso | Qué pasa | Estado |
|---|---|---|
| Láscar 2026-03-04 05:30, VIIRS 375 NOAA-20 | 2,76 MW nuestros; la tabla de MIROVA dice 0 | sin explicación; Latest10NTI también la muestra sin anomalía |
| Láscar 2026-03-29, 04-15, 05-20 y 08-08, VIIRS 375 | potencias parecidas en tres de los cuatro; MIROVA las ubica a 6, 22, 32 y 9 km | revisar la posición |
| Láscar 2026-06-28, 08-17, 08-29 y 09-04, VIIRS 375 | alertas de 0,19 a 0,36 MW que no publicamos en la misma imagen | en tres (06-28, 08-29 y 09-04) hay un punto lejano más brillante |
| Nevados de Chillán 2026-07-15 y 08-26, VIIRS 375 | 0,02 y 0,03 MW a 2,5 y 2,9 km del cráter sobre píxeles a 235 y 238 K; MIROVA da lo mismo | valor dudoso aunque coincida; sospecha: nube o nieve |
| Villarrica MODIS 2026-09-25 | alerta de 0,90 MW de MIROVA; nuestra escena tiene 1.299 celdas sin dato | revisar el gránulo |
| MODIS completo | cuartiles 0,87 a 1,14 a toda potencia y ángulo, también sólo en Láscar (0,88 a 1,14, contra 0,99 a 1,01 en VIIRS 375) | causa sin demostrar; sospecha: adaptación y remuestreo |
| 9 alertas de cráter tapadas por un punto lejano | su valor calza con el cráter solo; MIROVA no habría alertado nuestro punto lejano | averiguar por qué lo alertamos |

## Cómo
- Preregistrar las categorías, el corte del punto 4 y la regla de pareo (por satélite y 7 minutos; MIROVA puede dar la hora
  del gránulo siguiente) antes de contar.
- La tabla de MIROVA es la referencia; la lectura de sus imágenes va aparte. Que falte una fila no prueba que MIROVA no
  haya visto la imagen: se comprueba en Latest10NTI.
- Cada causa lleva CONFIRMADO, SOSPECHA o SIN DATO. Los GeoTIFF de vrp-chile-geotiff (desde el 2026-12-14) permiten
  comparar píxel a píxel hacia adelante.
- Verificador independiente antes de sacar conclusiones.

## Listo cuando
Hay una tabla con todas las diferencias y su causa, una cifra de cuántas quedan sin explicación, y la lista de errores
nuestros que convenga corregir, ordenada por cuántas pasadas afecta.

Guiones de partida, en `C:\vrp-trabajo\temporales\s228\`: `lascar_noches.py`, `cinco_chillan.py`, `energia.py`,
`dispersion_modis.py` y `crater\INFORME.md`.
