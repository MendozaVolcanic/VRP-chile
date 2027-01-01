# Utilidad de la alta resolución para el monitoreo: criterio (S254), antes de medir

Ya se había visto: la serie de Chillán 2017 a 2018 y sus recortes (píxel rojizo del 2017-12-25), los conteos por año del
NHI y la reaparición de octubre de 2026. No se había cruzado toma a toma con VIIRS ni medido ningún índice débil.

**Toma útil:** nubes de escena bajo 30 % y fracción brillante del área bajo 0,5.
**Detección VIIRS:** de noche, 375 m, en la cumbre (archivo MIROVA hasta 2025 a 5 km o menos; VRP Chile `summit` en
2026), la noche del mismo día UTC o la siguiente.

- **A. Confirmación.** Por volcán, fracción de tomas útiles con píxel NHI cuando VIIRS detecta y cuando no, y por tramo
  de potencia (bajo 0,5; 0,5 a 1; 1 a 5; sobre 5 MW). Sirve para ubicar si la primera supera claramente a la segunda.
- **B. Aviso de reaparición.** Primera toma útil con 2 píxeles o más tras 90 días o más con al menos 5 tomas útiles en
  cero. Se cuenta cada aviso y cuántas detecciones VIIRS hubo en los 30 días previos (si ya había, no adelantó).
- **C. Píxel débil, Chillán.** Índice: máximo del NHI_SWIR en el cráter menos el percentil 99 del resto del recorte
  (píxeles con L2,2 > 0,5 y L0,7 < 90). Umbral: el máximo del índice en la línea base sin calor (2024-09-01 a
  2025-03-31). Sirve si marca antes que el primer píxel NHI en el episodio **2026** (no mirado); 2017 es exploratorio.
