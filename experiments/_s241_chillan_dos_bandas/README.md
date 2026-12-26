# Nevados de Chillán, 2026-12-26 06:06 UTC: dos bandas de VIIRS, 101,8 y 10,4 MW

Pregunta: ¿el valor de 750 m es una lectura falsa? Respuesta: no. El calor es real, la onda corta respalda el orden de magnitud de 750 m y las dos bandas de 3,7 um (M12 e I4) quedan bajas. Resumen en `docs/MIROVA_DIVERGENCES.md`, D38.

- `bajar.py`: baja el SDR y la geolocalización de NOAA-20 desde el archivo público de NOAA (sin clave; guarda unos 90 días).
- `leer.py`: píxeles originales alrededor del cráter en M8, M10 a M16, I4 e I5, con sus banderas.
- `fisica.py`: exceso sobre el fondo por banda razón entre I4 y M12, y lo que predicen las bandas de onda corta para M12, I4 y M13.
- `zen.py`: razón entre 375 y 750 m de la misma pasada según el ángulo de vista (lee copias en una carpeta temporal: `chi.json` es `data/mirova_equivalent/NevadosDeChillan.json` y `mir.json`, `data/mirova/NevadosDeChillan.json`, ambos de main del 2026-12-26).

No probado: el mecanismo (promedio a bordo de muestras saturadas).
