# MODIS contra MIROVA: qué falta todavía y qué hace MIROVA con el reflejo del Sol (S249, frente fmodis)

2026-12-29. Sólo lectura del repo (copia de `origin/main` 75f88adaf en `C:/vrp-trabajo/temporales/s249/fmodis/src`), nada bajado de NASA, ningún flujo despachado, nada en producción. Sin verificador independiente todavía.

## Respuesta

1. **Reflejo solar: MIROVA sólo anula la pasada en VIIRS 750.** En MODIS y en VIIRS 375 corre el detector igual, con cualquier ángulo. CONFIRMADO en su archivo público y, en MODIS, con dos pasadas reproducidas al centésimo.
2. **De las 8 alertas MODIS que no vemos, 4 quedan explicadas con cifra exacta o hecho comprobado**, 2 a medias y 2 sin dato. No hay una regla única: son cuatro causas distintas (caja de Chaitén, pasadas de día que MIROVA procesa como noche, volcán en la costura entre dos gránulos, borde del umbral en Aqua).
3. **Hay una regla nueva de detección, del mismo tipo que las de VIIRS 375: el índice NTI de MIROVA usa la banda 32 de MODIS (12 micrones), no la 31.** Con eso las pasadas Terra de noche con la misma cifra pasan de 58 a 63 de 66 en 2026 y, contra su archivo de 2025, las de la misma máscara de 112 a 117 de 123. SOSPECHA fuerte: se eligió mirando esas mismas pasadas.
4. **Chaitén y Copahue tienen en MIROVA una caja sensible de 7 x 7 celdas, no de 5 x 5.** CONFIRMADO en su archivo y en tres pasadas con cifra exacta.

## Datos y controles

- 797 recortes MODIS ya bajados: 216 de 2026 (202 alertas de MIROVA y 14 pasadas en que publicamos con MIROVA en 0), 277 de 2025 con el número de celdas, la radiancia y el fondo del archivo de MIROVA, y 304 diurnas en que los dos callamos.
- Mi réplica da lo mismo que la función de producción en 797 de 797 y que el resultado de S248 en 216 de 216 (`base.py`). El detector con variantes, sin variantes, da la misma máscara que producción en 797 de 797 (`det.py`).
- «Calza» es quedar a 1 % o a 0,01 MW. En 2025 «misma máscara» es el mismo número de celdas y la misma radiancia caliente a 0,2 %.
- Terra sirve para buscar reglas porque su imagen es la de MIROVA celda por celda. En Aqua MIROVA usa otra posición del satélite: ahí todo es más ruidoso.

## 1. Las reglas halladas, en el orden de la cadena

### 1.1 Volcán en la costura entre dos gránulos: MIROVA los une. CONFIRMADO el hecho

MODIS entrega la órbita en trozos de 5 minutos. Si el corte cae sobre el volcán, cada trozo trae media escena. Nosotros publicamos dos records con media grilla vacía cada uno. MIROVA publica una sola fila con la escena completa.

- En lo publicado de 2026 hay 64 costuras (10.459 records MODIS). MIROVA tiene una sola fila en 61 de las 64 y nunca dos (`costura.py`).
- Villarrica 25-sep 08:05 Aqua: nuestro recorte deja 1.293 de 2.601 celdas sin dato y el corte pasa por el cráter. MIROVA alertó 0,9 MW en el centro. Es la única costura de 2026 con alerta. La cifra no la puedo dar: falta el recorte de las 08:00.

### 1.2 Escena con media grilla vacía: MIROVA la procesa igual. CONFIRMADO en una pasada

Copahue 2025-06-02 03:25 Terra, en el borde de la franja (1.330 celdas sin dato). Nosotros la descartamos. Sin esa regla y con la caja de 7 x 7 da 4 celdas, radiancia 0,6964 y 1,650 MW: lo mismo que el archivo de MIROVA en los tres números. En 2026 esa regla no nos hizo perder ninguna alerta (82 escenas descartadas, MIROVA en 0 en las 48 que tienen fila).

### 1.3 Caja sensible de 7 x 7 en Chaitén y Copahue. CONFIRMADO

Cerca del cráter el detector acepta contrastes chicos; fuera de esa caja exige varias veces más. Una alerta débil de una sola celda sólo puede nacer dentro de la caja, así que el lugar donde caen las alertas débiles del archivo dibuja la caja (`huella3.py`, grilla actual, de noche):

| Volcán | Alertas de una celda | A 3 celdas del centro | A 4 a 7 celdas |
|---|---|---|---|
| Láscar | 503 | 0 | 0 |
| Villarrica | 201 | 0 | 0 |
| Nevados de Chillán | 192 | 0 | 0 |
| Chaitén | 239 | 7 (0,24 a 1,38 MW) | 0 |
| Copahue | 120 | 20 (0,2 a 1,2 MW) | 0 |

- Chaitén 19-nov-2026 02:30 Terra: con 7 x 7 da 1,066 MW en las celdas a 3,61 y 2,24 km (MIROVA 1,07 a 3,61 km).
- Chaitén 2025-12-26 03:15 Terra: 0,239 MW, una celda (MIROVA 0,239, una celda).
- Controles: la caja de 7 x 7 en todos los volcanes rompe 11 pasadas Terra de noche de 2026, así que es por volcán. En 83 noches sin alerta de MIROVA que no se habían mirado (Chaitén 44, Copahue 39) no enciende ninguna (`neg_noche7.py`).
- En Copahue el foco está 2 a 3 km al este del centro de la grilla: por eso VIIRS 750 ya necesitó la caja «círculo».

### 1.4 El NTI con la banda 32. SOSPECHA fuerte

El NTI compara el brillo en 4 micrones con el térmico. Coppola et al. (2016) dicen que usan la banda 32 (12,02 micrones) y que además extraen la 31; la vía usa la 31 en todo (divergencia D20, anotada como chica y no medida). Lo que mejor reproduce a MIROVA es el NTI con la 32 y la temperatura aparente del suelo con la 31 (`hibrido.py`, 8 combinaciones probadas).

El síntoma era que en Terra, con la imagen ya idéntica, nos sobraba una celda débil. Ningún cambio de umbral lo arreglaba: un factor fijo no sirve, porque una pasada pide menos de 1,019, dos piden más de 1,03 y una más de 1,13 (`cotas.py`). Tampoco quitar la segunda pasada del detector, ni la media de 8 vecinas del paper, ni K1 en -0,8.

| Terra de noche (donde se eligió) | Hoy | Banda 32 | Banda 32 y caja 7 x 7 |
|---|---|---|---|
| 2025, misma máscara que el archivo (123) | 112 | 117 | 118 |
| 2026, misma cifra que la tabla (66) | 58 | 63 | 64 |

La banda 32 arregla 10 pasadas y la caja otras 2; ninguna se rompe. Fuera de donde se eligió, la candidata completa (`juicio.py`, `pierde.py`):

| | Hoy | Candidata |
|---|---|---|
| Aqua noche 2025, misma máscara (140) | 26 | 28 |
| Aqua noche 2026, misma cifra (104) | 35 | 34 |
| Terra día 2026 (12) | 10 | 9 |
| Aqua día 2026 (20) | 3 | 2 |
| Publicamos con MIROVA en 0 (14) | 7 | 4 |
| 304 diurnas en que los dos callamos | 1 | 1 |

Gana 2 alertas (las dos de Chaitén), pierde 3: Chillán 7-nov 12:15 Terra de día, 2,78 MW, por 0,1 % del umbral (menos que la tolerancia con que la imagen es igual), y Láscar 23-abr 08:00 y 26-jun 07:40 Aqua, 0,19 y 0,24 MW. Apaga 3 que MIROVA no publicó (Chillán 25-nov 20:55 con 10,4 MW y 16-dic 21:05 con 5,4 MW; Láscar 11-may 07:55). No enciende ninguna.

Lectura honesta: de noche y con la imagen igual, gana claro. En Aqua y de día el efecto es chico y parejo, todo a menos de 2 % del umbral. No hay negativas de noche con banda 32 para probarla (los recortes de S162 no la traen).

### 1.5 Pasadas de día que MIROVA procesa con la vara de la noche. CONFIRMADO en 3, causa SIN DATO

De día el umbral es varias veces más alto. En algunas pasadas diurnas MIROVA usó el de noche:

| Pasada | MIROVA | Vía con umbral de noche |
|---|---|---|
| Villarrica 2025-04-07 13:35 Terra (Sol a 26 grados; el archivo la marca «noche») | 1 celda, 0,987 MW | la misma celda, 0,988 MW |
| Chillán 2026-03-17 13:15 Terra | 1,06 MW a 1,41 km | 1,059 MW a 1,41 km |
| Chaitén 2026-08-27 13:00 Terra | 0,14 MW a 1,41 km | 0,140 MW a 1,41 km |

En la de Chaitén la imagen de MIROVA es la nuestra (97,5 % de celdas idénticas) y con SU imagen el umbral de día da 0. Cambia el diagnóstico de D39: ya no es «causa desconocida».

No es regla general: de 47 pasadas diurnas locales que alertarían en la cumbre con la vara de la noche, MIROVA calló en 41, con el Sol a la misma altura que en dos de las confirmadas (`dia_noche.py`). En su archivo ocurre desde 2021 (55, 268, 388, 237 y 282 detecciones por año, los dos satélites) y por días enteros. Es un estado episódico de su cadena. Qué lo gatilla no se sabe.

## 2. Las ocho alertas de 2026 que no vemos

| Pasada | MIROVA | Causa | Marca |
|---|---|---|---|
| Chaitén 19-nov 02:30 Terra | 1,07 MW a 3,61 km | Caja 7 x 7: da 1,066 MW | CONFIRMADO |
| Villarrica 25-sep 08:05 Aqua | 0,9 a 0,0 km | Costura de gránulos: media grilla vacía sobre el cráter | CONFIRMADO el hecho, cifra SIN DATO |
| Láscar 9-jul 07:40 Aqua | 0,27 a 1,0 km | La celda a 1,0 km queda al 93 % del umbral NTI; Aqua con otra posición | SOSPECHA: borde del umbral |
| Chillán 17-mar 13:15 Terra | 1,06 a 1,41 km | Rama nocturna de día: da 1,059 | CONFIRMADO |
| Chaitén 27-ago 13:00 Terra | 0,14 a 1,41 km | Rama nocturna de día: da 0,140 | CONFIRMADO |
| Villarrica 29-may 19:55 Aqua | 1,83 a 2,0 km | Rama nocturna y la otra copia de las filas repetidas: da 0,90 a 1,41 km | SOSPECHA |
| Chaitén 28-may 20:55 Aqua | 0,74 a 3,61 km | Fuera de la caja 5 x 5; pide 7 x 7 y rama nocturna; no la reproduzco | SIN DATO |
| Chaitén 19-jun 20:05 Aqua | 0,46 a 3,16 km | Lo mismo, y además en costura (684 celdas vacías) | SIN DATO |

Las dos pasadas diurnas en que la imagen de MIROVA conserva la otra copia de las filas repetidas (S248) son justo Villarrica 29-may y Chaitén 19-jun: otra señal de que esas pasadas fueron por un camino distinto.

## 3. Otra cifra, y las que publicamos con MIROVA en 0

- **Terra, otra cifra (7 de noche en 2026):** 5 se arreglan con la banda 32. Quedan Chillán 9-nov y 14-nov 00:55, las dos a 61 grados de cenit: MIROVA cuenta menos celdas (6 de nuestras 9; 3 de 4). SIN DATO.
- **Aqua, otra cifra (67 de noche, 14 de día):** la causa conocida, la posición rápida de NASA. La banda 32 casi no las mueve.
- **Con MIROVA en 0 (7):** la banda 32 apaga 3. Quedan Láscar 4-jun 01:20 Terra (1,4 MW, dos celdas con margen 2,6: no es umbral, SIN DATO), Láscar 8-nov 08:00 Aqua (borde de gránulo) y Chillán 28-nov 21:10 y 19-dic 21:20 Aqua de día (15,9 y 17,2 MW, márgenes 1,19 y 1,35: SIN DATO, Aqua).

## 4. Reflejo solar

El Sol reflejado en un salar, un lago o una nube brilla en 4 micrones como si fuera calor. El código publicado de VIIRS 750 anula toda la pasada si el ángulo de reflejo es menor que 12 grados, y la vía lo heredó en los tres sensores.

Calculé ese ángulo para cada detección del archivo público de MIROVA hasta 2025, con el Sol por fecha, hora y lugar (`osf_glint.py`):

| Sensor | Detecciones con el Sol arriba | Bajo 12 grados |
|---|---|---|
| VIIRS 750 | 17.430 | 0 |
| MODIS | 21.738 | 1.000 (279 bajo 4) |
| VIIRS 375 | 1.372 | 123 (61 bajo 4) |

El cero de VIIRS 750 prueba que la cuenta ve el corte donde existe. Con el azimut al revés saldrían 845.

- **MODIS, con recortes locales** (`glint_local.py`): sin anular la pasada, Láscar 2025-11-30 13:40 Terra da 4 celdas y 75,93 MW (MIROVA 4 y 75,94) y Láscar 2025-12-15 13:35 da 5 celdas y 71,70 MW (MIROVA 5 y 71,73). En las 16 pasadas locales con reflejo en que MIROVA dio 0, sin el corte seguimos en 0 las 16.
- **Lo publicado del 12-oct al 28-dic** (`glint_pub.py`): anulamos 245 pasadas. Con fila en la tabla de MIROVA: VIIRS 750, 31 y las 31 en RUTINA; MODIS, 153 y MIROVA alertó en 10; VIIRS 375, 33 y alertó en 6 (entre ellas Láscar 22-dic 18:06 y 25-dic 17:54).
- **Qué son esas alertas:** reflejos. Las 16 de 2026 están a 5,8 a 32,6 km del centro; la de Villarrica del 15-dic marca 231 MW a 25,8 km. En el archivo, 106 de las 123 de VIIRS 375 llevan la clase 0 del propio MIROVA y su distancia mediana es 24,8 km.

**Regla compatible con todos los casos:** en MODIS y en VIIRS 375 no hay corte; el detector corre siempre. Cuando MIROVA «dejó en 0» fue porque no halló nada. En VIIRS 750 el corte de 12 grados se queda. En MODIS, CONFIRMADO. En VIIRS 375, CONFIRMADO que no corta y SIN DATO la cifra: no hay recortes locales de esas pasadas.

## 5. Qué se gana y qué se pierde

| Regla | Gana | Pierde o arriesga |
|---|---|---|
| Banda 32 en el NTI | 10 pasadas Terra de noche con la cifra o la máscara de MIROVA; apaga 3 de 7 con MIROVA en 0 | 3 alertas al borde (una de 2,78 MW por 0,1 %); sin probar en negativas de noche |
| Caja 7 x 7 en Chaitén y Copahue | 3 alertas con cifra exacta (dos piden además la banda 32 o no descartar la media grilla) | Nada en 83 noches y en las diurnas locales; más superficie sensible |
| Sin corte de reflejo en MODIS y VIIRS 375 | Igualar 16 filas de MIROVA en 11 semanas | Son reflejos, todos lejanos: se publican falsos que hoy no salen. Es decisión del dueño |
| Unir gránulos contiguos | 1 alerta en 2026 y 64 records dobles que pasan a uno | Toca la lectura y el almacenamiento |
| Rama nocturna de día | Nada adoptable: sin saber qué la gatilla, usarla siempre enciende 41 pasadas en que MIROVA calló | Queda como límite, ahora explicado |

## 6. Cómo probarlo

1. **Banda 32 y caja 7 x 7:** preregistrarlas tal cual, cada una con su bandera. Juzgar en pasadas Terra de noche que no están aquí (la etapa 1, guardando recortes con la banda 32) e incluir noches sin alerta de MIROVA. Pedir: suben los calces, no se pierde ninguna alerta de 1 MW o más por más de 1 % de margen y no aumentan las publicadas con MIROVA en 0.
2. **Reflejo:** rehacer sin el corte las 153 pasadas MODIS y las 33 VIIRS 375 anuladas. Predicción escrita antes: aparecen las 10 y las 6 de MIROVA, en Terra con su cifra, y casi todas las demás siguen en 0.
3. **Costura:** unir 08:00 y 08:05 de Aqua del 25-sep en Villarrica. Predicción: 0,9 MW en el centro.
4. **Rama nocturna:** una consulta a NASA (CMR) por la marca Día, Noche o Ambos de los 6 gránulos en que MIROVA alertó y de los 41 en que no. Si los separa, hay regla; si no, es interno de MIROVA y se pregunta a Coppola. La tabla local `C:/vrp-trabajo/temporales/s227/pasadas/cmr_granulos.csv` sólo cubre de octubre a diciembre.

## 7. Límites

- La banda 32 y la caja se hallaron en estas pasadas. La banda 32 no tiene todavía una prueba limpia.
- No sé si la caja de Chaitén y Copahue es 7 x 7 o un círculo de unos 4 km: las alertas débiles a 3 celdas no distinguen.
- De Isluga, Tupungatito, Llaima, Lastarria, Peteroa y Cordón Caulle el archivo trae muy pocas alertas débiles para dibujar su caja.
- El archivo de MIROVA sólo guarda detecciones diurnas de unos 50 MW o más y cambió de centro de grilla hacia 2015: sirve para preguntar si existe un corte, no para tasas.
- Los GeoTIFF de las cuatro pasadas Aqua no vistas no corresponden a esas pasadas (0 % de celdas iguales): no pude usar su imagen.
- No medí cuánto demora MODIS de día ni abrí los archivos sellados.

## Archivos

Carpeta `C:/vrp-trabajo/temporales/s249/fmodis/`: `NOTA.md` (hallazgos en orden), `comun.py`, `base.py`, `det.py` (detector con variantes), `eval.py`, `eval32.py`, `hibrido.py`, `juicio.py`, `pierde.py`, `cotas.py`, `osf25.py`, `huella2.py`, `huella3.py`, `neg_noche7.py`, `dia5.py`, `dia_noche.py`, `consuimagen.py`, `costura.py`, `osf_glint.py`, `glint_pub.py`, `glint_local.py`, `caso3.py`. `base.pkl`, `base32.pkl`, `osf_glint.pkl`, `pub_*.json` y `src/` se pueden borrar y rehacer.
