# Bloque de arranque S245 (escrito por S244, 2026-12-27)

S244 coordinó el 2026-12-27 de 16:55 a 19:23 UTC y cerró por contexto (unos 590 mil). Bitácora con horas: `C:\vrp-trabajo\temporales\s244\NOTA_VIVA.md`.
**Verificar todo antes de creerlo.** Las rutas cortas son de `C:\vrp-trabajo\temporales\`.

## a. Todo en una pantalla

| Qué | Estado (19:23 UTC) | Evidencia |
|---|---|---|
| main | ficha v1.427, CI verde antes del merge | `4ed2181dd` (PR 1487) |
| Mapa en el mosaico | **hecho**, visto en el sitio con los 53 volcanes, 1366 y 375 px | PR 1497, `c7d1cd771`, ficha v1.424; tres vueltas de verificador |
| Tarjeta: «no vio calor» falso | **hecho**; 6 de 33 frases corregidas (hallazgo V19-B1-701 de Codex) | PR 1500, `0ab1eb2d8`, ficha v1.425 |
| Historia de 2024 de diez volcanes | **publicada** y vista en el sitio (Villarrica 1366 px, Isluga 375 px, sin errores): 42.597 pasadas, igual a la muestra aprobada; faltan sólo el 31-jul y el 1-ago de 2024 | PR 1487, `4ed2181dd`, ficha v1.427; `s244\verif_2024` |
| Tupungatito 2024 | corriendo en GitHub: 11 listos, 1 rojo (el de julio y agosto), 10 por terminar | run 52152406432; el tramo sin los dos días dañados va aparte, run 52159226129 |
| Respaldo de los preliminares | **estreno visto**: repitió justo los cuatro incompletos y saltó 38 | run 52152127424 |
| Landsat térmico (laboratorio) | en main, sin mostrarse en el tablero; tanda 1 leída, 118 de 118 noches | PR 1498 y 1499, `2b481f944`, ficha v1.426; PR 1501 en borrador, `b126921ed` |
| Codex, ronda 19 | pase ciego A y B y confrontación A listos; falta la confrontación B (cupo desde las 21:51 UTC) y el acta | `s238\codex_r19`; sesión `local_b234ab14-7613-42dd-a240-4d7241a892db` |
| Alerta 1496 | cerrada sola | |
| Sesiones cerradas | 47 archivadas; S238 queda porque Codex 19 cuelga de ella | |
| Disco | C: 23 GB, D: 9,5 GB (la cadena se detiene bajo 3; Codex no parte bajo 4) | |

**Al cerrar, S244 detuvo la cadena de la historia en el PC**; el run de Tupungatito sigue solo en GitHub.

## b. Cola, en orden

1. **Relanzar la cadena**, una sola y en segundo plano: `bash /c/vrp-trabajo/temporales/s242/cadena_atras.sh >> /c/vrp-trabajo/temporales/s242/cadena_atras.log 2>&1`. Siguen Tupungatito (al bajar, sumar el run 52159226129 con `s187_tanda2\bajar_trozos.sh` de D: a `2024_tupungatito_hueco`) y los 42 en
   cuatro grupos. **OJO, 31-jul y 1-ago de 2024:** varios L1B llegan dañados desde NASA (fallan igual 12 horas en 9 máquinas), y el trozo entero se pierde. En cada grupo, despachar aparte el tramo sin esos dos días
   (modelo: `s244\ventanas.env`; se baja con `s244\espera_hueco.sh`, cambiando el run y la carpeta) y agregar `relanzado <run>` a `s242\cadena_atras.estado` para no gastar una hora en repetirlo.
2. **Landsat, PR 1501:** verificador corto (`s244\verif_landsat`), ficha, merge; después lanzar la tanda 2: `gh workflow run termico-noches.yml -f desde=2022-09-01 -f hasta=2025-12-27` con `previa` vacío, fuera de
   03 a 13 UTC. Son 332 noches, a unos 5 segundos cada una. Pregunta que contesta: si la subida lenta de Chillán (5 a 15 °C entre enero y septiembre) se repite cada año. Decirle a la sesión
   `local_c75baa57-d586-4e1a-b257-fb1d4d84d450` que ahora informa a S245.
3. **Codex 19:** acta. De B-03 y B-04 (gravedad 2): el globo del mapa dice «Nublado» sin aclarar que lo dice un modelo, y la tarjeta se ve igual con cielo despejado que sin dato de nubes. Arreglarlos con prueba. Al
   terminar, archivar S238 y la sesión de Codex.
4. **Publicar Tupungatito 2024** y después cada grupo de preliminares: `s243\pareo2024.py`, `scripts/armar_historia_atras.py --aplicar`, verificador, ficha, merge, ver en el sitio.
5. **Vuelta 2023**, al terminar toda la de 2024: `bash s243/cadena_anio.sh 2023`. Nunca dos cadenas a la vez.
6. **30-dic: lectura sellada de la demora de MODIS de día.** No abrir antes `latencia_14dic_salida.txt` ni `latencia_salida.txt`; la hace alguien que no los vio. S244 no los abrió.
7. De arrastre, abiertos: día histórico del 16-ene al 31-ago sin publicar (única copia en `s231\diahist_antes_sep`, **no borrar**); plantilla para otro observatorio y titular del código; correos a USGS y GitHub, que
   manda el dueño; NRT con un merge en medio, sin ver en vivo.
8. Menores: en «Desde 2024» la franja de las dos noches sin datos mide unos 3 px y no lleva rótulo; no se marcan los días en que faltó un solo satélite (NOAA-20 el 4 y 5-feb, Suomi NPP 27 días de 2024); `archivo.html` usa su
   propia paleta; `comparacion.html` se desborda a 375 px; la portada no carga con el almacenamiento del navegador bloqueado; el aviso de 1 MW calla hasta 7 días si la tabla de MIROVA se detiene.

## c. Aprobado por Nicolás

- 2026-12-27: publicar la historia de 2024 cuando termine y esté revisada (vale para Tupungatito y los preliminares de esa vuelta); retroceder un año por vuelta en los 53.
- 2026-12-27: mapa del mosaico con foto satelital detrás: hecho. **Sólo en VRP Chile: los cambios del mosaico no van a Mirova-v1.**
- 2026-12-27: historia de NHI y Landsat térmico de al menos un año, partiendo por Láscar, Chillán y Villarrica. NHI ya la tenía.
- 2026-12-27: la coordinadora responde a las sesiones laterales y decide según su recomendación; archiva las de VRP Chile que cierren.
- A45 sigue rigiendo. No borrar fuera de la lista de «S1 Workspace» (`local_b3b2ea9c-970e-4615-a494-0d16b0a395c7`).

## d. Decisiones que espera el dueño

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | Nevados de Chillán: la distancia se mide desde el punto del catálogo, y el cráter Nicanor está unos 400 m al sur. ¿Medir desde el Nicanor? | Sí, con propuesta medida antes: mueve distancias publicadas. El calor de VIIRS se agrupa a 0,7 u 0,9 km al suroeste del punto | 27-dic |
| 2 | Borrar capturas y versiones intermedias del congreso en D: (cerca de 5,6 GB, irreversible) | Sí, por la lista de S1 Workspace | 27-dic |
| 3 | Si la presentación traía otros gráficos además de la lámina de Villarrica | Pedirle la imagen | 25-dic |

Mirova-v1, PR 35: **resuelto, no se mergea** (queda abierto; no volver a ofrecerlo).
Sólo él puede: revocar el token de GitHub de `settings.json` (sigue ahí, medido el 27-dic), borrar en cron-job.org el despacho de la sombra de los 11 e iniciar sesión en Google Earth Engine.

## e. Hipótesis y hallazgos

- CONFIRMADO: 2024 de noche contra el archivo de MIROVA, nueve volcanes: el verificador cuenta 3.035 de 3.113 alertas y 666 de 670 de 1 MW o más; S244, 3.000 de 3.062 y 659 de 661 sin contar las que no tienen pasada. No se
  aclaró por qué difieren. Las filas de 13 a 14 UTC de ese archivo son de día aunque digan noche.
- CONFIRMADO: en los 11, la posición publicada y la distancia al cráter coinciden en toda la historia; en unos preliminares, pasadas de noviembre de 2026 usan la coordenada anterior a la corrección (`s244\origen.py`).
- CONFIRMADO: Landsat de noche ve la lava de Chillán (90 °C sobre los controles el 18-oct). **La serie no sirve todavía para afirmar cambios lentos en Chillán**: los controles se mueven con el cráter (0,59, límite 0,5).
- SOSPECHA: que esa subida lenta sea estacional. La contesta la tanda 2.
- SOSPECHA: Hudson, octubre de 2011, sin detección con MODIS durante su erupción. Sin comprobar.

## f. Ya cerrado, no rehacer

- Reintentar los L1B del 31-jul y 1-ago de 2024: 9 de 9 trozos fallan igual entre 02:30 y 14:54 UTC.
- Variante NHI sin restricción: fuera (PR 1458). Columna del detector anterior: 0 de 29.063 pasadas cambian. `C:\vrp-trabajo` no se mueve.

## g. Lecciones (memoria: `feedback_s244_lecciones.md`)

1. Una vista nueva se prueba cambiando el **alto** de la ventana y con toda la historia, no sólo el ancho: el mapa se recortaba.
2. «No publica en la cumbre» no es «no vio calor»: antes de escribir una negación, mirar qué casos junta el cero.
3. Un veredicto con 10 o 12 tomas cambió al llegar las que faltaban, en los dos sentidos: decir cuántas faltan antes de dar un «sirve».
4. Apilar las ramas y mergear sólo la de arriba ahorra 20 minutos de CI por PR.

Qué trabó: el modo automático no deja mergear en otro repo público (Mirova-v1), ni con delegación; y la CI tarda unos 20 minutos por PR.

## h. Reglas para S245

Primer nivel, no anidada (`detach_session("self")`). Única que mergea, con `s241\subir_y_mergear.sh PR RAMA WORKTREE` y el sha en `s238\headN`. Ficha con `s236\ficha.py` y su fila en `s238\fila_X.txt`. Agentes con
`s241\REGLAS_AGENTES.md` y `s241\wt.sh NOMBRE`; verificador limpio en otro modelo. A45, A47, `git add` por archivo, horas con `date -u`, parar bajo 3 GB en C: o D:. Repo público: sin citas del dueño ni de contactos. Español de
Chile con tú, sin guiones largos ni medios, sin la palabra vetada p-i-c-o. Worktrees ya en main, se pueden quitar: `s242-graficos`, `s244-mapa`, `s244-otra-banda`, `s244-merge-landsat`, `s244-landsat-termico` (274 MB en
total). No tocar: `s228-diahist`, `s244-termico-tanda1` (PR 1501) ni los 12 archivos sin seguimiento de la raíz.

## i. Prompt para retomar

```
Título: S245 VRP Chile: coordinadora del loop
Eres S245, coordinadora del loop de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Comprueba con get_session("self") que estás en el primer nivel; si no, sepárate con detach_session("self").
Lee C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\tasks\BLOQUE_ARRANQUE_S245.md (rama loop/activo) y contrástalo con el remoto: ficha, PR, NRT, disco.
Sigue la cola de la sección b, en orden. No preguntes cada paso y responde tú a las sesiones laterales; lo que no esté en la sección c y sea científico, legal o de publicación es del dueño.
Listo cuando: el PR 1501 esté en main y la tanda 2 leída, Codex 19 con acta, Tupungatito 2024 en el sitio y la cadena de los preliminares andando.
Reglas: sección h. Bitácora C:\vrp-trabajo\temporales\s245\NOTA_VIVA.md. Cierra hacia 550 mil tokens; si no alcanza, deja el bloque S246.
```
