# ¿Sirven en los 42 volcanes preliminares las reglas de MIROVA de S250? Preregistro, S251, 2026-12-29

Escrito antes de bajar una imagen. No cambia lo publicado. Rama de prueba, no se mergea. La lanza la coordinadora.

**Por qué.** Los 11 volcanes con MIROVA ya miden con esas reglas. En los 42 MIROVA no publica, así que su cifra no se puede comprobar. Lo que sí se puede preguntar es:
(A) si las reglas aciertan en volcanes que nadie miró al buscarlas, y (B) si en los 42 encienden calor donde hoy no hay.

**Qué se juzga.** De noche, que es como corren los 42: la caja de 2,5 km y el fondo desde el sur en VIIRS 375, y la banda 32 en MODIS. La muestra saturada a 367 K no se juzga
aquí: ninguna pasada publicada de los 42 trae saturadas junto al cráter. Las de día tampoco: los 42 no corren de día.

## Parte A: siete volcanes ajenos, con la respuesta de MIROVA

Ubinas, Misti, Sabancaya, Cotopaxi, Tungurahua, Sangay y Reventador, medidos como un preliminar: la caja de hoy centrada en el centro de la grilla. La respuesta sale del archivo
público de MIROVA (OSF zm62w, hasta 2025): celdas, radiancia caliente y fondo. `armar.py`, semilla 2511, no mira ninguna cifra nuestra. Son 199 alertas en 193 imágenes (386 archivos):

- **franja** (23): NOAA-20 de noche, hasta 3 celdas, con la más caliente en la columna 60 o la fila 73, que la caja de hoy deja fuera. Todas las que hay.
- **común** (21): NOAA-20 de noche desde 2022, hasta 3 celdas, en cualquier otro lugar.
- **foco grande** (100): NOAA-20 de noche desde 2022, 4 a 30 celdas. Con menos de cuatro el fondo no cambia.
- **modis** (55): Terra de noche desde 2022, una o dos celdas.

**Acierta** una pasada si da el mismo número de celdas que MIROVA, entre ellas la más caliente de MIROVA, y la misma radiancia caliente a 0,2 %. Para el fondo, además el fondo que MIROVA restó, a 0,05 %.
**Gana y pierde:** cambia el acierto al poner la regla. El fondo se compara con la caja ya puesta y sin el techo.

**Decisión, regla por regla.** La caja se juzga dos veces: la ganancia en la franja, y el daño en las 121 pasadas de la zona común y de focos grandes, donde no se espera que gane. Con daño (pierde tres más de las que gana) es NO,
aunque la franja gane.
- **CUMPLE:** gana más de lo que pierde, con p < 0,05 en la prueba de signos y al menos 6 cambios, y el 90 % de las pasadas medidas.
- **NO:** se apaga una alerta de 1 MW o más; o pierde más de lo que gana con p < 0,05; o en un solo volcán pierde tres más de las que gana.
- **SIN DATO:** lo demás. Con la banda 32 es lo más probable, porque en los 11 cambió 20 de 376: ahí vale lo ya medido en los 11 y esta prueba sólo mira que no dañe.

## Parte B: los 42, en cuatro noches

2026-11-29, 2026-11-30, 2026-12-12 y 2026-12-25, elegidas porque lo publicado con el método de hoy trae ahí más focos grandes y más calor en la caja. Son 83 imágenes (166 archivos) y unas 1.255
pasadas: 480 de VIIRS 375, 488 de VIIRS 750 y 287 de MODIS. Se bajan con el reproceso compartido, que guarda los recortes; «hoy» y «con las reglas» se miden después, sin NASA, sobre el mismo recorte.

**Lo esperado, escrito antes.** La caja nueva contiene a la de hoy, así que sólo puede agregar. Por simetría con el borde opuesto (6 pasadas de 7.009 encendidas sólo ahí en ocho semanas), se espera menos de una pasada nueva.

**Decisión.**
- **NO:** VIIRS 375 enciende más de 3 pasadas nuevas; o MODIS enciende 2 o más; o se apaga una de 1 MW o más.
- **CUMPLE:** nada de lo anterior, con al menos 400 pasadas de VIIRS 375 y 150 de MODIS.

## Qué se recomienda con cada resultado

Una regla se recomienda para los 42 si en A no sale NO y en B no sale NO, y además CUMPLE en A o ya cumplió en los 11 sin dañar a ninguno. Encenderla en lo publicado lo decide el dueño.

**Límites.** A no trae noches quietas: el archivo no dice qué pasadas miró MIROVA sin ver calor. B no tiene respuesta de MIROVA: mide cuánto cambia, no quién tiene razón. NOAA-21 no está en el archivo.
Las alertas de la franja se eligieron por su lugar: su proporción de aciertos no vale para el total.

## Cómo se lanza

Las dos usan el permiso de NASA del monitoreo: una después de la otra, y cuando termine la etapa 1 (la B se rehúsa sola si hay otro reproceso; la A no).

```
git push origin s251-prueba-preliminares:s251-prueba-preliminares-disparo                      # A, 4 trabajos
gh workflow run reproc-compartido.yml --ref s251-prueba-preliminares -f profile=_s172_retro_prelim_s251 -f max_days=2 \
  -f ventanas=2026-11-29:2026-11-30,2026-12-12:2026-12-12,2026-12-25:2026-12-25 -f volcanoes=VOLCANES      # B, 3 trabajos
```

VOLCANES: `AntillancaCasablanca,Antuco,ApagadoHualaihue,Calbuco,Callaqui,CarranLosVenados,CerroAzulQuizapu,CorcovadoYanteles,DescabezadoGrande,Fui,Guallatiri,Hornopiren,Hudson,Huequi,Irruputuncu,LagunaDelMaule,Lanin,Lautaro,Lonquimay,MacaCay,Maipo,Melimoyu,Mentolat,Michinmahuida,MochoChoshuenco,MonteBurney,NevadoDeLongavi,Ollague,Osorno,Parinacota,PuntiagudoCordonCenizos,Quetrupillan,Reclus,SanJose,SanPedro,Socompa,Sollipulli,Taapaca,Tinguiririca,Tolhuaca,Yanteles,YateHornopiren`

Después, con `VRP_PROFILE=_s172_retro_prelim_s251` y en esta carpeta: `python evaluar.py A CARPETA_RES` y `python evaluar.py B CARPETA_RECORTES`.
