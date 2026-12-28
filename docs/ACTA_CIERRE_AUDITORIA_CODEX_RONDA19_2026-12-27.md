# Acta de la auditoría externa con Codex, ronda 19

**[2026-12-27, S245: aprobada por Nicolás el 2026-12-27 con las ocho recomendaciones. El estado al día de cada hallazgo está en `docs/ESTADO_HALLAZGOS_CODEX.md`, «Ronda 19»; lo que sigue es el texto con que se propuso.]** **Propuesta el 2026-12-27, sin decisión tomada.** Sale de los pases ciegos y las confrontaciones de Codex de los frentes A y B y de los veredictos de seis verificadores Claude de contexto limpio. Nicolás decide cada fila de la tabla «Acta»; hasta su sí, los hallazgos abiertos figuran como ABIERTOS. Los números llevan el prefijo de la ronda fuera de este documento (R19-A-01 es el A-01 de esta acta). El estado de cada hallazgo se comprobó contra `main` `62e648b28` (2026-12-27).

## Por qué existe este documento

Una pasada del satélite es una observación que no se repite, y quien entra al turno no lee registros: lee una frase. Entre el 24 y el 26 de diciembre cambió cómo se juntan dos procesos que escriben el mismo volcán, quién avisa cuando falta una pasada, y las frases con que el tablero resume la noche. La ronda hizo dos preguntas:

- **Frente A, pasadas y avisos.** ¿Puede una pasada ya medida desaparecer al publicarse, o una perdida quedar sin aviso?
- **Frente B, lo que el tablero afirma en palabras.** ¿Puede una frase decir calma, nube o detección donde los datos no lo sostienen?

## Qué se auditó y cómo

| Qué | Valor |
|---|---|
| Copia auditada | main `5c860abe9` (ficha v1.411), los dos frentes. Base anterior: `b7e228788` (v1.355) |
| Registro | A: 9 hallazgos del ciego y 3 de la confrontación. B: 13 y 4. Total: 29 |
| Corridas (UTC) | A: ciego del 26-dic 23:19 al 27-dic 01:25; confrontación del 27-dic 01:30 a 17:00. B: ciego de 17:05 a 17:35; confrontación de 21:57 a 22:29. Las cuatro terminaron con salida 0 |
| Cortes | El ciego de A se cortó dos veces por memoria del computador, y la confrontación de A una por disco, una por memoria y una por cupo agotado. Se retomó siempre el mismo hilo, sin repetir mediciones completas |
| Aislamiento | La carpeta de la copia cambió de lugar antes de la ronda. La prueba de la 18 habría aprobado sin probar nada, porque contaba «no existe» como «negado». La nueva exige permiso denegado sobre algo que existe: 0 fallas en los cuatro perfiles antes de cada partida, y una versión hecha para fallar, que falló. Una partida se detuvo sola porque la prueba de red no concluyó; repetida sin cambios, salió negada |
| Veredictos | Seis verificadores Claude Sonnet, esfuerzo alto, que recibieron sólo el título y el ancla. De los 29: 20 CONFIRMADO, 9 CONFIRMADO EN PARTE, 0 refutados. Agregaron 7 propios |

**Lo que no miró nadie en esta ronda**
- El tablero en un navegador: las páginas corrieron en Node con un documento simulado.
- La nube real de esas noches, ni con qué frecuencia falla la consulta de nubes o la actualización de los datos en el computador de quien mira.
- Las radiancias. No se sabe si alguna pasada sin medir tenía calor.
- `data/historia_34`, y qué fechas se pidieron en los despachos hechos a mano.

## Conteo

| Gravedad | Codex, peor caso | Codex, alcanzable hoy | Verificación, peor caso | Verificación, alcanzable hoy |
|---|---|---|---|---|
| 5 | 6 | 1 | 0 | 0 |
| 4 | 13 | 1 | 1 | 0 |
| 3 | 6 | 6 | 11 | 1 |
| 2 | 3 | 9 | 16 | 7 |
| 1 | 1 | 4 | 1 | 21 |
| Sin dato | 0 | 8 | 0 | 0 |

En «alcanzable hoy», Codex quedó por sobre la verificación en 15 de 21 casos comparables, igual en 4 y por debajo en 2; en 8 no dio número.

## Lo que decide la ronda

**Ningún hallazgo muestra una alerta protegida perdida ni un VRP mal calculado.** Los dos que llegan a gravedad 3 hoy son de lo que se dice, no de lo que se mide, y uno ya está cerrado.

1. **La tarjeta decía que la otra banda «no vio calor en el cráter» cuando sí lo había visto** (V19-B1-701, propio de un verificador). VIIRS mira con dos bandas a la vez. Si el foco mayor de la segunda quedaba lejos, el tablero la contaba como cero y pedía cautela con una detección que tenía respaldo: 6 de 33 frases publicadas, en Láscar, Cordón Caulle y Carrán. **Cerrado en #1500**; según la medición de ese PR, cambian esas 6 y las otras 27 quedan igual.
2. **El visor NHI del laboratorio dibuja calor lejano como si fuera del volcán** (B-15). 1.226 de 9.293 puntos de su gráfico de VRP (13 %) tienen el foco fuera del radio, y con «sólo cráter» el tablero da 0. Ningún texto lo dice. Ejemplo: Nevados de Chillán, 2025-02-28 02:05 UTC, 248 MW a 12,7 km, con un radio de 5. **Abierto.**

**Frente A, el resto.** En los preliminares, una pasada que no se pudo medir y que al reintentar no deja record sale del aviso como «medida», y la que NASA ofreció y no dejó record se anota sin que nadie avise (A-01 y V19-A1-701, encontrado por dos verificadores). Al 26 de diciembre había 2 así, en Antuco y Fui, y ningún aviso se cerró por esto. A-02 es real, reproducido con git de verdad, pero los procesos programados no comparten fechas: 0 de 24.837 pasadas escritas por dos flujos entre el 20 y el 26 de diciembre. Queda un camino, sólo en preliminares: `sombra-34.yml` no fija la rama al bajar el código, y una corrida en fila parte de una versión vieja (V19-A1-702). Pasó una vez, con Lautaro: le faltaban 108 pasadas y la unión las repuso.

**Frente B, el resto.** Tres frases callan que falta información: el globo del mapa cuando falló la actualización (B-10), la tarjeta en ese mismo caso, que mantiene «Sin anomalía» con el aviso debajo (V19-B2-702), y «Anoche» cuando conserva una detección (B-14). Los de nubes (B-03, B-04 y B-12) se cerraron en #1502.

## Los hallazgos y su estado

Gravedad de la verificación, peor caso / alcanzable hoy; entre paréntesis, la de Codex (SD: sin dato).

| ID | Qué | Gravedad | Estado |
|---|---|---|---|
| A-01 | una pasada ofrecida que no deja record, en un preliminar, se anota pero no entra al aviso | 3/2 (5/SD) | ABIERTO; decisión 1 |
| A-02 | si dos procesos tocan la misma pasada a la vez, puede ganar un cero donde había una alerta corregida | 4/2 (5/5) | ABIERTO; decisión 2 |
| A-03 | al unir dos coberturas, el motivo «borde» puede tapar una lectura que dice otra cosa (en parte) | 3/1 (5/SD) | propuesto LÍMITE; 0 de 75 pasadas |
| A-04 | sacar un volcán de la lista da por medidas sus pasadas pendientes | 3/1 (5/SD) | LÍMITE ya declarado (R18-A-04) |
| A-05 | la guardia apagada avisaba rachas bajo 1 MW y el aviso nuevo no (en parte) | 3/1 (5/4) | alcance decidido; decisión 5 |
| A-06 | el aviso diario puede dar dos alertas de MIROVA por cubiertas con un record (en parte) | 2/1 (5/SD) | propuesto LÍMITE; 0 pares tan juntos en 3.191 alertas |
| A-07 | un caso ya excusado de los controles semanales tapa un defecto nuevo en ese record | 2/1 (4/3) | ABIERTO; decisión 6 |
| A-08 | los controles llaman imposible a una potencia que el almacén acepta | 2/1 (2/SD) | propuesto LÍMITE; máximo publicado, 273 MW |
| A-09 | la unión conserva repetidos y trata dos formatos de hora como pasadas distintas | 2/1 (4/SD) | propuesto LÍMITE; 0 de 114.701 records |
| A-10 | el estado de la ronda 18 está atrasado en cuatro filas | 2/2 (2/1) | ABIERTO; decisión 4 |
| A-11 | el texto oculto del aviso no se recorta y podría pasar el largo permitido | 2/1 (4/SD) | propuesto LÍMITE; pide 13 mil pasadas perdidas o 47 días de corte |
| A-12 | el censo de pruebas deja pasar un proceso nuevo que mezcle de otra forma | 3/1 (4/1) | ABIERTO; decisión 6 |
| B-01 | una banda que no midió el cráter cuenta como «no vio calor» (en parte) | 3/1 (4/3) | ABIERTO; decisión 3 |
| B-02 | la noche de «Anoche» y la del rango por fecha se cortan a distinta hora (en parte) | 3/1 (4/2) | propuesto LÍMITE; 41 de 93.824 pasadas, 0 con calor |
| B-03 | el globo del mapa decía «Nublado» sin aclarar que lo dice un modelo | 2/2 (4/3) | CERRADO en #1502 |
| B-04 | sin dato de nube, la tarjeta se veía igual que con cielo despejado | 3/2 (4/2) | CERRADO en #1502 |
| B-05 | si el servicio de nubes respondiera en otro orden, cada volcán tomaría la nube de otro (en parte) | 3/1 (4/SD) | ABIERTO; decisión 6 |
| B-06 | tras fallar la consulta, la nube antigua sigue rotulando sin decir su hora (en parte) | 2/1 (3/2) | propuesto LÍMITE |
| B-07 | la leyenda atribuye una celda vacía a falta de pasada, y puede faltar sólo la nube | 2/1 (3/2) | propuesto LÍMITE; 0 de 6.283 noches |
| B-08 | el mosaico «uno por mes» puede decir «Sin tomas» cuando hubo una que no se pudo medir (en parte) | 2/1 (3/2) | ABIERTO; decisión 6 |
| B-09 | la revisión del sitio no mira la ficha nocturna ni el laboratorio | 2/1 (3/2) | ABIERTO; decisión 6 |
| B-10 | si falla la actualización, el globo del mapa dice «Sin anomalía» con la lectura anterior | 3/2 (4/3) | ABIERTO; decisión 3 |
| B-11 | el número rotulado «48 h» puede venir de una pasada algo más vieja | 2/1 (3/2) | propuesto LÍMITE; 0,1 % del tiempo, hasta 52,2 h, con la hora al lado |
| B-12 | el detalle seguía diciendo «cielo cubierto» cuando el modelo ya no | 2/1 (4/3) | CERRADO en #1502 |
| B-13 | «1 noches-satélite» | 1/1 (1/1) | propuesto LÍMITE |
| B-14 | «Anoche» no dice que falló un archivo si conserva una detección | 2/1 (3/2) | ABIERTO; decisión 3 |
| B-15 | el VRP del visor NHI incluye calor lejano sin decirlo | 3/3 (4/3) | ABIERTO; decisión 7 |
| B-16 | se puede quitar el repintado de la nube bajo el gráfico sin que falle una prueba (en parte) | 2/1 (4/2) | ABIERTO; decisión 6 |
| B-17 | el estado de la ronda 16 está atrasado | 2/2 (2/1) | ABIERTO; decisión 4 |

En A-02 un verificador puso 2 hoy y otro 1; se deja 2 por el camino de V19-A1-702, que el segundo no consideró.

**Propios de los verificadores**

| ID | Qué | Gravedad | Estado |
|---|---|---|---|
| V19-A1-701 | el aviso de preliminares da por medida una pasada que sólo pasó a «sin record» | 3/2 | ABIERTO; decisión 1 |
| V19-A1-702 | una corrida de `sombra-34.yml` en fila parte de una versión vieja de main; igual los dos `backfill-*`, a mano | 4/2 | ABIERTO; decisión 2 |
| V19-A2-701 | la ficha decía que la guardia apagada nunca vio algo que producción callara; falso bajo 1 MW | 2/2 | CERRADO: la fila v1.406 dice hoy «entre las alertas de 1 MW o más» |
| V19-B1-701 | la otra banda «no vio calor» cuando sí alertó en el cráter | 3/3 | CERRADO en #1500 |
| V19-B2-701 | con «sólo píxeles NHI», el mosaico dice «Sin tomas» habiendo tomas leídas | 2/1 | ABIERTO; decisión 6 |
| V19-B2-702 | la tarjeta mantiene «Sin anomalía» sobre una lectura cuya actualización falló | 3/2 | ABIERTO; decisión 3 |
| V19-B3-701 | tres filas más de la ronda 16 están atrasadas | 2/2 | ABIERTO; decisión 4 |

**Los vigentes de la ronda 18**, según la confrontación de Codex: V18-A1-702 y el reinicio del reloj de R18-A-03 quedaron resueltos (#1442, #1440 y #1441). De R18-A-01 queda lo de la decisión 1. Lo que faltaba de R18-A-09 lo cubrió #1450. Siguen igual R18-B-05, R18-B-09, R18-B-14 y R18-B-18, sin caso real atribuible en esta ronda.

**Lo dado por limpio.** La confrontación revisó las 16 afirmaciones limpias de los dos ciegos y las sostuvo, varias sólo en la muestra o con alcance acotado. Los verificadores no las revisaron aparte.

## Acta

Ninguna fila cambia la detección ni un VRP publicado, y ninguna toca `pipeline/process_*.py`.

| # | Decisión | Recomendación | Qué implica |
|---|---|---|---|
| 1 | Pasadas de preliminares ofrecidas o reintentadas que no dejan record (A-01, V19-A1-701) | que el aviso de preliminares lea esa lista, como ya hace con los 11 | Puede abrir avisos; al 26-dic habría 2 pasadas, ambas con vecino medido |
| 2 | Corrida de la sombra que parte atrasada (V19-A1-702, y con eso A-02) | fijar la rama en `sombra-34.yml` y los dos `backfill-*`, como el NRT | Una línea por flujo |
| 3 | Frases que callan lo que falta (B-10, V19-B2-702, B-14, B-01) | decir «no se pudo actualizar» en el mapa, la tarjeta y «Anoche», y no llamar «no vio calor» a una banda que no midió | Sólo texto |
| 4 | Estado de hallazgos atrasado (A-10, B-17, V19-B3-701) | poner al día esas filas | Sólo documento |
| 5 | Pérdidas bajo 1 MW y publicaciones donde MIROVA calla, sin aviso diario (A-05) | aceptar lo primero, ya decidido; medir cuántos avisos daría lo segundo | Sin código por ahora |
| 6 | Menores (A-07, A-12, B-05, B-08, B-09, B-16, V19-B2-701) | un PR cuando haya espacio | Sin efecto visto hoy |
| 7 | Calor lejano en el visor NHI (B-15) | marcar los puntos fuera del radio y decirlo en la leyenda | Cambia el gráfico del laboratorio y el dato que lee |
| 8 | Límites (A-03, A-06, A-08, A-09, A-11, B-02, B-06, B-07, B-11, B-13) | aceptar y anotar | Sin código |

## Qué obliga a repetir parte de esta ronda

| Cambio futuro | Repetir |
|---|---|
| Un flujo nuevo que escriba records, u otro horario o ventana de días de los que hay | la tabla de qué flujos comparten pasadas (A-02) |
| Cambiar las frases de la tarjeta, el mapa o «Anoche» | los casos de actualización fallida, nube sin dato y banda que no midió |
| Mover la copia de auditoría o cambiar un perfil de Codex | la prueba de aislamiento completa, con su control de existencia |
