# S206: plazo de red para las búsquedas en CMR (R6C-105)

Evidencia del PR que pone un plazo de tiempo a las búsquedas en el catálogo CMR de NASA (plan
`docs/superpowers/plans/2026-11-30-plazo-red-cmr.md`, pruebas `tests/test_cmr_plazo_r6c105_s206.py`).

## Qué problema mide

Cuando CMR cae respondiendo 503 lentos, earthaccess entrega un `RuntimeError` que no enciende el cortacircuito de S116:
cada búsqueda paga la respuesta completa. La ronda 6 de Codex lo simuló (R6C-105): 81,7 min de búsqueda para un volcán,
más que el paso de 50 min del NRT. Cortado el paso, el volcán pierde todo lo de esa corrida.

## Instrumentos y resultados

| Archivo | Qué es |
|---|---|
| `medir_cmr_normal.py` | Lee los logs de 16 corridas NRT reales (26 al 30-nov, 176 procesos) y mide cuánto tarda un volcán buscando. |
| `salida_medir.txt`, `medir_cmr_normal.json` | Su salida: días anteriores a ayer a lo más 29 s, hoy y ayer a lo más 49 s (LANCE incluido), paso entero a lo más 718 s. Con 600 s por bolsa el margen es de 12 a 20 veces. En esas corridas CMR no tuvo 503 lentos. |
| `resumir_simulacion.py`, `salida_simulacion_r6.txt` | El simulador del cierre de la ronda 6 (`D:\codex-vrp\_salida\ronda6\cierre\simular_lance.py`, fuera del repo a propósito) corrido contra `origin/main` y contra la rama. En la copia de la rama se agregaron dos líneas: el reloj simulado también para `_reloj_cmr` y `F.reiniciar_plazo_cmr()` en su `reset()`, porque el simulador corre varios escenarios (volcanes) seguidos en un proceso y run_pipeline reinicia el plazo por volcán. Escenario de R6C-105 (503 a los 60 s): de 81,7 a 35,6 min, mismas 15 pasadas pareadas y mismas fallas de cobertura. Los escenarios con `ReadTimeout` bajan de 22 a 36 min a 16 a 30 min, también con las mismas pasadas. |
| `salida_mutaciones.txt` | Mutaciones del cambio (script en `D:\vrp-trabajo\temporales\s206\r6c105\mutar.py`), en una copia fuera del worktree: cada una debe hacer caer una prueba por aserción. |

## Límites

- El régimen de 503 lentos sigue siendo simulado: no hay un incidente real registrado con esa forma.
- Costo conocido (verificador limpio, gravedad 2): es un plazo de tiempo, no un detector de fallas. Con CMR lento pero
  que responde, la bolsa de hoy y ayer se agota desde unos 7 s por consulta, y sin la ventana la de los días anteriores
  desde unos 5 s (en operación normal, unos 0,5 s). Lo cortado queda en la cobertura y LANCE completa lo NRT.
- El plazo no acota las descargas (R6C-110, otro hallazgo de la ronda 6): una descarga lenta puede seguir gastando el
  paso.
