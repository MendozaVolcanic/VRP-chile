# Preregistro: ¿la medida continua del laboratorio ve el lago de lava de Villarrica las noches en que MIROVA no publica nada? (VIIRS 375, últimos 91 días)

Sesión de laboratorio de S225 (perfil experimental de VRP Chile). Escrito el 2026-12-14 hacia las 13:30 UTC, ANTES de
abrir ningún recorte VIIRS de Villarrica. Sello (sha256 y hora UTC) en `PREREGISTRO.sha256.txt`, junto con las huellas
del código, la geometría y la lista de pasadas. Lo que cambie después va en «Cambios declarados» del `INFORME.md`, con
hora y razón; este archivo no se toca.

## Qué se sabía al escribirlo

* La lógica y los resultados de S224 radios térmicos (`D:\vrp-trabajo\temporales\s224\radios_termicos\`): en Chillán un
  círculo de 0,9 km sobre el foco SWIR saca el cráter del ruido (58 de 91 noches, piso 14 veces más bajo que con 4 km);
  la regla noche a noche heredada da 17 a 18 % de falsos «resultado» y se reemplazó por la prueba calibrada con los
  controles (`calibrado.py`, `calibrado_e1.py`).
* Los 271 recortes VIIRS 375 de Villarrica (NOAA-20 y NOAA-21, noches 2026-09-14 a 2026-12-13) están bajados desde NODD
  (run de Actions 49293189577, rama `s225-villarrica-nodd`, 0 errores) y NO se han abierto.
* La prueba de identidad NODD contra L1B (6 pasadas de Chillán, `salidas\identidad_salida.txt`): radiometría idéntica
  (cociente de radiancia I04 1,0002; I04 0,004 K; I05 0,02 K); la geolocalización de NOAA está corrida 20 a 76 m al
  E-NE de la de NASA y eso cambia qué píxeles del borde entran a un círculo. Con el criterio fijado antes de correrla,
  tres lecturas pasan y la suma, medida total, no pasa por poco (P95 de la diferencia 0,116 MW contra 0,108); la
  decisión sobre o bajo el piso coincide en 99,7 % de las filas. Se consultó a la coordinadora S225 si seguir; lo que
  decida va a «Cambios declarados».
* De MIROVA sólo se miró la estructura de la tabla y cuántas filas VIIRS375 de Villarrica tiene desde el 2026-09-13
  (509, incluidas las de rutina con 0 MW). No se miró ninguna noche, ningún valor ni ninguna alerta.
* Bibliografía local: no hay en disco un dato publicado del tamaño del cráter ni del lago de lava de Villarrica (sólo
  notas internas sin fuente; búsqueda en `documentacion\`, `docs\` y `D:\vrp-trabajo\temporales\`). El centro y el radio
  salen sólo de la imagen SWIR.

## Fenómeno

El lago de lava es una fuente chica (decenas de metros) y muy caliente en el fondo del cráter: en un píxel VIIRS de
375 m ocupa una fracción mínima, pero a 3,74 µm la radiancia de la lava es tan alta que el píxel sube igual. La suma del
área junta el exceso a 3,74 µm de todos los píxeles del círculo contra la mediana de su anillo. Si el círculo es mucho
más grande que el suelo caliente, suma ruido (nubes finas, relieve, nieve, el glaciar Pichillancahue) que crece con el
área y entierra la señal. Por eso el círculo se dibuja del tamaño del foco más un píxel de margen.

## Centro y radio (sin VIIRS)

Fuente: capa SWIR del repo (`data/swir/Villarrica/escenas.json` de origin/main, detector de Massimetti et al. 2020,
piso A; copia en `insumos\`), resumida por `scripts\swir_resumen_v.py` (`salidas\swir_resumen_salida.txt`): 19 escenas
del 10-nov al 13-dic de 2026, 6 con píxeles calientes (Landsat 8 y 9 a 30 m, Sentinel-2 a 20 m); la mediana de sus
centroides es -39.42020, -71.93970 (a 15 m del `vent` de `volcanoes.yaml`, -39.420227, -71.939876, y a 0,77 km del
centro de la grilla de MIROVA); todos los píxeles calientes de las 6 escenas caen a 0,034 km o menos de esa mediana.

| Juego | Área | Centro | Radio | Papel |
|---|---|---|---|---|
| Villarrica_v1 | crater | -39.42020, -71.93970 | 0,41 km (0,034 + 0,375) | PRINCIPAL, decide |
| Villarrica_v2 | crater | igual | 0,78 km (0,034 + 0,75) | sensibilidad, sólo se informa |
| Villarrica_grande | crater | -39.420227, -71.939876 | 5,0 km (`inner_radius_km`, cumbre del KML de MIROVA) | comparación del piso, sólo se informa |

Geometría en `medir\geom\villarrica.json`; agua (no se usa como anillo ni control) en `medir\insumos\<juego>.geojson`
(copia de `frontend/agua/Villarrica.geojson`, JRC GSW). Sin otro calor conocido con coordenadas a menos de 18 km
(Quetrupillán y Lanín quedan a ~20 km o más). Cada juego se mide aparte (un área por juego), para que el círculo
grande no aleje los controles del chico.

## Datos

271 pasadas nocturnas VIIRS 375 de NOAA-20 (VJ1) y NOAA-21 (VJ2), una por record nocturno de la vía en
`data/mirova_equivalent/Villarrica.json` de origin/main (`scripts\lista_pasadas.py`, `insumos\lista_villarrica.json`),
noches 2026-09-14 a 2026-12-13 (91 noches, todas con 2 a 4 pasadas). Recortes de los SDR de NOAA en NODD
(`scripts\leer_nodd_v375.py`): el cuadrado de 51 x 51 km de la grilla de MIROVA (`pipeline/grillas_mirova.yaml`), en la
geometría del barrido; radiancia y temperatura I04 e I05 con los factores del archivo; saturación desde QF1 (bits 2 y
3) traducida al bit 2 del L1B.

## Cálculo (sin cambiarlo)

`medir\scripts\medir_r.py` y `comun_r.py`, copias sin cambios de S224 radios térmicos (huellas en
`medir\huellas_origen_s224.txt`): anillo 0,75 a 3,0 km del borde, malla de controles de 1 km hasta 18 km (valor de
VIIRS 375 en `comun_r.configurar`), cuatro lecturas (suma medida total `vrp_mw`, suma segunda medida `vrp_corr_mw`,
píxel más caliente `vrp_max1_mw` y `vrp_corr_max1_mw`), regla de cielo de la imagen VIIRS de la misma pasada.
Corrida: `medir\correr.sh` para los tres juegos; pruebas: `medir\scripts\analisis_v.py`.

## MIROVA

Tabla publicada `D:\vrp-trabajo\temporales\s223\congreso_at87\datos\ref_remota\registro_vrp_consolidado.csv`
(consolidado, sin OCR; copia congelada en `insumos\registro_vrp_consolidado.csv`, huella en el sello). Filas de Villarrica, sensor VIIRS375, hora 0 a 11 UTC; noche = fecha de (t - 12 h). Regla D-9:
VRP de 0,05 MW o menos cuenta como «MIROVA no vio nada». Por noche: **alerta** si alguna fila supera 0,05 MW; **calla**
si tiene filas y todas son de 0,05 MW o menos; **sin dato** si no tiene filas (no entra en ninguna de las dos). No se
filtra por distancia: es lo que MIROVA publica para el volcán.

## Prueba (la calibrada con los controles, no la binomial heredada)

Por disco (el área y cada control) y noche: el máximo de sus pasadas sin muestra saturada en el disco (D38). Piso: P95
de todos los valores noche-control de la lectura. Controles independientes: voraz por (lat, lon) ordenados, separados
≥ 2R. Conteo k = noches sobre el piso; p calibrado = (1 + controles independientes con k ≥ k del área) / (N + 1).
Así un disco sin calor tiene la tasa de error que dice el alfa por construcción (la binomial noche a noche daba 17 a
18 % de falsos «resultado» en S224 y no se usa para decidir).

**Cifra primaria:** en las noches en que MIROVA **calla**, cuántas tienen la suma del círculo principal (Villarrica_v1,
`vrp_mw`) sobre el piso, y su p calibrado sobre esas mismas noches (el área y los controles en las mismas noches).

**Decisión** (alfa = 0,05 / 4 lecturas = 0,0125; sólo Villarrica_v1):
* **resultado**: p calibrado < 0,0125 en las noches en que MIROVA calla, en alguna de las cuatro lecturas;
* **pista**: el área queda primera entre sus controles (p = 1/(N + 1)) en alguna lectura sin alcanzar el alfa por
  falta de controles (N + 1 < 80), o p < 0,0125 sólo en todas las noches y no en las que MIROVA calla;
* **sin señal**: nada de lo anterior.

Se informan también, sin que decidan: la misma prueba en todas las noches, en las noches con alerta de MIROVA, en las
despejadas por la imagen VIIRS y en las despejadas en que MIROVA calla; la tabla noche a noche MIROVA (alerta, calla,
sin dato) contra laboratorio (sobre, bajo, sin dato); las noches con alguna pasada saturada en el área (D38: un píxel
saturado de noche en el cráter es calor, pero la regla del laboratorio deja fuera esa pasada); y, en las pasadas con
alerta de MIROVA, la suma del laboratorio de la misma pasada (± 3 min) contra la VRP de MIROVA (mediana del cociente y
Spearman). Villarrica_v2 y Villarrica_grande: mismas cifras, sólo para mostrar cómo cambia el piso con el radio.

## Verificador

Subagente Sonnet de contexto limpio que reproduce la cifra primaria con código propio desde los recortes y la tabla de
MIROVA, sin ver los números de este informe antes de terminar.

## Lo que no se hace

No se cambian centro, radio, anillo, malla, piso, cielo, coeficientes ni la regla después de abrir los recortes sin
declararlo. No se agrega otra candidata que decida. No se toca `pipeline/`, `data/`, `config/` ni main.
