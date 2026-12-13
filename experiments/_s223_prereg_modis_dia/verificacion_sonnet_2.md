# Verificacion 2 del preregistro MODIS dia (Sonnet, contexto limpio)

Hora de la sesion: 2026-12-13 ~19:05 a 19:12 UTC (16:05 a 16:12 hora local -03). No corri latencia.py ni miré adquisiciones desde 2026-12-14 (el record más nuevo de data/mirova_equivalent es del 2026-12-13 08:50, comprobado). Todo lo que sigue lo respaldo con una herramienta de esta sesión; lo demás va como SOSPECHA.

## Mis caminos de ruptura (escritos ANTES de abrir PREREGISTRO.md)

1. "Pasada diurna" y "llega al tablero": umbral de hora solar, satélite o fuente de la hora que el lector pueda elegir después.
2. Ventana y corte: UTC contra fecha de corrida; pasadas de borde y datos que llegan tarde.
3. Denominador: qué cuenta como pasada de MIROVA (OCR, latest.php, falsos positivos) y por volcán.
4. Métrica y criterio: mediana contra media, umbral sin margen numérico, "a la par" elegible a posteriori.
5. Fuente de "llegó": hora del commit o de Pages, reloj del servidor.
6. Faltantes tratados como cero o excluidos sin que se note.
7. Instrumento (latencia.py) cambiable entre hoy y la lectura, no fijado por hash.
8. Repeticiones, ventana parcial, reintentos: poder leer varias veces y quedarse con una.
9. Qué se hace según el resultado, no atado a la cifra.
10. El sello: que el texto "sellado" pueda reescribirse y volver a sellarse, o que el remoto no ancle la fecha.

## Tabla H1 a H8 (informe 1: verificacion_sonnet.md)

| H | Veredicto | Evidencia |
|---|---|---|
| H1 sello inexistente / no ancla fecha | EN PARTE | Ya existe `PREREGISTRO.sha256` (3 hashes, `sha256sum -c` da OK en los 3) y la rama remota `s223-prereg-modis-dia` tiene el commit 85374d41a (committer date 2026-12-13T16:05:18-03:00, padre c889efcb1) con los 4 archivos; el .sha256 remoto y el local son idénticos (hash fc8faf14...). `ensayo_final.sh` incluye el paso del sello y difiere del bloque del PREREGISTRO.md sólo en fechas y rutas (diff hecho). latencia.py queda fijado por `git hash-object` (PREREGISTRO.md:156). Lo que sigue abierto está en N1 y N3. |
| H2 tope 1000 de la API de Pages | RESUELTO | `bajar_pages_por_dia.py:35-41` pide día por día y sale con error si `total>=1000` o `len(filas)!=total`. `seco/c_14d_pages_por_dia/pages_runs.json` y el de `a_14d` (bajada con tope) tienen los mismos 521 ids (diferencia simétrica 0). Máximo diario observado 66 (`pages_conteo.json`), lejos de 1000. `leer_prereg.py:163-166` revisa el conteo. Reserva menor: ese control es casi tautológico (ambos números salen del mismo script). |
| H3 marcas sin regla | RESUELTO | Ya no hay `reserva_*`: `leer_prereg.py:168-180` sólo produce los veredictos de la regla; la lista de transporte quedó "sólo registro" y acotada a `nrt.yml` y `pages-deploy.yml` (PREREGISTRO.md:107-109, 163-164). Ningún campo del veredicto depende de ella. |
| H4 cobertura mal medida | RESUELTO | `leer_prereg.py:110-112` arma `nuestras` desde `par` (pareadas), no desde todas las filas; el peor caso (líneas 138-140, 176-180) mete cada pasada de MIROVA sin pareo nuestro como atraso infinito y exige que (a) y (b) coincidan. Reproduje las 8 faltantes del seco: son pasadas de MIROVA que no tenemos (p. ej. Llaima 12-12 20:10, Isluga 12-01 19:55); una sola (Planchon 12-01 13:10) tiene record nuestro a 5 min, fuera de la tolerancia de 3. |
| H5 sin regla de corrida oficial ni parada | RESUELTO (con reserva) | `set -euo pipefail` (PREREGISTRO.md:134), fecha de lectura fija (43), corrida oficial = primera que termina (147-148), worktree viejo se quita (150), sello y remoto se revisan antes (143-146). El ensayo completo del bloque final corrió: `seco/ensayo_final.log` termina en `exit 0` con ATRAS, mediana 1,53, IC [0,29; 2,74], 178 pareadas en 13 días, igual que `a_14d`. Reserva: N4. |
| H6 umbral, IC por días, cola | RESUELTO | El IC ahora es por bloques circulares de 3 días (`leer_prereg.py:46-65`), el umbral queda rotulado "SIN MEDIR, cota de diseño" (PREREGISTRO.md:68) y la regla dice que sólo mira la mediana (98-99). La cita de S222 sobre CDN "hasta 10 min" cuadra con INFORME.md:40 (suma 5 + 10 = 15 min, el umbral). Quedan N2 (potencia) y N6. |
| H7 controles sin ruido | RESUELTO | Existe `control_nulo_ruido_aqua`: IC [-0,49; 1,73], INDETERMINADO (revisé `veredicto.json`); los tres controles constantes dan EMPATE, ATRAS, ADELANTE. El documento dice con franqueza que ese nulo no llega a EMPATE (PREREGISTRO.md:194-198). |
| H8 detalles | EN PARTE | Percentiles ahora derivados de B (`int(0.05*B)-1`, `int(0.95*B)-1` = 499 y 9499; comprobé que `int(0.95*10000)` = 9500). El desacuerdo con `resumen.json` ahora es `SIN_LECTURA_INCONSISTENTE` (`leer_prereg.py:168`), sin ambigüedad. Sin cambio: la caída del scraper de Mirova-v1 empuja hacia EMPATE/ADELANTE sin control (sólo se informa `fraccion_mirova_mas_de_4h`, declarado en PREREGISTRO.md:111-114; en el seco es 0,0); filas FALSO_POSITIVO de MIROVA no se filtran (1 de 324 en el seco, igual en latencia.py:191-197 y en leer_prereg); `python` sin versión fijada (bajo riesgo). |

## Hallazgos nuevos, por gravedad

### N1. El remoto no ata la fecha ni la versión: el bloque compara contra la punta actual de la rama o de main
- ARCHIVO:LINEA: PREREGISTRO.md:8 (promete "la última versión empujada antes del 2026-12-14 00:00 UTC") contra PREREGISTRO.md:145-146 (el bloque compara con `origin/main` si ya existe el archivo ahí, si no con la punta de la rama, sin mirar fechas).
- QUE PASA: nada en el bloque verifica que lo comparado sea el commit del día 13 ni su fecha. Si después de empujar se hace un `git push --force` a la rama (o un PR mergeado a main que toque el directorio), cambian PREREGISTRO.md y su .sha256 locales y remotos a la vez, y los dos chequeos pasan. La rama no está protegida (no verifiqué su protección; SOSPECHA). La sola evidencia de la fecha es `git log` del commit 85374d41a (committer date, que además es un campo que quien commitea puede fijar).
- QUE PODRIA ELEGIR EL LECTOR A SU FAVOR: umbral, regla o texto, reescribiéndolos y volviendo a sellar el día de la lectura.
- COMO REPRODUCIR: leer PREREGISTRO.md:143-146; `git -C <repo> log -3 --format='%H %cI %s' origin/s223-prereg-modis-dia`.
- CONFIANZA: CONFIRMADO que el bloque no revisa fecha ni sha del commit; que falte protección de la rama es SOSPECHA.
- Arreglo sugerido (no aplicado): dentro del bloque, `[ -z "$(git -C "$REPO" log "$REF" --since=2026-12-14T00:00:00Z -- experiments/_s223_prereg_modis_dia)" ]`; anotar el sha del commit sellador (hoy 85374d41a, pero cambia si se re-empuja) en un lugar externo e inmutable (comentario de PR o issue, que GitHub fecha), y activar protección contra force-push en la rama.

### N2. La potencia que declara el documento es de la regla anterior; con la regla final es otra y no hay script
- ARCHIVO:LINEA: PREREGISTRO.md:196-198 ("EMPATE en 32 de 40 ventanas de 14 días", "el verificador lo simuló").
- QUE PASA: reproduje la simulación con la regla final (importé `ic90_bloques` y `regla` de leer_prereg.py sin escribir nada en seco/, 14 días remuestreados al azar de los 4 días 12-09 a 12-12, 60 ventanas): sólo (a), EMPATE 41 de 60 (68 %); con (a) y (b) (4,3 % de pasadas de MIROVA sin pareo, la tasa del seco 8/186), EMPATE 32 de 60 (53 %) y 9 ventanas que serían EMPATE pasan a INDETERMINADO sólo por (b). El "32 de 40" era de la regla de remuestreo por días sin peor caso (informe 1, H6), y ningún archivo de la carpeta contiene esa simulación (`ls` de la carpeta y de seco/). Además es optimista: sortea días al azar de sólo 4, sin la dependencia entre días vecinos que el propio documento reconoce, y 12-11 y 12-12 tienen medianas diarias de 0,29 y 0,35, por encima del umbral de 0,25.
- QUE PODRIA ELEGIR EL LECTOR: no es un grado de libertad de la regla, pero deja una expectativa publicada que no corresponde a la regla sellada. Si sale INDETERMINADO, "ya se había dicho que era 53 %" o "80 %" según qué cifra cite.
- COMO REPRODUCIR: script con `importlib` sobre leer_prereg.py y `seco/a_14d_1129_1212/pasadas.csv` (medianas por día 12-09 a 12-12: 0,05 / 0,10 / 0,29 / 0,35; n 8, 12, 11, 14 o 15).
- CONFIANZA: CONFIRMADO (mi corrida); la cifra exacta depende de la semilla de mi muestreo (rng 1) y de los supuestos arriba.
- Arreglo sugerido: guardar el script de simulación en seco/ y reemplazar la línea 197 por lo que dé con la regla final (o quitar la cifra).

### N3. El sha del PREREGISTRO.md sellado no corresponde al archivo guardado en git
- ARCHIVO:LINEA: PREREGISTRO.sha256 (línea del .md) y `experiments/_s223_prereg_modis_dia/PREREGISTRO.md` en 85374d41a.
- QUE PASA: el archivo local tiene finales de línea CRLF (16.366 bytes, sha256 d52d44ed..., el que figura en el .sha256) y el blob subido a git es LF (16.158 bytes, sha256 75f1d832...), porque `core.autocrlf=true`. Quien clone en Linux o con autocrlf apagado y corra `sha256sum -c` sobre el archivo del remoto obtiene FAILED. En esta máquina el checkout reconvierte a CRLF y cuadra. Los dos .py sí coinciden en hash (sin CRLF).
- QUE PODRIA ELEGIR EL LECTOR: nada directo, pero el sello no es verificable por un tercero sin conocer la conversión, y una diferencia "de finales de línea" es un buen lugar para esconder otra edición.
- COMO REPRODUCIR: `git show origin/s223-prereg-modis-dia:experiments/_s223_prereg_modis_dia/PREREGISTRO.md | sha256sum` contra `sha256sum PREREGISTRO.md`.
- CONFIANZA: CONFIRMADO.
- Arreglo sugerido: guardar el .md con LF (o un `.gitattributes` con `-text`) antes de recalcular el sello.

### N4. Corrida "oficial" y fallo tardío: reglas que dependen de un juicio y de no mirar
- ARCHIVO:LINEA: PREREGISTRO.md:162-172.
- QUE PASA: `leer_prereg.py` imprime el veredicto en la línea 162, pero el bloque aún tiene `git log` (163) y `sha256sum` (165). Si cualquiera falla, el bloque "no termina sin error", la regla manda renombrar la salida "sin leerla" y repetir otro día, y el veredicto ya salió por pantalla. Quién decide si una falla fue "causa externa" o "defecto del bloque" (168-171) no está definido. La repetición es determinista con los mismos datos (la deriva de Mirova-v1 medida en el informe 1 fue 0), así que el efecto práctico es bajo, pero nada deja registro de cuántas veces se corrió.
- QUE PODRIA ELEGIR EL LECTOR: repetir hasta tener un día de lectura que le acomode, o clasificar la falla a su gusto.
- CONFIANZA: CONFIRMADO como diseño; el efecto real es bajo (SOSPECHA razonada).
- Arreglo sugerido: poner `leer_prereg.py` como último paso (o mover `git log` y `sha256sum` antes), y escribir los intentos fallidos en un registro con fecha (p. ej. un archivo `intentos.log` anexado por el propio bloque).

### N5. El control más importante contra una ventaja falsa no tiene regla (límite declarado, dirección favorable)
- ARCHIVO:LINEA: PREREGISTRO.md:111-114.
- QUE PASA: sigue declarado y sin control: una caída del scraper de Mirova-v1 agranda `h_mirova` y empuja hacia ADELANTE/EMPATE. Sólo se informa `fraccion_mirova_mas_de_4h`. Es una decisión explícita del documento, no un descuido, pero queda la narración libre ("el scraper estuvo caído", o su contrario).
- CONFIANZA: CONFIRMADO como diseño.
- Arreglo sugerido: o un umbral previo para esa fracción que degrade EMPATE/ADELANTE a INDETERMINADO, o aceptar la limitación como está.

### N6. Bloques circulares sobre días observados, no sobre días de calendario
- ARCHIVO:LINEA: leer_prereg.py:50-62.
- QUE PASA: `dias = sorted(por_dia)` ordena los días con pasada pareada (si falta un día, como el 12-08 en S222, el bloque une días separados) y el módulo `% n` pega el último día con el primero. Con una tendencia de mejora a lo largo de la ventana, esos bloques mezclan días lejanos y ensanchan el IC. Eso empuja hacia INDETERMINADO, no hacia el lado favorable a nadie.
- CONFIANZA: CONFIRMADO por lectura; efecto numérico no medido (SOSPECHA).

### N7. Citas del documento que no cuadran con S222 (cosméticas, pero el preregistro cita hechos)
- PREREGISTRO.md:72-73 dice que MODIS de noche "+0,16 h (INFORME, línea 13)" se llamó empate: la fila de MODIS noche está en INFORME.md:10, la línea 13 es MODIS día, y el "empate" de S222 se dijo por la diferencia entre medianas (2,41 contra 2,35, "unos 4 min", INFORME.md:20), no por la mediana de las diferencias (+0,16).
- PREREGISTRO.md:19-21: "dos días de Terra con +6,69 h y +29,35 h": en `seco/a_14d_1129_1212/pasadas.csv` Terra aparece tres días (11-29: 12 pasadas, 11-30: 11, 12-01: 11) mezclados con Aqua (14, 11 y 9 pasadas), y esas dos medianas son de días mixtos (veredicto.json, mediana_por_dia: 11-30 6,69 y 12-01 29,35).
- CONFIANZA: CONFIRMADO.

### N8. La evidencia del seco y los controles no entran en el sello
- QUE PASA: `seco/`, `controles.py` y los ensayos viven en `D:\...\temporales` y no están en el commit sellador (sólo 4 archivos). Las cifras que respaldan "el bloque corre", los controles y el nulo no son verificables después por un tercero. Efecto sobre la lectura: ninguno. CONFIANZA: CONFIRMADO.

## VERIFICADO LIMPIO (y contra qué)

- Código medido fijado: `git rev-parse HEAD` del worktree = c889efcb19ae1336619fa4956926ef827f54fffb; ese commit es el padre de 85374d41a.
- El bloque del PREREGISTRO.md es el que se ensayó: diff programático contra `seco/ensayo_final.sh` sólo en HASTA, SALIDA, WT y fechas. El ensayo terminó con `exit 0` y el mismo veredicto que S222 (ATRAS, 1,53, 178 pareadas, 13 días, cobertura 0,957, 8 sin pareo).
- Los 3 archivos que cubre el sello cuadran con el .sha256 local; el .sha256 local es idéntico al del remoto; leer_prereg.py y bajar_pages_por_dia.py son idénticos en local y remoto.
- Sparse en worktree: `extensions.worktreeconfig=true` en `.git/config`; `core.sparsecheckout false` en `.git/config.worktree` del checkout principal; `git sparse-checkout list` en el principal dice "this worktree is not sparse". La receta no repite el problema de S220.
- "Desde 12-02 todo MODIS es Aqua": 192 records, todos MODIS_AQUA (conté de nuevo sobre data/mirova_equivalent).
- Ventanas y unidades: latencia.py:234-235 y leer_prereg.py:94 coinciden (hasta inclusivo); franja y tolerancia de 3 min usan la misma función y valor en los dos scripts (latencia.py:117, 64; leer_prereg.py:36, 127).
- Reproducción de S222: `ensayo_final` y `a_14d` dan lo mismo que INFORME.md fila MODIS día (+1,53, 0,05 a 6,69).
- Lógica de la regla: las cuatro ramas de `regla` son exhaustivas y excluyentes (leer_prereg.py:68-75); `inf` en el peor caso no rompe `statistics.median`, el ordenamiento ni el `round` (las líneas 176-177 manejan `phi` infinito); índices de percentil correctos con B = 10000.
- Controles: tres constantes (0 h EMPATE, +1 h ATRAS, -1 h ADELANTE) y el nulo con ruido (INDETERMINADO) reproducidos desde sus `veredicto.json`.
- Sin guiones largos ni medios (`grep -c` = 0 en los tres archivos sellados y en este informe antes de entregar).
- No verificado: protección de la rama remota, comportamiento de cron-job.org, cualquier cifra de la ventana futura.

## Nota de higiene
Importé `leer_prereg.py` con `importlib` y eso creó `D:\vrp-trabajo\temporales\s223\modis_dia_prereg\__pycache__\leer_prereg.cpython-312.pyc`; lo borré de inmediato (`-I` ignora `PYTHONDONTWRITEBYTECODE`). Es posible que mis imports de `pipeline` y `scripts` hayan dejado `__pycache__` bajo `D:\vrp-trabajo\worktrees\s223_prereg_modis_dia` (no versionado, fuera del sello). No modifiqué ningún otro archivo existente.
