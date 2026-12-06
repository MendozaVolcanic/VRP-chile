# caminos.md: caminos por los que cada afirmación podría estar mal (frente C, verificador VC)

Escrito antes de abrir ningún archivo citado por el auditor, sólo con título, gravedad y puntero que me dio el encargo.
Después de este archivo no se edita; lo que aprenda va a VEREDICTO.md.

## Caminos generales (aplican a los 13)

G1. La copia local está atrasada: medir sobre la instantánea de la base (main e956bd923, loop fcca5106e), no sobre el checkout vivo de loop/activo.
G2. Un número de "hoy" (horas sin pasada, GB del repo, corridas del día) cambia entre la medición del auditor y la mía: hay que anclar a la hora del servidor y declarar ventana.
G3. La API de GitHub (insumos/*.json) puede estar truncada (paginación, per_page=200) o ser de otro instante; un conteo sobre ella no es un conteo del mes completo.
G4. El número de línea citado puede haber derivado entre commits; hay que remapear por contenido (A101).
G5. El auditor puede haber medido el repo en ejecución real (cron) y yo sólo leo código: un "no hay vigilancia" requiere buscar en TODOS los workflows y scripts, no en uno.
G6. La gravedad: puede estar sobre o subestimada respecto de la decisión de alerta que realmente tuerce.

## 501: MODIS sin nocturnas tres noches y vigilar_plataformas dice ok

- El "ok" puede ser correcto por diseño: la vigilancia mide gránulos por plataforma (no por pasada nocturna), y Terra cesó el 1-dic (ceses_esperados), así que "sin nocturna" puede ser sólo Aqua en una ventana de 3 noches con pasadas de día que cuentan.
- La ventana de 72 h puede contener pasadas diurnas de Aqua y por eso es "ok" legítimo; la ausencia de nocturnas en el sitio puede ser por el criterio de "noche" del tablero (ángulo solar), no por falta de datos.
- La causa de las tres noches puede ser otra (Aqua en maniobra, CMR congelado, NRT/Standard de NASA aún no publicado) y no una falla del vigilante.
- El auditor puede haber contado noches con el reloj UTC en vez de noche local de cada volcán.
- El "ok" puede venir de otro script (nrt-healthcheck) y no de vigilar_plataformas.py.
- Control positivo: ¿el vigilante habría dicho "alerta" si de verdad faltara una plataforma entera por 72 h? Hay que correrlo con datos sintéticos de ese hueco.

## 502: si Aqua muere la alarma sale ~71 h después; Aqua no está en ceses_esperados.json

- 72 h es VENTANA_H pero el cálculo real puede ser "último gránulo + 72 h" con cron cada 2 h: la latencia real es 72 h a 74 h, no 71 h; o puede haber un segundo umbral más corto (aviso previo) en otro lado.
- Que Aqua no figure en ceses_esperados.json es lo correcto: esa lista es de plataformas que dejan de operar a propósito, y Aqua aún vuela; la ausencia no es defecto.
- Otro vigilante (healthcheck de NRT, aviso por volcán sin datos) puede alertar antes que el de plataformas: el camino "la alarma sale a las 71 h" ignora la cobertura redundante.
- Si Aqua muriera, Terra ya cesó: MODIS entero se apaga; ¿lo cubre la alarma de "sin corrida verde" o la alerta por sensor VIIRS/MODIS? Segundo camino que el arreglo no cubre.
- Es hipotético (no ocurrió): confianza SOSPECHA; la prueba es simular, no observar.

## 503: atraso del cron produce alarmas falsas "sin corrida verde en 26 h" (18 en un mes)

- Las 18 pueden no ser todas falsas: parte pueden ser caídas reales (CMR congelado, Actions caído, S209) y el auditor las contó como atraso de cron.
- El umbral de 26 h puede estar en un archivo y la lógica en otro (el JS tiene :63 y :112; uno puede ser el umbral de 26 h y el otro un camino distinto).
- Las 18 salen de runs_200.json, que son sólo las últimas 200 corridas: la ventana puede ser menor a un mes y el "en un mes" extrapolado.
- Quizá la alarma abre un issue y lo cierra solo (autocierre): "falsa" sin daño; la gravedad 2 puede ser alta si el operador no lo ve.
- El conteo depende de cómo se definió "alarma": issues abiertos con cierto título, o ejecuciones del workflow del monitor.

## 504: Pages en 0,862 GB de 1 GB, publica ~520 MB de experimentos por exclusión por nombre, nadie vigila

- El límite de 1 GB de GitHub Pages es del sitio publicado (artifact comprimido), no del repo; el 0,862 GB puede ser sin comprimir o comprimido: la vara cambia el margen.
- La cifra 0,862 GB puede ser la medición del auditor sobre un árbol que él armó localmente, no la del artifact real del último despliegue (el workflow puede excluir más, o el artifact estar en gz).
- "Exclusión por nombre": el paso puede usar rsync --exclude con patrones que sí cubren carpetas nuevas, o un include en vez de exclude; hay que leer el paso literal.
- "Nadie vigila" puede ser falso: un paso post-despliegue, un healthcheck o un test (test de tamaño) pueden vigilar el tamaño.
- Si el despliegue falla por tamaño, el sitio queda en la versión anterior (no se cae): la gravedad depende de que el tablero lea del sitio o de raw.githubusercontent (ver 513).
- Medir el árbol real de la base (instantánea D:\main) con el mismo conjunto de exclusiones; la instantánea puede no incluir data/ completa.

## 505: par usuario/clave vencido sigue en nrt.yml y 26 workflows; sin token 8 logins fallidos por job (88 por corrida)

- Con token presente, fetch.py puede no intentar nunca el par (el login se salta): el "88 por corrida" sólo vale sin token; hoy hay token, así que el daño actual es cero y sólo es un riesgo latente.
- Las variables del par pueden estar vacías o ausentes como secrets (resolución a string vacío): el código puede detectar vacío y saltar el login sin intentar.
- "26 workflows" puede contar menciones de la variable y no usos reales; un grep no distingue un `env:` declarado de uno consumido.
- El "8 por job" y "88 por corrida" son producto de matrices (11 volcanes x 8 intentos): hay que leer fetch.py y ver si los 8 son reintentos o intentos distintos; A71 dice que los reintentos bloquean la cuenta.
- Si el token falta, el workflow podría abortar antes de llamar (guardia); hay que mirar el orden.
- Mi límite: no puedo llamar a NASA ni usar credenciales; sólo lectura de código.

## 506: el aviso del token calla si el secreto falta o el token deja de ser JWT

- token_edad.py puede imprimir un aviso/fallo explícito para secreto ausente (exit != 0) y el workflow lo convertir en issue; "calla" puede ser falso si el shell `|| true` no está.
- Las líneas 389-391 del healthcheck pueden tener un `if` que cubre el caso vacío con otro mensaje; hay que leer el paso completo.
- Que el token deje de ser JWT es hipotético; hay que correr token_edad.py con entradas sintéticas (vacío, no JWT, JWT vencido, JWT próximo a vencer) y ver exit y salida. No usar el valor real del secreto (ni imprimirlo).
- El control positivo: con un JWT sintético próximo a vencer, ¿avisa? Si no, el instrumento está muerto.
- La fecha de rotación de 50 días también está en REGISTRO_CREDENCIALES (otra vía de aviso, humana).

## 507: NRT y sombras instalan la última versión de sus librerías sin versión fija

- Puede haber un requirements.txt con pins o un constraints file; el workflow puede instalar con `-r requirements.txt` que sí fija versiones; el auditor puede haber visto sólo `pip install pkg` en una línea y no el resto.
- Puede existir un caché de pip o una imagen: la "última versión" sólo importa cuando el caché expira.
- Hay un riesgo real si numpy/pyhdf/earthaccess salta de mayor versión; pero hay que verificar si existe un test de humo posterior que lo atrape o si el job simplemente falla (rojo visible) en vez de silencioso. Un fallo ruidoso no es un fallo silencioso.
- Hay que contar qué paquetes quedan sin pin y cuáles con pin, en nrt.yml y sombra-34.yml, y compararlo con lo que pip resolvió en el último run (no puedo ver logs sin API; se puede ver con gh en cupo limitado).

## 508: nadie vigila el disparador externo (cron-job.org); sin él el cron de GitHub da ~2,5 corridas/día

- Puede existir un chequeo indirecto: el monitor de "sin corrida verde en 26 h" (503) es precisamente un vigilante del disparador; entonces "nadie vigila" es falso o parcial (sí vigila el efecto, no la causa).
- El ~2,5 corridas/día sale de runs_200.json: 200 corridas pueden mezclar workflow_dispatch y schedule; hay que filtrar por evento (el externo dispara vía API como workflow_dispatch / repository_dispatch).
- scripts/medir_atraso_despacho_nrt.py "sin workflow": puede ser que lo ejecute Nicolás a mano a propósito; un script sin workflow no es defecto.
- El auditor no puede ver cron-job.org (externo): la afirmación "sin él" es contrafactual; hay que ver si hay época del historial sin disparador (antes de configurarlo) para medir el nulo real.
- Ventana: el cron de GitHub en domingos/horas punta varía; 2,5/día puede ser una ventana mala.

## 509: repo de 13,8 GB (recomendado <5 GB) y crece ~22 MB/día

- repo.json `size` está en KB y a menudo se atrasa o incluye objetos no alcanzables hasta el próximo gc del servidor; 13,8 GB puede ser el tamaño del servidor, no del clon.
- "Recomendado <5 GB" es guía de GitHub (soft); no un límite duro; el 22 MB/día puede ser una tasa medida con dos puntos y sin ruido; hay que buscar otra medición (la memoria dice 13,7 GB en S207: crecimiento de 0,1 GB en ~?? días).
- La tasa puede salir de una diferencia entre dos instantáneas con eventos de limpieza intermedios.
- Las instantáneas locales (.git de main) pueden decir otro tamaño; `git count-objects -vH` sobre el checkout da el tamaño local, no el del servidor.
- Quién lo decide: es decisión de Nicolás (historia reescrita, filter-repo), no del auditor.

## 510: sync-mirova-csv sin timeout y con curl sin --max-time comparte push-main con el NRT

- GitHub impone timeout por defecto de 360 min por job: "sin timeout" no es infinito; pero con concurrency group push-main compartido puede bloquear al NRT 6 h si curl cuelga.
- curl puede tener `--connect-timeout`/`-m` en otra línea o en .curlrc; hay que leer las líneas 23-25 y 54 completas.
- El workflow puede usar `cancel-in-progress` o el grupo puede tener queue de 1: un job colgado puede bloquear a los pendientes (GitHub sólo guarda 1 pendiente por grupo y cancela el resto).
- Que comparta push-main con el NRT puede ser a propósito (contrato test_g4 exige group push-main o retry); no es un defecto per se.
- Hay que ver si el historial real tuvo alguna corrida de sync-mirova-csv larga (runs_200 sólo trae las 200 últimas, de todos los workflows mezclados).

## 511: 64 usos de acciones de Node 20 forzadas a Node 24

- El conteo 64 depende del patrón: contar `uses:` con actions/*@v4 + setup-python@v5 + github-script@v7; puede contar ocurrencias de líneas (sin deduplicar) o incluir carpetas _archive.
- Hay que verificar que esas versiones realmente corren en Node 20 (checkout@v4 sí, setup-python@v5 sí, github-script@v7 sí) y que GitHub forzó Node 24 (cronograma real: fecha de la deprecación).
- Es un aviso de depreciación, no un fallo; gravedad 1 razonable; SIN DATO si no puedo ver el log del runner de hoy.
- La fecha de forzado puede ser posterior a hoy (6-dic-2026): hay que mirar qué dice el propio aviso en un run.

## 512: datetime.utcnow() marcado para retiro en dos archivos de código vivo

- utcnow() está deprecado desde Python 3.12 (warning), no retirado; el CI usa qué Python: si 3.11, no hay warning.
- "Dos archivos": uno es pipeline/fetch.py:779 y el otro quedó sin citar; hay que grepear todo el repo y separar código vivo de _archive/experiments.
- utcnow() devuelve naive; el riesgo real es comparar naive con aware (A207: "epochs con timezone.utc"): ver si el uso en fetch.py:779 se compara con algo aware.
- Si sólo se imprime/loggea, gravedad 1 (o menos).

## 513: el tablero lee la sombra y la historia de los 34 desde raw.githubusercontent.com

- Puede ser una decisión deliberada (los datos de data/ no se publican en Pages por tamaño: ver 504) y entonces es un acoplamiento aceptado; el riesgo es disponibilidad/caché de raw (5 min) y rate-limit.
- Puede haber un fallback (caché, try/catch, mensaje en pantalla): "se rompe" puede ser falso; hay que leer el manejo de error del fetch.
- Si el repo pasa a privado, raw rompe; hoy es público, así que es riesgo latente.
- Los dos archivos (index.html:2177 y historia_34.js:23) pueden apuntar a distintas ramas (main vs loop) y eso es un riesgo distinto.
- El resto del tablero (11 Tier A) puede leer de Pages; el acoplamiento es sólo de los 34 (que son sombra, no producción).

---
sha256 del texto anterior a esta linea: 51201224ba35de8f7d895298aed4212274565ca5ccf39e125fdbb07c9e90f65e | hora del servidor: 2026-12-06 12:59:37 UTC (date -u)
