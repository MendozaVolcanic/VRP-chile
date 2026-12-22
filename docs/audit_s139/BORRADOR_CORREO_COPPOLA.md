# Preguntas técnicas sobre el algoritmo de MIROVA (retirado)

> **Retirado el 2026-12-22.** Este archivo tenía una lista de preguntas técnicas de septiembre de 2026, escrita cuando el código de
> VIIRS 750 de MIROVA aún no se publicaba. Quedó superada: ese código, disponible en OSF desde julio, contesta la mayoría para VIIRS 750.
> Se conserva la ruta porque otros documentos la citan. Las citas por número de línea se refieren a la versión anterior, en el historial de git.

Dónde está hoy cada tema:

| Pregunta | Tema | Dónde seguir |
|---|---|---|
| 1 | Cómo se combinan los umbrales en los Tests 2 y 3 | D26 |
| 2 | Banda 22 como primaria en MODIS | D21 |
| 3 | Compuerta de temperatura | D22 |
| 4 | Fondo del VRP | D25 |
| 5 | NTI sobre K1 y saturados | D23, D24 |
| 6 | Solape de barridos y caja de la cumbre | D18, D28 |
| 7 | Ajuste del fondo | D29 |
| 8, 9 y 10 | Piso del archivo en el NRT, Tupungatito ausente del archivo, fondo global o local | Sin respuesta publicada |
| 11 | Qué distancia se publica | D8', `docs/audit_s139/DISTANCIA_MIROVA_VS_TIF.md` |
| 12 | Cómo se calcula el ETI | El código publicado: NTI menos NTIbk |
| 13 | Test integrado y de temperatura de brillo | D30, D31 |
| 14 | Cambio de formato de los GeoTIFF | D17 y regla A106 de `CLAUDE.md` |

Las D están en `docs/MIROVA_DIVERGENCES.md`; la comparación con el código publicado, en `docs/S158_CODIGO_MIROVA_VS_VRP_CHILE.md`.
