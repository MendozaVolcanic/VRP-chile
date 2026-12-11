# Preregistro S220: segundo intento de la zona A del laboratorio (MEJ-5), juzgado contra la capa SWIR propia

Escrito el 2026-12-11, **antes de correr el laboratorio en la ventana de este intento y antes de cruzar ninguna
detección del laboratorio con ninguna escena SWIR**. Preparación aprobada por Nicolás el 2026-12-11; **la corrida
parte sólo cuando Nicolás apruebe este preregistro**. Se commitea en la rama `s220-lab-umbrales-swir` antes del primer
despacho; el orden se comprueba con la hora del commit contra la hora de creación de las corridas de Actions.

Se declara **segundo intento** en el sentido de la regla sellada del primero (pre-registro S194 §4.5, citada en
`experiments/_s196_lab_piso/RESULTADO_NHI_S203.md` §5): la zona A no se re-corre con otra vara, ventana o estrato sin un
preregistro nuevo que lo diga. Éste lo dice. La palanca no cambia (s = 3 y piso 0,0025 en la zona A, el perfil
`laboratorio` encendido en #1144); cambian la vara, la ventana y el cargador.

## 1. Pregunta física

En el cráter, de noche, el detector de MIROVA tiene un piso fijo que deja fuera focos chicos. El laboratorio baja ese
freno sólo dentro de la zona A (el círculo de `inner_radius_km` alrededor del cráter, dentro de la región sensible de
la vía) y publica algo en 24,8 % de las noches en que MIROVA no vio nada, contra 8,3 % de producción
(`experiments/_s196_lab_piso/salida_tasas_calibrar_s203.txt`). **¿Lo que agrega es calor volcánico real que MIROVA no
publica esa noche?**

La vara es el infrarrojo de onda corta (SWIR, 1,6 y 2,2 micrones) de Sentinel 2 (20 m) y Landsat 8/9 (30 m) de la
capa propia (`data/swir/<Volcán>/escenas.json`, `swir-diario.yml`, desde el 2026-11-10), con su piso A (réplica de
Massimetti et al. 2020), que guarda la posición de cada píxel caliente. El SWIR ve fuentes de cientos de grados sin
confundirse con suelo tibio, nieve o roca oscura. A diferencia de NHI (la vara del primer intento: un índice por
escena, sin posición), aquí se mira **en el lugar** donde el laboratorio vio calor.

**Limitación física declarada**: el piso A no ve fuentes de baja temperatura (fumarolas de cien o doscientos grados,
suelo caliente). Una detección del laboratorio que no se confirme puede ser un artefacto **o** un calor real de baja
temperatura; la vara no los distingue. Por eso sólo votan los volcanes donde el SWIR ve una fuente de alta temperatura
y donde la vara confirma lo que publica producción (§4.3 y §4.5).

## 2. Qué se corre

- **Brazos** (perfiles que ya están en main y heredan `mirova_equivalent`; ningún perfil nuevo):
  `_s196_lab_sinzona` (la vía de producción de noche, zona apagada: es la «producción» de la comparación),
  `_s196_lab_control` (zona encendida con s = 5 y piso 0,003, los números de producción: control de identidad) y
  `_s196_lab_p250` (zona encendida con s = 3 y piso 0,0025: el laboratorio). Los tres sólo de noche y sin I04 saturadas
  al techo, como el perfil `laboratorio`. Los mismos tres brazos de las tandas t11 y t12 del primer intento.
- **Volcanes**: los 10 de la zona A (Láscar, Lastarria, Isluga, Tupungatito, Planchón-Peteroa, Nevados de Chillán,
  Llaima, Villarrica, Copahue, Chaitén) más Cordón Caulle, que no tiene zona A y sirve al control de identidad donde la
  zona no actúa (`comparar_donde_no_actua.py`).
- **Workflow**: `.github/workflows/reproc-s196-lab-piso.yml` despachado con `--ref s220-lab-swir-corrida`, una rama de
  corrida que **no se mergea** y sólo cambia ese archivo: grupo de concurrencia propio (`s220-lab-swir`), entrada de
  aprobación propia, rama de salida `s220-lab-swir/<run_id>` y carpeta `experiments/_s220_lab_swir/salidas/<run_id>/`.
  `max-parallel: 6`, sólo `EARTHDATA_TOKEN`, sin push a main ni a `data/`. Un despacho a la vez (A47).
- **Ventana**: noches desde el **2026-11-27** (la primera que ninguna vara miró: el primer intento terminó el
  2026-11-26) hasta la fecha de análisis de §6, nunca después del **2027-04-30**.
- **Vara SWIR**: la capa `data/swir` de `origin/main` al día del análisis, sin re-leer escenas (Sentinel 2 y Landsat
  tal como los publica `swir-diario.yml`).

## 3. Unidades y vara (fijadas antes)

- **Pasada nocturna**: elevación solar menor o igual a 0 en el centro del volcán (lat, lon de `volcanoes.yaml`), con
  `pipeline/store.py::_solar_elevation`, la misma regla con que el almacén del laboratorio rechaza el día. Se aplica
  **igual a los dos brazos** (§4.1).
- **Clases de noche**: las del evaluador sellado S194 (`clasificar_noches`, sin cambios): S sólo el laboratorio
  publica, N ninguno, A los dos, P sólo producción. «Publica» = predicado del tablero ejecutado con node.
- **Unidad**: una por noche S de cada volcán. Posición: `final_hotspot_lat/lon` de la pasada publicada del
  laboratorio con mayor `vrp_mw` esa noche (empate: la más temprana).
- **Escenas de la unidad**: las de una sola fecha UTC, la primera con alguna escena legible en el orden: la misma fecha
  de la noche (la pasada de la tarde, unas 5 a 14 horas después), la anterior, la siguiente. **Cada fecha de escenas se
  usa una sola vez por volcán** (dos noches vecinas no se juzgan con la misma imagen).
- **Disco de juicio**: radio = media diagonal del píxel en el terreno (lado en el nadir de 0,375, 0,75 o 1 km según
  VIIRS 375, VIIRS 750 o MODIS, por la raíz del factor de área 1/cos³ del cenit del sensor, `sensor_zenith_deg` del
  record) más **0,5 km** de margen de posición. El margen es un parámetro de diseño, no un valor instrumental medido.
- **Escena limpia**: sin error, al menos 95 % de la caja con dato válido y como máximo 10 % de nube en la caja
  (`calidad` de la capa; la capa no guarda la máscara por píxel, así que el criterio es de caja, más estricto).
- **Etiqueta**: **CONFIRMADA** si alguna escena legible tiene un píxel caliente del piso A dentro del disco (con nube o
  sin ella: un píxel caliente bajo nube parcial igual es calor). **FALSA** si no está confirmada y alguna escena limpia
  contiene el disco entero dentro de su caja (5 km de semilado). **SIN DATO** en cualquier otro caso (sin escena, nube,
  disco fuera de la caja).
- **Nulo de cada unidad (q)**: la probabilidad de CONFIRMADA, entre los juzgados, de un disco del mismo radio puesto
  en una posición sorteada uniforme en la **región nula** (el disco de la zona A, centro el cráter de
  `get_detection_anchor`, dentro de un cuadrado de 5 km de lado centrado en el cráter, aproximación de la región
  sensible de la vía, donde la zona A puede alertar), con las mismas escenas; 2.000 sorteos, semilla 220.
- **Prueba**: C = CONFIRMADAS entre las J unidades juzgadas con q; p = P(T ≥ C) con T suma de Bernoulli
  independientes de probabilidades q (Poisson binomial exacta, una cola).

## 4. Controles (en este orden; cada uno puede invalidar o dejar sin dato)

### 4.1 El cargador arreglado y la cobertura

El cargador sellado del primer intento descartaba las pasadas diurnas con la regla del **perfil activo**. Producción
abrió el día de MODIS en noviembre y el de VIIRS el 2026-12-09, así que sus pasadas diurnas quedaban sin par frente a
un laboratorio sólo de noche: la cobertura desigual subía sola (R6FN-102: 232 pasadas MODIS diurnas explicaban 117 de
119 noches desiguales) y la vara se habría invalidado sin que nada del laboratorio cambiara (R6FN-V201). Aquí las dos
series pasan por la misma regla nocturna (§3). Prueba roja: `tests/test_lab_swir_segundo_intento_s220.py`
(`test_pasadas_diurnas_de_produccion_no_rompen_la_cobertura` cae con el cargador sellado, mutación M0). Además los dos
brazos salen del mismo trabajo y de los mismos gránulos. **INVALIDO** si en algún volcán más de 5 % de las noches tiene
cobertura desigual.

### 4.2 C3, producción sin cambio

El brazo sin zona contra lo publicado en `data/mirova_equivalent` de `origin/main`, por volcán, sólo de noche: al menos
95 % de las pasadas publicadas con par (±120 s) y, en los pares válidos en los dos, al menos 95 % con el mismo estado de
publicación. Diferencias esperadas que caben en la tolerancia: I04 saturadas al techo (sólo producción, S217) y NRT
contra Standard. Más los dos controles de identidad del workflow (control igual a sin zona record a record; laboratorio
igual a sin zona donde la zona no actúa). **INVALIDO** si alguno falla.

### 4.3 Volcanes con fuente (ciego al laboratorio)

Un volcán puede votar sólo si la capa SWIR tiene, en la ventana, **al menos 2 escenas con un píxel caliente del piso A
dentro de la región nula**. Se calcula sólo con el SWIR. Donde el SWIR no ve nunca una fuente de alta temperatura, una
FALSA no separa un artefacto de un calor de baja temperatura. En el mes del 2026-11-10 al 2026-12-10 sólo Nevados de
Chillán (9 escenas) y Villarrica (4) cumplen (`poder_s220_salida.txt`).

### 4.4 C1, nulo sobre noches sin nada que detectar (A110)

En las noches N de los volcanes con fuente, unidades falsas en posiciones sorteadas en la región nula, juzgadas con la
misma vara y la misma prueba, 200 réplicas. **INVALIDO** si más de 10 % de las réplicas da p < 0,05.

### 4.5 C2, sensibilidad de la vara sobre lo que publica producción (por volcán) y control positivo (A116)

Unidades en las noches A (los dos publican), en la posición de la pasada publicada de producción de mayor VRP,
juzgadas con la misma vara. Un volcán con fuente **vota** si tiene al menos 5 unidades A juzgadas y al menos la mitad
confirmadas. Además, el conjunto de unidades A de los volcanes que votan tiene que separarse de su nulo (p < 0,05): la
vara puede dar distinto de cero. Si ningún volcán vota por falta de unidades A: **SIN PODER**; si ninguno vota por
sensibilidad baja, o el control positivo no se separa: **SIN DATO, VARA INSENSIBLE**.

## 5. Poder (`poder_s220.py`, salida `poder_s220_salida.txt`)

Con marginales solamente (nunca se cruzó el laboratorio con el SWIR): la tasa de noches S por volcán del primer
intento (2026-02-15 a 11-26, sin el MODIS diurno) y, de la capa SWIR del 2026-11-10 al 2026-12-10, la fracción de
noches con una fecha de escenas pareable y limpia que contiene un disco de 1 km en el cráter y el q nulo.

- **Lo que dice el SWIR del mes**: sólo Chillán y Villarrica tienen fuente de alta temperatura visible. En los otros 8
  el piso A no marcó ningún píxel caliente en la región nula en ninguna escena.
- **Escenario esperado (votan Chillán y Villarrica)**: 0,088 unidades S elegibles por día; q nulo medio 0,132. Con
  J = 10 juzgadas, p < 0,05 exige 4 confirmadas y CUMPLE exige 5; la potencia de CUMPLE es 0,83 si en realidad 60 % de
  lo que agrega el laboratorio es calor de alta temperatura, 0,62 si es 50 %, 0,37 si es 40 %. Juntar 10 tarda unas
  114 noches (hacia el 2027-03-21); a la fecha límite del 2027-04-30 se esperan 13,6.
- **Escenario optimista (votan los 9 primarios)**: 0,351 por día, J = 10 en 28 noches. No se espera: el SWIR del mes
  no ve fuente en 7 de ellos.
- **Planchón-Peteroa**: 0,046 unidades S elegibles por día, sin fuente SWIR en el mes.
- **Conclusión**: la ventana desde el 2026-11-27 da poder sólo en Chillán y Villarrica, y tarda unos cuatro meses. Por
  eso la regla de parada de §6. Alternativa más rápida (no incluida en este preregistro): la historia de Sentinel 2 de
  Chillán y Villarrica del 2026-02-15 al 11-09 corrida en el computador de Nicolás contra el brazo p250 que ya está en
  disco; esas noches ya se miraron con NHI, así que valdría como evidencia secundaria y pediría un anexo antes de
  correr.

## 6. Tandas y regla de parada

- Una tanda cada 14 días: la primera del 2026-11-27 al 2026-12-07; luego del 2026-12-08 al 12-21 y así, cada una
  despachada unos 4 días después de su último día (producto Standard o NRT disponible).
- Tras cada tanda: `unir_s220.py` (manifiesto explícito, sin huecos ni solapes, trabajos en success, mismas pasadas en
  los tres brazos) y `evaluar_swir.py contar`, que es **ciego**: cuenta unidades S elegibles (hay una escena limpia que
  contiene el disco) en los volcanes con fuente, sin leer ningún píxel caliente contra una detección.
- **Se analiza una sola vez**: en la primera tanda en que las elegibles de los volcanes primarios con fuente lleguen a
  **10**, o con la tanda que termina el **2027-04-30**, lo que ocurra primero. `evaluar_swir.py evaluar` se corre una
  vez sobre la unión completa. No se mira `evaluar` antes.

## 7. Reglas de decisión (la primera que aplique decide)

1. **INVALIDO POR INSTRUMENTO**: falla la cobertura (§4.1), C3 o un control de identidad del workflow (§4.2), o C1
   (§4.4). No se recomienda nada; primero se busca la causa.
2. **SIN PODER**: ningún volcán con fuente tiene 5 unidades A juzgadas para medir la sensibilidad (§4.5).
3. **SIN DATO, VARA INSENSIBLE**: ningún volcán con fuente pasa la sensibilidad, o el control positivo no se separa.
   La pregunta queda sin contestar con esta vara.
4. **SIN PODER**: menos de **8** unidades S juzgadas en los volcanes que votan (sin Planchón-Peteroa).
5. **CUMPLE**: p < 0,05 **y** al menos la mitad de las unidades S juzgadas CONFIRMADAS. Recomendación: llevar el
   laboratorio a cron en los volcanes que votan y no tienen más FALSAS que CONFIRMADAS, visible sólo en la pestaña
   Laboratorio (paso 6 del plan S190); los volcanes que no votaron quedan sin juicio.
6. **SEÑAL PARCIAL**: p < 0,05 pero menos de la mitad confirmada: hay calor real entre lo agregado, mezclado con lo
   que la vara no confirma. No encender; un tercer intento con otra palanca pediría su propio preregistro.
7. **NO CUMPLE**: p ≥ 0,05 con poder. No encender. El informe dice el exceso mínimo detectable con las J reales.

Ninguna regla se ajusta después de ver resultados. Los 8 volcanes sin fuente se informan en una tabla descriptiva
(CONFIRMADA, FALSA y SIN DATO) que no vota, y su FALSA se lee como «sin fuente de alta temperatura visible», nunca
como «artefacto».

## 8. Planchón-Peteroa

Fue el único volcán con exceso NHI en el primer intento (4 de 12 contra 2 de 42, p 0,017; abierta en S204 y S205). Se
trata como **hipótesis secundaria pre-especificada** y **no entra al conjunto que vota** (para que su resultado previo no
arrastre el veredicto general):

- si Planchón-Peteroa no tiene fuente SWIR (§4.3) o no pasa su sensibilidad (§4.5): **SIN DATO para Planchón-Peteroa con
  esta vara**. La pregunta abierta sigue abierta y su siguiente paso sería otra vara (NHI con el cargador arreglado, u
  OVDAS), con su propio preregistro;
- si las pasa y tiene al menos 4 unidades S juzgadas: «confirma» con p < 0,05 y al menos la mitad confirmadas; si no,
  «no confirma». Un «confirma» habilita proponer a Nicolás el laboratorio sólo en Planchón-Peteroa, sin encender nada
  por sí solo;
- con menos de 4: SIN PODER.

Con el SWIR del mes (ningún píxel caliente en la región nula) lo esperado es SIN DATO; se declara antes.

## 9. Lo que no se mide (SIN DATO declarado antes)

- Calor de baja temperatura (lo que el piso A no ve), y la causa física de una FALSA (nieve, relieve, nube fina).
- Cordón Caulle (fuera desde D6) y el día (el laboratorio es sólo de noche).
- OVDAS: la tabla de episodios (D4) no existe; no entra a la vara.
- Landsat re-leído: se usa la capa tal como la publica `swir-diario.yml`; si en la ventana la capa Landsat se cae (las
  credenciales USGS viven sólo en Actions), queda sólo Sentinel 2 y se informa.
- La región nula aproxima la región sensible de la vía con un cuadrado de 5 km; la caja C13 de VIIRS 375 y la `def` de
  VIIRS 750 y MODIS difieren en menos de medio kilómetro de lado. Se declara la aproximación.

## 10. Qué no cambia

Nada en `pipeline/process_*.py`, `pipeline/store.py` ni `pipeline/profiles/mirova_equivalent.yaml` (A45). Ningún
perfil nuevo. Nada se escribe en `data/mirova_equivalent/` ni en ninguna carpeta publicada. El perfil `laboratorio`
sigue sin cron. Producción y el tablero no cambian.

## 11. Sello

- sha256 de `evaluar_swir.py` (fin de línea normalizado a LF): `466a5ed60de7211e5e5d6a226505cbd882d84cb547f5bfe04621faffee850c02`
- La prueba `test_sello_sha256_del_evaluador` lo compara. Cambiar el evaluador después del sello exige un anexo a este
  preregistro, commiteado antes de cualquier análisis.

## 12. Archivos

| archivo | qué |
|---|---|
| `evaluar_swir.py` | evaluador sellado: cargador arreglado, vara, nulo, prueba, controles y reglas |
| `poder_s220.py`, `poder_s220_salida.txt` | análisis de poder con marginales |
| `costo_s220.py`, `costo_s220_salida.txt` | costo medido en t11 y t12 y proyección de las tandas |
| `unir_s220.py` | unión de tandas con manifiesto |
| `mutar.py`, `mutar_salida.txt` | 6 mutaciones del evaluador, 6 muertas |
| `tests/test_lab_swir_segundo_intento_s220.py` | pruebas sintéticas, prueba roja del cargador y sello |
