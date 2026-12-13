# Búsqueda ciega v2 de calor persistente débil: preregistro (S221)

Escrito el 2026-12-13 antes de bajar, leer o calcular nada de VIIRS de Lastarria y Copahue. Línea aprobada por
Nicolás el 2026-12-12 (vía la coordinadora S221). Lo único visto antes de escribir esto es el piloto v1 en Cordón
Caulle (`D:\vrp-trabajo\temporales\s221\areas\busqueda_ciega\`) y su veredicto (`...\verificador\VEREDICTO.md`).
Todo cambio posterior a estas reglas va abajo, en «Cambios posteriores», con fecha y motivo, y la lectura lo dice.

## 0. Por qué un v2 y qué cambia

El v1 apilaba la diferencia BT(I04) menos BT(I05) de cada celda contra celdas de su misma altura y pedía que se
repitiera en noches pares e impares. Falló por tres razones medidas por su verificador:

1. Un sesgo de terreno persistente replica igual en cualquier partición de noches (correlación 0,87 en el nulo), así
   que la «replicación» no controla nada y la tasa de falsos real fue ~0,3 % de las celdas, no 2,5 × 10⁻⁵.
2. Las Sopas (+0,77 K) y El Azufral (+0,67 K) quedaron dentro de la cola del nulo (máximo +0,74 K).
3. Exclusiones no escritas (celdas con menos de 20 controles: la cumbre del Puyehue quedó fuera) y un control
   secundario que por construcción no podía rechazar nada.

El fenómeno que distingue un campo geotermal de un contraste de superficie (pistas sacadas del piloto; por eso se
validan aquí en volcanes no vistos):

- **Dos bandas.** Un foco chico y caliente dentro del píxel sube mucho la radiancia a 3,7 µm (I04) y algo la de
  11 µm (I05): suben las dos BT, I04 más que I05. En el piloto: Las Sopas +1,68 K en I04 y +0,80 K en I05; cráter
  2011 +5,1 y +3,2. Una superficie de distinta emisividad o mezcla de roca y cubierta sube I04 con I05 igual o más
  fría (las tres celdas nulas más altas: I05 de -0,28 a -0,02 K). Un calentamiento parejo de la superficie (roca de
  más inercia térmica, dosel) sube las dos casi igual, y la diferencia I04 menos I05 queda cerca de cero.
- **Dilución con el cenit.** El píxel de VIIRS crece hacia el borde del barrido; un foco chico pesa menos en un píxel
  grande. En el piloto Las Sopas da +0,99 K con cenit ≤ 40° y +0,63 K sobre 40°; el cráter +2,48 y +1,33; el sitio
  falso del Puyehue queda plano (+0,77 y +0,72).
- **Controles igualados por terreno.** El v1 igualaba sólo la altura; el sesgo de terreno sigue a la pendiente, la
  orientación y la cobertura (rugosidad 0,25, pendiente 0,21 de correlación con el exceso en el nulo).

## 1. Datos

- **Volcanes:** Lastarria y Copahue, que el método no ha visto. Grilla VIIRS 375 de la vía completa (134 × 134
  celdas de 375 m, ±25 km del centro de `grillas_mirova.yaml`), con `grilla_del_volcan(nombre, paso_m=375)`,
  `remuestrear_grilla` y `radiancia_a_temperatura` de la copia de `pipeline/mirova_v750_codigo.py` en
  `D:\vrp-trabajo\temporales\s220\senal_persistente\datos\` (la misma que usaron v3 y el v1).
- **Pasadas:** VIIRS 375 nocturnas de NOAA-20 (VJ102IMG/VJ103IMG v2.1) y NOAA-21 (VJ202IMG/VJ203IMG v2.1), I04 e I05,
  leídas por rango con `leer()` de `...\sopas_viirs\v1_leer.py` sin modificarlo (`PT` = centro de la grilla,
  `SEMI_KM` = 25,5). Lastarria se baja en este computador; Copahue en GitHub Actions con el mismo lector (copia
  textual, sólo cambia de dónde lee el token), en una rama de corrida que no va a main.
- **Ventana: noches locales del 2025-12-15 al 2026-05-31** (noche = hora UTC menos 12 h), verano y otoño, la misma del
  piloto. No se mira otra ventana.
- **Terreno:** Copernicus GLO-30 (AWS abierto), altura media de cada celda de 375 m con 5 × 5 puntos cada 75 m (como
  `v2_dem.py`). Pendiente y orientación con `np.gradient` de esa altura a 375 m (filas de norte a sur, como el v1,
  cuyo cálculo verificó el verificador).
- **Agua:** polígonos JRC de `frontend/agua/<Volcan>.geojson` de `origin/main`. **Bosque:** polígonos de
  `D:\vrp-trabajo\temporales\s221\areas\vegetacion\<Volcan>.geojson` (WorldCover, ≥ 50 % de árboles por celda).

## 2. Calor conocido (se usa para controles, nulo y controles positivos)

| Volcán | Punto | Radio de calor conocido | Fuente |
|---|---|---|---|
| Lastarria | Cráter (punto de `volcanoes.yaml`, -25,168, -68,507) | 3 km (radio interno de MIROVA) | `volcanoes.yaml` |
| Lastarria | Campo fumarólico 1 (-25,1548, -68,5215) y puntos T1 a T4 del inventario | 0,4 km | Inostroza et al. 2023; aprobación §3 |
| Lastarria | Celda persistente sin fuente (-25,160, -68,515) | 0,4 km | aprobación §4 (observación) |
| Copahue | Cráter (-37,856, -71,183) | 4 km (radio interno de MIROVA) | `volcanoes.yaml` |
| Copahue | Termas de Copahue (-37,8205, -71,0977) | 0,45 km | Chiodini et al. 2015 |
| Copahue | Las Máquinas (-37,8344, -71,0842) | 0,35 km | ídem |
| Copahue | Las Maquinitas I y II (-37,8195, -71,0888) | 0,25 km | ídem |
| Copahue | Anfiteatro (-37,8183, -71,1142) | 0,3 km | ídem |
| Copahue | Chancho-Co, dos estimaciones (-37,828, -71,159) y (-37,822, -71,146), sin coordenada publicada | 1 km | inventario centro (estimación, incertidumbre ~1 km) |
| Copahue | Callaqui (-37,93, -71,45), en el borde de la grilla | 3 km | `volcanoes.yaml` |

Sólo cuenta como «calor conocido» lo de esta tabla. Nada más se excluye ni se marca como conocido.

## 3. Estadístico

Por pasada p y por celda c, con BT4 = BT(I04), BT5 = BT(I05) y X = BT4 menos BT5 en la grilla:

- d4(c,p), d5(c,p), dX(c,p) = valor de la celda menos la mediana del mismo valor en sus controles válidos.
- **Nube** (igual que el v1): un control vale si su BT5 no está más de 8 K bajo la mediana de BT5 de los controles de c;
  la celda vale en esa pasada si su BT5 cumple lo mismo y vale la mitad o más de sus controles.
- **Cenit de la celda:** `sensor_zenith` del recorte interpolado a la grilla con `remuestrear_grilla` (no la mediana del
  recorte, como el v1).
- Apilado sobre las pasadas válidas de la ventana: m4(c), m5(c), mX(c) (medias), y mX_baja(c), mX_alta(c) (media de
  dX en las pasadas con cenit de la celda ≤ 40° y > 40°).
- **Estadístico principal: S(c) = mín(mX(c), m5(c)).** Es grande sólo si suben las dos bandas y la diferencia: un
  contraste de superficie (m5 ≤ 0) da S ≤ 0; un calentamiento parejo (mX ≈ 0) da S ≈ 0.
- **Dilución:** R(c) = mX_baja(c) menos mX_alta(c).

## 4. Controles de cada celda

Celdas que cumplen todo, por niveles; se usa el primer nivel con 20 o más controles:

| Nivel | Distancia a c | Altura | Pendiente | Orientación (sólo si la pendiente de c es ≥ 5°) |
|---|---|---|---|---|
| 1 | 4 a 12 km | ±100 m | ±5° | ±45° |
| 2 | 4 a 16 km | ±200 m | ±8° | ±67,5° |
| 3 | 3 a 20 km | ±300 m | ±12° | ±90° |
| 4 | 3 a 25 km | ±500 m | ±15° | sin condición |

En todos los niveles, además: misma clase de cobertura que c (bosque o no bosque), fuera del agua con margen (§5),
dentro de la grilla, a 1,5 km o más de todo punto de calor conocido más su radio, y a (radio del cráter + 1 km) o más
del cráter. Si una celda tiene más de 300 controles, se usa una submuestra aleatoria de 300 con semilla fija (2026),
por costo de cálculo. **Si al nivel 4 no llega a 20 controles, la celda queda «sin controles»: no se excluye en
silencio; se cuenta, se guarda y se dibuja en el mapa, y si es un control positivo, ese control cuenta como NO
evaluable (falla).** El nivel de cada celda se guarda y la tasa de falsos se informa también por nivel.

## 5. Celdas analizables, conjunto nulo y región de prueba

- **Analizable:** celda con controles (§4), con 60 o más pasadas válidas y 20 o más en cada grupo de cenit. Las que no
  llegan quedan «pocas pasadas»: se cuentan, se guardan y se dibujan; un control positivo ahí cuenta como NO evaluable.
- **Agua:** celda cuyo centro cae en un polígono JRC; **margen:** dilatación 8-conexa de 2 celdas (≥ 750 m). Las celdas
  de agua no son candidatas ni nulas; las del margen no son nulas.
- **Conjunto nulo (zona de búsqueda):** celdas analizables a 3 km o más de todo calor conocido (punto más su radio),
  a (radio del cráter + 3 km) o más del cráter y fuera de agua y margen. Es donde no esperamos nada, y a la vez es
  donde estaría un campo que nadie nombró: un sitio candidato en el nulo es falso o desconocido, y eso sólo lo puede
  juzgar el geólogo con la imagen.
- **Región de prueba:** analizables que no son nulas ni agua (alrededor del calor conocido).

## 6. Umbral y tasa de falsos (medida, no supuesta)

- **Umbral T** por volcán desde el cuerpo del nulo, no desde su cola: T = mediana(S_nulo) + z × 1,4826 × MAD(S_nulo),
  con z tal que una normal con esa media y desvío daría 0,1 celdas por encima de T en todo el nulo:
  z = Φ⁻¹(1 − 0,1 / N_nulo). Así T no depende de las pocas celdas extremas, y el número de celdas nulas sobre T es una
  medición y no sale fijado por construcción (en el v1 el percentil 99,5 fijaba el 0,5 %).
- **Criterio de candidata:** K1: S(c) > T; K2: R(c) > 0; K3: el centro no es agua. Las candidatas 8-conexas forman un
  sitio, ubicado en su celda de mayor S.
- **Tasa de falsos medida:** número de celdas y de sitios candidatos dentro del nulo, y su densidad (sitios por
  1.000 km² de nulo). Es una cota superior de los falsos (algunos podrían ser campos desconocidos). El esperado si el
  cuerpo del nulo describiera también su cola sería 0,1 celdas. **Falsos esperados en la región de prueba** =
  densidad medida × área de la región de prueba.
- Comparación (no decide): el mismo conteo con el estadístico del v1 (mX sólo, umbral por el mismo método), para medir
  qué aporta pedir las dos bandas y la dilución.

## 7. Controles positivos y criterio de éxito

Un campo «sale» si alguna celda de su vecindario 3 × 3 (la celda del punto y sus 8 vecinas) es candidata.

- **Lastarria, campo fumarólico 1** (-25,1548, -68,5215). Control fácil: tiene 690 píxeles alertados publicados en
  406 noches; si el método no lo ve, no sirve.
- **Copahue, Las Máquinas** (-37,8344, -71,0842) **y Termas de Copahue** (-37,8205, -71,0977). Prueba exigente: sin
  alertas publicadas (Las Máquinas 2 píxeles en 1 noche), que es la clase de calor que se quiere encontrar. Ojo: en
  Termas de Copahue está el pueblo y el complejo termal, abiertos en verano; si sale sólo Termas, la lectura dice que
  no se puede separar del calor del pueblo.
- Se informan sin decidir: cráter de Lastarria, la celda persistente sin fuente de Lastarria, Las Maquinitas,
  Anfiteatro y el cráter de Copahue.
- Para cada control se informa además su S, R, m4, m5, cuántas celdas nulas tienen S mayor o igual (posición dentro
  o sobre la cola del nulo) y si supera al máximo del nulo.

**Éxito del método (todas):**

1. Sale el campo 1 de Lastarria.
2. Sale Las Máquinas o Termas de Copahue (si sólo Termas, éxito con la reserva del pueblo).
3. En cada volcán, 2 o menos sitios candidatos en el nulo. Con 3 o más, el método no está validado para ir a ciegas en
   ese terreno, aunque el geólogo pueda encontrar algo en el mapa.

**Lectura si falla:** si no sale el campo 1, el método no ve ni un campo que MIROVA ya alerta y la línea se cierra con
el resultado negativo documentado. Si sale el campo 1 y no Copahue, el método sólo ve calor que ya supera el umbral
de detección, que no es lo que se busca; se recomienda cerrar o, a lo más, una sola prueba más con otra ventana,
escrita antes. Si fallan los falsos (punto 3), se informan los sitios del nulo como «indistinguibles de la tasa de
falsos» con su mapa, y no se escala. Nada de esto se arregla cambiando reglas después de mirar.

## 8. Marcas por sitio (se informan, no excluyen)

Bosque, agua a menos de 750 m, pendiente media > 25°, ladera al norte (orientación de 315° a 45°, pendiente > 5°) o al
oeste (225° a 315°, sol de tarde), nivel de controles, número de controles, pasadas válidas, m4, m5, mX, S, R, mX en
NOAA-20 y NOAA-21 por separado, y distancia al calor conocido más cercano. Las candidatas en el nulo van en un mapa
sobre imagen satelital para el geólogo.

## 9. Costo

Bytes leídos por pasada, segundos por pasada y MB en disco por pasada, en este computador (Lastarria) y en Actions
(Copahue), sacados de los registros de cada corrida. Proyección a los 11 Tier A.

## 10. Reglas de proceso

- El analizador (`ciega2.py`) se prueba antes sólo sobre los recortes de Cordón Caulle (ya vistos, ±12 km): sirve para
  encontrar errores de código, no es evidencia. Si esa prueba obliga a cambiar algo, se anota abajo antes de correr en
  Lastarria o Copahue.
- Antes de la primera corrida en Lastarria o Copahue se anota aquí el sha256 de `ciega2.py`. La corrida guarda el
  sha256 del archivo que corrió; deben coincidir.
- La lectura contra este preregistro la hace un verificador limpio (otro modelo) que ve este archivo, el código y las
  salidas, y no mi conclusión.
- Números sólo de scripts, con su salida guardada al lado.

## Cambios posteriores

Anotados el 2026-12-13, antes de correr el analizador en Lastarria o Copahue (sólo se había corrido la prueba de
código en Cordón Caulle):

1. **Nube, denominador.** «Vale la mitad o más de sus controles» se cuenta sobre los controles que tienen dato en esa
   pasada (un control fuera del barrido o del recorte no es nube), y se exige además que haya 10 o más controles con
   dato. Motivo: con la grilla completa algunas celdas quedan cerca del borde del barrido en ciertas pasadas; sin esto
   un hueco de cobertura se leería como nube y descartaría la celda.
2. **Sitio en el nulo** = sitio con al menos una celda en el nulo (lo más estricto para contar falsos).
3. **Lector en Actions:** `lector_rango.py` es `v1_leer.py` con dos cambios sólo en comentarios (sin cambio de
   lógica: se quita la línea del origen del punto de Las Sopas y la ruta local del token pasa a `~/.earthdata_token`); el token se escribe en `~/.earthdata_token` desde el secreto `EARTHDATA_TOKEN`, así que no cambia de dónde
   lo lee el lector.
4. **sha256 del analizador fijado: `cdae38a1a331d1790fd92a8a812709f11fba892c8a3d7268985147f1a3bafa43`** (`ciega2.py`,
   2026-12-13 ~04:15 UTC). Respecto de la versión de la prueba de código en Cordón Caulle (sha `bbf2035e...`, salida
   guardada como `prueba1_ciega2_PuyehueCordonCaulle_*`), sólo cambió el filtro de avisos de NumPy (obsoleto en
   NumPy 2.4) por `warnings.catch_warnings`; ninguna regla ni cálculo. La prueba se repite con el archivo fijado.
5. **Descargador:** `bajar.py` pasa de 4 hilos a 4 procesos (h5py serializa las lecturas entre hilos: 10 pasadas en
   12 min). No cambia qué se baja ni cómo se lee.
6. Hecho, no regla: Lastarria tiene 410 pasadas nocturnas pareadas en la ventana (no ~504 como Cordón Caulle).
