# Caminos por los que cada afirmación podría estar mal (VD, verificador del frente D, S213)

Escrito antes de abrir ningún archivo citado ni ningún dato. Sólo conozco los títulos, las ubicaciones y las
gravedades del auditor. Lo que aprenda después va al VEREDICTO.md, no aquí.

## 601 (g3) El Standard borró una alerta que MIROVA vio y el NRT publicó (Cordón Caulle 2026-11-07 06:30)

1. «Standard» y «NRT» pueden no ser dos versiones del mismo gránulo: puede ser otra pasada (otro minuto, otro satélite)
   y el cruce por hora redondeada los junta mal.
2. La alerta del NRT pudo haber desaparecido por un cambio de código entre las dos corridas (no por el insumo): la
   diferencia sería de versión de pipeline, no de producto NASA.
3. El Standard puede ser el dato que debió valer y el NRT el espurio (el NRT es provisional); que MIROVA «la vio» pudo
   ser porque MIROVA lee NRT, no porque sea real.
4. «MIROVA vio» puede venir de una fila sólo OCR (A119), canal dudoso, o de una fila fuera de la ventana TOL_S de 120 s.
5. El volcán puede estar en un modo (PuyehueCordonCaulle inner 20 km, ROI `crater`) en que el borde de la caja ROI
   cambia con el gránulo; el «borrado» sería recorte de caja.
6. La regla R8FU-103 (2026-12-03) y R11FY-102 (2026-12-06) entraron después de la base: el caso puede ya no ocurrir, o
   ocurrir por otro camino que el arreglo no cubre (otro archivo, otra rama de `store.py`, otro caller).
7. `store.py` puede tener un segundo camino de escritura (auto-upgrade NRT a Standard, merge de records) que el
   arreglo no toca.
8. El dato local es una instantánea atrasada: el repo remoto puede tener ya el NRT restaurado.
9. La fila 46 de un CSV de resumen depende del orden: otro auditor podría haber ordenado distinto y la fila no ser esa.

## 602 El banco compara nuestro Standard con el NRT que leyó MIROVA; 4 de 60 sobrepublicaciones existen sólo en el Standard

1. «Sobrepublicación» depende de la definición de `etiquetar` y de D-9; si el auditor usó otra, el 60 es otro.
2. El denominador (60) y la ventana pueden no ser los del banco; puede ser un subconjunto.
3. Que existan «sólo en el Standard» puede deberse a que el NRT correspondiente nunca se guardó (no hay historial
   NRT para esa pasada), es decir, SIN DATO y no «no existe en NRT».
4. El Standard es lo que se publica hoy en el dashboard; si el banco usa el Standard, está midiendo lo publicado
   (la vara correcta), y el «sesgo» sería irrelevante.
5. Las 4 pueden ser las mismas pasadas que 601 o 607 (duplicados entre hallazgos).
6. La copia de la referencia (a7e85fe4...) puede no tener el canal NRT en esa fecha.

## 603 El límite del cráter se mide desde el vent y MIROVA desde su centro: 14 pasadas cambian de lado (6 confirmadas)

1. «Centro de MIROVA» puede ser otra cosa (centro de la grilla UTM de 51 km, centro del KML, `Distancia_km` que A3/A107
   dicen que no sirve para elegir): el instrumento puede medir contra la columna equivocada.
2. `inner_radius_km` sólo clasifica `summit` o `far`; el cambio de lado no cambia el VRP ni la publicación (la nota
   del CLAUDE.md dice que el VRP no depende de ella): puede ser cosmético.
3. Las coordenadas del vent del catálogo pueden ser deliberadamente distintas (cráter activo vs. centro del edificio).
4. «6 confirmadas por la tabla» depende de la columna de MIROVA, que puede ser sólo OCR o de otro canal.
5. La ventana marzo a diciembre contiene un cambio de versión (posición «radiante», 2026-11-15, D8'), de modo que las
   14 pasadas pueden mezclar dos reglas (A104).
6. Distancia haversine vs. UTM: un offset de metros puede cruzar el borde por el método de cálculo.
7. El «lado» depende de cuál sea el radio (inner por volcán, p. ej. PCC 20 km); un volcán con radio mal tomado.

## 604 La regla D-9 vale para MIROVA y no para nosotros: 7 de 8 sobrepublicaciones VIIRS 375 en negativos limpios son alertas mínimas de la tabla cruda

1. D-9 puede aplicarse deliberadamente sólo a la referencia (es regla de lectura de MIROVA: alertas ≤0,05 MW cuentan
   como «MIROVA no vio nada»); que el tablero publique esas alertas puede ser el comportamiento buscado (clon literal:
   publicar lo que detecta el código de MIROVA).
2. «Negativo limpio» = lo que devuelve `etiquetar`; si el auditor re-derivó negativos con otra regla, el 8 es otro.
3. «Alertas mínimas de la tabla cruda»: el canal de la tabla (latest.php vs OCR, A159) puede ser el dudoso.
4. El tablero (`frontend/index.html:918`) pudo cambiar de línea; la cita es de la base e956bd923 y podría no ser la
   regla viva; y `clase_mirova.py:107` puede ser otra función.
5. El umbral de publicación del tablero puede ya tener un piso para VIIRS 375 que el auditor no ejecutó con node.
6. 7 de 8 sobre un denominador pequeño: sin intervalo, el ratio no dice nada.

## 605 Única protegida del mes no publicada: Chaitén MODIS Terra 2026-11-19 02:30 (1,07 MW), sin respaldo en las otras 7 pasadas

1. El 1,07 MW está apenas sobre el umbral de 1 MW: redondeo (1,07 vs 0,995) o la unidad (sumar vs. pico) lo cambia.
2. «Publica» debe ser lo del predicado del tablero con node; si el auditor miró `records` y no el predicado, publicada
   o no cambia (A97).
3. Que Terra tenga pasadas con minuto 02:30 y haya cese de Terra (1-dic) o hueco de CMR puede hacerlo «sin pasada
   nuestra» (SIN DATO) en vez de «no publicada» (S209: cese a medianoche salta el día).
4. «Única» depende del conteo de protegidas en la ventana de 30 días (denominador); si hay otras con distinto criterio.
5. «Sin respaldo en las otras 7 pasadas de MIROVA»: la ausencia en otras pasadas (Aqua, VIIRS) es esperable, porque
   otra pasada puede ver otro instante; no refuta.
6. El 1,07 puede ser fila sólo OCR (A119).
7. Ese volcán/día puede tener NRT vs. Standard distinto (mismo asunto que 601).

## 606 Borde de gránulo: MIROVA lista con 0 MW el gránulo semivacío y publicamos el vecino completo (3 pasadas, hasta 31 MW)

1. «Vecino» puede estar a más de 120 s (TOL_S), y entonces no es un pareo sino dos pasadas distintas; el «publicamos
   el vecino» puede ser una pasada legítima propia que MIROVA no listó.
2. Los 0 MW de MIROVA pueden ser filas de relleno (no medición): A119, el canal.
3. El gránulo semivacío puede estar semivacío por nuestro recorte, no por MIROVA.
4. Con n=3 no hay estadística; puede ser el pareo de otra pasada de la misma noche (A109).
5. 31 MW es magnitud grande: puede ser calor real y MIROVA el que la pierde (FN de MIROVA).

## 607 El Standard triplicó la magnitud del NRT en Nevados de Chillán 2026-11-07 06:24

1. Tres veces puede ser que sumamos distinta cantidad de píxeles alertados (el vrp_mw es la suma de todos los alertados),
   p. ej. por borde de gránulo o por el vecino, no por calibración.
2. Puede ser que el NRT estuviera truncado (hueco) y el Standard sea el completo (el Standard llega por partes, S205).
3. Misma pasada que 601 (mismo día 2026-11-07, 06:24 vs 06:30) por el mismo mecanismo: duplicado/mismo evento.
4. Con el arreglo R8FU-103/R11FY-102, ya pudo corregirse.
5. Mediana de qué: una sola pasada no es una afirmación de sistema.

## 608 Nevados de Chillán MODIS: radio del foco difiere 1,73 km de MIROVA (mediana, n 44)

1. MIROVA mide la `Distancia_km` en una convención (A3: desde qué punto) que no es la nuestra; el 1,73 puede ser
   un offset de definición, no de posición. A107 y la nota de D8' lo dicen.
2. Mediana de n=44 pasadas con distintos regímenes de calor; sesgo por selección de cúmulo.
3. MODIS 1 km: la cuantización a píxel (~1 km) hace que 1,73 km sean 1,7 píxeles: dentro del error esperado de posición.
4. Sensor mezclado (Terra y Aqua) con geometría de barrido distinta.
5. Está en la guardia K o en la vía: la ventana puede mezclar.

## 609 20 de 21 protegidas no publicadas de marzo a diciembre son calor lejano con el mismo VRP que MIROVA (filas sólo OCR)

1. «Calor lejano» (`far`) depende del `inner_radius_km` y del origen (ver 603); si el origen está mal, `far` cambia.
2. «Mismo VRP que MIROVA» no prueba que no deba publicarse: puede ser el caso FN-del-tablero (anomalía real fuera del
   radio), y el tablero la esconde por diseño (ROI) y el operador no la ve.
3. Filas sólo OCR: canal dudoso (A159, A119); el 20/21 depende de un canal que puede no servir en la ventana.
4. La ventana marzo a diciembre cruza cambios de versión (A104, #535, 2026-08-28 23:00 UTC; nueva posición 2026-11-15).
5. Denominador: 21 «protegidas no publicadas» respecto de cuántas protegidas en total.
6. Que publiquen o no depende del predicado del tablero (node), no del `distance_class`.

## Caminos transversales

- Los scripts del auditor pueden no correr hoy (dependen del árbol en edición, de rutas D:, de memoria): si no corren, es resultado.
- La instantánea de main/loop en D:\vrp-trabajo\temporales\s213-audit\ puede diferir de e956bd923.
- La base de datos NRT/Standard: el repo sólo guarda un valor por pasada (no ambos); el «NRT» del auditor puede venir del historial git.
- Hora y zona: las pasadas en UTC; el cruce con MIROVA en hora distinta (CLT).
- Gravedad: la gravedad se mide por la decisión de alerta que tuerce; dos de estos (601, 605) tocan FN, que es lo más grave.

---
sha256 del texto anterior a esta linea: 9284b06843f12af0b09845062e4ea60e609b587a4157f700602d6c38b0c637dc ; hora del servidor: 2026-12-06 12:22:32 UTC. No se vuelve a editar.
