# Centro y radio de las áreas del laboratorio NHI: Láscar, Nevados de Chillán y Villarrica (S231)

`s01_centro_y_extension.py` lee tomas Sentinel-2 L1C (Earth Search, sin credencial) con `swir/laboratorio_nhi.py`,
clasifica con `swir/nhi.py` y mide:

- **Centro del cráter activo**: el método de Villarrica (S230). En cada toma con 5 o más píxeles NHI a menos de 1200 m
  del punto de partida, el centroide de esos píxeles ponderado por la radiancia de 2,2 µm; el centro es la mediana de
  esos centroides y la dispersión, la distancia de cada uno a la mediana.
- **Extensión de la superficie caliente**, para el radio: distancia al centro de cada píxel NHI (P50 a P99) y, por
  toma, el radio que contiene el 95 % de sus píxeles. Criterio del radio: el valor que en 9 de cada 10 tomas contiene
  ese 95 % (`r95_por_toma_p90_m`).

| Volcán | Tomas leídas | Con 5 o más píxeles | Centro (lat, lon) | Distancia al punto de partida | Dispersión mediana | r95 en 9 de 10 tomas | Radio elegido |
|---|---|---|---|---|---|---|---|
| Láscar (2022-09 a 2026-12) | 341 | 39 | -23,362818, -67,731242 | 22 m del vent | 6 m | 74 m | 150 m (cráter interior, Ai et al. 2025) |
| Nevados de Chillán (2020 a 2023, nubes < 5 %) | 335 | 110 | -36,866968, -71,377597 | 363 m del punto de MIROVA | 20 m | 253 m | 250 m (dato) |
| Villarrica (2022-09 a 2024-10) | 181 | 128 | -39,420153, -71,939892 | 0,4 m del centro de S230 | 10,5 m | 252 m | 100 m (lago de lava, lámina; píxeles hasta unos 290 m en fases fuertes, P99 287 m) |

Las cifras de la tabla salen de los JSON de esta carpeta (`s01_<volcán>.json`). Uso:
`python s01_centro_y_extension.py <Volcan> <desde> <hasta> [nubes_max_pct]`.
