# S208, issue #1166: las pérdidas MODIS diurnas de Nevados de Chillán vistas con el L1B

2026-12-01. Pre-registro [`PREREGISTRO.md`](PREREGISTRO.md), sellado en el tag `s208-prereg-l1b` (commit `65167a873`) antes
del despacho. Run 46748389633 (`probe-s185-l1b.yml`, `probe=s208`, rama `s208-l1b-chillan`), verde. Lector `leer.py`,
salida [`resultados/salida_leer.txt`](resultados/salida_leer.txt). Nada tocó `pipeline/`, `data/` ni `frontend/`.

## Veredicto

| Pregunta | Veredicto |
|---|---|
| ¿La sonda mide la producción? (V1) | **Sí**: el brazo A reproduce lo publicado (píxeles, celda decisiva, margen a 1e-3) en 26 de 26 pasadas con gránulo. Una (2026-11-26 13:10) ya no tiene su gránulo NRT en CMR. |
| ¿Explica alguna diferencia de insumo las 3 pérdidas? | **No.** Ningún brazo cumple: los que recuperan 2 de las 3 (grilla media celda al norte o al este, geolocalización de 5 km) apagan 3 a 5 alertas que MIROVA también ve y bajan la concordancia con MIROVA de 20 a entre 12 y 17 de 26. |
| ¿Es «algo de Chillán»? | **No hay base para decirlo.** Desde el 31-oct, las 15 alertas MODIS diurnas de MIROVA en los 11 Tier A son **todas** de Chillán: cualquier pérdida diurna iba a ser de Chillán. Y la vía publica 3 que MIROVA no (4-nov 13:35, 25-nov 20:55, 28-nov 21:10): el desacuerdo es parejo, 3 y 3. |

## Qué pasa, como geólogo

De día el suelo de Chillán está caliente por el sol y el infrarrojo medio suma reflejo, así que el fondo es ruidoso y el
detector (el mismo `.m` de MIROVA) pide que la celda más caliente supere al fondo por 15 veces su desviación. El foco de
Chillán de día es chico frente al píxel de 1 km: dónde cae respecto de las celdas de la grilla decide cuánta de su
señal queda en una sola celda. Correr la grilla media celda (500 m) cambia el margen de la celda decisiva en una mediana
de **17 a 23 %** (`GE` y `GN`); usar la geolocalización interpolada de 5 km (que corre las posiciones 1 a 3 km), un
**30 %**. Las tres pérdidas quedaron a 3, 9 y 23 % del umbral: dentro de ese ruido. MIROVA no comparte exactamente
nuestra geolocalización ni su interpolación (lee el NRT de LANCE con su propio código), así que en esa franja los dos
sistemas caen a lados distintos en las dos direcciones, como en VIIRS 750 (S190).

## Números (pre-registro §4)

| Brazo | Pasadas | Concordancia con MIROVA (A) | Sólo MIROVA que alerta (de 3) | «Ambos» que apaga (de 12) | Da vuelta (+/-) | Mediana del cambio de margen |
|---|---|---|---|---|---|---|
| A producción | 26 | 20 | 0 | 0 | 0 / 0 | 0 |
| GN grilla +½ celda N | 26 | 16 | 2 | 3 | +6 / -4 | 0,231 |
| GE grilla +½ celda E | 26 | 17 | 2 | 3 | +4 / -3 | 0,166 |
| G5 geolocalización de 5 km | 26 | 12 | 2 | 5 | +7 / -5 | 0,301 |
| B21 banda 21 primaria | 26 | 13 | 0 | 8 | +0 / -9 | 0,195 |
| X la otra versión del gránulo | 5 | 2 (A 1) | 0 | 0 | +0 / -1 | 0,033 |

- **La grilla y la geolocalización de producción son las que más coinciden con MIROVA** (20 de 26).
- **B21 primaria es peor** (la banda 21 es más ruidosa: sube el umbral y apaga 9 alertas), lo que respalda la banda 22
  primaria de producción (D21).
- **NRT contra Standard** (X): sólo 5 pasadas tienen todavía las dos versiones en CMR (el NRT dura ~7 días), sin
  veredicto. Cambia poco en mediana (0,033), pero en una pasada «sólo vía» (2026-11-28 21:10) decide la alerta: lo
  publicado es el Standard (margen 1,21, 16,45 MW) y con el NRT, que es lo que lee MIROVA, el margen es 0,95 y no
  alerta, igual que MIROVA (RUTINA). Esa alerta «sólo vía» nació del reemplazo automático NRT por Standard del
  2026-12-01 (insumo del frente U de la ronda 8, `reemplazos_tier_a.csv`), no del detector. [Corregido en S208: la
  primera versión decía al revés, que el Standard bajaría el margen.] En la pérdida del 30-nov 20:50 (publicada con NRT)
  el Standard sube el margen de 0,77 a 0,88: tampoco alcanza.

## Recomendación

Anotar la del 30-nov 20:50 como **alerta marginal de MIROVA no reproducible**, igual que las otras dos (13-nov y 29-nov,
juzgadas desde la ficha v1.133) y Chaitén del 19-nov,
sin cambiar el detector, la grilla ni la geolocalización. No hay palanca que las recupere sin dañar más de lo que arregla.
Seguimiento sugerido: registrar en `docs/MIROVA_DIVERGENCES.md` (D36) que en MODIS de día la decisión en la franja de
margen 0,75 a 1,35 depende de la posición sub-píxel del foco (medido aquí), y medir en la ronda 8 cuántas alertas
publicadas cambian al llegar el Standard.
