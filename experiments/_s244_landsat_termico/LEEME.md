# Serie térmica de Landsat 8/9 en Láscar, Nevados de Chillán y Villarrica (S244, 2026-12-27)

Laboratorio. No toca la detección ni la vista operacional y no está publicado. Criterio escrito antes de medir los cráteres:
`CRITERIO.md` (huella en `CRITERIO.sha256`). Medida y veredicto: `swir/termico_landsat.py`. Series: `data/laboratorio_termico/<área>/serie.json`.

## Qué salió

| Volcán | Momento | Últimos 12 meses | Desde septiembre de 2022 |
|---|---|---|---|
| Láscar | día | 16 despejadas de 42: **no sirve**, los controles se mueven con el cráter (0,57) | 89 de 185: **sirve** para cambios mayores que 4,2 °C (controles 0,21) |
| Láscar | noche | Landsat no lo toma de noche | igual |
| Nevados de Chillán | día | 10 de 42: **no sirve** | 53 de 186: **no sirve**, los controles se mueven con el cráter (0,84) |
| Nevados de Chillán | noche | 12 de 25: **sirve** para cambios mayores que 1,4 °C | las mismas 25 noches |
| Villarrica | día | 31 de 84: **no sirve** (ruido de 12,2 °C) | 118 de 368: **sirve** para cambios mayores que 9,4 °C |
| Villarrica | noche | 10 de 28: **sirve** para cambios mayores que 2,0 °C, con el mínimo de tomas | 93 de 157: **sirve** para cambios mayores que 2,7 °C |

- **De noche funciona.** Sin sol, el terreno queda parejo y el cráter resalta solo. En Chillán pasó de 12 a 14 °C sobre los controles en
  septiembre de 2026 a 20 °C el 10 de octubre y 90 °C el 18 de octubre, con la lava. En Villarrica sigue al VRP (correlación de rangos 0,89).
- **De día, con cuidado.** En un año el sol y la nieve mandan. En Láscar la serie larga sí separa dos períodos calientes (noviembre de
  2022 a enero de 2023 y marzo de 2025 a mayo de 2026) de dos años en calma, y sigue al VRP (0,71). Con un solo año no se podría afirmar.
- **La máscara de nubes de USGS bota la lava.** En Chillán, las tomas de día del 17 de octubre al 18 de noviembre de 2026 (22 a 89 °C en el
  cráter) salen marcadas con nube o borde de nube y no cuentan. Los gráficos las muestran con círculo vacío.

Las correlaciones con el VRP y el NHI se calcularon después de aplicar el criterio y no entran en el veredicto.

## Límites
- Temperatura de brillo, píxel nativo de 100 m: un foco chico se ve más tibio de lo que es. No es potencia.
- El período se amplió de 12 meses a septiembre de 2022 antes de ver resultados, porque el catálogo diurno es gratis. El criterio no
  dice cuál de los dos períodos manda: por eso van ambos.
- En Villarrica no hay terreno sin calor a la altura del cráter (2829 m): los controles están entre 2112 y 2278 m.
- El veredicto nocturno de Chillán sale de 12 noches de tres meses y un solo episodio de lava.
- Las noches de Villarrica se eligieron en S232 (con calor o frías según MIROVA; se omitieron las intermedias): la muestra no es pareja.
- Cuatro pasadas de día de 2022 no se pudieron leer (`dias_sin_leer`). Una noche sin bajar no es una noche sin calor.

## Noches sin bajar
Nevados de Chillán 291 (61 de los últimos 12 meses, enero a agosto de 2026) y Villarrica 159 (57 de los últimos 12 meses, repartidas en
el año). En Chillán no cambiarían el veredicto de noche por sí solas, pero darían la línea base previa a la lava. En Villarrica **sí podrían
cambiar el de 12 meses**: tiene justo 10 tomas despejadas y los controles están cerca del límite (0,44 contra 0,5).

**Flujo para bajarlas: `.github/workflows/termico-noches.yml`** (`swir/termico_noches.py`), sólo a mano, una sesión de USGS y una carga a
la vez. No escribe en el repo: deja las series como archivo de la corrida y entran por PR. Tandas: desde 2025-12-28 (118 noches),
2025-01-01 a 2025-12-27 (137) y 2022-09-01 a 2024-12-31 (195), cada una con `previa` igual al número de la corrida anterior. A
unos 15 segundos por toma, cada tanda cabe en su tope de 60 minutos. En Villarrica entran todas las que faltan, para corregir la
selección no pareja. Se juzgan con el mismo `CRITERIO.md`; si el veredicto de Villarrica cambia, se dice.

## Datos y fuentes
- Día: Landsat C2 nivel 2, banda ST_TRAD, desde Planetary Computer, sin cuenta. Factor 0,001 y relleno -9999: USGS, «Landsat 8-9
  Collection 2 Level 2 Science Product Guide» (LSDS-1619 v6.0), Tabla 6-1, p. 12. Comprobado rehaciendo la radiancia con la
  temperatura de superficie, la emisividad y la atmósfera del mismo producto: 0,17 °C de diferencia (Láscar, 2026-01-02).
- K1 y K2: MTL de cada escena. Fórmula y bits de calidad: cita en `swir/lector_landsat.py`.
- Noche: nivel 1. Villarrica, recortes de S232 (USGS M2M). Chillán, visor Chillan-Landsat-Termico. USGS no produce temperatura de
  superficie de noche (misma guía).
- Relieve: Copernicus GLO-30.

Guiones en orden: `s01_relieve.py`, `s02_dia.py [segundos]` (se reanuda), `s03_serie.py`, `s04_figuras.py`, `s05_maqueta.py <salida.html>`.
