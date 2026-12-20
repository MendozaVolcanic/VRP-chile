# Bloque de arranque S231 (escrito por S230, 2026-12-20)

S230 coordinó el loop el 2026-12-20 desde las 06:07 UTC. A las 11:33 UTC quedaba trabajo en vuelo (ver §f): el dueño siguió
pidiendo cosas en paralelo después de la hora de cierre. Bitácora: `C:\vrp-trabajo\temporales\s230\NOTA_VIVA.md`.
Informe entregado: `C:\vrp-trabajo\temporales\s230\INFORME_NICOLAS_S230.md`.

## a. Estado verificado al cerrar

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.325** | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| #1375 (v1.324) | MERGEADO 20-dic 06:52Z: la clave del mosaico explica las rayas del cráter; los rótulos esquivan «sin Terra» | verificador Sonnet (arreglado su hallazgo de tarjetas bajas); .js medidos en el sitio |
| #1377 (v1.325) | MERGEADO 07:15Z: la cabecera del mosaico no se corre de lado a 768 px | verificador Sonnet; sitio medido |
| #1376 (v1.326) | MERGEADO 11:03Z (de la sesión del cron externo; aprobado por el dueño): reproc-watchdog también tras cada NRT | verificador Sonnet |
| #913 | ABIERTO (plan antiguo), no tocar | |
| Día histórico | tanda 1 (run 49618672733) y tanda 2 (run 49928956946, 36 de 36 tras relanzar 12 trozos caídos por descargas de NASA) TERMINADAS. **Veredicto: DETIENE** sólo por C2 (6 pasadas cambian de clase; tope sellado 5) | `C:\vrp-trabajo\temporales\s230\diahist_sal\`, `C:\vrp-trabajo\temporales\s230\diahist_correr_todo.txt`; ver §c |
| Disco | D: 20 GB libres (S230 borró 18,7 GB de temporales con el sí del dueño); C: 17 GB | `df -h` |
| Worktrees | sólo `C:\vrp-trabajo\worktrees\s228-diahist` (rama s228-diahist = codigo_sha del día histórico: conservar) | `git worktree list` |

## b. Lo que encontró S230 (todo fuera del repo, con guiones y verificador)

1. **42 preliminares**: `C:\vrp-trabajo\temporales\s230\auditoria_42\INFORME.md`. 629 publicadas: 170 calor volcánico
   (sólo Irruputuncu y Guallatiri), 74 lago, el resto dudosas, borde o aisladas. Imagen óptica de las 36 de 1 MW o más:
   `C:\vrp-trabajo\temporales\s230\optico\INFORME.md` (ninguna volcánica demostrada; lejanas de Longaví = incendios;
   Callaqui con punto SWIR diurno repetido, sin verificar).
2. **Diferencias con MIROVA, 11 Tier A**: `C:\vrp-trabajo\temporales\s230\discrepancias\INFORME.md`: ningún error del
   detector demostrado; candidato Tupungatito V750 2026-07-31 06:24.
3. **18-dic**: NRT caído 04:00 a 11:00 UTC por HTTP 401 de NASA, resuelto solo; sin pasadas perdidas.

## c. Día histórico: qué falta

El veredicto es DETIENE por C2 y las cotas no se mueven. Las 6 pasadas tienen igual potencia, píxeles y distancia; sólo
cambia la clase, porque se publicaron con código anterior a 0f78939c6 (S216, clase desde X0,Y0 sólo hacia adelante) y el
reproceso la trae (verificador Sonnet de la lectura: mismo veredicto, causa confirmada en las 6, cambio de consolidar.py
seguro). La integración no toca records previos (C3), así que esas 6 seguirían publicadas como están; efecto: la serie
quedaría con la clase de día desde X0,Y0 y la de noche anterior al 9-dic desde el cráter. Integrar o
no es decisión del dueño (decisión en el informe S230). Si dice que sí: §5 de `C:\vrp-trabajo\temporales\s228\diahist\INFORME.md`
(integrar_dia --aplicar en un worktree del PR, verificar.py, inventario_alertas_reemplazo.py, medir el peso del tablero con
los reales, verificador limpio, ficha). `consolidar.py` fue corregido en S230 para juzgar la cobertura sólo con el log del
intento más alto (copia original `despues\consolidar_s228_original.py`). Artefactos de la tanda 2 hasta ~16-ene.

## d. Pendientes

1. Decisiones del dueño (§6 del informe S230): rótulo de los 42, orden por potencia, marca V750 sin banda I, Guallatiri y
   D8', Longaví, casos para OVDAS, Tupungatito 07-31, #1376, ronda 16 de Codex, carpetas `congreso_*` de D: (son del
   proyecto del congreso, no de VRP), integrar el día histórico.
   Ojo con la decisión 2 (orden por potencia y barra «Últimas detecciones»): la barra que mezcla preliminares y los 11 por
   potencia la aprobó el dueño el 2026-12-14 (S225) y la fija `tests/test_barra_ultimas_detecciones_s225.py`; no se cambia
   sin su sí explícito.
2. Con fecha: 25-dic tanda 2 de umbrales (`CALENDARIO_PROSPECTIVA.md`); 30-dic preregistro MODIS de día (#1339).
3. (Revisado y descartado: que `marcasSparkline` ignore `satDia` es intencional desde S225, la tarjeta simple grafica sólo la noche.)

## e. Prompt para S231

```
Eres S231, coordinadora del loop de VRP Chile y ÚNICA dueña. Español de Chile, sin guiones largos, rutas absolutas, nunca
la palabra retirada, nunca citas ni paráfrasis del dueño en git o GitHub. date -u antes de anotar horas.
1. Lee tasks/BLOQUE_ARRANQUE_S231.md (loop/activo) y verifica antes de creer: git fetch --prune, ficha de main, gh pr list,
   corridas e issues de las últimas horas, df -h.
2. Lee C:\vrp-trabajo\temporales\s230\INFORME_NICOLAS_S230.md §6 y aplica sólo lo que el dueño haya decidido, con prueba
   roja, verificador limpio en otro modelo y ficha al mergear.
3. Día histórico: si el dueño aprueba integrarlo, sigue §c de este bloque.
4. Reglas duras: A45, git add por archivo, medir los .js tras cada despliegue, D: bajo 3 GB = no usarlo.
```

## f. En vuelo a las 11:33 UTC (revisar primero)

| Qué | Dónde | Estado |
|---|---|---|
| #1378 día histórico (ficha v1.327) | S230, worktree `C:\vrp-trabajo\worktrees\s230-diahist-pr` | primer CI rojo en `test_aplicar_pcc_crater_s184` (ensayo sobre datos reales: 325 diurnas V750 de Cordón Caulle sin par porque la unión S184 es sólo de noche); arreglado en 042017148 filtrando el perfil `_s172_retro_s228dia`; CI de nuevo; aprobado por el dueño; verificador Sonnet sin bloqueos (efecto esperado: la auditoría semanal MODIS evalúa el día desde el 1-sep). Si el NRT lo deja atrás: unir main, rehacer `verificar.py` e inventario, mergear con `mergear_verdes.sh 1378`; después quitar el worktree |
| #1379 comentario por volcán preliminar | sesión `prelim-tablero` (local_bc00ca7e) | CI; textos aprobados por el dueño; sigue la fase 2 (marca sin réplica) |
| #1380 marcas automáticas al desplegar | sesión `prelim-marcas-datos` (local_70f69da9) | CI |
| #1381 archivo de detecciones al estilo Explore_Archive | sesión `archivo-historico` (local_ddddf000) | CI |
| Cordón Caulle: VRP de Los Venados y Trahuilco, píxeles por zona | sesión `caulle-venados` (local_588febe2) | rebajando recortes (S230 los borró al limpiar D:) |
| Series SWIR, Landsat y NHI junto al VRP | sesión independiente (local_a0889b3b) | reporta directo al dueño |
| Textos del tablero | sesión `textos-tablero` (local_8db77499) | #1382 (ficha v1.328) en CI; luego el enlace a la página del archivo tras #1381 |
| Visor de píxeles SWIR/NHI en el tablero (como la lámina de Villarrica) | sesión independiente local_a0889b3b | encargado como entregable principal |
| Variantes de NHI (desgasificación, nubes) | sesión `nhi-variantes` (local_4090cb62), en la carpeta NHI-Tool | informe en `C:\vrp-trabajo\temporales\s230\nhi_variantes\INFORME.md` |
| Los 69 falsos negativos contra MIROVA y Tupungatito 2026-07-31 | sesión `fn-69` (local_924de160) | informe en `C:\vrp-trabajo\temporales\s230\fn69\INFORME.md` |
| Cifras de la presentación de VRP Chile en el congreso, verificadas contra hoy | sesión `verif-presentaciones` (local_ea12a0fc) | informe en `C:\vrp-trabajo\temporales\s230\presentaciones\INFORME.md` |

Todas las sesiones hijas de S230 se separaron a primer nivel al cerrar S230: ya no reportan a nadie automáticamente;
S231 revisa su estado con `mcp__ccd_session_mgmt__list_sessions` y sus informes.

Las fichas de esos PR se numeran al mergear y pueden chocar: quien choque une main y renumera.
