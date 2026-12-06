# Auditoría S213, frente C: vencimientos (lo que deja de funcionar con la fecha sin que cambie el código)

## 1. Encabezado

- Fecha y hora: hora del servidor de GitHub 2026-12-06 11:27 a 12:26 UTC (encabezado `Date` de las llamadas de esta
  sesión, en `D:\vrp-trabajo\temporales\s213-audit\c\gh\`); hora del servidor de LANCE 2026-12-06 11:52 UTC
  (`D:\vrp-trabajo\temporales\s213-audit\c\lance\h340.txt`).
- Commit medido: código y datos en main `e956bd92364a2f460b7097304c1cad1003b9fc8d` (ficha v1.160); documentos del loop
  en loop/activo `fcca5106e906655bef75194ce1f3429c4a8586dd`. El código se leyó desde la instantánea
  `D:\vrp-trabajo\temporales\s213-audit\main\`; los datos, con `git show e956bd923:<ruta>`. Lo que viene de la API de
  GitHub o de LANCE es del 2026-12-06 y se rotula «vivo, no la base».
- Modelo y esfuerzo: Claude Opus 5.5 (`claude-opus-5-5`), esfuerzo de razonamiento bajo (el que traía la sesión).
- CARPETA: `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\c\`. Cada
  medición es un script `cNN_*.py` con su salida `cNN_*_salida.txt` al lado. Temporal:
  `D:\vrp-trabajo\temporales\s213-audit\c\`.
- Llamadas externas: 8 a la API de GitHub (de 15), 4 al listado público de LANCE (de 10), 2 lecturas de documentación
  pública (docs.github.com y el changelog de GitHub; las páginas de alertas de Earthdata respondieron 403). Ninguna a
  NASA con credencial, ningún despacho.
- Qué NO miré, para que mi silencio no se lea como «todo bien»: la semántica NRT y Standard de `pipeline/store.py`
  (rondas 8 y 11 de Codex); el detector; el tablero por dentro (sólo su aviso de datos viejos); la causa de las 12
  fallas de la sombra de los 34; la pérdida parcial de un satélite en un solo volcán; el comportamiento real de GitHub
  Pages por encima de 1 GB (no se puede simular sin desplegar); la política de cron-job.org; avisos oficiales de NASA
  sobre Aqua, NOAA-20 y NOAA-21 (Earthdata devolvió 403). Detalle en SIN DATO y FUERA DE ALCANCE.

## 2. En una pantalla

1. MODIS lleva tres noches seguidas (4, 5 y 6 de diciembre) sin ninguna pasada nocturna: Terra cesó el 1-dic y a Aqua
   le faltan los gránulos nocturnos en LANCE. La vigilancia por plataforma sigue en «ok» porque Aqua entrega de día; si
   Aqua muere del todo, la alarma recién sale unas 71 h después (501, 502).
2. El cron de GitHub dispara con 5 a 8 h de atraso mediano (máximo ~22 h); los lunes pierde disparos y deja huecos de
   más de 26 h entre corridas. Eso explica buena parte de las 18 alarmas «sin corrida verde en 26 h» del último mes,
   que entrenan a ignorar el canal (503).
3. El sitio de GitHub Pages pesa 0,862 GB de 1 GB permitido; cerca de 520 MB son carpetas de experimentos viejos que
   el tablero no lee y que se publican porque la exclusión es por nombre; nadie vigila el despliegue (504).
4. El NRT instala cada corrida la última versión de earthaccess, numpy y scipy sin fijar versión, y sigue pasando el par
   usuario y clave vencido: sin token, cada job intenta 8 logins fallidos durante 22 min, 88 por corrida (505, 507).
5. El token de Earthdata vence el 2027-01-22 23:03 UTC; el aviso funciona a 10 días (desde el 2027-01-12), pero calla si el
   secreto falta o si NASA cambia el formato del token (506). Cambio de año, fechas fijas, tamaño de archivo y minutos
   de Actions: limpios.

## 3. Hallazgos (ordenados por gravedad)

### 501. MODIS sin pasadas nocturnas tres noches seguidas y la vigilancia por plataforma no lo ve
- TÍTULO: Desde el 4-dic MODIS no tiene ninguna pasada nocturna sobre los 11 Tier A y ningún vigilante lo dice como tal.
- ARCHIVO:LÍNEA o SCRIPT:SALIDA: `c08_aqua_por_noche.py` → `c08_aqua_por_noche_salida.txt`; `c07_lance_aqua_huecos.py`
  → `c07_lance_aqua_huecos_salida.txt`; `c06_simular_cese_plataformas.py` → `c06_simular_cese_plataformas_salida.txt`
  (escenario «Aqua pierde sólo las pasadas nocturnas»); regla en `scripts/vigilar_plataformas.py:128-179` (base).
- QUÉ PASA: El MIR sólo detecta de noche y la vía lo usa sólo de noche. Con Terra cesado, Aqua es la única plataforma
  MODIS; sus pasadas nocturnas sobre Chile caen hoy entre 07:15 y 09:05 UTC (la órbita derivó). LANCE no tiene
  gránulos MYD021KM de 07:30 a 09:25 UTC el día 338, de 06:30 a 10:05 el 339 y de 06:55 a 09:15 el 340 (días 337
  completo, 288 gránulos). En los datos de producción de la base, la última noche con pasada Aqua es la del 2026-12-03
  (07:25, 07:30, 09:05 UTC); las noches del 4 y 5 no tienen ninguna y el 6 tampoco al cierre de la base (09:08 UTC). El
  vigilante por plataforma cuenta records de cualquier hora en 72 h: Aqua tiene 31 records diurnos y el veredicto es
  «ok».
- CÓMO SE VE EN EL DASHBOARD: el operador ve VIIRS normal y MODIS sin pasadas de noche, sin ningún mensaje que diga
  «Aqua no entrega de noche». La única señal automática fue #1196 («Guardia K de MODIS: vigilancia ciega»), que
  describe el síntoma en la guardia, no la causa.
- CÓMO REPRODUCIRLO: `python c08_aqua_por_noche.py` (records MODIS_AQUA por noche, 11 Tier A, base e956bd923);
  `python c07_lance_aqua_huecos.py` (listados de LANCE días 337 a 340 guardados en
  `D:\vrp-trabajo\temporales\s213-audit\c\lance\`); `python c06_simular_cese_plataformas.py`.
- CONFIANZA: CONFIRMADO (medido en los datos de la base y en LANCE vivo).
- GRAVEDAD 1-5: 3. Mientras VIIRS (NOAA-20 y NOAA-21) siga, la detección nocturna continúa; lo que se pierde es la
  redundancia de MODIS y la serie MODIS que compara con MIROVA. MIROVA tampoco publica MODIS esas noches (bloque S213
  §d.1, no medido por mí).

### 502. Si Aqua muere del todo, la alarma sale unas 71 h después y no hay cese anunciado para Aqua
- TÍTULO: La vigilancia por plataforma tarda tres días en avisar la muerte de la última plataforma MODIS.
- ARCHIVO:LÍNEA o SCRIPT:SALIDA: `c06_simular_cese_plataformas_salida.txt` (escenarios «Aqua muere», +24, +48, +71 y
  +73 h); `scripts/vigilar_plataformas.py` (VENTANA_H de 72 h); `scripts/ceses_esperados.json` (sólo Suomi NPP y Terra);
  `c03_atraso_cron_github_salida.txt` (atraso del healthcheck que la llama).
- QUÉ PASA: Se simuló quitar todos los records de MODIS_AQUA desde el 2026-12-05 00:00 en los datos reales de la base.
  El veredicto queda «ok» a las +24 y +48 h y pasa a «alarma» a las +71 h. El vigilante corre dentro de
  `nrt-healthcheck.yml`, cuyo cron de las 12:00 UTC dispara con 5,2 h de atraso mediano y hasta 21,7 h (97 disparos,
  2026-08-30 a 2026-12-05), y el 2026-11-30 no disparó. Entre la muerte y el issue pueden pasar cerca de cuatro días.
- CÓMO SE VE EN EL DASHBOARD: MODIS se apaga en todos los volcanes sin explicación durante esos días.
- CÓMO REPRODUCIRLO: `python c06_simular_cese_plataformas.py`.
- CONFIANZA: CONFIRMADO (simulado con el código de la base sobre los datos de la base).
- GRAVEDAD 1-5: 2. La detección sigue por VIIRS; el costo es que el operador no sabe por qué falta MODIS.

### 503. El atraso del cron de GitHub produce alarmas falsas «sin corrida verde en 26 h» cada semana
- TÍTULO: La regla de ausencia de 26 h mide sobre todo el atraso del planificador de GitHub, no fallas reales.
- ARCHIVO:LÍNEA o SCRIPT:SALIDA: `scripts/nrt_monitor_decision.js:63` (`decidirSombra`, `maxHoras = 26`) y `:112`
  (`decidirAusencia`); `c03_atraso_cron_github.py` → `c03_atraso_cron_github_salida.txt`; issues en
  `D:\vrp-trabajo\temporales\s213-audit\insumos\issues_60.json`.
- QUÉ PASA: GitHub avisa que los eventos `schedule` «can be delayed during periods of high loads» (docs.github.com,
  events-that-trigger-workflows, sección schedule, TEXTO leído por un subagente web en esta sesión). Medido: la sombra de
  los 34 (cron 13:07 UTC) dispara con 7,9 h de atraso mediano y 22,6 h de máximo (32 disparos, 2026-11-03 a 12-05); la
  sombra de los 11 (15:00 UTC), 7,1 h y 22,0 h (36 disparos, 2026-10-30 a 12-05). Hubo huecos de más de 26 h entre
  disparos en 7 de 31 y 8 de 35 pares de disparos. En los tres workflows medidos (con el healthcheck), 17 de 31 huecos
  caen un lunes; los lunes 2026-11-23 y 11-30 las sombras no dispararon, y después del lunes 30 el atraso se encadenó:
  hubo un hueco de más de 26 h cada día del 1 al 4 de diciembre (la sombra de los 34 disparó el 12-01 03:44, 12-02 11:43,
  12-03 15:47 y 12-04 21:26 UTC). Del 2026-11-04 al 12-04 se abrieron 18 issues «Sombra ...: sin corrida verde en 26 h»;
  13 se cerraron solos en 10 a 26 h y 5 en 39 a 72 h. Lo mismo vale para
  la sincronización con MIROVA (cron cada hora): 7 disparos en 67,5 h, unos 2,5 al día en vez de 24
  (`insumos\runs_200.json`, 2026-12-03 13:42 a 12-06 09:14 UTC).
- CÓMO SE VE EN EL DASHBOARD: invisible en el tablero; en GitHub, un issue de prioridad alta casi cada semana. Un canal
  que grita cada lunes enseña a no leerlo el día que la sombra falle de verdad.
- CÓMO REPRODUCIRLO: `python c03_atraso_cron_github.py` sobre los `.raw` de
  `D:\vrp-trabajo\temporales\s213-audit\c\gh\`.
- CONFIANZA: CONFIRMADO (atraso y huecos medidos; la relación causa y efecto con cada issue es SOSPECHA fuerte: los
  issues no están pareados uno a uno con los huecos).
- GRAVEDAD 1-5: 2.

### 504. El sitio de GitHub Pages está en 0,862 GB de 1 GB y nadie vigila su despliegue
- TÍTULO: Pages publica todas las carpetas nuevas de `data/` por defecto y está a 138 MB del tope del sitio.
- ARCHIVO:LÍNEA o SCRIPT:SALIDA: `.github/workflows/pages-deploy.yml` (paso «Prepare Pages artifact»: copia `data`
  entero y borra cinco carpetas por nombre); `D:\vrp-trabajo\temporales\s213-audit\c\c04_crecimiento.txt` (peso del
  sitio por semana, calculado con `git ls-tree -l` sobre los mismos filtros del workflow).
- QUÉ PASA: GitHub dice «Published GitHub Pages sites may be no larger than 1 GB» (docs.github.com, github-pages-limits,
  TEXTO por subagente web). El sitio armado con las reglas del workflow pesa 0,862 GB en e956bd923, 0,857 el 2026-11-29,
  0,851 el 11-22, 0,836 el 11-08 y 0,751 el 10-06. De eso, unas 20 carpetas de experimentos viejos que el frontend no
  nombra en ningún `.html` ni `.js` (`data/_s154_reproc_k_historico` 161 MB, `data/_f70_a` y `_f70_b` 69 MB, `_s124_*`
  47 MB, `_s125_*` 117 MB, `_s126_*` 60 MB, `_s129_*` 62 MB y otras chicas) suman cerca de 520 MB y se publican porque la
  exclusión es una lista de nombres. (Grep de `data/<carpeta>` en `frontend\`; una ruta armada por partes no la vería.) Al ritmo de 5 a 6 MB por semana el tope
  llegaría en unas 25 semanas; una carpeta nueva bajo `data/` (por ejemplo la historia de los 87 o un reproceso) lo
  cruza el mismo día. El día después, el despliegue falla y el sitio se queda con la última versión publicada
  (SOSPECHA: no lo simulé). Ningún workflow vigila `pages-deploy.yml` (grep de `pages-deploy` y «Deploy GitHub Pages»
  en `nrt-monitor.yml`, `nrt-healthcheck.yml` y `scripts\*.py`: sólo `scripts/medir_cadencia_cron.py`, que mide).
- CÓMO SE VE EN EL DASHBOARD: el tablero se congela; a las pocas horas cada volcán pasa a «datos atrasados · última
  pasada hace ...» (`frontend/index.html:2480-2482`), que el operador leería como un problema de adquisición mientras
  el NRT está verde y los JSON del repositorio están al día.
- CÓMO REPRODUCIRLO: el `awk` de `c04_crecimiento.txt` (comando en la sección 4 de este informe) sobre `git ls-tree -r
  -l <commit>`.
- CONFIANZA: CONFIRMADO el peso y la falta de vigilancia; SOSPECHA lo que hace GitHub al pasar el tope.
- GRAVEDAD 1-5: 3 (tablero congelado en silencio con el sistema en verde).

### 505. El par usuario y clave vencido sigue conectado: sin token, 88 logins fallidos por corrida
- TÍTULO: `nrt.yml` y otros 26 workflows siguen pasando `EARTHDATA_USERNAME` y `EARTHDATA_PASSWORD`, que están vencidos.
- ARCHIVO:LÍNEA o SCRIPT:SALIDA: `.github/workflows/nrt.yml:187-190` y `:235-238`; `pipeline/fetch.py:356-402`
  (`auth`); `c09_simular_login_sin_token.py` → `c09_simular_login_sin_token_salida.txt`; lista de los 27 workflows en
  `c01_censo_workflows_salida.txt`.
- QUÉ PASA: En Actions un secreto ausente vale cadena vacía. Si el secreto `EARTHDATA_TOKEN` se borra o se renombra,
  `auth` cae a `earthaccess.login(strategy="environment")` con el par vencido. Simulado sin red: cada job hace 8
  intentos con esperas de 10 a 480 s (21,7 min) antes de quedar rojo; con la matriz de 11 volcanes son 88 intentos por
  corrida. REGISTRO_CREDENCIALES.md fila 2 dice que un workflow que usó ese par «bloqueó la cuenta 10 min» (TEXTO,
  `C:\Users\nmend\OneDrive\Escritorio\claude\REGISTRO_CREDENCIALES.md` l. 29). Además el CLAUDE.md del proyecto pide
  copiar «el `env` de `nrt.yml`» para workflows nuevos, y ese `env` trae el par vencido.
- CÓMO SE VE EN EL DASHBOARD: datos viejos; el NRT rojo a los 22 min por job.
- CÓMO REPRODUCIRLO: `python c09_simular_login_sin_token.py` (en el computador local suma 16 intentos porque existe
  `_netrc`; en Actions no hay `_netrc`, son 8).
- CONFIANZA: CONFIRMADO el número de intentos; SOSPECHA que el bloqueo de la cuenta también rechace el token.
- GRAVEDAD 1-5: 2 (requiere que el secreto falte; si pasa, puede bloquear la cuenta de la que dependen el NRT y Goes).

### 506. El aviso del token calla si el secreto falta o si NASA cambia el formato del token
- TÍTULO: `token_edad.py` devuelve «desconocido» y el paso del issue sale verde sin abrir nada.
- ARCHIVO:LÍNEA o SCRIPT:SALIDA: `scripts/token_edad.py` (`vencimiento_jwt`, `estado_token`);
  `.github/workflows/nrt-healthcheck.yml:389-391`; `c02_simular_token.py` → `c02_simular_token_salida.txt`.
- QUÉ PASA: Con tokens fabricados: vence 2027-01-22 23:03 UTC, «ok» hasta 10,04 días antes, «renovar» desde
  2027-01-12 23:04 UTC, «vencido» el día después. Con el secreto vacío, con un token opaco (no JWT) o con un JWT sin
  `exp`, el estado es «desconocido» y el workflow imprime «sin issue» y termina en 0. El vencimiento real lo cuenta NASA;
  si NASA cambia el formato del token, el aviso muere sin que nadie lo note y el próximo vencimiento llega sin aviso, como
  en julio y en octubre (REGISTRO_CREDENCIALES.md l. 28: «el NRT estuvo caído del 2026-10-03 07:36 al 2026-10-08»).
  Una revocación tampoco se ve (ya registrado en esa misma fila).
- CÓMO SE VE EN EL DASHBOARD: invisible hasta que el token vence.
- CÓMO REPRODUCIRLO: `python c02_simular_token.py`.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 2.

### 507. El NRT y las sombras instalan la última versión de sus librerías en cada corrida
- TÍTULO: `pip install earthaccess numpy h5py scipy pyyaml pyproj` sin versión fija.
- ARCHIVO:LÍNEA o SCRIPT:SALIDA: `.github/workflows/nrt.yml:149-152`; `.github/workflows/sombra-34.yml:102-106`;
  `requirements.txt` (sólo mínimos, `earthaccess>=0.9.0`).
- QUÉ PASA: Cada corrida resuelve la versión del día en PyPI. Una versión mayor nueva de earthaccess (cambio de login o
  de búsqueda), de numpy o de scipy (`scipy.ndimage` hace el agrupamiento) puede romper el NRT o, peor, cambiar números
  sin error, el mismo día en que se publica y sin cambiar una línea del repositorio. El entorno local tiene earthaccess
  0.17.0, numpy 2.4.4 y scipy 1.17.1; no pude medir qué resuelve PyPI hoy (la consulta de versiones no respondió a
  tiempo para 4 de 7 paquetes, `D:\vrp-trabajo\temporales\s213-audit\c\c11_pip_hoy.txt`).
- CÓMO SE VE EN EL DASHBOARD: o NRT rojo, o un cambio de detección que nadie decidió.
- CÓMO REPRODUCIRLO: leer las líneas citadas; comparar versiones instaladas en dos corridas del NRT (log del paso
  «Install dependencies»).
- CONFIANZA: CONFIRMADO que no hay versión fija; SOSPECHA el efecto (no ocurrió en lo medido).
- GRAVEDAD 1-5: 2.

### 508. Nadie vigila el disparador externo del NRT (cron-job.org)
- TÍTULO: Si el PAT o la cuenta de cron-job.org dejan de funcionar, el NRT sigue verde con menos corridas y nadie se
  entera.
- ARCHIVO:LÍNEA o SCRIPT:SALIDA: `insumos\runs_200.json` (35 de 42 corridas NRT terminadas en 67,5 h vinieron de
  `workflow_dispatch`, casi todas a las hh:10 entre 01:10 y 12:10 UTC; 7 de `schedule`); grep: `scripts/medir_atraso_despacho_nrt.py`
  no lo llama ningún workflow; REGISTRO_CREDENCIALES.md l. 58 (PAT `vrp-chile-cron-externo` «sin vencimiento»).
- QUÉ PASA: El registro supone que sin el disparador externo el NRT vuelve al cron de GitHub con «~4,75 corridas/día».
  En la ventana medida el cron de GitHub dio 7 corridas en 67,5 h, unas 2,5 al día. Sin el disparador, una pasada
  nocturna podría esperar muchas horas para procesarse. Nada abre un issue si los despachos se detienen.
- CÓMO SE VE EN EL DASHBOARD: la latencia sube (pasadas que llegan horas tarde); el NRT sigue verde.
- CÓMO REPRODUCIRLO: contar por `event` las corridas de «NRT VRP Pipeline» en `insumos\runs_200.json`.
- CONFIANZA: CONFIRMADO la falta de vigilancia y la cadencia medida; SOSPECHA la latencia exacta sin el disparador.
- GRAVEDAD 1-5: 2.

### 509. Un repositorio de 13,8 GB que crece unos 20 MB al día
- TÍTULO: El repositorio pasa casi tres veces el tamaño que GitHub recomienda con fuerza.
- ARCHIVO:LÍNEA o SCRIPT:SALIDA: `insumos\repo.json` (13.812.168 KB a las 09:31 UTC) y API de esta sesión (13.814.831
  KB a las 12:22 UTC); `D:\vrp-trabajo\temporales\s213-audit\c\c05_crecimiento_objetos.txt`.
- QUÉ PASA: GitHub dice «less than 5 GB is strongly recommended» (docs.github.com, about-large-files-on-github, TEXTO
  por subagente web). El repo está en 13,8 GB. Dos medidas de crecimiento coinciden: +2,66 MB en 2 h 51 min según
  GitHub (unos 22 MB por día) y 0,11 a 0,13 GB por semana de objetos nuevos comprimidos en el clon local (semanas
  2026-11-22 a 11-29 y 11-29 a 12-06). Entran 1.179 a 1.408 commits por semana a main, porque cada corrida reescribe JSON
  de 15 a 17 MB. No hay una fecha de corte dura; los riesgos son clones y checkouts más lentos, el tope recomendado de
  Pages para el repositorio fuente y que GitHub pida reducirlo.
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `gh api repos/MendozaVolcanic/VRP-chile --jq .size` en dos momentos; el comando de
  `c05_crecimiento_objetos.txt` (sección 4).
- CONFIANZA: CONFIRMADO el tamaño y el ritmo; SOSPECHA la consecuencia.
- GRAVEDAD 1-5: 2.

### 510. La sincronización con MIROVA no tiene tope de tiempo y comparte el grupo `push-main` con el NRT
- TÍTULO: Un cuelgue de `sync-mirova-csv.yml` puede retener el grupo del NRT hasta 6 horas.
- ARCHIVO:LÍNEA o SCRIPT:SALIDA: `.github/workflows/sync-mirova-csv.yml` (sin `timeout-minutes`, `concurrency: group:
  push-main, cancel-in-progress: false`); `scripts/sync_mirova_csv.sh:23-25` y `:54` (`curl -fsSL` sin `--max-time`);
  `c01_censo_workflows_salida.txt` (jobs sin tope).
- QUÉ PASA: Sin `timeout-minutes` un job puede durar «up to 6 hours» (docs.github.com, límites de Actions, TEXTO por
  subagente web). Si la descarga desde raw.githubusercontent.com se queda colgada, el grupo `push-main` queda tomado; en
  un grupo de concurrencia sólo espera una corrida y la siguiente cancela a la que esperaba, así que el NRT se atrasa
  hasta que el cuelgue termine. En la ventana medida no hubo cancelaciones por concurrencia: la única corrida NRT
  cancelada (47364119808, 2026-12-04 15:22 UTC) la canceló una persona («The run was canceled by @MendozaVolcanic»,
  anotación leída por la API en esta sesión).
- CÓMO SE VE EN EL DASHBOARD: atraso del NRT de hasta 6 h, en verde.
- CÓMO REPRODUCIRLO: leer las líneas citadas.
- CONFIANZA: SOSPECHA (latente, 0 ocurrencias en 67,5 h).
- GRAVEDAD 1-5: 2.

### 511. Acciones de Node 20 forzadas a correr en Node 24
- TÍTULO: 64 usos de acciones que GitHub ya marca como de Node 20.
- ARCHIVO:LÍNEA o SCRIPT:SALIDA: `c01_censo_workflows_salida.txt` (checkout@v4 en 25 workflows, setup-python@v5 en 23,
  upload-artifact@v4 en 44, download-artifact@v4 en 13, github-script@v7 en 2, deploy-pages@v4 en 1); anotación del job
  145149186476: «Node.js 20 is deprecated ... being forced to run on Node.js 24: actions/upload-artifact@v4».
- QUÉ PASA: GitHub publicó el 2026-09-23 «Runners now use Node 24 for JavaScript actions» (blog.github.com changelog,
  TEXTO por subagente web). Hoy funcionan (despliegues y subidas en verde el 6-dic). Si GitHub retira la compatibilidad
  para esas versiones, fallan todos los workflows que suben artefactos.
- CÓMO SE VE EN EL DASHBOARD: invisible hasta que falle.
- CÓMO REPRODUCIRLO: `python c01_censo_workflows.py`.
- CONFIANZA: CONFIRMADO el uso y el aviso; SOSPECHA el corte (sin fecha anunciada encontrada).
- GRAVEDAD 1-5: 1.

### 512. `datetime.utcnow()` marcado para retiro en una versión futura de Python
- TÍTULO: Dos archivos de código vivo usan `datetime.utcnow()`.
- ARCHIVO:LÍNEA o SCRIPT:SALIDA: `pipeline/fetch.py:779` (aviso visto en `c15_pytest_cmr_plazo_salida.txt`: «is
  deprecated and scheduled for removal in a future version»); conteo por grep: 2 archivos en `pipeline\` y `scripts\`.
- QUÉ PASA: El CI fija Python 3.11 en 87 de 88 usos de `python-version`, así que no se rompe mientras no se suba Python.
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `grep -c "utcnow()" pipeline/*.py scripts/*.py`.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD 1-5: 1.

### 513. El tablero lee la sombra y la historia de los 34 desde raw.githubusercontent.com, no desde Pages
- TÍTULO: Dos vistas del tablero dependen de un servicio de GitHub distinto del sitio publicado.
- ARCHIVO:LÍNEA o SCRIPT:SALIDA: `frontend/index.html:2177` (`SOMBRA_34_BASE =
  "https://raw.githubusercontent.com/MendozaVolcanic/VRP-chile/main/data/sombra_34/"`); `frontend/historia_34.js:23`
  (`HISTORIA_34_BASE`, mismo host); `.github/workflows/pages-deploy.yml` borra `data/sombra_34` y `data/historia_34`
  del sitio.
- QUÉ PASA: Esas dos vistas no dependen del despliegue de Pages sino de que raw.githubusercontent.com sirva el archivo
  de la rama main. Si GitHub limita las descargas sin autenticar de ese host, si el repositorio se vuelve privado o si
  cambia de nombre, las vistas de los 34 dejan de cargar mientras el resto del tablero funciona.
- CÓMO SE VE EN EL DASHBOARD: los volcanes fuera del NRT sin datos o con error de carga.
- CÓMO REPRODUCIRLO: leer las líneas citadas.
- CONFIANZA: CONFIRMADO la dependencia; SOSPECHA la falla (no medí límites de raw.githubusercontent.com).
- GRAVEDAD 1-5: 1.

## 4. Comandos de las mediciones sin script propio

- C04 peso del sitio por semana (salida `D:\vrp-trabajo\temporales\s213-audit\c\c04_crecimiento.txt`): por cada fecha,
  `c=$(git rev-list -1 --first-parent --before=<fecha> e956bd923)` y `git ls-tree -r -l $c` sumando con `awk` los
  archivos de `frontend/`, `imagenes/`, los dos CSV y `data/` salvo `sombra_34`, `sombra_codigo_mirova`,
  `guardia_k_modis`, `guardia_k_viirs` e `historia_34` (las mismas reglas de `pages-deploy.yml`). Pregunta 1: si el
  sitio no creciera, las siete fechas darían lo mismo; se ve el salto de octubre. Pregunta 2: el árbol completo (1,783 GB)
  sale distinto del sitio (0,862 GB): el filtro actúa.
- C05 objetos nuevos por semana (`c05_crecimiento_objetos.txt`): `git rev-list --objects B --not A | cut -d' ' -f1 |
  git cat-file --batch-check='%(objecttype) %(objectsize) %(objectsize:disk)'`. La primera versión, sin el `cut`, dio 0
  blobs: era el instrumento muerto, se corrigió y se repitió.
- C14 último dato por carpeta (`c14_ultimo_dato.txt`): `git log -1 --format='%cI %an | %s' e956bd923 -- <carpeta>`.
- C10 IDs heredados en el código (`c10_ids_en_codigo_salida.txt`): `grep -rl -- <ID> pipeline scripts .github tests
  frontend` en la instantánea de main.

## 5. Pendientes heredados (puerta de entrada, filas del frente C)

Veredictos con evidencia de hoy. «Fuera de eje» quiere decir que la fila cayó en C por una palabra clave pero trata la
semántica de datos, no un vencimiento; la dejo SIN DATO para que la tome su frente.

| Fila (id_origen) | Veredicto | Evidencia de hoy |
|---|---|---|
| S179-2.1 (posición de V375 antes de mergear #974) | SIN DATO | Fuera de eje. #974 no está entre los PR abiertos (`insumos\prs_abiertos.json`: sólo #1167 y #913). |
| S179-2.4 y S179-5.3 (rebasar #974 y #983) | SIN DATO | Ninguno de los dos está abierto (mismo insumo); no medí si se mergearon o cerraron. |
| S179-2.7 (vigilancia «la vía calla y K también») | SIN DATO | Fuera de eje (frente de paridad). |
| S179-5.4 (vigilante diario; aviso de MODIS muerto fuera de la guardia) | EN PARTE | La segunda mitad es de mi eje: `vigilar_plataformas.py` avisa la muerte total de Aqua a las ~71 h (502), pero no la pérdida sólo nocturna (501). |
| F6-104, F6-112, F6-114 (NRT verde sin medir; pasada fallida no medida) | EN PARTE | El código los cita (`scripts/cobertura_publicada.py`, `pipeline/fetch.py`, `scripts/run_pipeline.py`; `c10_ids_en_codigo_salida.txt`); no lo vi funcionar en Actions. |
| R10FX-101 = R10FX-105 (R8FU-106, juzgada que no caduca) | SIN DATO | El código y una prueba lo citan (`scripts/vigilancia_sombra.py`, `tests/test_r8fu106_juzgadas_caducan_s210.py`); no lo ejecuté. Fuera de eje. |
| R10FX-102 (frescura de los 34 sin días ni sensores) | SIN DATO | 0 citas en el código. Fuera de eje (frente de la sombra). |
| R10FX-106, R10FX-107 | SIN DATO | 0 citas. Fuera de eje. |
| R10FX-108 (referencia parcial por volcán) | SIN DATO | 10 archivos lo citan; no medido. |
| R10 decisión 4 (102, 106, 107 como deuda) | SIN DATO | Igual que las filas anteriores. |
| R10FX-103 (aviso preventivo del token) | VIGENTE | C02: con secreto ausente el aviso dice «desconocido» y no abre issue (506). C09: el NRT sale rojo, pero tras 8 logins con el par vencido por job (505). |
| R10FX-104 (OSF sin logs se lee sin novedades) | SIN DATO | No simulé `vigilar-osf-mirova.yml`. |
| R11FY-102 y su decisión 1 | VIGENTE en la base | 0 citas en el código de e956bd923; el arreglo es posterior a la base (se hace en paralelo). Fuera de eje. |
| R11FY-101, 105, 107, V202; R11 decisión 4 | SIN DATO | Fuera de eje (semántica NRT y Standard). |
| R11FY-106 (LANCE confía la fecha al servidor) | SIN DATO | No simulé un servidor que mienta la fecha. |
| R4FA-109; R4FA-101, 102, 104, 107, V201 | SIN DATO | Fuera de eje. |
| R4FC-101, 102 (D-9) | SIN DATO | Fuera de eje. |
| R5FCD-102, 104, 107, V202 | SIN DATO | Fuera de eje. |
| R6C-105 (CMR con 503 lentos pasa el paso de 50 min) | YA CORREGIDO | `pipeline/fetch.py:1207` (plazo de red de CMR) y `tests/test_cmr_plazo_r6c105_s206.py`: 14 pasaron, corrida sola en esta sesión (`c15_pytest_cmr_plazo_salida.txt`). |
| R7FS-103 = R7C-110 (el plazo corta un CMR sano lento) | SIN DATO | Límite declarado; no simulé un CMR lento y sano. |
| R7FS-104 = R7C-109 (Standard a medias sin falla) | YA CORREGIDO | `pipeline/fetch.py:1401` y `pipeline/lance_respaldo.py:72` (R9FW-102); `tests/test_fetch_respaldo_lance_s203.py`: 44 pasaron (`c16_pytest_respaldo_lance_salida.txt`). |
| R7FS-109 = R7C-108 (el plazo no cubre auth ni descarga) | SIN DATO | No simulado. |
| R7 decisión 2 | SIN DATO | Igual que 103, 104 y 109. |
| R8FU-102, 103, 106, 109; R8C-122; R8 decisiones 2, 3 y 7 | SIN DATO | Fuera de eje (semántica de `store.py`). |
| R8C-V202 (20 NRT de Aqua del 23-nov fuera de la ventana del cron) | SIN DATO | No medido; relacionado con 503 (atraso del cron). |
| R9FW-102 y su decisión 1 | YA CORREGIDO | Igual que R7FS-104 (C16, 44 pasaron). |
| R9FW-110 (umbral del sol) | SIN DATO | Una prueba lo cita (`tests/test_filtro_noche_umbral_sol_r9fw110_s209.py`); no la ejecuté. |
| R9FW-107 (ítem ilegible de LANCE) | SIN DATO | 0 citas; no simulado. |
| R9FW-108 (pérdida parcial no vista por la vigilancia por plataforma) | VIGENTE | C06 escenario nocturno: «ok»; caso real del 4 al 6 de diciembre (501). |
| R9FW-109 (la sombra sale de su ventana a los 8 días) | EN PARTE | C13 confirma una ventana de 8 días (2026-11-29 a 12-06 con `lookback=7`); no medí la cobertura del barrido semanal. |
| R9FW-111 (corte del NRT pierde progreso parcial) | SIN DATO | No simulado. |
| R9 g1 (R9FW-112: el monitor dice que Terra sigue) | YA CORREGIDO por el paso del tiempo | C06 base: Terra aparece como cese confirmado, sin pendientes; los records anteriores al cese salieron de la ventana de 72 h. No cambió el código. |
| D17 (presupuesto) | SIN DATO | Fuera de eje. |
| S213-d.1 (Aqua sin datos de noche, días 338 y 339) | VIGENTE y ampliado | C07: el día 340 (6-dic) también tiene el hueco nocturno, de 06:55 a 09:15 UTC. |
| S213-d.2 (la vigilancia de la guardia MODIS confunde hueco de Aqua con guardia caída) | VIGENTE | #1196 abierto (`insumos\issues_60.json`); `scripts/vigilancia_guardia_modis.py` no tiene manejo propio de huecos de Aqua (grep de «1196», «hueco de aqua»: 0). En C14 la guardia K de MODIS corrió verde el 2026-12-05 23:27 y su último dato es del 12-05 00:28. |
| S213-d.6 (Aqua se degrada) | VIGENTE | Tercera noche seguida (C07, C08). |
| S213-d.7 (rojos ocasionales por borde de Aqua en el norte) | SIN DATO | No medido. |

Filas SIN_FRENTE y filas donde C aparece sólo en la regla, descartadas con una línea:
- S179-2.2, 2.3, 5.2 (plazo y condiciones de la reversión): reglas de reversión, no vencimientos.
- S179-2.5 (mecanismo de reversión): no es de vencimientos.
- S179-3.sin_verificar: lista de pendientes del tablero, no es de vencimientos.
- R10 decisión 2 (R10FX-108): duplica la fila de R10FX-108.
- R10FX-110, R10FX-111, R11FY-108, R8FU-111, R8C-V201, R8C-V203, R4C-V201, R5C-106, R5 g1, R8 decisión 4, S105: pruebas,
  semántica o proceso; no son de vencimientos.
- R4FD-110 (resubida de artefactos depende de GitHub): sí es dependencia externa; SIN DATO, no lo simulé.
- R11 decisión 2, R4FB, R6 decisión 2, R7FT-105, R7 decisión 3, R9FW-103, S213-d.4: no son de vencimientos.
- S213-d.3: duplica R11FY-102.
- S213-d.8 (#1161 en el barrido del domingo 6-dic 20:43 UTC): es de mi eje, pero todavía no ocurre (hora del servidor
  12:26 UTC). El único disparo del barrido hasta hoy, el del domingo 2026-11-29, salió el lunes 11-30 a las 02:13 UTC
  (5,5 h tarde; `c19_barrido_corridas.txt`); conviene buscarlo el lunes 7-dic UTC, no el domingo.

## 6. SEGUIMIENTOS (fuera de mi eje)

- La sombra de los 34 falló en 12 de 39 corridas de la página (2026-11-03 a 12-05) y la sombra de los 11 en 8 de 38;
  varias fallas duran de 86 a 116 min (`c18_duracion_vs_tope_salida.txt`). No busqué la causa. Confianza: CONFIRMADO el
  conteo; la causa, SIN DATO.
- `tests/test_guard_declarado_vs_efectivo_s131.py:93-105` exige `push-main` **o** reintento, mientras el CLAUDE.md del
  proyecto dice «no ambos»; `sync-mirova-csv.yml` tiene los dos. La prueba no ve la contradicción. Confianza: CONFIRMADO
  (lectura). Gravedad 1.
- El token de Earthdata del NRT es probablemente el mismo que usa Goes S20b (REGISTRO_CREDENCIALES.md l. 28 y 30):
  revocarlo para Goes apaga el NRT. Ya registrado; lo repito porque es una dependencia oculta entre proyectos.

## 7. VERIFICADO LIMPIO

- Cambio de año 2026 a 2027: `python c13_cambio_de_anio.py`. La ventana de la sombra con hoy 2027-01-02 va del
  2026-12-26 al 2027-01-02, y las rutas de LANCE pasan de `2026/365` a `2027/001`. Vara: el calendario. Lo vería roto:
  sí (un día faltante o un `2026/001`).
- Fechas fijas en código vivo: `python c12_fechas_fijas.py`, 82 archivos, 35 líneas con año. Todas son fechas de inicio
  o de casos ya juzgados; ninguna fija un fin que venza. Control positivo: `SOMBRA_DESDE` encontrado. Límite: no ve
  fechas armadas por partes.
- Tamaño de archivo: el mayor publicado pesa 28,1 MB (`data/_s124_villarrica_op_ab/Villarrica.json`) y el mayor de
  producción 17,5 MB; GitHub bloquea desde 100 MiB y avisa desde 50 MiB. El JSON de producción de Puyehue creció 0,4 MB
  en dos semanas (`c04_crecimiento.txt`). Vara: docs.github.com about-large-files-on-github.
- Minutos de Actions: el repositorio es público (API de esta sesión: `"visibility":"public"`) y GitHub dice «free for
  standard GitHub-hosted runners in public repositories». Vara: la página de facturación de Actions.
- Corte de búsqueda por cese: `python c17_cese_cumplido.py`. Terra deja de buscarse desde el 2026-12-02 (cese a las 16:00
  del 1-dic) y Suomi NPP desde el 2026-11-03; Aqua y NOAA-20 se siguen buscando. Vara: `scripts/ceses_esperados.json`.
- Aviso del token a 10 días con token JWT: `python c02_simular_token.py`. Vara: REGISTRO_CREDENCIALES.md fila 1 (vence
  2027-01-22 23:03 UTC, rotar antes del 2027-01-12). El cron del healthcheck se atrasa hasta 21,7 h, pero 10 días de
  margen lo absorben.
- Vigilancia por plataforma ante la muerte total de un satélite VIIRS: `python c06_simular_cese_plataformas.py`, NOAA-21
  muerto da «alarma» a las +73 h; todo callado da «caida_general» (lo toma el healthcheck a las 48 h).
- Plazo de CMR y respaldo de LANCE con catálogo congelado: las dos pruebas del repo, corridas solas, pasan (14 y 44).
- Verde sin producir: `c14_ultimo_dato.txt` contra `insumos\runs_200.json`. Todos los workflows que publican tienen
  dato posterior a su última corrida verde salvo la guardia K de MODIS (verde el 12-05 23:27, último dato 12-05 00:28),
  explicado por la falta de pasadas nocturnas de Aqua (501) y ya avisado por #1196. Esta medición vuelve a encontrar el
  defecto conocido de la línea base roja, así que su cero en los demás vale.
- Norway Problem (`on:` sin comillas): 0 de 65 workflows (`c01_censo_workflows_salida.txt`).

## 8. SIN DATO

- Avisos oficiales de NASA sobre Aqua, NOAA-20 y NOAA-21: las páginas de alertas de Earthdata respondieron 403 al
  subagente web. No sé si NASA anunció algo sobre Aqua.
- Qué versiones resuelve PyPI hoy para earthaccess, numpy, scipy y h5py: la consulta no respondió a tiempo.
- Lo que hace GitHub Pages con un sitio de más de 1 GB: no se puede probar sin desplegar.
- La política de cron-job.org ante fallas repetidas (si desactiva el trabajo): no consultada.
- La pérdida parcial de un satélite en un solo volcán: la vigilancia cuenta por plataforma, y mi simulación también.
- La causa de las fallas de la sombra (seguimiento).
- R10FX-104 (OSF), R11FY-106 (fecha del servidor LANCE), R9FW-107 y R9FW-111: no simulados.

## 9. FUERA DE ALCANCE

- La semántica NRT y Standard de `pipeline/store.py` (rondas 4, 8 y 11 de Codex).
- El detector, la paridad con MIROVA, el tablero por dentro y la sombra de los 34 como producto.
- Modificar o arreglar cualquier cosa: no toqué nada fuera de mi carpeta.

## 10. FORMAS DE MEJORAR (cada una atada a un hallazgo o medición)

- 501: que `vigilar_plataformas.py` cuente las pasadas **nocturnas** por plataforma además del total, y que avise cuando
  MODIS (o cualquier plataforma) se quede sin noche 2 noches seguidas; y un aviso en el tablero «Aqua sin pasadas
  nocturnas desde ...», como el que ya existe para los ceses (`frontend/cese_plataformas.js`).
- 502: bajar la ventana de 72 h para la última plataforma de un sensor (Aqua es hoy todo MODIS), o vigilar por sensor
  además de por plataforma.
- 503: cambiar la regla de ausencia de 26 h por una de 50 h (dos disparos perdidos seguidos), o agregar un disparo
  externo a las sombras como el del NRT; mover los crons fuera del inicio de hora y del lunes no se puede (el lunes UTC
  es carga de GitHub), pero sí sumar un segundo disparo diario.
- 504: publicar por lista blanca (copiar sólo las carpetas que el tablero lee) en vez de excluir por nombre; con eso el
  sitio baja cerca de 520 MB. Y un vigilante del despliegue: si `pages-deploy.yml` lleva N corridas rojas, issue.
- 505: quitar `EARTHDATA_USERNAME` y `EARTHDATA_PASSWORD` de `nrt.yml` y de los 26 workflows, y que `auth` no intente
  login sin token (un token vacío en CI es error inmediato, sin reintentos).
- 506: tratar «desconocido» con el secreto presente como alarma (el formato cambió) y no como silencio.
- 507: fijar versiones (`pip install -r` de un archivo con versiones exactas) y subirlas en un PR que corra la
  línea base.
- 508: un vigilante que cuente los `workflow_dispatch` del NRT en las últimas 6 h de la noche chilena y abra issue si
  son 0.
- 509: sacar del historial las carpetas de experimentos viejos de `data/` o mover los JSON grandes de producción a un
  almacenamiento aparte (es decisión de Nicolás; es una reescritura de historia).
- 510: `timeout-minutes: 10` en `sync-mirova-csv.yml` y `--max-time 120` en sus `curl`.

## 11. COSAS QUE FALTAN

- Un calendario de vencimientos con dueño: el token vence el 2027-01-22, en pleno enero; si Nicolás está de vacaciones,
  nadie más sabe rotarlo (lo sufre el OVDAS, que se queda sin NRT como en julio y en octubre).
- Un vigilante del disparador externo (lo sufre la latencia de las alertas nocturnas).
- Un vigilante del despliegue de Pages (lo sufre el operador que ve el tablero congelado y lo cree un problema de
  adquisición).
- Un registro de las versiones de librerías con que corrió cada pasada (lo sufre quien tenga que explicar un cambio de
  detección que nadie decidió).
- Una entrada «degradado» para Aqua en `scripts/ceses_esperados.json` o en el tablero, aunque NASA no haya anunciado un
  cese (lo sufre el operador, que ve MODIS sin noche sin saber por qué).

## 12. PRUEBAS DE CAMPO

- Mirar LANCE MYD021KM los días 341 y 342 (7 y 8 de diciembre) entre 06:00 y 10:00 UTC. Decide si Aqua perdió la noche
  de forma permanente; desbloquea la decisión de declarar MODIS «sólo de día» en el tablero.
- El lunes 7-dic, mirar si el barrido semanal (`barrido-huecos.yml`) disparó y si cubrió #1161. Decide S213-d.8.
- En el próximo despliegue de Pages, mirar la duración del paso de despliegue (GitHub corta a los 10 min:
  «deployments will timeout if they take longer than 10 minutes», docs.github.com github-pages-limits, TEXTO por
  subagente web) y el tamaño del artefacto subido. Decide cuánta urgencia tiene 504.
- Entre el 2027-01-12 y el 2027-01-14, confirmar que el issue «EARTHDATA_TOKEN por vencer» se abrió solo. Decide si el
  aviso funciona de verdad en producción, no sólo en la simulación.
- En la cuenta de cron-job.org, mirar el historial de ejecuciones y si hay fallas recientes del trabajo del NRT. Decide si
  el disparador externo es frágil.
