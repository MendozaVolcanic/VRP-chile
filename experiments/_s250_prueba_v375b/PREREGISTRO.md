# Piso de día y cajas propias en VIIRS 375, en pasadas no usadas. Preregistro, S250, 2026-12-29

Escrito antes de bajar un gránulo y antes de leer la prueba de S249 (run 52431964326), con la que comparte parte de las pasadas. No cambia producción. Rama de prueba, no se mergea.

## Por qué

Con las tres reglas de S249 quedaban sin explicar varias tardes de Nevados de Chillán y algunas alertas de Cordón Caulle y Chaitén. Mirando esas pasadas ya usadas aparecieron tres reglas más, que ahí dan 392 de 396 alertas (S249 daba 382).
Se hallaron mirando, después de unas 300 variantes: falta juzgarlas en otras.

## Las reglas, congeladas (`reglas_b.py`)

Las tres de S249 están puestas en todos los brazos salvo «hoy».

1. **Piso de día.** De día una celda tiene que destacar un número de desviaciones de la escena, con un mínimo fijo. En una tarde despejada manda el mínimo. Candidato: 0,04 en los dos contrastes (NTI y ETI), cerca y lejos. Hoy: 0,02. De noche no cambia nada.
2. **Caja de 7 km en Chaitén y Copahue.** Son sensibles las celdas con centro entre -3,5 y +3,5 km de (X0, Y0), en vez de 2,5. En Copahue no hay ningún caso previo en este sensor: la idea viene de MODIS.
3. **Caja de Cordón Caulle.** La central de 5 km más un rectángulo en el cráter de 2011: x de -4000 a -250 m, y de +5000 a +8750 m. El borde norte, entre 8000 y 8750, no se distinguía.

Nada se ajusta después de ver los datos.

## Cohorte (`objetivos.json`, `conteos.txt`, semilla 250)

Sólo NOAA-20 y NOAA-21, ninguna de la cohorte de S247. Con calor: todas las diurnas de los 11 volcanes y todas las de los tres volcanes con caja propia que están en la cohorte de S249. Quietas nuevas: por volcán, 340 noches y 110 días en que MIROVA dejó en 0 a ese volcán;
se prefieren las horas que sirven para dos o tres volcanes, para bajar menos. De 2024 y 2025, las alertas de los tres volcanes que S249 ya había sorteado.
**No se bajan las diurnas quietas de los otros ocho:** subir un piso no enciende una escena apagada salvo por un efecto de segundo orden de la segunda pasada. Las 600 de la prueba de S249 que salieron encendidas tienen recorte guardado y se informan aparte.

## Definiciones

Da la cifra: a 1 % o a 0,01 MW. Acierta: da la cifra si MIROVA vio calor, o queda en 0 si MIROVA dejó 0. Gana y pierde: cambia el acierto. Nueva: quieta que se enciende. Cada regla se decide con las otras puestas.
Se informa además si calza la distancia de MIROVA (la celda alertada más lejana del centro). Las pasadas que MIROVA no midió en 375 quedan fuera.

## Condiciones previas

Bajado 95 % o más, y el brazo «hoy» repite producción (0,002 MW) en 99 % de una de cada diez. Si no, no se lee nada más.

## Regla de decisión

Para todas: ninguna alerta de 1 MW o más que se veía se pierde, y las quietas encendidas no aumentan.

| Regla | CUMPLE además si | SIN DATO si |
|---|---|---|
| piso (las diurnas de los 11) | gana 4 o más y no pierde ninguna, o p < 0,05 | gana más pierde es menos de 4 |
| caja de 7 km (Chaitén y Copahue juntos, noche y día) | gana 3 o más y no pierde ninguna, o p < 0,05; noches quietas nuevas bajo 1 % | menos de 3, o las noches no acotan |
| caja de Caulle (noche y día) | gana 6 o más y no pierde ninguna, o p < 0,05; noches quietas nuevas bajo 1 % | menos de 6, o las noches no acotan |

NO CUMPLE en cualquier otro caso. **Se adopta una regla sólo si CUMPLE ella.** Por qué bastan pocas sin pérdidas: acertar por azar a 1 % una cifra que se movió es muy poco probable.
Si el umbral de día de S249 (20 y 15) no CUMPLE su propia prueba, el piso no se adopta con esta lectura: se midió con ese umbral puesto.

**2024 y 2025.** Las dos cajas con 3 discordantes o más. El piso no se puede juzgar ahí: el archivo casi no trae alertas diurnas de Chile.

**Predicción.** El piso gana sobre todo en Chillán y en tardes quietas, sin perder. La de Caulle cumple. La de 7 km es la más débil: lo probable es SIN DATO.
