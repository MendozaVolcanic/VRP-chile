# Validación de la capa SWIR contra MOUNTS y con negativos limpios (S216, 2026-12-10)

Código congelado en `699bfdb14` (rama `s216-swir-flujo`, con lectores, piso A y piso B en su versión final) y copiado
fuera del repo antes de correr, para que ninguna edición cambiara el código a mitad de la corrida (A112). Datos
leídos de las fuentes publicadas: Sentinel-2 L1C de Earth Search, Landsat C2 L1 de USGS M2M y el CSV publicado de
MOUNTS-Chile (`csv/all_thermal.csv`, bajado el 2026-12-10; nunca su carpeta local). Nada de esto se escribió en
`data/swir/` del repo.

## Qué se corrió

- Sentinel-2, 2026-11-09 a 2026-12-09: Villarrica, Láscar, Copahue, Planchón-Peteroa, Nevados de Chillán, Llaima (los
  6 que MOUNTS publica) e Isluga y Tupungatito (control nulo, sin actividad conocida en esa ventana). Salida:
  `corrida_s2_mes.txt`.
- Landsat 8/9, misma ventana: Isluga, Tupungatito y Villarrica. Salida: `corrida_landsat_mes.txt`.
- Resultado: 118 escenas registradas (98 Sentinel-2 y 20 Landsat), 0 fallas, 0 escenas sin dato (`resumen_por_volcan.txt`); 0 URLs ni tokens en
  los registros de Landsat (búsqueda de «https» y «token» en las dos salidas: 0 líneas).

## Piso A contra MOUNTS (misma escena, mismo algoritmo)

Cruce por inicio de la toma (`validar_mounts.py`; pares en `pares_mounts_s2_2026-11-09_a_12-09.csv`):

| Medida | Valor |
|---|---|
| Escenas nuestras en los 6 volcanes de MOUNTS | 71 |
| Pareadas con MOUNTS | 65 |
| Mismo número de píxeles | 56 |
| Ambos detectan | 13 |
| Ambos en cero | 49 |
| Sólo MOUNTS detecta | 3 |
| Sólo nosotros detectamos | 0 |

Lectura geológica:
- **Coincidencia casi total en lo chico.** En Villarrica (lava en el cráter, 3 a 6 píxeles) y en los cúmulos de 9
  píxeles o menos el conteo coincide en todas las escenas menos una (Villarrica 2026-11-13: MOUNTS 3, nosotros 4). Se
  comparan conteos por escena, no posiciones píxel a píxel. En ese tamaño sólo actúan las pruebas espectrales (Ec. 1 a
  4), que son literales.
- **Ninguna alerta propia donde MOUNTS no ve nada** en el mes, con escenas nubladas incluidas.
- **Tres detecciones de MOUNTS que no vemos, todas de la misma toma (2026-11-23 14:36:49 UTC)**: Láscar 2, Copahue 2 y
  Villarrica 1 píxel. En Láscar la caja estaba despejada y nuestro paso 1 no marca ningún candidato. Que las tres sean
  de la misma toma hace sospechar de esa toma o de cómo MOUNTS la procesó, pero no se pudo descartar una diferencia del
  lector o del detector: MOUNTS no publica sus imágenes en su repo, así que queda **sin explicar**.
- **Nevados de Chillán, cúmulos grandes (20 a 50 píxeles): damos menos que MOUNTS** (p. ej. 22 contra 36 el 2026-12-03).
  Ahí manda el paso 3 (recorte del halo con TIflex, Ec. 6 y 7), cuya lectura es decisión propia (D-A3). Variantes
  medidas sobre las mismas 8 escenas (`variantes_paso3.py`, salida `variantes_paso3_chillan.txt`):

  | Lectura del paso 3 | Iguales a MOUNTS | Suma de diferencias |
  |---|---|---|
  | Actual: recta de cuartiles, diferencia con signo | 3 de 8 | 36 |
  | Recta de media y desviación, con o sin signo | 4 de 8 | 32 |
  | Cuartiles con intervalos de 0,5 | 1 de 8 | 38 |
  | Cuartiles, diferencia absoluta | 1 de 8 | 85 |

  Ninguna reproduce todo (el 2026-11-23 y el 2026-12-08 todas dan 30 y 10 contra 37 y 15 de MOUNTS), y con 8 casos la
  diferencia entre la actual y la de media y desviación es chica. No se cambió el detector: **D-A3 la decide Nicolás**.

## Control nulo (A110)

Isluga y Tupungatito, 39 escenas (27 Sentinel-2, 12 Landsat): **1 escena con alerta del piso A**, Isluga
2026-11-26 (Sentinel-2): 8 píxeles, todos de la prueba α, en dos grupos a 2,5 y 4,9 km del punto del volcán (distancia de gran círculo desde los píxeles registrados), con 90 %
de la caja nublada y 1555 píxeles saturados por nube brillante. Es el falso positivo por nube que el propio algoritmo
admite; como el piso A es réplica no se le agregó filtro. La página muestra la fracción de nube de cada escena, y el
piso B no midió nada en esa escena (todos sus candidatos bajo nube: `candidatos_bajo_nube`).

## Piso B (experimental, no es MIROVA)

Midió sólo donde el piso A alertó: Nevados de Chillán (9 escenas), Villarrica (4 en Sentinel-2 y 3 en Landsat). Marcó
como dudosos por la regla de Planck 10 píxeles en Chillán y 4 en cada sensor en Villarrica (`resumen_por_volcan.txt`).
No hay contra qué compararlo en estas fechas: los casos de Layana 2020 (Láscar 2013, Villarrica 2015) quedan
pendientes.

## Lo que no se verificó

- Las tres detecciones de MOUNTS del 2026-11-23.
- La capa OLI/MSI de MIROVA (`NPixHot`): no hay lector de esa capa (scraper P7 abierto desde S131).
- Landsat contra una vara externa (MOUNTS sólo publica Sentinel-2).
- El piso B contra los valores publicados por Layana 2020.
