# Veredicto del verificador: búsqueda ciega, piloto Cordón Caulle (S221, pieza 4)

Carpeta de trabajo: `C:\Users\nmend\AppData\Local\Temp\claude\s\882520156819\scratchpad\busqueda_ciega\verificador\`
(scripts `cache_campos.py`, `a1.py` a `a14.py`; sólo se escribió aquí). No vi ninguna conclusión del autor: sólo
`PREREGISTRO.md`, `ciega.py`, las salidas y el mapa.

## Veredicto: VÁLIDA CON RESERVAS

- **El cálculo es fiel al preregistro y reproducible.** Reimplementé D, mitades, f y la condición `ok` de forma
  independiente y vectorizada (`a4.py`, desde los mismos recortes): coincide con `ciega_celdas.npz` hasta 7e-5 K en
  m, mA y mB, hasta 0,002 en f, y `ok` es idéntico. Con el nulo del autor, mis percentiles dan los mismos umbrales
  (0,4972 K y 0,2638 K).
- **La garantía estadística que el preregistro le atribuye al criterio primario es falsa**, y por eso los dos
  «sitios nuevos» no pueden leerse como candidatos. Son la tasa de falsos del método. El control positivo sólo
  demuestra sensibilidad para el cráter 2011. El control secundario no puede rechazar nada por construcción.
- Si la lectura dice «el método replica los tres controles y deja dos sitios en el nulo que el geólogo debe
  juzgar», es honesta. Si los presenta como hallazgos, no lo es. Con lo que hay, el método no está listo para ir
  a ciegas a otros volcanes sin rediseñar el control de falsos.

## Hallazgos por gravedad

### Alta

**A1. Las mitades par/impar NO son independientes donde importa; el cálculo «0,1 falsas» no vale.**
- En el nulo, corr(m_A, m_B) = 0,866 (Spearman 0,82) (`a1.py`). El preregistro supone independencia
  (0,005 × 0,005 × ~4.000 = 0,1). Con la independencia real darían 0,06 celdas en el nulo (2.414 × 2,5e-5).
- Observado: **7 celdas del nulo cumplen los tres criterios** (`ciega_salida.txt:29,31`: 6 + 1 celdas). Una cópula
  gaussiana con ese rho predice 5,3. Con rho = 1 serían 12.
- Cualquier partición da lo mismo. 300 particiones aleatorias por noche: media 8,8 celdas (rango 6 a 12), corr 0,854
  (`a5.py`). Primera mitad contra segunda de la ventana: 9. NOAA-20 contra NOAA-21: 7. Cenit bajo contra alto: 10. Es
  decir, la «replicación» no agrega nada sobre usar una sola vez la ventana completa: lo que domina es un sesgo
  persistente de terreno que replica igual en cualquier mitad.
- Consecuencia: la tasa real de falsos del criterio primario es ~0,3 % de las celdas (7/2.414), unas 9 celdas en las
  3.269 analizadas, en 2 a 3 sitios. Los 2 sitios del nulo (7 celdas) son justo eso. De las 27 celdas candidatas, 20
  están en los tres controles positivos y 7 en el nulo.
- Verifiqué además que par/impar no sólo parte noches sino fases del ciclo orbital: la geometría se repite cada 16
  días (VJ1, cenit 55,2 y 59,7 el día 0, 55,1 y 59,7 el día 16) y 16 es par, así que cada mitad tiene ocho fases
  distintas del ciclo y siempre 3 pasadas por noche (126 NOAA-20 y 126 NOAA-21 en cada mitad). Eso podría haber
  sido un problema de geometría, pero no lo es: agrupar por geometría (48 grupos) explica el 9,66 % de la varianza
  por celda contra 9,52 % con etiquetas permutadas (`a13.py`). No hay efecto de geometría detectable. El sesgo es
  de superficie, no de visión.

**A2. El control positivo «sale» pero no demuestra poder de discriminación para señales como Las Sopas o El Azufral.**
- m de Las Sopas = 0,77 K y de El Azufral = 0,67 K. El máximo del nulo es 0,74 K, y sus celdas candidatas valen
  0,44 a 0,74 K (`a6.py`). Sopas y Azufral están dentro de la cola del nulo. Sólo el cráter (1,8 K) y 8 celdas
  (todas del cráter y Sopas) superan a todo el nulo.
- Que pasen es robusto (100 % de 300 particiones aleatorias, `a10.py`), pero el mismo umbral deja pasar 7 celdas
  nulas de igual magnitud. Sensibilidad y falsos están en el mismo rango de m. No es ciego tampoco: Sopas y Azufral
  fueron los blancos de v3 antes de fijar estos umbrales (no encontré evidencia de que se hayan afinado, pero el
  autor conocía sus valores).

**A3. El control secundario (BH) con 0 celdas es un defecto de diseño, no un resultado, y tiene una desviación.**
- La p mínima es 1/(2.414+1) = 4,1e-4 (`ciega.py:157`). Con 3.269 pruebas, BH exige que la p de rango k sea
  ≤ 0,05·k/3.269. Con p = 4,1e-4 hace falta k ≥ 28, o sea 28 celdas por encima del máximo del nulo. Hay 8. Es
  imposible rechazar algo, aunque haya señal. Un resultado «0» no informa.
- Desviación del preregistro: el piso `np.maximum(p, 1/(len+1))` (`ciega.py:157`) no está escrito. Con la
  definición literal (fracción de celdas nulas con m ≥ m(c), que puede ser 0), BH rechaza 8 celdas: cráter y Las
  Sopas, todas ya candidatas, ninguna desconocida (`a10.py`). Lo correcto estadísticamente es el piso, pero debió
  anotarse en «Cambios posteriores». Además p sale de celdas espacialmente correlacionadas: el nulo tiene muchas
  menos celdas independientes de las 2.414 que cuenta.

**A4. Exclusión no documentada de las celdas con menos de 20 controles; deja ciego al método sobre el edificio alto de Puyehue.**
- `ciega.py:123` descarta toda celda con < 20 controles (177 celdas, `ciega_salida.txt:3`). El preregistro no define
  ese mínimo. Consecuencia (`a14.py`): de las 106 celdas a menos de 3 km de la cima del DEM (2.137 m, Puyehue), 73 quedan
  fuera, y de las 75 celdas sobre 1.800 m, **ninguna** se analiza. La búsqueda no ve la cumbre.
- Los sitios nulos están justo en el borde de esa zona ciega, con muy pocos controles (47, 50, 102 por celda; mediana
  del conjunto 218).

### Media

**B1. Los dos sitios dentro del nulo: no los explica ni el borde ni el cenit ni la plataforma; sí apuntan a un efecto de terreno o de superficie en el flanco del edificio de Puyehue.**
- Ubicación: los dos están en la franja sur del análisis (dN de -10,5 a -10,9 km desde el centro, a 1 km del límite) y
  a 1,1 a 2,2 km de la cima del DEM. El mapa mismo (`mapa_ciega.py:14`) marca «Volcán Puyehue (punto del catálogo)»
  en -40,59 -72,117 como punto conocido, pero el nulo no lo excluye. El sitio 3 queda a 1,4 km de ese punto; el sitio 5
  (1 celda, en bosque) a 4,7 km.
- Las 14 celdas más altas del nulo están todas en esa franja sur (`a6.py`). Franja sur del nulo (dN < -10): m medio
  +0,04 K contra -0,12 K en el resto. Por distancia a la cima: 1 a 2 km, m medio +0,52 K (7 celdas); más de 10 km,
  -0,06 K (`a8.py`).
- **Borde del recorte y controles de un solo lado: descartado.** Los controles de esas celdas se sacan sólo de la
  caja de ±12 km (`ciega.py:105`) y quedan a un lado. Recalculé con controles extendidos al círculo de 16 km, donde sí
  hay datos (recorte real ≥ 17 km, `v1_leer.py`: `SEMI_KM * 1.42`): el sitio 3 tiene los mismos 47 controles y el mismo
  m (0,74), y 6 de las 7 celdas siguen cumpliendo el criterio (`a7.py`).
- **Cenit y plataforma: descartado.** Sitio 3: cenit ≤ 40: 0,774; > 40: 0,717; NOAA-20 0,684, NOAA-21 0,797
  (`ciega_salida.txt:29`). Sitio 5 igual de parejo.
- **Sospecha, no demostrada (post hoc, sin mapa de cobertura):** en las tres celdas de mayor m del nulo, el exceso
  viene de BT4 más alta con BT5 igual o más fría (d(BT4) +0,46, +0,64, +0,38 K y d(BT5) -0,28, -0,02, -0,22 K),
  distinto de Las Sopas (+1,68 y +0,80), El Azufral (+1,67 y +0,88) y el cráter (+5,1 y +3,2), donde suben las dos
  bandas (`a9.py`). Eso se parece más a un contraste de superficie (emisividad o mezcla roca expuesta contra cubierta
  de los controles, que son del plateau) que a una fuente caliente. El sitio 5 (bosque) tiene d(BT4) +2,1 y
  d(BT5) +1,55, compatible con dosel más tibio que los controles; ya está marcado como bosque.
- Pendiente 11 a 15° y ladera hacia el SO (aspecto 224 a 245°; verifiqué que el cálculo de pendiente y aspecto es
  correcto: en la celda (67, 63) el terreno sube hacia el NE y el aspecto es 245°). El indicador `ladera_norte`
  (`ciega.py:203`) sólo marca 315 a 45° y exige más de 5°, así que no marca laderas SO que reciben sol de tarde en
  verano. No es una regla del preregistro, pero deja pasar un artefacto plausible sin marca.
- Nieve: no se puede decidir con estos datos (no hay máscara). El perfil mensual de las celdas nulas es paralelo al de
  Sopas y cráter (máximo en enero, mínimo en marzo), así que no discrimina.
- Un geólogo debería saber si el edificio de Puyehue tiene actividad térmica conocida que no está en la lista de
  «calor conocido» del nulo. No lo sé y no lo afirmo.

**B2. Los dos umbrales (A 0,497 K, B 0,264 K) no son un error de código; son ruido del percentil, y eso es un problema.**
- Es el percentil 99,5 de 2.414 celdas: se decide con unas 12 celdas vecinas entre sí. En 300 particiones aleatorias
  QA y QB promedian 0,38 y 0,37 K y la razón de desviaciones A/B va de 0,62 a 1,74; la partición par/impar da 1,27, dentro
  del rango (`a5.py`).
- Efecto concreto: Los Venados falla por 0,0016 K (mA = 0,4956 contra QA = 0,4972, `a10.py`) y sale en el 92 % de las
  particiones aleatorias. «Los Venados NO sale» no es una propiedad de Los Venados. Hay que informarlo como
  indeterminado.
- Además el nulo se usa para fijar el umbral y puede contener lo que se busca (campos desconocidos), inflándolo.

**B3. Sesgos persistentes de terreno que replican en las dos mitades por igual (pregunta 4).**
- BT4 menos BT5 sube con: emisividad distinta entre la superficie de la celda y la de sus controles; mezcla subpíxel
  de superficies a distinta temperatura (no linealidad de Planck: más efecto en I04 que en I05); calor residual diurno
  según orientación; y todo eso no está controlado, porque los controles se igualan sólo por altura (±100 m) y no por
  pendiente, orientación ni cobertura.
- Medido en el nulo: m correlaciona con rugosidad 0,25, pendiente 0,21 y altura -0,22; una regresión con altura,
  pendiente, orientación norte, asimetría de controles y rugosidad explica sólo R² = 0,115 (`a6.py`). Hay sesgo de
  terreno identificado pero la mayor parte de la varianza persistente queda sin explicar.

### Baja (marcar, no cambia la lectura)

- `ciega.py:96`: el margen de agua de 375 m es una dilatación en cruz de 1 celda (en diagonal quedan ~530 m).
- `ciega.py:89`: el cenit por pasada es la mediana de todo el recorte, no el de la celda (el sitio 3 es parejo igual).
- No hay indicador booleano de «pendiente media > 25°» (el preregistro lo pide); sólo se imprime el valor, y es la
  pendiente de una DEM promediada a 375 m, que subestima la real.
- Agua: el archivo que lee `ciega.py:45` es idéntico, byte a byte, a `frontend/agua/PuyehueCordonCaulle.geojson` de
  `origin/main` (comprobado con `cmp`). Vegetación: el preregistro nombra `frontend/experimental/vegetacion/`, que no
  existe en `origin/main`; el código lee una copia de `s221\areas\vegetacion`. No pude comprobar que sea la misma
  (sólo afecta una marca, una celda).
- `mapa_ciega.py:19` dibuja la caja de ±12 km como «recorte». El recorte real es un rectángulo alineado al barrido que
  cubre un círculo de 17 km; y el análisis usa sólo ±11 km. No cambia ningún resultado.

## Cobertura de las reglas del preregistro (revisión punto por punto)

| Regla | Estado | Ancla |
|---|---|---|
| Ventana 2025-12-15 a 2026-05-31, noche local (UTC menos 12 h) | cumple, 504 pasadas | `ciega.py:29,39` |
| d = X(c) menos mediana de X en controles válidos | cumple | `ciega.py:131` |
| Controles: altura ±100 m, 4 a 12 km, a 1,5 km de conocidos, a 4 km del cráter | cumple (más la caja ±12 km, necesaria) | `ciega.py:101-110` |
| Nube: 8 K bajo la mediana de I05; la celda vale con ≥ 50 % de controles | cumple | `ciega.py:127-130` |
| m, m_A, m_B (par e impar de la noche), f | cumple | `ciega.py:135-144` |
| ≥ 40 pasadas válidas por mitad | cumple | `ciega.py:145` |
| Mínimo de 20 controles | **no está en el preregistro** | `ciega.py:123` (A4) |
| Nulo: 3 km de lo conocido, fuera del agua con margen, 1 km del borde | cumple | `ciega.py:98,148` |
| Umbral = percentil 99,5 del nulo, por mitad | cumple | `ciega.py:149` |
| Primario: m_A > QA y m_B > QB, f ≥ 0,6, no agua | cumple | `ciega.py:150` |
| Sitios 8-conexos, ubicados en la celda de mayor m | cumple | `ciega.py:163-190` |
| Control positivo: celda del punto o una de sus 8 vecinas | cumple | `ciega.py:206-214` |
| Secundario: p empírico y BH q = 0,05 | cumple con piso de p no declarado, y no puede rechazar | `ciega.py:154-162` (A3) |
| Marcas: bosque, agua, pendiente, ladera, cenit, plataforma | cumple, con la salvedad de pendiente y ladera | `ciega.py:195-204` |
| Orientación de la grilla (filas de norte a sur), distancias, celda del punto | correcto | `a2.py`, `a11.py` |

## Qué cambiaría antes de ir a ciegas (sugerencia, no hecho)

1. Anotar en el preregistro, como cambio posterior con fecha, el mínimo de 20 controles y el piso de p. Y decir en la
   lectura que la tasa de falsos medida es ~0,3 % de las celdas, no 2,5e-5.
2. Estimar la tasa de falsos de forma empírica con el nulo (la fracción de celdas nulas que pasan el criterio completo,
   o validación por bloques espaciales), y no con el producto de percentiles.
3. Igualar los controles por pendiente, orientación y cobertura (o restar un modelo de terreno) antes de apilar.
4. Sustituir el BH sobre un nulo de 2.414 celdas por una prueba que sí pueda llegar a p chicos, o retirarla.
5. Informar Los Venados como indeterminado y Sopas y Azufral como «dentro de la cola del nulo».
