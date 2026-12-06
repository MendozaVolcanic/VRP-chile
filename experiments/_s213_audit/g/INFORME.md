# Auditoría S213, frente G: por magnitudes y unidades

## 1. Encabezado

- Hora del servidor de GitHub al cerrar el informe: Sun, 06 Dec 2026 12:18:05 GMT (`gh api -i repos/MendozaVolcanic/VRP-chile`). Hora de los insumos: 09:31:40 GMT.
- Commit medido: main e956bd92364a2f460b7097304c1cad1003b9fc8d (ficha v1.160), leído desde la instantánea D:\vrp-trabajo\temporales\s213-audit\main\ y, para los datos, con `git show e956bd923:<ruta>`. Documentos del loop: loop/activo fcca5106e906655bef75194ce1f3429c4a8586dd. Al cerrar, origin/main está en 2598232f90e90d0be1de0b31f9aa8e683874f17c (posterior a la base; no medido).
- Modelo y esfuerzo: Claude Opus 5.5 (claude-opus-5-5), esfuerzo de razonamiento bajo (configuración de la sesión). Sin subagentes, sin pytest.
- CARPETA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\ (scripts y salidas al lado). Temporal: D:\vrp-trabajo\temporales\s213-audit\g\ (sólo PNG de páginas renderizadas, menos de 1 MB).
- Qué NO miré, para que el silencio no se lea como «todo bien»:
  - El código de la guardia K (process_*.py fuera del bloque de la vía, detection_context.py) constante por constante: lo censé (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\censo_constantes.csv) pero sólo revisé a mano las de la vía, el almacén y el perfil de producción.
  - Los perfiles de laboratorio y A/B (_s1NN_*.yaml): fuera del censo salvo laboratorio.yaml y experimental.yaml.
  - fetch.py, lance_respaldo.py, scan_geometry.py y los tiempos (segundos, horas) del NRT: su eje es otro (frente C).
  - El tablero como objeto: sólo leí el predicado mirovaEqVrp y la escala de niveles para saber qué ve el operador.
  - No corrí banco_paridad.py con node: ningún número de este informe es «publica» en el sentido del preámbulo. Donde digo «el tablero lo muestra» lo leí en frontend/index.html, no lo ejecuté.
  - Ningún gránulo L1B: todo lo físico sale de los records guardados o de escenas sintéticas.

## 2. En una pantalla

1. Las unidades de la potencia están bien en los tres sensores: en 10.622 records de la vía con anomalía, la potencia guardada es radiancia × coeficiente de Wooster × área de su propio sensor (mediana 1,000), y contra la tabla de MIROVA la razón por pasada es 1,000 en VIIRS 750 y VIIRS 375 en todo rango.
2. El defecto más serio (901, gravedad 3): cuando un píxel alertado se queda sin fondo, la vía suma su radiancia entera como calor; un píxel de suelo a 256 K sale como alerta de 1,15 MW. Pasó en 13 records de producción sin marca (uno en el cráter de Láscar, 3,85 MW) y en 2 de la sombra en noviembre; la marca que lo dice existe sólo desde el 17-nov y nadie la lee.
3. El «0 casos» con que el acta de la ronda 3 aceptó el fondo perdido en parte en MODIS sólo cubre 44 de 511 records MODIS con anomalía (902).
4. Hay umbrales en el espacio equivocado o aplicados de un lado solo: la regla D-9 (0,05 MW) apaga a MIROVA pero no a nosotros, que mostramos 414 «Muy Bajo» de VIIRS 375 bajo ese valor (903); el corte de 5 km se mide desde el centro de la grilla y no desde el cráter, que en Cordón Caulle está a 7,6 km (905).
5. MODIS reproduce la magnitud de MIROVA sólo dentro de ±20 % por pasada (mediana 1,036; de día 1,21), contra ±2 % en VIIRS 750 y en VIIRS 375 bajo 10 MW (904).

## 3. Hallazgos

### G-901. Un alertado sin fondo se publica como calor: su radiancia entera entra a la potencia y nadie lo avisa

- ARCHIVO:LÍNEA: D:\vrp-trabajo\temporales\s213-audit\main\pipeline\mirova_v750_codigo.py l. 731-735 (`L_bk = float(np.nansum(fondo[mascara]))`, `dL = L_hot - L_bk`); l. 919 (sólo MODIS con TODOS los alertados sin fondo se vuelve no medida); l. 919-929 (la marca `alertados_sin_fondo` se escribe pero no cambia nada). Consumidores de la marca: ninguno (`grep alertados_sin_fondo` en frontend/index.html, diario.html, mosaico.html y scripts/*.py sin resultados).
- SCRIPT:SALIDA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\fondo_cero_sin_marca_salida.txt; C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\sombra_alertas_detalle_salida.txt; C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\fondo_perdido_historia_salida.txt
- QUÉ PASA: la potencia volcánica es el exceso de radiancia sobre el suelo que rodea al foco. Si el código no logra estimar ese suelo bajo un píxel (fillmissing2 no extrapola fuera de la envolvente de celdas con dato, por ejemplo con nube fría o un borde de barrido al lado), `nansum` cuenta ese suelo como cero y la radiancia completa del píxel pasa como exceso. Un píxel de suelo a 270 K vale así 2,33 MW en VIIRS 750, 3,29 MW en MODIS y 0,27 MW en VIIRS 375 (fondo_perdido_historia_salida.txt, primera línea), sin que haya calor. En MODIS la decisión del 2026-11-20 anula la escena sólo si TODOS los alertados quedan sin fondo; en VIIRS se publica igual que el .m de MIROVA y sólo se escribe la marca.
- Medido en e956bd923 (records de la vía con alertados y L_bk = 0, o sea ningún alertado con fondo; ventana 2025-02-15 a 2026-12-06):
  - Producción (data/mirova_equivalent): 13 records sin la marca (escritos antes del 2026-11-17): 9 de VIIRS 375 y 4 de VIIRS 750, de 0,15 a 4,22 MW. Uno es del cráter y de 1 MW o más: Láscar, VIIRS_SNPP_750, 2025-08-23 05:24 UTC, 3 alertados, 3,853 MW, clase summit, sin fila de MIROVA a 120 s en CONS ni en OCR. Cuatro más son de 1 MW o más pero lejanos (Llaima 2025-07-02 tres pasadas, Tupungatito dos).
  - Sombra (data/sombra_34, 2026-11-03 a 2026-12-05): 2 de los 6 records VIIRS 750 con anomalía no tienen fondo. MacaCay, VIIRS_NOAA20_750, 2026-11-15 05:36 UTC, 4,122 MW, t_bg_k 0,0 K, sin marca. San Pedro, VIIRS_NOAA20_750, 2026-11-25 05:48 UTC, 1,147 MW con t_max_k 256,23 K (el píxel «caliente» está más frío que el suelo típico), con marca.
  - Con la marca (desde el 2026-11-16/17): 0 casos en producción de fondo perdido entero o en parte en VIIRS, y 6 escenas MODIS con motivo «fondo_no_estimado» (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\magnitudes_mirova_equivalent_salida.txt).
- CÓMO SE VE EN EL DASHBOARD: una tarjeta «Bajo» (1 a 10 MW) o «Muy Bajo» en el cráter, con la misma presentación que una anomalía real. En Láscar el 2025-08-23 el operador vio 3,85 MW que eran la radiancia de tres píxeles de suelo. Nada en la tarjeta dice «sin fondo».
- CÓMO REPRODUCIRLO: `cd "C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile" && python experiments/_s213_audit/g/fondo_cero_sin_marca.py . e956bd92364a2f460b7097304c1cad1003b9fc8d`; caso Láscar VIIRS_SNPP_750 2025-08-23 05:24 UTC; sombra con `python experiments/_s213_audit/g/sombra_alertas_detalle.py . e956bd92364a2f460b7097304c1cad1003b9fc8d`, San Pedro 2026-11-25 05:48 UTC.
- CONFIANZA: CONFIRMADO (código leído y records medidos). Que MIROVA publique igual estas pasadas (el OSF v2.5 trae 464 de VIIRS 750 con fondo 0, según el comentario de l. 913-918) lo leí en el comentario, no lo medí.
- GRAVEDAD: 3. Puede convertir una pasada sin calor en una alerta de 1 a 4 MW en el cráter (cruza el umbral de protegida de 1 MW), y la marca que lo distingue no llega al operador.

### G-902. El «0 casos» de fondo perdido en parte en MODIS no cubre la historia

- ARCHIVO:LÍNEA: D:\vrp-trabajo\temporales\s213-audit\main\docs\ACTA_CIERRE_AUDITORIA_CODEX_2026-11-24.md l. 47 (TEXTO: «Aceptar mientras siga en 0; vigilar con la marca que ya existe»).
- SCRIPT:SALIDA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\campos_presentes_salida.txt
- QUÉ PASA: si a uno de varios alertados MODIS le falta fondo, la potencia sube unos 3 MW por píxel (G-901) y la escena no se anula. El acta lo aceptó «mientras siga en 0». Pero el campo que permite contarlo (`alertados_sin_fondo`) sólo existe en los records escritos desde el 2026-11-16 08:10 UTC (último MODIS sin campo). En e956bd923 tienen el campo 44 de 511 records MODIS con anomalía, 202 de 8.029 de VIIRS 375 y 57 de 2.086 de VIIRS 750. El cero vale para esos 44; para los 467 MODIS anteriores es «no medido». Probé un detector indirecto (temperatura de fondo implícita 15 K bajo la mediana del volcán): marca 2 MODIS viejos (Llaima 2026-07-24 01:05, Nevados de Chillán 2026-10-06 01:45, ambos de 1 alertado, donde la pérdida parcial es imposible), y no lo pude validar porque en los records con campo no hay ningún caso verdadero (0 de 303).
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `python experiments/_s213_audit/g/campos_presentes.py . e956bd92364a2f460b7097304c1cad1003b9fc8d` desde la raíz del repo.
- CONFIANZA: CONFIRMADO (la cobertura del campo); si hubo casos en la historia: SIN DATO.
- GRAVEDAD: 2. La condición de la aceptación descansa en una ventana de tres semanas.

### G-903. La regla D-9 (0,05 MW) apaga a MIROVA y no a nosotros: 414 «Muy Bajo» de VIIRS 375

- ARCHIVO:LÍNEA: D:\vrp-trabajo\temporales\s213-audit\main\scripts\clase_mirova.py l. 107-109 (`UMBRAL_MINIMA_MW = 0.05`, `SENSORES_MINIMA = ("VIIRS375",)`, aplicada a filas de la referencia); D:\vrp-trabajo\temporales\s213-audit\main\frontend\index.html l. 1773-1792 (la misma regla sólo sobre las alertas de MIROVA del gráfico), l. 1354-1379 (`mirovaEqVrp` publica cualquier `pc.vrp_mw` > 0 del cráter, sin mínimo) y l. 916-927 (cualquier valor sobre 0 y bajo 1 MW es «Muy Bajo»).
- SCRIPT:SALIDA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\magnitudes_mirova_equivalent_salida.txt (clave `vrp_0_a_0.05`), C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\campos_presentes_salida.txt
- QUÉ PASA: un píxel de 375 m sobre una fumarola deja centésimas de MW. Nicolás decidió (issue #811) que una alerta de MIROVA de 0,05 MW o menos cuenta como «MIROVA no vio nada», porque su banner dice NONE. Nuestro lado no tiene esa regla: en e956bd923 hay 414 records VIIRS 375 de la vía entre 0 y 0,05 MW, todos nocturnos y todos de clase summit (5,2 % de los 8.029 con anomalía; ventana 2025-02-15 a 2026-12-06), más 9 en la sombra. Medido con escena sintética (G-907), la vía detecta en VIIRS 375 desde unos 0,02 MW, bajo el umbral de la regla.
- CÓMO SE VE EN EL DASHBOARD: tarjeta «Muy Bajo» en el cráter donde MIROVA, con el mismo valor, diría «sin anomalía». En la vara, una pasada nuestra de 0,03 MW junto a una de MIROVA de 0,03 MW puede contar como publicación en un negativo limpio (SOSPECHA: no corrí banco_paridad.py).
- CÓMO REPRODUCIRLO: `python experiments/_s213_audit/g/magnitudes_en_records.py . e956bd92364a2f460b7097304c1cad1003b9fc8d data/mirova_equivalent <salida.json>`; ejemplos en la salida (Chaitén 2025-05-21 06:54 UTC, 0,023 MW).
- CONFIANZA: CONFIRMADO (asimetría en el código y conteo); efecto en las métricas de paridad: SOSPECHA.
- GRAVEDAD: 2. Muestra al operador un nivel que la referencia no muestra, y puede inflar la sobre-publicación medida.

### G-904. MODIS reproduce la magnitud de MIROVA sólo dentro de ±20 % por pasada, y de día un 21 % más alto

- ARCHIVO:LÍNEA: D:\vrp-trabajo\temporales\s213-audit\main\pipeline\mirova_v750_codigo.py l. 175-177 (FAMILIAS["MODIS"]), l. 1264-1294 (lectura MODIS: B22 con B21, B31, MxD03, sin quitar el bow-tie).
- SCRIPT:SALIDA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\razon_vrp_contra_mirova_salida.txt y C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\razon_modis_desglose_salida.txt
- QUÉ PASA: en las mismas pasadas (filas CONS de latest.php con VRP > 0, 2026-01-10 a 2026-12-05, pareo 120 s), nuestro `primary_cluster.vrp_mw` dividido por el de MIROVA da: VIIRS 750 mediana 1,000 en los tres rangos, con cuartiles entre 0,975 y 1,018; VIIRS 375 1,000 (chico), 0,999 (medio), 0,968 (grande, cuartiles 0,90 a 1,00); MODIS 1,046, 1,035 y 1,035 con cuartiles 0,82 a 1,22. El desglose MODIS (194 pares con nuestro valor > 0): Láscar 0,999; Nevados de Chillán 1,054; Terra 1,071; Aqua 1,016; noche 1,034; día 1,208 (n = 14). No es un factor constante (Láscar da 1,0), así que no es el coeficiente 18,9 ni el área: es algo que cambia con el volcán, el satélite y la hora. Causas candidatas, sin medir: el bow-tie no se elimina antes de interpolar (D28; Coppola 2013 y 2023 lo eliminan, según D28), la geolocalización (MxD03 sin la corrección de terreno que MIROVA declara, D35), y de día la reflexión solar en la MIR.
- CÓMO SE VE EN EL DASHBOARD: la cifra MODIS de una pasada puede diferir 10 a 20 % de la de MIROVA; de día, más. El nivel (Muy Bajo, Bajo, Moderado) cambia sólo cerca de los bordes 1, 10 y 100 MW.
- CÓMO REPRODUCIRLO: `python experiments/_s213_audit/g/razon_modis_desglose.py . e956bd92364a2f460b7097304c1cad1003b9fc8d D:/vrp-trabajo/temporales/s213-audit/main/latest_consolidado.csv`.
- CONFIANZA: CONFIRMADO (la dispersión y el sesgo diurno); la causa: SOSPECHA.
- GRAVEDAD: 2. No calla ni inventa alertas por sí sola, pero la serie MODIS no es intercambiable con la de MIROVA pasada a pasada.

### G-905. El corte de 5 km «volcán fuera del gránulo» se mide desde el centro de la grilla, no desde el cráter

- ARCHIVO:LÍNEA: D:\vrp-trabajo\temporales\s213-audit\main\pipeline\mirova_v750_codigo.py l. 1135-1140 (`dist = _haversine(lat, lon, g["centro_lat"], g["centro_lon"])`; `if cfg["dist_max_centro_km"] is not None and dist[i0] > cfg["dist_max_centro_km"]: return None`), l. 175 y 180 (5,0 km en MODIS y VIIRS 375; VIIRS 750 sin corte). Los cuatro ángulos (noche o día, reflejo) también se leen en el píxel más cercano al centro (l. 1142).
- SCRIPT:SALIDA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\chequeos_cortos_salida.json (C1, `mayores_a_1km`) y C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\grillas_tabla.json
- QUÉ PASA: la regla A3 del proyecto pide decir desde qué punto mide cada distancia. Este corte mide desde el centro de la grilla de MIROVA, que en Puyehue-Cordón Caulle está a 7,626 km del cráter (vent de volcanoes.yaml) y en Tupungatito a 4,857 km. Si el borde de la franja del satélite pasa entre el centro y el cráter de Cordón Caulle, puede quedar el cráter visto y el centro fuera de franja: el píxel más cercano al centro queda a más de 5 km y la pasada se descarta entera (None: no hay record, ni siquiera «no medida»). Para los otros 53 volcanes el centro está a menos de 2 km del cráter.
- CÓMO SE VE EN EL DASHBOARD: invisible: la pasada no existe.
- CÓMO REPRODUCIRLO: `python experiments/_s213_audit/g/chequeos_cortos.py D:/vrp-trabajo/temporales/s213-audit/main experiments/_s213_audit/g`; el caso concreto pide un gránulo MODIS o VIIRS 375 de Cordón Caulle con el borde de franja entre centro y cráter (no busqué gránulos: SIN DATO de frecuencia).
- CONFIANZA: CONFIRMADO (la regla y la distancia); que haya pasadas perdidas así: SOSPECHA.
- GRAVEDAD: 2. Cordón Caulle es uno de los 11 volcanes principales y su actividad está en el cráter.

### G-906. MODIS publica alertas diurnas con las constantes diurnas del .m de VIIRS 750, y la vara no las evalúa

- ARCHIVO:LÍNEA: D:\vrp-trabajo\temporales\s213-audit\main\pipeline\mirova_v750_codigo.py l. 564 (día: K1 -0,5, s 15, pisos 0,02) y l. 1160 (`dayflag = 0 if geom["solar_zenith"] > 90 else 1`).
- SCRIPT:SALIDA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\campos_presentes_salida.txt (MODIS `dayflag_1`: 19), C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\registro_16_45_salida.txt
- QUÉ PASA: de día la banda de 4 µm suma luz solar reflejada, y el detector usa umbrales más altos. La Tabla 1 de Coppola 2016a (documentacion/sp426.5.pdf, p. 7 del PDF, RENDER) da para el día «K1 −0.6» en las dos regiones; la vía usa -0,5 (decisión registrada como deuda en el acta de la ronda 8). En e956bd923 hay 19 records MODIS diurnos con anomalía en producción (ningún VIIRS: los 10.115 VIIRS con anomalía son nocturnos). Ejemplo: Nevados de Chillán, MODIS_AQUA, 2026-11-28 21:10 UTC, cenit solar 61,58°, 16,45 MW, 1 píxel, summit. Contra MIROVA, las 14 pasadas diurnas pareadas dan razón mediana 1,208 (G-904). La vara de paridad (negativos limpios) es nocturna, así que una publicación diurna falsa no se cuenta (R8FU-117 lo declara).
- CÓMO SE VE EN EL DASHBOARD: una tarjeta «Moderado» (10 a 100 MW) de día en el cráter, con la misma presentación que una nocturna.
- CÓMO REPRODUCIRLO: ver la salida citada; el record está en `git show e956bd923:data/mirova_equivalent/NevadosDeChillan.json`, 2026-11-28 21:10.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD: 2. La regla científica del proyecto dice «MIR sólo nocturno» (CLAUDE.md del proyecto, Reglas científicas, TEXTO: «MIR sólo nocturno»), y la producción publica MIR diurno de MODIS sin rótulo.

### G-907. Los umbrales del .m de VIIRS 750 están en espacio NTI de M13/M15 y corren igual en MODIS y VIIRS 375 (control positivo del censo)

- ARCHIVO:LÍNEA: D:\vrp-trabajo\temporales\s213-audit\main\pipeline\mirova_v750_codigo.py l. 562 (noche: `u_abs -0.7`, s1 10, s2 5, pisos 0,02, 0,003, 0,01, 0,003), l. 471 (`c_nti < -0.1`), l. 169-185 (FAMILIAS: cambian λ, coeficiente y paso, no los umbrales).
- SCRIPT:SALIDA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\censo_salida.txt (control positivo marcado, línea 562), C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\equivalencias_salida.json, C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\chequeos_cortos_salida.json (C3)
- QUÉ PASA: el NTI es una razón de dos radiancias, y su valor para una misma temperatura depende de las longitudes de onda del par. El mismo -0,7 pide un píxel lleno a 335,7 K en VIIRS 750, 341,0 K en MODIS y 355,0 K en VIIRS 375; con lava a 1.000 K sobre suelo de 270 K, el Test 1 dispara con 9,29 MW en VIIRS 750, 16,48 MW en MODIS y 2,36 MW en VIIRS 375. El paper de MODIS usa -0,8 de noche (Tabla 1, RENDER), que con B22/B31 equivale a unos 320 K. Con el NTI armado con B32 (como el paper, D20) el mismo -0,7 sería 335,9 K en vez de 341,0 K. El piso contextual 0,003 (escena sintética de 51 a 134 celdas, suelo 270 K, ruido 0,3 K) deja detectar desde 0,147 MW (VIIRS 750), 0,313 MW (MODIS) y 0,022 MW (VIIRS 375); con ruido de 1 K, 0,48, 1,08 y 0,065 MW. Las diferencias del piso son sobre todo de área de píxel, que es física; las del Test 1 son de espacio de unidades.
- CÓMO SE VE EN EL DASHBOARD: invisible por sí solo. D36 registra que en MODIS no cambia ninguna detección de MIROVA (experiments/_s190_d36/INFORME.md, no releído por mí). En VIIRS 375 la razón de magnitud contra MIROVA es 1,000 (G-904), lo que sugiere que MIROVA hace lo mismo, sin probarlo.
- CÓMO REPRODUCIRLO: `python experiments/_s213_audit/g/equivalencias_fisicas.py D:/vrp-trabajo/temporales/s213-audit/main`.
- CONFIANZA: CONFIRMADO (las constantes y su equivalencia física); efecto en detecciones de VIIRS 375: SIN DATO.
- GRAVEDAD: 1. Está declarado (D36) y medido en MODIS; lo nuevo es la cuenta en temperatura y MW por sensor.

### G-908. El perfil de producción declara 36 umbrales que la vía no lee, y el aviso de arranque imprime los de K

- ARCHIVO:LÍNEA: D:\vrp-trabajo\temporales\s213-audit\main\pipeline\mirova_v750_codigo.py l. 876-885 (`_zona_a_activa`: «Es el único lugar de la vía que lee el perfil»); D:\vrp-trabajo\temporales\s213-audit\main\pipeline\profiles\mirova_equivalent.yaml l. 181 (`enable_modis_geo_mxd03: false`, mientras la vía MODIS usa siempre el MxD03, l. 1275-1294 de la vía) y l. 638 (`enable_modis_b22_primary: true`, que la vía ignora: «siempre B22 primaria y no el flag de producción», l. 1268); D:\vrp-trabajo\temporales\s213-audit\main\pipeline\profile.py l. 1010 (aviso de arranque).
- SCRIPT:SALIDA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\censo_constantes.csv (36 números en mirova_equivalent.yaml), C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\magnitudes_mirova_equivalent_salida.txt (primera línea: `[VRP profile=mirova_equivalent] anomaly_K=5.0 nsigma_mir=3.0 vent_K=1.0 nti_k1=-0.8 ...`)
- QUÉ PASA: quien abre el perfil de producción o lee el log del NRT ve K1 -0,8, pisos 0,003 y 0,01, N·σ 5 y 10 y «geolocalización MxD03 apagada». Lo que manda en producción es -0,7, 0,02/0,003/0,01/0,003, 10 y 5 y el MxD03 siempre, escritos en el código de la vía. Los números del perfil sólo rigen para los volcanes sin grilla (camino `sin_grilla`) y para la guardia.
- CÓMO SE VE EN EL DASHBOARD: invisible. Lo sufre quien mantiene el sistema o audita (regla A118 al revés: un flag que parece llegar y no llega).
- CÓMO REPRODUCIRLO: `python -c "import sys; sys.path.insert(0,'D:/vrp-trabajo/temporales/s213-audit/main'); import pipeline.profile"`.
- CONFIANZA: CONFIRMADO.
- GRAVEDAD: 1.

### G-909. El halo del fondo y sus cortes por número de píxeles están en celdas, iguales en los tres sensores

- ARCHIVO:LÍNEA: D:\vrp-trabajo\temporales\s213-audit\main\pipeline\mirova_v750_codigo.py l. 726 (`k = 3 if npix <= 4 else (5 if npix <= 30 else 7)`).
- SCRIPT:SALIDA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\censo_salida.txt (marca CELDAS_FIJAS_MULTIPASO), C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\razon_vrp_contra_mirova_salida.txt
- QUÉ PASA: antes de interpolar el suelo, el .m saca un anillo alrededor de los alertados para que el calor que se derrama a los vecinos no entre al fondo. El anillo es de 1, 2 o 3 celdas: 375 m en VIIRS 375 y 1 km en MODIS para un foco chico. En VIIRS 375 un foco grande ocupa más celdas y su halo físico es más angosto. Medido: VIIRS 375 grande (> 10 MW, 76 pares) da razón 0,968 contra MIROVA, cuartil bajo 0,90; chico y medio dan 1,000. En e956bd923, 7 records VIIRS 375 tienen más de 30 alertados (halo 7) y 1.740 entre 5 y 30.
- CÓMO SE VE EN EL DASHBOARD: cifras de VIIRS 375 grandes unos 3 % bajo MIROVA; no cambia niveles salvo en el borde.
- CÓMO REPRODUCIRLO: ver G-904.
- CONFIANZA: CONFIRMADO (la constante y la razón); que la causa sea el halo: SOSPECHA.
- GRAVEDAD: 1.

### G-910. Un record de producción guarda una potencia de cúmulo negativa y el tablero la devuelve sin recorte

- ARCHIVO:LÍNEA: D:\vrp-trabajo\temporales\s213-audit\main\frontend\index.html l. 1374-1379 (`const vmw = pc.vrp_mw ?? 0; return ... vmw`, sin mínimo 0); el almacén lleva `vrp_mw` a 0 y deja negativo `primary_cluster.vrp_mw` (D32, marca S190, F4-114).
- SCRIPT:SALIDA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\g\magnitudes_mirova_equivalent_salida.txt (`pcneg_MODIS`).
- QUÉ PASA: cuando el suelo interpolado es más tibio que los alertados, la suma da negativa. Sigue en la base: Nevados de Chillán, MODIS_TERRA, 2025-11-18 03:00 UTC, `primary_cluster.vrp_mw` -0,032 y `vrp_mw` 0. `getLevel` lo deja en «sin datos/sin anomalía» (l. 925), pero cualquier gráfico o suma que lea `mirovaEqVrp` recibe -0,032.
- CÓMO SE VE EN EL DASHBOARD: posible barra o punto negativo en el gráfico de Nevados de Chillán (no lo ejecuté).
- CÓMO REPRODUCIRLO: ver la salida.
- CONFIANZA: CONFIRMADO (el record y el código); el dibujo: SOSPECHA.
- GRAVEDAD: 1.

## 4. Pendientes heredados (puerta_entrada.csv)

Filas con G como frente sugerido (27):

| id_origen | Veredicto | Evidencia de hoy |
|---|---|---|
| R3 l. 47, fondo perdido en parte en MODIS | EN PARTE | 0 casos en los 44 records con campo; 467 sin campo, SIN DATO (G-902). |
| R3 l. 31, pérdidas aceptadas (24 de 517) | No es de mi eje | Es conteo de publicación y posición (frente D). Sin verificar. |
| R10 decisión 1, R10FX-101 y 105 | YA CORREGIDO en lo de VRP; EN PARTE en «tipo» | scripts/vigilancia_sombra.py l. 239-257: la juzgada caduca si `vrp_hoy > vrp_juzgado + 1e-6` (MW contra MW) o si pasa a protegida; un cambio de tipo que no sea «pasa a protegida» no la reabre. |
| R4FD-107, fin del barrido del piso | YA CORREGIDO | experiments/_s196_lab_piso/RESULTADO_CALIBRAR_S203.md l. 11 en e956bd923: «unir_tandas.py --fin-esperado 2026-11-23». |
| R4FD-104, V202, brazo caído | SIN DATO | Proceso del barrido, no magnitudes; no lo medí. |
| R4FD-111, JSON de Cordón Caulle | SIN DATO | evaluar.py no nombra a Cordón Caulle; no encontré dónde se exige. |
| R8FU-117, aparición de 16,45 MW | VIGENTE (declarada) | El record existe: Nevados de Chillán MODIS_AQUA 2026-11-28 21:10, diurno, summit (G-906). La vara es nocturna. |
| R8FV-109, K1 diurno -0,5 contra -0,6 | VIGENTE (declarada) | Vía l. 564 da -0,5; Tabla 1 de Coppola 2016a da −0,6 (RENDER). Sólo actúa en 19 records MODIS diurnos. |
| R8FV-104, 108, 110, 112, 113, 115 | EN PARTE | Medí la magnitud MODIS diurna (razón 1,208, n = 14) y la saturación (ningún amontonamiento de t_max bajo 331 K, modis_tmax_techo_b22_salida.txt). El resto (fusión, MIR perdida, referencia 0 MW, mutantes): SIN DATO. |
| R8 decisión 6, frente V | VIGENTE (deuda declarada) | Igual que las dos anteriores. |
| D15, distancia de MIROVA cuantizada | VIGENTE (confirmado con números) | 100 % de las Distancia_km de filas CONS con VRP > 0 caen a 0,01 km o menos de un nodo √(i²+j²)·paso (2.620 VIIRS 375, 591 VIIRS 750, 256 MODIS); desplazadas 0,137 km dan 0,47, 0,15 y 0,07 (control_d15_desplazado_salida.txt). |
| D18, ROI1 caja contra círculo | YA CORREGIDO en producción; vigente en la guardia | La vía usa la caja del .m (caja_roi l. 335-380, caja_v375 l. 383-406); el círculo sólo en K. |
| D19, keep_peak | YA CORREGIDO en producción; vigente en la guardia | La vía no tiene keep_peak (lectura completa del módulo); K sí (process_modis.py l. 1356). |
| D20, NTI MODIS con B31 | VIGENTE en producción | Vía l. 103 (`LAMBDA_MODIS_B31 = 11.03`) y l. 1271 (`band31`). Efecto en el Test 1: 341,0 K contra 335,9 K (C3). |
| D22, compuerta bt > t_bg + 3 K | YA CORREGIDO en producción; vigente en la guardia | Vía sin compuerta (detectar_mirova l. 515-591); K: detection_context.py l. 546. |
| D23, Test 1 no es camino | YA CORREGIDO en producción | Vía l. 571 y l. 577: lo que pasa -0,7 es alerta directa. |
| D24, saturados MODIS eliminados | VIGENTE en parte | Con doble saturación (B22 y B21) el píxel queda NaN y se rellena con vecinos; sólo queda la marca px_mir_invalido_crater. No hubo amontonamiento de t_max en los 511 records MODIS (máximo 330,31 K). |
| D25, fondo mediana del anillo | YA CORREGIDO en producción; vigente en la guardia | Vía: fillmissing2 bajo halo (l. 711-736). |
| D26, segundo pase sin filtros | YA CORREGIDO en producción | En la vía los dos pases aplican borde (`excl`), dNTI < -0,1 (l. 471) y K1 (`absol | ctx1`, l. 575). |
| D28, bow-tie de MODIS | VIGENTE en producción | La lectura MODIS de la vía (l. 1264-1294) y remuestrear_grilla no quitan píxeles duplicados. Candidato a la dispersión de G-904 (SOSPECHA). |
| D29, refit a 3 σ | YA CORREGIDO en producción; vigente en la guardia | Vía: un polyfit (l. 494); K: detection_context.py l. 770. |
| D30, Test 1 integrado | YA CORREGIDO | `enable_test1_path: false` en mirova_equivalent.yaml l. 317 y en las guardias. |
| D31, test de BT con N·σ | YA CORREGIDO en producción | No existe en la vía. |
| D32, suma contra recorte | YA CORREGIDO en producción, con un resto | Vía suma todos (l. 731-736) y `primary_cluster.vrp_mw = vrp_mw` (l. 968); queda el caso negativo (G-910). |
| D33, λ de B21 con temperatura de B22 | YA CORREGIDO en producción | La vía calcula el VRP en radiancia, sin ida y vuelta por temperatura (l. 731-736); U1 da 1,000 en MODIS. |
| D35, geolocalización MODIS | YA CORREGIDO en producción | Vía usa MxD03 (l. 1275-1294); el flag del perfil dice false (G-908). |
| S213-d.5, 10 entradas sin gvp_id | VIGENTE | volcanoes.yaml de e956bd923: faltan exactamente Socompa, Maipo, Fui, PuntiagudoCordonCenizos, Hornopiren, ApagadoHualaihue, Yanteles, Lautaro, Reclus, MonteBurney. grillas_mirova.yaml no tiene el campo en ninguna de sus 55 entradas (no es un defecto de las 10). |

Filas de otros frentes donde aparece G (una línea cada una): S179-5.3 (rebasar #974 y #983): frente C, ya mergeados según CLAUDE.md, no medido. F1V-115 (saturación sin prueba citable): frente E; aporte mío: t_max máximo 355,03 K en VIIRS 375 y 358,72 K en VIIRS 750, ninguno cerca de su techo. R4FA-101 y otros (NRT): frente C. R4FD-108 (cero unidades NHI): frente E. R5C-103 (carpeta y brazo): frente E. R5FB-102 (San Pedro y la grilla de S190): frente F; aporte mío: grillas coherentes en metros y grados (C1). R5FCD-102 (razón de magnitud MODIS mezcla día y noche): frente C; aporte mío: de día la razón es 1,208 contra 1,034 de noche (G-904), así que mezclarlos sí sesga. R7FT-105: frente A. R9FW-110 (umbral del sol): frente C; aporte mío: el umbral es cenit 90° (vía l. 1160), no medido contra MIROVA. D11: frente E. D13 (31 % de magnitud): frente E. D17: frente C. D21: frente F; la vía usa B22 primaria siempre (l. 1264-1272). R11FY-103: frente E.

Filas SIN_FRENTE (16), descartadas con una línea: S179-2.5 (reversión): decisión de proceso. R10FX-108 (frescura por volcán): frente C. R10FX-110 y 111: pruebas de frescura y lectura A, no magnitudes. R11FY-108: pruebas. R4FD-110 y R4C-V201: servicio de GitHub y copia de Codex. R5C-106 (unión de tandas): proceso. R5 g1: registro. R8FU-111: pruebas. R8FU-105: versión sustituida. R8C-V201 y V203: insumo diario y CRLF. S105 nota (compuertas intra-radio): sólo K. S213-d.3 (R11FY-102): store.py, posterior a la base, frente de otro. S213-d.8 (#1161): fecha de barrido.

## 5. SEGUIMIENTOS (fuera de mi eje)

- CLAUDE.md del proyecto, regla A13: «FALSA: la distancia de Villarrica se cuantiza a la celda de grilla (D15)». Mi medición dice que el 100 % de las distancias CONS con VRP > 0 de los 11 volcanes, Villarrica incluida, caen en la red de celdas (D15 arriba). O la frase de A13 significa otra cosa, o está mal. Confianza: SOSPECHA de redacción.
- Radio de los 44 volcanes sin inner_radius_km: volcanoes.yaml les da `radius_km: 5` y ningún `inner_radius_km` (la vía deja distance_class null); frontend/index.html l. 906 les pone `inner_radius_km: 5, radius_km: 25`. La misma constante vale 5 en el pipeline y 25 en el tablero. Para la vía radius_km no actúa (el almacén salta la geocerca), pero dos valores para un mismo nombre es una trampa. Frente A o F, gravedad 1.
- El censo marca en profile.py constantes con unidad mal adivinada por el nombre (por ejemplo `vrp_bg_neighbor_max_half_px`, l. 554, sale MW y es píxeles): limitación de mi instrumento, no del código.
- Planck del .m (`_H = 6.6256e-34`, `_K = 1.38e-23`, `3,14` por π) es deliberada y está documentada (vía l. 90-92, 213-221); no la medí contra CODATA.

## 6. VERIFICADO LIMPIO

- Coeficiente y área del VRP por sensor, contra la vara interna: en e956bd923, `primary_cluster.vrp_mw / ((L_hot - L_bk) × coef de su familia)` da mediana 1,000 en MODIS (511), VIIRS 375 (8.025) y VIIRS 750 (2.086); los que salen del 1 % son valores bajo 0,05 MW redondeados a tres decimales. Control positivo: con el coeficiente de otra familia fallan 511 de 511, 8.025 de 8.025 y 2.086 de 2.086. En la sombra igual (3, 115 y 6). Comando: magnitudes_en_records.py. Vara: los coeficientes de FAMILIAS (18,9 × 1 km², 19,7 × 0,5625 km², 18,0 × 0,140625 km²).
- Los mismos coeficientes contra MIROVA (vara externa): razón 1,000 en VIIRS 750 en los tres rangos y en VIIRS 375 chico y medio; MODIS 0,999 en Láscar (razon_vrp_contra_mirova.py, razon_modis_desglose.py). Control positivo del pareo: con 30 minutos de corrimiento quedan 114 pares de 2.761.
- Ec. 7 de Coppola 2016a (documentacion/sp426.5.pdf, p. 8 impresa y del PDF, RENDER): «RPPIX = 18.9 × APIX × ΔL4PIX» con «RP in W» y, en la p. 9, «APIX is the pixel size (1 km2 for the resampled MODIS pixels)». Leída al pie de la letra (A en km²) daría vatios 10⁶ veces menores; el código usa 1,89e7 × A(km²) / 1e6, que es 18,9 × A(m²) en vatios pasado a MW. Está bien, y la razón 1,000 contra MIROVA lo confirma.
- Clase de distancia: distance_class contra centroid_dist_km e inner_radius_km (km con km): 0 discrepancias en 10.626 records de la vía con anomalía (U2).
- Techos del almacén: t_max_k máximo 330,31 K en MODIS (techo 500 K), 358,72 K en VIIRS 750 (683 K), 355,03 K en VIIRS 375 (500 K); 0 records sobre el techo y 0 sobre 50 GW. Sin amontonamiento bajo la saturación de B22 (modis_tmax_techo_b22_salida.txt). Pregunta 1: con pocos eventos calientes (máximo 248 MW en MODIS), este chequeo no habría visto un problema que sólo aparece sobre 331 K en muchos píxeles; sólo dice que hoy no hay síntomas.
- Grillas de MIROVA (55): (x0, y0) en metros contra (centro_lat, centro_lon) en grados difieren 88,5 a 88,9 m en todas, que es 62,5 m por eje: centro del TIF de 50.250 m contra X0 = esquina + 25.187,5 (encabezado de grillas_mirova.yaml). Zona UTM igual a la de la longitud en las 55. Control positivo: con la zona vecina el error mínimo es 408,9 km. Volcán al centro: máximo 2,851 km (Tupungatito).
- Umbrales de la vía contra el .m: los copié del código (l. 562-564) y coinciden con lo que la ficha del módulo cita; no abrí el .m de OSF (experiments/_s158_d17_diseno/osf_codigo_mirova/), así que la vara es la ficha y la prueba de equivalencia, no el .m mismo.

## 7. SIN DATO

- Frecuencia de pasadas perdidas por el corte de 5 km al centro (G-905): pide gránulos, y llamar a NASA está fuera de límites.
- Fondo perdido en parte en la historia (G-902): el detector indirecto no tiene ningún caso verdadero para validarse.
- Efecto de G-903 sobre la tasa de publicación en negativos limpios: pide banco_paridad.py con node y los datos; no lo corrí.
- Umbrales de MIROVA para VIIRS 375: no hay código ni paper de MIROVA para 375 m en documentacion/ que los publique; la vía usa los de 750 (D36).
- Umbral día/noche de MIROVA (cenit 90° en la vía): el .m recibe `dayflag` ya calculado.
- Las causas de G-904 (bow-tie, geolocalización, reflexión diurna).

## 8. FUERA DE ALCANCE

Predicado del tablero como objeto (frente A), posición y selección de cúmulo (frente D), NRT, crones y frescura (frente C), la sombra como producto (frente F), documentos y ficha (frente B y E). Los datos de data/sombra_34 los medí sólo en unidades y bordes de magnitud.

## 9. FORMAS DE MEJORAR

- (G-901) Que el tablero lea `alertados_sin_fondo` y muestre la pasada como «sin fondo: magnitud no medida» cuando todos o parte de los alertados no tienen fondo, en vez de la cifra. Alternativa más fiel a MIROVA: publicar la cifra pero con rótulo. En los dos casos, marcar los 13 records viejos (se pueden encontrar por L_bk = 0, sin reprocesar).
- (G-902) Rehacer la condición del acta en la forma «0 casos desde 2026-11-17» y medir la historia con un reproceso dirigido sólo a los 467 records MODIS con anomalía (A45).
- (G-903) Decidir si la regla D-9 se aplica a los dos lados (nuestro VIIRS 375 de 0,05 MW o menos también como «sin anomalía», o en un estrato aparte) y medir con banco_paridad.py cuántas de las 414 caen en negativos limpios.
- (G-905) Medir el corte de 5 km desde el cráter (vent) en vez del centro de la grilla, o desde el más cercano de los dos, y leer los ángulos en el píxel del cráter.
- (G-906) Rotular «diurna» la tarjeta MODIS de día, o dejarla fuera de la vista operacional como dice la regla «MIR sólo nocturno».
- (G-908) Que el aviso de arranque del perfil diga «vía código MIROVA: umbrales del .m» cuando la vía está encendida, y comentar en mirova_equivalent.yaml qué claves sólo rigen para `sin_grilla` y la guardia.

## 10. COSAS QUE FALTAN

- Una prueba que diga «la potencia de un record nunca es la radiancia de un píxel sin fondo sin rótulo». La sufre el operador del OVDAS.
- Un monitor de la razón de magnitud nuestra/MIROVA por sensor, volcán y día/noche (los scripts razon_* de esta carpeta hacen la cuenta). Lo sufre quien decide si la serie MODIS es comparable.
- Un censo de constantes con unidad declarada en el propio código (por ejemplo un sufijo de unidad obligatorio o una tabla de constantes por sensor con su espacio). Hoy la unidad se adivina por el nombre (el censo deja 537 de 975 números sin unidad reconocible, 333 no triviales). Lo sufre la próxima auditoría.
- Umbrales propios (o confirmados por MIROVA) para VIIRS 375 y MODIS en la vía, en vez de los de VIIRS 750 heredados.

## 11. PRUEBAS DE CAMPO

- Pedirle a MIROVA (o mirar su imagen) la pasada Láscar VIIRS 750 del 2025-08-23 05:24 UTC: si MIROVA no publicó nada, el 3,85 MW es fantasma y decide G-901 a favor del rótulo.
- Buscar una pasada MODIS o VIIRS 375 de Cordón Caulle con el borde de franja entre el centro de la grilla y el cráter (con el catálogo de pasadas que ya baja el NRT, sin descargar): si existe y no tiene record, confirma G-905.
- En la próxima noche con un foco grande de VIIRS 375 (más de 10 MW), comparar nuestra cifra con la de MIROVA: si sigue 3 a 10 % bajo, mirar el halo (G-909).
- Con Nicolás: decidir si las 19 alertas MODIS diurnas se muestran (G-906) y si D-9 se aplica a los dos lados (G-903).
