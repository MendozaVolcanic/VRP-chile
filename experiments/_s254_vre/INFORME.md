# Energía emitida en el período (VRE): la suma se hacía por pasada

Medido en un navegador sin ventana sobre el tablero de `main` en `a8e9f2872`, antes y después del cambio, con la
vista «Combinado» y sólo cráter. Las cifras «hoy» y «propuesta» coinciden con el texto que muestra la página en los 33
casos (11 volcanes, 3 períodos). Los otros métodos se calcularon dentro de la misma página, con sus mismos filtros.
Se regenera con `python experiments/_s254_vre/medir_vre.py` y `python experiments/_s254_vre/informe.py`.

## Qué pasa

La energía radiada es potencia por tiempo. Varias pasadas de una misma noche miran el mismo período, pero cada una con
calor sumaba 6 horas. En el último año, la peor noche fue de NevadosDeChillan: 12
pasadas con calor, contadas como 72 horas. La cifra crecía además con el número de satélites.

## Propuesta

Cada noche (fecha UTC) vale el promedio de sus pasadas medidas, las sin calor incluidas, por 24 horas. La pasada que no
se midió no entra. Cambian la caja y la curva «VRE acumulada» de la página del volcán. No cambian la detección, la
potencia de ninguna pasada ni los datos guardados. `diario.html`, `mosaico.html` y `vista_grafico.js` no calculan VRE.

## Qué cambia para quien mira

- En el último año la cifra de hoy es de 1,94 a 2,77 veces la propuesta, según el volcán.
- La curva tiene un punto por noche, también en las noches sin calor.
- Las noches nubladas cuentan cero y la cifra tiende a quedar corta.
- La cifra sigue dependiendo de qué sensores se miran: MODIS ve menos las anomalías débiles y, con sus ceros, baja el
  promedio. La columna «sólo VIIRS 375» muestra cuánto.

## Las alternativas

- **Semanal, todas las pasadas** (Coppola et al. 2023, doi 10.3389/feart.2023.1240107, p. 4, método 1): en el último año
  da entre 0,85 y 1,00 veces la propuesta. La propuesta es en la práctica su versión diaria. El artículo dice que su
  método incluye las escenas con nubes y que por eso probablemente queda algo corto. Su base contiene imágenes con
  anomalía, así que «todas las escenas» admite también la lectura de la columna «semanal, sólo con calor».
- **Noche o semana, sólo pasadas con calor**: supone que las noches o pasadas sin calor no informan nada (nube). En el
  último año, la versión diaria da entre 1,08 y 10,02 veces la propuesta. Es la elección si se cree que casi todos los
  ceros son nubes.
- **Trapecios** (Coppola y Cigolini 2013): pide descartar antes las escenas con nube o pluma, y el tablero no lo hace
  en esta cifra. Sin ese filtro da valores muy bajos. No se recomienda.

Ninguno es un valor verdadero: sin saber qué ceros son nube, la energía queda entre las columnas «propuesta» y «sólo
pasadas con calor».

## Últimos 30 días (GJ, el período que abre la página)

| Volcán | Hoy: cada pasada por 6 h | **Propuesta: noche por 24 h** | Noche, sólo pasadas con calor | Semanal, todas (Coppola) | Semanal, sólo con calor | Trapecios | Propuesta, sólo VIIRS 375 | Máx. detecciones en una noche |
|---|---|---|---|---|---|---|---|---|
| Isluga | 126,1 | 95,7 | 366,7 | 93,5 | 582,7 | 122,9 | 213,4 | 2 |
| Lascar | 247,8 | 186,2 | 529,7 | 175,7 | 703,5 | 113,7 | 252,1 | 3 |
| Lastarria | 39,0 | 26,5 | 127,9 | 27,9 | 225,3 | 5,4 | 56,3 | 2 |
| Tupungatito | 103,4 | 68,1 | 264,5 | 67,6 | 469,7 | 69,1 | 145,9 | 4 |
| PlanchonPeteroa | 65,7 | 41,8 | 174,7 | 43,6 | 320,4 | 13,6 | 98,7 | 2 |
| NevadosDeChillan | 52 181,6 | 32 976,5 | 35 527,3 | 33 525,1 | 45 272,1 | 30 059,8 | 27 012,3 | 8 |
| Copahue | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0 |
| Llaima | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0 |
| Villarrica | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0 |
| PuyehueCordonCaulle | 332,7 | 191,4 | 426,0 | 195,7 | 1 426,7 | 115,4 | 269,4 | 5 |
| Chaiten | 1,1 | 0,7 | 4,3 | 0,6 | 25,9 | 0,1 | 1,4 | 1 |

## Último año (GJ)

| Volcán | Hoy: cada pasada por 6 h | **Propuesta: noche por 24 h** | Noche, sólo pasadas con calor | Semanal, todas (Coppola) | Semanal, sólo con calor | Trapecios | Propuesta, sólo VIIRS 375 | Máx. detecciones en una noche |
|---|---|---|---|---|---|---|---|---|
| Isluga | 3 128,2 | 1 532,3 | 5 851,3 | 1 503,3 | 7 201,9 | 659,0 | 3 369,5 | 4 |
| Lascar | 22 951,7 | 10 853,4 | 18 608,5 | 10 389,7 | 20 961,2 | 6 496,8 | 12 762,3 | 8 |
| Lastarria | 788,1 | 378,5 | 2 057,5 | 367,8 | 2 902,3 | 46,8 | 951,7 | 3 |
| Tupungatito | 2 344,9 | 991,2 | 3 624,3 | 968,0 | 5 315,1 | 254,4 | 2 244,7 | 5 |
| PlanchonPeteroa | 967,8 | 416,7 | 2 363,6 | 405,3 | 4 326,0 | 59,5 | 981,0 | 4 |
| NevadosDeChillan | 177 226,2 | 91 167,6 | 98 131,6 | 91 292,9 | 121 368,5 | 83 336,2 | 79 241,6 | 12 |
| Copahue | 19,6 | 7,8 | 78,4 | 7,2 | 548,6 | 1,0 | 10,4 | 1 |
| Llaima | 55,2 | 23,8 | 167,9 | 20,2 | 1 175,1 | 6,7 | 20,7 | 2 |
| Villarrica | 616,3 | 230,8 | 1 837,4 | 224,6 | 7 416,8 | 189,1 | 368,4 | 2 |
| PuyehueCordonCaulle | 7 448,9 | 2 909,1 | 7 291,1 | 2 829,9 | 14 117,7 | 607,4 | 4 480,7 | 8 |
| Chaiten | 384,1 | 138,9 | 900,3 | 133,8 | 2 746,1 | 38,5 | 326,5 | 4 |

## Toda la serie cargada (GJ)

| Volcán | Hoy: cada pasada por 6 h | **Propuesta: noche por 24 h** | Noche, sólo pasadas con calor | Semanal, todas (Coppola) | Semanal, sólo con calor | Trapecios | Propuesta, sólo VIIRS 375 | Máx. detecciones en una noche |
|---|---|---|---|---|---|---|---|---|
| Isluga | 8 578,8 | 4 068,6 | 13 056,4 | 3 966,3 | 15 544,6 | 1 608,0 | 8 312,0 | 6 |
| Lascar | 89 586,9 | 41 056,1 | 64 359,6 | 39 793,4 | 71 196,2 | 26 812,7 | 46 409,1 | 8 |
| Lastarria | 1 909,4 | 886,8 | 4 619,2 | 855,7 | 5 917,9 | 105,2 | 2 227,8 | 3 |
| Tupungatito | 4 922,1 | 2 028,8 | 7 765,4 | 1 979,1 | 10 938,2 | 455,7 | 4 551,4 | 5 |
| PlanchonPeteroa | 4 656,7 | 1 876,4 | 7 252,1 | 1 815,8 | 11 532,6 | 795,3 | 3 326,4 | 7 |
| NevadosDeChillan | 177 228,2 | 91 168,3 | 98 139,6 | 91 293,6 | 121 424,2 | 83 336,4 | 79 243,2 | 12 |
| Copahue | 115,9 | 45,2 | 338,4 | 42,4 | 1 606,3 | 6,1 | 104,4 | 3 |
| Llaima | 79,2 | 32,7 | 263,9 | 28,7 | 1 847,1 | 8,9 | 43,0 | 2 |
| Villarrica | 752,2 | 281,0 | 2 330,8 | 273,1 | 8 886,0 | 195,5 | 485,1 | 2 |
| PuyehueCordonCaulle | 17 364,0 | 6 458,0 | 15 177,1 | 6 314,4 | 29 790,8 | 1 120,2 | 9 459,0 | 9 |
| Chaiten | 889,2 | 313,6 | 1 821,8 | 305,9 | 5 666,8 | 62,3 | 711,1 | 6 |
