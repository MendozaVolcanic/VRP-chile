# Verificacion Sonnet del preregistro MODIS dia

## Paso 1: caminos de libertad posibles (escritos ANTES de leer el preregistro)
1. Ventana o fecha de lectura ambigua (UTC vs local, extremos inclusivos, fecha de adquisicion vs de corrida).
2. Version del codigo (latencia.py, pipeline) no fijada por hash.
3. Datos de entrada que cambian entre corridas (tablero publicado, MIROVA, NRT que pasa a Standard).
4. Exclusiones que esconden fallas (volcanes, pasadas, dias).
5. Pseudorreplicacion: pasadas de un mismo dia/volcan no independientes.
6. Umbral sin justificar o definido a mano.
7. Regla con casos no cubiertos (empate, datos insuficientes, discordancia entre criterios).
8. Extensiones o reintentos a discrecion.
9. Comando que no corre o hace otra cosa en Windows/Git Bash (rutas, comillas, MSYS).
10. Salida que el lector puede elegir entre dos fuentes (veredicto.json vs informe, dos metricas).
11. Definicion de "dia" para MODIS (Terra/Aqua, hora solar) y "a la par".

(Lista del paso 1 escrita antes de abrir PREREGISTRO.md. Todo lo que sigue lo comprobé con herramientas de esta sesión salvo lo marcado SOSPECHA. No corrí latencia.py ni miré adquisiciones desde 2026-12-14; verifiqué que el worktree de lectura no tiene ningún record con adquisición posterior al 2026-12-13 08:50.)

## Hallazgos, de mayor a menor libertad que le dejan al lector

### H1. El sello no existe, y aunque existiera no es evidencia de fecha
- ARCHIVO:LINEA: PREREGISTRO.md:3-4 («sellado», `PREREGISTRO.sha256`) y PREREGISTRO.md:123 (`sha256sum -c PREREGISTRO.sha256 || exit 1`).
- QUE PASA: `ls D:/vrp-trabajo/temporales/s223/modis_dia_prereg/` no lista `PREREGISTRO.sha256` (`ls PREREGISTRO.sha256` da "No such file"). El comando de lectura aborta en su primera línea. Además `ensayo_bloque.sh:6` lo reemplaza por un `echo`, así que el ensayo no probó esa línea, y el bloque "copiado tal cual" del preregistro (PREREGISTRO.md, sección corrida en seco, punto 1) no es el mismo que se ejecutó. Aun creado, es un archivo en una carpeta de `D:\...\temporales` fuera de git, escrito por la misma sesión que puede reescribir el .md y el .sha256 a la vez. No prueba que el texto existía antes de ver datos, y el sha256 no cubre latencia.py (queda sujeto sólo al `git checkout "$SELLO"`; el blob 4a6de528 sí lo comprobé con `git hash-object` en el worktree, pero el comando de lectura no lo verifica).
- COMO SE VE: el lector puede editar umbral, regla o texto y regenerar el sello el día de la lectura; nadie lo detecta.
- COMO REPRODUCIR: `ls` en la carpeta; `sed -n 6p seco/ensayo_bloque.sh`.
- CONFIANZA: CONFIRMADO (ausencia del archivo y diferencia del ensayo). Que el sello local no ancla la fecha es razonamiento, no medición.
- Arreglo sugerido (no aplicado): commitear PREREGISTRO.md, leer_prereg.py y el hash a una rama o tag con push antes del 2026-12-14 00:00 UTC y citar el sha del commit remoto; añadir `git hash-object` de latencia.py al bloque.

### H2. El tope de 1000 resultados de la API de GitHub puede dar tiempos de publicación falsos, sin aviso, en la extensión o en una lectura tardía
- ARCHIVO:LINEA: latencia.py:155-162 (`bajar_pages`, `created=>=`, `per_page=100`, `--paginate`) y latencia.py:172-174 (`publicado`).
- QUE PASA: la API de runs con filtro `created` entrega como máximo 1000 resultados. Lo medí: `total_count` con `created>=2026-09-01` es 1910 y `--paginate` devolvió exactamente 1000 filas (la más antigua 2026-11-04, la más nueva 2026-12-13). El ritmo medido es ~33 runs de pages-deploy por día (501 desde el 11-29; `pages_runs.json` de a_14d tiene 521 en 15 días). La ventana base leída el 12-30 cae bajo el tope (~18 días x 33 = ~600). La extensión (desde 12-13 hasta leer el 01-13) son ~31 días = ~1000 o más: los runs más antiguos se pierden. Si faltan, `publicado` devuelve el primer run exitoso conservado posterior al commit, que para las pasadas del inicio es muy tardío (latencias enormes, sesgo hacia ATRAS), y `sin_despliegue` no se dispara (latencia.py:309) porque sí existe algún run posterior. Lo mismo ocurre en la ventana base si se lee después de ~el 2027-01-10 o si sube el ritmo de despliegues.
- COMO SE VE: el resultado de la extensión (o de una lectura tardía) puede salir ATRAS por un artefacto, o el lector puede argumentar a conveniencia que "los datos del inicio son sospechosos".
- COMO REPRODUCIR: `gh api -X GET repos/MendozaVolcanic/VRP-chile/actions/workflows/pages-deploy.yml/runs -f "created=>=2026-09-01" -f per_page=100 --paginate -q '.workflow_runs[].created_at' | wc -l` da 1000 mientras `-f per_page=1 -q .total_count` da 1910.
- CONFIANZA: CONFIRMADO el tope y el ritmo; el efecto sobre la extensión es proyección (SOSPECHA razonada sobre el ritmo futuro).
- Arreglo sugerido: el preregistro debe fijar chequeo (`len(runs) < total_count` => lectura inválida) o bajar por trozos de fechas.

### H3. Las marcas que "no cambian el veredicto" no tienen regla de uso, y la de transporte se activa siempre
- ARCHIVO:LINEA: PREREGISTRO.md:87-100 (controles) y PREREGISTRO.md:96-98 y 134 (comando git log de cambios de workflows).
- QUE PASA: cobertura menor de 0,90, satélite y cambio de transporte se "informan, no lo cambian". No dice qué hace el lector con "con reserva" (¿afirma o no la conclusión?). El comando `git log origin/main --since --until -- .github/workflows/` lista todo commit que toque cualquier workflow. En el ensayo (`seco/ensayo_bloque/cambios_workflows.txt`, 61 líneas en 7 días, de 5 a 13 por día) y con `--no-merges` salen 40 commits (contados) en 7 días, casi todos sobre vigilancias, auditorías, SWIR y reproc, no sobre el transporte de datos. Con tasa base ~100 % la marca "ventana con cambio de transporte" nunca discrimina, y quién decide cuáles cuentan queda a criterio del lector. Además el cron externo (cron-job.org) no está en git, así que `git log` no lo ve; el preregistro lo cubre con "los que consten en el bloque de arranque" (PREREGISTRO.md:97-98), que es discrecional.
- COMO SE VE: el lector puede restarle fuerza a un ATRAS ("hubo cambio de transporte") o presentar un EMPATE como limpio, según convenga.
- COMO REPRODUCIR: `wc -l seco/ensayo_bloque/cambios_workflows.txt`; `git -C <worktree> log origin/main --since=2026-12-06 --until=2026-12-13 --no-merges --format='%h %s' -- .github/workflows/ | wc -l`.
- CONFIANZA: CONFIRMADO.
- Arreglo sugerido: lista cerrada de archivos (pages-deploy.yml, nrt.yml, sync-mirova-csv.yml) y regla escrita de qué hace cada marca con el veredicto.

### H4. La cobertura (único control contra pasadas ocultas) mide mal y deja pasar hasta 10 % de pasadas peores
- ARCHIVO:LINEA: leer_prereg.py:90-92, 111-114 y 144; latencia.py:285 y 292.
- QUE PASA: (a) `nuestras` se arma con `dia` (todas las filas de pasadas.csv), no con `par`. Una pasada sin despliegue todavía (`h_tablero` vacío, latencia.py:270) cuenta como cubierta pero sale de la diferencia (latencia.py:285). En el seco `sin_despliegue` fue 0, así que no lo vi ocurrir; es lectura de código. (b) Las pasadas con entrada de más de 48 h se excluyen en latencia.py:126 y sólo reaparecen como cobertura baja; el umbral 0,90 tolera hasta 10 % de pasadas perdidas sin marca. Una mediana ve moverse 5 puntos de percentil si 10 % de la masa se va al infinito, que es comparable al ancho de lo que se quiere resolver. En los datos reales de 11-29 a 12-12, 0 records de MODIS diurno se excluyeron por más de 48 h (calculé: las 557 exclusiones eran todas VIIRS); la cobertura vigente 0,957 viene de pasadas que MIROVA tiene y nosotros no. (c) Una cobertura baja sólo agrega la marca `reserva_cobertura` (leer_prereg.py:144), el veredicto sigue igual.
- COMO SE VE: una cobertura 0,91 con veredicto EMPATE se presenta sin reserva aunque hasta 9 % de pasadas falten justamente por ser las más lentas.
- COMO REPRODUCIR: leer leer_prereg.py:88-114; recuento por sensor/franja de `>48h` con las funciones de latencia.py sobre 2026-11-29 a 12-12 (ejecuté `cargar_records`-equivalente y salieron sólo VIIRS375 dia 272 y VIIRS750 dia 285).
- CONFIANZA: CONFIRMADO por lectura (a y c); (b) es razonamiento estadístico.
- Arreglo sugerido: cobertura sobre `par`, y una regla de cota de peor caso (reponer las faltantes con latencia infinita y exigir que el veredicto no cambie).

### H5. No hay regla de "qué corrida es la oficial" ni parada ante fallo; el comando no es repetible tal cual
- ARCHIVO:LINEA: PREREGISTRO.md:111-139 (bloque; "se repite el mismo comando más tarde" en 139).
- QUE PASA: (1) el bloque no tiene `set -e`: si `latencia.py` falla (gh o Mirova-v1 caídos), `leer_prereg.py` corre igual sobre lo que haya en `lectura/` (nada, y revienta, o los archivos de un intento anterior: lectura obsoleta). (2) Repetir "el mismo comando" falla en `git worktree add` porque `$WT` ya existe (no hay `rm`/`-f`), sigue sin parar por la ausencia de `set -e`, y reutiliza el worktree. (3) `veredicto.json` se sobrescribe en cada corrida, y la lectura (sha de Mirova-v1 y runs de Pages) se baja en vivo en cada corrida. No existe regla "vale la primera corrida completa" ni se archiva el primer resultado. (4) "no antes del 2026-12-30" no tiene tope: quien lee elige el día, y el día cambia el contenido bajado (ver H2).
- COMO SE VE: el lector puede correr dos veces y quedarse con la que prefiera, o leer el día en que el tope de H2 o un hueco de Mirova-v1 no lo afecta.
- Nota de estabilidad: comparé el consolidado de Mirova-v1 bajado hoy contra la copia del seco, 14.983 filas MODIS, 0 filas con `Fecha_Proceso_UTC` o tipo cambiados y 0 desaparecidas; la deriva de esa fuente es baja, así que el riesgo real es de decisión, no de dato.
- CONFIANZA: CONFIRMADO por lectura del bloque; la falla en rerun lo deduje del comportamiento documentado de `git worktree add` (no lo ejecuté para no tocar nada).
- Arreglo sugerido: `set -euo pipefail`, `[ ! -e "$WT" ] ||` aviso, fecha de lectura exacta (o "el primer día hábil desde") y archivar la primera salida con su sha256.

### H6. El umbral y el IC por días son defendibles, pero dejan un margen interpretativo y un IC probablemente estrecho
- ARCHIVO:LINEA: PREREGISTRO.md:58-66 (justificación del umbral), leer_prereg.py:45-56 y 134-141.
- QUE PASA: (a) El umbral 0,25 h se justifica con "del orden de 10 min, no medido" (SIN MEDIR, no verificado por mí: SOSPECHA) y con que "MODIS noche +0,16 h se ha llamado empate"; esa comparación no se re-verifica en el documento. (b) El IC remuestrea días como intercambiables. En los datos hay régimen que cambia en el tiempo (medianas diarias 29,35; 6,69; 3,2; 2,7; 1,75; 2,4; 0,61; 1,53; 0,05; 0,1; 0,29; 0,35 en orden), o sea dependencia serial fuerte. Un bootstrap de días con dependencia serial subestima la varianza, por lo que un EMPATE o un ATRAS puede salir con IC demasiado angosto (SOSPECHA, no corrí un bloque móvil). (c) El veredicto es sólo de la mediana; el seco mostró 61 % de pasadas con más de 1 h de atraso junto a mediana 1,53; una mediana ≤0,25 puede convivir con una cola larga y "a la par = SI" sería verdad sólo para el centro. Los secundarios están marcados "sólo descriptivos", por tanto la narración de la cola queda al lector.
- Potencia (verifiqué que la regla puede dar EMPATE): remuestreando los 4 días recientes (12-09 a 12-12, 45 pasadas, mediana 0,10, IC [0,05; 0,29]) en 14 días simulados centrados en 0, dio EMPATE en 40 de 40; sin centrar, EMPATE 32 y INDETERMINADO 8 de 40. Es optimista (sólo 4 días de origen), pero muestra que el instrumento no es incapaz de dar EMPATE.
- COMO REPRODUCIR: `python leer_prereg.py --out seco/a_14d_1129_1212 --repo D:/vrp-trabajo/worktrees/s223_prereg_modis_dia --desde 2026-11-29 --hasta 2026-12-12`; mediana por día en `veredicto.json`.
- CONFIANZA: (a)(b) SOSPECHA, (c) CONFIRMADO como diseño.

### H7. Los controles en seco no ponen a prueba la regla con ruido
- ARCHIVO:LINEA: PREREGISTRO.md (sección "La regla puede dar cada salida", punto 3) y `seco/control_*/veredicto.json`.
- QUE PASA: reemplazan la hora del tablero por la de MIROVA más un desfase constante. El resultado tiene varianza cero: IC [0,0], [1,1], [-1,-1] (lo comprobé en los tres `veredicto.json`: EMPATE, ATRAS, ADELANTE). Eso sólo prueba los comparadores de umbral; no prueba el nulo con la dispersión real (A110). Mi simulación de H6 sí lo hace, pero no está en el preregistro.
- CONFIANZA: CONFIRMADO.

### H8. Detalles menores de lectura/regla
- leer_prereg.py:56 fija los índices 499 y 9499 acoplados a B=10000; cambiar B daría IndexError o un percentil distinto (lo provoqué con B=1000: IndexError). No es libertad mientras B no cambie.
- PREREGISTRO.md:53 dice que si `consistente_con_resumen` es falso "manda resumen.json"; leer_prereg.py:125 sólo calcula el booleano y el veredicto usa siempre `pasadas.csv` (leer_prereg.py:82-83). Regla no implementada, ambigüedad residual (nunca falló: ambos dieron 1,53).
- La suficiencia (40 pasadas, 8 días) casi nunca limita: el seco tiene 8 a 26 pasadas pareadas por día con 12 días de 13 con datos. Con Aqua sola (112 pasadas en 10 días entre 12-02 y 12-12), 14 días darían ~150, por lo que la "extensión única" casi no se activa; no es un defecto, sólo que no protege de nada salvo caída de Aqua.
- Pasadas sin pareo (4 en el seco) y filas MIROVA FALSO_POSITIVO entran al pareo igual (latencia.py:191,197 no filtran Tipo_Registro); el seco tiene 1. Sin efecto práctico.
- La referencia MIROVA no controla caídas del scraper de Mirova-v1: una caída infla `h_mirova` y empuja hacia ADELANTE/EMPATE ("a la par: SI"), que es la dirección favorable a quien quiere confirmar la mejora. No hay control ni regla (SOSPECHA de riesgo, ningún caso en el seco: máx `h_mirova` pareado 3,77 h).
- `python` sin versión fijada; `random.Random(seed).randrange` es estable en CPython 3.x, así que bajo riesgo. Repetí el cálculo 4 semillas: mismo IC (variable discreta). No es defecto.

## VERIFICADO LIMPIO
- Código sellado: `git -C worktree rev-parse HEAD` = c889efcb19ae1336619fa4956926ef827f54fffb; `git hash-object experiments/_s196_latencia/latencia.py` = 4a6de52871f4252c96223bd80b885910a98b8ce2, igual a lo escrito en PREREGISTRO.md.
- "Desde 12-02 todo MODIS es Aqua": contado en data/mirova_equivalent del worktree, 192 records, todos MODIS_AQUA; ningún record posterior al 2026-12-13 08:50.
- Reproducción de S222: recorrí leer_prereg.py sobre seco/a_14d_1129_1212: 178 pareadas, 13 días, mediana 1,53, p10 0,05, p90 6,69, `consistente_con_resumen` true, cobertura 0,957, mismo número que INFORME.md:13 (+1,53 (0,05 a 6,69)). Reejecutado hoy, mismo resultado.
- Ensayo de la ventana de 7 días: el veredicto de `ensayo_bloque` es SIN_LECTURA (69 pareadas, 6 días), coherente con la regla (leer_prereg.py:129).
- Estabilidad de la referencia MIROVA: 0 de 14.983 filas MODIS cambiaron (Fecha_Proceso_UTC y Tipo_Registro) ni desaparecieron entre la copia del seco y el consolidado actual (sha 0047986b).
- Unidades y lógica: `acq[:10]` es día UTC; el IC remuestrea días (leer_prereg.py:45-56); las cuatro ramas de veredicto son excluyentes y cubren todo (hi<-0,25; lo>0,25; dentro; resto), `a_la_par` mapea los cinco casos (leer_prereg.py:134-143). Sin guiones largos en PREREGISTRO.md ni leer_prereg.py (`grep -c` = 0).
- Reglas de ventana: `--hasta` inclusivo (latencia.py:234) y `leer_prereg.py:74` coinciden.

## No verificado
- Que cron-job.org dispare como se describe, que el scraper consulte cada 5 min, y cualquier cifra de la ventana futura (no existe).
- El comportamiento exacto de `git worktree add` sobre ruta existente en esta máquina (no lo ejecuté).
