# Tres reglas de VIIRS 375 contra MIROVA, en pasadas no usadas. Preregistro, S249, 2026-12-29

Escrito antes de bajar un solo gránulo de esta cohorte. No cambia producción. Rama de prueba, no se mergea.

## Por qué

En 655 pasadas ya vistas, la imagen que arma MIROVA es la nuestra celda por celda, y aun así 13 % de sus alertas de NOAA-20 y NOAA-21 no nos daban su cifra. Tres reglas lo explicaban casi todo.
Se hallaron mirando esas pasadas, así que falta juzgarlas en otras.

## Las reglas, congeladas (`reglas.py`)

1. **techo.** Un foco de lava llena el canal de 3,74 um y el valor se pone a mano. Candidato: la radiancia de 367 K con la Planck del código de MIROVA, 4,54325 W m-2 sr-1 um-1. Hoy: 4,65933.
2. **caja.** Cerca del cráter MIROVA mira con más sensibilidad. Candidato: 14 x 14 celdas centradas en (X0, Y0), filas y columnas 60 a 73 de la grilla de 134 (la caja de 7 x 7 de VIIRS 750 en los mismos metros). Hoy: 13 x 13 en el cráter. No se
   aplica en Cordón Caulle ni en Tupungatito, que siguen como hoy. Chaitén la lleva, pero no entra en la decisión de la caja.
3. **dia.** De día el suelo asoleado es desparejo. Candidato: 20 desviaciones fuera de la caja sensible y 15 dentro. Hoy: 15 en todas partes. Los demás números no cambian.

Nada se ajusta después de ver los datos. Si una regla falla, no se prueba otra cifra en esta misma cohorte.

## Cohorte (`objetivos.json`, `poblacion.json`, `conteos.txt`; semilla 249)

**Grupo A, del 1-mar al 28-dic de 2026.** Pasadas VIIRS 375 de los 11 volcanes en la tabla de MIROVA que no están en la cohorte de S247.
- Con calor: todas las que traen potencia, cercanas o lejanas. No es una muestra.
- Quietas (MIROVA en 0): 600 de noche y 600 de día al azar, de 5.449 y 6.357 de NOAA; más 60 y 60 de Suomi NPP.

*Cuántas quietas hacen falta.* Si de 600 no se enciende ninguna nueva, el total que se encendería es menor que 0,5 % con 95 % de confianza; con una, 0,79 %; con dos, 1,05 %. El tope es 1 %, o sea a lo más una nueva por turno.
Cada quieta pesa total dividido por muestra.

**Grupo B, 2024 y 2025.** Contra el archivo público de MIROVA (OSF v2.5), que trae celdas, radiancia y fondo de cada detección, pero no las pasadas en cero. Todas las de 15 MW o más, las saturadas y las diurnas; de NOAA-20 de noche, todas las de Chillán,
160 de los otros volcanes con la caja al centro y 40 de Caulle y Chaitén; 30 de Suomi NPP; 100 pasadas nuestras sin fila en el archivo.

**Límite que ya se sabe: hay pocas saturadas.** La cohorte anterior se llevó casi todas las de Chillán. En A quedan tres con calor de NOAA que sepamos, y en B, cuatro candidatas de NOAA-20.
Si no alcanzan, el techo queda SIN DATO y se repite la misma regla con las pasadas posteriores al 28-dic: Chillán satura cerca de una vez cada dos días.

## Definiciones

Calza: a 1 % o a 0,01 MW de MIROVA (0,0101 por el redondeo). Gana: calza con la candidata y no con la referencia. Pierde: al revés. Encendida: potencia mayor que 0 en cualquier parte de la grilla con MIROVA en 0.
Cada regla se decide con las otras dos ya puestas (referencia: las otras dos; candidata: las tres), porque una pieza correcta puede no lucir sola. También se informa sola contra lo de hoy. Deciden sólo NOAA-20 y NOAA-21.

## Condiciones previas

- Bajado 95 % o más de los objetivos de cada grupo.
- El brazo `hoy` repite la vía de producción (0,002 MW) en 99 % de una de cada diez pasadas.
- Si algo de esto falla, no se lee nada más.

## Regla de decisión

Para todas: (i) los calces suben; (ii) ninguna alerta de MIROVA de 1 MW o más que se veía se pierde; (iii) las quietas encendidas, llevadas al total, no aumentan, y la cota de las nuevas queda bajo 1 % en cada turno.

| Regla | Dónde | CUMPLE además si | SIN DATO si |
|---|---|---|---|
| techo | NOAA con muestra saturada | gana 3 o más y no pierde ninguna; o prueba de signos p < 0,05 | cambian de calce menos de 3 |
| caja | NOAA de noche, 8 volcanes con la caja al centro | p < 0,05, y sin Chillán gana al menos lo que pierde | menos de 6 |
| dia | NOAA de día, 11 volcanes; cuentan alertas y quietas | p < 0,05, y fuera de Chillán, sólo con alertas, gana al menos lo que pierde | menos de 6 |
| tres juntas | NOAA, noche y día, 11 volcanes | p < 0,01 | menos de 6 |

También es SIN DATO si no se enciende ninguna quieta nueva pero se midieron tan pocas que la cota no baja de 1 %.

NO CUMPLE: pierde más de lo que gana, se pierde una de 1 MW o más, aumentan las quietas encendidas, o no llega al p pedido. Por qué bastan 3 en el techo: acertar a 1 % por azar cuando la cifra se movió es poco probable, y tres seguidas más.

**Se adopta una regla sólo si CUMPLE ella.** Si las tres juntas CUMPLEN y una queda SIN DATO, esa se presenta aparte, sin darla por probada.

**2024 y 2025.** Techo y caja con los mismos conteos, contra el archivo. Las quietas no se pueden juzgar ahí. Si no CUMPLE o queda SIN DATO, esa regla no se aplica a la historia anterior a marzo de 2026. La de día queda sin probar en esos años: el
archivo casi no trae detecciones diurnas de Chile.

## Se informa y no decide

- Cordón Caulle con una caja de 21 x 21 desde la fila 44 y la columna 56, y Chaitén con una de 18 x 18 centrada en (X0, Y0): ajustadas mirando la cohorte anterior.
- Suomi NPP: MIROVA parece usar otra versión de la posición.
- Las pasadas que MIROVA no midió en 375 (cero en todos los volcanes y calor en 750), por ángulo de mira y por turno, y cada pasada que se pierda, con nombre y hora.
