# Criterio de lectura (S254, 2026-12-31), escrito antes de ver los resultados

Ya se sabía al escribirlo: las detecciones MIROVA de Chillán en 2017 (§3.4 del plan) y que el NHI no marca nada en
Tupungatito en 2025 y 2026.

## A. Chillán, Sentinel-2 a 20 m (círculo del laboratorio NHI), 2016-01-01 a 2018-03-31
- **Se vio antes del domo** si hay al menos una toma con píxeles NHI (n_total > 0) entre el 2017-01-01 y el 2017-12-16,
  confirmada mirando el recorte, y 2016 no muestra píxeles con la misma frecuencia.
- Si no hay, se dice "no se vio", con el número de tomas útiles (nubes de escena bajo 30 %) de los 60 días previos.

## B. Landsat térmico de día (banda 10), criterio sellado de S244 sin cambios
`experiments/_s244_landsat_termico/CRITERIO.md`. Tupungatito: 2022-09-01 a 2026-12-30. Chillán: 2016-01-01 a
2017-12-16 (antes del domo), con el mismo veredicto y además la lista de la señal toma a toma de 2017.
