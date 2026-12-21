# Clase cumbre o lejana de lo publicado antes del 2026-12-09, rehecha desde (X0, Y0) (S231)

## Qué y por qué

MIROVA decide si un calor es «del cráter» midiendo la distancia desde el centro de su imagen, (X0, Y0). Desde el
2026-12-09 (0f78939c6, S216, decisión 6) la vía hace lo mismo, pero sólo hacia adelante: lo publicado antes seguía
medido desde el cráter, y la serie tenía dos reglas mezcladas. Aprobado por Nicolás el 2026-12-21, con la medición
completa a la vista, se rehace la clase de lo anterior para que toda la serie use la regla vigente.

La detección, el VRP y la posición no cambian: sólo el origen de la distancia que decide la clase. Por eso no hace falta
reprocesar: `reclasificar.py` recalcula desde los campos del record lo mismo que escribe `procesar_grilla` con
`pos_clase` (pipeline/mirova_v750_codigo.py): `distance_class`, `primary_cluster.centroid_dist_km` (desde X0, Y0),
`primary_cluster.centroid_dist_vent_km` (la distancia al cráter que tenía), `origen_dist_clase`, `origen_clase_lat/lon`
y `anomaly_pixels[].dist_clase_km`. `final_hotspot_dist_km`, `hotspot_*` y `dist_km` siguen midiendo desde el cráter.

## Resultado

- 10.642 records reescritos (los de la vía sin `origen_dist_clase`); en ellos cambian sólo esos campos (comprobado
  record por record contra origin/main: 76.841 records idénticos, ningún cambio fuera de la clase).
- 35 pasadas cambian de clase: Láscar 3, Planchón-Peteroa 6, Cordón Caulle 13, Tupungatito 13. Coincide con la
  medición de S216 (`experiments/_s216_dec6/`), repetida hoy sobre main en `medicion_x0y0.txt`.
- En el tablero aparecen 11 detecciones (3 de 1 MW o más, la mayor Láscar 12,9 MW el 2025-08-23) y desaparecen 24
  (6 de 1 MW o más). Cada una de las 24 está registrada en `docs/alertas_perdidas_explicadas.json`
  (`inventario_alertas.txt`: 24 perdidas, 0 sin explicar).
- Con dato de MIROVA hay 10 de esas pasadas: 9 coinciden con la clase nueva y 1 no (Tupungatito 2026-06-05, 0,42 MW,
  que MIROVA vio).

## Controles

- Identidad: sobre los 689 records que la vía ya escribió con la regla nueva, el mismo cálculo reproduce clase,
  distancia, origen y distancia por píxel en los 689 (sin tocarlos).
- Mutación: con el origen corrido 300 m, el control falla en los 689.
