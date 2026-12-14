# S223: VRP nocturna por área en Puyehue Cordón Caulle, con o sin alerta (método escrito antes de mirar el resultado)

Escrito el 2026-12-14 (UTC), con la descarga de diciembre en curso y sin haber calculado ninguna VRP por área. Lo que
cambie después de mirar los datos se agrega al final en «Cambios declarados», con la razón.

## Por qué

MIROVA y la vía publican un número por pasada, y sólo cuando algún píxel cruza el umbral. Un campo geotermal débil
casi nunca cruza el umbral, así que en lo publicado vale 0 casi todas las noches. Aquí se mide la radiancia en exceso
de cada área todas las noches, haya o no alerta, y se compara con la misma medida en áreas del flanco sin calor conocido
(el ruido). Lo que queda sobre ese ruido es calor que el sensor ve aunque ningún umbral lo marque.

## Datos

* VIIRS 375 m, banda I4 (3,74 µm), NOAA-20 (VJ102IMG/VJ103IMG v2.1) y NOAA-21 (VJ202IMG/VJ203IMG v2.1), pasadas
  nocturnas de CMR (`day_night_flag=night`). Suomi NPP no entra: CMR no devolvió gránulos VNP02IMG v2 ni v2.1 en el
  punto para diciembre (consulta del 2026-12-14).
* Recortes por lectura de rango (lector `v1_leer.py` de S220, sin modificar; recorte ±12 km alrededor de Las Sopas):
  hasta el 2026-11-30 los de `D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/recortes`, desde el
  2026-12-01 los bajados por `bajar_dic.py` a `D:/vrp-trabajo/temporales/s223/pcc_vrp_areas/recortes375_dic`.
* Noches 2026-11-13 a 2026-12-13 (noche local = hora UTC menos 12 h, como `particion.noche_de`). La noche del 13 al 14
  de diciembre sólo entra si sus pasadas ya están en LAADS al correr.

## Áreas (config/areas_laboratorio.yaml y volcanoes.yaml)

| Área | Centro | Radio |
|---|---|---|
| Cráter 2011-2012 | vent de volcanoes.yaml, -40.525499, -72.146137 | 2,2 km |
| El Azufral | -40.5456, -72.1710 | 0,85 km |
| Las Sopas | -40.4954, -72.1608 | 0,5 km |

Un píxel pertenece a un área si su centro geolocalizado (lat/lon del VJ103IMG) cae dentro del radio. Las tres áreas no
se superponen.

## Medida por pasada y área

VRP_área = Σ_píxeles del área 18,0 × 0,140625 km² × (L_I4 − L_fondo), en MW con L en W m⁻² sr⁻¹ µm⁻¹, el mismo
coeficiente y la misma A_pix de nadir fija que la vía (`COEF_VRP_V375` de `pipeline/mirova_v750_codigo.py`; CLAUDE.md,
Reglas científicas). Sin umbral de alerta: un exceso negativo es ruido y se guarda negativo.

* **Fondo.** Mediana de L_I4 en un anillo de R + 0,75 km a R + 3,0 km alrededor del área, sin: píxeles a menos de
  0,75 km del borde de cualquier calor conocido (las tres áreas, Los Venados, Trahuilco y los focos Dorsch4, Foco1 y
  Foco2 de `ciega2.py`), píxeles en agua (`frontend/agua/PuyehueCordonCaulle.geojson`) y sus vecinos inmediatos en la
  grilla del barrido, y píxeles calientes del anillo (L > mediana + 3 × 1,4826 × MAD, una iteración). POR QUÉ la
  mediana de un anillo: el fondo cambia con la altura, la nieve y la hora; un anillo pegado al área comparte casi todo
  eso, y la mediana no se mueve por unos pocos píxeles tibios (la colada 2011-2012, un foco no catalogado). El recorte
  de 3 MAD reemplaza la exclusión de «alertados por la vía»: los alertados de la vía no se guardan píxel a píxel por
  pasada en todos los records, y un píxel alertado es, por construcción, un píxel que sale de la distribución del
  fondo. Mínimo 15 píxeles en el anillo, si no la muestra es inválida.
* **Saturación (D38).** Muestra I4 con el bit 0b100 de `I04_quality_flags`: se lleva al techo 4,65933 W m⁻² sr⁻¹ µm⁻¹
  (como `enable_v375_saturadas_al_techo` en producción) y la muestra del área se marca saturada.
* **Cenit.** Se guarda el cenit del sensor en el centro de cada área. Con A_pix de nadir fija, a cenit alto un foco
  chico se diluye en un píxel más grande y la VRP sale baja (la vía tiene la misma convención).

## Por noche

Máximo entre las pasadas de la noche, como `experiments/_s221_series/series.py`. POR QUÉ: la nube y el cenit alto sólo
bajan el exceso medido, así que la mejor vista de la noche es la que más se acerca al calor real. El máximo también
sube el ruido; por eso el piso se calcula con el mismo máximo sobre los controles. La mediana entre pasadas va en el
CSV por pasada para quien la quiera.

## Piso de ruido (A110)

Áreas de control del mismo radio que cada área, con centro en una malla fija de 1 km, aceptadas si cumplen, todo antes
de mirar los datos: el disco completo y su anillo caben a menos de 10 km de Las Sopas (cobertura segura del recorte);
el borde del disco queda a 1,5 km o más del borde de todo calor conocido; ningún punto de la malla del disco cae en
agua. Se miden igual que las áreas (mismo fondo, mismo máximo por noche). Piso = percentil 95 de los valores nocturnos
de todos los controles de ese radio en el mes; «sobre el ruido» = noche del área sobre ese piso. Cuántos controles
salen por radio depende sólo de la geometría y se informa. Si un radio queda con menos de 3 controles, se dice y el
piso de ese radio se toma con los que haya, marcado como débil.

## Nubes

Nubosidad total ERA5 (Open-Meteo, `models=era5`, celda -40,5, -72,25, la misma de `experiments/_s221_series/era5`) a
la hora redondeada de cada pasada. Noche «probablemente nublada» si todas sus pasadas tienen ≥ 80 % (NUBE_PCT de
series.py). ERA5 llega con unos 5 días de atraso: las últimas noches quedan «sin dato de nubosidad».

## Control de sentido

La serie del cráter se compara por noche con la VRP VIIRS 375 nocturna que publicó la vía (máximo por noche de
`data/mirova_equivalent/PuyehueCordonCaulle.json`, origin/main) y con MIROVA VIIRS 375 (consolidado + OCR del
snapshot de Mirova-v1). Se espera: cuando la vía o MIROVA alertan, el cráter está sobre el ruido y en el mismo orden de
magnitud (el cráter suma también los píxeles bajo el umbral, así que puede salir algo mayor).

## Cambios declarados

1. **Cobertura de los controles: 12 km y no 10 km, con chequeo por pasada** (antes de mirar ninguna VRP; sólo
   geometría). Con 10 km la malla deja 3 controles del radio del cráter (2,2 km), 41 de 0,85 km y 60 de 0,5 km; con
   12 km, 22, 105 y 127. El recorte cubre al menos 10,0 km alrededor de Las Sopas en todas las pasadas del mes y al
   menos 16,4 km en el 95 % (medido sobre los 81 recortes en disco al momento). Para no meter discos a medio cubrir,
   cada pasada mide un control sólo si su centro más R + 3 km queda dentro del radio cubierto por esa pasada (la menor
   distancia de Las Sopas al borde del recorte).
2. **Segunda medida: exceso I4 sin el calentamiento parejo (`vrp_corr_mw`), declarada después de ver la primera
   corrida.** En las noches despejadas el disco del cráter entero sale unos 3,5 K más tibio que su anillo en I4 y
   también en I5 (`diag_crater.py`), y ese desnivel parejo de 100 píxeles aporta cerca del 80 % de la suma; sólo los 5
   píxeles más calientes son el foco que alertan la vía y MIROVA. El método de Wooster es para focos calientes
   subpíxel, no para un suelo 3 K más tibio (calor residual del campo de lava o inercia térmica de la roca desnuda: una
   imagen nocturna no los separa). La segunda medida suma L4 − B(3,74 µm; T_I5 + desfase) − su mediana en el mismo
   anillo, con desfase = mediana de T_I4 − T_I5 en el anillo: un calentamiento parejo sube I4 e I5 juntos y se cancela,
   un foco subpíxel sube I4 mucho más que I5 y queda. La primera versión usaba B(T_I5) sin desfase; se cambió antes de
   escribir el informe porque la curvatura de Planck le da exceso artificial a un área más fría que su anillo (Las
   Sopas) y se lo quita a una más tibia (el cráter). Se informan las dos medidas; la preregistrada no se retira.
3. **Apilado del mes (`apilado.py`), declarado después de ver la primera corrida.** Los dos campos quedaron casi todas
   las noches dentro del ruido de una noche, como se espera de un calor débil. Un calor persistente se busca
   promediando las pasadas: se compara la media mensual de cada área con las medias de sus controles (mismo radio,
   mismo cálculo), con todas las pasadas y sólo con cenit < 40°.
4. **Control de sentido sólo con alertas del cráter (corrección después de la primera corrida).** La noche del 03-12
   MIROVA publicó 2,49 MW a 27,8 km del centro de su grilla, lejos de las tres áreas, y la vía alertó esa pasada. Se
   comparan con el cráter sólo las alertas ubicadas en él: en la vía, posición radiante (`final_hotspot_lat/lon`) a
   ≤ 2,95 km del vent (R + 0,75 km); en MIROVA, `Distancia_km` ≤ 10 km (mide desde el centro de su grilla, -40,59,
   -72,12; el cráter queda a ~7,6 km y su borde a ~9,8 km) o sin distancia (filas OCR).
   **4b.** Tras el verificador: una alerta de MIROVA tampoco cuenta como del cráter si la vía, en esa misma pasada
   (mismo minuto UTC), alertó sólo fuera del cráter (caso de la noche del 20-11: MIROVA a 5,87 km de su centro, la vía
   a 10,6 km del vent).
5. **Cielo según la propia imagen y no ERA5 (después del verificador limpio).** El verificador mostró que ERA5 (celda
   de 0,25°) marca nubladas noches cuya escena es tan tibia y con tanto relieve como las despejadas (11-26, 11-28,
   11-30), y que el código usaba el pronóstico de Open-Meteo para las noches sin ERA5 sin haberlo declarado. Regla
   nueva, fijada al ver su tabla por pasada: una pasada es «despejada» si sobre la escena a ≤ 12 km de Las Sopas, sin
   agua, la mediana de T_I4 − T_I5 está entre −1 y +1 K (la nube alta de noche da I4 − I5 de +2 a +17 K; una capa baja,
   negativo) y el desvío de T_I5 es ≥ 2,5 K (de noche despejada el relieve deja ±8 K; una capa de nubes lo borra). La
   noche es despejada si alguna pasada lo es. ERA5 y el pronóstico quedan en columnas aparte (`nubes_era5`), sin uso
   en las figuras.
6. **Tres meses (pedido de ampliación).** Mismo método, mismas áreas y mismos controles, noches del 2026-09-13 al
   2026-12-13 (`VRP_NOCHE_INI`, `VRP_NOCHE_FIN`). Septiembre a noviembre usan los recortes de S220, ya en disco; el piso
   P95 se toma sobre los tres meses. Las figuras del último mes se rehicieron con los cambios 4b y 5.
7. **VIIRS 750 y MODIS (pedido de ampliación, escrito antes de medirlos).** Mismas áreas y misma suma, con el
   coeficiente y la A_pix de nadir de la vía para cada sensor (`COEF_VRP_V750` = 19,7 × 0,5625 km², M13 a 4,05 µm y M15
   a 10,763 µm; `COEF_VRP_MODIS` = 18,9 × 1 km², banda 22 a 3,959 µm, la 21 donde la 22 satura con 65533, D21 y A37, y
   la 31 a 11,03 µm). El margen del anillo, la exclusión alrededor del calor conocido y la separación de los controles
   crecen con el píxel: 2 píxeles de nadir (V375 0,75 km, como antes; V750 1,5 km; MODIS 2 km), con un anillo de
   2,25 km de ancho; cobertura de los controles 12 km en V750 (mismo lector y recorte que V375) y 15 km en MODIS
   (recorte de ±16 km). Recortes: V750 con el lector por rango de S220 (`lectores/v1_leer_750.py`); MODIS con
   `bajar_modis.py` (gránulo entero, recortado y borrado). Nubes: la etiqueta de la noche se toma de VIIRS 375 (la regla
   usa I4 − I5; en M13, al borde de la banda del CO₂, ese desfase no es 0). Para V750 es el mismo instrumento y la misma
   pasada; para MODIS es la misma noche a otra hora (Terra ~01 a 03 UTC, Aqua ~06 a 09 UTC), una aproximación.
   Resolución, dicho antes de mirar: con MODIS (1 km) Las Sopas (0,8 km²) no se resuelve, porque cae en 0 o 1 píxel por
   pasada, y El Azufral no se separa del cráter, cuyos bordes quedan a 0,02 km. Se miden igual, pero las figuras las
   muestran en gris, con la nota, y no se interpretan. Con V750, Las Sopas cae en 1 o 2 píxeles y El Azufral puede
   recibir calor del borde del cráter.
8. **Después del segundo verificador (VIIRS 750 y MODIS).** En MODIS se usa la banda 21 donde la 22 no tiene valor
   válido, como `merge_mir_bands` de la vía, y no sólo con DN 65533 (en los 152 recortes no cambia ningún valor). Las
   figuras dan el anillo de cada sensor, marcan en gris también en el apilado las áreas que el sensor no resuelve,
   cuentan los discos de control que no se tocan para cada sensor, y la de tres sensores advierte que los MW no se
   comparan entre sensores. La prueba de la hora de la noche queda sin conclusión: la diferencia Terra contra Aqua
   mezcla la hora con el sensor.
