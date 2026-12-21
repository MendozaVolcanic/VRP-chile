# S231: seguimiento de Los Venados (Cordón Caulle): térmico nocturno de 90 m, texto para comunicar, PR y visor

Seguimiento del estudio S230 (`D:\vrp-trabajo\temporales\s230\caulle\INFORME.md`), con las recomendaciones aprobadas
por el dueño el 2026-12-21. Laboratorio: no cambia la detección ni lo publicado. Hecho por Claude Opus 5.5 el
2026-12-21. Todas las cifras salen de los guiones de `codigo\` y sus salidas (`decidir_salida.txt`, `orden_salida.txt`).

## En una pantalla

0. **Rótulo de todo lo que sigue: resultado con control positivo fallido por la letra del preregistro** (el lago de
   lava de Villarrica salió en 8 de 16 escenas y la regla pedía más de la mitad; el preregistro decía que entonces no se
   informaba veredicto). Se informa igual porque el método ve la lava con decenas de kelvin cuando el lago está expuesto
   y el verificador reprodujo todo; tómese como resultado de laboratorio condicional, no como medida cerrada.
1. **Con térmico de 90 m (ASTER, de noche) Los Venados sí se ve**, como un foco de 1 a 3 píxeles que se repite en el
   mismo lugar: su píxel más caliente queda sobre el 95 % de los discos de control en 6 de 10 escenas utilizables
   (2024 a 2026); en esas 6, con mediana de +8,5 K sobre su entorno (mediana de las 10: +6,0 K). En el promedio del disco sigue más frío que su entorno
   (como en VIIRS): es un foco chico en un terreno frío.
2. **No es la zona más caliente.** En las 10 escenas en que los cuatro campos tienen dato, Los Venados nunca tiene el
   foco más intenso: Las Sopas en 5, El Azufral en 4 y Trahuilco en 1. El exceso de su píxel más caliente sobre el de
   los controles del mismo radio tiene mediana +0,7 K, contra +4,4 K de Las Sopas y +5,1 K de El Azufral.
3. **El cráter 2011-2012 es lo más caliente del sistema**: su píxel más caliente queda sobre el fondo en 10 de 10
   escenas, de +7,7 a +36,4 K.
4. **No habrá más escenas así:** ASTER apagó su térmico el 2026-01-16 y Landsat no tiene ninguna escena nocturna sobre
   Cordón Caulle entre 2024 y 2026 (la última es de 2015). Seguir vigilando a 90 a 100 m exige encargar tomas nocturnas
   de Landsat.
5. El control positivo (lago de lava de Villarrica) atrapó un error de geolocalización mío (el GeoTIFF de ASTER viene
   girado), corregido antes de leer los veredictos finales. Después de corregirlo, el control quedó al límite según su
   propia regla (abajo).

## Texto para comunicar (propuesta, lista para usar)

> **Los Venados, Puyehue Cordón Caulle.** En los satélites que vigilan el volcán de noche (MODIS y VIIRS, píxel de 375 m
> a 1 km), el campo geotermal Los Venados no se distingue del terreno que lo rodea: en tres meses de pasadas nocturnas
> VIIRS (septiembre a diciembre de 2026) ninguna noche quedó sobre el ruido. Con el térmico de ASTER, de 90 m, en 10
> escenas nocturnas utilizables de 2024 a 2026, sí aparece un foco caliente de pocas hectáreas en 6 de ellas, unos 8 °C
> sobre su entorno. Los campos Las Sopas y El Azufral muestran focos más intensos en casi todas las escenas, y el
> cráter de 2011-2012 sigue siendo lo más caliente del sistema (de 8 a 36 °C sobre su entorno). La fumarola de 96 °C
> medida en terreno (Dorsch, 2003) es un punto de pocos metros: a la resolución de estos satélites se ve la temperatura
> de superficie promediada en 90 m o más, que es otra cosa. Las imágenes de Sentinel-2 (de día) no ven ninguno de los
> campos: su banda infrarroja sólo detecta superficies de cientos de grados. ASTER dejó de adquirir en enero de 2026, así
> que para seguir este campo a 90 a 100 m habría que pedir tomas nocturnas de Landsat. Es un resultado de laboratorio:
> el control con el lago de lava de Villarrica quedó al límite, así que estas cifras son orientativas.

## Inventario de escenas nocturnas de 90 a 100 m (2024 a 2026)

* **Landsat 8/9 TIRS (100 m):** 0 nocturnas sobre Los Venados entre 2024 y 2026: 273 escenas, todas diurnas
  (elevación solar mínima 18,5°), catálogo STAC `landsat-c2l1` de landsatlook.usgs.gov. Entre 2013 y 2023 hay 4
  nocturnas, todas de abril y mayo de 2015 (path 121, row 156, dos de Landsat 8 y dos de Landsat 7). Landsat 8/9 sólo
  adquiere de noche a pedido.
* **ASTER TIR (90 m, 5 bandas de 8 a 12 µm), AST_08 v004:** 17 gránulos nocturnos (16 tomas distintas) de 2024-01-04
  a 2026-01-16 sobre Los Venados; 19 tomas sobre Villarrica. Según la ficha de la colección en CMR, el térmico de ASTER
  se apagó para siempre el 2026-01-16 a las 05:10:45 UTC por falta de potencia en Terra.
* Resolución: ASTER tiene 90 m reales en el térmico; el TIRS de Landsat, 100 m (se distribuye remuestreado a 30 m, que
  no agrega detalle). ASTER además separa temperatura y emisividad con sus 5 bandas.

## Método (preregistrado: `PREREGISTRO_ASTER.md`, commit 530014c63 de la rama `s231-caulle-venados`)

* Temperatura cinética de superficie AST_08 (`_SKT.tif`) y su QA, 36 gránulos (unos 30 MB), bajados una vez con el
  token de Earthdata en serie (`codigo\bajar_aster.py`).
* Factor 0,1 K: el manual de usuario v4 y el manual de ASTER consultados no lo dan; se infiere del rango (valores de
  2720 a 3063, el único factor decimal que da temperaturas posibles de noche). El manual da precisión relativa de
  0,3 K. QA: 144 coincide exactamente con el relleno fuera de la franja (valor 2000); 48, 176 y 192 marcan pocos
  píxeles, en Cordón Caulle más fríos que su escena (probable nube), pero en Villarrica la QA 48 marcó también el píxel
  más caliente del lago de lava en dos escenas (370 y 347 K, verificador del PR #1391, hallazgo H3): no es sólo nube.
  Se usa sólo QA 0. Dentro de las cinco zonas de Cordón Caulle no hay ningún píxel con QA distinta de 0 fuera del
  relleno en ninguna escena (`codigo\qa_en_zonas.py`, `qa_en_zonas_salida.txt`), así que esa exclusión no esconde
  calor allí; en Villarrica el conteo de 8 de 16 no cambia.
* Por escena y zona: ΔT medio (media del disco menos mediana del anillo de 0,75 a 3,0 km, sin calor conocido ni agua)
  y ΔT máximo (píxel más caliente del disco menos la misma mediana), contra los discos de control de S223 del mismo
  radio en la misma escena; escena utilizable si disco y anillo tienen 90 % de píxeles buenos y hay 10 controles o más.
* Hora: las tomas son de 02:19 a 03:16 UTC, primeras horas de la noche local. Queda algo de calor del día en el
  terreno; los controles en la misma escena y el mismo radio lo descuentan en promedio, no punto a punto.

## Resultados (`decidir_salida.txt`)

| Zona | Escenas utilizables | Píxel más caliente sobre el P95 de controles | Mediana ΔT máx | Mediana ΔT medio | Regla 2 |
|---|---|---|---|---|---|
| Cráter 2011-2012 (2,2 km) | 10 | 10 | +24,0 K | +1,8 K | SE VE |
| El Azufral (0,85 km) | 10 | 9 | +9,9 K | +0,7 K | SE VE |
| Las Sopas (0,5 km) | 12 | 9 | +9,1 K | -2,5 K | SE VE |
| **Los Venados (0,6 km)** | **10** | **6** | **+6,0 K** | **-1,2 K** | **SE VE** |
| Trahuilco (0,3 km) | 11 | 4 (y 2 en ΔT medio) | +2,6 K | +0,8 K | SE VE (débil: mediana del exceso sobre el P95 de sus controles -0,7 K) |

En las escenas que superan el fondo, la mediana del píxel más caliente es +8,5 K en Los Venados, +9,9 K en Las Sopas,
+10,6 K en El Azufral y +4,5 K en Trahuilco (`mediana_sobre_salida.txt`). Trahuilco pasa la regla 2 por poco y su foco
no se distingue con claridad: «foco en los cuatro campos» vale para El Azufral, Las Sopas y Los Venados.

(La regla 2 exigía 3 escenas o más y más de un tercio de las utilizables, contando ΔT medio o máximo; por azar se
espera una de cada veinte.)

**Orden (regla 3, preregistrada, por ΔT medio):** en las 10 escenas comunes a los cuatro campos, el mayor ΔT medio es
de Trahuilco en 7 y de El Azufral en 3; Los Venados en 0. La regla 3 da «Los Venados NO es la más caliente». El ΔT medio
castiga a los campos con un foco chico en terreno frío (Las Sopas y Los Venados tienen ΔT medio negativo), así que se
agregó el orden por el píxel más caliente.

**Cambio declarado 1 (post hoc, después de ver los resultados; `codigo\orden_aster.py`, `orden_salida.txt`):** orden
por el exceso del píxel más caliente sobre el P95 de los controles del mismo radio (normaliza por tamaño del disco). En
las mismas 10 escenas, el mayor exceso es de Las Sopas en 5, El Azufral en 4, Trahuilco en 1 y Los Venados en 0;
medianas: El Azufral +5,1 K, Las Sopas +4,4 K, Los Venados +0,7 K, Trahuilco -0,7 K. Las dos formas de ordenar coinciden
en que Los Venados no es la más caliente.

**Figura:** `fig_aster_zonas.png` (mapas de temperatura respecto del anillo alrededor de cada zona en las 9 escenas
utilizables por las cinco). El foco de cada campo se repite en el mismo punto: Las Sopas y Los Venados en el centro de
su círculo, El Azufral hacia el este de su círculo, el cráter en su respiradero central. La escena del 2024-03-02 sale
sin focos en ninguna zona (probable nube fina que la QA no marcó).

## Controles

* **Control positivo (a), Villarrica:** el lago de lava sale con su píxel más caliente sobre el fondo en 8 de 16
  escenas utilizables, entre +3,6 y +105 K, las 8 de enero a mayo de 2024. La regla pedía «la mayoría»:
  8 de 16 no es mayoría, así que **el control queda al límite y, por la letra del preregistro, falla**. Se informa igual
  porque la causa está a la vista en los datos: de junio a octubre de 2024 y en 2025-2026 el lago no aparece (lago bajo,
  costra o nieve en el cráter; no se verificó), y cuando aparece el método lo ve con decenas de kelvin. Rótulo de los
  veredictos de arriba: «con control positivo al límite».
* **Control positivo (b), cráter de Cordón Caulle:** ΔT medio positivo en 7 de 10 escenas: pasa.
* **El control atrapó un error.** La primera corrida calculaba las coordenadas con la transformación del GeoTIFF sin
  sus términos de giro (el AST_08 viene girado 8 a 13°, 13 a 20 m por píxel), y el disco quedaba corrido hasta 14 km. Se
  vio porque el lago de Villarrica no salía nunca y la cumbre nevada no era lo más frío. Los veredictos de esa corrida
  se vieron, y se descartan; están en `D:\vrp-trabajo\temporales\s231\caulle_aster\salida_sin_rotacion\`. El preregistro
  no cambió.

## Verificador limpio

Claude Sonnet 5.5 con contexto limpio y código propio
(`D:\vrp-trabajo\temporales\s231\caulle_aster\verificador_pr\INFORME_VERIFICADOR.md`, caminos sellados antes de leer
resultados). Reprodujo desde los GeoTIFF crudos 53 ΔT máximos (diferencia máxima 0,1 K) y los P95 de controles; confirmó
la geolocalización con la afín completa (el lago de Villarrica a 0,04 a 0,38 km del píxel más caliente; sin los términos
de giro, a 3 a 4 km); recalculó los 339 recortes de Sentinel-2 con las reglas del código GEE de la herramienta NHI v1.5
(0 diferencias, 0 píxeles) y los 6 y 2 de Villarrica; y comprobó que el preregistro de ASTER es el primer commit del PR
y no cambió. Con otra vara, un nulo de pares fijos de controles que conserva los desvíos persistentes de cada sitio,
también Las Sopas y El Azufral superan a Los Venados (posiciones 99,4 % y 98,6 % del nulo) y Los Venados supera a todos
sus controles. Hallazgos corregidos aquí: H1 (gravedad 3: el rótulo del control positivo fallido no llegaba al
resumen, al texto para comunicar, al LEEME ni al PR), «foco en los cuatro campos» no vale para Trahuilco, «unos 6 °C»
mezclaba las 10 escenas con las 6 que superan el fondo (8,5 K) y la QA 48 no es sólo nube.

## PR y visor

* PR [MendozaVolcanic/VRP-chile#1391](https://github.com/MendozaVolcanic/VRP-chile/pull/1391), rama
  `s231-caulle-venados`: sólo `experiments/_s230_caulle_venados/` (VIIRS, Sentinel-2, ASTER, informes, preregistros y
  salidas chicas); no toca lo publicado, así que no lleva fila en la ficha SDA. Sin mergear: espera el visto bueno de
  S231 (cola de fichas).
* Visor NHI: pedido a la sesión de las series SWIR y NHI (PR de la rama `s230-swir-nhi`) que sume las cinco zonas a su
  `config/laboratorio_nhi.yaml` con los centros y radios del laboratorio; sin respuesta al cierre de este informe.

## Lo que necesita decisión del dueño

1. **Si se encargan tomas nocturnas de Landsat 8/9** sobre Cordón Caulle (únicas de 90 a 100 m que quedan, con ASTER
   apagado). Las solicitudes de adquisición se hacen a USGS; no verifiqué el procedimiento ni sus plazos (SIN DATO).
2. **El texto para comunicar** de arriba: usarlo tal cual o ajustarlo.

## Archivos

`C:\vrp-trabajo\temporales\s231\caulle_seguimiento\`: `PREREGISTRO_ASTER.md` y su sha256, `ast08_noche.json`,
`ast08_villarrica_noche.json`, `codigo\` (bajar_aster.py, medir_aster.py, decidir_aster.py, orden_aster.py,
fig_aster.py), `decidir_salida.txt`, `orden_salida.txt`, `decision_aster.json`, `fig_aster_zonas.png`. Datos de ASTER:
`D:\vrp-trabajo\temporales\s231\caulle_aster\` (crudo_pcc, crudo_villarrica, salida, salida_sin_rotacion, docs).
