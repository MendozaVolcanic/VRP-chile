# Bloque de arranque S249 (escrito por S248, 2026-12-28 19:00 UTC)

S248 coordinó el 28-dic de 16:16 a 19:10 UTC y cerró por contexto. Bitácora con horas: `C:\vrp-trabajo\temporales\s248\NOTA_VIVA.md`.
**Verificar todo antes de creerlo.** Las rutas cortas son de `C:\vrp-trabajo\temporales\`.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| VIIRS traza los triángulos en grados | **en producción** desde las 17:50 UTC (v1.445). Falta ver el primer record nuevo | PR 1523, `b16e16cde`; `s248\vivo.py` cuenta los records con la marca |
| MODIS con las tres piezas de MIROVA | aprobado; en el PR 1526 (v1.446) | D41; `experiments/_s248_fondo_modis`, `_s248_modis_completo` |
| Tarjetas del mosaico con menos margen | en el PR 1526 (v1.447); falta verlas en el sitio | `s248\tarjetas\despues.png` |
| Aqua con la versión rápida de NASA | aprobado; en el PR 1526 (v1.448) | `experiments/_s248_aqua_rapida` |
| PR 1526 | contiene 1524 y 1525: **se mergea sólo ése**. Ver su estado al final de esta tabla en la sección a.1 | `bash /c/vrp-trabajo/temporales/s241/subir_y_mergear.sh 1526 s248-aqua /c/vrp-trabajo/worktrees/s248-aqua` |
| Historia publicada | **medida con el método anterior**; plan escrito, nada partió | `tasks/S248_PLAN_HISTORIA.md`, sin verificador |
| Cola del reproceso | PAUSADA a propósito (`disabled_manually`) | seguir así hasta la etapa 4 |
| Grupo a de 2024 | bajado y **no se publica**: método anterior. Sirve para comparar | `D:\claude\vrp-chile\vrp-trabajo\temporales\historia_atras\2024_a` |
| Aqua rápida del 21 al 28-dic, 11 volcanes | **rescatada, irreemplazable** (156 recortes) | `D:\claude\vrp-chile\vrp-trabajo\temporales\s248_aqua_rapida\rec` y run 52351658300 (vence en 30 días) |

### a.1 Estado del PR 1526 al cerrar

**MERGEADO** el 2026-12-28T19:15:17Z (`9255fc0bb`), main en v1.448. Con él entraron MODIS, las tarjetas y Aqua. **Nada de esto se ha visto todavía en producción**: ni un record nuevo ni las tarjetas en el sitio. Es el punto 1 de la cola.

## b. Cola, en orden

1. **Comprobar lo que entró.** Primer NRT con el código nuevo: `python s248\vivo.py` (VIIRS con `triangulos`, MODIS además con `fondo`: vecinas). Contra la tabla viva de MIROVA, las alertas nuevas deben dar su cifra. Mirar las tarjetas en el sitio.
   Confirmar que Aqua guarda la rápida (`product_version` nrt) con `standard_alternativo` cuando llega la definitiva, y que 1524 y 1525 quedaron como mergeados.
2. **Etapa 0 del plan de historia**, en un PR con pruebas antes y verificador en otro modelo: perfil nuevo que extienda `mirova_equivalent` y cambie sólo la carpeta, planificador y unidor que lo acepten, y el reemplazo (partir de
   `experiments/_s222_copahue_circulo_aplicar/aplicar_copahue_v750.py`). Piloto con Láscar y Chillán. Leer el plan completo antes y verificar sus cifras. Escribir en paralelo el código que procesa cada imagen una sola vez.
3. **Etapas 1 a 4** (los 11): regla escrita antes, comparación con MIROVA y con lo publicado, y el resultado de cada etapa a Nicolás antes de reemplazar. El 21 al 28-dic de Aqua se rehace con los recortes rápidos rescatados.
   Ojo: el reemplazo no puede pisar records con las marcas nuevas ni la rápida de Aqua.
4. **Etapa 5 y 6** (los 42) con el código de imágenes compartidas. Reanudar `cola-historia.yml` con el orden nuevo al terminar la 4; sus pasos hoy usan el perfil viejo y saltan `2024_a`.
5. **30-dic: lectura sellada de la demora de MODIS de día**, por un agente limpio que no haya leído `s246\causas.txt`. S248 no lo abrió. No abrir antes `latencia_14dic_salida.txt` ni `latencia_salida.txt`.
6. **Paridad, lo que falta** (sección d): VIIRS 375 oblicuo, dos alertas del 25-dic, tres de Chillán de día con Aqua.
7. Programa que llena la base de OVDAS: espera los datos de la sección c.
8. Siguen abiertos, sin cambios, los puntos 6, 7 y 8 de la sección b de `tasks/BLOQUE_ARRANQUE_S247.md` (4 defectos conocidos del control semanal, menores y de arrastre), y que `preliminares` y `vrp` de OVDAS lean también `historia_atras`.

9. **Encargo de «S1 Workspace»** (`local_b3b2ea9c-970e-4615-a494-0d16b0a395c7`), en una pausa: revisar qué sesiones se pueden archivar y qué archivos sobran, siguiendo `C:\Users\nmend\OneDrive\Escritorio\claude\LIMPIEZA_2026-12-28\INSTRUCCIONES.md`.
   Se entrega `VRP.md` en esa carpeta, partiendo del inventario de S243. Sólo revisión: no borrar, mover ni archivar nada. No necesita respuesta.

## c. Aprobado y decisiones que espera el dueño

**Aprobado por Nicolás el 2026-12-28:** VIIRS en grados; MODIS con las tres piezas; Aqua con la rápida; tarjetas más apretadas; cola en pausa; seguir la investigación con sesiones en paralelo; **rehacer la historia por etapas con lo recomendado en el plan**,
partiendo por los 11: calcular la etapa 2 también de día y decidir aparte si se publica, aceptar la definitiva en la historia de Aqua y rotularlo, esperar el código de imágenes compartidas para la 5, no publicar el grupo a. Siguen las de la sección c del bloque S247. A45 rige para lo demás.

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | Reemplazar lo publicado, etapa por etapa, con el resultado a la vista | Sí, si cumple la regla | 28-dic |
| 2 | Publicar o no el día de enero a agosto de 2026 | Decidir con el recálculo: antes dio DETIENE | 28-dic |
| 3 | Captura de la tabla de OVDAS: base, columnas, si guardan ceros, hora UTC o de Chile | Una captura basta | 28-dic |
| 4 | PC de OVDAS siempre encendido, con internet y permiso de escritura | La clave la ponen ellos | 28-dic |
| 5 | Período en paralelo con el scraper | 30 días, con la regla de la sección d del bloque S247 | 28-dic |
| 6 | Quién recibe los avisos; titular y suplente | Antes de apagar el scraper | 28-dic |
| 7 | Si la presentación traía otros gráficos | Pedirle la imagen | 25-dic |
| 8 | Quitar los worktrees de la sección g | Sí | 28-dic |

Sólo él puede: renovar el permiso de NASA antes del 15-ene (vence el 2027-01-22, y la etapa 5 lo necesita), revocar el token de GitHub de `settings.json`, avisar a OVDAS que la historia aparecerá como actualizada, borrar en cron-job.org el despacho de la sombra de los 11 e iniciar sesión en Google Earth Engine.

## d. Hallazgos, problemas e hipótesis

- CONFIRMADO con verificador: VIIRS en grados, 1.232 pasadas, cifras iguales a MIROVA de 45-50 % a 70-96 %. El mejor factor de longitud es justo el de grados.
- CONFIRMADO con verificador: fondo de MODIS = media de las vecinas no alertadas de cada celda, ventana 3, 5 o 7 (hasta 4, hasta 30, más). Meses pares de 2025: 96 % contra 17 %. La de 7 no tiene ningún caso.
- CONFIRMADO: Aqua de MIROVA es nuestra imagen corrida a lo largo de la órbita; la rápida calza 8 de 10 alertas y la definitiva 1; radiancia idéntica en 128 pares. Sin verificador.
- Problema conocido: con el método nuevo y la definitiva, Aqua empeora en algunas: Láscar 25-abr 07:35 (MIROVA 1,28; antes 1,11; ahora 0,96); Chillán de día 17-oct 20:50, 8-nov 21:40 y 3-dic 21:05. SOSPECHA: la posición del satélite, no comprobable (NASA borró la rápida).
- SIN EXPLICAR: Lastarria 25-dic 20:15 UTC, MIROVA 4,41 MW y nosotros 0 con las dos versiones; Chillán 25-dic 08:15, 12,81 contra 14,79; VIIRS 375 sobre 55 grados calza 68 % (bajo 40, 94 %); cinco MODIS diurnas de invierno (D39);
  en 4 pasadas de tarde de mayo a julio la imagen de MIROVA parece conservar la otra copia de las filas (en 11 de 13 de octubre a diciembre y mayo a junio gana la de siempre).
- Suomi NPP calzaba 53 % en VIIRS 375. SOSPECHA de lo mismo que Aqua; ya no entrega datos, así que no se puede probar.

## e. Cerrado, no rehacer

- Fondo tomado de la banda 21: calza peor (a 3 %, 10 % contra 28 % en Terra).
- Borrar filas repetidas en VIIRS: empeora en todo ángulo (sobre 55 grados, de 68 a 26 %).
- Quitar filas en MODIS sin el fondo nuevo: NO CUMPLE (gana 29, pierde 25, p 0,68). «De día MIROVA conserva el barrido siguiente»: refutado, 11 de 13.
- `bajar_cola.sh`: detenida; relanzar sólo al reanudar la cola.

## f. Lecciones

1. Una pieza que sola no mejora puede ser correcta: si la imagen del otro dice que la usa, buscar la que falta antes de descartarla. REGLA GENERAL.
2. Resolver en orden de la cadena: primero la grilla hasta que el dato intermedio sea idéntico, después el paso siguiente. Con un dato exacto las reglas se distinguen al milésimo. REGLA GENERAL.
3. Un grupo de pruebas que se corta por tiempo no es verde: escondió tres fallas y costó una CI de 23 minutos. Contar los archivos que terminaron. REGLA GENERAL.
4. Si una fuente borra sus datos, rescatarlos apenas se sospecha que importan. REGLA GENERAL.
5. Un cambio que hace desaparecer un caso límite puede borrar una decisión vieja (la regla del hueco, S192): leer por qué falla la prueba antes de cambiarla. REGLA GENERAL.

Qué trabó: la red cortó a un agente; el computador se carga con agentes y pruebas a la vez; los worktrees dispersos necesitan `/experiments/` para correr las pruebas.

## g. Reglas para S249

Las de la sección h de `tasks/BLOQUE_ARRANQUE_S247.md`. Agentes con `s247\REGLAS_FRENTES.md`. Una sola tanda de NASA a la vez. C: y D: con 14 GB; parar bajo 3.
Worktrees que se pueden quitar con el sí de Nicolás, una vez mergeado el 1526: `s248-triangulos`, `s248-modis`, `s248-tarjetas`, `s248-aqua`, `s246-zoom`, `s247-cola` y `s247-ovdas` (3,0 GB en total). `s247-probe-bowtie` se conserva. `s248\modis`, `m2025` y `mneg` son recortes de NASA (repetibles).

## h. Prompt para retomar

```
Título: S249 VRP Chile: coordinadora del loop
Eres S249, coordinadora del loop de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Lo primero: comprueba con get_session("self") que estás en el primer nivel; si no, sepárate con detach_session("self").
Lee C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\tasks\BLOQUE_ARRANQUE_S249.md (rama loop/activo) y contrástalo con el remoto: ficha, PR 1526, NRT, disco.
Sigue la cola de la sección b, en orden: comprobar lo que entró, etapa 0 del plan de historia (tasks/S248_PLAN_HISTORIA.md), etapas de los 11. No preguntes cada paso; el reemplazo de lo publicado sí va a Nicolás, con el resultado a la vista.
Listo cuando: lo nuevo esté visto en producción, la herramienta de reemplazo esté probada y verificada, y la etapa 1 esté calculada y comparada con MIROVA.
Reglas: sección g. Bitácora C:\vrp-trabajo\temporales\s249\NOTA_VIVA.md. Cierra hacia 550 mil tokens; si no alcanza, deja el bloque S250.
Al empezar, recuérdale a Nicolás el token de GitHub de settings.json.
```
