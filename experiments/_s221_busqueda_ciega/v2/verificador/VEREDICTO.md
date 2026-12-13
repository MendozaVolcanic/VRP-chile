# Veredicto del verificador limpio: búsqueda ciega v2 (S221)

Hora del servidor al empezar: Sun, 13 Dec 2026 06:50:12 GMT (header `Date` de `gh api -i repos/MendozaVolcanic/VRP-chile`).
Modelo: Sonnet 5.5 (claude-sonnet-5-5).
Espacio libre al empezar: C: 15 GB, D: 4,8 GB (`df -h`), sobre el piso de 3 GB; esta carpeta ocupa 57 MB (`du -sh`).
Qué NO miré: `posthoc*`, `costo2*`, `INFORME*`, `mapa2.py` (todo lo del autor que trae su lectura). No modifiqué nada del
autor ni los recortes; no escribí en git; no bajé nada de LAADS.

## En una pantalla

1. **El método falla su propio criterio de éxito en los dos volcanes, y el fallo es robusto a cómo se fije T.** Campo 1 de
   Lastarria NO SALE (S máximo del 3 x 3 = 1,081 K contra T = 2,125 K), Las Máquinas NO SALE (0,199 contra T = 0,777 K) y
   Termas de Copahue NO SALE (0,391 contra 0,777 K). Criterios 1 y 2 del §7 fallan; el criterio 3 (0 sitios en el nulo en
   cada volcán) se cumple sólo de forma vacía. Lectura del preregistro: no sale el campo 1, la línea se cierra con el
   resultado negativo; no se escala a 11 volcanes.
2. **El resultado es fiel al preregistro y al código sellado:** sha256 de preregistro y analizador iguales al sello, sello
   empujado 5 s antes de la corrida de Lastarria, y mi recálculo independiente de todas las celdas (S, R, m4, m5, mX)
   coincide con el del autor hasta 0,0007 K en 15.169 de 17.956 celdas de Lastarria (el resto, con submuestra de
   controles, hasta 0,15 K) y hasta 0,011 K en 17.277 de 17.908 de Copahue (máximo 0,19 K en las demás); T, candidatas
   y sitios iguales (T propio 2,1258 y 0,7770 contra 2,1246 y 0,7768 del autor).
3. **El criterio 3 no mide la tasa de falsos:** T queda por encima del máximo de S de todas las celdas de tierra analizadas
   (Lastarria 2,125 contra 1,394; Copahue 0,777 contra 0,627), así que «0 sitios en el nulo» saldría igual con un
   instrumento muerto. Con el umbral más alto que aún admite al control (justo bajo su S) el nulo da 5 sitios en Lastarria
   (Campo 1) y 5 en Copahue (Termas): no existe umbral que cumpla a la vez los criterios 1 o 2 y el 3.
4. **El instrumento no está muerto, pero es poco sensible:** una señal inyectada sube S linealmente, el calentamiento parejo
   no, y Campo 1 y Termas quedan en el 0,5 % y el 0,3 % superior del nulo (máximos 3 x 3; Las Máquinas en el 7 %); pero con T hace falta en promedio unos +5 a +8 K
   en I04 y +2,5 a +4 K en I05 (Lastarria; +2 a +3 K y +1,3 a +1,5 K en Copahue), y Campo 1 mide +2,0 y +1,3 K.
5. **Hallazgo exploratorio, no validación:** la dilución R separa a Campo 1 (R = +0,91 y +1,37) de las 16.840 celdas
   nulas (máximo +0,43), y la regla K2 sólo usa su signo (pasa el 50 % del nulo). Eso es una pista para un v3
   preregistrado en volcanes no vistos, no un resultado de este v2.

Ruta del veredicto: `D:\vrp-trabajo\temporales\s221\busqueda_ciega_v2\verificador\VEREDICTO.md`

## Caminos de ruptura (escritos ANTES de abrir cualquier salida; salieron de leer sólo preregistro, analizador y sello)

Por dónde la lectura del resultado podría estar mal:

- C1. El preregistro o el analizador cambiaron después del sello (sha256 distinto), o el sello se empujó después de empezar
  a correr (la hora de empuje es la del run creado por el push, no la del commit).
- C2. El analizador no hace lo que dice el preregistro (niveles de control, nube, grupos de cenit, umbral, K1 a K3,
  definición de nulo y de región de prueba, sitio en el nulo).
- C3. La celda de un control positivo está mal ubicada: `celda_de` devuelve (fila, columna) y el analizador indexa
  `f * n + k` sobre una grilla de DEM; si la orientación del DEM o de la grilla de remuestreo no coincide, el control mira
  otro lugar. También la coordenada del control contra la fuente (Inostroza 2023, Chiodini 2015).
- C4. El DEM (altura, pendiente, orientación) no corresponde a la grilla de la vía (otro origen, otra orientación norte
  a sur, signo del rumbo), y por eso los controles igualados por terreno no son lo que dicen.
- C5. El umbral T no es el escrito (z, MAD, mediana, N del nulo), o el nulo incluye celdas que no debería (margen de
  agua, calor conocido) o excluye celdas sin que se vea.
- C6. Exclusiones no escritas: celdas sin controles, celdas con pocas pasadas, celdas de borde de grilla, y dónde caen
  respecto del calor conocido; un control positivo en una celda no analizable cuenta NO evaluable y no se ve en el
  total de sitios.
- C7. Los recortes no cubren la grilla o la ventana: pasadas con la zona fuera de barrido, recortes duplicados (dos
  gránulos del mismo paso), noches repetidas, NOAA-20 y NOAA-21 contados como independientes, ventana mal aplicada
  (noche local = UTC menos 12 h), recortes de Copahue bajados con un lector distinto al de Lastarria.
- C8. La copia de producción que importa el analizador (`mirova_v750_codigo.py` de s220) difiere de la de `origin/main`,
  o `remuestrear_grilla` hace algo distinto a lo supuesto con el cenit (promedio, vecino, máscara).
- C9. El instrumento no podía dar un resultado distinto: T inalcanzable desde la distribución de S (por ejemplo MAD
  minúsculo), `S = mín(mX, m5)` no puede ser positivo si m5 tiene un sesgo negativo estructural, o la prueba exige R > 0
  cuando el ruido hace R de signo aleatorio (entonces K2 descarta la mitad de lo que K1 acepta), o el control positivo
  fácil está tan saturado que cualquier método lo ve.
- C10. El instrumento estaba muerto y el resultado se vería igual: un nulo que da 0 sitios aunque se bajara el umbral a la
  mitad, o controles que salen aunque se les cambie la ubicación (celdas vecinas, celdas aleatorias lejos del campo).
- C11. Las cifras que el autor resumió (resumen.json, salida.txt) no coinciden con lo que se recalcula desde los recortes
  crudos (S, R, m4, m5, mX), o con lo que se recalcula desde `celdas.npz` (T, candidatas, sitios).
- C12. Falsos esperados y densidad: el área del nulo se calcula con celdas analizables; el conteo de sitios es
  «con alguna celda en el nulo» (cambio 2), que infla frente a «máximo en el nulo»; distinguir.
- C13. Los recortes de Copahue vienen de otro computador con otra versión del lector (`lector_rango.py` contra
  `v1_leer.py`), con otra versión de h5py o con otro redondeo (float32 contra float64).
- C14. La corrida de Lastarria o Copahue usó la ventana correcta pero los recortes en carpeta incluyen archivos de otra
  ventana o de otro volcán (se selecciona por `t` pero no por volcán).


## Sello (paso 2)

| Comprobación | Resultado | Evidencia (salida vista en esta sesión) |
|---|---|---|
| sha256 de `PREREGISTRO.md` igual al de `SELLO.txt` | SÍ | `sha256sum` da `28cda1bc...21e7`; `git show origin/s221-ciega-v2-copahue:experiments/_s221_ciega_v2/SELLO.txt` da el mismo |
| sha256 de `ciega2.py` igual al de `SELLO.txt` | SÍ | `cdae38a1...fa43` en ambos |
| sha256 que imprime cada salida | SÍ | línea 1 de `ciega2_Lastarria_salida.txt`, `ciega2_Copahue_salida.txt` y `"sha256"` de los dos `resumen.json`: `cdae38a1...fa43` |
| El sello se empujó antes de las corridas | SÍ, con 5 s de margen en Lastarria | `gh api repos/MendozaVolcanic/VRP-chile/activity?ref=refs/heads/s221-ciega-v2-copahue`: `branch_creation` 2026-12-13T05:34:31Z con cabeza `81ff8a6fd`; `gh run view 49072297431`: `createdAt` 05:34:33Z; línea 2 de `ciega2_Lastarria_salida.txt`: 05:34:36Z; línea 2 de `ciega2_Copahue_salida.txt`: 06:17:09Z |
| Hora del commit del sello | 04:26:28Z (`SELLO.txt` y `git log`), pero el commit estuvo 68 min sólo en local | el empuje es de las 05:34:31Z; mtime de `PREREGISTRO.md` 04:26:18Z y `ciega2.py` 04:10:20Z |
| Ventana para mirar los datos de Lastarria entre fin de descarga y corrida | 10 s | `bajar_resumen.json` y último recorte de Lastarria: 05:34:21Z (mtime 02:34:21 -03); empuje 05:34:31Z; corrida 05:34:36Z |
| Copahue | los recortes se bajaron en el run del push (después del sello); copiados 06:16:59Z a 06:17:01Z; corrida 06:17:09Z | mtime de los `.npz` de Copahue y línea 2 de su salida |

Lo que no puedo comprobar (SIN DATO, V1 abajo): que el texto de las secciones 1 a 9 del preregistro existiera antes de
empezar a bajar Lastarria (la primera descarga, con 4 hilos, ya corría a las 04:01Z, última escritura de `bajar_lastarria_consola.txt`, y el
sello es de las 04:26Z). Sólo hay la afirmación del autor; ninguna copia anterior en git. Bajar no revela resultados, así que el
riesgo es bajo.

Las 5 anotaciones de «Cambios posteriores» y la 6 están en el archivo cuyo hash se selló (04:26Z), es decir, se
anotaron antes de correr en Lastarria y Copahue (5:34Z y 6:17Z). Dos de ellas (1 y 2) cambian el comportamiento
respecto del texto original de §3 y §6 y están implementadas en el código sellado (tabla siguiente).

## Código contra preregistro, regla por regla (paso 3)

Anclas: `ciega2.py:línea` (el archivo sellado, 371 líneas). «Reproducido» significa que mi propio código dio el mismo
resultado (secciones de re-cálculo más abajo).

| # | Regla del preregistro | Cumple | Ancla y comprobación |
|---|---|---|---|
| 1 | §1 grilla de 134 x 134 celdas de 375 m con `grilla_del_volcan(paso_m=375)` | SÍ | `ciega2.py:120,124`; salida línea 3: `grilla 134 x 134` (ambos) |
| 2 | §1 funciones de producción: `remuestrear_grilla`, `radiancia_a_temperatura`, `celda_de` de la copia de s220 | SÍ | `ciega2.py:28-30,194-197`; el `diff` contra `origin/main` (`prod_main_mirova_v750_codigo.py`) sólo toca comentarios, `TIPOS_ROI`, `caja_roi` y el bloque `vrp_mw_valor_archivo`; las cuatro funciones usadas son idénticas (`mirova_v750_codigo.py:245,295,321,348`) |
| 3 | §1 ventana: noches locales 2025-12-15 a 2026-05-31, noche = UTC menos 12 h | SÍ | `ciega2.py:32,85-86,177-184`; `v_pasadas_salida.txt`: primera noche 2025-12-15, última 2026-05-31, horas UTC 4,5 a 6,8 (noche local) |
| 4 | §1 NOAA-20 y NOAA-21, VJ102/VJ103 y VJ202/VJ203 v2.1, I04 e I05, lector por rango sin modificar | SÍ | `bajar.py:59` (`pasadas("VJ1")+pasadas("VJ2")`), `bajar.py:18-26`; `lector_rango.py` de la rama difiere de `v1_leer.py` sólo en 2 líneas de comentario (`diff` visto) y `bajar.py` de la rama es igual salvo fin de línea. Plataformas: Lastarria VJ1 200, VJ2 199; Copahue VJ1 244, VJ2 239 |
| 5 | §1 terreno: GLO-30, 5 x 5 puntos cada 75 m por celda | SÍ | `dem2.py:23,52`; mi comprobación con el bloque completo de 30 m: diferencia máxima 14,3 m en 14 celdas de Lastarria y 8,6 m en 14 de Copahue (`v_dem_*_salida.txt`) |
| 6 | §1 pendiente y orientación con `np.gradient` de la altura a 375 m, filas de norte a sur | SÍ | `ciega2.py:126-129`; prueba sintética propia: ladera que baja al sur da 180 y al oeste 270 (`v_masks_*_salida.txt`); pend y orient idénticas a `celdas.npz` (diferencia 0,0) |
| 7 | §1 agua: polígonos JRC de `origin/main`; bosque WorldCover | PARCIAL | Agua: sha256 de `agua_Lastarria.geojson` y `agua_Copahue.geojson` iguales a `git show fc2ceba20:frontend/agua/...` y a `origin/main`. Bosque: usado como está (`ciega2.py:132`), no pude verificar su origen WorldCover ni el corte de 50 % (SIN DATO); máscara reproducida con shapely: 0 y 5.037 celdas, 0 diferencias |
| 8 | §2 tabla de calor conocido | SÍ con 1 reserva | `ciega2.py:49-70` coincide con cada fila de la tabla (coordenadas y radios). Reserva: T1 a T4 del inventario de Lastarria no tienen coordenadas en el preregistro, sólo en el código (`ciega2.py:54-55`); no puedo contrastarlas con Inostroza et al. 2023 (SIN DATO). Cráter y radio interno coinciden con `volcanoes.yaml` de `origin/main` (Lastarria -25,168/-68,507, 3 km; Copahue -37,856/-71,183, 4 km) |
| 9 | §3 d4, d5, dX = celda menos mediana de sus controles válidos | SÍ | `ciega2.py:199-213`; reproducido |
| 10 | §3 nube: control vale si BT5 no está 8 K bajo la mediana de los controles; celda vale si su BT5 cumple y la mitad o más de los controles | SÍ | `ciega2.py:43,203-207` |
| 11 | Cambio 1: denominador = controles con dato; 10 o más con dato | SÍ, anotado antes de correr | `ciega2.py:205-207` (`nfin`, `frac`, `nfin >= 10`) |
| 12 | §3 cenit de la celda desde `sensor_zenith` con `remuestrear_grilla` | SÍ | `ciega2.py:195` |
| 13 | §3 apilado: m4, m5, mX medias; mX_baja y mX_alta con cenit <= 40 y > 40 | SÍ | `ciega2.py:219-229` |
| 14 | §3 S = mín(mX, m5); R = mX_baja menos mX_alta | SÍ | `ciega2.py:230-231` |
| 15 | §4 cuatro niveles de controles, 20 o más, primer nivel que llega | SÍ | `ciega2.py:35-40,153-170`; mi implementación independiente da el mismo conteo por nivel en Lastarria `[0,15255,2404,255,42]`; en Copahue `[48,11496,5935,358,119]` contra `[48,11495,5936,358,119]` del autor (1 celda en el borde de un umbral, ver observación 1) |
| 16 | §4 misma clase de cobertura, fuera del agua con margen, a 1,5 km o más del calor conocido más radio, a (R cráter + 1 km) del cráter, dentro de la grilla | SÍ | `ciega2.py:138,157` |
| 17 | §4 más de 300 controles: submuestra de 300 con semilla 2026 | SÍ | `ciega2.py:41,149,165-166` (un solo generador que avanza en el orden de las celdas) |
| 18 | §4 sin 20 controles al nivel 4: «sin controles», contada, guardada y dibujada | SÍ | `ciega2.py:152,232,239`; Copahue 48 celdas sin controles, todas cerca del cráter (línea 17 de la salida) |
| 19 | §5 analizable: controles, 60 o más pasadas válidas y 20 o más en cada grupo de cenit | SÍ | `ciega2.py:233`; Lastarria y Copahue: 0 «pocas pasadas» |
| 20 | §5 agua (centro en polígono), margen 8-conexo de 2 celdas | SÍ | `ciega2.py:130-131`; reproducido con `maximum_filter(size=5)`: 0 diferencias en agua y margen |
| 21 | §5 nulo: analizables a 3 km o más del calor conocido (punto más radio) y a (R cráter + 3 km), fuera de agua y margen | SÍ | `ciega2.py:139,237`; reproducido: nulo 16.840 y 16.840 en Lastarria; 15.090 propio contra 15.087 del autor en Copahue (observación 1) |
| 22 | §5 región de prueba = analizables ni nulas ni agua | SÍ | `ciega2.py:238` (incluye las celdas del margen de agua, como dice el texto) |
| 23 | §6 T = mediana + z x 1,4826 x MAD con z = Phi^-1(1 - 0,1 / N) | SÍ | `ciega2.py:247-253`; recalculado desde `celdas.npz`: Lastarria T 2,1246, Copahue 0,7768 (iguales al autor) |
| 24 | §6 candidata K1 S > T, K2 R > 0, K3 centro no agua; sitios 8-conexos con máximo en la celda de mayor S | SÍ | `ciega2.py:254,261-267` |
| 25 | Cambio 2: sitio en el nulo = con al menos una celda en el nulo | SÍ, anotado antes de correr | `ciega2.py:269` |
| 26 | §6 tasa de falsos medida: celdas y sitios en el nulo, densidad por 1.000 km², falsos esperados en la región de prueba, por nivel | SÍ | `ciega2.py:270-279` |
| 27 | §6 comparación con el estadístico del v1 | SÍ | `ciega2.py:282-287` |
| 28 | §7 «sale» si alguna celda del 3 x 3 es candidata | SÍ | `ciega2.py:293-295`. Orden: si hay candidata en el 3 x 3, el estado es SALE aunque la celda del punto no sea analizable (`:299-302`), mientras el preregistro dice que ahí es NO evaluable; no cambia nada en esta corrida (las celdas de los tres controles que deciden son analizables) |
| 29 | §7 informar S, R, m4, m5, nulas con S mayor o igual, si supera el máximo del nulo | SÍ | `ciega2.py:310-314` |
| 30 | §8 marcas por sitio | SÍ en lo que se puede | `ciega2.py:324-344`; no hay sitios. Desviación menor: «pendiente media > 25°» se calcula en la celda del máximo y no como media del sitio (`:339`), sin efecto con 0 sitios |
| 31 | §9 costo | SÍ | `ciega2.py:348-351`; salidas última línea: Lastarria 14,14 GB leídos (35,4 MB por pasada), Copahue 16,72 GB (34,6 MB por pasada) |
| 32 | §10 sha256 en el preregistro y en la salida; verificador limpio | SÍ | ver «Sello» |
| 33 | Cambio 3 (lector en Actions), 4 (sha256, sólo el filtro de avisos de NumPy), 5 (procesos en vez de hilos), 6 (hecho) | SÍ | 3: `lector_rango.py` contra `v1_leer.py`, `diff` visto; 5: `bajar.py:62` usa `ProcessPoolExecutor`; 6: `bajar_resumen.json` Lastarria `"pasadas": 410` |

Observación 1 (sin efecto sobre ninguna decisión): el analizador mide distancias con una aproximación plana
(`ciega2.py:104-105`, 111,2 km por grado) y yo con geodesia WGS84 (`pyproj.Geod`). Cambia la elegibilidad de 2 celdas en
Lastarria (17.287 contra 17.289) y de 3 en Copahue (15.930 contra 15.933), todas dentro de 10 m de un umbral de 1,5, 3 o
4 km (`v_dif2.py`: por ejemplo distancia al cráter 3,9967 km contra el corte de 4,0). Con la aproximación plana del
autor reproduzco su conteo exacto.

## Resolución de cada camino de ruptura

| Camino | Resultado | Dónde se ve |
|---|---|---|
| C1 sello y orden | No roto. Hashes iguales; empuje 05:34:31Z, corrida de Lastarria 05:34:36Z, Copahue 06:17:09Z | sección Sello |
| C2 analizador distinto del preregistro | No roto en nada que cambie una decisión; 3 desviaciones menores (obs. 1, reglas 28 y 30) | tabla de reglas |
| C3 celda del control mal puesta | No roto. DEM y grilla alineados al metro (lat/lon del DEM = centros propios, diferencia 0,0); celda de Campo 1 es (62,63) y los records de la vía (217 alertas VIIRS 375 de NOAA-20/21 en la ventana) caen en (62,62) 52, (64,65) 43, (63,65) 35, (62,63) 27, así que el 3 x 3 de Campo 1 contiene la celda con más alertas; los mapas muestran Termas sobre el poblado y Las Máquinas sobre el vapor junto al camino. Coordenadas contra Inostroza 2023 y Chiodini 2015: SIN DATO | `v_masks_*`, `v_posiciones.py`, mapas de `entradas\` |
| C4 DEM, pendiente, orientación | No roto. Altura contra bloque completo de 30 m: diferencia máxima 14,3 m (Lastarria), 8,6 m (Copahue); signos de pendiente y orientación probados con rampas sintéticas; correlación BT5 media contra altura -0,73 (Lastarria) y -0,81 (Copahue), con el máximo en desplazamiento (0,0) en Copahue y plano entre 0 y 1 celda en Lastarria (a 2 celdas ya baja a -0,70 y -0,71), es decir sin desalineación de más de 1 celda | `v_dem_*`, `v_masks_*`, `v_alinea.py` |
| C5 umbral distinto del escrito | No roto. T recalculado de dos maneras (desde `celdas.npz` y desde mi S): 2,1246 y 2,1258 (Lastarria), 0,7768 y 0,7770 (Copahue); z 4,3798 y 4,3558 | `v_celdas_*`, `v_comparar_*` |
| C6 exclusiones no escritas | No hay exclusiones silenciosas: Lastarria 0 sin controles y 0 con pocas pasadas; Copahue 48 sin controles (todas a menos de 3 km del calor conocido, alrededor del cráter) y 0 con pocas pasadas; el cráter de Copahue queda NO evaluable pero es informativo | salidas líneas 14 a 17 |
| C7 recortes no cubren grilla o ventana | Cobertura por celda: mínimo 98 % (Lastarria) y 97 % (Copahue) de las pasadas; 13 y 14 pasadas cubren menos del 90 % de la grilla (cobertura mínima 53 % y 49 %); 3 pares de gránulos contiguos de Copahue (6 min, mitades complementarias) sin doble conteo. Ventana y hora nocturna correctas (4,5 a 6,8 h UTC). Pasadas por noche 2 a 4, 168 noches: las pasadas de una misma noche no son independientes | `v_pasadas_salida.txt`, `v_alinea.py` |
| C8 copia de producción distinta | No roto para lo que se usa: las 4 funciones son idénticas a las de `origin/main`; las diferencias de la copia son otras funciones | `diff` visto |
| C9 instrumento incapaz de dar otro resultado | Parcialmente. T está por encima del máximo de S de tierra (V1). Pero con señal inyectada el instrumento sí responde (V3) | secciones siguientes |
| C10 instrumento muerto daría lo mismo | Para el criterio 3, SÍ (V1). Para los criterios 1 y 2, no del todo: los controles están en el 0,3 a 0,5 % superior del nulo | secciones siguientes |
| C11 cifras del autor contra recálculo | Coinciden | sección de re-cálculo |
| C12 conteo de sitios en el nulo | «Sitio con alguna celda en el nulo» es lo más estricto; irrelevante aquí (0 sitios) | `ciega2.py:269` |
| C13 lector distinto en Copahue | No roto: sólo comentarios (`diff`); misma forma de recorte, mismo bytes por pasada (34,5 contra 34,9 MB) | `lector_rango_rama.py` |
| C14 recortes de otra ventana o volcán | No roto: 399 de 399 y 483 de 483 en ventana; todas las plataformas VJ1/VJ2; ningún archivo de otro volcán (carpetas por volcán) | salidas línea 5 |

## Re-cálculo independiente (paso 4)

Qué hice. (a) Con las funciones de producción que manda el preregistro (`remuestrear_grilla`, `radiancia_a_temperatura`,
`grilla_del_volcan`, `celda_de`) remuestreé cada uno de los 399 y 483 recortes a la grilla (`v_cache.py`, el cálculo
más lento). (b) Con código propio reconstruí agua, margen, bosque, calor conocido (distancia geodésica), pendiente,
orientación y los controles por nivel (`v_masks.py`). (c) Con código propio apilé todas las celdas (17.956 y 17.908:
no una muestra) de S, R, m4, m5, mX, mX_baja, mX_alta (`v_recalc.py`) y comparé (`v_comparar.py`). (d) Desde
`celdas.npz` recalculé T, candidatas, sitios y rangos (`v_celdas.py`, `v_rank3x3.py`).

Salida cruda de `v_comparar.py` (extractos):

```
Lastarria: analizables autor 17956, propio 17956, difieren 0
 [sin submuestra y mismo numero de controles] 15169 celdas:  S dif abs max 0.00072  R 0.00035  M4 0.00011  M5 0.00072  MX 0.00021
 [con submuestra (300 controles)] 2643 celdas:               S dif abs max 0.15465  p99 0.01694
 muestra aleatoria de 300 celdas del nulo (semilla 20261213): S dif abs max 0.06412 mediana 0.000001
 MI nulo 16840 (autor 16840); mediana -0.2307 (autor -0.2305); MAD 0.3629 (0.3627); T 2.1258 (autor 2.1246); max S nulo 1.3936 (1.3936)
 MIS candidatas 0 (autor 0); sitios 0 (autor 0)
  Campo1 (62,63): MI punto S 0.737 R 0.911 m4 2.018 m5 1.287 mX 0.737 nval 396 | autor S 0.737 R 0.911 m4 2.018 m5 1.287 mX 0.737 | MI max S 3x3 1.081 (autor 1.081)
Copahue: analizables autor 17908, propio 17908, difieren 0
 [sin submuestra y mismo numero de controles] 17277 celdas:  S dif abs max 0.01069  R 0.01753  M4 0.01073  M5 0.01935  MX 0.01069
 [con submuestra (300 controles)] 396 celdas:                S dif abs max 0.06086
 muestra aleatoria de 300 celdas del nulo (semilla 20261213): S dif abs max 0.00967
 MI nulo 15090 (autor 15087); mediana -0.1036 (autor -0.1035); MAD 0.1363 (0.1363); T 0.7770 (autor 0.7768); max S nulo 0.5101 (0.5101)
 MIS candidatas 0 (autor 0); sitios 0 (autor 0)
  LasMaquinas (59,90): MI S 0.141 R 0.308 m4 0.390 m5 0.287 mX 0.141 | autor igual | MI max S 3x3 0.199 (autor 0.199)
  Termas (55,86): MI S 0.391 R 0.439 m4 0.888 m5 0.391 mX 0.544 | autor igual | MI max S 3x3 0.391 (autor 0.391)
```

Hasta qué diferencia coinciden: las celdas con el mismo conjunto de controles (sin submuestra) a 0,0007 K en Lastarria y
0,011 K en Copahue (el 0,011 viene de celdas cuyo conjunto de controles difiere en un elemento por el borde de 1,5, 3 o
4 km). Las celdas con submuestra de 300 controles difieren más porque mi submuestra es otra (el generador del
autor avanza en el orden de las celdas): mediana 1e-6 K, p99 0,017 K y máximo 0,15 K en Lastarria. Los tres controles que
deciden coinciden a 1e-6 K (Campo 1 y Las Máquinas, que no se submuestrean) y a 0,011 K en el 3 x 3 de Termas. La
diferencia de T (0,001 K) sale de esas celdas submuestreadas.

Del lado de `celdas.npz` (`v_celdas_*_salida.txt`): N nulo 16.840 y 15.087; mediana, MAD, z y T idénticos a los del
`resumen.json` (T 2,1246 y 0,7768); 0 candidatas y 0 sitios; barrido de umbral y rangos como se usan abajo.

## Las dos preguntas del instrumento (paso 5)

**1. Si el método funcionara, ¿esta prueba podía haber dado éxito?** Sí en principio, pero sólo con una señal mucho mayor
que la del control, y esto decide cuánto vale el «control fácil».

- ¿Es alcanzable T con la distribución de S? Sólo con señales grandes. Máximo de S de las celdas de tierra analizadas: 1,394
  K en Lastarria contra T = 2,125 K (cociente 1,52); 0,627 K en Copahue contra 0,777 K (1,24). Las únicas 15 celdas de
  Copahue con S > T son agua o su margen y todas con R negativo (-0,13 a -0,43; `v_celdas_Copahue_salida.txt` y el listado
  de celdas con S > T). Causa: S = mín(mX, m5) tiene cola alta delgada. Cuantiles del nulo de Lastarria: p99 0,63, p99,9
  1,12, p99,99 1,38; una normal con la misma mediana y MAD daría 1,02, 1,43 y 1,77, y el máximo esperado 1,84 (observado 1,39).
  La cola baja es la gruesa (percentil 0,1 a -4,44 K de la mediana, el alto a +1,35 K). T sale de una normal ajustada al
  cuerpo y por eso queda por encima de todo.
- ¿Cae la celda del control donde dice la fuente? Sí (C3). Campo 1: celda (62,63), 3 x 3 contiene la celda con más
  alertas de la vía en la ventana. Nivel de controles: Campo 1 nivel 2 con 43 controles y 396 pasadas válidas; Termas
  nivel 1 con 128 controles y 474 pasadas; Las Máquinas nivel 1 con 91 controles y 472 pasadas (`v_celdas_*`).
- ¿Qué señal necesitaba para salir? Inyecté en celdas del nulo una señal conocida en todas las pasadas
  (`v_inyeccion.py`, 4 celdas por volcán, semilla 11). Lastarria con la dilución por cenit (x1,25 con cenit <= 40, x0,75
  sobre 40): salen +5/+2,5 K en una celda, +6/+3 K en otra y +8/+4 K en dos (S sube 1 K por cada +1 K en I05 con I04 al doble, linealmente);
  Copahue sale con +3/+1,5 K en las cuatro y no con +2/+1,3. Con un offset constante (sin dilución) R queda en el
  ruido (-0,19 a +0,08) y K2 decide por el signo del ruido: sale en 2 de 4 celdas de Copahue (desde +3/+1,5) y en 1 de 4 de
  Lastarria (+8/+4); el calentamiento parejo (+4/+4) da S entre -0,26 y +0,51 y no sale nunca. Campo 1 mide
  m4 +2,0 y m5 +1,3 (su mejor vecina +2,3 y +1,1); Termas +0,89 y +0,39. Es decir, Campo 1 está a cerca de la mitad
  de la señal que T pedía y Termas a un tercio de la que pedía Copahue.

**2. Si el instrumento estuviera muerto, ¿el resultado se vería distinto?**

- Criterio 3 (falsos): no. Con T sobre el máximo de S de todas las celdas de tierra, el nulo da 0 sitios para cualquier
  distribución de S con ese rango. Sólo con umbrales bajos el criterio 3 se vuelve informativo: en Lastarria,
  t = 1,0 da 5 sitios nulos (15 celdas), t = 0,8 da 7, t = 0,5 da 47; en Copahue t = 0,3 da 12 y t = 0,2 da 40
  (`v_celdas_*`, barrido de umbral).
- Criterios 1 y 2: un instrumento muerto tampoco sale, así que «NO SALE» solo no distingue. Lo que sí distingue es el rango
  de los controles dentro del nulo: máximo 3 x 3 de Campo 1 mayor o igual que el de 86 de 16.014 ventanas nulas (0,54 %);
  Termas, 45 de 13.872 (0,32 %); Las Máquinas, 974 de 13.872 (7,0 %). Un instrumento muerto pondría los controles en
  cualquier percentil; estos dos están en el 0,3 a 0,5 % superior. El instrumento tiene señal, pero no la separa del nulo
  al nivel que el preregistro exigía.
- Prueba de que no es culpa de la forma de T: el sitio nulo más cercano al control. Con el umbral justo bajo la S del
  control (Campo 1, t = 1,0804; Termas, t = 0,3912) hay 5 sitios en el nulo en cada volcán (15 y 9 celdas nulas), más de
  2; con Las Máquinas (t = 0,1986) hay 40. No hay umbral que dé a la vez «sale el control» y «2 o menos sitios nulos».

## Veredicto contra el §7 (paso 6)

Por control (vecindario 3 x 3 de la celda del punto; «candidata» = S > T, R > 0 y centro fuera del agua):

| Control | Decide | Evaluable | S punto | S máx 3 x 3 | R en la celda de S máx | T | Veredicto | Fuente de cada número |
|---|---|---|---|---|---|---|---|---|
| Campo 1, Lastarria | sí | sí (nivel 2, 43 controles, 396 pasadas) | 0,737 | 1,081 | +1,368 | 2,125 | **NO SALE** | `ciega2_Lastarria_salida.txt` líneas 16 y 27; `v_celdas_Lastarria_salida.txt` |
| Las Máquinas, Copahue | sí | sí (nivel 1, 91 controles, 472 pasadas) | 0,141 | 0,199 | +0,255 | 0,777 | **NO SALE** | `ciega2_Copahue_salida.txt` líneas 18 y 29 |
| Termas de Copahue, Copahue | sí | sí (nivel 1, 128 controles, 474 pasadas) | 0,391 | 0,391 | +0,439 | 0,777 | **NO SALE** (la reserva del pueblo no hace falta: ni Termas sale) | ídem línea 30 |
| Cráter de Lastarria | informativo | sí (nivel 4, 300 controles) | -1,930 | -1,487 | | 2,125 | no sale | `ciega2_Lastarria_salida.txt` línea 29 |
| Celda persistente sin fuente | informativo | sí (nivel 3, 235) | 0,201 | 0,994 | +0,089 | 2,125 | no sale | línea 30 |
| Las Maquinitas, Anfiteatro | informativo | sí | 0,023; -0,642 | 0,023; -0,146 | | 0,777 | no salen | líneas 32 y 33 |
| Cráter de Copahue | informativo | **NO evaluable** (la celda no tiene controles) | | | | | no evaluable | línea 34 |

Número de sitios en el nulo: Lastarria 0 (nulo 16.840 celdas, 2.368 km², densidad 0,00 por 1.000 km², falsos esperados en la
región de prueba 0,00; línea 19); Copahue 0 (15.087 celdas, 2.122 km²; línea 21). Por nivel: 0 candidatas en cada uno
(Lastarria 14.334, 2.266, 199 y 41 celdas nulas por nivel 1 a 4; Copahue 9.791, 5.113 y 183, sin celdas nulas en el nivel 4).

Éxito del método, criterio por criterio:

1. Sale el campo 1 de Lastarria: **NO**.
2. Sale Las Máquinas o Termas: **NO**.
3. Dos o menos sitios en el nulo en cada volcán: **SÍ, de forma vacía** (0 y 0), sin valor como medida de falsos (V1, V2).

**Veredicto global: el método NO queda validado.** Lectura que corresponde del §7: «si no sale el campo 1, el método no
ve ni un campo que MIROVA ya alerta y la línea se cierra con el resultado negativo documentado». Ese texto es el que
manda; mis matices no lo cambian: (i) el fallo se mantiene con cualquier umbral (V2), (ii) el instrumento responde a
señal inyectada (V3), de modo que no es un error de código que cierre una línea buena, y (iii) hay una pista exploratoria
sobre R (V4) que sólo puede entrar como hipótesis de un v3 preregistrado en volcanes no vistos. No se escala a 11 volcanes.
Tampoco hay lista de «campos nuevos»: con T no hay candidatas, y los sitios que salen con umbrales bajos (apéndice
de V2) no se pueden distinguir de la tasa de falsos.

## Hallazgos propios (IDs V1 a V9)

Gravedad 1 a 5: 5 invalida el veredicto, 3 cambia cómo se lee, 1 es cosmético. Confianza: alta si la reproduje con mi propio
código, media si es una lectura de las salidas, baja si es sospecha.

**V1. T queda por encima de todo S de tierra: el criterio 3 es vacío.** `ciega2.py:247-253` (T desde una normal ajustada a
mediana y MAD del nulo) y `:254`. Qué pasa: Lastarria T = 2,125 K, máximo de S en celdas de tierra analizadas 1,394 K (cociente
1,52); Copahue T = 0,777 K y máximo 0,627 K (1,24); en Copahue las únicas 15 celdas con S > T son agua o su margen, con R
entre -0,13 y -0,43. Por eso «0 sitios en el nulo» y «falsos esperados 0,00» no son una medición: pasarían con cualquier
S de ese rango. Causa: S = mín(mX, m5) tiene la cola alta mucho más delgada que la normal del cuerpo (p99,99 de 1,38 contra
1,77 de la normal; máximo observado 1,39 contra 1,84 esperado) y una cola baja gruesa (percentil 0,1 a -4,44 K de la
mediana). Reproducir: `python -I v_celdas.py Lastarria`, `python -I v_final.py`. Confianza alta. Gravedad 4 (no cambia el
veredicto de fallo, pero impide leer el criterio 3 como «el método tiene pocos falsos»; el preregistro lo declaró
«medición, no fijada por construcción», y en este caso quedó fijada de hecho).

**V2. No existe umbral que cumpla a la vez los criterios 1 o 2 y el 3.** `v_rank3x3.py`. Con t justo bajo la S del control:
Campo 1 (t = 1,0804) deja 15 celdas nulas y 5 sitios nulos; Termas (t = 0,3912) 9 celdas y 5 sitios; Las Máquinas
(t = 0,1986) 155 celdas y 40 sitios. El máximo 3 x 3 de Campo 1 queda por debajo del de 86 de 16.014 ventanas nulas y el de
Termas por debajo del de 45 de 13.872. Reproducir: `python -I v_rank3x3.py Lastarria` y `... Copahue`. Confianza alta.
Gravedad 4: es lo que vuelve robusto el cierre; el fallo no depende de z ni de la regla de T.
Apéndice (`v_sitios_nulo_*.txt`, sólo como información, ninguno juzgado): sitios del nulo con ese umbral en Lastarria:
(-25,1118; -68,2940) 4.687 m, 1 celda, m5 +1,15; el grupo (-25,137; -68,718), (-25,137; -68,744) y (-25,140; -68,733), a
3.600 a 3.700 m, m4 +4,6 a +6,0 y m5 +3,3 a +4,6 K con R entre +0,01 y +0,09 (calentamiento sin firma de dilución, parece
más contraste de superficie que un foco, SOSPECHA sin imagen); (-25,161; -68,699) 3.837 m, 6 celdas, R +0,17. Copahue: cinco
sitios de una a cinco celdas entre S 0,42 y 0,51, tres de ellos entre -37,63 y -37,67 de latitud y dos en (-37,87; -71,08 a
-71,10). No sé si alguno es calor real desconocido.

**V3. «Control fácil» no era fácil para este estadístico.** El preregistro llama fácil a Campo 1 por sus alertas publicadas
(690 píxeles en 406 noches, cifra que no pude comprobar, SIN DATO). Con el apilado de todas las pasadas su exceso medio es
+2,0 K en I04 y +1,3 en I05 (m4 y m5 del punto) y los records de la vía con VRP mayor que 0 son 217 de 405 de VIIRS 375 de NOAA-20/21 en la
ventana, con mediana de 0,125 MW. La señal inyectada que sí cruza T: Lastarria desde +5/+2,5 a +8/+4 K según la celda
(base de S entre -0,83 y +0,02); Copahue desde +3/+1,5 K. Así que a Campo 1 le falta cerca de la mitad de señal y a Termas
(m4 +0,89, m5 +0,39) un tercio. `v_inyeccion.py`. Confianza media (la inyección usa un modelo simple de dilución, x1,25
y x0,75, que elegí yo). Gravedad 3: el éxito del criterio 1 requería una señal que el campo no entrega ni en promedio
anual; esto no excusa el fallo, pero sí dice que la línea no puede ver campos más débiles que Campo 1 con este diseño.

**V4. La dilución R separa los controles del nulo mucho mejor que S, y K2 sólo usa su signo (pista post hoc, no
validación).** `ciega2.py:254` (K2 = `R > 0`). R del nulo: mediana 0,000, p99 +0,237 y máximo +0,432 (Lastarria); +0,016,
+0,284 y +0,478 (Copahue). R de Campo 1: +0,911 en el punto y +1,368 en la vecina (62,62): 0 de 16.840 celdas nulas lo
alcanzan; es además el máximo de toda la región de prueba. Termas R +0,439: 3 de 15.087 celdas nulas lo igualan o
superan; Las Máquinas +0,308: 92. K2 como signo lo pasa el 49,9 % (Lastarria) y el 55,4 % (Copahue) del nulo (con S entre el 1 % más
alto, 29 % y 63 %). Lo vi después de conocer los resultados y con un solo campo fuerte: no cuenta como evidencia de que
un criterio basado en R funcionaría; sólo justifica, si Nicolás decide seguir, un v3 con el criterio escrito antes y volcanes
no vistos. Reproducir: `v_R_salida.txt`, `v_R2_salida.txt`. Confianza media. Gravedad 3 (decisión de línea, no un defecto
del v2).

**V5. El comparador v1 del propio analizador ya mostraba que min(mX, m5) pierde sensibilidad.** `ciega2.py:282-287`. Con mX solo
y su umbral desde el cuerpo del nulo (1,153 K), el 3 x 3 de Campo 1 sale (mX 1,248) pero con 25 celdas nulas y 8 sitios nulos
en total; Termas sale (0,544 contra 0,456; sólo 1 celda nula tiene mX mayor o igual) con 22 celdas y 7 sitios nulos. Las
Máquinas no sale (0,228). Con S = mín(mX, m5) el m5 de Campo 1 (1,08) y de Termas (0,39) baja a ambos y T sube por encima de
todo (V1). `v_v1comp.py`. Confianza alta en los números; la interpretación (que el mín castiga más al control que al nulo
en Copahue, rango de Termas 11 con S y 2 con mX) es una lectura mía. Gravedad 2.

**V6. Las pasadas no son independientes y la cobertura no es pareja.** `v_pasadas_salida.txt`: 399 pasadas en 168 noches
en Lastarria (2 a 3 por noche, NOAA-20 y NOAA-21 con ~1 h de diferencia) y 483 en 168 noches en Copahue (2 a 4 por noche);
13 pasadas de Lastarria y 14 de Copahue cubren menos del 90 % de la grilla (mínimo 53 % y 49 %: recorte en el borde del
gránulo). El analizador no usa n para ninguna prueba estadística, así que no cambia el veredicto; sólo hay que no leer
`n_validas` como muestras independientes. Confianza alta. Gravedad 1.

**V7. Desviaciones menores del analizador respecto del texto (sin efecto aquí).** (a) `ciega2.py:299-302`: el estado SALE
se decide antes que NO evaluable, y el preregistro dice que un control en celda no analizable es NO evaluable; (b)
`ciega2.py:339`: «pendiente media > 25°» se evalúa en la celda del máximo y no como media del sitio; (c) `ciega2.py:104-105`:
distancias planas con 111,2 km por grado, 2 y 3 celdas de elegibilidad distintas respecto de geodesia (Lastarria y
Copahue), a menos de 10 m de un umbral. Confianza alta. Gravedad 1.

**V8. Trazabilidad del preregistro antes de bajar.** `PREREGISTRO.md` dice haberse escrito antes de bajar nada; la primera
descarga de Lastarria ya corría a las 04:01Z y el sello es de las 04:26Z (commit local) y se empujó a las 05:34:31Z, 5 s
antes de la corrida. No hay copia anterior del texto que permita comprobar que §1 a §9 no cambiaron entre medias. Bajar no
mira resultados y la cadena descarga, empuje y corrida fue de 15 s, así que el riesgo de mirar antes es mínimo, pero queda
como SIN DATO. Confianza alta en las horas. Gravedad 1.

**V9. Orden de lectura del preregistro, no del código.** El criterio 2 del preregistro admite «sólo Termas, con la reserva
del pueblo»; como no sale ninguno, esa reserva no se activa. Sin consecuencia. Gravedad 1.

## VERIFICADO LIMPIO (contra qué vara)

- Integridad del sello: sha256 de preregistro y analizador contra `SELLO.txt`, contra la línea 1 de cada salida y el campo
  `sha256` de cada `resumen.json`; empuje y corridas contra `gh api .../activity` y `gh run view` (visto en esta sesión).
- Cada regla de §1 a §9 y de las anotaciones 1 a 6 contra `ciega2.py` (tabla de 33 filas).
- Recálculo independiente de 17.956 y 17.908 celdas (todas, no una muestra) con mi propio código de controles, nube,
  apilado, cenit, S y R: coincide con el autor hasta 0,0007 K (Lastarria) y 0,011 K (Copahue) donde el conjunto de
  controles es el mismo; T, nulo, candidatas, sitios, controles y rangos reproducidos.
- Controles por nivel: mi implementación da los mismos conteos por nivel que el autor (Lastarria exacto; Copahue
  difiere en 1 celda por el borde).
- Agua y margen: mismo sha256 que `origin/main`, 0 celdas distintas con shapely y filtro de máximo 5 x 5; bosque, 0
  diferencias de máscara.
- DEM contra el bloque completo de 30 m en 14 celdas por volcán (máximo 14,3 m); pendiente y orientación con prueba
  sintética de signo y igualdad exacta con `celdas.npz`.
- Alineación espacial: lat/lon del DEM = centros de la grilla de producción (diferencia 0,0); posiciones de las alertas de la
  vía contra la celda de Campo 1; correlación BT5 contra altura sin desalineación de más de 1 celda.
- Funciones de producción importadas: idénticas a las de `origin/main`.
- Recortes: 399 de 399 y 483 de 483 en ventana, todas nocturnas (4,5 a 6,8 h UTC), sin duplicados de la misma plataforma
  salvo tres pares de gránulos contiguos de Copahue de cobertura complementaria; cobertura por celda de al menos 97 %.
- Lector de Copahue (Actions) contra `v1_leer.py`: sólo comentarios; `bajar.py` de la rama igual al de disco.
- La prueba de código en Cordón Caulle repetida con el sha sellado da `celdas.npz` idéntico al de la prueba anterior (`cmp`),
  confirmando que el cambio 4 sólo tocó el filtro de avisos.
- Diferencia BT del archivo (LUT) contra Planck con λ de producción: I04 -1,15 K y I05 +0,26 K, casi constantes (dispersión
  p5 a p95 de 0,02 K): se cancelan al restar controles, no afecta a S ni R.

## SIN DATO

- Que el texto de §1 a §9 del preregistro exista tal cual antes de empezar a bajar (V8).
- Coordenadas de T1 a T4 (inventario de Lastarria) y de Termas, Las Máquinas, Las Maquinitas y Anfiteatro contra sus
  fuentes (Inostroza et al. 2023, Chiodini et al. 2015): sólo comprobé que el código copia la tabla del preregistro y que
  los mapas del autor las ponen sobre el poblado y el vapor.
- Origen de los polígonos de bosque (WorldCover, 50 % de árboles por celda): usados como vienen.
- Las 690 alertas en 406 noches de Campo 1 y las 2 de Las Máquinas que cita el preregistro (no son de la vía; sólo
  verifiqué las 217 alertas VIIRS 375 de la vía en la ventana).
- Si algún sitio del nulo a umbrales bajos es calor real desconocido o artefacto: no vi imágenes de esos sitios.
- La gravedad de la cola delgada de S en otros volcanes: sólo hay dos volcanes.

## Archivos de apoyo (todos en esta carpeta)

Scripts: `v_cache.py`, `v_masks.py`, `v_recalc.py`, `v_comparar.py`, `v_celdas.py`, `v_rank3x3.py`, `v_inyeccion.py`,
`v_sitios_nulo.py`, `v_dem.py`, `v_alinea.py`, `v_pasadas.py`, `v_posiciones.py`, `v_v1comp.py`, `v_final.py`, `v_dif1.py`,
`v_dif2.py`. Salidas: `v_*_salida.txt`, `v_recalc_*_consola.txt`. El caché de pasadas remuestreadas (86 y 104 MB) está en la
carpeta temporal de mi sesión, no aquí; se regenera con `v_cache.py <Volcan> <carpeta>`.
