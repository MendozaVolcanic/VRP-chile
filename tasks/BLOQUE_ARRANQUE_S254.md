# Bloque de arranque S254 (escrito por S253, 2026-12-31 00:05 UTC)

Bitácora: `C:\vrp-trabajo\temporales\s253\NOTA_VIVA.md`. **Verificar antes de creer.** El anterior es `BLOQUE_ARRANQUE_S253.md`.

## a. En una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| PR 1544, línea falsa de cambio de método | publicado | 8f534582 |
| PR 1545, mosaico y mapa de día y noche, sin marcas de método, «dato saturado» | publicado y visto en el sitio, v1.462 | 1a79d212 |
| PR 1546, portada en la barra fija y sin aviso repetido (lleva dentro el 1541, flujo de Aqua), v1.464 | aprobado; **en pruebas** (run 52865365562). Con verde y sin NRT: mergear | cabeza c87c0f2a |
| Paridad 1-sep a 28-dic (11 volcanes) | 1.231 de 1.237 vistas; 1.172 misma cifra; 59 distintas (57 Aqua o Suomi); 6 no vistas; 11 con MIROVA en 0; 326 sin fila en su tabla | `experiments/_s253_paridad/paridad_grupo.py` |
| Figuras y mensaje para el grupo | entregados, aprobados; PNG sin commit en `experiments/_s253_paridad/figuras/` y `MENSAJE_GRUPO.md` | por volcán, los 11, juntos, lo que falta |
| 29-dic recalculado con `_s172_retro_s251`, sin publicar | listo y bajado | run 52863309577; `C:\vrp-trabajo\temporales\s253\dia29` (46 MB, con recortes) |
| Aqua: verificador independiente | 1541 sí; 1540 sí el código, pero su base es `s251-recorte`: cambiarla a main y esperar CI | informe en la conversación de S253, resumen en sección d |

## b. Decisiones que espera Nicolás

1. Publicar el 29-dic: mostrarle qué cambia y pedir el sí (la rápida de Aqua se borra hacia el 5-ene; el dato ya está bajado).
2. Borrar 1,2 GB de copias de `s251\INVENTARIO_ESPACIO.md` y 13 GB de zip en D: (29-dic).
3. El token de GitHub sigue en `C:\Users\nmend\.claude\settings.json`.
4. ¿La portada, la página de cada volcán y las series también de día y noche? (30-dic; hoy sólo noche).

## c. Cola, en orden (Nicolás pidió el 30-dic seguir con todo lo pendiente)

1. Mergear el 1546 (aprobado) con `--match-head-commit`, fuera de los minutos 05 a 14; mirar el mosaico: botón «Portada» en la barra fija, sin «Dato nuevo». El 1541 queda contenido: cerrarlo si GitHub no lo hace.
1b. Mosaico, pedido el 30-dic: en modo foco y en la vista de mapa no se ven las simbologías (clave de niveles y de formas). Mirarlo en el navegador, proponer con vista previa y pedir el sí.
2. 29-dic: unión y ensayo como `experiments/_s252_etapa1/` (y `C:\vrp-trabajo\temporales\s252\ensayo.sh`), verificador, mostrar diferencias, pedir el sí.
3. Aqua: lanzar `focos-myd14.yml` con `maximo` 3, abrir `resumen.json`, y si los 3 dicen `listo`, con 0. Una corrida de NASA a la vez. Después `ENTREGA2.md` (`C:\vrp-trabajo\temporales\s251\aqua\`), juzgar con `experiments/_s251_aqua_myd14/PREREGISTRO.md`. Cambiar la base del 1540 a main, unir, ficha, CI.
4. Etapa 2, enero a agosto (run 52588700314, 54 de 54; recortes vencen el 29-ene): antes de abrir, armar y sellar la lista de pasadas ya miradas; rehacer con `_s172_retro_s251` desde recortes (`scripts/rehacer_desde_recortes.py`); leer con `tasks/S251_PREREG_ETAPA2.md`. Reemplazar pide el sí.
5. Ronda 20 de Codex (aprobada el 30-dic), cuando Aqua esté dentro: reglas nuevas, reemplazo sep-dic, mosaico y Aqua.
6. Noches en vivo desde el 30-dic (`experiments/_s252_paridad/noche_mirova.py`; 30-dic temprano: 15 de 15).
7. Lectura sellada de la demora de MODIS de día (un agente que no haya leído las salidas de s246).
8. H3 (`pipeline/store.py:729`, A45), D50 en VIIRS 750, cuatro focos nocturnos, 2 cruces NOAA.
9. Etapas 3 a 6 (`tasks/S248_PLAN_HISTORIA.md`).

## d. Abierto e hipótesis

- CONFIRMADO: en Windows `test_serie_json_s229` y `test_series_volcan_s237` pueden fallar con WinError 206 (`node -e` demasiado largo), también sin cambios. Plugin local que lo evita: `C:\vrp-trabajo\temporales\s253\node_por_archivo.py`. En CI pasan.
- CONFIRMADO (verificador): el flujo de focos reintenta 3 veces ante 404, 5xx o sin conexión (hasta 15 peticiones con el token) y no mira si corre el NRT. No lanzar reprocesos a la vez.
- SOSPECHA: la causa de las 57 cifras distintas de Aqua y Suomi es la posición; medida por satélite, no pasada por pasada.
- SIN DATO: las 326 pasadas sin fila en la tabla de MIROVA (se podrían mirar sus imágenes).

## e. Cerrado, no rehacer

- Los 121,19 MW de Chillán (25-nov 19:48) eran del método anterior: MIROVA da 93,62 en su imagen de esa pasada.
- H2, recorte en VIIRS 750 y Suomi con posición de NOAA en toda la franja: ver sección f del bloque S253.

## f. Lo aprendido

1. Las figuras para el grupo dicen volcanes y fechas arriba, cuánto difieren las cruces, y no llevan notas internas. 2. En tarjetas, nada que ya diga un parpadeo o una línea. 3. Si un botón está sólo en la cabecera, al bajar o en foco «no existe»: ponerlo en la barra fija. 4. La copia parcial (sparse) da fallas falsas: completa antes de leer un rojo.

**Qué trabó:** cada CI son 30 minutos. Se evita apilando ramas y juntando los sí.

## g. Espacio y sesiones

Worktrees de S253: `s253-paridad` (1,5 GB, quitar tras el 1546; quitar antes la entrada `s253-mosaico` de `.claude/launch.json`), `s251-flujo-myd14` (tras el 1541). Lista de los de S250 a S252 en el bloque S253, sección g. S252 (`local_db0d92c2-50c4-40f3-aab8-d1780d24f839`) no se pudo archivar: la app la retiene.

## h. Prompt para retomar

```
Título: S254 VRP Chile: 29-dic, Aqua y enero a agosto
Eres S254, coordinadora de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Lee tasks/BLOQUE_ARRANQUE_S254.md (rama loop/activo), contrástalo con el remoto y sigue la sección c en orden, con todo lo pendiente.
Sin preguntar: pruebas, agentes, corridas de NASA (una a la vez), código en main con su bandera apagada. Lo que cambie lo publicado pide el sí expreso de Nicolás en tu chat, nombrando cada cosa. Verificador independiente en otro modelo para todo cambio del detector o herramienta que escriba datos.
Reglas: sección h de tasks/BLOQUE_ARRANQUE_S247.md. PC cargado: pocas cosas a la vez. Escribe corto y simple, español de Chile con tú, sin guiones largos.
Archiva S253 (local_05180aff-9de2-4c8e-af5c-13f533523524) cuando no quede nada suyo corriendo, y S252 si la app deja.
```
