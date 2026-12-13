# VEREDICTO del verificador: Callaqui S223

> Al subirlo al repo sólo se cambiaron las rutas absolutas del disco local por rutas relativas a esta carpeta.

Fecha: 2026-12-13. Verificador con contexto limpio. No modifiqué ningún archivo del autor. Mis scripts están en
`verificador/` (v01 a v12, más los PNG de las páginas renderizadas).
Todo número de este documento salió de una herramienta mía en esta sesión. Lo que no pude verificar va marcado
SOSPECHA o SIN DATO.

## Veredicto en una frase

La conclusión "CONFIRMADO en posición" no se sostiene. El estadístico que la respalda (p < 0,0001) cuenta como
independientes siete detecciones que son el mismo píxel visto en distintas noches; con el píxel como unidad el p
queda entre 0,02 y 0,07, sobre el umbral preregistrado de 0,01. Además, aun tomando el p tal cual, la propia regla de
PREREGISTRO.md manda SOSPECHA, porque el confundidor cumbre / centro de caja no está descartado. Mi veredicto:
**SOSPECHA** (fuente fija en la cumbre, plausiblemente fumarólica; localización en la fumarola no distinguible de
la cumbre ni del centro de la caja de detección).

## Hallazgos, ordenados por gravedad

### H1 · El p < 0,0001 es pseudorreplicación · `s02_posiciones_nulo.py` líneas 168 a 183 · GRAVEDAD 5 · CONFIRMADO

QUÉ PASA. El nulo N1 recoloca cada una de las 13 pasadas como si fuera un sorteo independiente. Pero 7 de las 8
pasadas a 1 km o menos de F son el mismo píxel (celdas fila 66, col 67 y fila 66, col 66 de la grilla de 375 m),
visto en noches distintas: 3 veces la celda a 0,100 km y 4 veces la celda a 0,421 km. Que una fuente fija se repita
en el mismo píxel es evidencia de persistencia (eso ya lo midió S222, `nulo.csv`: Callaqui max_rec_obs 8 contra
p99 6), no de que esté en F. La pregunta de S223 es "¿la fuente fija está en F?", y para ella el dato son los
sitios distintos, no las pasadas.

CÓMO SE VE. El geólogo lee "p < 0,0001" y concluye que la coincidencia con la fumarola es casi imposible por azar.
Con la unidad correcta hay 8 sitios distintos (cinco de V375, uno de MODIS, dos de V750) y 3 están a 1 km o menos
de F. Eso pasa por azar con probabilidad de varios por ciento.

CÓMO REPRODUCIRLO. `verificador\v09_nulo.py` (semilla 1, 10.000 simulaciones). Resultados:

| Nulo (caja V375 centrada en -37,93, la vigente) | p_K | p_D |
|---|---|---|
| por pasada, continuo (el del autor) | 0,0001 | 0,0001 |
| por pasada, cuantizado a centros de celda | 0,0002 | 0,0001 |
| por sitio distinto, cuantizado (K = 3 de 8) | 0,058 | 0,545 |
| por sitio distinto, continuo | 0,073 | 0,550 |
| solo sitios V375 (3 de 5 a 1 km o menos; 22 de 169 celdas a 1 km o menos de F, q = 0,13), binomial | 0,018 | |

Con la caja que usó el autor (centrada en -37,92) salen 0,053 y 0,067 por sitio. En ninguna variante por sitio
se llega a 0,01. La mediana de distancia por sitio (2,02 km) no es distinta del azar (p_D 0,43 a 0,55). Si las dos
celdas vecinas fueran una sola fuente partida entre píxeles, quedan 2 sitios y el p sube más. El conteo de 13
pasadas, 13 noches, 8 a 1 km o menos de F, mediana 0,421 km, lo reproduje exacto desde los JSON crudos (v01,
sin duplicados entre los dos JSON: 7.130 records, 0 repetidos).

La regla preregistrada habla de "p_K < 0,01 en N1" y N1 se definió por pasada, así que el autor aplicó su regla al
pie de la letra. El defecto está en el diseño preregistrado, y la gravedad es por lo que el geólogo infiere del p.

### H2 · El veredicto CONFIRMADO contradice la regla preregistrada · INFORME.md línea 7 contra PREREGISTRO.md "Regla de conclusión" · GRAVEDAD 4 · CONFIRMADO

QUÉ PASA. PREREGISTRO.md exige para CONFIRMADO, entre otras cosas, que "el confundidor cumbre o centro de caja
tiene que quedar descartado por algo que no sea la posición", y para SOSPECHA acepta "el confundidor no se puede
descartar o F descansa sólo en un mapa esquemático de 1986". El INFORME, sección "Lo que impide pasar...", dice
que no se descarta (puntos 1 a 4) y que falta el control específico de cumbre ("Lo que falta"). Esas dos
condiciones (confundidor sin descartar, F en un solo mapa de 1986) caen en SOSPECHA según la regla escrita antes
de mirar. El título "CONFIRMADO en posición" es una categoría que el preregistro no tiene.

CÓMO SE VE. Un turno que lea solo el encabezado queda con "CONFIRMADO", la palabra que en este proyecto significa
la mayor certeza.

CÓMO REPRODUCIRLO. Leer PREREGISTRO.md (sección final) y INFORME.md (sección "Conclusión" y "Lo que falta").

### H3 · La guía operativa para el turno afirma más de lo que el estudio muestra · INFORME.md sección "Para el turno" · GRAVEDAD 4 · CONFIRMADO

QUÉ PASA. "Es el sistema fumarólico de siempre" y "sin valor de alerta por sí sola" se escriben como hecho, pero
el mismo INFORME dice que el origen fumarólico "no está demostrado" y que no se separa de un efecto de cumbre o de
caja. Los criterios de salida ("varios píxeles, más de 1 MW, réplica en otra pasada de la misma noche, calor fuera
de la cumbre") no salen de ningún cálculo del estudio. Dato en contra: el evento de enero de 2022 que SERNAGEOMIN
describe (GVP Weekly Report, copia local `fuentes\dl5\gvp.html`: "a small area of incandescence on the SW part of
Callaqui's summit crater ... likely the result of increased temperatures at fumarolic vents") fue precisamente un
aumento de temperatura en los conductos fumarólicos de la cumbre. Un aumento así podría empezar como un píxel débil
en la cumbre, y la guía le dice al turno que lo ignore.

CÓMO SE VE. El geólogo descarta una anomalía débil de cumbre que podría ser el inicio de un aumento fumarólico.

CÓMO REPRODUCIRLO. Leer la sección; comparar con GVP en `gvp.html` (Weekly Report 26 ene a 1 feb 2022).

### H4 · La caja V375 simulada está centrada 1,1 km al norte de la caja real, y el INFORME atribuye mal el punto del catálogo · `s02_posiciones_nulo.py` línea 31 (`YAML_PT = (-37.92, -71.45)`), PREREGISTRO.md tabla (fila Y), INFORME.md "El fenómeno" · GRAVEDAD 3 · CONFIRMADO

QUÉ PASA. El `volcanoes.yaml` que el propio autor copió (`datos\volcanoes.yaml` línea 274, igual al de
`datos\repo\` y al de origin/main c889efcb que leí con `git show`) trae `lat: -37.93`, con el comentario "S190
(antes -37.92, GVP de abril)". El cambio entró el 2026-09-02 (commit d3b55ac4c). Los records de V375 se procesaron
el 2026-11-17 (campo `processed_utc`), con -37,93. Prueba interna: el `centroid_dist_km` de los records es 0,177 para
el píxel a 0,100 km de F, que es la distancia a (-37,93; -71,45). El autor usó -37,92 para la caja de 13 x 13
celdas del nulo, de modo que:
(a) la caja simulada tiene su centro 1,22 km de F; la real, 0,10 km (v02). El preregistro dice "F está casi en el
centro de la caja", cierto para la caja real y falso para la simulada.
(b) El INFORME dice que F "queda a 1,1 km al sur del punto del catálogo". El punto del catálogo del proyecto es
-37,93, y F queda a 0,17 km de él. Los -37,92 son los de GVP.
Efecto sobre el p: ninguno apreciable (con la caja correcta el p por pasada sigue en 0,0001 a 0,0002 y 22 celdas
quedan a 1 km o menos de F en ambos casos). Efecto sobre la lectura: el geólogo cree que F está lejos del centro
de monitoreo cuando está encima.

Esto agrava el confundidor "centro de caja" (que el INFORME sí menciona). Las celdas con detección, fila 66 col 67 y
fila 66 col 66 (v12), son la celda central de la caja sensible de 13 x 13 y su vecina oeste. Siete de las ocho
detecciones están en el centro mismo de la caja.

CÓMO REPRODUCIRLO. `verificador\v02_caja_nulo.py` y `verificador\v12_dentro.py`; `git show c889efcb:volcanoes.yaml`.

### H5 · La estacionalidad usa un denominador que no mide cielo despejado, y el p depende de contar días de un mismo episodio · `s03_estacion.py` líneas 28 a 38, INFORME.md "Lo que impide", punto 2 · GRAVEDAD 3 · CONFIRMADO

QUÉ PASA. El script define "noche válida" como un record V375 nocturno con `motivo_vacio` None. Recalculé: hay 667
noches nocturnas con record y las 667 son "válidas" (una por cada fecha del 2025-02-14 al 2026-12-12; v11). O sea,
el denominador es "existe una pasada", no "la escena estaba despejada". El argumento del docstring ("si es porque en
verano hay más noches despejadas, la tasa por noche válida no cambia") no se sostiene: un cielo cubierto sí es
una noche "válida" aquí. Segundo, las 8 detecciones no son independientes: 5 caen en 12 noches de enero de 2026.
Si se cuenta un episodio por agrupación (2025-04, 2025-12, enero de 2026, 2026-08 = 4 episodios), Fisher da
p = 0,29 (odds 2,7), no 0,006. La ventana dic a mar se eligió viendo los datos (el autor lo marca exploratorio).
El INFORME sí dice que no se distingue estación de episodio, pero deja el p = 0,006 como cifra destacada.

El Fisher de 8 detecciones lo reproduje exacto (p = 0,0059, odds 8,43; 179 noches dic a mar, 488 el resto).

CÓMO SE VE. El geólogo lee una "estacionalidad significativa" que es un solo episodio de 12 días.

### H6 · La incertidumbre de F de 0,36 km se queda corta · `s01_fumarola_mapa.py` línea 165, FUENTES.md punto 1 · GRAVEDAD 3 · CONFIRMADO (la medida) y SOSPECHA (la magnitud total)

QUÉ PASA. Las cuatro variantes (grilla o etiquetas, PSAD56 o WGS84) tienen una dispersión de 0,36 km respecto de su
media (eso es radio; la distancia máxima entre dos variantes es 0,68 km, calculada por mí). No es un intervalo de
confianza, sólo un rango de hipótesis. Además:
(a) El símbolo es un pictograma grande: medí su huella con apertura morfológica en la página a 300 dpi,
0,66 km de largo por 0,36 km de ancho a la escala de la grilla de 5 km (v06 más el cálculo en línea). El centroide
tiene entonces una incertidumbre de lectura de unos 0,2 a 0,3 km sólo por el tamaño del dibujo.
(b) Error cartográfico del mapa esquemático de 1986: desconocido y excluido (el autor lo dice en FUENTES.md pero el
INFORME presenta 0,36 km sin esa salvedad).
(c) Mi calibración independiente (mis propios centros de etiquetas, mi propio centroide) cae a 0,10 km de la del
autor en la variante G_WGS84, o sea hay variación de método de ese orden.
(d) Las variantes U y G no son independientes: la grilla interna se identifica con valores redondos usando las
etiquetas (el mismo script, líneas 105 a 118).
Mi estimación (SOSPECHA, es juicio mío, no medición): la incertidumbre honesta de F es del orden de 0,5 a 0,8 km.
Con ese margen F, la cumbre del DEM (0,29 km) y el centro de la caja (0,10 km) son indistinguibles, que es lo que
el INFORME ya concede, pero la cifra de 0,36 km se usa después en la regla (0,74 km = 0,36 + media celda).

CÓMO REPRODUCIRLO. `verificador\v05_independiente.py`, `v06_posicion.py`.

### H7 · El mapa muestra un solo símbolo, pero el texto describe dos áreas: no se sabe a cuál corresponde · Moreno y Lahsen 1986 p. 1 y p. 7 · GRAVEDAD 3 · CONFIRMADO

QUÉ PASA. Resumen p. 1, RENDER: "presenta dos áreas con fumarolas de gran actividad en el flanco oriental y en el
borde sur de la cima". Conclusiones p. 7, RENDER: "en la cima del volcán y en el flanco oriental, hay fumarolas
activas"; Cuadro I: "emanaciones sulfurosas en dos lugares" y "la fumarola principal". La Fig. 2 tiene un solo
símbolo en la cumbre. El autor lo identifica con el "borde sur de la cima" (FUENTES.md punto 1, INFORME "Coincide con
el borde sur de la cima del texto"), pero ni el mapa ni el texto dicen cuál de las dos áreas representa el
símbolo, y la posición del símbolo (0,29 km al sur del máximo del DEM) no basta para decidirlo con la incertidumbre
de H6. La segunda área (flanco oriental) no tiene símbolo y no se probó.

### H8 · La "independencia" de GVP respecto de Moreno es parcial · FUENTES.md puntos 2, INFORME "Lo que impide" punto 4 · GRAVEDAD 3 · CONFIRMADO

QUÉ PASA. El INFORME dice que el sector lo confirman "dos fuentes independientes y modernas (GVP 1997,
SERNAGEOMIN 2022)". En `gvp.html`: la descripción general ("Intense solfataric activity occurs at the southern
portion of the summit; in 1966 and 1978, red glow was observed ... (Moreno 1985, pers. comm.)") cita a Moreno,
coautor del mapa. El reporte BGVN 22:03 de 1997 lista como contacto a Hugo Moreno Roa y a Naranjo. Es observación
de 1997 (sobrevuelo), distinta del mapa, pero del mismo observador. La única fuente realmente independiente es la
declaración de SERNAGEOMIN de 2022, y esa dice "parte SW del cráter de la cumbre", no el borde sur. Además GVP
describe otra zona fumarólica fuera de la cumbre (BGVN 15:03 de 1990: fumarolas del flanco SE, 200 m bajo la
cumbre), que el INFORME menciona poco.

### H9 · La regla de PREREGISTRO.md no fue ciega: el autor ya conocía el resultado de S222 · PREREGISTRO.md párrafo inicial · GRAVEDAD 2 · CONFIRMADO

QUÉ PASA. El preregistro admite que conocía el centro de la fuente fija de S222 (-37,92886; -71,45078). F se extrajo
"sin usar esa cifra", pero el autor eligió cuatro variantes y qué símbolo era la fumarola sabiendo dónde estaban las
detecciones. Está declarado, así que es una limitación, no una falta. El resultado de F (0,10 a 0,42 km del centro de
la fuente) es poco informativo como prueba de hipótesis independiente.

### H10 · Las posiciones V375 son centros de celdas de una grilla interpolada, no píxeles físicos · `pasadas_callaqui.csv`, records JSON (campos `fila`, `col`) · GRAVEDAD 2 · CONFIRMADO

QUÉ PASA. Las posiciones 0,100 y 0,421 km salen de centros de celda de 375 m de la grilla UTM remuestreada (v02:
columnas 67,000 y 66,001 fraccionarias, es decir, centro exacto). La diferencia entre "0,10" y "0,42 km de F" es
cuantización (la celda mide 0,375 km), no una medida más fina. El INFORME da "la posición mediana queda a 0,10 km de
F" como si fuera una medida: es la mediana de latitud y la mediana de longitud por separado sobre las 13 pasadas
(mezcla sensores) y cae justo en la celda central. Hay que citar la distancia como "a una celda de F" y no con dos
decimales.

### H11 · Datos de Inostroza et al. 2026 tomados de una página secundaria · FUENTES.md punto 3, INFORME "El fenómeno" · GRAVEDAD 2 · SOSPECHA

QUÉ PASA. Confirmé con Crossref (consulta pública al DOI en esta sesión) título, autores (Inostroza,
Aguilera, Tassi, Lamberti, Aguilera, Presa, Agusto, Barry...), revista, volumen 478, artículo 108701, fecha octubre de
2026. No verifiqué "86,3 a 215 °C", "2017, 2019, 2023 y 2024" ni "señal magmática creciente": vienen de un sitio de
grupo (ckelar.org), no del artículo, que el autor dice no haber leído. El INFORME presenta el rango como dato citado
sin decir que es de un resumen secundario.

### H12 · Control de S222 verificado a medias · INFORME "Lo que impide" punto 1 · GRAVEDAD 2 · SOSPECHA

Verifiqué en `git show c889efcb:experiments/_s222_preliminares/salidas/nulo.csv` que exactamente cuatro
preliminares tienen p_caja = 0,0 (Callaqui, CarranLosVenados, Guallatiri, Irruputuncu). Eso respalda "cuatro de 32".
No verifiqué que Irruputuncu y Guallatiri sean fumarolas documentadas ni que Carrán sea lago. Y el control es débil
para el confundidor cumbre: ese nulo mide recurrencia del mismo píxel (max_rec_obs), no concentración hacia el
centro; que 28 volcanes no tengan fuente fija dice poco sobre si, cuando la hay, la caja centrada la favorece.

### H13 · Errores menores de documentación · GRAVEDAD 1 · CONFIRMADO

- FUENTES.md punto 1: "las dos calibraciones difieren en menos de 0,32 km". Calculé 0,286 km (WGS84) y 0,342 km
  (PSAD56). La segunda pasa de 0,32.
- FUENTES.md "Leídas sin posición útil": la memoria UdeC (`fuentes\dl2\udec.pdf`) tiene para Callaqui 500 días de
  observación, del 1 de enero de 2021 al 13 de mayo de 2022 (p. 37; el resumen dice 400 días, p. 3), no "2019-2022".
  Los años 2019 a 2022 son los de Copahue. Además la memoria cita a Moreno y Lahsen como 1987, vol. 42, mientras
  la portada del PDF dice XLI (1-2) (p. 1), coherente con la advertencia del propio autor sobre el año. De paso
  esa memoria corrobora la incandescencia puntual en la cima entre el 27 de enero y el 1 de febrero (p. 39 y 40,
  texto), sin dar posición, y da la ubicación de la cámara (cerca de la laguna El Barco, mirando al este, p. 22).
- PREREGISTRO.md: "V750 cuadro de ±2.625 m" debe decir km.
- DEM: máximo Copernicus 3.090 m, contra 3.164 m de GVP (74 m menos). No cambia nada, pero "cumbre topográfica" es
  la del modelo, no la cota oficial.
- El símbolo en el mapa (estrella sólida con puntas) no es idéntico al de la leyenda (forma de tulipán sólido);
  ambos son manchas negras rellenas distintas del círculo de "Cráteres". Es compatible, no idéntico (SOSPECHA,
  gravedad 1).

## Respuestas puntuales a las preguntas del encargo

### 1. FUENTES.md contra copias locales
- Moreno y Lahsen p. 1, RENDER (`verificador\p1_res.png`): "presenta dos áreas con fumarolas de gran actividad en el
  flanco oriental y en el borde sur de la cima". Correcta.
- p. 7, RENDER (`p7_a.png`, `p7_b.png`): "en la cima del volcán y en el flanco oriental, hay fumarolas activas";
  Cuadro I "emanaciones sulfurosas en dos lugares"; "Resplandor rojizo" en la fumarola principal 1966-1978 (el texto
  dice "1977 o 1978"; GVP dice 1966 y 1978). Correcta, con esa discrepancia interna de fechas.
- GVP (`gvp.html`, copia Wayback 20251231040510, confirmada por las URLs de web.archive.org dentro del HTML): descripción
  y pie de foto "intense solfataric activity ... southern portion / southern side"; BGVN 15:03 (SE flank, 200 m
  bajo la cumbre); BGVN 22:03 (south side of the summit, uppermost southern flank, head of the glaciers feeding the Río
  Malla, rocas altamente alteradas); Weekly Report 26 ene a 1 feb 2022 (SW part of summit crater, cámara desde 2012);
  coordenadas 37,92 S, 71,45 W, 3.164 m. Todo presente. Ver H8 sobre independencia.
- Reath et al. 2019: fila Callaqui, VTF "Y", 10,63 K (`documentacion\AVTOD_Reath_2019_SupplementaryS1.md` línea 280).
  Correcta.
- UdeC: ver H13. Inostroza: ver H11.

### 2. Coordenada de la fumarola (Fig. 2, p. 4)
(a) RENDER (`c_cum2.png`, p. 4 a 200 y 300 dpi): hay un símbolo negro sólido con puntas, apoyado sobre la línea de
grilla E = 285.000, junto a la etiqueta "Vn. Callaqui". La leyenda de la figura (`c_ley2.png`) define "Fumarolas"
con un símbolo negro sólido y "Cráteres" con un círculo. No vi otro símbolo aislado equivalente en la página
completa (la zona oscura de la fisura sur-este es de filones, `c_otro.png`). Asignación compatible, ver H13.
(b) Marco, RENDER: borde izquierdo con 35, 71°30', 25', 20'; borde superior con "55'" y "38°00'" (el "55'" es
legible con poca nitidez; lo respalda que 577 px a 200 dpi entre las dos etiquetas equivalen a 5' de latitud = 9,26 km,
igual a dos grillas de 5 km de 311 px). Mis centros de etiqueta (px a 200 dpi): superior 717,6 y 1291,8; izquierda
416,1, 879,7, 1340,1, 1802,3; coinciden con los del autor (v05). La grilla interna es de 5 km (311 px).
(c) Mi método (apertura morfológica de 5 x 5 para sacar las líneas finas, centroide, calibración por mis
etiquetas): símbolo en (798,7; 1036,9) px a 200 dpi, que da -37,92844; -71,44523 (WGS84) y -37,93241; -71,44756
(etiquetas en PSAD56 convertidas). La variante equivalente del autor, G_WGS84, es -37,92899; -71,44611: difiere
0,10 km de la mía. Reproduce bien la posición del símbolo dentro de 0,1 km. La media de 4 variantes del autor,
-37,92974; -71,44814, queda en el rango de lo que obtengo. Incertidumbre: ver H6, se queda corta.

### 3. Nulo
- Hace lo preregistrado en conjunto, posición `final_hotspot_lat/lon`, estadísticos y definición de p, con las
  excepciones de H4 (punto del yaml equivocado para la caja V375) y el defecto de diseño de H1.
- Cajas V750 (49 celdas), MODIS (25) y V375 (169): salen de `via.caja_roi` y `via.caja_v375` del código copiado;
  las reconstruí con el mismo código (v02, v12) y coinciden en tamaño. La caja V375 está mal ubicada (H4). Las
  13 detecciones caen todas en zona 2 (sensible) de la caja real (v12).
- Recalculado desde los JSON crudos con tu predicado: **13 pasadas publicadas nocturnas**, en 13 noches, y
  **8 a 1 km o menos de F** (v01). Coincide con el autor.
- La región fuera de la caja sensible también se busca (conservadora), el INFORME lo reconoce en el preregistro;
  ninguna de las 13 cayó ahí.
- ¿p artificialmente chico? Sí, ver H1.

### 4. INFORME.md contra salidas y mi recálculo
Coinciden con mis recálculos: 13 pasadas y 13 noches; K = 8 a 1 km o menos de F; mediana 0,421 km; cotas
3.006 y 3.065 m (v10; en el DEM la celda a 0,10 km contiene el máximo 3.090 m); la octava a 0,86 km, 4 píxeles,
0,359 MW, 2.446 m; las otras cinco a 1,95 a 2,74 km y 1.765 a 2.261 m; agua más cercana 1,81 km (el autor 1,80);
cinco noches en 12 días de enero de 2026; Fisher 0,0059.
La conclusión no se sigue de la regla: ver H1 y H2. Veredicto que propongo: SOSPECHA (no CONFIRMADO). Bajo la
regla preregistrada con el nulo corregido por sitio, la tercera rama (SIN DATO por p_K >= 0,01) también es defendible;
elijo SOSPECHA porque la fuente fija sí existe (recurrencia, S222) y está en la cumbre.

## VERIFICADO LIMPIO

- Conteo 13 / 13 noches / K = 8 / mediana 0,421 km: recalculado desde `historia_34_Callaqui.json` y
  `sombra_34_Callaqui.json` con mi predicado (v01).
- Ausencia de duplicados sensor + fecha-hora entre los dos JSON (v01: 7.130 records, 0 repetidos).
- Cajas sensibles V750 49, MODIS 25, V375 169 celdas y que las 13 detecciones caen en zona sensible (v02, v12).
- Cotas del DEM de las celdas y de los demás puntos (v10, `cop30.tif` en `datos\dem`).
- Distancia al agua: ninguna a 1 km o menos; mínimo 1,81 km (v10). Limitación: el polígono es de agua JRC, no
  incluye el hielo ni la nieve de la cumbre.
- Fisher estacional 0,0059 y los 667 / 179 / 488 de noches (v11).
- Texto de Moreno y Lahsen p. 1 y p. 7 (RENDER); texto de GVP; fila de Reath 2019; DOI de Inostroza en Crossref
  (datos bibliográficos).
- Existencia y cifras de `nulo.csv` de S222 (cuatro preliminares con p_caja = 0,0).
- Residuos de la grilla de 12 a 24 m en `s01_salida.txt`, y que las columnas y filas largas son líneas de 5 km
  (311 px a 200 dpi, escala 29 m por píxel a 110 dpi).
- Aritmética plausible, mía y sin respaldo en una fuente: 0,04 MW equivale a unos 27 m² de suelo a 150 °C que
  llene el píxel (Stefan-Boltzmann con fondo de 270 K). Es consistente con "suelo fumarólico de decenas de metros".

## SIN DATO

- Las coordenadas de muestreo de Inostroza et al. 2026 (cerrado y anti-bot); sin ellas F no se corrige.
- Si Irruputuncu y Guallatiri son fumarolas y Carrán un lago (clasificación de S222, no leída por mí).
- Si hay otros símbolos de fumarola en la Fig. 2 fuera de la inspección visual de la página (la cobertura de mi
  búsqueda fue visual, no un barrido automático con plantilla).
- El error cartográfico real del mapa de 1986 y el datum con que se dibujó.
- Si un control con otro volcán nevado sin fumarolas, con la cumbre al centro de su caja y las mismas noches de
  verano, muestra la misma concentración (es el control que falta y que decidiría el confundidor).
- Qué pasaría con una prueba de persistencia que compare las celdas centrales de los 11 Tier A con y sin fumarolas
  conocidas: no se hizo.
