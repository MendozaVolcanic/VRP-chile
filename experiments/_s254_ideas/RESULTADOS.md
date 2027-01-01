# Pruebas de alta resolución (S254, 2026-12-31)

Criterio: `CRITERIO.md`, subido antes de leer resultados. Programa: `correr.py`. Sin verificador independiente.
Contiene datos modificados de Copernicus Sentinel; Landsat de USGS.

## A. Chillán, Sentinel-2 a 20 m, 2016 a marzo de 2018
- Sin tomas de 2016 en el catálogo usado: **la línea base que pedía el criterio no existe**.
- 2017: 49 tomas (33 con nubes bajo 30 %), **una** con píxeles calientes: 2017-01-06, 7 píxeles, confirmada en el recorte.
- Del 2017-10-17 al 2017-12-16: 11 tomas con nubes bajo 30 % y **cero** píxeles. No se vio antes del domo.
- 2017-12-20: una mancha clara (pluma o nube) tapa el cráter. 12-25 y 12-27: un píxel rojizo bajo el umbral.
  2018-01-01: primer píxel marcado. 2018: 18 de 30 tomas con píxeles (enero a marzo).
- VIIRS 375 m (archivo MIROVA) había dado señales el 5, el 14 y el 17 de diciembre de 2017.

## B. Landsat térmico de día (criterio de S244)
| Área | Período | Tomas despejadas | Veredicto del criterio | Lectura |
|---|---|---|---|---|
| Tupungatito | 2022-09 a 2026-12 | 15 de 373 | «sirve»: supera a los controles en 87 %, señal mediana 13,4 °C, ruido 10,1 | **No vale**: ver abajo |
| Chillán | 2016-01 a 2017-12-16 | 12 de 44 | no sirve: el control se mueve igual | Sin tomas despejadas entre mayo y el 16 de diciembre de 2017 |

**Por qué el «sirve» de Tupungatito no vale.** El mapa (`tupungatito_termico.png`) muestra que el 59 % de una ventana de
2 × 2 km está más de 8 °C sobre lo esperado. No es un foco en el cráter: es el contraste entre roca o agua y el glaciar,
que la recta de altura y sol no corrige, con controles elegidos sólo por relieve. El criterio de S244 no miraba esto.
**Para otra vuelta:** elegir controles con la misma cubierta (roca, nieve, agua) o usar tomas nocturnas.

Chillán 2016-10-29 da 20 °C de señal sin nieve en el cráter; no se investigó.

## Lo que no se probó
- **Landsat de noche:** pide la cuenta de USGS que comparten los flujos diarios.
- **ECOSTRESS:** pide la cuenta de NASA del proceso operativo.
