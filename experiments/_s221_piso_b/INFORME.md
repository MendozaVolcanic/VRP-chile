# Piso B de la capa SWIR contra lo publicado por Layana et al. 2020 y contra escenas reales (S221, 2026-12-13)

Pregunta: ¿el piso B (método de VOLCANOMS sin persona, `swir/detector_piso_b.py`) da lo que publicó su autora y qué
hace sobre escenas reales con y sin calor? Por qué importa: el piso B se quiere mostrar a Susana Layana y al equipo,
y hasta hoy sólo estaba validado con escenas sintéticas. Vara: lo publicado por la autora, OVDAS y el SWIR (regla
A115), no MIROVA. Cada número de este informe sale de un script de esta carpeta con su salida al lado (`*_salida.txt`).

## 1. Qué escenas existen para el caso publicado

`lascar_2013_buscar.py` (salidas `lascar_2013_buscar_salida.txt` y `lascar_2012_2013_buscar_salida.txt`, USGS M2M,
Colección 2 nivel 1). En la órbita de Láscar hay OLI (Landsat 8) el 2013-04-02 (órbita 232/076), 04-12, **04-28**,
**05-14**, 05-30 y 06-15, y ETM+ (Landsat 7) el 04-04, 04-20, 05-06 y 05-22. Las dos fechas del texto del paper son
de OLI: no hay ETM+ esos días. El piso B no lee ETM+ (`swir/lector_landsat.py` sólo acepta LC08 y LC09), así que
las fechas ETM+ quedan sin comparar.

## 2. Qué publicó la autora (lectura del paper en la imagen de la página, A95)

- Texto, p. 24: máximo de SWIR1 de 372 W m⁻² sr⁻¹ µm⁻¹ el 2013-04-28 y de SWIR2 de 193 el 2013-05-14.
- Fig. 10 (p. 26): el eje x **no es lineal en el tiempo**: es una barra por imagen. Las marcas rotuladas están a
  igual distancia (75 a 78 px a 400 dpi) aunque separan de 48 a 112 días, y con la serie de todas las imágenes Landsat
  que contienen a Láscar (ETM+ y OLI, órbitas 232 y 233), sin la LT08 del 2013-03-10 (sólo térmica), las 11 marcas
  caen exactamente cada 6 imágenes (`comparar_fig10.py`). Con esa serie cada barra queda a menos de 0,04 de su ranura.
- Con ese fechado, la figura pone la barra de SWIR2 de 192,7 (el 193 del texto) el **2013-04-28** y la barra de SWIR1
  recortada por el borde (≥249, la del 372) el **2013-05-14**: **al revés de lo que dice el texto**. Las barras se
  midieron por color en la página renderizada (`digitalizar_fig10.py`); la escala se comprueba porque la barra máxima
  de SWIR2 da 192,7 contra 193 del texto.
- Verificador limpio y ciego (`verificador_lectura/RESPUESTA.md`, con sus propios scripts sobre el raster de la
  p. 26): eje por imagen (30 marcas a 70 px con 48 a 352 días entre ellas), el mismo fechado y los mismos valores con
  1 a 2 unidades de diferencia, y la misma inversión entre texto y figura en 2013. En 2016 y 2019 la figura sí calza
  con el texto (máximos en el orden y con los valores del texto).
- Otros valores con fecha en el texto: Láscar 2015-04-02 SWIR1 = 0; 2016-03-03 SWIR2 = 190; 2016-05-22 SWIR1 = 183
  (p. 24); Villarrica 2016-06-16, 17 y 49; 2016-10-06, 1061 y 634 (p. 20). Villarrica 2015-05-05 (1191 y 699) y
  Láscar 2019-12-06 no tienen escena OLI ese día (`villarrica_publicados_salida.txt`, `lascar_publicados_salida.txt`).
- Suplementario S1 (Láscar, TM, 1989-12-14): 309 en SWIR1, 453 en SWIR2 y 300 en TIR. El texto de la p. 22 da para
  esa misma fecha 283 y 342. No calzan (lo confirma el verificador).
- Saturados (§2.6, p. 9): el píxel que el sensor resetea a cero se «reconstruye» con el valor saturado, que el paper
  escribe 65.536 para OLI (el máximo de 16 bits es 65.535). La selección de píxeles es por banda (p. 11).

## 3. Resultado: piso B tal como corre a diario contra lo publicado

`tabla_publicados.py` (salida `tabla_publicados_salida.txt`), 11 escenas OLI y 19 comparaciones.

**Detección: igual en las 19 comparaciones.** Donde la autora publica cero (5 valores: Láscar 2013-04-12 y
2013-06-15 en las dos bandas, 2015-04-02 en SWIR1) el piso B da cero; en las dos de 2013 el piso A no marcó nada
(cajas con 91 % y 80 % de nube). Donde publica calor (14 valores en 8 escenas), el piso B mide calor en todos.

**Magnitud: del mismo orden, con sesgos por banda.** Razón piso B / publicado:

| Banda | n | Razones | Mediana |
|---|---|---|---|
| SWIR2 | 7 | 0,67; 0,88; 0,90; 0,68; 0,79; 0,93; 0,48 | 0,79 (siempre bajo) |
| SWIR1 | 6 | 1,41; 1,31; 1,30; 0,29; 1,46; 0,45 | 1,30 |

Más la barra recortada de SWIR1 del 2013-05-14 (≥249; 372 según el texto): el piso B da 108.

## 4. De dónde sale cada diferencia (una decisión por vez, `variantes.py`)

| Decisión declarada | Variante medida | Efecto medido |
|---|---|---|
| Sin ojo humano: candidatos = máscara del piso A | candidatos = todo píxel a 0,3 km del piso A | SWIR2 pasa a mediana 0,96 con dispersión mínima (0,93 a 1,19 salvo Villarrica 2016-10-06, 0,63). **La diferencia de SWIR2 es de selección**: la autora marca la zona anómala entera, que en SWIR2 incluye el borde tibio; el piso A deja sólo el núcleo |
| Mediana del cociente SWIR/NIR (el paper dice «average») | media de cocientes | menos de 2 % en casos fuertes; en débiles, mucho: Villarrica 2016-06-16 SWIR1 de 24,8 a 10,6; Láscar 2013-05-30 de 87,2 a 75,2 |
| Radiancia en vez de DN | Ec. 8 a 10 en DN | hasta 12 % (Villarrica 2016-10-06 SWIR1 527 contra 473); en Villarrica 2016-06-16 SWIR1 deja de pasar el umbral |
| Parámetros atmosféricos fijos | no aplica al SWIR | sólo entran al TIR (Ec. 32); la autora no publica TIR con fecha para comparar |
| **Nuevo: píxel saturado** | píxel con bandera de saturación (QA_RADSAT) a la radiancia de saturación (§2.6, p. 9: «rebuild» con el valor saturado) | SWIR2 de mediana 0,79 a 0,96, pero Villarrica 2016-06-16 se va a 1,99 |
| **Nuevo: centro de lava reseteado** | además, saturados 8-conexos al piso A como candidatos | Villarrica 2016-10-06 SWIR1 de 0,45 a 0,86 |

Lo nuevo, no declarado en la ficha: (a) en Villarrica 2016-10-06 (lago de lava) hay píxeles con bandera de
saturación cuyo SWIR2 vale −2,0 y 3,5 W m⁻² sr⁻¹ µm⁻¹ (techo de la banda: 31,1). Es el «reset» que describe el paper
(Fig. 1C): el centro de la lava satura y el producto entrega un número bajo. El piso A no lo marca (no pasa sus
pruebas espectrales) y el piso B nunca lo mide: subestima justo lo más caliente. (b) En Láscar 2013 hay píxeles con
bandera de saturación en SWIR2 y valores de 8 a 17 contra un techo de 30,6: la bandera también cae en vecinos del
píxel saturado (remuestreo), y llevarlos al techo sobrestima (Villarrica 2016-06-16). Qué hacer con los saturados
es una decisión: no se cambió el código.

**SWIR1 sigue sin explicar.** Ninguna variante corrige el +30 % de Láscar 2013 ni el 0,29 de Láscar 2016-05-22 (el
fondo de esa escena tiene desvío 4,9 y sólo 2 píxeles pasan el umbral). Hipótesis no comprobable sin la autora: elige
menos píxeles en SWIR1 que los que pasa el umbral (la selección es por banda, p. 11).

## 5. Banda 10 en Colección 2: el 0,29 era doble corrección (arreglado)

El 0,29 de Layana §2.5 (p. 8) viene de Blackett 2014 (p. 7, Ec. 3), que trabajó con productos anteriores al
2014-02-03. Es el sesgo medio de luz parásita que USGS empezó a quitar en el procesamiento desde esa fecha (Gerace y
Montanaro 2017, RSE 191:246, p. 247; aviso de calibración de USGS de enero de 2014); en la Colección 1 USGS lo
reemplazó por la corrección completa de luz parásita (aviso del 2019-12-15) y la Colección 2 la trae (DFCB LSDS-1822
v7.0, p. 34: campo `DATA_SOURCE_TIRS_STRAY_LIGHT_CORRECTION`). El MTL real de la escena de Láscar del 2013-04-28,
generada el 2020-09-12, trae ese campo con valor `"TIRS"` (`mtl_luz_parasita_salida.txt`). Restar 0,29 bajaba
0,29 / 0,7954 = 0,36 W m⁻² sr⁻¹ µm⁻¹ la radiancia corregida de cada píxel. Arreglo: el piso B ya no lo resta; la
versión del bloque sube a 2 (los registros con versión 1 lo tienen restado, sólo en el TIR de Landsat 8). Prueba roja
contra main: `tests/test_swir_piso_b_banda10_c2_s221.py`; mutaciones 5 de 5 muertas (`mutar_banda10_salida.txt`).
Nota: `lascar_2013_correr_salida.txt`, `villarrica_publicados_salida.txt` y `lascar_publicados_salida.txt` se
corrieron con el código de main (con el 0,29); sus valores TIR son los viejos. El SWIR no cambia.

## 6. Escenas reales con y sin calor

**Registro publicado, un mes** (`resumen_registro.py`, 2026-11-10 a 12-10, 11 volcanes, S2 y Landsat): el piso B
mide calor sólo en Nevados de Chillán (domo; S2 7 de 8 escenas, Landsat 3 de 4) y Villarrica (lago de lava; S2 3 de
8, Landsat 3 de 8). En los otros 9 volcanes, 0 en todas las escenas, porque el piso A no marcó nada. Como el piso B
sólo mide donde marcó el piso A, **sus falsos positivos son los del piso A**.

**Contra MOUNTS** (`cruce_mounts.py`, 30 escenas S2 pareadas por S216): MOUNTS con calor, piso B con calor en 7 de
7; MOUNTS sin calor, piso B en cero en 23 de 23.

**La marca de Planck marca calor real.** En el mismo mes, de los píxeles térmicos del piso B quedaron marcados como
dudosos 4 de 6 en Villarrica Landsat, 2 de 15 en Villarrica S2, 5 de 22 en Chillán Landsat y 1 de 71 en Chillán S2:
lava y domo, no reflejo. En los casos publicados (Láscar y Villarrica activos) marcó 0 salvo Láscar 2015-04-02 (2 de
5). La marca no sirve para separar calor de reflejo sobre volcanes nevados con lava.

## 7. Archivo de invierno 2026 (nieve), Sentinel-2

`python -m swir.correr --sensor s2` del 2026-06-01 al 2026-08-31, por mes, con el código de esta rama y el registro
fuera del repo; resumen con `resumen_registro.py` (salida `archivo_invierno_salida.txt`). Tres volcanes sin calor
conocido (Isluga, Llaima, Tupungatito) y Villarrica como positivo. Fallas de lectura: 4 de 176 (2 fuera de la huella,
1 de formato, 1 de conexión), no medidas.

| Volcán | Escenas medidas | Piso A con alerta | Piso B con calor | Píxeles B (dudosos) |
|---|---|---|---|---|
| Isluga | 40 | 1 | 1 | 1 (0) |
| Llaima | 44 | 2 | 0 | 0 |
| Tupungatito | 43 | 0 | 0 | 0 |
| Villarrica | 45 | 11 | 9 | 39 (5) |

- **Negativos: 1 falso positivo del piso B en 127 escenas, sin marca.** Isluga 2026-07-04: el piso A marca 3 píxeles
  a 3,5 a 4,4 km del cráter y el piso B mide 1 en SWIR2 (2,8 W m⁻² sr⁻¹ µm⁻¹). La imagen (`mirar_escena.py`,
  `mirada_isluga_20260704.png`) muestra un campo de nubes finas que la máscara de Sentinel-2 no recoge; el exceso es
  mayor en SWIR2 que en SWIR1 (2,79 contra 1,94), así que la marca de Planck no lo señala. Los 2 de Llaima (piso A, 1
  píxel cada uno) no pasan el umbral del piso B: ahí la media más 3 desvíos filtra al piso A.
- **Villarrica**: el piso B mide calor en 9 de las 11 escenas con alerta del piso A; la marca de Planck señaló 5 de 39
  píxeles de lava (en el 2026-06-08, los 3 de la escena).

## 8. Qué cambia y qué queda para decidir

Cambia en código: sólo la banda 10 (§5). No cambia: selección, saturados, marca de Planck. Para decidir (Nicolás):
(1) si el piso B lleva los píxeles con bandera de saturación a su radiancia de saturación (lo que pide el paper,
§2.6) y si suma como candidatos los saturados pegados al piso A; (2) si los candidatos se amplían a una zona alrededor
del piso A para acercarse a la selección humana en SWIR2 (antes, medir falsos positivos en negativos con nieve).
