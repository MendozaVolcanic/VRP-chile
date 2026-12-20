# Bloque de arranque S230 (escrito por S229, 2026-12-20 ~06:10 UTC)

S229 coordinó del 16-dic 13:05 UTC al 20-dic. Bitácora: `C:\vrp-trabajo\temporales\s229\NOTA_VIVA.md`. Entre el 17 y el
20-dic la sesión estuvo inactiva (PC apagado): **nada de ese tramo está revisado**.

## a. Estado verificado al cerrar (20-dic 06:05 UTC)

| Qué | Estado |
|---|---|
| `main` | ficha v1.323 |
| #1366 | MERGEADO 16-dic (v1.321): CSV con motivo de escena vacía, globos de preliminares |
| #1367 | MERGEADO 16-dic (v1.322): tarjetas del mosaico con ejes, lineal o log, 1M a Todo, foco, CSV, ampliar; serie liviana `data/serie` armada al desplegar (`scripts/build_serie_json.py`) |
| #1368 | MERGEADO 16-dic (v1.323): encabezado de tarjeta en dos líneas, botones táctiles de 36 px |
| Día histórico tanda 1 | procesada en ensayo: `C:\vrp-trabajo\temporales\s229\tanda1\` (25 de 25, 0 problemas; veredicto parcial) |
| **Día histórico tanda 2** | run 49928956946 (17-dic): **12 de 36 trozos FALLARON** con exit 3 en la revisión de descargas (`revisar_errores_modis_nrt.py`); los 24 buenos tienen artefactos hasta ~16-ene. Relanzar sólo los fallidos UNA vez (`gh run rerun 49928956946 --failed`), comprobar headSha 6c0d58d47, y después `correr_todo.sh` con las dos tandas (`C:\vrp-trabajo\temporales\s228\diahist\INFORME.md` §5; criterio sellado `CRITERIO.md`, sin mover cotas) |
| PR abiertos | sólo #913 (plan antiguo, no tocar sin Nicolás) |
| Worktrees | sólo `C:\vrp-trabajo\worktrees\s228-diahist` (rama s228-diahist, conservar: es el codigo_sha) |
| **Disco D:** | **2,0 GB libres, bajo el umbral de parada de 3 GB**: trabajar en C: (22 GB) y liberar D: antes de usarlo |

## b. Pendientes

1. Tanda 2: arriba.
2. Mosaico, ajustes chicos: la clave de la barra no explica las marcas naranjas de arriba del gráfico (recuadro vacío =
   sensor saturado en el cráter; barrita llena = una pasada no midió el cráter); algún rótulo de máxima o última roza
   «sin Terra»; a 768 px la cabecera se corre de lado (ya venía de antes).
3. Lo que dejó S228 sin hacer: decisiones §b del bloque S229 (ronda 16 de Codex y calor de día en tarjetas: esperan el sí
   de Nicolás); recolector de GeoTIFF a mano si no parte solo; fechas 19-dic (p3/p5 de swir_pcc_b10, VENCIDA, revisar),
   25-dic tanda 2 de umbrales, 30-dic preregistro MODIS de día (#1339); `tasks/backlog_estudio_discrepancias_mirova.md`.
4. Pedido de Nicolás del 20-dic: le preocupan **las detecciones en los otros volcanes** (los 42 preliminares de la sombra
   y su historia): auditarlas.

## c. Lecciones de S229

- Una captura `full_page` de Playwright sale con los gráficos en blanco 5 de 24 veces (redibujo al cambiar el tamaño). Capturar
  con ventana alta, sin full_page, y MIRAR la imagen antes de decir «comprobado» (S229 lo dijo antes de mirar).
- Las pasadas de Tupungatito que cambian de cumbre a lejana entre lo publicado y el reproceso se explican por la regla de
  S216 (clase desde el centro de la grilla, sólo hacia adelante), no por falta de reproducibilidad.
- El explorador web del archivo de MIROVA (Explore_Archive.php) es el mismo OSF v2.5 y termina el 2025-12-31.

## d. Prompt para S230

```
Eres S230, coordinadora del loop de VRP Chile y ÚNICA dueña, sesión de primer nivel (si naciste anidada:
mcp__ccd_session_mgmt__detach_session("self")). Español de Chile, sin guiones largos, rutas absolutas, nunca la palabra
retirada, nunca citas ni paráfrasis de Nicolás en git o GitHub. date -u antes de anotar horas.
Nicolás pidió (20-dic) trabajar en loop sin parar hasta las 08:30 de Chile (11:30 UTC) con todo lo pendiente del
proyecto, y que puedes abrir sesiones hijas y hacer auditorías; le preocupan las detecciones en los otros volcanes.
1. Lee tasks/BLOQUE_ARRANQUE_S230.md (loop/activo) y verifica antes de creer: git fetch --prune, ficha de main, gh pr list,
   corridas de los últimos 3 días (NRT, sombra, guardias, vigilancias, issues abiertos), df -h. Lo del 17 al 20-dic nadie
   lo revisó.
2. Auditoría de las detecciones de los 42 preliminares (data/sombra_34 y data/historia_34): qué publica el tablero en
   cada uno, cuántas son calor real, artefacto (lago, nube, borde, destello SAA, geotermal) o dudosas, con evidencia; sigue
   GUIA_MAESTRA_AUDITORIAS.md del workspace (preámbulo anti-fabricación, cobertura primero, verificador limpio). Puede ir en
   una sesión hija.
3. Tanda 2 del día histórico: relanzar los 12 trozos fallidos una vez y, al terminar, el veredicto con las dos tandas.
4. Estado de las auditorías de Codex: docs/ESTADO_HALLAZGOS_CODEX.md en main; la ronda 16 sólo con el sí de Nicolás.
5. Los pendientes §b del bloque. Reglas duras: A45, git add por archivo, verificador limpio en otro modelo en todo PR de
   pipeline, tablero o workflows, ficha al mergear, medir los .js tras cada despliegue, D: bajo 3 GB = no usarlo.
6. A las 11:30 UTC: informe a Nicolás con lo hecho, lo encontrado en los otros volcanes y lo que necesita su decisión.
```
