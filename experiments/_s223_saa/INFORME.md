# Destellos de la Anomalía Magnética del Atlántico Sur en las alertas nocturnas VIIRS 375 de la vía (S223)

2026-12-14. Sólo laboratorio: no toca la detección ni ningún valor publicado. Todas las cifras salen de los scripts de
`D:\vrp-trabajo\temporales\s223\ruido_saa\scripts\` (salidas `*_salida.txt` y `*.json` en la misma carpeta).
Figura para lámina: `D:\vrp-trabajo\temporales\s223\ruido_saa\figura_saa.png` (300 ppp, fondo blanco).
Verificador limpio (Sonnet): `D:\vrp-trabajo\temporales\s223\ruido_saa\verificador\VEREDICTO.md`.

## Respuesta corta

Sí hay destellos y se distinguen del calor en el dato crudo, pero casi no llegan a lo que ve el geólogo de turno. Censo
de 90 días [S226: decía «91», que es la retención de NODD desde el 14-sep; el censo cubre 90 días calendario] (15-sep a 13-dic de 2026; las 1.350 alertas nocturnas VIIRS 375 de la vía en 43 volcanes), con la
definición conservadora (salto de I4 de 15 K o más en un solo píxel, I5 plano, M13 sin respuesta):

| Conjunto | Alertas | Destellos seguros | Techo (regla amplia) |
|---|---|---|---|
| 11 volcanes, publicadas (cumbre) | 739 | **5 (0,7 %)** | 43 |
| 11 volcanes, publicadas de 1 MW o más | 177 | **1** | 2 |
| 11 volcanes, no publicadas («far») | 183 | **114 (62 %)** | 126 |
| 32 volcanes de la sombra, todas | 428 | **218 alertas, 199 píxeles (51 %)** | 274 |
| 32 volcanes, de 1 MW o más | 83 | **52 alertas, 47 píxeles** | 62 |
| Calor persistente junto al cráter (control) | 414 | **0** | 8 |
| «Sólo nosotros» frente a MIROVA (tabla / combinada) | 30 / 24 | **0 / 0** | 5 / 2 |

La protegida publicada que es destello: Planchón-Peteroa, NOAA-20, 2026-09-16 06:00 UTC, 3,1 MW a 2,3 km del cráter.
El filtro M13 de NASA, tal cual, quitaría en las publicadas 123 alertas, la mayoría calor débil real: no sirve aquí.

## El fenómeno y el criterio (fuente)

Sobre la anomalía (de 110° O a 11° E y de 7° N a 55° S; cubre todo Chile), partículas de alta energía golpean el
detector de I4 de noche y suben un píxel aislado 15 a 30 K sobre el fondo, con calidad «nominal», imitando un fuego;
I5 no se ve afectado (Schroeder et al. 2014, RSE 143:85-96, p. PDF 4, §2.1; ATBD VIIRS 375 m v1.0, p. PDF 6). NASA filtra
sólo píxeles nocturnos aislados: si el M13 del píxel de 750 m que contiene al de 375 m no supera en 1 K a todos sus
vecinos, baja a baja confianza (Schroeder 2014, p. PDF 6 y 7, §3.5; en el ATBD, 2 K, p. PDF 12). Los autores advierten
que el filtro pierde fuentes chicas sin señal en M13 (p. PDF 7).

## Qué se hizo

1. **Records** (copias de `origin/main` 4e325995e; 11 volcanes del NRT y 32 de la sombra, desde 2025-02-15): alertas de
   un píxel, aisladas (sin alerta en el V750 del mismo satélite ni en otra pasada de 20 a 180 min) y, entre ellas, las de
   «lugar único» (ninguna otra alerta a una celda o menos en todo el período).
2. **Crudo** (geometría de barrido, sin interpolar): I4, I5 y M13 alrededor del píxel alertado, desde los SDR de NOAA
   en NODD (AWS, anónimo, sin token: no compite con el NRT ni con LAADS). NODD conserva 91 días, así que se leyó el
   censo completo de la ventana en GitHub Actions (rama `s223-saa-nodd`, runs 49209034613 y 49210238590): 1.350 de
   1.350 alertas, 0 errores.
3. **Preregistro** sellado antes del crudo (`PREREGISTRO.md`, `SELLO.txt`), con dos enmiendas escritas antes de leer los
   datos que afectan. La definición conservadora es posterior al verificador (post hoc, `c15_conservadora.py`).

## Resultados

**Records (dos años).** 2.257 alertas aisladas de un píxel (606 en los 11, 1.651 en los 32). Las 1.524 de lugar único
caen en cualquier parte de la grilla de 50 km (mediana a 19,5 km del cráter; 5,5 % a 2,5 km o menos); las 733 que repiten
lugar están en el cráter (mediana 1,1 km). Tasa mensual estable, 9 a 17 por 1000 pasadas, sin tendencia
(`tiempo_salida.txt`), lo que sugiere que la ventana de 90 días [S226: decía «91», que es la retención de NODD desde el 14-sep; el censo cubre 90 días calendario] es representativa.

**Crudo: la firma de libro.** Las aisladas de lugar único (164) muestran un salto de I4 de 17,7 K en mediana, 15,7 K
sobre el más caliente de sus 8 vecinos, I5 casi plano (0,24 K) y M13 sin señal (−1,4 K respecto de su vecino más tibio).
El calor del control positivo sube I4 55 K, I5 4,6 K y M13 8 K.

**El filtro de NASA no discrimina con focos débiles.** Quitaría 99 % de las aisladas de lugar único, pero también 80 a
86 % del calor débil que se repite junto al cráter y 98,7 % de puntos al azar (nulo, 14.779 puntos).

**Lo que sí separa (panel B).** El píxel M13 contiene al I4, así que el calor real le entrega al menos 0,9 × (exceso de
radiancia de I4) / 4. Cociente observado/esperado: 90 % bajo 0,3 en las de lugar único y 6 % en el calor persistente.
El verificador confirmó índice y signo, y mostró el límite: con saltos de I4 de 5 a 10 K el calor real sube M13 sólo
0,7 a 1,5 K y el cociente cae en el ruido del terreno. Por eso la cifra principal exige 15 K o más (el mínimo del rango
de Schroeder) e I5 plano.

**Validación preregistrada de la regla amplia (5 K): falla.** En 495 alertas no vistas, P2 se cumple (3,8 % del calor
persistente sale destello; pedía 10 % o menos) y P1 no (54 % de las «destello» lejos del cráter y sin alerta en otra
pasada; pedía 90 %; sólo por distancia, 89 %). Por lo escrito antes de mirar, la regla amplia no se recomienda; queda
como techo. La conservadora no está validada en datos nuevos; su control es que no marca ninguno de los 414 casos de
calor persistente.

**Un destello puede ser una alerta grande (panel A).** La interpolación a la grilla reparte un salto de 30 a 60 K en 2 a
10 celdas. Guallatiri y Parinacota, NOAA-20, 2026-09-29 05:12: un solo píxel crudo a +50 K con I5 y M13 planos,
guardado como 4,3 y 4,1 MW en las dos grillas (un mismo píxel en dos volcanes; por eso se cuentan píxeles físicos).

**Dónde y cuándo (panel C).** Destellos seguros por 1000 pasadas: 57 a 111 en el norte (18 a 25° S), 3 a 69 entre 33 y
39° S, 0 a 12 al sur de 39° S, coherente con una anomalía más intensa hacia el norte. Todos entre las 04 y las 06 UTC.

**MIROVA.** Las 24 a 30 «sólo nosotros» de la ventana no se explican por destellos: son calor débil junto al cráter.

## Qué significa y qué propongo

- Geólogo de turno: en lo publicado, cerca de 1 de cada 150 alertas nocturnas VIIRS 375 es un destello (5 de 739). Se
  reconoce: un solo píxel, I5 plano, nada en VIIRS 750 de la misma pasada ni en otras pasadas de la noche.
- No adoptar el filtro M13 de NASA en producción ni en experimental tal cual: borra calor débil real.
- Antes de publicar los 32 sin rótulo: la mitad de sus alertas son destellos, incluidas 47 de 1 MW o más.
- Toda métrica que cuente alertas protegidas sin la clase de distancia cuenta destellos (30 de 218 en los 11).
- Experimental: probar la regla conservadora de forma prospectiva, preregistrada, en datos desde 2026-12-14.

## Límites

SDR de NOAA, no el L1B de NASA (misma cuenta digital, otra calibración); el filtro de NASA está emulado con el M13
del SDR, no con su agregación por máximo. Ventana de 90 días [S226: decía «91», que es la retención de NODD desde el 14-sep; el censo cubre 90 días calendario]. «Publicada» = clase «summit» en los 11 y distancia final
de 5 km o menos en los 32. El dato no distingue la SAA de otro ruido del detector de I4 con la misma firma. 265 alertas
no tienen cociente (206 con salto de I4 bajo 5 K, 59 por borde o dato faltante) y cuentan como no destello.

## Verificador (Sonnet, contexto limpio)

Reprodujo con código propio todas las cifras de los records y de la ventana (coinciden). Confirmó el criterio con
página. Hallazgos que cambiaron este informe: la regla amplia falló su validación y no debía sostener cifras; con saltos
de I4 de 5 a 10 K el cociente no discrimina (las 43 publicadas estaban infladas; las 5 «sólo nosotros» tenían saltos de
5,7 a 13,3 K); 53 píxeles físicos contaban en dos volcanes. En la inspección visual, 9 de 10 «destello» correctos y 10 de
10 «no destello» plausibles.

## Archivos

`scripts/`: c1 a c3 y c5 (records), c5b y c5c (censo y validación), c6 (medidas crudas, sellado), c7 (lector NODD),
c9 (figura), c10 (cociente M13), c11 a c15 (cuantificación, variante estricta, MIROVA, tiempo, conservadora). Crudo:
`censo\crudo\` y `validacion\crudo\` (1.350 recortes `.npz`, 18 MB).
