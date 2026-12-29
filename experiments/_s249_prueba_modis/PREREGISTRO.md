# Reglas de MODIS contra MIROVA, en pasadas no usadas. Preregistro, S249, 2026-12-29

Escrito antes de bajar un solo gránulo de esta cohorte. No cambia producción. Rama de prueba, no se mergea.

## Por qué

Con las tres piezas de S248, Terra de noche da la cifra de MIROVA en 58 de 66 alertas de 2026. Mirando esas mismas pasadas y el archivo público de MIROVA aparecieron tres reglas más.
Se hallaron mirando, así que falta juzgarlas en otras pasadas. Después de esta prueba la historia se recalcula una sola vez.

## Las reglas, congeladas (`reglas.py`)

1. **banda 32.** El detector compara el brillo en 4 micrones con el térmico (NTI). Que MIROVA calcula el NTI con la banda 32 de MODIS (12,02 um) ya se comprobó aparte, en la imagen de NTI que publica. Falta saber con qué banda saca
   la temperatura aparente del suelo, y se prueban las dos variantes. **p, la del paper:** la 32 en todo (Coppola et al. 2016 usan el mismo canal térmico). **h, la híbrida:** NTI con la 32 y temperatura aparente con la 31 (11,03 um);
   salió de mirar tres pasadas. Hoy: la 31 en todo. Umbrales, fondo y suma no cambian.
2. **caja.** Cerca del cráter MIROVA acepta contrastes más chicos. Candidato: caja sensible de 7 x 7 celdas centrada en (X0, Y0) en Chaitén y Copahue. Hoy: 5 x 5 en todos. Se mide en los once volcanes, y también la de 9 x 9.
3. **reflejo.** Candidato: no anular la pasada cuando el reflejo del Sol queda a menos de 12 grados. Hoy se anula. Sólo se informa.

Nada se ajusta después de ver los datos. Si una regla falla, no se prueba otra cifra en esta misma cohorte.

## Cohorte (`objetivos.json`, `poblacion.json`, `conteos.txt`; semilla 249)

Quedan fuera las 1.202 pasadas ya usadas: las de S247 y S248 y las 413 noches de S162 (`usadas_s162.json`).

**Grupo A, tabla de MIROVA del 10-ene al 27-dic de 2026.**
- Con calor: todas las que no se han usado (75). Casi todas las alertas de 2026 ya se gastaron al hallar las reglas.
- Quietas (MIROVA en 0), al azar por turno: 600 de Terra de noche, 300 de Aqua de noche, 200 de Terra de día y 200 de Aqua de día.
- Las demás pasadas quietas que traen esos mismos gránulos (no cuestan otra bajada) y noches quietas de Chaitén y Copahue hasta completar 360 de cada uno. Sirven para la caja y se informan; no entran en la cota de la banda 32.
- Las pasadas que la vía anuló por reflejo en lo publicado, del 12-oct al 27-dic.

*Cuántas noches quietas hacen falta.* Es lo que más faltaba: hasta ahora no había ninguna noche sin alerta medida con la banda 32. Si de 600 no se enciende ninguna nueva, las que se encenderían son menos de 0,50 % con 95 % de confianza; con una, 0,79 %; con dos, 1,05 %. El tope es 1 %.
Para la caja, por volcán: con 299 noches o más y ninguna nueva, menos de 1 %. Con las que vienen en los mismos gránulos, la cohorte suma unas 3.500 noches quietas con las bandas 31 y 32, que se informan todas.

**Grupo B, archivo público de MIROVA (OSF v2.5).** Trae celdas, radiancia y fondo de cada detección, pero no las pasadas en cero.
- Terra de noche de 2022 a 2025, todas las no usadas (405). Se agregan 2022 y 2023 porque en 2024 a 2026 quedan unas 110 alertas y la regla cambia una de cada veinte.
- Aqua de noche y todo el día de 2024 y 2025, todas las no usadas.
- Para la caja: todas las detecciones nocturnas desde 2016 (grilla actual) que MIROVA ubicó a 3 a 7 celdas del centro, de cualquier volcán (64), y 60 al azar de Chaitén y 60 de Copahue dentro del 5 x 5.
- 150 noches de Terra de 2025 en que publicamos y el archivo no trae fila.

**Grupo M, no decide.** 49 pasadas de día ya usadas, sólo para leer la marca Día o Noche del archivo de NASA, y la costura de Villarrica del 25-sep con sus dos gránulos.

## Definiciones

Acierta: en la tabla de 2026, la cifra a 1 % o a 0,01 MW (0,0101 por el redondeo); contra el archivo, el mismo número de celdas y la misma radiancia caliente a 0,2 %. Para la caja, contra el archivo: el mismo
número de celdas y la misma celda más caliente (así sirve también Aqua, que MIROVA ve corrida unos metros). Gana: acierta la candidata y no la referencia. Pierde: al revés.
Encendida: potencia mayor que 0 con MIROVA en 0. De noche o de día según el Sol medido en el gránulo.
Cada regla se decide con la otra ya puesta, porque una pieza correcta puede no lucir sola. También se informa sola contra lo de hoy.

## Condiciones previas

- Bajado 95 % o más de los objetivos de los grupos A y B.
- El brazo `a5` (lo de hoy), medido en el recorte, repite la vía de producción sobre el gránulo entero (0,002 MW) en 99 % de una de cada diez pasadas.
- Si algo de esto falla, no se lee nada más.

## Regla de decisión

**1a. Banda 32 de noche.** Deciden las alertas de Terra de noche, 2022 a 2026. Cada variante se juzga por separado contra la banda de hoy con la caja candidata (referencia `ac`; candidatas `hc` y `pc`). Una variante CUMPLE si se dan todas:
- prueba de signos p < 0,05 entre gana y pierde;
- en 2024 a 2026 gana al menos lo que pierde;
- ninguna alerta de MIROVA de 1 MW o más que se veía deja de verse, en Terra de noche ni en Aqua de noche;
- en las 600 noches quietas de Terra no aumentan las encendidas y la cota de las nuevas queda bajo 1 %.

SIN DATO si gana más pierde suma menos de 6. NO CUMPLE en cualquier otro caso. Aqua de noche sólo informa, salvo por la alerta de 1 MW o más.

*Cuál queda.* Si CUMPLE una sola, ésa. Si CUMPLEN las dos, se comparan frente a frente en Terra de noche: la híbrida queda sólo si acierta al menos 2 pasadas netas más que la del paper. Si empatan o la diferencia es menor,
queda la del paper: es la que está escrita y no pide suponer nada; la híbrida tiene que ganárselo. Si ninguna CUMPLE, queda la banda de hoy. La caja y el día se juzgan con la variante que quede.

**1b. Banda 32 de día.** Con la variante que quedó. Aparte, porque de día el umbral es otro y ya se sabe de una alerta que queda al 99,9 % del umbral con la banda 32 (Nevados de Chillán, 2026-11-07 12:15, 2,78 MW). Aquí sólo se pide no dañar: CUMPLE si
ninguna alerta de 1 MW o más que se veía deja de verse, las quietas de día encendidas no aumentan, y contando alertas y quietas gana al menos lo que pierde. Si no CUMPLE, la banda 32 se aplica sólo de noche y de día queda la 31.

**2. Caja de 7 x 7.** Volcán por volcán, de noche, los dos satélites, de 5 x 5 a 7 x 7 con la variante de banda que quedó. CUMPLE en Chaitén o en Copahue si gana 3 o más y no pierde ninguna (o, si pierde alguna, p < 0,05),
no se pierde ninguna alerta de 1 MW o más y no se enciende ninguna noche quieta nueva, con 299 noches quietas medidas o más. SIN DATO si los discordantes son menos de 3 o las noches no alcanzan. NO CUMPLE en otro caso.
En los otros nueve volcanes vale la misma cuenta, pero pidiendo 5 ganadas: no eran candidatos, y uno que CUMPLA se propone aparte. Predicción escrita antes: no CUMPLE ninguno fuera de Chaitén y Copahue, y en Láscar, Villarrica y
Nevados de Chillán la caja mayor pierde. Se informa cuántas noches quietas enciende la caja mayor fuera de los dos candidatos.

*El tamaño.* En los recortes viejos, 9 x 9, 11 x 11 y un círculo de 4 a 5 km dan lo mismo que 7 x 7; lo único que las separa es que el archivo de MIROVA no trae ninguna alerta débil a 4 celdas o más. Aquí se mide además de 7 x 7 a
9 x 9: se queda la menor que explica todo, 7 x 7, salvo que la de 9 x 9 gane 3 o más sin perder ni encender noches quietas, y entonces se propone aparte. Cuadrado contra círculo no se puede distinguir con estos datos.

*Media grilla.* Las escenas con media grilla vacía o más, que hoy se descartan, no entran en la decisión de la caja: con ellas no se sabría si acierta la caja o el no descartar. Se cuentan aparte, sin esa regla, con 5 x 5 y con 7 x 7
(así se halló la de Copahue del 2025-06-02).

**3. Reflejo.** Informa: en las pasadas con reflejo bajo 12 grados, cuántas alertas de MIROVA aparecen sin el corte y con qué cifra, y cuántas pasadas con MIROVA en 0 se encienden y a qué distancia del centro.
Predicción: aparecen las de MIROVA, en Terra con su cifra, y casi ninguna más. Publicarlo es decisión del dueño: son reflejos.

**4. 2024 y 2025.** Contra el archivo: en cuántas pasadas la vía de hoy y cada variante dan la misma máscara, el mismo fondo (0,5 %) y la cifra, por satélite y turno. La banda 32 se aplica a esa historia sólo si en Terra de noche de
2024 y 2025 gana más de lo que pierde, con 3 discordantes o más y sin perder una alerta de 1 MW o más. Las quietas no se pueden juzgar ahí.

**Se adopta una regla sólo si CUMPLE ella.**

## Se informa y no decide

- La costura: Villarrica 25-sep 08:05 de Aqua con el gránulo de las 08:00 unido antes de interpolar. Predicción: alerta en el centro; MIROVA publicó 0,9 MW. La cifra puede no calzar: es Aqua.
- La marca Día, Noche o Ambos que trae cada archivo de NASA y su catálogo, cruzada con las pasadas de día que MIROVA procesó con el umbral de noche. El umbral de noche de día no se adopta; esto sólo busca la causa.
- Las escenas con media grilla vacía que hoy se descartan, y las que producción da por no medidas porque todas las alertadas quedan pegadas a un hueco de datos: cuántas alertas de MIROVA hay ahí y qué daría el detector sin descartarlas.
- Cada alerta que se pierda, con nombre y hora.

## Ensayo con las pasadas viejas (no decide; `probar_viejos.py`, `ensayar.py`)

Los 797 recortes con que se hallaron las reglas, pasados por este mismo evaluador, repitiendo sus 4 noches quietas de Terra hasta 604: la híbrida CUMPLE de noche (gana 11 y no pierde); la del paper NO CUMPLE, porque gana 10,
pierde 2 y con la caja de 7 x 7 deja de ver Chaitén 2026-11-19 (1,07 MW); de día la banda 32 NO CUMPLE por la alerta ya dicha. Es lo que se sabía al escribir esto y no cuenta como prueba: esas pasadas eligieron las reglas.
`reglas.py` repite el estudio en 8.314 de 8.319 brazos; los 5 distintos son dos pasadas que producción no mide por el hueco de datos. Sobre un gránulo real ya en disco, el recorte da lo mismo que la vía de producción sobre el gránulo entero.

## Límites que ya se saben

- Aqua se baja en su versión definitiva y MIROVA usó la rápida, que NASA ya borró: en Aqua los aciertos serán pocos con cualquier regla.
- Para la caja casi toda la evidencia es de 2016: el archivo de NASA de ese año está recalibrado y puede no dar la radiancia de entonces. Por eso se compara por celdas.
- De Isluga, Tupungatito, Llaima, Lastarria, Peteroa y Cordón Caulle hay muy pocas alertas: lo probable es SIN DATO.
- El reflejo de VIIRS 375 no entra aquí: necesita otra bajada.
- Los recortes guardan las bandas 21, 22, 31 y 32, la posición, los ángulos y la línea del gránulo, para no volver a bajar.
