# Veredicto del verificador limpio (S222, preliminares)

Escrito antes de leer INFORME.md y NOTAS_AVANCE.md. Lo único del autor que miré fueron los scripts s01 a s06 y las
tablas de `salidas/` (para comparar números). Mis scripts y salidas están en esta carpeta
(`experiments/_s222_preliminares/verificador/`): v01 a v14, con su `.txt`/`.csv`/`.pkl` al lado.

## 1. Cómo definí lo publicado (leyendo index.html y volcanes.js de origin/main)

- Los 42 preliminares se cargan con `inner_radius_km: 5` (volcanes.js l. 73) y `includeFar = false`. Todos los records
  traen `distance_class = null`; `derivarClaseSombra` lo completa con `centroid_dist_km <= 5`.
- `mirovaEqVrp` + `isValidDetection` + `isSummitDetection` se reducen a: `primary_cluster` existe, `pc.vrp_mw > 0` y
  `pc.centroid_dist_km <= 5`. `isThermalArtifact` no actúa (la vía está exenta) y `f5CoreMagnitude` tampoco.
- Noche: pasada con `motivo_vacio` nulo y `dayflag == 0`. Noche calendario mía: `(t - 13 h).date` (el autor usa 12 h; sin efecto).

## 2. Números recalculados contra los del análisis

| Cifra | Mía | Autor | |
|---|---|---|---|
| Records (historia + sombra) | 227.120 (216.141 + 10.979) | 227.120 | igual |
| Duplicados (volcán, sensor, hora) | 0 | 0 | igual |
| Pasadas válidas nocturnas | 223.781 | 223.781 | igual |
| Publicadas | 624 (592 historia, 32 sombra) | 624 | igual |
| Detecciones con cúmulo (vrp>0) | 4.166 (624 + 3.542 lejanas) | 4.166 | igual |
| Volcanes con alguna publicada | 33 de 42 | 33 | igual |
| Noches-volcan con publicada | 594 | 594 | igual |
| Pasadas válidas, noches válidas, publicadas y noches publicadas por volcán | idénticas en los 33 con publicadas | | igual |
| Publicadas sobre agua (máximo con celda >= 50 % agua JRC, porte propio con shapely) | 57 (Carrán 21, Laguna del Maule 36) | 57 | igual |
| Noches máximas a 1 km (fuente 1): Irruputuncu / Guallatiri / Carrán / Callaqui / Ollagüe | 103 / 63 / 29 / 8 / 7 | 104 / 63 / 29 / 8 / 7 | difiere en 1 (agrupación voraz con centro media vs mediana; irrelevante) |
| Nulo (disco de 5 km, mi MC con 2.000 sim.) | Irruputuncu, Guallatiri, Carrán, Callaqui p<0,001; Maule 0,0015; Ollagüe 0,0025; Mocho 0,002; Huequi 0,01; Antuco 0,013; Yate 0,03; Hudson 0,04; Tolhuaca 0,04 | iguales a su `p_disco` salvo ruido de simulación | coincide |

Cenit (mis bins de 10 grados, solo V375 válidas nocturnas, tasa = publicadas dentro de 1 km de la fuente / pasadas):

- Irruputuncu: 19,4 % (0 a 10), 17,9 % (10 a 20), 8,7 %, 3,3 %, 1,8 %, 0,2 %, 0 % (60 o más).
- Guallatiri: 14,5 %, 10,3 %, 1,0 %, 1,4 %, 0,4 %, 0,2 %, 0 %.
- Resto de volcanes (sin Irruputuncu, Guallatiri, Carrán ni Maule): plano, 0,26 a 0,45 % en todos los bins.
- Carrán y Maule: planos, 1 a 2 %, sin dependencia del cenit.
- El autor (bins 0-20, 20-40, 40-75): Irruputuncu 20,6 / 6,4 / 0,6 %; Guallatiri 14,2 / 1,6 / 0,2 %. Coincide (él cuenta
  cualquier píxel a 1 km, publicado o no, por eso sale unas décimas más alto).

Fuente fija sostenida: Irruputuncu y Guallatiri se detectan todos los meses de los 22 meses (`v11_mensual.txt`, 1 a 9
noches por mes), con VRP mediana 0,03 a 0,04 MW, tres satélites VIIRS distintos y 1 píxel (>90 %).

## 3. Errores y debilidades en los scripts (ninguno cambia un número de lo publicado)

No hallé errores de código que muevan las cifras centrales: predicado de publicación, noche, `maximo` (píxel de mayor bt_k,
idéntico al de `agua.js`), porte de `fraccionAgua`, deduplicación y conteo de válidas reproducen exactos. Lo que sí
cambia conclusiones o puede confundir:

1. `s04_clasificar.py:76`: la significancia de volcán (`sig`) usa `p_caja < 0,01` (caja de +-2,625 km, más permisiva con
   el azar), no el disco de 5 km que es el radio publicado. Con el disco también serían fuentes repetidas Ollagüe
   (p 0,002), Mocho-Choshuenco (0,003), Huequi (0,009) y Antuco (0,02). Son decisiones de criterio; con 32 volcanes
   probados, Bonferroni (0,0016) solo deja Irruputuncu, Guallatiri, Carrán y Callaqui (Maule 0,0015 es lago). El criterio
   conservador del autor es defendible, pero entonces la etiqueta `d-aislada` de Ollagüe (fuente 0,53 MW, 7 noches, ASTER
   24 K, la mayor de los preliminares) es una duda abierta, no una "aislada".
2. `s04_clasificar.py:94-95`: la clase `a` se hereda a TODA fuente de 3 noches o más de un volcán significativo si cae a
   <= 1,5 km del rasgo. Guallatiri fuente 3 (6 detecciones, 0,22 MW, cenit 43, dT 12,6 K) entra como `a` (69 de Guallatiri)
   aunque se comporta distinto de la fuente 1 (0,03 MW, cenit 8) y a 3 noches el nulo no la distingue. Solo 6 detecciones.
3. Carrán: 20 detecciones de la fuente de 29 noches quedan `d-fija` y solo 21 `c-agua`. Pero la fuente está en una
   celda 100 % agua (maar con lago de la erupción de 1955) y 34 de las 35 miembros tienen fracción de agua >= 0,2 (la
   regla de >= 0,5 las pierde por usar solo la celda del máximo). Debería ser agua casi entera: 35 de 50, no 21 de 50.
4. `s02_metricas.py:140-155` (réplica independiente): el denominador `n_ind_disp` cuenta cualquier otra pasada válida de la
   noche, incluidas MODIS y V750, que no pueden ver una fuente de 0,03 MW. La prueba no tiene potencia para fuentes
   débiles: Villarrica (lago de lava real) da 0 de 95. Por eso `rep_ind` casi nulo no distingue nada y no debería usarse
   como argumento contra `a` ni a favor de `d-aislada`. El autor lo reconoce en parte; lo marco por si el informe lo usa.
5. `s05_aisladas.py:31-32`: `pd.cut` con bins `[0,4,6,8,12]` deja fuera horas 0, 12, 21 y 22 (727 pasadas) y rotula
   "(0,4]" a lo que son las 04:00 a 04:59; efecto nulo (ninguna clase `a` ahí).
6. `s01_extraer.py:128`: `valida` ignora `dayflag` (36 records diurnos, ninguno publicado). Sin efecto porque s02, s05 y
   s06 filtran `dayflag == 0` antes.
7. El control: la comparación contra Llaima usa 13 publicadas en 7.126 pasadas; el intervalo es ancho (ver sección 4).

## 4. Mi lectura

Pregunta del dueño: ¿qué parte de lo publicado es calor volcánico real?

Hallazgos propios:

- **Dos fuentes fijas sobre tierra, de baja potencia, dependientes del cenit**: Irruputuncu (104 detecciones, 103 noches,
  -20,7342 / -68,5588, cerca de la cumbre GVP y del cráter fumarólico) y Guallatiri (63 noches, -18,429 / -69,0924, a
  ~0,7 a 1 km de la cumbre, sobre los campos fumarólicos del SSW y W). Ambas tienen ASTER "Apparent VTF = Y" (Reath 2019,
  tabla S1), fumarolas documentadas de 83 a 265 C, firma estable de 22 meses, tres satélites, y una tasa de 15 a 20 %
  cerca del nadir que cae a 0 hacia el borde del barrido (huella más grande diluye un foco de decenas de metros). Es la
  firma de un foco pequeño real cerca del umbral, no la de un ruido de terreno: el ruido de fondo no depende del cenit.
  URL: https://en.wikipedia.org/wiki/Irruputuncu (cumbre 20°43'55"S 68°33'08"W, fumarolas 83 a 240 C, "vigorous fumarolic
  activity", ASTER) y https://en.wikipedia.org/wiki/Guallatiri (fumarolas W y SSW, 83 a 265 C). GVP no consultado.
- **Lagos**: 57 publicadas con máximo sobre agua (Carrán 21, Maule 36) más ~14 en la orilla del lago de Carrán
  (maar Carrán lleno de agua, https://en.wikipedia.org/wiki/Carr%C3%A1n-Los_Venados). Calor real del agua (de noche
  el lago guarda calor frente a roca o nieve), no volcánico y no vigila el volcán.
- **Ruido de fondo del detector**: después de quitar las dos fuentes y los lagos, las publicadas restantes tienen la misma tasa que
  Llaima (control sin actividad térmica persistente conocida): V375, resto de preliminares 3,71 por mil pasadas (330
  publicadas) contra Llaima 3,51 por mil (10 de 2.848); solo las dispersas puras 2,32 por mil (Fisher contra Llaima,
  p = 0,23). Con la tasa de Llaima (0,18 % por pasada) se esperarían 408 en los 223.781; hay 372 no-fuente-fuerte y no-agua.
  La tasa por mil es 10 veces mayor en V375 que en V750 o MODIS (tamaño de píxel), y no depende del cenit.
- **Fuentes débiles de 3 a 8 noches** (Callaqui 8, Ollagüe 7 y 14 con las vecinas, Mocho 5, Antuco 5, Huequi 4, Yate 4):
  el nulo de disco las pone por encima del azar uniforme, pero en 32 volcanes probados solo Callaqui sobrevive a
  Bonferroni. El nulo uniforme no modela terreno (borde de nieve, rocas), así que no prueban calor volcánico.
  Callaqui (0,07 km de la coordenada del volcán, VTF Y de ASTER) y Ollagüe (VTF Y de 24 K, 0,53 MW) son candidatas (a) o (d).
- **Eventos aislados de 1 MW o más** (28): un solo foco por noche, no replicado en otra pasada, la mayoría con cenit > 45
  y 1 a 6 píxeles; entre ellos Irruputuncu 2026-10-09 (12,9 MW, 345 K, cenit 64, 3,8 km de la cumbre, sin réplica en 7
  pasadas). Calor real puntual (incendio, faena, transitorio) o artefacto de borde de barrido; sin datos externos no se decide.

### Clasificación por volcán (a real volcánica, b real no volcánica, c artefacto, d indeterminado)

| Volcán | Publicadas | Clase | Evidencia |
|---|---|---|---|
| Irruputuncu | 122 | a (104 en la fuente; 12 a 15 dispersas son d/c; 1 evento de 12,9 MW es d) | fuente fija 103 noches, VTF Y, cenit |
| Guallatiri | 89 | a (63 + vecinas débiles d; 12 dispersas d/c) | fuente fija 63 noches, VTF Y, cenit |
| Carrán-Los Venados | 50 | b/c (lago de maar, 35 en la orilla) | 100 % agua en la celda de la fuente; sin cenit |
| Laguna del Maule | 39 | b/c (36 sobre agua) | lago; VTF N |
| Callaqui | 13 | d con inclinación a a (8 noches a 0,07 km de la coordenada) | pasa Bonferroni; VTF Y |
| Ollagüe | 24 | d con inclinación a a (fuente 7 noches, 0,53 MW) | p disco 0,002; VTF Y 24 K |
| San José | 25 | d (22 dispersas contra 12 esperadas, p 0,006, sin corregir) | VTF Y |
| Parinacota, San Pedro, Taapaca, Osorno, Antuco, Cerro Azul, Mentolat, Mocho-Choshuenco, Yate-Hornopirén, Lonquimay, Huequi, Tolhuaca, Hudson, Maca-Cay, Longaví, Calbuco, Michinmahuida, Descabezado, Antillanca, Sollipulli, Quetrupillán, Tinguiririca, Melimoyu, Corcovado-Yanteles, Lanín, Apagado | 1 a 25 cada uno | c/d: tasa indistinguible de Llaima | sin fuente significativa tras corregir |
| Fui, Hornopirén, Lautaro, Maipo, Monte Burney, Puntiagudo, Reclus, Socompa, Yanteles | 0 | sin publicadas (solo 15 noches de datos cada uno: no evaluables) | |

### Fracción de lo publicado probablemente real

- Volcánica real probable (a): 167 de 624 (27 %) en las fuentes fuertes de tierra de Irruputuncu y Guallatiri; con las
  fuentes vecinas y Callaqui/Ollagüe, hasta ~190 (30 %), pero ese tramo es incierto.
- Real no volcánica (agua): 57 más ~14 de orilla en Carrán, unas 71 (11 %).
- Indistinguible del ruido de fondo de Llaima: unas 370 (60 %). No se puede decir que sean falsas una a una; sí que, como
  conjunto, no exceden lo que el detector produce solo.

Respuesta: de lo publicado en los 42, algo menos de un tercio es calor volcánico verosímil (campos fumarólicos de
Irruputuncu y Guallatiri, detectados casi solo cerca del nadir y con 0,03 a 0,04 MW), una décima parte es calor de
lagos y cerca de dos tercios no se distingue del ruido de un volcán de control. La "anomalía de un día" en cualquier
preliminar sin fuente fija tiene baja probabilidad de ser volcánica (del orden de 1 en 4 o menos en el mejor de los
casos, y 0 evidencia directa).

### Qué falta para decidir el resto

1. Imágenes SWIR o térmicas de alta resolución (Landsat TIRS nocturno, ASTER, ECOSTRESS) sobre las posiciones de las
   fuentes de Callaqui, Ollagüe, Mocho y Antuco; Sentinel-2 SWIR no ve fumarolas de 100 a 250 C (la prueba diurna de
   S220 dio 0 confirmadas de 81 y no es sensible a esto).
2. Una máscara de terreno (nieve, roca oscura, ladera expuesta) para un nulo no uniforme.
3. Validar a Irruputuncu y Guallatiri con la cámara o el SO2 de SERNAGEOMIN (hay flujo reportado de 21 a 50 t/d en Irruputuncu).
4. Los 28 eventos >= 1 MW: mirar uno a uno con FIRMS (necesita MAP_KEY) o con la imagen óptica del día siguiente.
5. Más historia de los 10 volcanes nuevos (15 noches no alcanzan para nada).
6. Limitación de mi método: la noche de 13 h, el uso de la cota de 1 km para agrupar y que el control Llaima sea uno
   solo (13 eventos); un segundo control sin actividad (p. ej. otro volcán nevado) afinaría el piso de ruido.

## Anexo del autor: qué se corrigió con este veredicto (2026-12-13)

- Hallazgo `s04_clasificar.py:94-95` (la clase a se heredaba a toda fuente de 3 noches de un volcán significativo):
  corregido. En la v2 el nulo se aplica a cada fuente (sus noches deben superar el percentil 99 del nulo de caja de su
  volcán). Guallatiri baja de 69 a 63 publicadas a; el total de a queda en 167, igual que el recálculo de este veredicto.
- Carrán, orilla del lago como d-fija: corregido. Una fuente fija con fracción de agua mediana de 0,5 o más pasa entera a
  c-agua (Carrán 34 c-agua, Laguna del Maule 38; total c-agua 72).
- `s04_clasificar.py:76` (nulo de caja contra disco, Bonferroni): sin cambio de clase; anotado en el informe (4.1).
- `s02_metricas.py:140-155` (denominador de réplicas con sensores sin potencia): aceptado; la réplica no se usa para
  decidir clase y el informe lo dice (4.3).
- Detalles menores de `s05_aisladas.py` y `s01_extraer.py`: sin efecto en cifras; no se cambiaron.
- Salidas antes de la corrección: `salidas/s04_salida_v1.txt`. Informe final: `INFORME.md`.
