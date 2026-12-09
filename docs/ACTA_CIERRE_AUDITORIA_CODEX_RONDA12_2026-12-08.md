# Acta de la auditoría externa con Codex, ronda 12

**Aprobada por Nicolás el 2026-12-09 con todas las recomendaciones** (respuesta a S216: «A y luego continúa con todo»). Escrita por S215 el 2026-12-08 a partir del pase ciego y la
confrontación de Codex del frente Z y del veredicto de su verificador Claude de contexto limpio. Nicolás aprobó lanzar
la ronda el 2026-12-08 («Sí, ronda 12»). Como las rondas 10 y 11, la ronda 12 tuvo un solo frente y no hizo cierre
informado aparte: esta acta lo reemplaza. Las decisiones de la tabla «Acta» se aprobaron tal como venían recomendadas; cada
arreglo va en su propio PR con prueba que falla antes y verificador limpio.

## Por qué existe este documento

Entre el 3 y el 8 de diciembre entraron a `main` unos cuarenta cambios: un candado antes de reemplazar historia
publicada, un plazo de lectura en la descarga de NASA, un aviso por sensor cuando faltan las noches de una plataforma,
el rótulo «la referencia de MIROVA aún no llega a esta pasada», el barrido de huecos con corte de fecha y para los 42
de la sombra, la poda del sitio de Pages, el arreglo de R11FY-102 en `pipeline/store.py` y la cobertura y vigilancia de
la sombra. Cada uno dice arreglar algo. Lo que importa al operador es si el arreglo cubre de verdad el caso que dice
cubrir, con qué límites, y si por su culpa algo que antes avisaba ahora calla. Un aviso o un candado que no puede
dispararse es peor que no tenerlo, porque da confianza falsa. El **frente Z** preguntó eso sobre el código ya
arreglado: ocho cambios (P1 a P8) y, de segundo orden, la copia de la referencia de MIROVA tras cada NRT y el vigía del
disparador externo.

## Qué se cerró y sobre qué

| Qué | Valor |
|---|---|
| Copia auditada | main `af8fd6368` (v1.195, merges hasta #1236). El código no cambió entre esa copia y `origin/main` `a1d095530`, así que las líneas citadas valen hoy |
| Registro | 12 hallazgos del auditor (R12FZ-101 a 111 del pase ciego y R12FZ-112 de la confrontación) más 1 del verificador (R12FZ-V201): `D:\codex-vrp\_salida\ronda12\fz_r12\hallazgos.csv` y `hallazgos_pase_ciego.csv` (fuera del repo) |
| Informe del auditor | `D:\codex-vrp\_salida\ronda12\fz_r12\INFORME.md` (GPT-6, agente Codex, sin red); lectura en `cobertura_lectura.md`; cruce con las rondas anteriores en `confrontacion.csv` |
| Corridas | pase ciego de 22:47 a 23:10 UTC y confrontación de 23:12 a 23:24 UTC del 2026-12-08, las dos con salida 0 (`D:\vrp-trabajo\temporales\s215\r12\corridas\`, archivos `.inicio` y `.fin`); señuelo del sandbox: 0 fallas de 26 comprobaciones en cada perfil; cupo de Codex al terminar: ventana 34 %, semana 21 % (`D:\vrp-trabajo\temporales\s215\r12\INFORME.md`) |
| Veredicto | `D:\vrp-trabajo\temporales\s215\verif_r12\VEREDICTO.md`: 3 CONFIRMADO (uno es el hallazgo propio V201), 10 EN PARTE, 0 REFUTADO; sus sondas y salidas están en la misma carpeta |
| Conteos de esta acta | `D:\vrp-trabajo\temporales\s215\s215-acta-r12\contar_r12.py` y su salida `contar_r12_salida.txt` (lee el registro y el veredicto, y comprueba que el código no cambió desde `af8fd6368`) |

## Conteo (gravedad del verificador)

| Frente | Gravedad 3 o más | Gravedad 2 | Gravedad 1 |
|---|---|---|---|
| Z, qué cubren los arreglos del 3 al 8 de diciembre | 0 | 9 | 4 |

El auditor había puesto una de gravedad 5 (R12FZ-105), dos de 4 (101 y 112), seis de 3, dos de 2 y una de 1. El
verificador bajó 11 de las 12 y dejó igual sólo la 107.

## Lo que decide la ronda

**Ningún arreglo hizo perder ni inventó una alerta en los datos publicados que se midieron, y ningún hallazgo llega a
gravedad 3.** Los 12 mecanismos del auditor existen; el verificador reprodujo 10 con una sonda y confirmó los otros dos
(106 y 110) leyendo el código. Ninguno sube a gravedad 3 por una de tres razones: no hay caso real en lo publicado (es
latente), el camino real del workflow no pasa por la rama defectuosa, o el límite ya estaba declarado en el PR, en un
docstring o en una prueba xfail. Lo que la ronda sí encontró, por tema:

- **El candado antes de reemplazar historia publicada** (P1, #1218: R12FZ-101, 112, V201 y 109). Cuando se reprocesa un
  tramo y se reemplazan records publicados, una alerta que el operador ya vio puede desaparecer. El candado inventaría
  las alertas que se pierden y frena si alguna no tiene explicación aprobada. Tiene dos huecos y un camino al lado:
  - Si no puede leer el «antes», lo cuenta como que no había antes y da 0 pérdidas: con una carpeta mal escrita en
    `--antes-dir` (101) o con un JSON del antes de esquema inválido (112). El camino real no pasa por ahí: los tres
    workflows usan `--antes` con una referencia de git (una referencia inexistente sale con código 2), ningún workflow
    usa `--antes-dir`, un «después» inválido sí se detecta, y los 119 archivos de las tres carpetas de `main` tienen
    esquema válido (`rep_101_112.txt` y `esquema_main.txt` del verificador). Aun así contradice lo que prometió #1218:
    «nunca verde por no mirar».
  - `reproc-chunked.yml` sólo rehúsa la carpeta `mirova_equivalent`. Un perfil que escribe en `sombra_34`, la carpeta
    publicada de los 42 preliminares, pasa la guarda, corre con `--overwrite` y empuja a `main` sin el inventario (V201,
    hallazgo del verificador, `rep_v201.txt`). Sólo ocurre por despacho manual, pero deja un camino al lado del candado
    de D-601. Si se ha usado así alguna vez: SIN DATO.
  - Ninguna prueba nota si alguien hace que el inventario ignore la potencia del cúmulo que publica el tablero (109): el
    mutante M13 sobrevive a las 41 pruebas del inventario (`pytest_mutante_m13.txt`). Hoy no hay records donde importe:
    0 de 304.505 tienen `vrp_mw` menor o igual a 0 y otra magnitud positiva (`mag.txt`).
- **La referencia de MIROVA en el tablero** (R12FZ-110 y 102). Cuando la copia de MIROVA cambia sólo en el OCR (la
  lectura de sus gráficos) y no en el consolidado, los JSON por volcán que lee el tablero no se regeneran hasta el
  siguiente cambio del consolidado (110): lo que llegó sólo por OCR tarda en verse junto a nuestra pasada. Medido por
  el verificador: 3 de 72 commits del OCR desde el 1-nov, con un rezago de 0,84 h de mediana y 1,44 h de máximo hasta
  el commit siguiente que regenera esos JSON (nota final de `VEREDICTO.md`, lista en `ocr_commits.txt`). Son tres
  eventos: orden de magnitud, no cota. Aparte, un volcán sin ninguna fila de un sensor en la copia de MIROVA sigue
  mostrando «sin publicación» y no «aún no llega» (102); es un límite declarado en #1224, y los 11 Tier A tienen filas
  de los tres sensores.
- **El Standard y lo que se publica** (R12FZ-105; el auditor puso 5). Desde #1197, si el Standard cambia lo que el
  tablero publica, se mantiene el NRT que vio MIROVA. Pero `pipeline/store.py` juzga la alerta con `vrp_mw` del record y
  el tablero publica `primary_cluster.vrp_mw`: si un Standard trajera la potencia del cúmulo en 0 con `vrp_mw` positivo,
  podría apagar en el tablero una alerta del NRT. En la vía esos dos números salen de la misma variable (el verificador
  lo cita en `pipeline/mirova_v750_codigo.py`, líneas 964 y 968) y en los datos no hay ni un caso: ninguno de los 11.130
  records con `vrp_mw` positivo de `mirova_equivalent` (de 79.081) ni de los 133 de `sombra_34` (de 9.290) tiene la
  potencia del cúmulo en 0 o menos (`datos_p7.txt`). La diferencia ya estaba declarada como V1197-02, con una prueba
  xfail estricta (`tests/test_store_r11fy102_v1197_s213.py:72`). Es latente.
- **Un texto falso en el tablero** (R12FZ-107). El aviso de las pasadas no medidas de los preliminares dice que «no
  tienen barrido de huecos», y desde #1215 el barrido semanal sí los barre. No cambia ningún dato, pero le da al
  operador un plazo de recuperación falso. Según la confrontación, el mismo texto viejo sigue en la cabecera de
  `scripts/cobertura_sombra_34.py` y en la ficha.
- **Límites de diseño, declarados o sin efecto en las alertas** (R12FZ-103, 104, 106, 108 y 111). Con LAADS callado,
  cada fecha del NRT gasta de nuevo los 4 intentos, porque el bloqueo del host se borra al cambiar de fecha a propósito
  (S120), para que un corte pasajero no deje ciegos los días siguientes: cuesta tiempo, no pierde ni publica alertas
  (103, `rep_103.txt`). La poda del sitio busca nombres de carpeta como texto: un comentario que nombre una carpeta de
  experimento la retiene o, si no existe, aborta el deploy con error visible; hoy sólo retiene `_c0_residuales`
  (0,44 MB) y no hay rutas armadas por código (104, `scan_poda.txt`). Si falla el commit de la sombra de un volcán, su
  cobertura no se publica esa vez, por diseño, para no cerrar días con datos que no llegaron a `main`; la sombra
  reintenta cada día durante 8 días (106, leído en el código, no reproducido). El aviso de noches faltantes calla si una
  plataforma no trae ningún ángulo cenital; hoy todos los records desde noviembre lo traen (108, `sza.txt`). Un despacho
  manual dentro de la franja del disparador externo (minutos 10 a 14) cuenta como disparador y puede cerrar la alerta
  del vigía; la alerta vuelve en el chequeo siguiente, y la ficha dice sin excepción que un despacho a mano no cuenta
  (111, `rep_111.txt`).

## Las gravedades 2 o más y su estado

Gravedad del verificador; entre paréntesis, la del auditor. Las líneas son las que cita el auditor sobre `af8fd6368`, que
son las de hoy (salida de `contar_r12.py`).

| ID | Qué | Gravedad | Estado | Dónde |
|---|---|---|---|---|
| R12FZ-101 | el inventario da 0 pérdidas si la carpeta `--antes-dir` no existe | 2 (4) | [2026-12-09, S216: CERRADO en #1244 (2c64f2cfc, 1961efa06); idénticos e inválidos es R13FAA-107] ABIERTA; arreglo propuesto (decisión 1) | `scripts/inventario_alertas_reemplazo.py:268` |
| R12FZ-112 | el inventario trata un JSON del antes con esquema inválido como archivo nuevo | 2 (4) | [2026-12-09, S216: CERRADO en #1244 (2c64f2cfc)] ABIERTA; arreglo propuesto con el 101 (decisión 1) | `scripts/inventario_alertas_reemplazo.py:253` |
| R12FZ-V201 | `reproc-chunked.yml` deja reescribir la carpeta publicada `sombra_34` y empujar a `main` sin el inventario | 2 (hallazgo del verificador) | [2026-12-09, S216: CERRADO en #1245 (07a5dc7ec); un `data_subdir` absoluto es R13FAA-104] ABIERTA; arreglo propuesto (decisión 2) | `.github/workflows/reproc-chunked.yml:96` |
| R12FZ-110 | un cambio sólo del OCR de MIROVA no regenera los JSON por volcán que lee el tablero | 2 (3) | [2026-12-09, S216: CERRADO en #1246 (7be6229ce, 2a18e5d3b); un rebuild fallido es R13FAA-108] ABIERTA; 3 de 72 commits, rezago de 0,84 h de mediana; arreglo propuesto (decisión 3) | `scripts/sync_mirova_csv.sh:95` |
| R12FZ-105 | un Standard con la potencia del cúmulo en 0 podría apagar una alerta NRT en el tablero | 2 (5) | ABIERTA, latente (0 casos); xfail estricta V1197-02; decisión 7 | `pipeline/store.py:758` |
| R12FZ-102 | un volcán sin filas de un sensor en la copia de MIROVA dice «sin publicación», no «aún no llega» | 2 (3) | límite declarado en #1224; propuesto aceptarlo (decisión 6) | `frontend/index.html:1868` |
| R12FZ-103 | con LAADS callado, cada fecha gasta de nuevo los 4 intentos | 2 (3) | límite por diseño (reinicio por fecha de S120); propuesto aceptarlo (decisión 6) | `pipeline/fetch.py:440` |
| R12FZ-104 | la poda lee comentarios como uso y no ve rutas armadas por código | 2 (3) | límite; hoy retiene 0,44 MB y no hay rutas armadas; propuesto aceptarlo (decisión 6) | `scripts/podar_sitio_pages.py:29` |
| R12FZ-106 | si falla el commit de la sombra de un volcán, su cobertura no se publica esa vez | 2 (3) | límite por diseño declarado en #1207; propuesto aceptarlo (decisión 6) | `scripts/cobertura_sombra_34.py:70` |

[2026-12-09, S216: R12FZ-107 CERRADO en #1247 (9d39a299f) y R12FZ-109 en #1244 (2c64f2cfc).] Gravedad 1: R12FZ-107 (texto falso sobre el barrido de los preliminares; arreglo propuesto, decisión 4), R12FZ-109
(mutante M13 vivo en las pruebas del inventario; prueba propuesta, decisión 5), R12FZ-108 (el aviso de noches
faltantes calla sin ángulo cenital; hoy todos los records lo traen) y R12FZ-111 (un despacho manual en la franja del
disparador cierra la alerta del vigía hasta el chequeo siguiente). Estas dos últimas, propuestas como límite (decisión 6).

## Acta

Aprobada el 2026-12-09. Ningún arreglo aprobado toca `pipeline/process_*.py`, `pipeline/store.py` ni
`pipeline/profiles/mirova_equivalent.yaml` salvo el cierre opcional de la decisión 7, que sí es A45.

| # | Decisión | Recomendación | Propuesta | Responsable, costo, límite y revisión |
|---|---|---|---|---|
| 1 | R12FZ-101 y 112 | arreglar | en `pares` de `scripts/inventario_alertas_reemplazo.py`: si la carpeta del antes no existe, o si un archivo del antes o del después existe y `_leer` da None (esquema inválido), salir con código 2, «no pude mirar», nunca 0 | sesión del loop; sin A45; PR chico con prueba que falle antes (los casos de `rep_101_112.py` del verificador y `confrontacion_sondas.py` del auditor, incluido el de antes y después inválidos) y verificador limpio con mutaciones |
| 2 | R12FZ-V201 | arreglar | que la guarda de `reproc-chunked.yml` rehúse toda carpeta publicada que vigila el inventario (`mirova_equivalent`, `sombra_34` y `historia_34`); los reemplazos de esas carpetas siguen por `aplicar-reemplazo.yml`, que tiene el candado | sesión del loop; sin A45 (sólo el workflow); prueba que falle antes sobre la guarda y verificador limpio; si Nicolás prefiere conservar ese camino, la alternativa es correr el inventario antes del `git push` |
| 3 | R12FZ-110 | arreglar | en `scripts/sync_mirova_csv.sh`, regenerar los JSON por volcán también cuando cambió sólo el OCR (`ocr_changed=true`) | sesión del loop; sin A45; prueba que falle antes con un cambio sólo del OCR y verificador limpio; costo: una condición |
| 4 | R12FZ-107 | arreglar | corregir el aviso de los preliminares (sí tienen barrido semanal de huecos desde #1215) en `frontend/cobertura.js` y en la cabecera de `scripts/cobertura_sombra_34.py`; la línea de la ficha la corrige quien mergea | sesión del loop; sin A45; prueba que fije el texto y falle antes |
| 5 | R12FZ-109 | arreglar | agregar a las pruebas del inventario una que mate el mutante M13 (inventario que ignora `primary_cluster.vrp_mw`); el auditor dejó una que lo rechaza y pasa sobre el árbol de hoy | sesión del loop; sólo pruebas, sin A45; la prueba debe fallar con el mutante y pasar hoy; verificador limpio |
| 6 | R12FZ-102, 103, 104, 106, 108 y 111 | aceptar como límites declarados | no se tocan; en 111, que la ficha diga la excepción (un despacho manual dentro de la franja del disparador cuenta como disparador) | sin costo; se repiten según la tabla de abajo. #1235 (abierto, plazo total por descarga) es del mismo tramo que 103; no se midió si cambia su conteo |
| 7 | R12FZ-105 | dejarlo latente con su xfail estricta V1197-02 | cerrarlo es que `append_record` juzgue la alerta también con `primary_cluster.vrp_mw`, como el tablero; recomiendo no hacerlo ahora: 0 casos en los datos y la vía escribe ambos números desde la misma variable | Nicolás decide; cerrarlo toca `pipeline/store.py`: **A45** (tag defensivo y sí explícito de Nicolás), con prueba (la xfail pasa a verde y el xfail estricto avisa) y verificador limpio; si queda latente, se repite al cambiar cómo se arma `primary_cluster` |
| 8 | Ronda 12 | terminarla | terminada al aprobar estas decisiones | Nicolás |

## Qué obliga a repetir parte de esta ronda

| Cambio futuro | Repetir |
|---|---|
| Cambiar cómo se arma `primary_cluster` o su `vrp_mw` | R12FZ-105: el recorrido `datos_p7.py` del verificador y la xfail V1197-02 |
| Cambiar cómo el inventario lee el antes o el después | R12FZ-101 y 112: `rep_101_112.py` del verificador y `confrontacion_sondas.py` del auditor |
| Agregar una carpeta publicada o un workflow que empuje records a `main` | R12FZ-V201: qué carpetas deja pasar cada guarda (`rep_v201.txt`) y qué workflows corren el inventario |
| Cambiar cuándo `sync_mirova_csv.sh` regenera los JSON por volcán | R12FZ-110: commits del OCR sin regeneración (`ocr_commits.txt`) |
| Cambiar el reinicio por fecha del bloqueo de host en la descarga | R12FZ-103: `rep_103.txt` |
| Cambiar cómo la poda reconoce las carpetas usadas | R12FZ-104: `scan_poda.txt` |
