# VEREDICTO del verificador VC (frente C, auditoría S213)

## Encabezado

- Fecha y hora del servidor: 2026-12-06, entre 12:58 y 13:35 UTC (`date -u`; encabezado `Date` del API de GitHub coherente, insumos/HORA_SERVIDOR.txt dice 09:31 GMT para la toma de los insumos).
- Base: código en main e956bd92364a2f460b7097304c1cad1003b9fc8d (instantánea D:\vrp-trabajo\temporales\s213-audit\main\), documentos del loop en fcca5106e (instantánea ...\loop\). Todo número nombra su base. Lo que leí de `origin/main` local (408b7569d, 2026-12-06 12:43Z) está rotulado «posterior a la base».
- Modelo: Sonnet 5.5 (claude-sonnet-5-5). Esfuerzo: high, según lo fijó y registró quien orquesta; no lo infiero ni lo verifico yo.
- CARPETA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\vc\ (VEREDICTO.md, caminos.md, hallazgos.csv, scripts\). Temporal: D:\vrp-trabajo\temporales\s213-audit\vc\ (datos de la base extraídos con `git show e956bd923:data/mirova_equivalent/<V>.json`, 166 MB; copia de origin/main, 166 MB; runs de las sombras de la API).
- caminos.md: escrito antes de abrir ningún archivo citado. sha256 del texto previo al pie: `51201224ba35de8f7d895298aed4212274565ca5ccf39e125fdbb07c9e90f65e`, hora 2026-12-06 12:59:37 UTC. sha256 del archivo con su pie (tal como quedó, no se volvió a editar; verificado otra vez a las 13:30:31 UTC): `1f987df46c1cd0f0d32f0f7ae295f4f56f06e30733b23c7de80ec118d82d02e0`.
- No abrí experiments\_s213_audit\c\ (informe del auditor), ni docs/PLAN_AUDITORIA_S213.md, ni otras carpetas experiments\_s213_*.
- Llamadas: API de GitHub 6 de 8 (2 listas de corridas de las sombras, 1 artefactos de Pages, 1 tamaño del repo, 2 de `rate_limit`); NASA 0; credenciales 0; ningún secreto impreso. Fuera de GitHub: `raw.githubusercontent.com/actions/*/action.yml` (lectura de 9 archivos `using:`) y dos páginas de documentación vía WebFetch. No corrí pytest. Procesos pesados: ninguno sobre 1 GB.
- Qué NO miré (mi silencio no es «todo bien»): logs de ejecución de Actions (no abrí ninguno, así que no sé qué versiones resolvió pip ni si hoy se emite el aviso de Node 20); la causa de por qué Aqua no trae pasada nocturna el 4, 5 y 6-dic (sólo puedo ver que el sistema no la tiene; no llamé a CMR); el estado real de los secretos de GitHub; el panel de cron-job.org; el efecto de cada falla de las sombras.

## En una pantalla

1. Los 13 hallazgos son reales en el hecho que describen; ninguno es falso. Pero 8 vienen con un número o una conclusión que no se sostiene tal cual: 501 (tres noches: sólo dos están completas), 502 (71 h: son 75 a 88 h, más el atraso del cron), 503 (de 18 alarmas sólo 6 son atraso), 505 (los 8 logins por job no ocurren en lo programado: hay guard desde S160), 504 (el 1 GB es contra 0,85 GB sin comprimir y el artefacto real pesa 91 MB), 509 (el umbral actual de GitHub es 10 GB, no 5), 511 (64 usos es el conteo de upload-artifact; los de Node 20 son 152), 512 (9 usos, no 2 sitios).
2. Lo más relevante para operación: 501 + VC-03. Aqua no trae pasada nocturna el 4 y 5-dic en los 11 Tier A, el sistema lo registró como día «cerrado» sin nada no medido, y la vigilancia por plataforma dice ok por diseño (ficha, l.16 y 17). Sólo la guardia K de MODIS lo vio (#1196).
3. Mis hallazgos propios: VC-01 y VC-02 (los vigilantes diarios llegan con horas de atraso o no llegan; las sombras fallan 23 y 32 % de las corridas), VC-03 (pasada esperada sin marca) y VC-04 (token_edad con exp en milisegundos).
4. Ninguna de las 13 correcciones toca `pipeline/` ni `process_*.py`: A45 no aplica; las de workflows las mergea Claude con CI verde (A39), salvo las marcadas «decisión de Nicolás».

## Hallazgos propios (ID VC-01 en adelante, ordenados por gravedad)

### VC-01
- TÍTULO: Los vigilantes que dependen del cron de GitHub heredan su atraso y su pérdida
- ARCHIVO:LÍNEA: .github/workflows/nrt-healthcheck.yml:25 (cron `0 12 * * *`); .github/workflows/nrt-monitor.yml:14 (cron `30 */6 * * *`); salida: scripts\v502b_cron_healthcheck_real.txt
- QUÉ PASA: GitHub no entrega a la hora los crones que vigilan al NRT. En runs_200.json (ventana 2026-12-03T13:42Z a 2026-12-06T09:14Z, 67,5 h; denominador: las 200 corridas más nuevas de todos los workflows) el healthcheck nominal de las 12:00 UTC llegó a las 14:02, 20:01 y 19:38; el nrt-monitor, que debería correr 4 veces al día (11,3 en la ventana), entregó 5 corridas (44 %). Un vigilante que sólo corre una vez al día y se atrasa hasta 8 h suma ese atraso a toda detección.
- CÓMO SE VE EN EL DASHBOARD: invisible; el operador se entera de una caída horas después de lo que dice el diseño.
- CÓMO REPRODUCIRLO: `python "C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\vc\scripts\v502b_cron_healthcheck_real.py"` (lee insumos/runs_200.json).
- CONFIANZA: CONFIRMADO (números del script; el atraso de GitHub es de GitHub, ya documentado en docs/s133).
- GRAVEDAD: 2. Hay respaldos (guardia K, frescura de 48 h), pero cada vigilancia diaria detecta con 4 a 25 h más de latencia de la que dice su ficha.

### VC-02
- TÍTULO: Las dos sombras fallan 23 % y 32 % de sus corridas programadas; 12 de las 18 alertas «26 h» son fallas reales
- ARCHIVO:LÍNEA: .github/workflows/sombra-codigo-mirova.yml (cron l.25); .github/workflows/sombra-34.yml (cron l.32); salidas scripts\v_sombra_fallas.txt y scripts\v503b_salida.txt
- QUÉ PASA: de las corridas programadas completadas entre 2026-11-04 y 2026-12-06, sombra-codigo-mirova tuvo 7 de 31 en `failure` y sombra-34 10 de 31. La sombra «código MIROVA» es la que decide si la vía pasa a producción; cada noche roja es una noche que no se mide. Es por eso que el monitor alertó 12 veces con razón (ver veredicto 503).
- CÓMO SE VE EN EL DASHBOARD: los 32 preliminares quedan sin su pasada del día; los 11 Tier A no se afectan (el NRT es otro workflow).
- CÓMO REPRODUCIRLO: `gh api "repos/MendozaVolcanic/VRP-chile/actions/workflows/sombra-34.yml/runs?per_page=100&created=>=2026-11-01"` y luego `python scripts\v_sombra_fallas.py`.
- CONFIANZA: CONFIRMADO el hecho (conteo); SIN DATO la causa de cada falla (no abrí logs).
- GRAVEDAD: 2 (fuera de mi eje; lo dejo reproducible).

### VC-03
- TÍTULO: Una pasada esperada que CMR no ofrece queda «cerrada» y sin marca
- ARCHIVO:LÍNEA: data/cobertura/Lascar.json (origin/main 408b7569d, posterior a la base, `dias_cerrados` del 2026-12-04 y 2026-12-05 incluyen MODIS_AQUA y `no_medidas` es `[]`); scripts/cobertura_publicada.py cabecera l.25 y 26 (la búsqueda vacía «sin_granulos» no cuenta)
- QUÉ PASA: Aqua pasa de noche sobre Chile a las ~07:30 a 09:00 UTC todos los días y el sistema tiene esa pasada hasta el 3-dic en los 11 Tier A (11 por día). El 4 y 5-dic hay 0 pasadas nocturnas de Aqua y sí 8 y 11 diurnas. Como CMR respondió sin gránulos, el registro de cobertura lo da por medido y cerrado. Para el geólogo, una noche sin Aqua se ve igual que una noche tranquila.
- CÓMO SE VE EN EL DASHBOARD: SOSPECHA que se ve como ausencia de punto MODIS nocturno, no como «no medida»; no leí cómo lo pinta el tablero.
- CÓMO REPRODUCIRLO: `python scripts\v501_modis_noches.py` (tabla final «Aqua: pasadas nocturnas y diurnas por fecha UTC», datos de e956bd923) y `git show origin/main:data/cobertura/Lascar.json`.
- CONFIANZA: CONFIRMADO (estado de data/cobertura y conteo); SOSPECHA (presentación en el tablero).
- GRAVEDAD: 2. Una plataforma con pasada diaria predecible (Aqua) podría tener una regla «esperada y ausente», pero es una decisión de diseño (los huecos de Terra de un día son legítimos).

### VC-04
- TÍTULO: token_edad.py lanza OSError sin capturar si `exp` viene en milisegundos
- ARCHIVO:LÍNEA: scripts/token_edad.py:37-38 (`except (ValueError, KeyError, TypeError)` no cubre OSError de `fromtimestamp`)
- QUÉ PASA: con un JWT sintético de `exp` en ms el script termina con traceback. El paso del healthcheck queda en rojo y el paso siguiente (`steps.token.conclusion == 'success'`) no corre. No es silencioso (el job se pone rojo), pero deja sin issue de renovación.
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `python scripts\v506_token_edad.py` (línea «JWT con exp en milisegundos»). Sólo tokens sintéticos; nunca el real.
- CONFIANZA: CONFIRMADO con token sintético; que NASA emita `exp` en ms es hipotético.
- GRAVEDAD: 1.

## Veredicto por hallazgo del auditor

Cada fila lleva: veredicto, mi gravedad, evidencia de esta sesión, arreglo propuesto (sin implementar) y si es decisión de Nicolás.

### 501: MODIS sin pasadas nocturnas tres noches y la vigilancia por plataforma dice ok. CONFIRMADO EN PARTE. Gravedad mía: 2 (auditor 3)
- Confirmado: `python scripts\v501_modis_noches.py` sobre los 11 Tier A de la base (76.078 records, último 2026-12-06 06:30): Aqua nocturna (solar_zenith > 90) = 11 por día hasta el 3-dic y 0 el 4 y el 5-dic; diurnas 8 y 11. `evaluar()` devuelve `ok` a las 09:08 con Aqua en 30 records de la ventana y Terra con cese confirmado. Control positivo: quitando Aqua de las 72 h, `evaluar()` da `alarma`. El `ok` es el diseño: la ficha lo declara (vigilar_plataformas.py l.16-17: «una plataforma que siga entregando pero con menos pasadas no alarma»).
- No sostenido: «tres noches». Las del 4 y 5-dic están completas. La del 6-dic (pasada ~08:00 UTC) no estaba a las 12:43Z en origin/main (mismo último record 06:30), pero con latencia NRT de 3 a 7 h no es concluyente. Mi lectura: 2 noches confirmadas, la tercera abierta.
- Matiz: sí hay quien lo vea: la guardia K de MODIS abrió #1196 el 2026-12-06 03:37Z («vigilancia ciega»). Por eso bajo la gravedad.
- Causa: la búsqueda en CMR cerró el 4 y 5-dic sin pasada que medir (data/cobertura/Lascar.json). La causa de fondo (huecos de NASA, como dice la memoria del proyecto) es heredada y no la verifiqué.
- Arreglo propuesto: agregar a vigilar_plataformas una cuenta por plataforma y por régimen (noche/día) con ventana propia, de modo que «Aqua sin noche en 2 noches» tenga estado propio (`degradada`); o que el healthcheck repita la regla de la guardia K MODIS. Decisión de Nicolás: no para la regla; sí para cómo se rotula al operador.

### 502: Si Aqua muere la alarma sale ~71 h después; Aqua no figura en ceses_esperados. CONFIRMADO EN PARTE. Gravedad mía: 1 (auditor 2)
- Medido: `python scripts\v502_latencia_aqua.py`: simulé la muerte de Aqua tras cada una de 141 pasadas reales (2026-10-25 a 2026-11-25) y corrí `evaluar()` en el cron diario de las 12:00 UTC. Todas alarman; latencia desde el último record de Aqua: mínima 75,1 h, mediana 76,7 h, máxima 88,2 h. El límite de la regla es exacto (`t > desde`): a las 72,0 h alarma y a las 71 h no. Además el cron real llegó a las 14:02, 20:01 y 19:38 (VC-01), así que se suman 2 a 8 h, y un día saltado suma 24.
- Aqua fuera de ceses_esperados es correcto: la lista es de ceses anunciados (ceses_esperados.json, campo `_que_es`); un cese no anunciado debe alarmar, y alarma. No es una brecha. No verifiqué si NASA anunció algo sobre Aqua (SIN DATO; no llamé a NASA).
- Respaldo: la guardia K de MODIS dio aviso en menos de un día con Aqua sin noche (#1196).
- Arreglo: nombrar bien la cifra (72 h de ventana más hasta 24 h de cadencia), y si se quiere más rápido, correr la regla también desde nrt.yml (cada 2 h) con ventana propia por plataforma (el hueco máximo histórico medido en S159 fue 47,7 h para las cuatro que siguen vivas). Decisión de Nicolás: no (calibración A115).

### 503: El atraso del cron produce alarmas falsas «sin corrida verde en 26 h» (18 en un mes). CONFIRMADO EN PARTE. Gravedad mía: 1 (auditor 2)
- Número exacto: 18 issues con ese título entre 2026-11-04 y 2026-12-04 (insumos/issues_60.json, 60 issues de 2026-10-05 a 2026-12-06).
- Pero sólo 6 son atraso: `python scripts\v503b_clasificar.py` cruza cada alerta con las corridas programadas de la API (34 y 39 corridas desde 2026-11-01). 12 siguen a una corrida programada en rojo después de la última verde (alerta correcta, VC-02). 6 no tienen corrida previa en rojo y la corrida llegó después (#1027, #1028, #1110, #1164, #1165, #1192). Control: node con `decidirSombra` del repo reproduce 8 de 8 alertas de sombra-codigo-mirova sobre las corridas reales de cada instante.
- Raíz del atraso: las corridas programadas de las sombras se crean 4 a 10 h después de lo nominal (sombra-codigo-mirova, nominal 15:00 UTC: la mayoría 4 a 9 h tarde, con extremos de 2 h y de 11 a 15 h; sombra-34, nominal 13:07 UTC: la mayoría 5 a 10 h tarde; 33 y 39 corridas de la API, `desfase` calculado en esta sesión contra el cron del yml), y la regla tolera 26 h sobre una cadencia diaria.
- Arreglo: dos cambios chicos en `decidirSombra`: separar «ausencia» (sin corrida) de «falla» (corrida roja) y tolerar ~36 h para la ausencia. La gravedad es baja porque son sombras, no el NRT. Decisión de Nicolás: no (umbral operacional); la merge la hace Claude con CI.

### 504: Pages en 0,862 GB de 1 GB; ~520 MB de experimentos por exclusión por nombre; nadie vigila el despliegue. CONFIRMADO EN PARTE. Gravedad mía: 2 (auditor 3)
- Reproducido: `python scripts\v504_tamano_pages.py` sobre los blobs de e956bd923: data publicada 833,8 MB + frontend 6,0 + imágenes 10,2 = 0,850 GB (sin los `_recent` que agrega build_recent_json.py, ~27 MB según el propio workflow, coherente con 0,862); carpetas `data/_*` de experimentos publicadas: 520,7 MB (la mayor, `_s154_reproc_k_historico` 161,3 MB); excluidas por nombre en el paso `rm -rf` (pages-deploy.yml l.84 y 86): 448,8 MB. Control: la suma de lo excluido es no nula.
- «Nadie vigila»: no hay ningún `du`, comprobación de tamaño ni sondeo del sitio en workflows ni scripts (grep). tests/test_pages_sin_sombras_s173.py deriva su lista de los perfiles `sombra*.yaml` y `guardia*.yaml`, así que una carpeta `data/_sNNN_*` nueva se publica sola.
- No sostenido el margen: el artefacto real `github-pages` pesa 90,99 MB (API artefactos, 2026-12-06T12:59Z, comprimido), y la página de límites de GitHub (docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits, WebFetch, TEXTO resumido por el fetcher) dice 1 GB para el sitio publicado sin decir si es comprimido. Los despliegues recientes: 47 de 49 verdes en runs_200. El crecimiento de lo que el tablero lee fue ~13 MB por mes (mirova_equivalent +2,4, experimental_v2 +8,6, mirova +2,2, del 2026-11-06 a la base), unos 10 meses de margen si el límite fuera sin comprimir; un solo `data/_s*` nuevo de 30 a 160 MB lo rompe (así casi pasó con historia_34, 340 a 475 MB, S185).
- Consecuencia si falla: el sitio queda en la versión anterior (el deploy no se cae, se congela) y el tablero de los 11 sigue leyendo el JSON de Pages, viejo, sin aviso.
- Arreglo: pasar el paso a lista blanca (`cp` explícito de mirova_equivalent, mirova, experimental_v2, alerts, mirova_reference) y agregar una comprobación de tamaño con falla en rojo sobre `_site`. Decisión de Nicolás: no; si el deploy cambia lo que se publica, merge con CI.

### 505: Par usuario y clave vencido en nrt.yml y 26 workflows; sin token, 8 logins por job (88 por corrida). CONFIRMADO EN PARTE. Gravedad mía: 1 (auditor 2)
- Confirmado: 27 workflows activos pasan EARTHDATA_USERNAME (`python scripts\v505_par_vencido.py`): nrt.yml más 26; 72 archivos más en _archive que mencionan el par y no corren. fetch.py:360-370 usa 8 esperas `[0,10,30,60,120,240,360,480]` con `earthaccess.login` en cada una cuando no hay token; 11 volcanes x 8 = 88.
- Refutado para lo programado: nrt.yml:201-204 aborta con `exit 1` antes de llamar a Python si EARTHDATA_TOKEN está vacío (guard S160, hallazgo 247), y esto cubre el único workflow con `schedule` o `workflow_run` que pasa el par. De los 27, 6 tienen el guard y los 21 sin guard son todos `workflow_dispatch` (backfill, probes y reproc de sesiones cerradas): el daño sólo ocurre si alguien los despacha a mano con el secreto vacío.
- No probé el caso «token presente pero vencido» (hace 8 intentos de `login` contra NASA); no lo afirmo.
- Arreglo: quitar EARTHDATA_USERNAME y EARTHDATA_PASSWORD de los 27 workflows y borrar esos secretos; o por lo menos copiar el guard a los 21. Decisión de Nicolás: borrar los secretos del repositorio sí (credencial, REGISTRO_CREDENCIALES.md); editar los yml no.

### 506: El aviso del token calla si el secreto falta o el token deja de ser JWT. CONFIRMADO. Gravedad mía: 2 (auditor 2)
- `python scripts\v506_token_edad.py` con tokens sintéticos: JWT a +5 días da `renovar` (control positivo), +30 `ok`, vencido `vencido`; secreto vacío, opaco, sin `exp` y con `exp` en texto dan `desconocido`. El healthcheck, en `desconocido`, imprime «sin issue» y sale 0 (nrt-healthcheck.yml:389-391), por decisión escrita en el comentario de l.344-345 («seria ruido»).
- Respaldo: secreto ausente hace que nrt.yml salga en rojo (guard l.201-204) y nrt-monitor abre issue con 3 fallas; token vencido da 401 y rojo. Lo que se pierde es el aviso previo de 10 días.
- Arreglo: un issue propio (una vez) para `desconocido` sostenido, p. ej. tras 2 días seguidos. Decisión de Nicolás: no.
- Ver VC-04 por un hueco vecino del mismo script.

### 507: Las corridas instalan la última versión de sus librerías sin pin. CONFIRMADO. Gravedad mía: 2 (auditor 2)
- nrt.yml:149-152 y sombra-34.yml:102-106 hacen `pip install pyhdf` y `pip install earthaccess numpy h5py scipy pyyaml pyproj`, sin versión. Lo mismo en sombra-codigo-mirova.yml:87-91 y las dos guardias (guardia-k-modis.yml:87-92, guardia-k-viirs.yml:88-92). requirements.txt sólo tiene cotas inferiores (`>=`) y lo usan sólo tests.yml, no producción. Python se fija a 3.11 menor flotante.
- Lo que cambia: una actualización de numpy o scipy podría variar un VRP o un umbral sin que ningún archivo del repo lo diga. Ningún record guarda versiones: sólo `pyproj` se imprime en el log (nrt.yml:158) y el `regimen.codigo_sha` de cada record es del código propio.
- Si el cambio rompe la instalación, es ruidoso (rojo); si cambia números, es silencioso, y esa es la gravedad.
- SIN DATO: no abrí logs para ver qué versiones resolvió pip hoy ni si alguna ha cambiado desde el último deploy.
- Arreglo: archivo de restricciones (`pip-compile`) usado con `-c` en los 5 workflows, más `numpy.__version__`, `scipy.__version__` y `earthaccess.__version__` dentro de `regimen` del record. Decisión de Nicolás: no (workflows), pero el campo nuevo en `regimen` toca `store.py`, y eso sí es A45.

### 508: Nadie vigila el disparador externo del NRT. CONFIRMADO. Gravedad mía: 2 (auditor 2)
- `python scripts\v508_cadencia_nrt.py` (runs_200.json, 67,5 h, NRT): `schedule` 7 corridas = 2,5 por día = 21 % de lo esperado (12 por día); `workflow_dispatch` 36 = 12,8 por día. Con sólo `schedule` el hueco máximo entre corridas fue 18,3 h.
- Quién vigila qué: `medir_cadencia_cron.py:58-85` cuenta sólo eventos `schedule` («un dispatch manual no dice nada») y sólo alerta con cero corridas del NRT en 24 h. `nrt_monitor_decision.js:24-47` mira todos los eventos pero sólo alerta con 3 fallas, y con la más nueva de más de 12 h responde `sin_dato`. nrt-healthcheck mira frescura de 48 h. `scripts/medir_atraso_despacho_nrt.py` no está en ningún workflow (grep).
- Medición propia de lo que haría hoy el monitor: `node scripts\v508b_monitor_sin_disparador.js`: con las corridas de la ventana, sin disparador externo, `decidir` nunca da `alerta` (39 horas `recuperado`, 29 `sin_dato`); el control con las mismas corridas en rojo sí da `alerta` (39 horas).
- La frase «sin él el cron de GitHub dio ~2,5 corridas al día» es contrafactual en origen, pero la serie `schedule` observada en la ventana lo mide directo.
- Arreglo: una regla de presencia del disparador (p. ej. ≥ 6 `workflow_dispatch` del NRT en las últimas 6 h, alerta si no) dentro del healthcheck o del monitor. Decisión de Nicolás: no; el token del cron externo está en REGISTRO_CREDENCIALES.md fila 31 (sin vencimiento declarado por él), eso sí es suyo.

### 509: Repositorio de 13,8 GB (recomendado < 5 GB) que crece ~22 MB al día. CONFIRMADO EN PARTE. Gravedad mía: 2 (auditor 2)
- API `repos/MendozaVolcanic/VRP-chile` `size`: 13.812.168 KB (insumos, 09:31Z) y 13.814.831 KB (13:26Z, hoy): 14,14 GB decimales o 13,17 GiB (el auditor dividió KB por 1e6). Crecimiento: +2,7 MB en ~4 h (≈ 16 MB/día), +~110 MB desde los 13,7 GB de la memoria S207 del 2026-11-30 (≈ 18 MB/día) y 264 MB por semana (≈ 38 MB/día) según esa misma memoria: el rango real es 16 a 38 MB/día.
- Umbral: la página vigente (docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits, WebFetch, resumen del fetcher) da 10 GB para el `.git`, no 5, sin tope duro; el límite que sí se aplica es 2 GB por push y 100 MB por objeto. El repo está sobre la recomendación vigente.
- Arreglo: decisión de historial (`git filter-repo` o archivar `data/historia_34`, `data/_s*` y miniaturas a otro repositorio). Decisión de Nicolás: sí (reescribir historia es destructivo y cambia todos los SHA; A38).

### 510: sync-mirova-csv sin timeout, con curl sin --max-time, comparte push-main con el NRT. CONFIRMADO. Gravedad mía: 2 (auditor 2)
- sync-mirova-csv.yml: 0 `timeout-minutes` (los otros 4 workflows del grupo push-main tienen 2 a 3), grupo `push-main` con `cancel-in-progress: false` (l.55-56); sync_mirova_csv.sh:23 y :54 llaman `curl -fsSL` sin límite. El tope implícito es el del job (360 min por defecto de GitHub, dato que no verifiqué en la doc). Si colgara, el NRT esperaría en cola (el grupo guarda una pendiente) hasta 6 h.
- No hay evidencia de que haya pasado: SIN DATO (no miré la duración histórica de ese workflow).
- Arreglo: `timeout-minutes: 10` en el job y `--max-time 60 --retry 2` en los dos `curl`. Decisión de Nicolás: no.

### 511: 64 usos de acciones de Node 20 forzadas a Node 24. CONFIRMADO EN PARTE. Gravedad mía: 1 (auditor 1)
- `python scripts\v511_acciones_node.py` sobre la base: 266 usos activos de acciones. Con `using: node20` leído en action.yml de cada versión (raw.githubusercontent.com): checkout@v4 (36), setup-python@v5 (34), upload-artifact@v4 (64), download-artifact@v4 (13), github-script@v7 (4), deploy-pages@v4 (1) = 152 usos de Node 20 en workflows activos, más 213 en `_archive` que no corren. `checkout@v5` (59) y `setup-python@v6` (54) ya son node24. El «64» del auditor coincide exactamente con el conteo de `upload-artifact@v4`; su lista incluía otras versiones que suman más.
- Fechas del cambio (changelog de GitHub, WebFetch, resumen del fetcher): Node 24 por defecto desde el 2026-06-16 y Node 20 retirado el 2026-09-23. Con hoy en 2026-12-06 ya pasaron las dos, y las corridas siguen verdes (47 de 49 despliegues), así que la fuerza ha funcionado. SIN DATO si una versión posterior movió esas fechas.
- Arreglo: subir a checkout@v5, setup-python@v6, upload-artifact@v5 o posterior, download-artifact, github-script@v8 (leer su action.yml antes). Decisión de Nicolás: no.

### 512: datetime.utcnow() marcado para retiro en dos archivos de código vivo. CONFIRMADO EN PARTE. Gravedad mía: 1 (auditor 1)
- `grep -rn "utcnow()"` sobre la base: 7 usos en pipeline/fetch.py (l.730, 779, 1077, 1148, 1240, 1339, 1425) y 2 en scripts/run_pipeline.py (l.571, 740) = 9, no una línea. Producción corre en Python 3.11 (nrt.yml:143, tests.yml:36), donde `utcnow()` no emite aviso; la deprecación es de 3.12 (mi entorno local es 3.12.10). El uso de :779 es `datetime.utcnow().date()` contra una fecha ingenua: es correcto hoy. No leí si está programado un retiro (SIN LOCALIZAR en la documentación de Python en esta sesión).
- Arreglo: `datetime.now(timezone.utc)` con cuidado de las comparaciones ingenuas/aware (l.1425 usa `.replace(tzinfo=None)`). Toca `pipeline/fetch.py`, no `process_*.py`; aun así conviene hacerlo con el test de fetch. Decisión de Nicolás: no.

### 513: El tablero lee la sombra y la historia de los 34 desde raw.githubusercontent.com. CONFIRMADO. Gravedad mía: 1 (auditor 1)
- index.html:2177 (`SOMBRA_34_BASE`, usada en :1157) y historia_34.js:23 (`HISTORIA_34_BASE`). Es deliberado y está escrito (index.html:2174-2176 y historia_34.js:12: sacar las sombras de Pages por el techo de 1 GB). La falla se contiene: `leerJSON` (index.html:1114-1119) devuelve `falla` con texto, el volcán queda «no se pudo leer» y no «sin anomalía», y historia_34 reintenta al minuto. Sólo afecta a los preliminares (rotulados «Preliminar · paridad no medida»); los 11 Tier A salen de Pages.
- Dependencia latente: si el repo pasara a privado o a otra rama por defecto, los 32 preliminares quedarían sin datos. Hoy es público (API `private: false`).
- Arreglo: ninguno urgente; anotar en la ficha SDA que el tablero depende de la visibilidad pública del repo. Decisión de Nicolás: sí si algún día se piensa en privar el repo.

## SEGUIMIENTOS (visto fuera de mi eje, sin perseguir)

- scripts/vigilar_plataformas.py:128 usa `t > desde` (estricto): un record exactamente a `ahora - 72 h` no cuenta. Es correcto y coherente con la medición de S159; sólo lo anoto porque fija el límite de 502. Confianza alta.
- Las alertas «Guardia K de MODIS: protegida sin publicar» (#1146, #1158, #1166, #1173) y «vigilancia ciega» (#1196) son del mismo tipo que 501; no las revisé (otro frente).
- En el healthcheck (nrt-healthcheck.yml:37-41) se usa checkout@v5 y setup-python@v6, o sea no todo el repo está en Node 20; la mezcla de versiones hace que cualquier arreglo de 511 deba ser por archivo.
- El «Resumen del job» del healthcheck imprime el estado del token con sus días; nunca vi su salida real. SIN DATO.

## VERIFICADO LIMPIO (lo que miré y está sano, con la vara usada)

- `vigilar_plataformas.evaluar()` en su límite de 72 h (`T+71h` sin alarma de Aqua, `T+72h` con alarma), contra el código de la base y datos sintéticos (v502_salida.txt, control sintético; mi primer control dio alarma en otras plataformas porque mi conjunto era mínimo, y lo leí sólo por Aqua).
- El guard S160 de token vacío en nrt.yml:201-204: probado por lectura, no por ejecución. Sin pytest; el test asociado (tests/test_guard_token_vacio_cron_s160.py) no lo corrí.
- `decidirSombra`: reproduce 8 de 8 alertas de sombra-codigo-mirova con las corridas reales, o sea la regla hace lo que dice el código; la vara es el propio JS de la base ejecutado con node.
- Las 18 alertas «26 h» y su rotulación en issues_60.json: contadas contra la API, no contra memoria.

## SIN DATO

- Causa de la ausencia de pasadas nocturnas de Aqua el 4, 5 y 6-dic (NASA, CMR, LANCE o plataforma): no llamé a NASA ni a CMR.
- Si el 6-dic nocturno de Aqua llegó después de las 12:43Z.
- Logs de Actions (versiones de pip, avisos de Node 20, duración de sync-mirova-csv, causa de las fallas de las sombras).
- Si el tablero marca de algún modo la pasada nocturna ausente de Aqua.
- Si el límite de 1 GB de Pages es sobre bytes comprimidos o no (la documentación vigente no lo dice).
- Si una fecha posterior movió el retiro de Node 20 anunciado para 2026-09-23.

## FUERA DE ALCANCE

- Arreglos de cualquier tipo, commits, pushes, merges, workflows y credenciales: no toqué nada fuera de esta carpeta ni de mi temporal.
- Otros frentes del plan S213 (detección, tablero, paridad).
- Instrumentos de otros auditores: no los miré ni los corregí.

## Reproducción en una línea cada una (todos desde esta carpeta, `scripts\`)

- 501/VC-03: `python v501_modis_noches.py` y `python v501b_origin_main.py` (esta lee `D:\vrp-trabajo\temporales\s213-audit\vc\om_data\`; para regenerar los datos: `git show origin/main:data/mirova_equivalent/<V>.json`; para la base, `git show e956bd923:...`).
- 502: `python v502_latencia_aqua.py` (tarda ~3 min; 141 simulaciones).
- 503/VC-02: `python v503_alarmas_26h.py`, `python v503b_clasificar.py`, `python v_sombra_fallas.py` (leen `D:\vrp-trabajo\temporales\s213-audit\vc\runs_*.json`, generados con `gh api "repos/MendozaVolcanic/VRP-chile/actions/workflows/<wf>/runs?per_page=100&created=>=2026-11-01"`).
- 504: `python v504_tamano_pages.py`.
- 505: `python v505_par_vencido.py`.
- 506/VC-04: `python v506_token_edad.py`.
- 508/VC-01: `python v508_cadencia_nrt.py`, `node v508b_monitor_sin_disparador.js`, `python v502b_cron_healthcheck_real.py`.
- 511: `python v511_acciones_node.py`.
- hallazgos.csv: `python escribir_csv.py` (módulo csv). Las filas `V5xx` son el veredicto sobre el hallazgo 5xx del auditor; las `VC-nn` son hallazgos propios.
