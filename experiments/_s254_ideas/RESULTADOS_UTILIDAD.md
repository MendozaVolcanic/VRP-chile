# Qué aporta la alta resolución al monitoreo (S254, 2026-12-31)

Criterio: `CRITERIO_UTILIDAD.md`, subido antes de medir. Programas: `utilidad.py` (A y B), `pixel_debil.py` (C).
Sin verificador independiente.

## A. Confirmar y ubicar: tomas útiles con píxel caliente (Sentinel-2 y Landsat)
| Cráter | VIIRS sin señal | menos de 0,5 MW | 0,5 a 1 MW | 1 a 5 MW | 5 MW o más |
|---|---|---|---|---|---|
| Chillán | 25/318 (8 %) | 9/50 | 7/12 | 98/140 (70 %) | 47/55 (85 %) |
| Láscar | 7/40 (18 %) | 20/182 | 23/62 | 176/210 (84 %) | 9/9 |
| Villarrica | 31/75 (41 %) | 26/59 | 11/13 | 57/57 | 48/48 |
| Peteroa | 0/40 | 1/125 | 1/2 | 1/2 | sin casos |
| Tupungatito, Isluga, Chaitén, Caulle (cráter) | 0 | 0 | 0 | 0 (4 casos, Caulle) | sin casos |

Con 1 MW o más, en Chillán, Láscar y Villarrica la toma útil suele mostrar dónde está el calor. «VIIRS sin señal»
incluye noches nubladas, que no se separaron.

## B. Aviso de reaparición (2 píxeles o más tras 90 días en cero)
Seis avisos: Chillán 2026-10-29; Láscar 2018-07-31, 2025-02-24 y 2026-02-11; Villarrica 2024-12-03; Peteroa 2025-11-18.
**Los seis tenían detecciones VIIRS en los 30 días previos** (Villarrica sólo una, de 0,17 MW). No adelanta.
La fecha de Chillán depende del filtro de toma útil: el primer píxel de ese episodio es del 2026-10-11 (con nubes).

## C. Píxel débil, Chillán (bajo el umbral del NHI)
Umbral 0,077 (63 tomas sin calor).
- 2017 (exploratorio, ya mirado): marca el 2017-12-25, una semana antes del primer píxel NHI. VIIRS fue antes.
- 2026 (no mirado): marca el 2026-09-08 con 0,085, apenas sobre el umbral; las dos tomas medibles siguientes quedan bajo
  él; la señal clara es del 10-14, con píxeles NHI. **Cumple el criterio al pie de la letra, pero no sirve en la práctica.**

## Qué integrar (propuesta, no hecho)
1. Junto a cada alerta de cráter, la toma de alta resolución más cercana: «calor visto», «no visto» o «nublado», con imagen.
2. Una nota de cambio de estado «calor a 20 m tras N meses», como contexto y no como alerta.
3. En Villarrica, la serie de píxeles como indicador del lago, también cuando VIIRS no marca.

No integrar: el índice débil ni el térmico diurno. En los cráteres donde nunca marca, decir «no lo ve», no «cero».
