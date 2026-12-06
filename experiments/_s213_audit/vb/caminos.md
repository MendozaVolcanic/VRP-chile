# caminos.md: por donde cada afirmacion del frente B podria estar mal

Escrito ANTES de abrir ningun archivo citado, solo con los titulos, gravedades y archivo:linea recibidos.
Verificador: frente B (auditor no visto). Servidor: Sun, 06 Dec 2026 11:55:01 GMT (header Date de gh api).

## 401 (g3) CLAUDE.md dice MIR solo nocturno; produccion procesa MODIS de dia desde 2026-11-21
- C1 "MIR solo nocturno" puede referirse a la fisica del VRP-MIR (Wooster, calculo del VRP con banda MIR), no al conjunto de pasadas procesadas; procesar de dia con el .m de MIROVA (umbrales diurnos) no contradice que el VRP-MIR se defina de noche, o si lo contradice depende de la frase exacta.
- C2 El flag yaml (linea 539) puede estar en un perfil que NO es el que corre en produccion (guardia K vs via; mirova_equivalent vs experimental); el valor efectivo se lee de otro lado (profile.py, defaults en codigo, workflow que pasa --profile).
- C3 El caller transforma el flag (ENABLE_DAYTIME_MODIS en codigo vs enable_* en yaml): el yaml puede decir true y el codigo ignorarlo, o al reves.
- C4 "desde 2026-11-21" puede ser fecha de merge y no de primera corrida real; la ventana de datos (data/mirova_equivalent/*.json) puede o no contener pasadas diurnas publicadas con fecha anterior/posterior.
- C5 Las lineas citadas estan en e956bd923 / loop fcca5106e; la copia local de CLAUDE.md puede haber cambiado (la leida por el auditor podria ser la de otra rama). La CLAUDE.md del proyecto cita una frase en la seccion Reglas cientificas, que puede estar en loop/activo distinta de main.
- C6 Que "procesa" no sea "publica": el predicado del tablero (frontend) podria filtrar las pasadas diurnas, asi que el operador no las ve.
- C7 La gravedad 3 puede ser alta o baja: la contradiccion es de documento, no de comportamiento; depende de si alguna decision se tuerce (un lector que cree que de dia no hay deteccion).

## 402 (g2) Ficha v1.71 dice que el dia MODIS no reprocesa la historia; el barrido del 2026-11-30 publico 350 pasadas diurnas (31-oct a 21-nov, 11 alertas)
- C1 La fraseologia de la ficha puede ser "no reprocesa" en un sentido distinto (p. ej. la historia de los 11 Tier A en data/mirova_equivalent vs data/sombra_34 vs historia_34).
- C2 El conteo 350/11 depende del instrumento: que cuenta como "pasada diurna" (solar zenith, flag DayNight, hora local, ventana crepuscular), que cuenta como "alerta" (vrp>0, alert flag, protegida), y desde que archivo (commit de base vs main vivo).
- C3 La ventana "31-oct a 21-nov" puede incluir pasadas ya publicadas antes del barrido (no publicadas por el barrido), es decir, el barrido de 11-30 pudo solo reemitir.
- C4 "El barrido del 2026-11-30" es un commit/run: puede ser otro run (workflow reproc) o otro PR; la atribucion al barrido es una inferencia.
- C5 La ficha "v1.71" puede ser una version antigua citada; la actual (v1.160) puede decir otra cosa (ya corregida) o la linea 139 puede ser historica con marca.
- C6 Doble conteo: dos sensores/satelites (Terra/Aqua) o dos volcanes con el mismo gránulo; o la misma pasada en dos archivos (sombra y NRT).
- C7 Las 11 alertas pueden ser FP/artefactos de la ruta del 0 MW; la gravedad depende de si estan en el tablero.

## 403 (g2) D23 dice que el Test 1 no detecta en produccion; con la via es alerta directa
- C1 "Test 1" tiene dos sentidos: el Test 1 integrado propio (apagado desde #850, D30) y el Test 1 (BT / hot pixel) del paper MIROVA; la via puede implementar un test equivalente y D23 hablar del primero.
- C2 La linea citada en mirova_v750_codigo.py:519 puede ser una alerta por otro test (Test 2/3) y no por "Test 1"; la afirmacion de "alerta directa" depende de que rama del codigo.
- C3 D23 puede estar rotulada como obsoleta/rebajada (regla A113: marca al inicio y texto viejo conservado); en ese caso no es defecto sino historia.
- C4 Flags: enable_test1_path false (guardia K) vs via; el flag leido es el de otro perfil.
- C5 El "no detecta en produccion" puede ser verdadero para K (guardia) y la via sea el detector de produccion: el doc describe la guardia (CLAUDE.md lo declara).
- C6 Copia atrasada: linea 519 de la base e956bd923 puede no ser la misma que en main vivo.

## 404 (g2) D27 dice que el dia no existe y cita ENABLE_DAYTIME_MODIS = False; efectivo True
- C1 Constante a nivel de modulo (False) pero sobreescrita por el perfil (enable_modis_daytime) o por un setter: el "efectivo" depende de pipeline.profile y no de la constante.
- C2 El doc puede ser una D historica con marca (A113) en lineas 3102 y 3176 (dos lugares: uno el estado y otro el encabezado/ historico).
- C3 Que sea True para el perfil via y False para la guardia K o el experimental: el efectivo cambia por perfil y por sensor.
- C4 "El dia no existe" puede referirse al VIIRS o al MODIS 21/22 diurno no VRP; ambiguo.
- C5 Duplicado con 401 y 402: misma causa raiz (cambio del 2026-11-21 sin propagar a docs). Fundir en el informe.

## 409 (g1) Ficha SDA sin enlace publico, canal ni acto, y sin campo explicito de datos personales
- C1 Los campos pueden existir bajo otro nombre (URL, canal de reclamo, "acto administrativo", "datos personales" en una seccion de privacidad o en otra ficha/doc) y el auditor busco por la palabra equivocada.
- C2 La GUIA_MAESTRA_TRANSPARENCIA_ALGORITMICA exige o no esos campos: la vara podria ser otra (guia del repo vs Resolucion CPLT 372 original); si la guia no los exige, el defecto es de la vara del auditor.
- C3 El enlace publico puede vivir en el README, el frontend (pie de pagina) o GitHub Pages, y la ficha lo omite por diseno (pendiente de Nicolas/SERNAGEOMIN).
- C4 Las lineas 12, 16, 21 de la copia en e956bd923 vs rama loop; ficha cambia en cada merge (version al mergear).
- C5 "Sin datos personales" puede declararse implicitamente (el sistema solo procesa datos satelitales); la ausencia de un campo no es ausencia de la declaracion.

## 411 (g1) Modulos de decision sin cabecera FICHA; la de la via omite VIIRS 375 y fecha mal el encendido
- C1 La convencion exige cabecera FICHA solo en codigo "de deteccion o clasificacion", y geo_utils, banderas_viirs_l1b, scan_geometry, profile pueden no ser modulos de decision (geometria, QA, config). La vara podria ser mas ancha que la regla.
- C2 La cabecera puede tener otro rotulo (p. ej. "SDA", "FICHA SDA", "POR QUE") y el grep del auditor lo perdio; o estar mas abajo que las primeras N lineas.
- C3 mirova_v750_codigo.py:3-8: que "omite VIIRS 375" puede ser verdadero solo del encabezado y el modulo lo menciona en otro lado; y la "fecha del encendido" puede depender de que sensor (modis, v375, v750) y de fecha de merge vs primera corrida.
- C4 Una cabecera "mal fechada" puede coincidir con la fecha del PR y no la del primer run en produccion.
- C5 Estos modulos pueden estar cubiertos por tests de guardia que exigen cabecera (tests/test_guard_...ficha): si pasan, el auditor aplico otra vara.

## 415 (g1) Cinco pasadas MODIS crepusculares de junio y julio procesadas con umbrales diurnos antes del encendido (0 MW)
- C1 "Crepuscular" depende de la definicion (SZA entre 90 y 108, flag Day/Night del HDF, hora local): el instrumento del auditor puede clasificar con otro criterio que el pipeline.
- C2 La unidad de data/mirova_equivalent/Chaiten.json puede ser record por pasada con campos como daytime/solar_zenith; el 0 MW no distingue "se evaluo con umbrales diurnos y no dio" de "no se evaluo" (pregunta 2 del instrumento).
- C3 Que umbrales "diurnos del .m" se aplicaron antes del encendido: el codigo de la via aplicaria umbrales por SZA aunque ENABLE_DAYTIME_MODIS este false; esto depende del orden de los gates.
- C4 Cinco pasadas, un solo volcan (Chaiten): puede ser un patron general (11 volcanes) o una rareza del conteo; con 0 MW no hay efecto en la alerta (gravedad 1 plausible), pero con otro SZA habria alerta falsa.
- C5 El JSON en e956bd923 puede diferir del vivo (reprocesos posteriores); la ventana junio-julio puede estar reescrita por el barrido de noviembre.

## Caminos transversales (todos)
- T1 Un solo hecho (cambio del 2026-11-21 que encendio el dia MODIS) explica 401, 402, 404 y quiza 415: verificar si son una causa o varias y fundir.
- T2 La vara para "efectivo" debe ser la ejecucion real del perfil (pipeline.profile cargado con el yaml), no la lectura de una constante.
- T3 La base de datos publicada puede diferir del codigo de la base: usar el commit e956bd923 y fcca5106e (instantaneas en D:\vrp-trabajo\temporales\s213-audit\main y \loop), no el checkout vivo de loop/activo, que otra sesion puede haber movido.
- T4 Control positivo: un conteo que el instrumento deba ver cambiar (p. ej. contar pasadas nocturnas en el mismo JSON) y un placebo (otra ventana sin cambio de encendido).

---
Cierre: sha256 del contenido anterior a esta linea: 430abda059b413b93f92d0d2a2b370c9712d874819be512dff8bdb095fb6b81f (calculado antes de anexar). Hora del servidor (GitHub Date 11:55:01 GMT; reloj local 2026-12-06 11:58:25 UTC). No se edita mas.
