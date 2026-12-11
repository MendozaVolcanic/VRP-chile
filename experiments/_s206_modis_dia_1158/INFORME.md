# #1158: dos alertas protegidas de MODIS de día en Chillán sin publicar (diagnóstico S206, 2026-11-30)

## Qué pasó, como geólogo

Las dos son pasadas **de día**: 13-nov 12:55 UTC (Terra, 09:55 en Chile, MIROVA 10,26 MW) y 29-nov 21:50 UTC (Aqua,
18:50 en Chile, MIROVA 3,46 MW). Las dos vienen de la **tabla** de MIROVA (latest.php), el canal confiable, no del OCR.
De día el sol calienta el suelo y además se refleja en el infrarrojo medio, así que el fondo es mucho más variable que de
noche. Por eso tanto MIROVA como nuestra vía piden de día un contraste mucho mayor entre el píxel y sus vecinos antes de
llamarlo anomalía. Las dos pasadas quedaron **justo bajo** ese umbral: al 97 % y al 88 % de él.

## Lo que se descartó

1. **H1, el umbral absoluto de NTI (K1).** La vía usa en MODIS de día el K1 del código de VIIRS 750 (-0,5); la Tabla 1
   de Coppola et al. 2016a da para MODIS de día -0,6 (capa de texto de `documentacion/sp426_5.txt`, l. 336 a 345, sin
   cotejar en imagen, A95). No explica las pérdidas: en las 17 pasadas diurnas de Chillán con anomalía o alerta de
   MIROVA, el test absoluto **nunca** disparó (`n_abs = 0` en todas, también con 35 MW), y un foco de 10 MW en un
   píxel de 1 km lleva el NTI de un fondo diurno de unos -0,84 a unos -0,75 (exceso MIR de 10 MW / (18,9 × 1 km²),
   unos 0,5 W/m²/sr/µm, contra un TIR de unos 9), lejos de -0,6. Ese mismo cálculo da un contraste de unos +0,09,
   que calza con el medido en la celda decisiva (0,087). La diferencia de -0,5 contra -0,6 sí queda **sin
   documentar** en D36 (su punto 6 cubre sólo la noche): ver «Seguimiento».
2. **H2, la regla «o» del texto del paper** (dNTI > C1 **o** dNTI > μ + C2·σ, contra el máximo de los dos del `.m`,
   F1M-117). Con «o» las dos pasadas alertarían (contrastes 0,087 y 0,025, sobre C1 = 0,02). Pero en 674 pasadas
   MODIS diurnas de los 11 Tier A desde el 31-oct con fila en la tabla de MIROVA, «o» dispararía además en **al
   menos 34** de las 660 en que MIROVA **no** alertó (16 de Chillán), contra 2 ganadas. Si MIROVA usara «o», esas
   serían alertas suyas: no lo son. (`regla_or_dia.py`, `salida_regla_or_dia.txt`; cota inferior, porque sólo mira la
   celda decisiva.)

## Lo que queda: pérdidas en el borde del umbral

| Margen de la celda decisiva | Pasadas | MIROVA alerta | La vía publica |
|---|---|---|---|
| 0,80 a 0,85 | 2 | 0 | 0 |
| 0,85 a 0,90 | 2 | 1 | 0 |
| 0,90 a 0,95 | 2 | 0 | 0 |
| 0,95 a 1,00 | 2 | 1 | 0 |
| 1,00 a 1,10 | 3 | 3 | 3 |
| 1,10 a 1,30 | 6 | 5 | 6 |
| 1,30 o más | 5 | 4 | 5 |

(`margenes.py`, `salida_margenes.txt`.) Entre 0,85 y 1,0 MIROVA alertó en 2 de 6: bajar el umbral para recuperar las
dos pérdidas metería 4 falsas alarmas. Es la franja donde diferencias pequeñas entre los dos sistemas (remuestreo a la
grilla, calibración NRT o Standard, geolocalización) deciden el lado. Recall de MODIS de día desde el 31-oct: 12 de 14
protegidas; de noche, 97 %. Mismo caso que Chaitén MODIS del 19-nov 02:30 (1,07 MW), que Nicolás decidió el 2026-11-21:
alerta marginal de MIROVA no reproducible, sin revertir ni cambiar el detector.

## Recomendación

Anotar las dos pasadas en `experiments/_s171_modd_adopcion/sombra_pasadas_juzgadas_modis.json` como alertas marginales
de MIROVA no reproducibles, sin cambiar el detector (decisión de Nicolás). Seguimiento: (1) registrar en D36 que MODIS de
día usa K1 -0,5 del `.m` de VIIRS 750 y no -0,6 de la Tabla 1 (sin efecto medido; medirlo exige el NTI de la grilla, que
el record no guarda); (2) SOSPECHA: la pasada del 13-nov 12:55 entró sólo con el barrido de huecos del 30-nov (ni
producción ni la guardia K la tenían): probablemente el mismo mecanismo del Standard a medias de #1146, hoy cubierto por
#1154 en los últimos 10 días y por el barrido semanal.
