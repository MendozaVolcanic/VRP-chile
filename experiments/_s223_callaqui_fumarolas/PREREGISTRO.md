# Preregistro S223 Callaqui (escrito el 2026-12-13 antes de extraer las posiciones de las pasadas)

Qué sabía al escribirlo (para que conste el sesgo posible): el informe S222 (`experiments/_s222_preliminares/INFORME.md`
en origin/main) da una fuente fija de 8 noches V375 con centro (-37,92886; -71,45078), a 0,14 km del centro de grilla.
No he leído aún ningún record de Callaqui con su posición. La fumarola de referencia (F) salió del mapa de Moreno y
Lahsen (1986) con `s01_fumarola_mapa.py` sin usar esa cifra, y la cumbre (S) del DEM Copernicus GLO-30.

## Puntos de referencia

| Punto | lat, lon (WGS84) | Fuente |
|---|---|---|
| F, fumarola del mapa | media de 4 variantes, `salidas/fumarola_mapa.csv`; incertidumbre de georreferencia 0,36 km (dispersión máxima) | Moreno y Lahsen 1986, Fig. 2, p. 4 |
| S, cumbre topográfica | máximo del DEM a menos de 6 km del punto del yaml | Copernicus GLO-30 (tile S38 W072) |
| C, centro de la caja | (-37,93; -71,45) | `pipeline/grillas_mirova.yaml` (centro_lat/lon de Callaqui) |
| Y, punto del catálogo | (-37,92; -71,45) | `volcanoes.yaml` (ERROR, corregido después: el de origin/main es -37,93; ver nota al final) |

Advertencia escrita antes de mirar: F, S y C están a 0,3 km o menos entre sí. Ninguna prueba espacial con píxeles de
375 m o más puede separar «calor de la fumarola» de «calor en la cumbre» ni de «sesgo hacia el centro de la caja».
La prueba de posición es necesaria, no suficiente.

## Conjunto

- Records de `data/historia_34/Callaqui.json` y `data/sombra_34/Callaqui.json` (origin/main c889efcb), sin duplicar
  (volcán, sensor, fecha-hora).
- Principal: **publicadas nocturnas** con el predicado del tablero para preliminares (S222 s01):
  `primary_cluster.vrp_mw > 0` y `primary_cluster.centroid_dist_km <= 5`, y `diag_codigo_mirova.dayflag == 0`.
- Secundario: toda pasada con `primary_cluster.vrp_mw > 0` (día y noche, cualquier distancia), informado aparte.
- Posición: `final_hotspot_lat/lon` (posición «radiante» del record). Por familia: MODIS, V750, V375.

## Estadísticos

- D_med: mediana de la distancia de las posiciones a F.
- K: número de publicadas a 1,0 km o menos de F (1,0 km = mismo radio de fuente fija de S222; cubre la incertidumbre
  de F, 0,36 km, más la media diagonal de una celda de 750 m).
- Lo mismo respecto de S y de C, sólo descriptivo.

## Nulo (definido antes de mirar)

N1: cada publicada se recoloca uniforme dentro de la caja sensible de su sensor, la única zona donde la vía puede
detectar: V750 cuadro de ±2.625 m alrededor de (X0, Y0); MODIS ±2.500 m; V375 cuadro de 13 x 13 celdas de 375 m
centrado en la celda de 375 m más cercana al punto del yaml (caja_v375). 10.000 simulaciones, semilla 223.
p_D = P(D_med simulada <= observada); p_K = P(K simulada >= observada). Significativo si p < 0,01.

Como F está casi en el centro de la caja, N1 sólo prueba «concentrado en el centro de la caja más que al azar».

Agregado antes de extraer posiciones (al leer `caja_roi`, que dice que la zona fuera de la caja sensible también se
busca, con umbrales conservadores): N2, cada publicada uniforme en el disco publicado de 5 km alrededor de C
(predicado del tablero). N2 es más laxo que N1; la regla de conclusión usa N1. Cajas tomadas del código de origin/main
(`grilla_del_volcan`, `caja_roi('def')`, `caja_v375` con el punto del yaml, que es el cráter que recibe el
procesador cuando el yaml no trae `vent_lat`: `pipeline/process_viirs.py:781`), celda por celda, con su extensión.

## Agua (A54)

Distancia de cada posición al polígono de agua JRC más cercano de `frontend/agua/Callaqui.geojson`; marcar si hay
agua a 1 km o menos. Clase c si la mayoría cae sobre o junto al agua.

## Regla de conclusión (fijada antes de mirar)

- **CONFIRMADO**: p_K < 0,01 en N1, mediana de posición a <= 0,74 km de F (0,36 + media celda de 750 m), sin agua a
  1 km, y una fuente independiente y moderna que ponga la fumarola en el mismo sector. Además, el confundidor cumbre o
  centro de caja tiene que quedar descartado por algo que no sea la posición (por ejemplo, otros volcanes nevados con
  la misma caja no muestran la misma concentración).
- **SOSPECHA**: hay concentración significativa y cae junto a F, pero el confundidor cumbre/centro no se puede
  descartar o F descansa sólo en un mapa esquemático de 1986.
- **SIN DATO**: menos de 5 publicadas nocturnas, o sin concentración (p_K >= 0,01).

## Notas posteriores (no cambian lo de arriba; dicen qué se corrigió y por qué)

- **Punto del catálogo**: el preregistro anotó -37,92 (valor de GVP, leído del checkout de otra rama). En origin/main
  c889efcb `volcanoes.yaml` dice -37,93 desde S190 (ficha RNVV), que es también el centro de la caja. Encontrado por el
  verificador (H4). `s02_posiciones_nulo.py` ahora lo lee del archivo; el p por pasada no cambia.
- **Nulo por sitio**: el nulo N1 preregistrado cuenta pasadas, y siete de las ocho cercanas a F son dos celdas
  repetidas (verificador, H1). Se agregó un nulo por sitio distinto, que da p_K = 0,066. El veredicto se lee con ese.
- Las cajas en «±2.625 m» y «±2.500 m» son metros con punto de miles (2,625 km y 2,5 km).
