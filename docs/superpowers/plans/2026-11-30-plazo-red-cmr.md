# Plazo de red para las búsquedas en CMR (R6C-105): plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.
> Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** que una caída lenta del catálogo CMR de NASA (503 que tardan 28 a 60 s) no corte el paso de 50 min del NRT
y haga perder al volcán la corrida entera.

**Architecture:** cada consulta a CMR de `pipeline/fetch.py` (búsqueda por día, por ventana, intentos y esperas del
reintento) gasta de un plazo por volcán y proceso, en dos bolsas como el respaldo LANCE de #1147: hoy y ayer
(«reciente») y los días anteriores hasta `LANCE_DIAS` («antiguo»). Al agotarse una bolsa, las búsquedas de esos días
no salen a la red y quedan como falla de cobertura (`SEARCH_SIN_PLAZO`); en los productos NRT el respaldo LANCE, con
su propio plazo, puede completarlas. Los días más viejos que `LANCE_DIAS` (reprocesos de historia) no tienen plazo.

**Tech Stack:** Python 3.11, earthaccess, pytest con reloj falso y CMR simulado (sin red).

---

## Contexto (por qué)

R6C-105 (ronda 6 de Codex, gravedad 3, verificada; acta `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA6_2026-11-28.md`,
decisión 1, opción (a) aprobada por Nicolás el 2026-11-30). El cortacircuito de CMR (S116) se enciende con
`requests.Timeout` o `ConnectionError`. Un 503 llega desde earthaccess como `RuntimeError`: no lo enciende y cada
búsqueda paga la respuesta lenta completa. El simulador del cierre de la ronda 6
(`D:\codex-vrp\_salida\ronda6\cierre\simular_lance.py`, escenario `produccion_29_normal_runtime503`) da 66 búsquedas
en CMR y 4.899 s (81,6 min) para un volcán con 8 fechas: pasa el paso de 50 min y el job de 80. Cuando el paso se
corta, el volcán pierde todo lo de esa corrida; la siguiente (2 h después) lo recupera, porque el NRT reprocesa la
ventana. El respaldo LANCE lo agrava un poco: dobla las búsquedas lentas.

## Decisiones

1. **Plazo de tiempo de pared, no contador de errores.** Gasta todo lo que dura cada consulta (con error o sin él) y
   la espera del reintento. Así acota también un CMR que responde lento sin fallar.
2. **Dos bolsas por día de la búsqueda** («reciente»: edad 0 o 1 día, o fecha futura; «antiguo»: 2 a `LANCE_DIAS`).
   El NRT busca de lo más viejo a hoy; con una sola bolsa una caída larga dejaría a hoy sin buscar (mismo argumento que
   I-1 del verificador del PR 1147). La consulta por ventana gasta de la bolsa de su día más reciente.
3. **Sin plazo para días más viejos que `LANCE_DIAS`:** los reprocesos de historia y el barrido de huecos de los días
   11 a 30 buscan como antes.
4. **Por volcán:** `scripts/run_pipeline.py` lo reinicia al empezar cada volcán (en todos los workflows, un volcán por
   proceso). No se reinicia por fecha, como el cortacircuito, porque entonces una caída lenta lo gastaría entero en
   cada día.
5. **Plazo agotado = falla de cobertura, sin encender el cortacircuito.** El cortacircuito apagaría también la otra
   bolsa y sólo se reinicia por fecha. La falla queda en la cobertura con motivo `SEARCH_SIN_PLAZO` y una línea
   `[diag] SEARCH_SIN_PLAZO` en el log; en los productos NRT, como cuenta como falla, `search_granules` consulta el
   respaldo LANCE (que tiene su propio plazo, #1147).
6. **El complemento NRT de #1154 no cambia de conducta:** si la bolsa se agota antes del complemento, se devuelve lo
   del Standard y la falla queda anotada (ya lo hacía con cualquier error).
7. **Tamaño:** 600 s por bolsa. Peor caso de búsqueda de un volcán: CMR 1.200 s más una llamada de sobrepaso por
   bolsa (60 s de tiempo de espera más 20 s de espera del reintento) y LANCE 900 s: unos 38 min de los 50 del paso. En
   operación normal el tiempo de búsqueda queda muy por debajo (medido en la Task 1).
8. **Costo conocido** (verificador limpio, gravedad 2, `D:\vrp-trabajo\temporales\s206\r6c105\verif\INFORME_VERIFICADOR.md`,
   scripts `esc1.py` y `esc2.py`): es un plazo de tiempo, no un detector de fallas. Con CMR lento pero que sí responde,
   la bolsa de hoy y ayer (unas 88 consultas por volcán) se agota desde unos 7 s por consulta, y sin la ventana (días
   viejos buscados uno a uno, 352 consultas) la de los días anteriores desde unos 5 s; main terminaba esos casos dentro
   del paso. Lo cortado queda en la cobertura y LANCE completa lo NRT. Margen normal: 12 a 27 veces con la ventana,
   4,5 veces sin ella.

## Archivos

- Modificar: `pipeline/fetch.py` (bloque S206 antes de `_buscar_dia_con_reintento`; `_consultar_ventana`;
  `_un_intento_cmr`; `import time` arriba).
- Modificar: `scripts/run_pipeline.py` (reinicio por volcán).
- Crear: `tests/test_cmr_plazo_r6c105_s206.py`.
- Modificar al mergear: `docs/FICHA_SDA_VRP_CHILE.md` (fila de la ficha, regla S185).

### Task 1: medir el tiempo de búsqueda en operación normal

- [x] **Step 1:** correr `experiments/_s206_cmr_plazo/medir_cmr_normal.py` sobre 16 corridas NRT del 26 al 30-nov
  (incluye la caída del catálogo del 26 y 27-nov). Salida: `salida_medir.txt` y `medir_cmr_normal.json`.
- [x] **Step 2:** confirmar que el máximo por proceso de la bolsa «antiguo» (ventana más búsquedas por día de esos
  días) y de la «reciente» (hoy y ayer, con LANCE incluido) queda bajo 600 s con margen. Resultado (176 procesos):
  días viejos a lo más 29 s (14 s de ventana más 15 s por día), hoy y ayer a lo más 49 s, paso entero a lo más 718 s.
  Margen de 12 a 20 veces. Límite: en esas corridas CMR no tuvo 503 lentos (la caída del 26 y 27-nov fue de catálogo
  congelado que responde rápido), así que el régimen de R6C-105 sigue siendo el simulado.

### Task 2: pruebas que fallan

- [x] **Step 1:** escribir `tests/test_cmr_plazo_r6c105_s206.py` (13 pruebas; la 14.ª, ventana que cruza `LANCE_DIAS`, salió de la Task 4): corte con 503 lentos en los días
  anteriores a ayer (gastado ≤ plazo + 60 s y número exacto de llamadas), plazo agotado como falla sin cortacircuito,
  hoy y ayer con bolsa propia (en los dos sentidos), reproceso de historia sin plazo, `LANCE_DIAS` dentro del plazo,
  respuestas lentas sin error también gastan, la espera del reintento gasta (22 s exactos), reinicio, ventana,
  complemento NRT de #1154, respaldo LANCE intentado con `fallo=True`, y run_pipeline reinicia por volcán.
- [x] **Step 2:** `python -m pytest -q -p no:cacheprovider tests/test_cmr_plazo_r6c105_s206.py`: 13 con error en el
  fixture (no existe `reiniciar_plazo_cmr`).

### Task 3: implementación mínima

- [x] **Step 1:** en `pipeline/fetch.py`, el bloque S206: `CMR_PLAZO_S = {"reciente": 600.0, "antiguo": 600.0}`,
  `_CMR_GASTADO`, `_reloj_cmr = time.monotonic`, `class CMRSinPlazo(RuntimeError)`, `reiniciar_plazo_cmr()`,
  `_bolsa_cmr(dia)` y el gestor de contexto `_PlazoCMR(dia)` (mira el tope antes de entrar; suma lo que dure el bloque
  al salir, también con excepción). Envolver cada intento de `_buscar_dia_con_reintento` (espera incluida) y de
  `_consultar_ventana` (con el día `hi`) en `with _PlazoCMR(...)`, fuera del `try` para que `CMRSinPlazo` no se trate
  como un error de CMR que se reintenta.
- [x] **Step 2:** en `_un_intento_cmr`, `except CMRSinPlazo` antes de `_CMR_SEARCH_ERRORS`: `_diag`, `_registrar_falla`
  con el mensaje (empieza con `SEARCH_SIN_PLAZO`) y `return None`, sin tocar `_CMR_SEARCH_DOWN`.
- [x] **Step 3:** en `scripts/run_pipeline.py`, `fetch.reiniciar_plazo_cmr()` justo después de
  `fetch.reiniciar_ventana()` dentro de `for volcano in volcanoes:`.
- [x] **Step 4:** las 13 pruebas en verde; además `tests/test_standard_parcial_nrt_s205.py`,
  `tests/test_fetch_respaldo_lance_s203.py`, `tests/test_lance_respaldo_tiempo_s204.py`,
  `tests/test_busqueda_ventana_s157.py` y `tests/test_sombra_cmr_s190.py` sin cambios. Resultado: 307 pasan y 7 saltadas en las pruebas de búsqueda, descarga y run_pipeline.

### Task 4: mutaciones

- [x] **Step 1:** en una copia del worktree en D:, aplicar una por una y exigir que alguna prueba caiga **por
  aserción** (no por error de importación): quitar el chequeo del tope; sumar sólo en éxito; no envolver la espera;
  bolsa única; `edad > LANCE_DIAS` por `>=`; `edad <= 1` por `== 0`; reiniciar el plazo por fecha en vez de por volcán;
  encender el cortacircuito al agotar el plazo; no registrar la falla; no envolver la ventana; envolver la ventana con
  `lo` en vez de `hi`. Registrar atrapadas, equivalentes y sobrevivientes. Resultado: 13 de 14 al primer pase;
  sobrevivía «ventana con `lo`» (equivalente en el NRT, distinta en una ventana que cruza `LANCE_DIAS`); con la prueba
  14 quedan 14 de 14 (`experiments/_s206_cmr_plazo/salida_mutaciones.txt`).
- [x] **Step 2:** simulador del cierre de la ronda 6 contra main y la rama
  (`experiments/_s206_cmr_plazo/salida_simulacion_r6.txt`): escenario de R6C-105 de 81,7 a 35,6 min, mismas pasadas.

### Task 5: verificación y PR

- [ ] **Step 1:** suite completa en árbol quieto, sin otros agentes corriendo suites (lección S205).
- [ ] **Step 2:** verificador limpio de otro modelo sobre el diff (pregunta: ¿puede el plazo quitar una pasada que hoy
  entra en operación normal, o dejar a hoy sin buscar?).
- [ ] **Step 3:** PR contra `main` con la fila de la ficha en la descripción; merge con `uno.sh` (regla S185).
