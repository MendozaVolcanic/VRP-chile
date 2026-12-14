# Veredicto del verificador independiente (S223, destellos SAA en VIIRS 375)

Mi código está en D:\vrp-trabajo\temporales\s223\ruido_saa\verificador\ (v1 a v11). Los números salen de ejecuciones mías, no de las salidas del análisis.

## 1. Fuentes
Los PDF ya no están en `documentacion\`; leí los textos en `C:\Users\nmend\OneDrive\Escritorio\claude\Biblioteca\texto\`. CONFIRMADO: 15 a 30 K en I4 e I5 sin efecto (Schroeder p.4); filtro sólo a aislados nocturnos, M13 menor que 1 K sobre todos los vecinos, omisión en antorchas (p.7); ATBD: región 110° O a 11° E y 7° N a 55° S (p.6), 2 K y paso a «sin fuego» (p.12). Matiz: el ATBD agrega el M13 por máximo con datos sin agregar; el análisis usa la media del SDR, así que «NASA quitaría» es emulación.

## 2. Cifras reproducidas

| Cifra | Análisis | Mía | Coincide |
|---|---|---|---|
| Alertas nocturnas V375 11 / 32 | 8087 / 3841 | 8087 / 3841 | sí |
| De un píxel 11 / 32 | 1820 / 2038 | 1820 / 2038 | sí |
| Aisladas (c2) 11 / 32 / total | 606 / 1651 / 2257 | 606 / 1651 / 2257 | sí |
| Lugar único / recurrente | 1524 / 733 | 1524 / 733 (con su regla de 3 x 3 sobre cualquier alerta) | sí |
| Destello, todas, 11 / 32 | 169 / 274 | 169 / 274 | sí |
| Destello publicadas 11 / 32 | 43 / 16 | 43 / 16 | sí |
| Destello 1 MW o más 11 / 32 | 32 / 62 | 32 / 62 | sí |
| NASA quitaría todas 11 / 32 | 168 / 219 | 168 / 219 | sí |
| NASA quitaría publicadas / 1 MW (11) | 123 / 1 | 123 / 1 | sí |
| Sólo nosotros por destello (tabla / comb) | 5 / 2 | 5 / 2 | sí |
| P1 y P2 de la validación | 76/140 y 8/213 | 76/140 y 8/213 | sí |

Los conteos se reproducen; el problema es su interpretación.

## 3. Física de r
Índice y signo CORRECTOS: en 286 controles de calor real, el píxel M (f//2, c//2) es el máximo de M13 (+2,74 K sobre sus vecinos) y los ocho desplazamientos dan entre -5 y -8,5 K (v9). k = 0,9 es cota baja razonable hasta unos 1200 K.
Defecto real: con Planck, un exceso real de dT4 de 5 K da sólo +0,7 K en M13 y de 10 K, +1,5 K (v, fondo 265 a 285 K). Con r < 0,3 el umbral cae en 0,2 a 0,45 K, dentro del ruido y la textura del terreno. Con dT4 entre 5 y 10 K r no discrimina, y la regla (dT4 >= 5 K) los admite. Además la mediana de 8 vecinos baja r cuando el calor es extenso (SIN CUANTIFICAR).

## 4. Errores de lógica y honestidad
- **Validación P1 fracasó** (54,3 % contra 90 % preregistrado); el preregistro dice que entonces la regla no se recomienda. Sólo por distancia (>3 km) da 124/140 = 88,6 %, también bajo 90 %. La variante «estricta» (109/117 = 93 %) se ajustó mirando las 16 excepciones de esos mismos datos, no es validación.
- **Publicadas sobrestimadas.** De los 43 destellos publicados del grupo 11, 39 están a 3 km o menos del cráter, 30 tienen dT5 >= 1 K (I5 sube, contra Schroeder) y sólo 7 llegan a dT4 >= 15 K (5 con dT5 < 1). Los 5 «sólo nosotros explicados» tienen dT4 de 5,7; 5,8; 5,7; 6,3 y 13,3 K: ninguno alcanza 15 K. La cifra defendible es entre 0 y 2, no 5.
- **Doble conteo entre volcanes con cajas solapadas**: 53 píxeles físicos aparecen en 2 o más alertas (28 mezclan 11 y 32). En el grupo 32, 274 destellos son 253 píxeles distintos; 1 MW o más: 62 son 56. En el 11 no hay duplicados.
- 58 alertas sin píxel medible (4 %) cuentan como «no destello»: subestima levemente.
- Vecinas incluye MODIS y V750 de otros satélites; sensibilidad nula (606/1651 contra 608/1659 sólo V375).

## 5. Inspección de recortes (v10, semilla 5150, `recortes_destello.png`, `recortes_no.png`)
Destello: 9 de 10 correctos (un píxel I4 aislado con I5 y M13 planos, 18 a 47 K, a 8 a 25 km). Mal clasificado: D_Isluga_NOAA20_2026-10-10T0506 (dT4 6,7 K, dT5 2,8 K, a 0,8 km): se ve en I5, es calor. No destello: 10 de 10 plausibles (calor cerca del cráter con I5 elevado).

## Conclusión
Para alertas lejanas y de 1 MW o más (dT4 grande) la señal es sólida. Para las publicadas del 11 el 5,8 % es un techo inflado por dT4 de 5 a 10 K, donde r no tiene poder.
