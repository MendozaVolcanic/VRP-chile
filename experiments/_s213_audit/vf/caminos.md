# caminos.md: por donde cada afirmacion del frente F podria estar mal

Escrito ANTES de abrir cualquier archivo citado por los hallazgos (solo conocia titulo, archivo:linea y gravedad).
Verificador VF, frente F, auditoria S213. Base: main e956bd92364a2f460b7097304c1cad1003b9fc8d, loop fcca5106e906655bef75194ce1f3429c4a8586dd.

## F-801: la vigilancia de frescura de los 42 mide escrituras, no pasadas, y no separa sensores (vigilar_sombra_34.py:55-98)

1. La "escritura" puede estar atada a la pasada: si el pipeline solo reescribe el JSON cuando hay una pasada nueva, medir la escritura equivale a medir la pasada. Hay que ver de donde sale el timestamp que compara (mtime del git commit, campo `generated_at`, o el `time` del ultimo record).
2. El script puede leer el campo del ultimo record (hora de pasada) y el auditor haber leido la linea equivocada (otro bloque, otra funcion).
3. "No separa sensores" puede ser falso si itera por sensor/archivo (data/sombra_34/<sensor>/...) y el umbral es por sensor; o puede ser verdadero pero irrelevante si un umbral por sensor se aplica en otro lado (workflow, no script).
4. Las lineas 55-98 de la copia en D:/.../main pueden no ser las del commit e956bd923 (copia de instantanea atrasada o adelantada); comprobar contra `git show e956bd923:scripts/vigilar_sombra_34.py`.
5. El script puede no ser el que corre en produccion (otro workflow usa otro script, o el workflow llama con argumentos que cambian el comportamiento, p. ej. `--por-sensor`).
6. Gravedad 2: puede ser menor (1) si hay otro monitor (healthcheck, NRT Monitor) que ya cubre pasadas; o mayor si es lo unico que vigila los 42.
7. Un control positivo: un archivo congelado con pasadas viejas pero reescrito hoy, el script lo dice "fresco"?

## F-803: etapa 1 sin mover antes el disparador de la sombra a cron-job.org; arranque mediano 20,4 UTC (sombra-34.yml:32)

1. La linea 32 puede ser un `cron:` de GitHub que ya no es el disparador real (el disparador de verdad puede ser `repository_dispatch`/`workflow_dispatch` desde cron-job.org y el cron de GH un respaldo). Verificar el yml completo y las ejecuciones reales en runs_200.json.
2. "Arranque mediano 20,4 UTC": la ventana (cuantos runs, que fechas, que evento: schedule vs dispatch) puede no contener el fenomeno; la mediana de `run_started_at` vs `created_at` cambia mucho (created_at del schedule vs inicio real). Recalcular con otra definicion y otra ventana.
3. El atraso de los cron de GitHub es conocido (retraso variable); la mediana en 200 runs puede estar dominada por otros workflows (el archivo mezcla todos).
4. "Sin mover antes el disparador a cron-job.org": puede ser un hecho de proceso (plan de etapa 1), no de codigo; depende de donde esta registrado (docs/ o PR #1195); no verificable desde el codigo. Puede estar ya hecho fuera del repo (cron-job.org no se ve desde el repo): SIN DATO parcial.
5. Si la sombra corre una vez al dia y el arranque a las 20,4 UTC es de diseno, no es defecto; el defecto seria solo la hora en que el dato llega comparada con la pasada VIIRS/MODIS de la tarde. Comprobar si la hora importa para latencia.
6. Que el cron este escrito a una hora X y el runtime medio sea 20,4 no demuestra que el cron este mal: puede ser un cron de 17 UTC con 3 h de retraso, o un cron de 20:00 con 0,4 h.

## F-804: historia de San Pedro con la grilla anterior a S190, unida en el tablero a la sombra con el centro nuevo (R5FB-102) (data/historia_34/SanPedro.json@e956bd923; grillas_mirova.yaml@19ff4c3c9)

1. El commit 19ff4c3c9 puede no existir / no ser el de S190, o el centro de la grilla de San Pedro puede no haber cambiado entre antes y despues (cambio de otro volcan).
2. La historia puede haberse regenerado despues de S190 con la grilla nueva (fecha de generacion del JSON, campo de version/perfil en el JSON).
3. "Se unen en el tablero": puede que el frontend lea solo uno de los dos conjuntos en la misma vista, o dedupe por fecha; hay que seguir el codigo de merge en index.html.
4. El efecto en el VRP (la suma de alertados) puede ser nulo si la caja ROI es amplia y contiene a ambos centros; la diferencia de grilla puede mover el pixel mas que lo que importa a la detección, pero no el valor.
5. Nombre de archivo: `SanPedro.json` puede ser otro volcan (San Pedro-Pellado) o un volcan fuera de los 11/42; la nomenclatura A14.
6. La historia fue generada con "la via" y la grilla vigente en ese momento: puede estar documentada como diferencia aceptada (D-algo) y R5FB-102 puede ser un hallazgo ya cerrado o conocido; mirar docs.
7. Un cambio de centro puede ser de 0 km (solo reformateo): medir la diferencia real en km.

## F-805: los preliminares no muestran las pasadas no medidas (R4FEF-V201, R5FB-110) (index.html:3128,3639)

1. Las lineas pueden haber cambiado entre la instantanea y e956bd923 (R4FEF-V201 puede ser posterior a la base, PR #1194 "aviso de pasada no medida" mergeado antes: la base v1.160 lo trae para los 11 pero tal vez no para los preliminares).
2. "Preliminares" puede mostrar las pasadas no medidas por otro camino (otra funcion, otro flag `no_medida`, otro render), y las lineas 3128 y 3639 ser solo dos de varias.
3. El predicado correcto debe ejecutarse con node (regla A97) y no leerse; el auditor puede haber leido en vez de ejecutar. Hay que ejecutar para ver que se muestra.
4. Los JSON de los preliminares quizas no traen el campo "no medida" (el pipeline no lo emite para la sombra), asi que el defecto estaria en el pipeline y no en el tablero; o al reves.
5. Si no hay ninguna pasada no medida en los datos de hoy, el defecto es latente: no se ve hoy, pero se puede ver con un caso sintetico (control positivo).
6. Gravedad 2: la omision afecta como se ve ausencia (un "0" que parece "sin anomalia" cuando es "no medi"): puede ser mayor si es sistematico para los 42 (3 o 4).

## F-806: un dia perdido de la sombra que sale de la ventana de 8 dias no vuelve: el barrido de huecos cubre solo los 11 (R9FW-109) (barrido-huecos.yml:43-45)

1. El workflow barrido-huecos puede tener un segundo paso o un parametro que incluye la sombra (otro script, otro matrix) fuera de las lineas 43-45.
2. "Ventana de 8 dias" puede estar en otro workflow (sombra-34.yml) y ser en realidad otra (p. ej. 10 o 14 dias) o el comportamiento de `--start` puede ser autorecuperante (la sombra reprocesa dias faltantes de la ventana cada corrida: pero si se sale de la ventana, no).
3. "No vuelve": otro mecanismo (workflow de reproceso manual, backfill, S120 olas) puede recuperarlos; la afirmacion es sobre ausencia de recuperacion AUTOMATICA y debe separarse de "irrecuperable".
4. Para que un dia "se pierda" tiene que haber una causa: un run rojo o caido; la frecuencia real de dias perdidos en la sombra en datos de hoy (huecos en data/sombra_34) es la medida que da gravedad. Si hay cero huecos en el historial, el riesgo es teorico.
5. La vigilancia de F-801 podria avisar antes de que un dia salga de la ventana; interacción entre hallazgos.
6. R9FW-109: tal vez ya hay un issue/PR de arreglo abierto o resuelto despues de la base.

## F-807: el tablero baja y parsea completos los JSON de la sombra al abrir y cada 5 min; crecen sin tope (index.html:1148-1157, 6018, 6122-6147)

1. "Cada 5 min" puede ser falso: un `setInterval` puede llamar solo a la capa de los 11 y no a la sombra; o usar `If-None-Match`/cache que evita bajar de nuevo (304), o el navegador cachea (GitHub Pages con max-age 600).
2. "Completos": puede haber ya una poda (ventana de N dias) en el JSON que se publica, de modo que "crecen sin tope" es falso: hay que medir el tamano real de los JSON de la sombra en data/sombra_34 y su ritmo de crecimiento por commit.
3. "Parsea completos" frente a "bajar bajo demanda" (S205: historia visible a pedido, #1156): la historia de los 32 puede ser lazy; los JSON de la sombra "al abrir" pueden ser solo los recientes.
4. Los numeros de linea pueden no corresponder (instantanea vs base).
5. Tamaño actual: si son pocos MB, la gravedad es baja aunque crezcan; hay que proyectar con la tasa de crecimiento (medida en dos puntos git, no extrapolada de uno).
6. Gravedad: la degradacion afecta al operador solo en celular/red lenta; no torcer una decision de alerta; posible gravedad 1 salvo que se acerque a un limite (GitHub Pages 1 GB, archivo 100 MB en repo).

## Caminos transversales

- La instantanea D:/vrp-trabajo/temporales/s213-audit/main/ puede no ser identica a e956bd923: comparar con `git show`.
- Las otras sesiones escriben en el checkout compartido: leer solo con `git show <commit>:<ruta>`, no del arbol de trabajo.
- Un numero sin ventana ni denominador no es verificable; cada numero que reporte declara ventana, denominador y commit.

---
sha256 de este archivo (calculada sobre el contenido anterior a esta linea): f92476de73cdc01740d7e9bb136a455d1a8044cea555d7eb6e645a5303df59e3
hora del servidor al cerrar: 2026-12-06 12:47:39 UTC (local 09:47:40 HSP)
No se vuelve a editar.
