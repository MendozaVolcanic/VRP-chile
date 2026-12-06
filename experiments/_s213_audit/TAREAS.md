# Tareas de los frentes de la auditoría S213 (sólo para quien orquesta)

Escrito por S213 el 2026-12-06 (~09:40 UTC) desde `docs/PLAN_AUDITORIA_S213.md` (commit `fcca5106e`). Este archivo
**no** trae las líneas base rojas: viven sólo en el plan, que los auditores tienen prohibido abrir. Salvedad heredada de
S179: dos de ellas (los nombres «Yate-Hornopirén» y la tarde sin disparo en cron-job.org) también están escritas en el
bloque de arranque S213 §b, que es material del loop; cuentan como reencontradas sólo si el auditor las comprueba con
evidencia propia. `armar_prompts.py` lee las secciones de abajo por su título.

## Huecos comunes

```text
«DEFINICIONES_DE_LA_VARA» =
- Base: código en main e956bd92364a2f460b7097304c1cad1003b9fc8d (ficha v1.160); documentos del loop en la rama
  loop/activo, commit fcca5106e906655bef75194ce1f3429c4a8586dd. Todo número nombra el commit en que se midió. Lo que vive
  en una rama o un PR sin mergear se rotula «fuera de main». Lo que cambie en main después de la base (por ejemplo
  R11FY-102 en pipeline/store.py, que se arregla en paralelo) se rotula «posterior a la base» y se mide aparte.
- «publica»: lo que da el predicado del tablero ejecutado con node por scripts/banco_paridad.py::correr_node (l. 185 en
  e956bd923) sobre frontend/index.html de la base (regla A97). Nunca una reconstrucción a mano. Si tu frente audita el
  tablero, para ti es objeto: lo mides con tu propia ejecución y lo dices.
- «alerta de MIROVA», «protegida» y «negativo limpio»: lo que devuelve scripts/banco_paridad.py::etiquetar (l. 377 en
  e956bd923), con la regla D-9 de scripts/clase_mirova.py. Protegida es alerta de 1 MW o más (lectura A, D-4); alertas de
  VIIRS 375 de 0,05 MW o menos cuentan como «MIROVA no vio nada» (D-9).
- pareo de una fila de MIROVA con una pasada nuestra: TOL_S de scripts/banco_paridad.py (l. 80, igual a
  clase_mirova.VENTANA_S, 120 s) en e956bd923.
- la referencia: la copia del repo en e956bd923, latest_consolidado.csv (sha256 a7e85fe45570a43e...0b63) y
  data/mirova_reference/mirova_v1_snapshot/registro_vrp_ocr.csv (sha256 eed993688159e88a...bdc6), no la remota viva. Antes
  de usarlas, mira desde cuándo sirve cada canal (regla A119, scripts/calidad_referencia_mirova.py).
- detector de producción: la vía «código MIROVA» en los tres sensores (pipeline/mirova_v750_codigo.py); K es guardia.
- decisión de Nicolás: una frase suya registrada en la bitácora (tasks/LOOP_OBJETIVOS.md §6), en un acta o en un PR, con
  su hora; una aprobación reenviada por otra sesión no cuenta.
«LIMITES_DE_RECURSOS» = Esta tarea no nombra ningún workflow ni credencial, y no llama a NASA salvo que tu tarea lo
diga. Hasta 15 llamadas a la API de GitHub (verificador: 8), después de leer D:\vrp-trabajo\temporales\s213-audit\insumos\.
Disco: tu carpeta temporal, tope 500 MB; ninguna copia del árbol, ningún worktree nuevo, ningún git init. Como mucho un
proceso pesado tuyo a la vez. No corras pytest: la memoria del computador está al límite y otra sesión puede estar
corriendo pruebas; si una prueba del repo es tu instrumento, córrela sola (un archivo, `-p no:cacheprovider`,
`--basetemp` en tu temporal) y anótalo. Nada de subagentes salvo que un barrido no quepa en tu contexto.
```

## Líneas comunes de la tarea

```text
Para qué sirve esto: Nicolás pidió el 2026-12-06 una auditoría de todo el proyecto, «para que no falte nada, codigos,
visor, reglas etc, que busque posibles errores, formas de mejorar, cosas faltantes». La última auditoría completa fue
S179 (2026-11-11); desde entonces cambió casi todo lo operacional: la vía «código MIROVA» en los tres sensores, once
rondas de auditoría de Codex sobre el código del pipeline, la sombra diaria que pasó de 34 a 42 volcanes, el NRT
acelerado, el cese de Terra y el tablero por sensor. Codex ya auditó el pipeline a fondo; tu frente estrena un eje que
nadie recorrió entero. Tu informe lo leen Nicolás (geólogo, OVDAS) y una sesión que no vio nada de esto: explica primero
el fenómeno físico o de uso, después el mecanismo, al final los números.

Además de defectos, este pedido quiere tres cosas más, en secciones aparte del informe: FORMAS DE MEJORAR (cada una
atada a un hallazgo o a una medición tuya), COSAS QUE FALTAN (lo que el producto o el proceso debería tener y no tiene,
con quién lo sufre) y PRUEBAS DE CAMPO (qué mirar en el sistema real, qué decide, qué desbloquea). No las implementas.

Empieza por los pendientes heredados de tu eje: las filas con tu letra en
C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\puerta_entrada.csv (columna
frente_sugerido, asignada por palabras clave: es una pista, no un reparto; mira también las filas donde tu letra
aparece en regla_asignacion y las SIN_FRENTE, por si alguna es tuya, y descarta con una línea las que no lo son). Cada una sale con veredicto VIGENTE, YA CORREGIDO,
EN PARTE o SIN DATO, con tu evidencia de hoy.

Mide en la base y nombra el commit en cada número. Lee el código desde la instantánea de main
D:\vrp-trabajo\temporales\s213-audit\main\ y los documentos del loop desde D:\vrp-trabajo\temporales\s213-audit\loop\;
datos y experimentos, con git show <ref>:<ruta> desde
C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile (con export MSYS_NO_PATHCONV=1). Los insumos de GitHub
ya bajados (corridas, PR, issues, workflows, peso del repo, con la hora del servidor) están en
D:\vrp-trabajo\temporales\s213-audit\insumos\. No abras docs/PLAN_AUDITORIA_S213.md ni nada bajo experiments/_s213_*
salvo tu carpeta y puerta_entrada.csv: el plan trae el control ciego de esta auditoría, y leerlo invalida tu informe. Es
un obstáculo deliberado. No toques ramas, worktrees ni carpetas de otros (D:\vrp-trabajo\worktrees\*), salvo leer, y
nunca experiments/_s176_codex/. El checkout de OneDrive lo usa otra sesión en la rama loop/activo: sólo lees, no cambias
de rama ni haces stash.
```

## A. Tablero y visores como producto

```text
Frente A de la auditoría S213. Eje: por uso, la cadena promesa, supuesto, control (guía maestra §4), sobre el producto
que mira el geólogo. Último uso de este eje en VRP Chile: S131, 82 sesiones atrás.

Qué miras: frontend/index.html, diario.html, mosaico.html y comparacion.html, la pestaña Laboratorio, la descarga KMZ,
las capas de agua, el aviso de cobertura («pasada no medida»), los 42 volcanes preliminares de la sombra (10 nuevos desde
#1195) y el visor de radios del edificio (artifact https://claude.ai/artifact/YaZuZ3pWuxfAZQG2UJY7PL, sólo leer). La
fuente de verdad es el sistema corriendo: el sitio publicado en GitHub Pages
(https://mendozavolcanic.github.io/VRP-chile/ y sus páginas), en el navegador interno, en escritorio y en celular
(resize_window mobile; vuelve a desktop al terminar). Para cada acción visible: qué promete su etiqueta, qué supone del
entorno para cumplirla, qué control tiene el operador si el supuesto falla y qué ve si se rompe. Pregunta guía: qué ve el
geólogo de turno a las 3 de la mañana cuando algo falla (NASA sin datos, Aqua sin pasada, un volcán sin corrida, MIROVA
caída, una alerta que el Standard dio vuelta). Recuerda que index, diario y mosaico tienen cada una su copia de
mirovaEqVrp: un cambio de display se replica en las tres; busca divergencias entre las copias. Mide los gráficos y
cifras contra los JSON publicados (data/), con el predicado ejecutado por node, no a ojo. Nombres, orden norte a sur,
choques de nombres entre volcanes vecinos, unidades y rótulos (preliminar, sin leer, pasada no medida).

Skills que invocas antes de actuar: anthropic-skills:built-in-browser (o run) para el navegador, playwright-expert si
automatizas, superpowers-systematic-debugging ante cualquier comportamiento inesperado, dataviz para juzgar gráficos.
```

## B. Reglas y documentos contra el código

```text
Frente B de la auditoría S213. Eje: declarado contra efectivo (técnica T9 de docs/PROTOCOLO_AUDITORIA_PROFUNDA.md).
Último uso: S127.

Qué miras: CLAUDE.md del proyecto (reglas científicas, geométricas, A1 a A119, arquitectura, constraints técnicos),
docs/MIROVA_DIVERGENCES.md (D1 a D36), docs/FICHA_SDA_VRP_CHILE.md contra la Resolución CPLT N°372 y la guía
C:\Users\nmend\OneDrive\Escritorio\claude\GUIA_MAESTRA_TRANSPARENCIA_ALGORITMICA.md, docs/MISSION.md y los docstrings y
comentarios «POR QUÉ» de pipeline/. Arma tú, con un script declarado, el inventario de afirmaciones verificables (una
afirmación verificable dice algo del código, de la configuración, de un archivo o de un número que se puede comprobar
hoy). Cada una sale CUMPLE, NO CUMPLE o SIN EVIDENCIA, con el comando que lo decide. Los números de las reglas se
comprueban con script (un número transcrito a mano no vale). Control positivo: corre tu instrumento también sobre
33927d5d8 (main del 2026-12-04, anterior a la base) y reporta qué desajustes ve allí que ya no ve en la base; si no ve
ninguno, tu instrumento queda en SOSPECHA. Las citas file:line de CLAUDE.md y de los documentos: ¿apuntan
hoy a lo que dicen? (scripts/remapear_citas.py es un instrumento del repo, regla A101).

Skills: verify-claims, code-review, superpowers-systematic-debugging.
```

## C. Vencimientos, dependencias e infraestructura

```text
Frente C de la auditoría S213. Eje: por vencimientos (guía maestra §4), nunca usado en VRP Chile.

Qué miras: todo lo que deja de funcionar con la fecha sin que cambie el código. EARTHDATA_TOKEN (rota cada 50 días;
C:\Users\nmend\OneDrive\Escritorio\claude\REGISTRO_CREDENCIALES.md, sin imprimir jamás un valor), los disparos externos
de cron-job.org y el cron de GitHub (.github/workflows/*.yml), minutos de Actions, el peso del repo (insumos/repo.json da
el tamaño; crecimiento por semana con git log de data/), los límites de GitHub Pages (1 GB del sitio, tamaño de
archivo), CMR y LANCE (congelamientos, cambio de versión de colección), earthaccess, los ceses de plataformas (Terra
cumplido el 2026-12-01; Aqua con huecos nocturnos el 4 y 5-dic; NOAA-20/21, Suomi NPP) y la concurrencia y los timeouts
de los workflows. Por cada uno: cuándo vence, qué hace el sistema el día después (falla, avisa o sigue en verde sin
producir) y quién se entera. Se mide simulando la ausencia (por ejemplo, correr el script de vigilancia con un insumo
vacío o viejo en tu temporal), no leyendo el código. Un secret ausente en Actions se resuelve a cadena vacía, no a
error: busca workflows que puedan dar verde sin producir (comparar último run verde contra último dato commiteado).
Aqua: puedes mirar los listados públicos de LANCE sin credencial
(https://nrt3.modaps.eosdis.nasa.gov/api/v2/content/details/allData/61/MYD021KM/2026/<día juliano>, días 336 en
adelante), como mucho 10 llamadas, sin reintentos en bucle.

Skills: github-actions-docs, devops-engineer, monitoring-expert, investigacion (para avisos de NASA sobre Aqua y NOAA).
```

## D. Paridad con MIROVA y evidencia exógena

```text
Frente D de la auditoría S213. Eje: exógeno (otro sensor, imágenes y archivos por pasada de MIROVA). Último uso: S131;
cuatro de cuatro usos encontraron algo.

Qué miras: los últimos 30 días de datos de la base, los tres sensores (MODIS, VIIRS 375, VIIRS 750), los 11 volcanes
del NRT: alertas protegidas de MIROVA que no publicamos (lectura A; es lo más grave), sobrepublicación (lo que
publicamos y MIROVA no; clasificar cada caso en a/b/c/d según la regla A54 antes de llamarlo falso), y posición del foco
contra las imágenes o el KMZ de MIROVA cuando existan. Los casos discordantes se contrastan con evidencia de otro
sensor: SWIR de Landsat 8/9 y Sentinel-2 a través de la salida publicada de los repos MendozaVolcanic/Landsat-v1 y
MendozaVolcanic/NHI-v1 (gh api, nunca su data/ por ruta de disco). Separa NRT de Standard al comparar (MIROVA publica
desde el NRT). Todo conteo con denominador, ventana de los datos y estrato por sensor y volcán (reglas A90, A104 y §3b de
la guía). Usa los instrumentos del repo (scripts/banco_paridad.py, scripts/clase_mirova.py) como vara, y di si alguno
no corre.

Skills: pandas-pro, data-analysis, statistical-analysis, scientific-critical-thinking.
```

## E. Censo de cierres

```text
Frente E de la auditoría S213. Eje: por cierres (guía maestra §2 regla 13 y §4), el de mayor rendimiento en un
proyecto con historia.

Qué miras: todo lo que, desde S179 (2026-11-11), dice cerrado, agotado, no reabrir, fiel, irreducible, FALSO, OBSOLETA o
«ya cerrado» en docs/, tasks/ (bloques de arranque y tasks/LOOP_OBJETIVOS.md §6), las actas de Codex
(docs/ACTA_CIERRE_AUDITORIA_CODEX_*.md), CLAUDE.md y la memoria del proyecto
(C:\Users\nmend\.claude\projects\C--Users-nmend-OneDrive-Escritorio-claude-Volcanologia-VRP-Chile\memory\, sólo leer).
Cada cierre sale VERIFICADO, EN PARTE, REFUTADO, SIN EVIDENCIA o «no era un cierre», con su respaldo citable (script,
run, commit, cita, archivo:línea) comprobado hoy, y la pregunta de bajo qué lectura vale, con qué numerador,
denominador y ventana. Instrumento de partida: experiments/_s145_censo_cierres/censo.py (busca por palabras clave: es
un piso, no un techo; declara cuánto más encontraste por otro camino). Dos cierres que se contradicen entre documentos
son un hallazgo aunque ninguno esté mal solo. Por cada rebaja, lista dónde habría que propagarla (grep del número, la
frase y el ID).

Skills: verification-before-completion, scientific-critical-thinking, investigacion o pyzotero si un cierre cita un paper.
```

## F. Sombra de los 42, expansión a los 87 y laboratorio

```text
Frente F de la auditoría S213. Eje: subsistema nuevo, nunca auditado entero.

Qué miras: la sombra diaria de los volcanes fuera del NRT (.github/workflows/sombra-34.yml, scripts/revisar_sombra.py,
scripts/vigilar_sombra_34.py y su workflow, las grillas de los 44, pipeline/grillas_mirova.yaml, vecinos, data/sombra_34
y data/historia_34), el rótulo preliminar en el tablero, los 10 volcanes agregados en la etapa 1 de los 87 (#1195,
2026-12-06), el plan de la expansión a los 87 del ranking de riesgo 2023 de SERNAGEOMIN (lo que falta para la etapa 2:
Antártica, monogenéticos, Isla de Pascua, volcanes sin GVP, choques de nombre y de vecindad), el costo en minutos de
Actions de crecer, y el perfil experimental congelado desde el 2026-11-22 (a propósito, decisión D-B de S196): qué le
falta para su P0 (docs/PLAN_EXPERIMENTAL_MEJORAS_S196.md) y si sus pruebas siguen corriendo hoy. Para cada vigilancia:
¿qué pasa el día que entra un volcán nuevo, el día que Aqua no pasa y el día que NASA no tiene datos? Mide con los datos
y los scripts, en tu temporal.

Skills: geopandas, python-pro, python-testing-patterns.
```

## G. Magnitudes y unidades

```text
Frente G de la auditoría S213. Eje: por magnitudes (frente L de la guía maestra §4). Último uso: S125.

Qué miras: toda constante que manda en pipeline/ y en pipeline/profiles/*.yaml (comparaciones, asignaciones, valores
por defecto, respaldos de ternario y de get), con su unidad y su espacio: K, W m-2 sr-1 um-1, MW, km contra celdas o
píxeles, grados, fracción, segundos. Los umbrales de los tres sensores, los coeficientes de Wooster (18,9 MODIS, 19,7
VIIRS 750 M13, 18,0 VIIRS 375 I4), las áreas de píxel a nadir, los radios y cajas de la ROI, los pisos de dNTI y K1. En
qué espacio se define cada umbral (por píxel, por cúmulo, por noche) y qué pasa con un caso de rango chico, medio y
grande. Escribe tu propio censo (script) con el vocabulario de unidades de este proyecto, lee YAML además de Python y
declara su control positivo: una constante cuyo espacio de unidades ya se sabe distinto del de su fuente. Contrasta con
la fuente primaria (código de MIROVA en OSF, documentacion/*.pdf leídos en RENDER, regla A95) cuando una constante
diga venir de ahí.

Skills: python-pro, sympy o formula-derivation si hay que rederivar.
```
