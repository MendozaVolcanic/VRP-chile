# Bloque de arranque S243 (escrito por S242, 2026-12-27)

S242 coordinó desde el 2026-12-26 23:10 hasta el 2026-12-27 05:30 UTC y cerró por contexto (unos 560 mil). Bitácora con horas:
`C:\vrp-trabajo\temporales\s242\NOTA_VIVA.md`. **Verificar todo antes de creerlo.**

## a. Todo en una pantalla

| Qué | Estado (05:21 UTC) | Evidencia |
|---|---|---|
| main | ficha v1.416, pruebas verdes | `1f4423cf8`, run de Tests 52057652609 |
| Historia de los 10 preliminares | **hecha**: los 42 tienen datos desde el 2025-02-15, vistos en el sitio | commit `81c76eb31`, run 52027859213, tag `pre-historia-34-tanda9`, PR 1483 |
| Copia chica en `sombra-34.yml` | en main; ensayo con un volcán: 4 s contra 80. **Falta verla con los 42** | PR 1484 y 1485, run 52024669798 |
| Nombres de detectores, aviso del CSV, tamaño de la descarga | en el sitio | PR 1485 |
| Una línea por noche en los gráficos | en el sitio, 53 del mosaico y 3 del volcán, sin errores | PR 1488 |
| **Historia hacia atrás, vuelta 2024** | corriendo en GitHub: 52 de 231 trozos del primer grupo (10 de los 11 volcanes), 2 rojos | run 52039973071 |
| Botón «Ver un año antes» y formato `data/historia_atras/<V>/<año>.json.gz` | PR 1487 en borrador, verificado; se mergea junto con los datos | `3cb319c2e`; capturas `s242\ha_*.png` |
| Gráficos más claros, cambios 1 a 7 | los implementa la sesión lateral, PR en borrador | `local_7c1694c3-8be2-4d42-8e00-652ddce1c8cc` |
| Etiquetas de Mirova-v1 | PR 34 aprobado, lo mergea su sesión; sigue con MÁX de la ventana, en otro PR | `local_9c86ebf8-dbce-4771-ab70-4556f3efb81f` |
| Codex, ronda 19 | parte ciega sellada; la confrontación espera memoria libre en el PC | `local_b234ab14-7613-42dd-a240-4d7241a892db`; `s238\codex_r19\corridas\a_conf_r3.espera` |
| NRT | verde, última 05:10 UTC | `gh run list -w nrt.yml` |
| Disco | C: 19 GB, D: 11 GB; C: sube y baja con la memoria virtual (22 GB) | |

**S242 no deja nada corriendo en el PC**: la cadena y la espera de las 13:35 se detuvieron al cerrar. S243 tiene que relanzarlas.

## b. Cola, en orden

1. **Relanzar la cadena**, en segundo plano: `bash /c/vrp-trabajo/temporales/s242/cadena_atras.sh >> /c/vrp-trabajo/temporales/s242/cadena_atras.log 2>&1`. Retoma sola:
   2024 en los 11, Tupungatito, y los 42 en cuatro grupos (unos cuatro días). Una sola a la vez. Baja a `D:\claude\vrp-chile\vrp-trabajo\temporales\historia_atras\<paso>`.
2. **Codex 19 y las dos laterales:** escribirles que ahora informan a S243. Cuando termine Codex, avisar a `local_fba3fd37-8d67-49ae-8906-7b2a00579c8d`, que espera para mover `D:\codex-vrp-0ac5b898c`.
3. **Mergear los PR de los gráficos** a medida que lleguen: verificador limpio, capturas a 1366 y 375 px, ficha. Ojo con el choque de `index.html` y `vista_grafico.js` con el PR 1487.
4. **27-dic, después de las 13:30 UTC:** NHI, sectores y `aviso-protegidas.yml` tienen que partir por `workflow_run` tras la sombra de las 11:01 UTC. En esa misma corrida, mirar la copia chica: 42 trabajos y
   que las pasadas por volcán no bajen. Si falla: `git revert -m 1 d6e5f2b75`. En la tarde, el cron repite sólo los que fallaron; comprobar que Lonquimay se recuperó.
5. **2024 del primer grupo, al terminar:** armar con `scripts/armar_historia_atras.py` (rama del PR 1487), comparar contra MIROVA con el método de `s242\piloto.py`, mirar un año real en la página y mostrárselo al dueño.
   Trozo 11 (2024-07-19 a 08-07): los archivos de NASA del 31-jul y 1-ago llegan dañados en Láscar y Villarrica; probable en todos. Si el relanzamiento no los arregla, reprocesar el tramo sin esos dos días y marcarlos «sin datos».
6. **Después de 2024, seguir con 2023 y hacia atrás**, un año por vuelta en los 53. El guion tiene la ventana fija en `V=`; copiar los pasos con otro nombre.
7. **30-dic: lectura sellada de la demora de MODIS de día.** No abrir antes `latencia_14dic_salida.txt` ni `latencia_salida.txt`; la hace alguien que no los vio. S242 no los abrió.
8. De arrastre, siguen abiertos: día histórico del 16-ene al 31-ago, sin publicar; plantilla para otro observatorio y titular del código; correos a USGS y GitHub, que manda el dueño; NRT con un merge en medio, sin ver en vivo.

## c. Aprobado por Nicolás

- 2026-12-27: retroceder la historia un año por vuelta en cada volcán; hacer las recomendaciones presentadas ese día (gráficos 1 a 7, sin el 8; mergear el PR 34 de Mirova-v1; no aceptar las cuatro alertas diurnas de septiembre leídas sólo por OCR).
- 2026-12-27: trabajar sin detenerse hasta las 10:00 de Chile (13:00 UTC); después, sólo la vigilancia.
- A45 sigue rigiendo. **Publicar los datos de 2024 todavía pide su sí**: se le ofreció mostrárselos antes.

## d. Decisiones que espera el dueño

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | Publicar la historia de 2024, cuando esté revisada | Sí, con el botón | 27-dic |
| 2 | Si la presentación traía otros gráficos además de la lámina de Villarrica | Pedirle la imagen | 25-dic |

Sólo él puede: revocar el token de GitHub de `settings.json` (sigue ahí, medido el 26-dic), borrar en cron-job.org el despacho de la sombra de los 11, iniciar sesión en Google Earth Engine, y decir si
`D:\codex-vrp-0ac5b898c` se borra en vez de moverse.

## e. Hipótesis y hallazgos

- CONFIRMADO: el detector reproduce a MIROVA hacia atrás. En siete ventanas de 20 días (2005, 2011, 2013, 2015, 2019 y dos de 2024) publica 253 de 256 alertas nocturnas de su archivo v2.5, y da potencia en 16 de 252 pasadas sin alerta.
- CONFIRMADO: ese archivo guarda una sola resolución VIIRS por pasada: comparar por pasada, no por sensor. Está en `D:\claude\vrp-chile\vrp-trabajo\temporales\s230\swir_nhi\osf\`; el recorte de Chile, en `s242\osf_chile.pkl`. No trae Tupungatito.
- CONFIRMADO: costo de un año, 9,5 h de máquina por volcán con los satélites de hoy; menos antes de 2018. Comprimido pesa 0,3 a 1,2 MB por volcán y año (simulado).
- SOSPECHA: Hudson, octubre de 2011, sin detección con MODIS durante su erupción. Puede ser nube o ceniza; sin comprobar.
- Límite conocido: en los preliminares «lo normal» usa 53 días y pasa a 90 al cargar la historia; se iguala en febrero de 2027.

## f. Ya cerrado, no rehacer

- Tanda 9 y las tandas de la historia de los 42: aplicadas. SanPedro se salta a propósito.
- Líneas verticales a la medianoche de Chile: descartadas, parten la noche (las pasadas van de 00 a 08 UTC).
- Renombrar «vía» y «K»: hecho en comparación y en la marca de cambio de detector.

## g. Lecciones (memoria: `feedback_s242_lecciones.md`)

1. En una copia parcial, muchas pruebas fallan por carpetas ausentes: correr sólo las de los archivos tocados y dejar el resto a la CI.
2. Al cambiar un flujo o un texto visible, buscar la prueba que lo fija antes de subir (`test_sombra_34_s172` compara la sombra con su molde): costó una CI de 24 minutos.
3. Un PR con conflicto no corre la CI y no lo dice: mirar `mergeable` si no hay pruebas.
4. Un planificador que recorta con aviso y sin error deja un volcán afuera: contar los volcanes del plan.
5. El mismo rojo en dos volcanes y los mismos días no es pasajero: mirar las fechas antes de llamarlo así.

Qué trabó: las pruebas del tablero demoran varios minutos en este PC, compartido con más de 20 sesiones.

## h. Reglas para S243

Las de la sección h de `BLOQUE_ARRANQUE_S241.md` y `BLOQUE_ARRANQUE_S242.md`: primer nivel; única que mergea; `s241\subir_y_mergear.sh PR RAMA WORKTREE` con el sha en `s238\headN`; ficha con `s236\ficha.py` y su fila en
`s238\fila_X.txt`; agentes con `s241\REGLAS_AGENTES.md` y `s241\wt.sh NOMBRE`; horas con `date -u`; parar bajo 3 GB en C: o D:. Las rutas cortas son de `C:\vrp-trabajo\temporales\`.
Worktrees: `s239-historia` (se reutiliza), `s242-historia-atras` (PR 1487), `s242-graficos` (lateral). No tocar `s228-diahist` ni los 12 sin seguimiento de la raíz.

## i. Prompt para retomar

```
Título: S243 VRP Chile: coordinadora del loop
Eres S243, coordinadora del loop de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Comprueba con get_session("self") que estás en el primer nivel; si no, sepárate.
Lee tasks/BLOQUE_ARRANQUE_S243.md (rama loop/activo) y contrástalo con el remoto: ficha, PR, NRT, disco.
Sigue la cola de la sección b, en orden. No preguntes cada paso; lo científico, legal y de publicación fuera de la sección c es del dueño.
Listo cuando: los gráficos 1 a 7 estén en el sitio, los flujos del 27-dic comprobados, Codex 19 con acta o motivo y 2024 de los 11 mostrado al dueño.
Reglas: sección h. Bitácora C:\vrp-trabajo\temporales\s243\NOTA_VIVA.md. Cierra hacia 550 mil tokens.
```
