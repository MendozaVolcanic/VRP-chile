# S214, acta S213 decisión 6: ¿desde dónde se mide el lado del cráter?

Medición pedida por Nicolás el 2026-12-07 (acta `docs/ACTA_AUDITORIA_S213_2026-12-06.md`, decisión 6, hallazgo
D-603): «medir primero cuántas pasadas publicadas cambian con un A/B, y decidir con ese número». Aquí sólo se mide;
`pipeline/` no se toca. Datos: `data/mirova_equivalent/` de los 11 Tier A en `origin/main` ddf2db062 (toda la
historia publicada, 2025-02-15 a 2026-12-06), extraídos con `git -c core.autocrlf=false archive`.

## Respuesta corta

Si el lado del cráter se midiera desde el centro de la grilla de MIROVA en vez de desde el vent, cambiarían **35
pasadas en toda la historia** (22 meses): 24 dejarían de publicarse y 11 aparecerían. Todas nocturnas, todas VIIRS
(27 en 375 m, 8 en 750 m), ninguna MODIS, y sólo en cuatro volcanes: Tupungatito y Cordón Caulle (13 cada uno),
Planchón-Peteroa (6) y Láscar (3). En los últimos 30 días cambia **una**.

Donde MIROVA tiene una distancia en su tabla, el centro coincide con MIROVA en **6 de 6** y el vent en **0 de 6**. Si
se juzga lo que el tablero publica en las pasadas que cambian y que MIROVA calificó, el centro acierta en **9 de 10**
y el vent en **1**. **Recomendación: adoptar el centro de MIROVA** para `distance_class`, en un PR aparte con A45.

## Por qué importa el punto desde el que se mide

MIROVA separa el calor «del volcán» del calor «lejano» con un círculo: dentro del radio interior de su KML
(`inner_radius_km`, 3 a 20 km según el volcán) la anomalía es ALERTA; fuera, la tabla la marca FALSO_POSITIVO (un
incendio, otro centro eruptivo, una fumarola lejana). Ese círculo está centrado en el centro de su grilla UTM fija.

Nosotros copiamos el radio de MIROVA, pero lo centramos en el vent: el cráter que Nicolás verificó en terreno (decisión
S98, `pipeline/geo_utils.py::get_detection_anchor`). Como geología, el vent es el punto correcto para decir «esto es el
cráter». Como clon, es un híbrido: el radio de MIROVA alrededor de un punto que MIROVA no usa. En siete de los once
volcanes los dos puntos están a menos de 0,9 km y el híbrido no se nota. En tres se nota:

| Volcán | vent a centro de la grilla | radio interior |
|---|---|---|
| Cordón Caulle | 7,58 km | 20 km |
| Tupungatito | 4,83 km | 7 km |
| Planchón-Peteroa | 2,07 km | 3 km |

(salida, línea «separacion vent a centro de la grilla»). Un foco que cae entre los bordes de los dos círculos cambia de
lado según quién mida. En Tupungatito el vent está a 4,8 km del centro y el radio es 7: un foco a 2,4 km del vent, del
lado opuesto al centro, queda a más de 7 km del centro y MIROVA lo llama lejano.

## Qué cambia para el operador

Una pasada `summit` sale en el gráfico del volcán y cuenta como alerta del cráter; una `far` queda oculta salvo con el
interruptor «incluir lejanas». En las 35 pasadas, el cambio de clase y el cambio de publicación coinciden uno a uno
(ninguna cambia de clase sin cambiar lo publicado, ni al revés).

- **Desaparecen 24**, 18 de ellas bajo 1 MW; las mayores: Cordón Caulle 3,615 MW (2025-11-25), Planchón-Peteroa 3,105 MW
  (2026-09-16, que MIROVA llama lejana a 3,46 km en su tabla), Cordón Caulle 2,652 y 2,362 MW (2025).
- **Aparecen 11**, casi todas bajo 0,5 MW; la mayor, Láscar 12,874 MW (VIIRS 750, 2025-08-23): a 5,71 km del vent y
  4,91 km del centro, con radio 5. MIROVA no tiene fila para esa pasada (sin referencia).
- **Últimos 30 días** (2026-11-06 a 12-05): una sola, Tupungatito 2026-11-17 06:36, 0,513 MW, que hoy publicamos como
  cráter y MIROVA llama lejana a 8,05 km. Con el centro dejaría de publicarse.

El costo, dicho como trade-off: con el centro, un foco real cerca del vent pero del lado opuesto al centro pasa a
«lejano» (perdemos la pasada en la vista por defecto; sigue con «incluir lejanas»). Es lo mismo que hace MIROVA, así
que para el clon no es un falso negativo nuevo: es igualar su vara. Con el vent, publicamos como cráter calor que MIROVA
declara lejano (sobrepublicación contra la referencia).

## Contra MIROVA

Sólo desde 2026-03-01 (A119): antes la tabla no tenía FALSO_POSITIVO (desde 2026-01-16) y Tupungatito tenía radio 5 y
no 7 (hasta 2026-02-23), así que las 20 pasadas anteriores que cambian no tienen vara y quedan sin juzgar.

En 2026-03-01 a 2026-12-05 cambian 15 pasadas: 4 con alerta de MIROVA (`pos`), 4 que MIROVA llama lejanas (`far_ref`),
2 negativos limpios (MIROVA miró ese gránulo y no vio nada) y 5 sin información.

- **Lado, con la distancia de la tabla** (la fuente más creíble): 6 pasadas; el centro coincide en 6 y el vent en 0.
- **Lado, con tabla u OCR**: 8; el centro en 7 y el vent en 1. La que gana el vent es Tupungatito 2026-06-05 04:48, sólo
  OCR y anterior al 2026-06-13, cuando el OCR no medía distancia (A119): no sirve de vara de posición.
- **Publicación** (acierta quien publica una `pos` y calla una `neg_limpio` o `far_ref`): 10 pasadas con veredicto; el
  centro acierta 9 y el vent 1 (la misma Tupungatito 06-05).
- **Negativos limpios y totales del tramo** (A98), sobre las 3.961 pasadas con cúmulo: publicamos en negativos limpios
  75 de 82 con el vent y 73 con el centro; en `far_ref`, 18 de 436 contra 14; en `pos`, 2.182 de 2.250 contra 2.184. El
  cambio mejora las tres en la dirección de MIROVA, pero es pequeño frente al total: no mueve ninguna métrica de
  fondo, corrige casos de borde.

## El «14» del verificador

El acta dice «14 en 30 días»; los 14 del verificador VD son de **marzo a diciembre** (2026-03-01 a 12-05, 3.961
pasadas nocturnas con cúmulo), no de 30 días. En 30 días es 1. Con su método exacto (`banco_paridad.cargar_nuestros`,
`d_mc` haversine desde `mirova_center_*` de `volcanoes.yaml`) reproduzco **14** sobre los datos de hoy y **14** sobre
los de su base (e956bd923), con el mismo reparto: Tupungatito 6, Cordón Caulle 5, Planchón-Peteroa 2, Láscar 1.

Mi brazo principal mide desde el centro de la grilla (`x0, y0` de `pipeline/grillas_mirova.yaml`, en UTM, la misma
distancia plana que `procesar_grilla`) y da 15 en esa ventana. La diferencia es una pasada de borde: Planchón-Peteroa
2026-03-02, a 3,04 km del centro de la grilla y 2,99 del de `volcanoes.yaml`, con radio 3. En toda la historia, 35
(grilla) contra 37 (`mirova_center_*`).

**Sub-pregunta para el PR: ¿cuál de los dos centros usa MIROVA?** Están a 0,11 a 0,40 km. Midiendo desde cada uno
nuestro píxel alertado más lejano (la definición de `Distancia_km` de MIROVA, hallazgo 608) contra la distancia de su
tabla, `mirova_center_*` (del KMZ) reproduce mejor la tabla en 9 de 11 volcanes y la grilla en 2 (Lastarria y Cordón
Caulle); en Isluga la mediana del error baja de 0,339 a 0,021 km (salida, bloque «CUAL CENTRO»). Ambos centros dan el
mismo veredicto contra MIROVA en las 6 pasadas con tabla (columnas `c_mc`, `c_centro` y `c_mirova_tabla` de
`salida/pasadas_que_cambian.csv`). Recomiendo que el PR use `mirova_center_*`, que además es el
origen que ya usan el banco (`d_mc`) y las comparaciones de radios.

## El instrumento (A110)

- **P1, el nulo**: recalculando la distancia desde el vent con mi código, la diferencia con `centroid_dist_km` guardado
  es de 0,0011 km como máximo en 10.626 pasadas con cúmulo, y cambian **0** clases y **0** publicaciones. Si mi
  distancia no fuera la de producción, se vería aquí.
- **P2, puede dar distinto de 0**: un origen corrido a propósito (vent más el radio interior hacia el este) mueve 6.383
  pasadas; dos records sintéticos en Tupungatito (a 6,9 km del vent y 11,7 del centro; a 7,1 del vent y 2,3 del centro)
  cambian de publicación 1 a 0 y 0 a 1, como deben. La identidad del predicado del banco da `([0,1,1,1,0],[1,0])`.
- «Publica» es el predicado del tablero ejecutado con node sobre `frontend/index.html` de `origin/main`
  (`banco_paridad.correr_node`, A97), con `distance_class` y `primary_cluster.centroid_dist_km` reescritos como los
  escribiría `procesar_grilla` con el otro origen. La salida es determinista (dos corridas idénticas).

## Qué no mide

- Supone que el cambio toca sólo el origen de la distancia (de donde salen `distance_class`, `centroid_dist_km` y
  `final_hotspot_dist_km`). No toca la caja de detección: en nuestro código también está centrada en la celda del vent
  (`caja_roi(celda_crater=celda_de(vent))`); si la del `.m` de MIROVA va en el centro de la grilla es otra pregunta,
  que no medí. Por eso aquí la detección, el VRP y la posición radiante no cambian.
- Las pasadas sin cúmulo no tienen clase y no cambian.
- Nuestra clase usa el centroide del cúmulo de la alertada más radiante (regla de Nicolás del 2026-11-15); MIROVA usa
  el píxel alertado más lejano. Ese otro cambio no se mide aquí.

## Recomendación

**Adoptar el centro de MIROVA** (`mirova_center_*`) para `distance_class` y `centroid_dist_km`, y conservar la
distancia al vent en un campo propio que diga desde dónde mide (A3), porque al operador le sirve saber cuán lejos del
cráter está el foco. Es un PR aparte con A45 (tag defensivo y sí de Nicolás antes de tocar `pipeline/`), ficha SDA al
día y una decisión de Nicolás sobre la historia: reescribir las 35 pasadas ya publicadas o aplicarlo sólo hacia
adelante. Quedarse con el vent mantiene una sobrepublicación chica pero sistemática contra MIROVA en los tres volcanes
donde el vent se aleja del centro.

## Reproducir

```bash
mkdir -p D:/vrp-trabajo/temporales/s214-acta6/base
V="Lascar Lastarria Isluga Tupungatito PlanchonPeteroa NevadosDeChillan Llaima Villarrica Copahue PuyehueCordonCaulle Chaiten"
F=""; for v in $V; do F="$F data/mirova_equivalent/$v.json"; done
git -c core.autocrlf=false archive ddf2db062 scripts pipeline frontend volcanoes.yaml latest_consolidado.csv \
  data/mirova_reference config $F | tar -x -C D:/vrp-trabajo/temporales/s214-acta6/base
python -I experiments/_s214_acta6/medir_origen_centro.py D:/vrp-trabajo/temporales/s214-acta6/base \
  experiments/_s214_acta6/salida D:/vrp-trabajo/temporales/s213-audit/vd/base/data/mirova_equivalent
```

Salidas: `salida/salida.txt` (todos los números de este informe), `salida/stderr.txt` (avisos A119 del cargador de la
referencia) y `salida/pasadas_que_cambian.csv` (las 39 pasadas que cambian con alguno de los dos centros). La tabla
completa por pasada (10.626 filas) queda fuera del repo, en
`D:/vrp-trabajo/temporales/s214-acta6/pasadas_con_clase.csv`. Tarda 1,5 minutos.
