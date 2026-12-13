# Ficha de transparencia de la capa SWIR diurna (S216, 2026-12-09)

Detalle de los dos detectores nuevos de la capa SWIR, resumidos en `docs/FICHA_SDA_VRP_CHILE.md` (Subítem 3, «Capa
SWIR diurna»). Tarea del 2026-12-09. Esquema de los datos: `docs/SWIR_ESQUEMA.md`; bibliografía:
`docs/SWIR_BIBLIOGRAFIA.md`. Los textos de abajo son los de cada pieza, revisados por un verificador independiente.

## Validación medida (S216, un mes, 2026-11-09 a 2026-12-09)

Detalle y comandos en `experiments/_s216_swir/INFORME.md`. Piso A contra MOUNTS, que corre el mismo algoritmo: 56 de 65
escenas de Sentinel-2 con el mismo número de píxeles, 0 alertas propias donde MOUNTS no ve nada. **Divergencias
declaradas con MOUNTS**: 3 detecciones de MOUNTS de 1 a 2 píxeles que no vemos, todas de la toma del 2026-11-23, sin
explicar; Villarrica 2026-11-13 con 4 píxeles contra 3; y en los cúmulos grandes de Nevados de Chillán damos menos
píxeles (por ejemplo 22 contra 36), porque ahí manda el recorte del paso 3, cuya lectura (D-A3) decide Nicolás. Control
nulo (Isluga y Tupungatito, 39 escenas): 1 falso positivo por nube (caja 90 % nublada). Donde abajo una sección diga
«pendiente» sobre la comparación con MOUNTS, rige este resumen.

**Piso B contra lo publicado por Layana et al. 2020 (S221, 2026-12-13).** Detalle, scripts y salidas en
`experiments/_s221_piso_b/INFORME.md`. 11 escenas Landsat 8 OLI de Colección 2 con valor publicado (Láscar 2013, 2015
y 2016 en el texto y en la Fig. 10, digitalizada y fechada una barra por imagen; Villarrica 2016 en el texto), 19
valores: el piso B da calor en los 14 donde la autora da calor y cero en los 5 donde da cero. En magnitud, SWIR2 queda
siempre bajo lo publicado (mediana 0,79 en 7 casos; con todo píxel a 0,3 km del piso A como candidato, 0,96: la
diferencia es la selección humana del borde tibio) y SWIR1 entre 0,29 y 1,46 veces, sin explicación por ahora. Las
fechas del texto (372 en SWIR1 el 2013-04-28 y 193 en SWIR2 el 2013-05-14) son de OLI (no hay ETM+ esos días) y la
Fig. 10 las pone al revés (193 el 04-28; la barra de SWIR1 recortada, el 05-14). Contra MOUNTS (30 escenas
Sentinel-2): con calor de MOUNTS, piso B con calor en 7 de 7; sin calor de MOUNTS, cero en 23 de 23. En 127 escenas
Sentinel-2 del invierno de 2026 sobre tres volcanes sin calor (Isluga, Llaima, Tupungatito), 1 falso positivo de 1
píxel bajo nube fina, sin marca de Planck.

## Piso A: réplica del algoritmo SWIR de MIROVA (Massimetti et al. 2020)

### Qué decide

En cada escena diurna de Sentinel-2 MSI (20 m) o Landsat 8/9 OLI (30 m) de la caja de 10 km de un volcán Tier A,
decide qué píxeles están contaminados por una fuente caliente (lava, domo, fumarola muy caliente) y cuántos son. El
número de píxeles calientes de la escena (`n_pix_alerta`) es el equivalente de `NPixHot` de la capa OLI/MSI de
MIROVA y de `S2Pix` de MOUNTS. No calcula potencia radiativa (no da MW): el paper lo evita a propósito porque las
bandas 11 y 12 se saturan sobre lava.

Es una **réplica** del algoritmo publicado por el grupo de MIROVA (Massimetti, Coppola, Laiolo, Valade, Cigolini y
Ripepe 2020, Remote Sensing 12:820, DOI 10.3390/rs12050820). No hay código público del grupo para este algoritmo:
el port sale del texto, las ecuaciones y la Figura 3 del paper.

### Datos de entrada

- Reflectancia de techo de atmósfera, corregida por ángulo solar, de tres bandas: rho8a (S2 B8A, 865 nm; Landsat
  B5), rho11 (B11, 1610 nm; B6) y rho12 (B12, 2190 nm; B7), recortadas por el lector a la caja del volcán.
- Máscara de dato válido del lector.
- Coordenadas del cráter (`volcanoes.yaml`) sólo para medir la distancia del centroide.
- Sin datos personales.

### Cómo llega al resultado (umbrales con cita)

1. **Pruebas espectrales** (§2.3.1, p. 7). Un píxel alerta si cumple al menos una:
   - Ec. 1, alfa (píxel tibio): rho12/rho11 >= 1,4 y rho12/rho8a >= 1,2 y rho12 >= 0,15.
   - Ec. 2, beta (píxel caliente): rho11/rho8a >= 2 y rho11 >= 0,5 y rho12 >= 0,5.
   - Ec. 3, S (saturación): (rho12 >= 1,2 y rho8a <= 1) o (rho11 >= 1,5 y rho8a >= 1).
   - Ec. 4, gamma (interior muy reflectante de un cuerpo caliente): rho12 >= 1 y rho11 >= 1 y rho8a >= 0,5, y rodeado
     por píxeles alfa o beta.
2. **Índice térmico y cúmulos** (§2.3.2, p. 7): TI = rho8a + rho11 + rho12 (Ec. 5), proxy empírico de la
   temperatura integrada del píxel; los alertados vecinos forman cúmulos.
3. **Corte del halo** (§2.3.3, p. 8; Figura 3, p. 6): los cúmulos de 9 píxeles o menos se quedan enteros (anomalías
   chicas: grietas desgasificando, inicio de una fase). En los mayores se calcula la media del TI (TImean), su
   percentil 30 (TI30%) y TIflex, el TI donde la distribución observada queda más por encima de la recta normal
   que el paper dibuja (la de los cuartiles 25 y 75). Si
   TIflex < TImean, el umbral es TIflex (Ec. 6); si TIflex > TImean, el percentil 30 (Ec. 7). Quedan los píxeles
   con TI sobre el umbral. Así se recorta el borroneo, el halo de nubes y las cruces de difracción.

### Decisiones propias (el paper no las fija; revisión de Nicolás pendiente)

| ID | Decisión | Alternativa |
|---|---|---|
| D-A1 | Gamma «rodeado» = los 8 vecinos son alfa o beta; vecino fuera de la caja o sin dato no cuenta | `gamma_rodeo="alguno"` (adyacente), apagada; grupo encerrado, no implementada |
| D-A2 | Cúmulos con 8 vecinos (bwconncomp de MATLAB; Figura 4d) | `conectividad=4`, apagada |
| D-A3 | TIflex: recta de normplot por los cuartiles 25 y 75, diferencia con signo (observada menos teórica). Evidencia: digitalización de las Figuras 5a y 6a; sólo esta lectura da el TIflex de la 6a (1,93 contra 2,0 del paper, Ec. 7) y sus 41 de 59 calientes | `medida_flex="absoluta"` y `normal_flex="media_sd"`, apagadas (darían 0,287 y 0,765 en la 6a, Ec. 6). La Figura 5a no se reproduce en el conteo (161 contra 177); con el quiebre llevado al múltiplo de 0,5 («in Bins») da 177 y la 6a sigue en 41: hipótesis de dos casos, `paso_flex=0.5` apagado |
| D-A4 | TI30% con prctile de MATLAB | numpy lineal (igual en los casos probados) |
| D-A5 | Corte estricto (TI > umbral, Figura 3); TIflex == TImean usa la Ec. 7 | |
| D-A6 | Cúmulo > 9 píxeles sin dispersión (máximo == mínimo) se queda entero | |
| D-A7 | Banda no finita o fuera de dato válido: nunca alerta | |
| D-A8 | Razones calculadas tal cual (aritmética IEEE) | |
| D-A9 | Landsat: mismos umbrales en rho5, rho6, rho7, sin remuestrear | Remuestrear a 20 m |
| D-A10 | Definición de las salidas (cúmulos con algún píxel caliente, área = n x pixel², centroide sin pesos, círculo máximo) | |
| D-A11 | Las máscaras de saturación del lector no entran al detector | |
| D-A12 | Sin dato (None) sólo si ningún píxel de la caja tiene dato; con cobertura parcial, 0 es cero sobre los píxeles con dato | La cobertura se publica en `calidad.pix_validos` y `pix_total`; sin umbral inventado |

### Límites conocidos

- Umbrales calibrados por los autores en Sentinel-2; en Landsat se aplican igual sin medición propia.
- Nubes muy reflectantes, salares, nieve y suelos secos pueden alertar. El abstract del paper da «about 1% and 94%
  in averaged omission and commission rates», que leído al pie de la letra (94 % de comisión) no calza con «high
  accuracy»: revisar la sección de resultados del PDF antes de citar esas tasas en la ficha publicada. Los
  negativos limpios propios están pendientes (validación, DISENO.md §7).
- Para rho8a >= 0, el umbral rho8a >= 0,5 de la Ec. 4 no cambia ninguna alerta (todo píxel con rho12 >= 1,
  rho11 >= 1 y 0 < rho8a < 0,5 ya es beta); sólo cambia la etiqueta.
- Una escena con poca cobertura puede dar 0 alertas sobre los pocos píxeles con dato: el cero se lee junto a la
  cobertura publicada.
- Con el corte estricto, un cúmulo grande con muchos píxeles saturados de TI idéntico puede perder el núcleo si
  más del 70 % comparte el mismo valor y rige la Ec. 7; no visto aún en datos reales.
- Un cero con píxeles saturados en NIR, SWIR1 o SWIR2 (`calidad.pix_saturados` mayor que 0) se rotula «cero que no
  descarta calor»: sobre lava muy caliente OLI se sobresatura y entrega un número bajo que el piso A no alerta
  (R15FAC-115, La Palma 2021-10-28). Ese rótulo no ve tres casos, que quedan como cero limpio:
  - la banda 10 de Landsat no trae bit de saturación (USGS), así que su saturación no se cuenta;
  - en Sentinel-2 con baseline anterior a 04.00 sólo se ve la saturación marcada con el valor especial del
    producto, porque no viene la capa L1A en JP2;
  - un píxel saturado que además es relleno u ocluido por el relieve queda fuera del dato válido y no se cuenta como
    saturado (sí rebaja la cobertura).
- D-SWIR-1, cerrada para las escenas nuevas (S220, aprobado por Nicolás el 2026-12-11): la caja de Cordón Caulle se
  centra en el vent de volcanoes.yaml (cráter de 2011) con `centro: vent` en `swir/volcanes_swir.yaml` y cubre el
  cráter, El Azufral y Las Sopas (`tests/test_swir_caja_pcc_s220.py`). Las escenas registradas antes siguen con la
  caja centrada en el punto del catálogo, que dejaba fuera el cráter de 2011; la página rotula cada una por su centro.
- Sólo de día y con cielo despejado sobre el cráter.

### Cómo se verifica

- `tests/test_swir_piso_a_s216.py` (67 pruebas, sin red): un píxel a cada lado de cada umbral, gamma con y sin
  vecinos, cúmulo de 9 entero y de 10 recortado, Ec. 6 y Ec. 7, las Figuras 5a y 6a digitalizadas, lecturas
  alternativas de TIflex distinguidas, NaN y fuera de válido, escena vacía da 0 y sin dato da None.
- 57 mutaciones dirigidas, todas mueren (salida guardada fuera del repo por la sesión S216).
- Verificador con contexto limpio: ecuaciones y operadores iguales al paper; seis hallazgos corregidos.
- Contra MOUNTS (`S2Pix` del CSV publicado de MOUNTS-Chile) y contra MIROVA (`NPixHot`): pendiente (pieza de
  validación). Humo inicial: Láscar S2 del 2026-12-08, 0 alertas, MOUNTS `detection=false` ese día.

## Piso B: experimental, no es MIROVA (Layana et al. 2020 adaptado)

### Qué mide

En las imágenes de día de Sentinel-2 (MSI, 20 m) y Landsat 8 y 9 (OLI y TIRS, 30 m) recortadas sobre cada volcán,
el piso B estima la **radiancia térmica** que sale de los píxeles calientes en el infrarrojo de onda corta (SWIR1 a
1,6 µm y SWIR2 a 2,2 µm) y, sólo en Landsat, en el infrarrojo térmico (banda 10 de TIRS), con su temperatura
de brillo y su flujo radiativo. Es el método de VOLCANOMS (Layana et al. 2020) aplicado sin persona.

**Es experimental y no es MIROVA.** No entra a ninguna alerta, no cambia el VRP publicado y en la página va
rotulado «Experimental, no es MIROVA (método de Layana et al. 2020 adaptado)».

### Por qué existe

Tarea del 2026-12-09: tener en la misma plataforma el trabajo de Susana Layana (UCN, Ckelar Volcanes)
al lado de la réplica de MIROVA. Regla del proyecto: primero igualar a MIROVA (piso A, Massimetti et al. 2020) y lo
demás va aparte y rotulado.

### Entradas

- Radiancia espectral en el techo de la atmósfera de NIR, SWIR1, SWIR2 (y banda 10 en Landsat), de la escena
  recortada (caja de 10 km centrada en el volcán).
- Máscaras de dato válido, saturación por banda y nube (Landsat: QA_PIXEL; Sentinel-2 L1C: la del producto si
  existe).
- La máscara de **candidatos** que marcó el piso A en la misma escena.
- K1 y K2 de la banda 10 del archivo MTL de cada escena Landsat.
- Sin datos personales.

### Cómo llega al resultado (ecuaciones con cita)

Layana S. et al. 2020, Remote Sensing 12:1589, DOI 10.3390/rs12101589.

1. **Método píxel a píxel** (Ec. 8 y 9, p. 5; Oppenheimer et al.): el NIR casi no recibe la emisión de un foco de
   cientos de grados, pero sí el mismo reflejo del sol que el SWIR. El SWIR que se esperaría por puro reflejo es
   NIR × (SWIR/NIR del fondo, por mediana); lo que sobra es calor (Ec. 7, p. 5).
2. **Umbral estadístico** (Ec. 10, p. 5; Wooster y Rothery): un candidato es térmico si su exceso es mayor o igual a
   la media más 3 desvíos del exceso en los píxeles de fondo.
3. **Marca de Planck** (regla automática propia, no lo que hacía la autora): todo cuerpo bajo unos 1550 K emite
   más por micrón a 2,19 µm que a 1,61 µm (a 800 K, 4,1 veces), mientras que el reflejo del sol mal predicho es
   mayor a 1,6 µm. Un píxel térmico cuyo exceso en SWIR1 supera al de SWIR2, sin saturación, se mide igual pero
   queda marcado como dudoso. Descartarlo está disponible pero apagado, porque perdía calor real.
4. **Radiancia publicada por banda**: suma del exceso de los píxeles térmicos, como el «Thermal Radiance» del
   informe VIPS (suplementario S1).
5. **TIR** (§2.5, p. 8 y 9; Blackett): radiancia de la banda 10 de Colección 2, sin restar el 0,29 del paper (ver
   divergencias); corrección atmosférica y de emisividad (Ec. 32); umbral media más 2 desvíos (Ec. 33); temperatura de brillo
   T = K2 / ln(K1/L + 1) (Ec. 35) con K1 y K2 del MTL; flujo radiativo Q = σ ε T⁴ A por píxel (Ec. 36), sumado. Temperatura y flujo
   salen de la radiancia ya corregida por la Ec. 32.
6. Parámetros atmosféricos: emisividad 0,82, transmisividad 0,97 y radiancia ascendente 0,19, que son los valores
   por defecto del software VIPS en el informe de ejemplo del suplementario S1 (Láscar, 1989).

### Divergencias propias (declaradas)

- **No hay ojo humano: la selección es la máscara del piso A.** En VOLCANOMS una persona elige los píxeles anómalos y,
  en «VERIFY ANOMALY», desmarca los falsos positivos por reflejo solar, azufre o roca alterada (p. 12). Aquí los
  candidatos son los que marcó el piso A, sin los que están bajo nube (el sensor ve el techo de la nube) o sin dato,
  y nadie desmarca: la marca de Planck sólo señala píxeles dudosos y no equivale al juicio de la autora. Sin
  candidatos, el piso B da 0 píxeles: nunca busca calor por su cuenta en la caja.
- **Mediana en vez de promedio** para el cociente SWIR/NIR del fondo. El paper dice «average» sin precisar si es
  media de cocientes o cociente de medias; con la media, un solo píxel de sombra con NIR casi nulo movía la
  radiancia de un foco en 20 %. Con la mediana el mismo píxel la mueve de 20,1867 a 20,1854.
- **Marca de Planck**: no está en el paper; es una regla automática propia que marca, no descarta.
- **Radiancia en vez de DN.** Las Ec. 8 a 10 están escritas en DN de Landsat; aquí se aplican sobre radiancia, que
  es la magnitud que el paper reporta y la única disponible en Sentinel-2. El cociente de la Ec. 8 no es igual en
  DN que en radiancia (en OLI la banda 6 tiene un offset de calibración de unos -7,5 W m⁻² sr⁻¹ µm⁻¹). En el TIR no
  cambia nada: el umbral media más k desvíos no depende de transformaciones lineales.
- **Fondo no térmico**: la caja menos los candidatos, los inválidos, los saturados en cualquiera de las tres bandas y
  la nube. El paper no lo define (lo decide la persona).
- **Sin dato no es cero**: si no queda fondo con qué comparar, o si el piso A marcó pero ningún candidato se pudo
  medir (nube, dato inválido), los valores salen nulos con su aviso.
- **Unidad de la radiancia ascendente**: S1 la da sin unidad; se usa como W m⁻² sr⁻¹ µm⁻¹ porque la Ec. 32 la
  resta de una radiancia.
- **Exceso positivo**: además del umbral, el exceso tiene que ser mayor que cero.
- **Ec. 36 con T⁴**: el paper la imprime con T²; es una errata (Stefan-Boltzmann). El informe del suplementario S1
  (12 MW con 334 a 357 K y 300 W m⁻² sr⁻¹ µm⁻¹ en el TIR) sólo cuadra con T⁴ y píxel de 30 m.
- **Parámetros atmosféricos fijos** (los de VIPS por defecto) para todos los volcanes y fechas; el paper recomienda
  emisividad de ASTER por volcán y transmisividad de la calculadora de NASA por fecha.
- **Sin el 0,29 de la banda 10** (desde S221). El paper (§2.5, p. 8) lo resta citando a Blackett 2014 (p. 7, Ec. 3),
  que usó productos anteriores a la corrección de USGS: es el sesgo medio de luz parásita que USGS quitó en el
  procesamiento desde febrero de 2014 (Gerace y Montanaro 2017, RSE 191:246, p. 247; avisos de calibración de Landsat
  8) y que en la Colección 1 reemplazó por la corrección completa de luz parásita (aviso del 2019-12-15). La Colección
  2 la trae (DFCB LSDS-1822 v7.0, p. 34 del PDF; el MTL de la escena de Láscar del 2013-04-28 dice
  `DATA_SOURCE_TIRS_STRAY_LIGHT_CORRECTION = "TIRS"`). Restarlo era doble corrección: bajaba 0,36 W m⁻² sr⁻¹ µm⁻¹ la
  radiancia corregida de cada píxel de Landsat 8. Los registros con `version` 1 del bloque lo tienen restado (sólo el
  TIR de Landsat 8; la detección no cambia); los de `version` 2, no. Prueba: `tests/test_swir_piso_b_banda10_c2_s221.py`.
- **Sentinel-2**: B8A, B11 y B12 a 20 m en vez de B5, B6 y B7 a 30 m; sin térmico. La suma de radiancias depende del
  tamaño de píxel, así que Sentinel-2 y Landsat no se comparan directo.
- **No se implementa** la corrección de ruido de TM/ETM+ (no aplica a OLI ni a MSI), la integración de la Ec. 22 ni
  el método de tres bandas y tres componentes (TBTCM), que pide flujo de gas, temperatura del magma y otros
  parámetros que no existen por escena.

### Por qué es experimental

El método no es el de MIROVA (no pasa las preguntas 1 y 2 de `docs/MISSION.md`) y su paso manual se sustituyó por reglas
automáticas propias, no equivalentes. Contra los casos publicados por la autora detecta lo mismo y da magnitudes del
mismo orden, con un sesgo medido por banda (ver «Validación medida», arriba), pero 11 escenas no bastan para usarlo en
una decisión: falta su serie escena por escena y su criterio de desmarcado. Se valida contra OVDAS, contra el SWIR y
contra lo publicado por la autora (regla A115), no contra MIROVA.

### Límites y falsos positivos conocidos

Medición sintética (50 escenas por caso, dos niveles de ruido; ninguna escena real). Un manchón de 100 píxeles sin
calor marcado entero por el piso A:

- **Roca alterada, roca desnuda sobre fondo nevado y nube sin máscara sobre nieve**: pasan el umbral (de 7,64 a 100
  de 100) pero todos quedan marcados como dudosos; con el descarte encendido darían 0.
- **Laderas muy iluminadas** (1,5 y 2 veces la luz, con fracción difusa por banda supuesta): quedan de 0,8 a 3,9 de
  100 píxeles sin marca. Límite conocido, sin arreglo limpio; la magnitud real depende de la luz difusa por banda,
  sin comprobar.
- **Focos reales** (3 y 10 W en SWIR2, 700 a 1500 K): con la marca se conservan todos los que pasan el umbral. Con
  el descarte se perdían todos los focos sobre roca con fondo nevado y hasta 22 de 50 sobre roca por ruido. Por
  eso la regla marca y no descarta: en este proyecto un falso negativo pesa más que un falso positivo marcado.
- **Volcanes nevados (Villarrica, Llaima, Chillán)**: la marca no separa el calor del reflejo de roca desnuda sobre
  nieve; ahí el piso B mide, pero todo lo que mide queda como dudoso.
- **Material con más exceso en SWIR2 que en SWIR1 sin calor**: no se marca.
- **Píxel saturado**: su radiancia es una cota inferior (aviso «saturado»). En OLI el píxel saturado puede venir en
  cero en el producto (Layana 2020 §2.6), lo que baja la radiancia.
- **TIR**: se mide sólo en los candidatos SWIR, así que subestima el área tibia alrededor del foco (la banda 10 es de
  100 m nativos, remuestreada a 30 m).
- Una escena cada varios días, sólo de día y sin nubes sobre el cráter.

Medido en escenas reales (S221, `experiments/_s221_piso_b/INFORME.md`):

- **Selección**: con la máscara del piso A el piso B mide el núcleo de la anomalía. En SWIR2 da menos que la autora
  (mediana 0,79 de lo publicado) porque ella marca también el borde tibio.
- **SWIR1 sin explicar**: entre 0,29 y 1,46 veces lo publicado; ninguna de las divergencias declaradas lo explica.
- **Centro de lava saturado y reseteado**: en Villarrica 2016-10-06 (lago de lava) el centro satura y el producto
  entrega en SWIR2 valores de −2,0 y 3,5 W m⁻² sr⁻¹ µm⁻¹ con bandera de saturación (techo 31,1). El piso A no lo marca
  y el piso B no lo mide: da 0,45 y 0,48 de lo publicado (1061 y 634). El paper (§2.6, p. 9) pide asignarle el valor
  saturado; no se hace (decisión pendiente: la bandera de USGS también cae en vecinos con valores intermedios, y
  llevarlos al techo sobrestima, por ejemplo 1,99 veces en Villarrica 2016-06-16).
- **La marca de Planck marca calor real**: en un mes de registro marcó 4 de 6 píxeles térmicos en Villarrica Landsat,
  2 de 15 en Villarrica Sentinel-2, 5 de 22 en Chillán Landsat y 1 de 71 en Chillán Sentinel-2 (lava y domo). No
  separa calor de reflejo en volcanes nevados con lava.
- **Falsos positivos**: el piso B sólo mide donde marcó el piso A, así que sus falsos positivos son a lo más los del
  piso A (el umbral del piso B descarta algunos). En el mes de registro, 0 en los 9 volcanes sin calor. En el invierno
  de 2026 en Sentinel-2 (Isluga, Llaima y Tupungatito, 127 escenas con nieve): 1 escena con 1 píxel (Isluga
  2026-07-04, nube fina que la máscara de Sentinel-2 no recoge), **sin marca de Planck**: la marca no lo atrapa porque
  su exceso es mayor en SWIR2.
- **ETM+ (Landsat 7)**: no se lee; la serie de la autora mezcla ETM+ y OLI.
