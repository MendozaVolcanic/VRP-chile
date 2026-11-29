# Standard parcial no tapa al NRT: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.
> Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** que una pasada que NASA ya publicó como NRT no se pierda porque el producto Standard del mismo día está
publicado a medias (issue #1146).

**Architecture:** `pipeline/fetch.py` busca en CMR el Standard primero y, si trae algo, no mira el NRT (S12). Se
agrega un complemento por minuto: para los días recientes (los `LANCE_DIAS` que LANCE retiene), las pasadas NRT cuyo
minuto el Standard no tiene se suman a la lista. El Standard sigue mandando en los minutos que tiene. Se aplica en los
dos caminos de búsqueda: por día (`_buscar_en_cmr`) y por ventana (`_buscar_ventana`, S157), que deben seguir dando
la misma lista.

**Tech Stack:** Python 3.11, earthaccess, pytest con el CMR simulado de `tests/test_busqueda_ventana_s157.py`.

---

## Contexto (por qué)

El 2026-11-26 el indexador de CMR se congeló y nunca rellenó ese día (211 de 288 gránulos Terra NRT). Cuando la
búsqueda volvió, el Standard del 26 ya estaba publicado a medias (145 de 288; en la caja de Chillán sólo la pasada
02:10), y `_buscar_en_cmr` devolvió eso. La pasada Terra 13:10 (Chillán 26,87 MW en MIROVA) está en CMR como NRT
(`LANCEMODIS:3111946325`) y su MOD03 está como Standard (`LAADS:10163537272`), con la misma hora de inicio
`2026-11-26T13:10:00.000Z`, así que `_match_granules` las parea. Medido (S205,
`D:\vrp-trabajo\temporales\s205\i1146\medir_std_parcial.py`): 12 pasadas MODIS de los 11 Tier A del 25 y 26-nov.

## Decisiones

1. **Sólo días recientes** (`(hoy UTC - día) <= LANCE_DIAS`): el NRT de CMR dura unos 7 días (fecha `Delete` de
   `ProviderDates` = inserción + 7 días), y los reprocesos de historia no deben cambiar (comparabilidad de A/B).
2. **Por minuto de inicio** (`_minuto_granulo`), igual que el respaldo LANCE: nada de lo que trajo el Standard se
   quita ni se reemplaza.
3. **Una falla de CMR en el complemento no borra el Standard:** se registra como hoy (cortacircuito y falla de
   búsqueda) y se devuelve lo del Standard.
4. **Ventana = por día:** en la ventana, el complemento se consulta en una sola llamada por versión NRT sobre los días
   recientes con Standard; si la respuesta se trunca o un día no se puede repartir, ese día cae al camino por día.
5. `_completar_con_lance` no cambia de conducta: sigue sin consultar LANCE cuando hay Standard; se corrige su
   comentario («ese día ya está definitivo» deja de ser cierto).

## Archivos

- Modify: `pipeline/fetch.py` (`_buscar_en_cmr`, `_buscar_ventana`, helpers nuevos `_intentos_por_tipo`,
  `_complementa_nrt`, `_unir_por_minuto`; comentario de `_completar_con_lance`).
- Test: `tests/test_standard_parcial_nrt_s205.py` (nuevo).

### Task 1: pruebas rojas

- [ ] Caso real por día: Standard con 02:10, NRT con 02:10 y 13:10, día de ayer: la búsqueda da 02:10 (Standard) y
  13:10 (NRT); el 02:10 es el del Standard.
- [ ] Control: el mismo catálogo con el día hace 30 días da sólo el Standard (historia sin cambio).
- [ ] Control: Standard completo (mismos minutos que el NRT): lista idéntica a la de antes.
- [ ] Sin Standard: el NRT entero, como antes.
- [ ] Ventana: con días recientes y Standard parcial, `_con_ventana(...) == _por_dia(...)` y el 13:10 está.
- [ ] Falla de CMR en el complemento (timeout): se devuelve el Standard y la falla queda registrada.
- [ ] Versiones NRT en orden (NOAA-20: 2.1 y luego 2), en día y en ventana.
- Run: `python -m pytest -q tests/test_standard_parcial_nrt_s205.py` → FAIL en los casos con complemento.

### Task 2: implementación mínima en `pipeline/fetch.py`; pruebas verdes; S157 y S203 siguen verdes.

### Task 3: mutaciones (quitar el complemento, quitar el filtro de minuto, quitar el límite de días, devolver [] en la
falla del complemento): cada una debe caer por aserción.

### Task 4: suite completa en un árbol quieto (A112), verificador limpio de otro modelo, PR con fila de ficha, merge
con `uno.sh`, y comprobar en el log del NRT siguiente que el 26-nov 13:10 de Chillán entra.
