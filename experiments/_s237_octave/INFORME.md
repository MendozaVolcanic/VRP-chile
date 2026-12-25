# El detector de producción contra el código original de MIROVA, en Octave (S237, 2026-12-24)

**Resultado: 0 diferencias en 1.853 escenas.** La copia en Python que publica las cifras (`pipeline/mirova_v750_codigo.py`,
main en `21fd46159`) marca los mismos píxeles que el código de MIROVA y da el mismo VRP (diferencia relativa máxima
4e-16, redondeo de la máquina).

## Por qué se repitió

Lo que se publica como «calor» depende de que nuestra copia haga lo mismo que el original. Las comparaciones anteriores
(S159, S162, S165) eran sobre todo de VIIRS 750 de noche. Faltaban las escenas donde una traducción puede fallar sin que
se note: el día, cuando el Sol calienta el suelo y cambian los umbrales; los sensores de otra resolución; varios focos a la
vez; y el calor pegado al borde de la franja del satélite, donde no hay terreno frío con el que compararlo.

## Qué se comparó

| Familia | Escenas | Con alerta | De ellas |
|---|---|---|---|
| VIIRS 750 | 415 | 289 | Etna, O2 de noche, 55 pasadas de día reales de Chillán, reflejo solar en el límite de 12 grados |
| VIIRS 375 | 724 | 197 | 378 de noche reales, 47 de día reales de Chillán, 40 reales en las grillas de Quetrupillán y Lanín |
| MODIS | 714 | 167 | 405 de noche reales |

Además, en las tres: escenas reales tratadas como de día, con las cajas de los volcanes preliminares (VIIRS 375 y MODIS), y
sintéticas armadas sobre escenas reales con varios focos, manto de más de 30 celdas, huecos y borde de dato. En 49 escenas
ningún píxel alertado tenía fondo y en 61 le faltaba a una parte: también coinciden. Tabla completa en `comparar_salida.txt`.

## Cómo se sabe que la comparación ve un error

Se rompió a propósito el código de MIROVA de cinco maneras (umbral absoluto, piso diurno, segundo pase, halo del fondo y
límite del reflejo): las cinco se acusan (`mut_salida.txt`).

El relleno del fondo (`fillmissing2`) no existe en Octave. Se comparó la matriz que el original le entrega (idéntica) y el
relleno se volvió a medir contra las salidas guardadas de MATLAB R2026b: 311 de 311 escenas de VIIRS 750 con las mismas
alertas, VRP a 1,6e-15; 422 de VIIRS 375 a 2,2e-16 (`anclar_matlab_salida.txt`).

## Límites

- MIROVA sólo publica su código de VIIRS 750. En VIIRS 375 y MODIS se corrió ese código cambiando las dos longitudes de onda
  y el coeficiente: prueba que la traducción es fiel, no que MIROVA use esos números (D36).
- Las 40 escenas reales sobre grillas preliminares no tienen alerta; las que sí la tienen usan la caja del preliminar sobre
  una escena de otro volcán.
- No hay escenas de día reales de MODIS, sólo nocturnas tratadas como diurnas y sintéticas.
- No se prueba la interpolación a la grilla: aquí entra la escena ya en grilla.
- El módulo compara números en `float32`; producción interpola en `float64`.

## Cómo repetirlo

Sin Octave: `python -m pytest --noconftest tests/test_port_contra_octave_s237.py`. Usa `tests/data/octave_s237.npz`, 64
escenas con la salida del original. Con Octave 11.3 y su paquete `image`: `armar.py`, `correr.m`, `comparar.py`, en ese orden.
El juego completo (139 MB) está fuera del repo; sha256 `7f3128926d4a13f3cc5c8ebbfc523de7da4f38c1dc13d172e79937419da48ff3`.
