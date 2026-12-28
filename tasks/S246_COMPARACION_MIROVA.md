# VRP Chile contra MIROVA, de noche y de día (S246, 2026-12-28)

Los 11 volcanes con referencia de MIROVA. Noche: 1 de marzo a 27 de diciembre de 2026. Día: 1 de septiembre a 27 de diciembre.
Se compara la misma pasada del mismo satélite (120 segundos de margen) contra la tabla de MIROVA. «Día» es con el Sol sobre el horizonte.
La serie publicada está calculada entera con el detector actual, así que esto mide el detector de hoy, no lo que se vio en vivo cada día.

## En corto

- **En las pasadas que MIROVA pone en su tabla, de noche vemos lo mismo.** De 574 alertas de 1 MW o más, publicamos 573, con la misma potencia (razón mediana entre 1,00 y 1,01). Casi toda
  la prueba sobre 1 MW es de Láscar y Chillán.
- **De día casi, pero la prueba viene de un solo volcán.** De 156 alertas de 1 MW o más, publicamos 148. Las 8 que faltan son de Nevados de Chillán, y ese volcán
  aporta casi todas las alertas de día. En los otros 10 sólo sabemos que de día callamos cuando MIROVA calla.
- **Ningún día con alerta de 1 MW o más quedó sin mostrarse de día (52 de 52), y de noche faltó una (176 de 177):** cuando falla un sensor, otro lo ve en la misma jornada.

## Por sensor

| | Alertas de 1 MW o más: publicadas de las de MIROVA | De 0,05 a 1 MW | MIROVA en 0 y publicamos | De esas, 1 MW o más | Razón mediana (1 MW o más) | Dentro de 10 % |
|---|---|---|---|---|---|---|
| Noche, MODIS | 122 de 123 | 43 de 47 | 7 de 6.269 | 3 | 1,01 | 43 % |
| Noche, VIIRS 375 | 224 de 224 | 1.198 de 1.230 | 39 de 6.156 | 1 | 1,00 | 82 % |
| Noche, VIIRS 750 | 227 de 227 | 210 de 229 | 17 de 8.193 | 5 | 1,00 | 76 % |
| Día, MODIS | 23 de 27 | sin casos | 7 de 2.321 | 7 | 1,16 | 9 % |
| Día, VIIRS 375 | 67 de 69 | 6 de 6 | 11 de 3.069 | 4 | 1,00 | 70 % |
| Día, VIIRS 750 | 58 de 60 | sin casos | 3 de 3.188 | 3 | 1,00 | 74 % |

## Por volcán: alertas de 1 MW o más, publicadas de las de MIROVA (MODIS / VIIRS 375 / VIIRS 750)

| Volcán | Noche | Día |
|---|---|---|
| Nevados de Chillán | 81 de 81 / 152 de 152 / 140 de 140 | 23 de 27 / 65 de 67 / 58 de 60 |
| Láscar | 40 de 40 / 57 de 57 / 64 de 64 | sin casos / 1 de 1 / sin casos |
| Cordón Caulle | sin casos / 9 de 9 / 22 de 22 | sin casos |
| Villarrica | 1 de 1 / 4 de 4 / 1 de 1 | sin casos |
| Isluga | sin casos / 1 de 1 / sin casos | sin casos |
| Planchón-Peteroa | sin casos / 1 de 1 / sin casos | sin casos |
| Chaitén | 0 de 1 / sin casos / sin casos | sin casos |
| Tupungatito | sin casos | sin casos / 1 de 1 / sin casos |
| Copahue, Lastarria, Llaima | sin casos | sin casos |

Lo más alto que se ha comparado: 101,81 MW de noche (nosotros 101,8) y 113,55 MW de día (nosotros 116,7), los dos en Chillán. Sobre eso no hay casos en esta ventana.

## De dónde vienen las diferencias

| Qué se ve | Causa | Certeza |
|---|---|---|
| El cráter está tibio y la pasada sale «lejana» | Si hay un foco más fuerte lejos (un incendio, el salar), la pasada toma esa posición: regla aprobada el 15 de noviembre. De 778 pasadas lejanas de noche, 247 tenían además un píxel caliente dentro del radio del cráter. En 53 jornadas fue la única señal del cráter (Isluga 16, Lastarria 13, Tupungatito 9, Planchón-Peteroa 9, otros 6). Casi siempre son débiles y MIROVA suele rotularlas igual | Medido |
| Faltan 8 alertas de día en Chillán y 1 de noche en Chaitén | El foco queda justo bajo el umbral: 7 de las 8 llegan al 88 a 98 % de lo que se exige, y la del 4 de noviembre al 76 %. De día el Sol calienta y refleja el entorno y por eso el umbral es más alto. Todas ya estaban revisadas | El borde, medido. Por qué MIROVA cruza y nosotros no, sin explicación: no publica esa parte de su código |
| MODIS dispersa más que VIIRS | Su píxel mide 1 km y se agranda hacia el borde de la pasada. Con el satélite muy inclinado (más de 50°) damos una mediana de 1,22; bajo 30°, 0,99 | La relación con el ángulo, medida. El mecanismo (cómo se reparte el píxel en la grilla), sospecha |
| Publicamos y MIROVA dio 0, de día | Casi todas en Chillán, el mismo día en que MIROVA alertó en otra pasada: el cráter estaba caliente. En Láscar y otros son píxeles tibios lejos del cráter, probable suelo calentado por el Sol | Lo primero, medido. Lo segundo, sospecha |
| Publicamos y MIROVA dio 0, de noche | 63 pasadas de 20.618, sólo 9 de 1 MW o más, en Láscar y Chillán, con otras alertas de MIROVA el mismo día | Medido |
| MIROVA no lista una de cada cinco pasadas VIIRS de noche y casi una de cada tres de día | Su tabla muestra lo último y las pasadas seguidas se tapan. El 13 de octubre no listó las pasadas de la madrugada en Chillán y nosotros vimos hasta 10,9 MW | Medido |
| El OCR del scraper dice «en el cráter» y nosotros «lejos» | El scraper leyó la distancia de otra pasada: la potencia calza con la nuestra y la distancia no | Probable, causa ya conocida |
| La versión rápida de NASA contra la definitiva | De noche no cambia nada. En MODIS de día puede cambiar mucho una pasada: el 21 de diciembre dimos 9,7 MW en vivo y 22,6 con la definitiva; MIROVA, 10,3 | Medido, pero con sólo 6 casos de día |

**En vivo.** Para Chillán y Láscar se rescató lo que el tablero mostró en el momento (noviembre y diciembre, alertas de más de 0,05 MW): se vieron 135 de 136 de noche
y 15 de 18 de día. Las 3 de día que faltaron son MODIS de Chillán y ya estaban revisadas.

**La imagen de MIROVA.** Aparte de la tabla hay alertas que sólo salen en su imagen y que el scraper lee sin una distancia confiable. No entran en las cifras de arriba. De noche, casi
todas las que no mostramos las medimos con la misma potencia, pero lejos del cráter. De día hay 3 de Chillán y Copahue en que no vimos nada (1,9 a 5 MW).

**Lo que MIROVA no lista no se puede juzgar.** Publicamos pasadas de 1 MW o más que no están en su tabla ni en su imagen: 107 de noche y 21 de día. No cuentan como acierto ni como error.

**Chillán de día, los 23 desacuerdos uno por uno** (8 que nos faltan y 15 que publicamos con MIROVA en 0; `chillan_dia.py`):

- **Umbral: es lo que explica casi todo.** 19 de los 23 quedan entre 0,75 y 1,35 veces lo que se exige para alertar. Donde los dos coincidimos en alertar, la mediana es 1,5; donde los dos
  callamos, 0,14. Son focos chicos junto al borde, y una diferencia mínima los pasa a un lado u otro. Como hay casos en los dos sentidos, mover el umbral cambiaría unos por otros.
- **Reflejo del Sol: descartado.** El ángulo de reflejo va de 23 a 130 grados, siempre lejos de los 12 grados en que un espejo de agua o nube engaña.
- **Versión rápida o definitiva de NASA: explica uno.** El 28 de noviembre a las 21:10 callamos en vivo, igual que MIROVA, y la alerta de 16,4 MW nació con la definitiva. En las otras pasadas
  MODIS revisadas (29 y 30 de noviembre, 6, 16 y 19 de diciembre) las dos versiones dicen lo mismo sobre si hay alerta. Del 13 de noviembre no se guardó la versión rápida.

**Las 5 alertas nocturnas que sólo trae el OCR (28 de septiembre al 3 de octubre): no son pérdidas.** En la imagen de MIROVA el punto brillante está lejos del cráter, donde lo ubicamos
nosotros, y con la misma potencia: Tupungatito 28 y 29 de septiembre, Isluga 28 de septiembre y 3 de octubre, Láscar 1 de octubre. La distancia del OCR era de otra pasada. En las de Isluga y
Láscar había además calor débil en el cráter.

**Distancia.** De noche, la diferencia mediana con MIROVA es menor que 0,6 km en todos los volcanes salvo Chillán, donde llega a 1,7 km en MODIS. MIROVA publica
la celda caliente más lejana y nosotros el centro del foco: miden cosas distintas, y no hay que corregirlo.

**Demora.** Del 19 al 27 de diciembre, VIIRS queda listo a 2,4 horas de la pasada de noche y 2,6 de día (mediana); 9 de cada 10 antes de 3,4 horas. El scraper ve la misma pasada
de MIROVA a las 2,9 a 3,1 horas. MODIS de noche va parejo, 2,3 contra 2,2 horas. MODIS de día se lee el 30 de diciembre con un criterio fijado antes. Es la hora en que queda el
dato; al sitio llega algunos minutos después.

**Continuidad.** Del 28 de noviembre al 7 de diciembre hubo 9 huecos de más de 6 horas entre corridas buenas. Del 18 al 27 de diciembre el hueco más largo fue de 2,6 horas.

## Qué falta para el uso operativo

| # | Falta | Por qué importa | Recomendación |
|---|---|---|---|
| 1 | Período en paralelo con regla de salida | La serie que se compara fue recalculada; falta probar lo que se ve en vivo | Usar VRP Chile como fuente principal de noche y dejar el scraper corriendo 30 días al lado. Se cambia si no se pierde ninguna alerta de 1 MW o más y no hay huecos de más de 6 horas |
| 2 | Prueba de día fuera de Chillán | Los otros volcanes casi no han tenido calor de día | Usar el día como apoyo, con la imagen a la vista, y no subir una alerta sólo por una pasada MODIS de día |
| 3 | Aviso a una persona de turno | Hoy los avisos llegan a GitHub, no a quien está de turno | Definir quién lo recibe y por dónde |
| 4 | Permiso de NASA que vence el 22 de enero de 2027 | Si vence, no entra ningún dato nuevo | Renovarlo antes del 15 de enero y anotar un responsable y un suplente |
| 5 | Dueño institucional | Corre en una cuenta personal de GitHub y con un servicio externo que lo despierta | Acordar un responsable y un respaldo antes de apagar el scraper |
| 6 | Los 42 volcanes preliminares | MIROVA no los tiene en la tabla que usamos: no hay con qué comparar | Mostrarlos como preliminares, sin usarlos para decidir solos |
| 7 | Erupción grande | Lo más alto comparado aquí son unos 114 MW | Decirlo en el procedimiento y comparar a mano el primer evento mayor |
| 8 | Cráter tapado por un foco lejano | El turno puede no fijarse en que el cráter también está tibio | Ya está en el tablero desde noviembre: la marca «también hay calor en la cumbre». Falta sólo contarlo en el procedimiento del turno |
| 9 | Formato de salida | El tablero baja CSV con otras columnas que el scraper | Si OVDAS lee el CSV del scraper con un programa, publicar uno con las mismas columnas |

Cifras recalculadas desde los datos crudos por un verificador que no vio este análisis: coinciden, salvo un denominador (6.260 en vez de 6.269 pasadas MODIS de noche). Lo de los
cráteres tapados, lo visto en vivo y la demora no pasó por ese verificador.
