# Bloque de arranque S247 (escrito por S246, 2026-12-28)

S246 coordinó el 2026-12-28 de 03:10 a 13:25 UTC y cerró por contexto (unos 660 mil). Bitácora con horas: `C:\vrp-trabajo\temporales\s246\NOTA_VIVA.md`.
**Verificar todo antes de creerlo.** Las rutas cortas son de `C:\vrp-trabajo\temporales\`.

## a. Todo en una pantalla

| Qué | Estado (13:20 UTC del 28-dic) | Evidencia |
|---|---|---|
| main | ficha v1.441, NRT verde 12:10 | `7aa704ab6` |
| Zoom de los mapas del mosaico | **PR 1519 en borrador, CI corriendo**, listo para mergear | `1db9ca5f6`, ficha v1.442, `s238\head1519` ya escrito |
| Comparación con MIROVA de día y de noche | **hecha**, cifras recalculadas por un verificador | `tasks/S246_COMPARACION_MIROVA.md` |
| Aviso diario si publicamos 0,5 MW o más y MIROVA dio 0 | **en main** y corriendo; 0 avisos hoy | PR 1512, v1.438 |
| La tabla de MIROVA se baja por una segunda vía si la primera cae | **en main**; la segunda vía sólo se vio en pruebas | PR 1514, v1.439 |
| Mosaico: alterna tarjetas y mapa, 53 volcanes por pantallas, datos más grandes, sin tic ni aviso de colores | **en main** y visto en el sitio (pantallas 1 y 2) | PR 1517, v1.440 |
| Chillán: distancia desde el Nicanor, sólo en el tablero | **en main**; falta mirarla en el sitio | PR 1517, v1.441 |
| Barrido de huecos | leído: Michinmahuida quedó en «borde», sin aviso | run 52210141418 |
| Copias borradas | 2.028 MB, 645 archivos que están en GitHub | `D:\claude\vrp-chile\vrp-trabajo\temporales\COPIAS_BORRADAS_2026-12-28.csv` |
| Preliminares 2024, grupo a (12 volcanes) | corriendo en GitHub: 226 de 253 tramos, 0 rojos | run 52168601576 |
| Disco | C: 18 GB, D: 21 GB | la cadena se detiene bajo 3 |

**Al cerrar, S246 detuvo la cadena de la historia en el PC**; el run del grupo a sigue solo en GitHub.

## b. Cola, en orden

1. **Mergear el PR 1519** al quedar verde: `bash /c/vrp-trabajo/temporales/s241/subir_y_mergear.sh 1519 s246-zoom /c/vrp-trabajo/worktrees/s246-zoom`. Después mirar en el sitio el zoom, el Nicanor en Chillán y las
   5 pantallas (`s246\rota\vivo.py` sirve de base) y quitar el worktree `s246-zoom`.
2. **Relanzar la cadena**, una sola y en segundo plano: `bash /c/vrp-trabajo/temporales/s242/cadena_atras.sh >> /c/vrp-trabajo/temporales/s242/cadena_atras.log 2>&1`. Un reinicio del PC la corta.
3. **Archivo para OVDAS** (aprobado, sección c): publicar un CSV en dirección fija, actualizado con cada corrida: `volcan, sensor, hora_utc, vrp_mw, distancia_km, ubicacion` (cumbre o lejana)`, version` (provisoria o
   definitiva)`, actualizado_utc`; otro con la historia; los preliminares aparte; nada experimental. La clave es volcán + sensor + hora UTC: si la pasada vuelve, se actualiza y no se duplica. Usar el predicado del tablero, no
   otro. Decir en qué punto se mide la distancia (en Chillán, el Nicanor en el tablero y el catálogo en los datos: resolverlo antes de publicar). Prueba, verificador, ficha.
   El **programa que llena la base** corre en un PC de OVDAS cada 15 minutos y espera los datos de la sección d.
4. **Al completar el grupo a:** armar con `scripts/armar_historia_atras.py` (worktree con `/data/historia_atras/`, `/experiments/_s180_reemplazo_via/` y `/experiments/_s231_clase/`), comparar con 2025 como `s245\tup_cmp.py`,
   verificador, ficha, merge y ver en el sitio con `s245\vivo_tup.py`. Lo mismo con b, c y d. Después, `bash s243/cadena_anio.sh 2023`. Nunca dos cadenas.
5. **30-dic: lectura sellada de la demora de MODIS de día.** S246 vio ese dato por error (`s246\causas.txt`): **ni S246 ni quien lea ese archivo puede hacerla**. Darla a un agente limpio con el criterio ya escrito; no abrir antes
   `latencia_14dic_salida.txt` ni `latencia_salida.txt`.
6. Próximo control semanal: abrirá un issue por 4 defectos reales en `historia_34` (Aqua el 28-may 05:45 en Lautaro, MonteBurney y Reclus; día y noche en MonteBurney el 4-ago 21:25).
7. Menores: `diario.html` usa `sessionStorage` sin `try`; el visor NHI dibuja la tabla de MIROVA sin separar lo lejano; una pasada «borde» puede volver a «otro» si falla bajar un vecino, y esa descarga no tiene plazo propio;
   `cobertura-sombra-34.yml` no fija la rama; `audit-weekly.yml` y `vigilancia-sombra.yml` bajan la tabla de MIROVA sin la segunda vía; `experimental/beyond-mirova.html` mide Chillán desde el catálogo; el KMZ con el
   Nicanor no se abrió en Google Earth; 2024 con el Nicanor no se miró en navegador.
8. De arrastre: día histórico del 16-ene al 31-ago sin publicar (única copia en `s231\diahist_antes_sep`, **no borrar**); plantilla para otro observatorio y titular del código; correos a USGS y GitHub, que manda el dueño; NRT con
   un merge en medio, sin ver; días de 2024 en que faltó un solo satélite, sin marcar; `archivo.html` con su propia paleta; el aviso de 1 MW calla hasta 7 días si la tabla de MIROVA se detiene.

## c. Aprobado por Nicolás

- 2026-12-28: **publicar el archivo con los datos para OVDAS**, y que un programa llene la base de ellos sin copiar a mano. Sólo sensor, hora, VRP y distancia, más lo necesario para no confundir; nada experimental.
- 2026-12-28: zoom de los mapas con ajuste guardado, rotación del mosaico, tamaños, sin tic ni aviso de colores, Nicanor sólo en la distancia que se muestra (nunca mover `vent_lat/vent_lon`: corre la caja sensible de VIIRS 375).
- 2026-12-28: borrar las copias exactas que ya están en GitHub (hecho). Para más espacio: tabla nueva y su sí.
- 2026-12-27: publicar la historia de 2024 cuando esté revisada (vale para los preliminares de esa vuelta); retroceder un año por vuelta en los 53.
- 2026-12-27: los cambios del mosaico no van a Mirova-v1 (su PR 35 no se mergea). La coordinadora responde a las laterales y archiva las que cierren.
- A45 sigue rigiendo. No borrar fuera de la lista de «S1 Workspace» (`local_b3b2ea9c-970e-4615-a494-0d16b0a395c7`).

## d. Decisiones y datos que espera el dueño

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | Qué base usa OVDAS, nombre de la tabla y columnas, y si guardan ceros y hora UTC o de Chile | Una captura basta | 28-dic |
| 2 | Qué PC de OVDAS queda siempre encendido, con internet y permiso para escribir en la base | La clave la escriben ellos en su PC, nunca en el repo; probar primero en una copia | 28-dic |
| 3 | Período en paralelo con el scraper antes del cambio | 30 días; se cambia si no se pierde ninguna alerta de 1 MW o más ni hay huecos de más de 6 horas | 28-dic |
| 4 | Quién recibe los avisos y quién es titular y suplente del sistema | Definirlo antes de apagar el scraper; hoy avisa sólo a GitHub | 28-dic |
| 5 | Si la presentación traía otros gráficos además de la lámina de Villarrica | Pedirle la imagen | 25-dic |

Sólo él puede: renovar el permiso de NASA (vence el **2027-01-22**, hacerlo antes del 15), revocar el token de GitHub de `settings.json` (sigue ahí, medido el 28-dic), borrar en cron-job.org el despacho de la sombra de los 11 e
iniciar sesión en Google Earth Engine.

## e. Hipótesis y hallazgos

- CONFIRMADO: alertas de 1 MW o más de la tabla de MIROVA que publicamos: noche 573 de 574 (1-mar a 27-dic); día 148 de 156 (desde el 1-sep), las 8 que faltan en Nevados de Chillán.
- CONFIRMADO: 19 de los 23 desacuerdos de día en Chillán quedan entre 0,75 y 1,35 del umbral. El reflejo está descartado (23 a 130 grados). NRT contra Standard explica uno (28-nov 21:10).
- CONFIRMADO: las 5 alertas nocturnas del 28-sep al 3-oct que sólo trae el OCR son focos lejanos, vistos en la imagen de MIROVA.
- CONFIRMADO: 247 de 778 pasadas lejanas de noche tenían además un píxel caliente dentro del radio; en 53 jornadas fue la única señal del cráter. El tablero ya lo marca (`cumbre.js`).
- SOSPECHA: la dispersión de MODIS con el satélite muy inclinado (mediana 1,22 sobre 50 grados) viene de cómo se reparte el píxel en la grilla.
- SOSPECHA: Hudson, octubre de 2011, sin detección con MODIS durante su erupción.

## f. Ya cerrado, no rehacer

- «El producto rápido de NASA explica la dispersión de MODIS»: no; el error mediano de noche es 0,126 con uno y 0,128 con el otro (57 pares).
- Nota de calor en el cráter cuando un foco lejano lo tapa: ya existe desde S194.
- Origen de la clase desde el Nicanor (variante B): daría 2 pasadas de 2024 a unos 5 km como cumbre; se eligió sólo la distancia.
- De S246 hacia atrás: ver la sección f de `tasks/BLOQUE_ARRANQUE_S246.md`.

## g. Lecciones (memoria: `feedback_s246_lecciones.md`)

1. Antes de proponer algo nuevo en el tablero, buscarlo en `frontend/`: se ofreció una nota que existía.
2. Antes de tocar `volcanes.js`, correr las pruebas de sus lectores en `scripts/`: no aceptan llaves anidadas, y la poda del sitio perdía los 11.
3. Un script de demora imprime todos los sensores: excluir lo sellado antes de correrlo.
4. C: puede llenarse por la memoria de otra sesión (un servidor vite llegó a 26 GB): mirar los procesos antes de borrar.

Qué trabó: un reinicio del PC cortó la cadena y a un agente; tres errores 503 de GitHub; comandos largos.

## h. Reglas para S247

Primer nivel, no anidada (`detach_session("self")`). Única que mergea, con `s241\subir_y_mergear.sh PR RAMA WORKTREE` y el sha en `s238\headN`. Ficha con `s236\ficha.py` y su fila en `s238\fila_X.txt`. Agentes con
`s241\REGLAS_AGENTES.md` y `s241\wt.sh NOMBRE`; verificador limpio en otro modelo. A45, A47, `git add` por archivo, horas con `date -u`, parar bajo 3 GB en C: o D:. Repo público: sin citas del dueño ni de contactos. Español de
Chile con tú, sin guiones largos ni medios, sin la palabra vetada p-i-c-o. Comandos de cerca de un minuto. No tocar: worktrees `s228-diahist`, `s242-historia-atras` y `mirova-v1-etiquetas`, los 12 archivos sin seguimiento
de la raíz, ni el puerto 5191 (lo usa la sesión NT 168).

## i. Prompt para retomar

```
Título: S247 VRP Chile: coordinadora del loop
Eres S247, coordinadora del loop de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Lo primero: comprueba con get_session("self") que estás en el primer nivel; si no, sepárate con detach_session("self").
Lee C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\tasks\BLOQUE_ARRANQUE_S247.md (rama loop/activo) y contrástalo con el remoto: ficha, PR, NRT, disco.
Sigue la cola de la sección b, en orden: PR 1519, cadena, archivo para OVDAS, grupo a de 2024. No preguntes cada paso; lo que no esté en la sección c y sea científico, legal o de publicación es del dueño.
Listo cuando: el zoom esté visto en el sitio, la cadena ande con una sola copia, el archivo para OVDAS esté publicado y comprobado, y el grupo a esté publicado y visto.
Reglas: sección h. Bitácora C:\vrp-trabajo\temporales\s247\NOTA_VIVA.md. Cierra hacia 550 mil tokens; si no alcanza, deja el bloque S248.
Al empezar, recuérdale a Nicolás el token de GitHub de settings.json.
```
