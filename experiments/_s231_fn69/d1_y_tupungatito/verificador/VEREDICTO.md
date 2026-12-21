# VEREDICTO del verificador independiente: causa de las 69 D1 (MIROVA alerta y no publicamos)

**Hora del servidor al cerrar:** Sun Dec 20 12:42 UTC 2026 (`date -u`). Verificador: sesión Sonnet 5.5, contexto limpio.

## Qué miré y qué NO miré

Miré (todo con código mío en `C:\vrp-trabajo\temporales\s230\fn69\verificador\scripts\`, salidas en `C:\vrp-trabajo\temporales\s230\fn69\verificador\salidas_mias\`):
- Preregistro sellado y su agregado (`PREREGISTRO_sellado.md`, `PREREGISTRO_con_tupu.md`), las 69 filas D1 de `unidades.csv`, los records de `discrepancias\main\` (commit b66b3d78), las funciones del repo, el consolidado de MIROVA.
- Los 78.639 records de los 11 volcanes para el nulo (pasadas sin alerta de nadie) y para la tasa de marcas de cráter.
- Los gránulos crudos de NODD (I4, I5, GITCO, DNB, GDNBO) de NOAA-21 06:27 y NOAA-20 05:41, y 10 alturas de OpenTopoData (SRTM 30 m).
- Los datos del PR #1378 que están en `fn69\pr1378\` y los records de hoy en `fn69\hoy\`.

Orden: escribí `CAMINOS.md` (10 caminos, sha256 y hora al final: 12:24:38 UTC) antes de abrir `salidas\`. Clasifiqué las 69, calculé el nulo, la semántica de la distancia y Tupungatito **antes** de abrir `d1_clasificadas.csv`. Después abrí `tabla69.md`, `posthoc_k2_salida.txt`, `dia_fuera_salida.txt`, `pr1378_no_pub_salida.txt` y las salidas `tupu_*`. No abrí `INFORME_cuerpo_a.md` ni `INFORME_cuerpo_b.md` ni ningún `INFORME`.

NO miré: el M13 y el M15 (ya no existen en NODD); los gránulos de MODIS ni de VIIRS de las otras 68 pasadas (sólo records); las imágenes de MIROVA; el estado de #1378 en GitHub (sólo el JSON que dejó la sesión); `origin/main` de hoy por git (sólo la copia `fn69\hoy\`); no ejecuté ni leí los guiones de `fn69\scripts\`.

## Resultado en una pantalla

1. **Mi clasificación K1 a K7 coincide 69 de 69 con la del estudio** (K1 10, K2 10, K4 5, K5 40, K6 3, K7 1; mismos márgenes y mismos rangos del 7 x 7). Código aparte, misma regla: la implementación está bien.
2. **La regla de fondo resiste las pruebas duras.** El margen < 1 es condición necesaria de no alertar (0 de 65.538 records sin alerta tienen margen >= 1). El nulo funciona: en 19.887 pasadas sin alerta de nadie el margen >= 0,75 aparece en 2,8 %; bajo ese nulo se esperaban 0,64 casos de K5/K6 y hay 43. La celda decisiva cae en el anillo de MIROVA en 42 de 44 casos (por azar: 14).
3. **La distancia de MIROVA es la del píxel alertado más lejano desde (X0, Y0)**: acierta en 98,7 % de 1.601 pasadas coincidentes. Eso confirma K2: en 8 de 10 el cúmulo lejano NO lo alertó MIROVA; en 2 de 10 (Láscar 09-04, Planchón-Peteroa 08-15) la clase desde (X0, Y0) es cumbre y hoy se publicarían.
4. **Lo que está flojo** (hallazgos V1 a V7): (V1) K3 no se puede evaluar en 60 de 69 porque esos records no traen las marcas de cráter y el estudio las lee como cero; (V2) el K5 de Chaitén MODIS 1,07 MW no está respaldado por su celda decisiva; (V3) el K7 de Villarrica tiene medio cuadro sin dato; (V4) 4 de los 5 K4 no son SIN DATO del todo: el píxel de MIROVA cae fuera de **nuestra caja sensible**; (V5) 5 de 14 filas con OCR cambian de clase según qué distancia de MIROVA se use; (V6) hay 4 alertas de >= 1 MW de enero y febrero y 12 de antes del 1-sep que ni el estudio ni #1378 cubren.
5. **Tupungatito 2026-07-31 06:24:** el exceso de +4 a +13 K está sólo en M13. En I4 e I5 de la misma pasada el parche no se distingue del entorno de igual altura. No hay calor volcánico respaldado. Certeza MEDIA (sin M13 no se cierra).

## Hallazgos

### V1. K3 (cráter no medido) no es evaluable en 60 de 69 records; el estudio lo lee como "no hay marca"
- Qué pasa: `crater_sin_posicion` y los contadores `px_*` sólo existen en 9 de los 69 records (los 10 de perfil `mirova_equivalent`, menos uno). Los 59 `_s172_retro_paquete` y el de NdC MODIS 11-12 01:15 no traen ninguna de esas claves. El propio código dice que ausente es "no medido, no cero" (`pipeline\mirova_v750_codigo.py`, docstring de `dato_faltante_crater`, y el de `calcular_vrp_granulo`). En `fn69\salidas\d1_clasificadas.csv` la columna `crater_cont` está vacía en 69 de 69 y la tabla no dice que K3 no se pudo mirar.
- Alcance: en los records que sí traen marcas, la pérdida real del cráter (saturación, hueco o cráter sin posición, sin contar bow-tie) es 0,8 % en MODIS, 2,4 % en V375 y 4,5 % en V750 (2.520 records nocturnos con marcas). Aplicado a los 60 ciegos: se esperan 1 a 3 K3 escondidos entre los K5/K6/K7. No cambia el cuadro, pero "K5 SOSPECHA fuerte" sin K3 evaluado es más fuerte de lo que se sabe.
- Reproducir: `python C:\vrp-trabajo\temporales\s230\fn69\verificador\scripts\v11_k3_base.py` (salida en `salidas_mias\k3_base.txt`) y `v01_inspeccion.py`.
- Confianza: 5.

### V2. K5 de Chaitén MODIS 2026-11-19 02:30 (1,07 MW) no lo respalda la celda decisiva
- Qué pasa: MIROVA dice 3,61 km desde (X0, Y0); la celda decisiva está a 2,24 km (paso de MODIS 1 km: |diferencia| 1,37, no compatible). El margen 0,84 es una cota superior para el píxel de MIROVA, no una medida de él. De las 26 celdas del anillo que caen dentro del 7 x 7, sólo 4 están en la caja sensible 5 x 5; las otras 22 usan el umbral conservador (NTI 0,02 contra 0,0058 en la sensible de ese record). La tabla dice "vimos la celda al 84 % del umbral" y la clasifica SOSPECHA fuerte; es el único >= 1 MW de las 5 que queda sin respaldo propio. Los otros 4 (NdC MODIS, margen 0,88 a 0,97) sí lo tienen: su celda decisiva está en el anillo.
- Reproducir: `scripts\v02_clasificar.py` (columna `dec_compat`), `scripts\v05_anillo_zonas.py`, fila 68 en `salidas_mias\v05_anillo_zonas.txt`.
- Confianza: 5. (Existen #1107 y #1109 sobre este caso; no los leí.)

### V3. K7 de Villarrica MODIS 2026-09-25 08:05 (0,90 MW): medio cuadro sin dato
- Qué pasa: `celdas_sin_dato` = 1.299 de 2.601 (50 %). La celda decisiva (margen 0,20) está a 2,24 km de (X0, Y0); MIROVA dice 0,00 km, y las 5 celdas del anillo están en el 7 x 7. No se puede saber si esas celdas tenían contraste o eran NaN (el record sólo guarda la mejor celda con dato). "No vimos nada (20 %)" puede ser "no vimos esa celda". Debería rotularse como K3 probable o SIN DATO, no SIN EXPLICACIÓN.
- Reproducir: `salidas_mias\v05_anillo_zonas.txt` fila 42; `salidas_mias\clasificacion_v02.txt`.
- Confianza: 3 (SOSPECHA; sin el gránulo no se cierra).

### V4. De los 5 K4, 4 dicen algo con sólo la geometría: el píxel de MIROVA cae fuera de nuestra caja sensible
- Qué pasa: K4 se rotula "fuera del 7 x 7, SIN DATO (pide el gránulo)". Pero la caja sensible no es el 7 x 7. Contando las celdas del anillo (distancia de MIROVA +-1 paso) por zona:
  - Cordón Caulle V750 2026-08-22 06:18 (0,65 MW, 2,25 km): 0 de 37 celdas en nuestra caja sensible (`crater`, 7 x 7 en el cráter, a 7,6 km de X0, Y0); 31 de 37 están dentro del 7 x 7 central de la caja `def` (la matriz de ejemplo del .m). Ahí nuestro umbral NTI es 0,02 contra 0,003 de la zona sensible (y 0,01 contra 0,003 el ETI). Es una causa de ROI, no de ruido.
  - Cordón Caulle V375 2026-04-08 (0,07 MW, 2,25 km): 0 de 73 celdas sensibles.
  - Chaitén V375 2026-08-02 y 2026-10-11: 5 de 121 y 4 de 129 celdas sensibles.
  - Láscar V375 2026-08-17: 26 de 107 celdas sensibles, todas fuera del 7 x 7 (ésta sí es SIN DATO real).
  Nada de esto prueba que la caja de MIROVA para Caulle sea `def`; sólo que el sitio donde MIROVA alerta cae donde nuestra caja `crater` es conservadora.
- Reproducir: `scripts\v24_def_vs_nuestra.py`, salida `salidas_mias\v24_def_vs_nuestra.txt`.
- Confianza: 4.

### V5. Cinco de las 14 filas que tienen OCR cambian de clase según la distancia que se use
- Qué pasa: 14 de las 69 tienen además una fila OCR de MIROVA. En 5 la distancia OCR difiere de la tabla en 1,6 a 4,4 km y la clase cambia: Láscar V375 08-17 (K4 a K7), Lastarria V375 08-09 (K2 a K5), Cordón Caulle V375 06-14 y 11-07 (K5 a K4), Chaitén V375 04-08 (K5 a K4). El estudio usa "tabla sola" por regla previa y no lo declara como sensibilidad. Cuál de las dos es correcta: SIN DATO.
- Reproducir: `scripts\v21_ocr.py`, `salidas_mias\v21_ocr.txt`.
- Confianza: 3.

### V6. Alertas de >= 1 MW que ni las 69 ni #1378 cubren
- Qué pasa: de las 728 alertas de >= 1 MW de MIROVA en los 11 volcanes en 2026, 139 no tienen unidad en `unidades.csv` y 85 no tienen record nuestro a 7 min. Desglose de esas 85: 73 del 1-sep al 25-nov (72 Chillán, 1 Láscar), cubiertas por los datos de #1378 (con las 3 diurnas no publicadas ahí, márgenes 0,985, 0,936 y 0,761, y el NdC MODIS 11-13 que ya está en las 69); **12 de antes del 1-sep** que #1378 no toca: Láscar V375 de día en 2026-02-10, 02-14, 02-21, 02-27, 03-07, 03-13 (dos), 03-14 y 03-19 (1,12 a 3,17 MW), Villarrica V375 08-17 (1,86), Villarrica MODIS 05-29 (1,83) y Chillán MODIS 03-17 (1,06). Las 4 de febrero quedan fuera de la ventana del estudio (parte el 2026-03-01): el estudio cuenta 8 antes del 1-sep, son 12.
- Una más con record: Chillán V375 2026-11-28 18:54 (3,58 MW): tenemos record (perfil `_s172_retro_s217dia`, vrp 0), margen 0,957, celda decisiva a 0,67 km y MIROVA a 0,38 (paso 0,375: compatible). Es K5, igual que dice el estudio.
- Confianza: 4. Reproducir: `scripts\v09_grandes.py`, `v10_sinunidad.py`, `v23_pr1378.py` (`salidas_mias\sin_unidad.txt`, `v23_pr1378.txt`).

### V7. Tupungatito 2026-07-31 06:24 (NOAA-21 V750, 1,362 MW): lectura del crudo
Con los criterios del agregado del preregistro. Todo con `scripts\v13` a `v16` y `v19`; figuras en `C:\vrp-trabajo\temporales\s230\fn69\verificador\figs\`.
- **Dónde cae:** 8 celdas de 750 m a 6,4 a 7,8 km de (X0, Y0) y 5,4 a 7,5 km del cráter, en el flanco este del macizo del Tupungato. Alturas SRTM de los 8 centros: 4.948 a 6.488 m (el cráter, 5.209 m). El parche está en el percentil 99 de altura dentro de 15 km. La pendiente este es de 21 a 31 grados; el azimut del sensor es -86 grados (el satélite queda al oeste, según la convención del archivo), así que se mira una ladera que baja alejándose del satélite a un cenit de 58,9 grados: ángulo local cercano a rasante (SOSPECHA, no verificado con M13).
- **I4 (3,74 µm) e I5 (11,45 µm), misma pasada, 375 m:** en los píxeles a menos de 0,8 km de los 8 centros (n = 19), I4 mediana 233,6 K, media 233,0; entorno de la misma altura +-250 m (n = 110): media 231,9; diferencia +1,1 K con desvío por píxel 2,1 a 2,9 K. I5: 232,5 contra 232,4 (diferencia +0,1). I4 menos I5: +0,5 en el parche contra -0,5 en el entorno de igual altura; con un radio de 1,2 km la diferencia baja a +0,4. Los 8 píxeles M13 dicen 234,7 a 244,3 K (fondo 231,0); en esos mismos sitios el I4 medio por píxel M13 es 232,0 a 234,0 K y el máximo 233,6 a 236,5 K. En el centro del parche (M13 244,3 K) el I4 es 232,5 K (n = 4, máx. 235,5). Un exceso real de +13 K en 3 a 8 píxeles de 750 m aparecería en I4 y no aparece.
- **I4 menos I5 y relieve:** no es contraste de superficie (roca o suelo), porque I5 no es más tibio; el residuo de I5 contra altura del parche es -0,1 K. No es nube: I5 no es más frío ni más tibio que el entorno; la DNB (luna al 97 %, cenit lunar 19,5 grados) da 19,7 contra 18,8 nW/cm2/sr (+5 %), sin el contraste que da una nube bajo luna llena. No hay salto de uno o dos píxeles en I4 con I5 plano.
- **NOAA-20 05:41 (casi nadir, 5 grados):** 60 píxeles I en el parche, I4 234,7 K contra 236,0 K en el entorno de igual altura (más frío, -1,3 K), I5 234,4 contra 235,6. Sin calor. Nuestro record de esa pasada también es 0.
- **Contexto que cambia la lectura:** (a) MIROVA publica 0 en ese paso (06:24:02 RUTINA, 0 MW). (b) La ROI de Tupungatito V750 es `sens` (todo el 21 x 21 sensible); las 8 celdas caerían en zona conservadora (umbral NTI 0,02 contra 0,003) con la caja `def`. Con M15 igual al fondo, el contraste NTI de los 8 píxeles M13 es 0,0048 a 0,0228: sólo el más caliente (244,3 K, 0,0228) pasaría 0,02. Como M15 ya no existe, esto es una cota (SIN DATO del M15). (c) Alerta con n >= 8 píxeles sólo esta vez en 2.628 pasadas nocturnas V750 del volcán (las otras con alerta tienen 1 a 4 píxeles).
- **Conclusión:** calor volcánico: no respaldado (I4 e I5 no lo muestran, el cráter está a 5 a 7 km). Nube o contraste de superficie: no respaldados. Mejor explicación disponible: artefacto o exceso propio de M13 en escena muy fría y geometría rasante, ayudado por la ROI `sens`. **Certeza MEDIA**: dos líneas coinciden (I4/I5 de la misma pasada, DNB) pero la tercera, otra pasada, sólo aporta que no hay calor 45 minutos antes con otra geometría. No se puede saber sin el M13: si el exceso está en un par de píxeles M13 de un solo detector, qué hizo la interpolación al UTM, ni cuánto de los +4 a +13 K es radiancia real.
- Confianza: 3 a 4 según la afirmación (el "I4 no lo ve" es 4; la causa M13 es 2).

## VERIFICADO LIMPIO (contra qué vara)

- **Reimplementación K1 a K7:** 69 de 69 iguales, márgenes y rangos 7 x 7 iguales (`scripts\v17_comparar.py`). La celda decisiva de los 69 records cae dentro de mi ventana 7 x 7 (69 de 69: misma celda central).
- **Pareo:** 1 fila de MIROVA por unidad dentro de 10 min, y a 0 a 2 s de nuestra pasada (`v06_pareo.py`); un record por unidad (`v00_cargar.py`); las 69 son `ALERTA_TERMICA`.
- **Records de hoy:** 0 de 69 cambiaron (vrp, píxeles, celda decisiva, `processed_utc`, régimen) entre el commit del estudio y `fn69\hoy\` (`v22_hoy.py`).
- **Umbrales 0,75 y 0,40:** el nulo los avala. En TN de la misma terna volcán y sensor, P(margen >= observado) tiene mediana 0,011 en los K5 y ninguno pasa de 0,10 (`v20_pvalores.py`). En el diurno de Chillán MODIS (n = 51 TN) P es 0,02 a 0,08 por caso, más flojo que de noche, pero el producto de las 5 probabilidades es menor que 1e-5. La regla de K5z no se activa nunca (la celda decisiva siempre es de zona 2).
- **Margen como medida de cercanía (A116):** 0 de 65.538 records sin alerta tienen margen >= 1 (máximo 0,99988); con alerta, 9.199 de 10.888 lo superan (el resto alerta fuera del 7 x 7). Así que margen cerca de 1 sí significa casi alertar (`v04_margen_vs_alerta.py`).
- **K1 D-9:** 10 casos, todos V375 con <= 0,05 MW (incluye 0,05 de Chaitén). Es el corte de la regla vigente.
- **K2:** en 10 de 10 hay un píxel nuestro a +-1 paso de la distancia de MIROVA; la semántica "píxel alertado más lejano" está validada (98,7 % en 1.601 pasadas; sólo 51 % si se usara el más cercano) (`v08_semantica_dist.py`). En 8 de los 10 el cúmulo más radiante es un píxel lejano (8 a 25 km desde X0, Y0) que MIROVA no alertó; en Láscar 2026-09-04 (4,60 km, radio 5) y Planchón-Peteroa V750 2026-08-15 (2,02 km, radio 3) el cúmulo es cumbre desde (X0, Y0) y hoy se publicarían (`v07_k2.py`).
- **Rangos de distancia:** el redondeo de la distancia MIROVA no casa a la celda exacta en VIIRS (0 % a 0,011 km), así que la tolerancia de +-1 paso es necesaria y suficiente (MIROVA mide desde el centro de su celda central).
- **>= 1 MW entre las 69:** son 5 (Chillán MODIS 10,26; 8,17; 8,14; 3,46; Chaitén MODIS 1,07), las 5 en K5, ninguna en K4 ni K7. Con la corrección de V2 una queda sin respaldo propio.
- **Preregistro:** sha sellado 0fc1b8d3 a las 12:04:09 GMT, antes de la clasificación (09:09 hora local).

## SIN DATO

- Qué hacía el M13/M15 de Tupungatito 2026-07-31 (no existe en NODD).
- Margen del píxel real de MIROVA en los 5 K4 y en los K5 con celda decisiva fuera del anillo (V2, V3): sólo el gránulo lo da.
- Si la distancia de la tabla o la de la fila OCR de MIROVA es la correcta en las 5 filas de V5.
- Si en los 60 records ciegos hay cráter no medido (V1): pide reprocesar con las marcas o leer el gránulo.
- Si la caja `def` es la de MIROVA para Caulle (V4) y para Tupungatito (V7): no está publicada.
- Estado real de #1378 en GitHub (sólo se leyó el JSON de `fn69\pr1378\`).
