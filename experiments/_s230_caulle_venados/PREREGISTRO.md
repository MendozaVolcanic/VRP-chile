# S230: Los Venados y Trahuilco junto al cráter, El Azufral y Las Sopas (preregistro, escrito antes de medir)

Escrito el 2026-12-20 (UTC) con la descarga NODD en curso (run 50614949356) y sin ninguna medida de las cinco áreas.
Laboratorio, perfil experimental: no toca la detección ni lo publicado. Continúa `experiments/_s223_pcc_vrp_areas`
(origin/main), cuyo `METODO.md`, con sus cambios declarados 1 a 6, rige todo lo que aquí no se cambia.

## Pregunta

¿Cuál de los campos geotermales de Puyehue Cordón Caulle irradia más de noche en el infrarrojo medio (I4, 3,74 µm):
Los Venados, El Azufral, Las Sopas o Trahuilco? En particular, ¿Los Venados supera a El Azufral y a Las Sopas?

Lo que la medida puede y no puede decir. La VRP es potencia radiada: crece con el área caliente y con su temperatura.
Una fumarola de 96 °C (Los Venados, Dorsch 2003) en un suelo de pocas decenas de metros casi no cambia la radiancia de
un píxel de 375 m: lo que el satélite ve es la suma de suelo tibio, vapor y fumarolas de todo el campo. «Más caliente»
aquí quiere decir «más potencia radiada de noche», en total (MW) y por unidad de área (MW/km²); no es la temperatura de
la fumarola más caliente, que sólo se mide en terreno.

## Datos

* VIIRS 375 m I4 e I5, NOAA-20 y NOAA-21, SDR de NOAA en NODD (AWS, anónimo, sin token), leídos con el lector de S225
  (`leer_nodd_v375.py`, sin cambios), caja de ±17 km por eje alrededor de Las Sopas (el lector L1B de S223 guardaba el
  rectángulo que contiene un círculo de 17,0 km). Pasadas: las 276 pasadas nocturnas V375 de los records de la vía de
  PuyehueCordonCaulle en origin/main, noches 2026-09-13 a 2026-12-13 (la ventana de tres meses de S223; 272 pasadas en
  S223). POR QUÉ NODD: los recortes L1B de S220 y S223 se borraron del disco el 2026-12-20 y NODD no compite con el
  token del NRT (A71).
* Geolocalización: S225 midió que NOAA ubica los píxeles 76 m (NOAA-20) y 20 m (NOAA-21) al E-NE de NASA, con
  radiancia I4 igual (cociente 1,0002). Se aplica la corrección mediana por satélite de S225 (`geoloc_corr.py`,
  `identidad_s225.json`) para acercarse al L1B; la corrida sin corrección va como sensibilidad.

## Áreas (config/areas_laboratorio.yaml, geotermia de PuyehueCordonCaulle)

| Área | Centro | Radio | Distancia a Las Sopas |
|---|---|---|---|
| Cráter 2011-2012 | -40.525499, -72.146137 | 2,2 km | 3,55 km |
| El Azufral | -40.5456, -72.1710 | 0,85 km | 5,65 km |
| Las Sopas | -40.4954, -72.1608 | 0,5 km | 0,04 km |
| Los Venados | -40.47244, -72.19473 | 0,6 km | 3,87 km |
| Trahuilco | -40.45191, -72.25504 | 0,3 km | 9,36 km |

Los Venados y Trahuilco salen de `OTROS_CALOR` y pasan a `AREAS` (`comun.py`). El conjunto de calor conocido no
cambia, así que los controles de 2,2, 0,85 y 0,5 km son los de S223 (22, 105 y 127, verificado con la geometría antes de
medir) y los de 0,6 y 0,3 km salen de la misma malla y las mismas reglas: 119 y 152. Cobertura: Los Venados con su anillo
llega a 7,5 km de Las Sopas y Trahuilco a 12,7 km; la regla de cobertura por pasada de S223 (cambio 1) los mide sólo
donde el recorte los cubre.

## Medidas (sin cambio)

`vrp_mw` (la preregistrada de S223, primaria) y `vrp_corr_mw` (cambio 2 de S223, secundaria), por pasada, con el mismo
fondo, el mismo coeficiente de la vía (18,0 × 0,140625 km²) y el mismo máximo por noche y piso P95 de los controles.
Cielo según la propia imagen (cambio 5).

## Estimadores y reglas de decisión (comparar.py, escrito antes de los datos)

1. **¿Los Venados se ve?** Apilado (media de todas las pasadas válidas) contra las medias de sus 119 controles de
   0,6 km. Veredicto «SOBRE EL RUIDO APILADO» si queda sobre el 95 % de los controles; si no, «DENTRO DEL RUIDO». Se
   informa para «todas» y «cenit<40» (cenit del cráter, como `apilado.py`), y por noche: noches sobre el piso P95.
2. **¿Supera a los otros?** Diferencia media Los Venados menos X (X = El Azufral, Las Sopas; también cráter y
   Trahuilco, informativos) en las pasadas donde ambas áreas valen, con intervalo del 95 % por remuestreo de noches
   enteras (2.000 réplicas, semilla 230). Veredicto «VENADOS SUPERA A X» si el intervalo queda entero sobre 0, «X SUPERA
   A VENADOS» si queda entero bajo 0, «NO SE DISTINGUEN» si contiene el 0. En total (MW) y por km².
3. **Respuesta corta.** Primaria: `vrp_mw`, conjunto «todas», en total. Los Venados es «el campo geotermal que más
   irradia» sólo si supera a El Azufral y a Las Sopas con esa regla. Si no se distingue de alguno, se dice así, con el
   intervalo. El cráter no es un campo geotermal y se informa aparte.
4. **Placebo (tasa de falsas diferencias).** La misma comparación entre 200 pares al azar de un disco de control de
   0,6 km y uno de 0,5 km (y de 0,85 km), sin calor conocido. Si más del 10 % de los pares «se distinguen», la regla 2
   no está calibrada y sus veredictos se rotulan «SIN CALIBRAR».
5. **Control positivo (línea base roja de la medida).** Misma corrida con `VRP_INYECTAR=venados:0.5`: se suman 0,5 MW
   parejos a los píxeles de Los Venados en cada pasada. Se espera que el apilado de Los Venados suba 0,50 MW (± 0,02,
   la única diferencia es la parte del área que cae fuera del recorte) y que, si el original quedaba DENTRO DEL RUIDO, el
   veredicto cambie. Si no sube, el instrumento no ve lo que pone y no se informa nada como resultado.
6. **Identidad con S223 (¿NODD reproduce el L1B?).** `linea_base.py` compara noche a noche cráter, El Azufral y Las
   Sopas contra `D:/vrp-trabajo/temporales/s223/pcc_vrp_areas/tres_meses`. Se acepta el producto si en el cráter la
   correlación de Spearman noche a noche es ≥ 0,8 y los pisos P95 de los tres radios quedan entre 0,67 y 1,5 veces los
   de S223. Si no se cumple, los resultados se informan rotulados «PRODUCTO SIN IDENTIDAD» y no se compara con S223.

## Lo que no se mide

VIIRS 750 y MODIS: con píxel de 750 m y 1 km, Los Venados (1,1 km²) y Trahuilco (0,28 km²) caen en uno o dos píxeles y
se mezclan con su anillo (S223, cambio 7); queda fuera de esta tarea. Tampoco el día (la radiancia solar a 4 µm tapa un
campo débil).
