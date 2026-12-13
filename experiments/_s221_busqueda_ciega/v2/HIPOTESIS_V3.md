# Hipótesis para un posible v3 (post hoc, NO es un resultado)

Escrita el 2026-12-13 después de leer el resultado preregistrado del v2 en Lastarria y Copahue. Nada de esto se
preregistró, nada de esto decide nada, y salió de mirar los datos de los mismos tres volcanes (Cordón Caulle,
Lastarria, Copahue). Sólo sirve para escribir un v3 antes de mirar y probarlo en volcanes que el método no haya visto.
La decisión de hacer o no un v3 no está tomada.

## Qué se observó

El v2 pedía que un campo subiera las dos bandas (S = mín(I04 menos I05, I05)) y usaba la dilución con el cenit sólo
por su signo (R > 0, que cumple la mitad del nulo). Mirando después la magnitud de R (exceso de I04 menos I05 con cenit
≤ 40° menos el exceso con cenit > 40°):

| Volcán | Campo | R (K) | Celdas nulas con S > 0 y R mayor o igual | Nulo |
|---|---|---|---|---|
| Lastarria | Campo fumarólico 1 | 1,368 | 0 | 16.840 |
| Copahue | Termas de Copahue | 0,439 | 0 | 15.087 |
| Copahue | Las Máquinas | 0,255 | 36 | 15.087 |
| Cordón Caulle (visto) | Las Sopas | 0,342 | 5 | 6.325 |
| Cordón Caulle (visto) | El Azufral | 0,472 | 1 | 6.325 |
| Cordón Caulle (visto) | Cráter 2011 | 1,109 | 0 | 6.325 |

Fuente: `posthoc_R_salida.txt` (script `posthoc_R.py`). El verificador limpio llegó a lo mismo por su cuenta (hallazgo
V4 de `verificador/VEREDICTO.md`, `v_R_salida.txt`). El percentil 99,9 de R en el nulo fue 0,27 K en Lastarria y
0,33 K en Copahue.

Lo que compite con los campos bajo S son laderas que miran al norte o noreste (sol de la tarde en el hemisferio sur):
se calientan parejo, con m4 y m5 altos, pero su exceso casi no cambia con el tamaño del píxel (R de 0,01 a 0,21 K). Un
foco chico, en cambio, pesa menos en los píxeles grandes del borde del barrido, y eso es lo que mide R.

## Por qué no es evidencia todavía

- Un solo campo fuerte por volcán y la regla elegida después de ver cuáles separaban.
- R tiene más ruido donde hay pocas pasadas de cenit bajo; no se estandarizó por su error.
- Las Máquinas, el caso más débil y el más parecido a lo que se busca, queda al borde aun con R.
- Las pasadas de una misma noche no son independientes (2 a 4 por noche), y nada se probó con eso en cuenta.

## Cómo sería un v3 honesto (borrador, para escribir antes de mirar)

1. Criterio primario: R estandarizado por su ruido (diferencia de medias entre los dos grupos de cenit sobre su error,
   con remuestreo por noche, no por pasada), con el exceso I04 menos I05 sólo como signo.
2. Umbral y tasa de falsos medidos en el nulo por bloques espaciales, no con una normal ajustada al cuerpo (en el v2
   esa normal dejó el umbral sobre toda la tierra).
3. Validación en 2 o 3 volcanes no vistos con campos de coordenada citable (por ejemplo El Azufre de Planchón-Peteroa,
   Termas de Chillán y Aguas Calientes, Baños del Toro cerca del Llaima), con regla de cierre escrita: si no salen,
   se cierra la línea.
4. Costo esperado: unos 40 min de runner y ~17 GB de red por volcán en Actions, uno a la vez (el token es el del NRT),
   más ~30 min de análisis por volcán.
