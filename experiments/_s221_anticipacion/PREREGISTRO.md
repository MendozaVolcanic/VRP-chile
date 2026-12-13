# Preregistro: ¿un umbral más bajo ve la primera noche de un episodio antes que MIROVA? (S221)

Escrito antes de correr el analizador sobre los datos reales. Lo que se miró antes de sellar va en el §8.

## 1. Pregunta y por qué

Para una presentación sobre el perfil experimental: ¿podemos detectar una anomalía térmica de inicio o aumento de
actividad antes que MIROVA? Producción («la vía») replica el código de MIROVA, así que lo esperable en producción es
«la misma noche». Una ventaja sólo puede venir de (a) un umbral más bajo, (b) otra zona o (c) sumar noches. Toda
anticipación se informa con su costo: cuántas noches de falsa alarma daría el mismo umbral en tiempo tranquilo en el
mismo volcán (A98).

## 2. Datos (copias fijas, sólo lectura)

- `datos\` = copias de `origin/main` en el commit de `datos\COMMIT_ORIGIN_MAIN.txt`: `data/mirova/<V>.json`
  (tabla e imagen de MIROVA), `data/mirova_equivalent/<V>.json` (producción, todas las pasadas, también las de 0 MW),
  `data/guardia_k_viirs|modis/<V>.json` (guardia K, desde 2026-10-26 / 11-03), `volcanoes.yaml`,
  `pipeline/mirova_v750_codigo.py` (para leer qué es el margen; no se ejecuta).
- Laboratorio zona A real (s 3, piso 0,0025): brazo p250 del primer intento,
  `D:\vrp-trabajo\temporales\s203\lab_p250_completo\` (2026-02-15 a 2026-11-26, sólo noche). La prospectiva SWIR de
  S220 (tandas desde el 2026-11-27) NO se abre: su calendario lo prohíbe.
- Los 11 Tier A. La referencia de MIROVA empieza el 2026-01-10 (primera pasada «rutina» de la tabla).

## 3. Detectores (por noche; noche = fecha UTC menos 12 h; pasada nocturna = cenit solar > 90°)

| detector | señal en una noche | qué representa |
|---|---|---|
| MIROVA | registro nocturno de la tabla (`source` consolidado), VRP > 0 (VIIRS 375: > 0,05 MW, D-9), distancia ≤ `inner_radius_km` | la referencia |
| MIROVA+OCR | lo mismo sumando el OCR (sin geometría cuenta) | sensibilidad de la referencia |
| producción | pasada nocturna con `vrp_mw` > 0 y `final_hotspot_dist_km` ≤ inner | la vía publicada (reprocesada con el código de hoy) |
| guardia K | ídem en los records de vigilancia K (VIIRS y MODIS juntos) | detector anterior, piso C1 |
| laboratorio_p250 | ídem en el brazo p250 | zona A real |
| margen ≥ L, L = 1,0 / 0,8 / 0,6 | máximo nocturno de `diag_codigo_mirova.s1.celda_decisiva.margen` ≥ L | umbral más bajo emulado en el cráter |
| margen ≥ q95 / q99 | ídem con L = cuantil 95 / 99 del máximo nocturno en las noches tranquilas del volcán | umbral bajo calibrado a una tasa de falsas fija |
| apilado5 ≥ q99 | media de los máximos nocturnos de las últimas 5 noches con margen ≥ su cuantil 99 tranquilo | sumar noches |

El margen (código `celda_decisiva`, `mirova_v750_codigo.py:859`) es, en el 7 × 7 de celdas alrededor del cráter
(VIIRS 750: ±2,6 km; VIIRS 375: ±1,3 km; MODIS: ±3,5 km), el mayor de min(contraste NTI / umbral NTI, contraste ETI /
umbral ETI) de los dos pases: 1 = alerta en el cráter. El piso de la zona A del laboratorio (0,0025) contra el de
producción (0,003) equivale a un margen de 0,83 cuando manda el piso; por eso L = 0,8 imita al laboratorio. L = 1,0 es
el control: tiene que dar casi lo mismo que producción.

## 4. Episodios y ventanas

- Lista en `episodios.csv` (§7), con fecha independiente T0 (terreno, cámara, sismicidad, sobrevuelo o cambio de
  alerta; nunca una fecha que salga de satélite térmico). Se fija antes de correr y no se cambia después.
- Ventana de búsqueda: [T0 − 30, T0 + 60] noches. Línea base: [T0 − 90, T0 − 31].
- Si un detector tiene señal en más del 20 % de sus noches observadas de la línea base, para ese episodio es
  YA_ENCENDIDO (no hay «primera noche»). Si observó menos de la mitad de las noches de la ventana: SIN_COBERTURA.
- Primera noche: la primera con señal en la ventana. Primera sostenida: la primera n con ≥ 3 noches con señal en
  [n, n + 6].
- Episodio evaluable: MIROVA OK (no YA_ENCENDIDO, con cobertura) y con primera noche en la ventana, y producción OK.
- Anticipación de un detector = primera noche de MIROVA menos su primera noche (días); se informa la simple y la
  sostenida, y también ambas contra T0.

## 5. Costo: tiempo tranquilo en el mismo volcán

- Noche tranquila: desde el 2026-01-10 hasta la última noche de producción, observada por producción y por MIROVA,
  sin señal de MIROVA+OCR a ±15 noches, y fuera de [T0 − 90, T0 + 60] de los episodios de ese volcán.
- Por detector: noches con señal por 30 noches tranquilas observadas, y cúmulos sostenidos (noches con señal separadas
  por ≤ 7 noches, con ≥ 3 en 7) por 30 noches. λ = cúmulos sostenidos por noche tranquila.
- Probabilidad de azar de una anticipación: p = 1 − exp(−λ · G), G = noches observadas desde T0 − 30 hasta la noche
  anterior a la primera de MIROVA.

## 6. Veredicto (regla fija)

- Por episodio y detector: CREÍBLE si la anticipación sostenida es ≥ 1 noche y p < 0,10; ANTICIPA_PERO_AZAR si
  anticipa con p ≥ 0,10; NO_ANTICIPA si no; SIN_COSTO si no hay noches tranquilas observadas.
- **Detector primario: margen ≥ q99** (tasa de falsas fija al 1 % de las noches tranquilas). Los demás son
  descriptivos y no cambian la respuesta.
- Respuesta: NO_SE_PUEDE_SABER si hay menos de 3 episodios evaluables; NO si 0 CREÍBLE; SÍ si ≥ 2 CREÍBLE y al menos
  la mitad de los evaluables; DEPENDE en los demás casos.
- Control del instrumento (no cambia la respuesta, se informa): producción debe dar anticipación 0 contra MIROVA en la
  mayoría de los evaluables; margen ≥ 1,0 debe parecerse a producción. Si no, se dice y se busca por qué antes de leer.

## 7. Episodios (fijados el 2026-12-13, antes de correr; fuentes en `fuentes_episodios\EPISODIOS_FUENTES.md`)

Regla para T0: el primer indicio independiente de una manifestación en superficie del episodio (explosión, columna,
incandescencia vista en cámara, domo), según SERNAGEOMIN, SEGEMAR o prensa que cita a SERNAGEOMIN. Nunca una fecha
basada en anomalía térmica satelital. Sólo episodios con T0 desde el 2026-02-09, para que la ventana de búsqueda
([T0 − 30, T0 + 60]) caiga dentro de la referencia de MIROVA (desde el 2026-01-10).

| id | volcán | T0 | indicio | por qué entra |
|---|---|---|---|---|
| E1 | Nevados de Chillán | 2026-06-15 | 5 explosiones de ceniza, sube a Amarilla | reactivación con fecha de terreno |
| E2 | Nevados de Chillán | 2026-09-25 | incandescencia recurrente en cámaras | inicio de la fase efusiva (el 2026-09-18 el REAV dice que el satélite no veía nada destacable; el 09-29 las cámaras ven el cuerpo efusivo) |
| E3 | Villarrica | 2026-06-03 | incandescencia aislada en cámaras | aumento con fecha de cámara |
| E4 | Villarrica | 2026-08-16 | incandescencia intermitente en cámaras | aumento que lleva a Amarilla el 09-04 (el REAV cita MIROVA, pero la incandescencia es de cámara) |
| E5 | Láscar | 2026-02-09 | columna de más de 1000 m en cámara | episodio que lleva a Amarilla el 03-05 |
| C1 | Tupungatito | 2026-02-01 | enjambre de 230 sismos VT sin cambios en superficie | control: no debería haber calor nuevo |
| C2 | Puyehue-Cordón Caulle | 2026-01-07 | enjambre de 143 sismos VT, sólo sísmico | control (ventana parcialmente antes de la referencia) |

Fuera, con su motivo: Planchón-Peteroa 2025 (sin referencia de MIROVA en 2025); Isluga, Lastarria, Copahue, Llaima y
Chaitén (sin episodio con fecha independiente en la ventana); sismicidad de fines de febrero en Chillán (sin fecha
exacta); el «calentamiento satelital de febrero» de Villarrica que citaría GVP (circular y no verificado). E1/E2 y
E3/E4 se solapan: la regla YA_ENCENDIDO decide sola si el segundo tiene «primera noche».

Los controles C1 y C2 no votan: se informa si los umbrales bajos se encienden tras un enjambre sin superficie.

## 8. Lo que ya se sabía o se miró antes de sellar

- Esquema de los JSON, rangos de fechas y fracción de pasadas con margen por trimestre (95 a 100 %), sin mirar
  valores por noche.
- Las tres últimas pasadas de producción de Nevados de Chillán (2026-12-12, de día; una con 1,148 MW).
- Por los informes de S220: Chillán publica calor 31 de 31 noches entre el 2026-11-10 y el 12-10, con domo desde
  septiembre de 2026; Láscar, Isluga, Lastarria, Tupungatito, Planchón-Peteroa y Cordón Caulle publican calor débil en
  la mitad o más de las noches de esa ventana (o sea, varios estarán YA_ENCENDIDOS para MIROVA).
- Las tasas del laboratorio (24,77 % de noches negativas limpias con publicación contra 8,26 % de producción).

## 9. Código

`anticipacion.py` (sha256 abajo) y su prueba sintética `test_anticipacion.py` (pasa: rampa conocida, control
margen 1,0 = producción, falsa alarma corta no hace cúmulo sostenido).

## 10. Sello (2026-12-13, antes de correr sobre los datos reales)

Datos: `origin/main` en `fc2ceba20015a703eea31a680d2c5be6b6e5b0ce`. sha256:

```
8cdc1b81edbbb61a029a69d9b34d9bef63502ebd3b0271a275688fdd688190ee  anticipacion.py
801eaca3cb6cbf7c2249493f6e058a3c5376b5a53075454c2745ec5955703ac3  test_anticipacion.py
9bca8e6e0ba6822840acbba203add28a16911db0bf1bd5626dccdf514f322ee0  episodios.csv
9dd9865ad2f0b4d8b85a6233160eb81221d418c1b4745daefbb6266cae86fb9e  figura.py
```

Comando: `python -I anticipacion.py datos episodios.csv D:\vrp-trabajo\temporales\s203\lab_p250_completo salida`.
Todo cambio posterior a estos archivos se declara como enmienda con fecha y motivo, y la corrida sellada se conserva.
