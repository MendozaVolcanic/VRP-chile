# ¿La subida lenta del cráter de Chillán se repite cada año? Criterio escrito antes de la tanda 2 (S244)

Escrito el 2026-12-27 19:27 UTC. La tanda 2 no se ha lanzado (última corrida de termico-noches: 52154966634, tanda 1).

**Lo que ya se sabía:** las noches de 2026 (suben de 5,4 a 13,0 °C), y la serie de día desde 2022, donde cráter y controles suben juntos cada
primavera. De las noches de 2022 a 2025 sólo se conocen las fechas del catálogo.

## Medida
- Noches despejadas y útiles, como las define `swir/termico_landsat.py`. Se mide la **diferencia del cráter con su entorno** (`dif`).
- **Temprano:** 1 de enero a 15 de marzo. **Tarde:** 1 de mayo a 30 de septiembre. Subida = mediana de tarde menos mediana de temprano.
- Las ventanas se eligieron mirando 2026: en 2026 la subida es, por construcción, clara; por eso 2026 es la referencia y no cuenta como repetición.
- Se sacan las noches con píxeles NHI en el cráter a 10 días o menos (calor de cientos de grados). Se informa también con todas.
- Referencia, 2026: subida 7,6 °C (13 y 16 noches). La mitad es 3,8 °C.

## Regla por año
- **No evaluable:** menos de 4 noches en alguna de las dos ventanas.
- **Se repite:** subida de 3,8 °C o más, y el intervalo de 90 % (remuestreo) queda entero sobre 0.
- **No se repite:** el intervalo de 90 % queda entero bajo 3,8 °C.
- **No se puede decir:** cualquier otro caso.

## Regla general
Años que pueden servir: 2023 y 2025. En 2024 hay tomas sólo hasta mayo y en 2022 sólo desde septiembre; si 2024 alcanza las 4 noches, se informa
y cuenta igual.
- **«Se repite»:** al menos dos años evaluables, y todos dan «se repite».
- **«No se repite»:** al menos dos años evaluables, y todos dan «no se repite».
- Si no, **«no se puede decir»**, con el detalle por año.

## Qué querría decir
- Se repite: la subida de 2026 es de la estación (nieve, frío) y no una señal previa a la lava.
- No se repite: 2026 fue distinto. **No prueba** que fuera el volcán: pudo ser un año con otra nieve. Se miran los controles de los mismos años, como
  descripción y sin cambiar el juicio.

El veredicto de vigilancia sigue siendo el de `CRITERIO.md`; esto es una pregunta aparte. Guion: `estacion.py`.
