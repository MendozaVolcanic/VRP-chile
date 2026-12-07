# Veredicto del verificador independiente, PR #1212 (diagnóstico de las 3 pérdidas MODIS diurnas de Chillán)

**APROBAR CON CAMBIOS** (de redacción; la conclusión y la recomendación de no tocar `pipeline/` se sostienen).

Qué hice: bajé los 6 scripts de `origin/s214-chillan-dia`, extraje `pipeline/` de `origin/main` (da6ac327c) a
`D:\vrp-trabajo\temporales\s214-chillan\verif_1212\repo`, y corrí `analizar_grillas.py` sobre las 30 grillas npz del run
47727186116. Mi salida (`mi_analisis.txt`) es idéntica, byte a byte, a `salida_analisis.txt` del PR. El `.m` lo leí local
en `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s158_d17_diseno\osf_codigo_mirova\MIROVA_VIIRS750_hotspot_detection.m`.

## Tabla de afirmaciones

| Afirmación del PR | Mi número (mi corrida) | Estado |
|---|---|---|
| (a) Cocientes NTI 0,972 / 0,913 / 0,883 | 0,971624 / 0,91293 / 0,883128; ETI 1,154 / 1,002 / 0,923; manda NTI en las 3 | CONFIRMADO |
| (a) Piso 0,02 no manda | `piso=ninguno` en 30 de 30 corridas | CONFIRMADO |
| (a) NTI máximo de la región sensible bajo K1 | -0,780 / -0,794 / -0,788 (K1 -0,5 del `.m`, -0,6 del paper) | CONFIRMADO |
| (a) 0 celdas sin dato; día claro | 0 celdas sin dato; cenit solar 50,2 / 68,8 / 56,8 grados, dayflag 1 en las 28 | CONFIRMADO |
| (b) Constantes diurnas del port = `.m` | `.m` l. 177-199: K1 -0,5, s 15 y 15, pisos 0,02 (NTI y ETI, ambas regiones); port `detectar_mirova` idénticos; std con N-1, corte -0,1, 3 × 3 con relleno de ceros: iguales | CONFIRMADO, con matiz: el `.m` local es el de VIIRS 750; para MODIS la igualdad es por Tabla 1 (C1 0,02, C2 15 de día, K1 -0,6) y por D36 |
| (b) Tabla 1 leída en la imagen | la imagen es un recorte sin la columna de nombres de fila; la capa de texto de `sp426_5.txt` pierde los signos. Los valores diurnos 0,02 y 15 coinciden | CONFIRMADO, imagen incompleta |
| (c) Control "30 de 30" | local = Actions en 30 de 30, pero es el mismo código sobre la misma grilla en memoria (sólo prueba guardar y leer). Lo independiente es el record publicado: 29 de 30; el que falla (30-nov 20:50) es Standard 0,883 contra NRT 0,774, y el NRT se reproduce exacto (0,774418) | REAL, pero la cifra fuerte es 29 de 30 contra el record; el 30 de 30 es parcialmente circular |
| (c) NRT peor que Standard | git: 29-nov NRT 0,880815 (5cefcbde2); 30-nov NRT 0,774418 (8ceaa20b3) | CONFIRMADO |
| (d) Palancas | 3 × 3: recupera 2 (13-nov, 29-nov), 2 falsas alarmas (31-oct, 8-nov). 5 × 5: 2 y 3 (+12-nov). 1 % extremo: 3 y 4 (+30-nov 12:30) | CONFIRMADO |
| (d) Ninguna palanca es del `.m` | el `.m` calcula mu y sd sobre toda la población, sin sacar nada | CONFIRMADO |
| Mismo gránulo que MIROVA | cenit de vista 20 de 20 a menos de 1 grado del ZEN de MIROVA | CONFIRMADO (indicio fuerte, no prueba de gránulo) |
| Sin cambios en `pipeline/`, `data/`, `frontend/` | el diff toca sólo `probe-s185-l1b.yml` y `experiments/_s214_chillan_dia/` | CONFIRMADO |
| (f) Cero guiones largos o medios | 0 en las 2824 líneas añadidas, 0 en título, cuerpo y mensajes de commit (leídos en UTF-8) | CONFIRMADO |

## (e) Causas alternativas que el PR no midió y yo sí (con lo que hay en las grillas guardadas)

Scripts: `alt_remuestreo.py`, `alt_ventana.py`, `alt_ventana_grande.py`, salidas `*_salida.txt` en esta carpeta.
Referencia: MIROVA alerta = categorías `ambos` y `solo_mirova` (15 pasadas con tabla de 27). La vía actual: 12 aciertos, 3 falsas alarmas, 3 pérdidas.

| Causa alternativa | Resultado | Lectura |
|---|---|---|
| Interpolador de la grilla: vecino más cercano | recupera 13-nov (1,532) y 30-nov (1,243), pierde la 29-nov (0,599); 12 aciertos, 6 falsas alarmas, 3 pérdidas | no recupera las 3 y duplica las falsas alarmas |
| Promedio por celda | recupera 13-nov (1,552) y 30-nov (1,199), no la 29-nov (0,821); 14 aciertos, 7 falsas alarmas, 1 pérdida | idem; sin ganador limpio |
| Rama `min` del paper literal ("C1 o mu + C2 sd", sólo piso 0,02) | alerta en las 27 pasadas con tabla: 15 aciertos, 12 falsas alarmas, 0 negativos correctos | descartada: MIROVA no es sólo piso |
| Ventana menor (41 y 31) | las 3 pérdidas bajan (29-nov 0,777 y 0,629); aciertos 8 y 5 | peor |
| Ventana mayor (61, esquinas fuera del recorte de 30 km) | 13-nov 1,000, 29-nov 0,931, 30-nov 0,910; 13 aciertos, 5 falsas alarmas, 2 pérdidas | mueve 3 a 4 %, no resuelve; tamaño de ventana de MIROVA MODIS no medible aquí |
| Dayflag / umbral día-noche | las 28 con cenit solar menor a 69 grados | descartada |

Esto refuerza la conclusión del PR: el margen de la celda cambia 30 a 60 % según el interpolador, mucho más que el 3 a 23 % que falta,
y ninguna variante reproduce las 3 pérdidas sin sumar falsas alarmas. No medible con lo que hay: la geolocalización NRT de LANCE con otra versión del MxD03, y el orden de pases en MIROVA.

## Cambios pedidos (redacción, no de código)

1. En "SIN DATO": "MIROVA necesitaría una σ 3 a 23 % menor" es incompleto. Un cambio escalar de la σ no explica las dos
   direcciones: 3 pasadas `solo_via` tienen margen 1,18 a 1,32 (MIROVA no alerta) y las 3 `solo_mirova` 0,88 a 0,97 (MIROVA sí). La diferencia
   está en los valores de celda (ruido de remuestreo y fase), no en un umbral global. Decirlo.
2. Control: presentar el 29 de 30 contra el record publicado como el control independiente, y el 30 de 30 contra Actions como control de guardar y leer.
3. Agregar una línea con el interpolador y la ventana (mis números arriba) a "Descartado", o decir que no se midieron.
4. Aclarar que el `.m` citado es el de VIIRS 750 y que para MODIS se asume por Tabla 1 y D36.
5. Opcional: el recorte de la Tabla 1 no trae los nombres de fila; adjuntar el recorte completo.
