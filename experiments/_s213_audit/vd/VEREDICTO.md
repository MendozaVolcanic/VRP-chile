# VEREDICTO del verificador VD (frente D, auditoría S213)

## 1. Encabezado

- Fecha y hora del servidor (`date -u` en esta sesión): 2026-12-06, de 12:21 a 13:22 UTC (inicio 12:21:40, cierre de este informe 13:22).
- Base medida: código en main `e956bd92364a2f460b7097304c1cad1003b9fc8d` (extraído con `git -c core.autocrlf=false archive` a `D:\vrp-trabajo\temporales\s213-audit\vd\base\`; los sha256 de las dos referencias coinciden con los del encargo: `latest_consolidado.csv` a7e85fe4...0b63 y `registro_vrp_ocr.csv` eed99368...bdc6). Código de hoy: `origin/main` 408b7569d / 065ee5d35 (el `pipeline/` no cambia entre ambos; `store.py` de hoy copiado a `D:\vrp-trabajo\temporales\s213-audit\vd\store_main_hoy.py`).
- Modelo con que corrí: Sonnet 5.5 (`claude-sonnet-5-5`, dato del sistema). Esfuerzo: lo fija y lo registra quien orquesta; no lo declaro.
- CARPETA: `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\vd\` (scripts `vd_*.py`, salidas en `salidas\`). Temporal: `D:\vrp-trabajo\temporales\s213-audit\vd\` (unos 300 MB: base extraída, dos JSON de git, dos árboles `sim_*` con `pipeline/` de base y de hoy).
- caminos.md escrito antes de abrir ningún dato (sha256 del texto: `9284b06843f12af0b09845062e4ea60e609b587a4157f700602d6c38b0c637dc`, 12:22:32 UTC; con la línea final de anotación: `d27e0d7f3c84638ffc52663c3fc2f1084f810a324ada2b03af136eb03e86bc69`, 12:22:39 UTC).
- No abrí `experiments\_s213_audit\d\`, ni `docs/PLAN_AUDITORIA_S213.md`, ni otras carpetas `experiments\_s213_*`. Todo lo de abajo lo medí con scripts propios.
- Qué NO miré (para que mi silencio no se lea como «todo bien»): no pude reproducir los números exactos del auditor en 602 (60 y 4), 604 (7 de 8) y 608 (1,73 km, n 44) porque no veo su ventana ni su filtro; reporto lo que mide mi instrumento y digo cuánto difiere. No llamé a NASA ni bajé gránulos, así que no puedo decir qué habría dado la vía con la radiancia NRT de Cordón Caulle 2026-11-07 06:30 (SIN DATO). No corrí pytest. No audité el predicado del tablero fuera de lo que `banco_paridad.correr_node` ejecuta sobre `frontend/index.html` de la base.

## 2. Instrumento y sus dos preguntas (valen para todas las mediciones)

Instrumento: `vd_banco.py` = `scripts/banco_paridad.py` de la base ejecutado tal cual (`cargar_referencia_unificada`, `indexar_referencia` con D-9 modo SN, `cargar_nuestros` que ejecuta el predicado del tablero con node sobre `frontend/index.html`, `etiquetar`). «Publica» es la columna `pub` que sale de node (regla A97), nunca una reconstrucción mía.

1. Si lo medido estuviera roto, ¿se vería? Sí: en cada corrida el banco imprime los controles `todo_publica` (recall 1,0, pub_neg 1,0) y `nada_publica` (0,0), y la identidad del predicado `([0,1,1,1,0],[1,0])` (salida OK en `salidas/vd01_banco_30d.txt` y `salidas/vd02_banco_largo.txt`). Para el store, `vd_sim_store.py` trae un control positivo (caso D: misma alerta, debe reemplazar) y un caso que distingue base de hoy (caso C: sólo hoy lo rehúsa); ambos se comportan como deben.
2. Si el instrumento estuviera muerto, ¿se vería distinto? Sí: sin referencia el banco da `filas ref = 0` (aquí 2.707 en 30 días y 23.868 en marzo a diciembre) y sin pareo todo caería en `sin_info` (aquí 351 `pos` y 1.910 `neg_limpio` en 30 días). Un cero de mis conteos de «protegidas no publicadas» se distingue de «no medí» porque el mismo script informa publicadas (175 de 179 en 30 días).

Ventanas y denominadores (A90): «30 días» = 2026-11-06 a 2026-12-05 (3.128 records nocturnos y diurnos MODIS que el pipeline procesa; 351 `pos`; 179 protegidas con record nuestro). «Largo» = 2026-03-01 a 2026-12-05 (31.768 records; 2.305 `pos`; 590 protegidas). Los 8 tramos de calidad de la referencia que avisa `calidad_referencia_mirova.py` (A119) aplican a «largo» y no a «30 días» (la salida los lista en `salidas/vd02_banco_largo.txt`).

## 3. En una pantalla

- De los 9 hallazgos: 0 refutados por completo, 2 CONFIRMADOS (603, 606), 7 CONFIRMADOS EN PARTE. Casi todos los números del auditor los repito en orden de magnitud, pero **tres explicaciones de mecanismo están mal**: 601 y 607 atribuyen al Standard algo que hizo el reemplazo de la historia K por la vía (v1.25, 2026-11-12 21:37 UTC, commit 21ea8166b); 608 llama error de posición a lo que es la definición de distancia de MIROVA (píxel alertado más lejano).
- 605 es falso en «única»: en 30 días hay **4** protegidas no publicadas, no 1, y las otras 3 son Nevados de Chillán MODIS **diurno** (10,26; 3,46 y 8,00 MW), con el NRT también en cero. Es el hallazgo propio más grave (VD-01, gravedad 3).
- Para 601/602: el store de hoy (y el de la base, que ya trae R8FU-103) **rehúsa** el reemplazo NRT a Standard en los dos casos reales (Cordón Caulle y Láscar); sólo hoy rehúsa además el caso sintético del foco que sale del radio (R11FY-102). Pero el caso 601 real no pasó por ese camino.
- Gravedades: 601 baja de 3 a 2, 602 de 2 a 1, 604 de 2 a 1; las otras seis quedan igual; sólo el hallazgo propio VD-01 sube a 3.

## 4. Veredicto por hallazgo (orden: lo más grave primero)

Formato por hallazgo: veredicto, mi gravedad, evidencia, arreglo propuesto (sin implementar) y si es decisión de Nicolás.

### 605 | CONFIRMADO EN PARTE | gravedad propia 2 para Chaitén; la parte «única» está REFUTADA (ver VD-01, gravedad 3)

- Confirmado: Chaitén MODIS Terra 2026-11-19 02:30. MIROVA lista `ALERTA_TERMICA` CONS 1,07 MW a 3,61 km y OCR 1,0 MW a 3,65 km (`salidas/vd01_records_30d_refmirova.csv`). Nuestro record (`Chaiten.json`, granule `MOD021KM.A2026323.0230.061.2026323131906.hdf`, Standard) tiene `n_anomalous_pixels` 0, `vrp_mw` 0, `distance_class` null, margen de la celda decisiva 0,8387 (c_nti 0,004864 contra u_nti 0,0058; c_eti 0,003598 contra u_eti 0,004074): no pasa por 16 % y 12 %. El `pub` del banco es 0.
- «Sin respaldo en las otras 7 pasadas»: las otras 11 filas de MIROVA de Chaitén ese día son `RUTINA` 0 MW CONS (`vd01_records_30d_refmirova.csv`); coincide.
- Lo que NO es: no es una diferencia NRT contra Standard. La versión NRT (commit 6e073063d, 2026-11-19 05:19, `sha` de código df451760) también tiene 0 píxeles (`salidas/vd_nrt_601_607.txt`, última línea).
- Refutado: «única protegida del mes no publicada». `salidas/vd_protegidas_30d.txt` (script `vd_protegidas.py`; protegida = fila de alerta de MIROVA con VRP de 1 MW o más, lectura A) lista 4 de 179:
  - NevadosDeChillan MODIS Terra 2026-11-13 12:55, MIROVA 10,26 MW (CONS), elevación solar 36,3°.
  - Chaiten MODIS Terra 2026-11-19 02:30, 1,07 MW.
  - NevadosDeChillan MODIS Aqua 2026-11-29 21:50, 3,46 MW (CONS), elevación 23,4°.
  - NevadosDeChillan MODIS Aqua 2026-11-30 20:50, 8,00 MW (solo OCR), elevación 35,4°.
  Pudo ser que el auditor excluyera las diurnas; el banco no las excluye (el pipeline procesa MODIS diurno, `auto_audit_weekly.py::es_pasada_diurna_descartada`), así que bajo la vara del encargo son 4.
- Arreglo propuesto (Chaitén): ninguno de código; es un FN aislado de 1,07 MW (0,07 sobre el umbral) en el único pareo MODIS `pos` de Chaitén en nueve meses (0 de 1 publicado; `salidas/vd02_records_largo.csv`, filas Chaiten MODIS). Vigilarlo con el recall por sensor. No es decisión de Nicolás.

### 601 | CONFIRMADO EN PARTE | gravedad propia 2 (la del auditor: 3)

- Hechos que sostienen: Cordón Caulle VIIRS 375 NOAA-20 2026-11-07 06:30. MIROVA: `ALERTA_TERMICA` CONS 0,36 MW a 8,19 km (OCR 0,36 MW, 3,78 km) (`vd01_records_30d_refmirova.csv`). Nuestra versión NRT (commit ac90b5a16, 2026-11-07 08:28, `sha` 9da3665c) publicaba 0,339 MW con cúmulo 0,196 MW, clase `summit`, 4 píxeles, a 0,583 km del vent. La versión final del store (commit dfd4ee0ff, la base) tiene 0 píxeles y `pub` 0 (`salidas/vd_hist2_pcc_1107_0630.txt`, `vd_nrt_601_607.txt`).
- Lo que está mal: no fue el Standard. La cadena completa, por bisección de commits (`vd_hist2.py`):
  1. ac90b5a16 (07-nov 08:28Z): NRT, 0,339 MW publicado.
  2. 60ae3ce93 (07-nov 18:40Z): upgrade NRT a Standard (mismo gránulo `VJ102IMG.A2026311.0630.021.2026311130202.nc`), **0,339 MW idéntico**, mismo cúmulo. El upgrade NO borró la alerta.
  3. 21ea8166b (12-nov 21:37:26Z): el registro pasa a `processed_utc` 2026-11-10 05:21, perfil `_s172_retro_paquete`, `sha` a7a6ae36, 0 píxeles. Es el reemplazo de la serie histórica de los 11 volcanes que declara la ficha v1.25: «El 2026-11-12 a las 21:37 UTC se reemplazó la serie publicada de los 11 volcanes principales» (`docs/FICHA_SDA_VRP_CHILE.md` l. 185 en e956bd923, TEXTO), por la vía «código MIROVA» (K era el detector hasta el corte de VIIRS 375: 2026-11-11 13:09 UTC). Aprobado por Nicolás según esa misma fila.
  El código de detección de `pipeline/` es idéntico entre 9e24be0e (el de la versión 60ae3ce93) y a7a6ae36 (`git diff --stat 9e24be0e a7a6ae36 -- pipeline` vacío): lo que cambió es el detector en uso (K en la serie vieja, la vía en la retro), no NRT contra Standard.
- La parte física: la vía, sobre el mismo gránulo Standard, no alerta la celda decisiva por 4 %: `c_nti` 0,007006 sobre `u_nti` 0,003 pasa, pero `c_eti` 0,002875 contra `u_eti` 0,003 no (margen 0,958; `Standard final`, `diag_codigo_mirova.s1.celda_decisiva`). MIROVA sí alertó (0,36 MW, distinto de 0,339 por 6 %). No puedo decir si la radiancia NRT habría pasado: SIN DATO (sin NASA).
- ¿Hoy volvería a pasar? Medido con `vd_sim_store.py` (ejecuta `append_record` real de `pipeline/store.py` en dos árboles aislados en D:, con los records reales de git):
  - Caso A (Cordón Caulle 06:30, NRT 0,339 MW y Standard sin alerta): REHUSADO en la base y en hoy, el NRT queda (`salidas/vd_sim_store_base.txt`, `vd_sim_store_hoy.txt`).
  - Ojo con el encargo: R8FU-103 **ya está en la base** (`pipeline/store.py` l. 744 a 763 en e956bd923, commit 3de68187a del 2026-12-03). Sólo R11FY-102 (commit 5c6d0fd7f, 2026-12-06) es posterior.
  - Pero el camino real de 601 no fue `append_record` por upgrade. Fue el reemplazo de historia con la retro (`reproc-historia-via.yml`, `experiments/_historia_34/aplicar_historia_34.py` para los 34). Ese camino no pasa por R8FU-103 y sigue abierto, por diseño, para cualquier reemplazo de historia futuro (A45 más aprobación).
- Arreglo propuesto: antes de cada reemplazo de historia, un inventario obligatorio de alertas que desaparecen (K publicado contra vía, cruzado con alertas de MIROVA de la tabla), con la lista al operador. Para el 11-nov ya hecho el reemplazo: correr ese inventario hoy sobre la retro de los 11 (la mayor parte está acotada: recall de VIIRS 375 de 216 de 236 protegidas en el período largo, las 20 que faltan son filas sólo OCR, ver 609). Decisión de Nicolás: sí, porque reabrir o restaurar historia cambia lo publicado.

### 602 | CONFIRMADO EN PARTE | gravedad propia 1 (la del auditor: 2)

- Cierto en el mecanismo: el banco lee el record guardado (Standard tras el upgrade) y MIROVA publica desde el NRT. Evidencia: `store.py` l. 745 «MIROVA publica cada pasada desde el NRT y no la recalcula con el Standard» (TEXTO, base y hoy) y la nota de memoria `reference_s202_cmr_congelado_lance_carpetas.md` (MIROVA lee las carpetas NRT de LANCE).
- Números: no reproduzco «4 de 60». Con mi instrumento: ventana de 30 días, 9 negativos limpios publicados, y sólo **1** existe únicamente en el Standard: Láscar MODIS Aqua 2026-11-08 08:00, NRT 0 contra Standard 0,246 MW (commit 4323fd090 contra el final; `vd_nrt_overpub93.txt`). Es exactamente el caso que R8FU-103 describe. Ventana larga (marzo a diciembre): 93 negativos limpios publicados; 29 no publicaban en la versión anterior, pero **28 de esas 29 son «Standard de la serie K sustituido por la retro de la vía»**, no NRT contra Standard; sólo 1 es upgrade (el mismo de Láscar). Los otros 64 publicaban igual en ambas versiones.
- Hoy: caso B real (Láscar) REHUSADO en base y en hoy (`vd_sim_store_*.txt`). Por tanto este tipo de sobrepublicación sólo-Standard no se repite con el store vigente.
- Arreglo propuesto: ninguno al store; en el banco, una columna `version_nrt_publica` (leída de `standard_alternativo` o del historial) para no confundir K contra vía con NRT contra Standard. No es decisión de Nicolás (instrumento).

### 603 | CONFIRMADO | gravedad propia 2

- Reproduzco los dos números: sobre 3.961 pasadas con `distance_class` y posición (marzo a diciembre), **14** cambian de lado si el punto se mide desde el centro de MIROVA (`mirova_center_*` de `volcanoes.yaml`) en vez del vent; **6** de ellas tienen distancia de la tabla (CONS) (`salidas/vd_603_largo.txt`, `vd_603.py`). De las 7 que tienen lado de MIROVA (`pos` o `far_ref`), el origen centro coincide con MIROVA en 7 y el origen vent en 0; entre las 6 con tabla, 6 de 6.
- Por volcán: Tupungatito 6, Cordón Caulle 5, Planchón-Peteroa 2, Láscar 1. Efecto: 4 publicadas que MIROVA llama lejanas (0,897; 3,105; 0,235; 0,513 MW) y 3 no publicadas que MIROVA llama de cráter (0,337; 0,087; 0,45 MW).
- Verificado que el vent es el origen también en la vía: `pipeline/mirova_v750_codigo.py` l. 899 a 905 (TEXTO): el comentario de `procesar_grilla` dice que la distancia se mide desde el cráter como lo hace producción con `get_detection_anchor`; `pipeline/geo_utils.py` l. 53 a 71 (ancla = vent, decisión S98).
- Matiz: la `Distancia_km` de MIROVA es la del píxel alertado más lejano (ver 608), no la de nuestro punto pico; parte de los 7 de 7 puede venir de eso. Con n tan chico no separo las dos causas.
- Arreglo propuesto: medir `distance_class` desde el centro de MIROVA con la misma convención de «píxel más lejano» sólo para la clase (no para el VRP). Toca `pipeline/` (A45) y cambia qué se publica: decisión de Nicolás (misma familia que D11, cara posición, que ya es suya).

### 604 | CONFIRMADO EN PARTE | gravedad propia 1 (la del auditor: 2)

- Reproduzco el patrón, no el 7 de 8: en 30 días hay 9 negativos limpios publicados, 7 en VIIRS 375, y 6 de esos 7 son alertas crudas de 0,05 MW o menos en la tabla de MIROVA (0,04; 0,02; 0,05; 0,04; 0,02; 0,05) que D-9 reescribe a RUTINA (`salidas/vd_604_30d.txt`, `vd_604.py`). En marzo a diciembre: 56 de 74. Desde el encendido de la vía en VIIRS 375 (2026-11-11 13:09 UTC): 4 de 4.
- Es cierto que la regla D-9 es sólo del lado de la referencia: `scripts/clase_mirova.py` l. 107 a 111 (`UMBRAL_MINIMA_MW = 0.05`, `MODO_MINIMAS = "SN"`) y `frontend/index.html` l. 1773 a 1787 (la etiqueta «MIROVA confirmó» la aplica, nuestra publicación no tiene piso). El tablero publica 0,019 MW como «Muy Bajo».
- Por qué bajo la gravedad: la tabla de MIROVA SÍ lista esas pasadas como ALERTA (sólo su banner de imagen dice NONE), así que publicar es ser literal con la tabla. No es un defecto de detección sino una asimetría de lectura declarada (D-9, S175 decisión 7).
- Arreglo propuesto: rotular en la tarjeta «bajo el piso de MIROVA (≤0,05 MW)» para VIIRS 375 en lugar de suprimir; o, si se prefiere, un piso de publicación igual a `MIROVA_MINIMA_MW`. Decisión de Nicolás (cambia lo publicado; D-9 es suya).

### 606 | CONFIRMADO | gravedad propia 1

- Reproduzco el patrón con nuestros propios records: en marzo a diciembre, 3.227 pasadas publicadas, 36 sin fila de MIROVA a ±120 s pero con una fila `RUTINA` 0 MW CONS a 300 a 722 s (`salidas/vd_606_largo.txt`, `vd_606.py`). Las tres grandes: NdC MODIS Terra 2026-10-27 02:20 (24,8 MW, vecino −300 s), NdC VIIRS 2026-11-14 06:36 (25,3 MW en 375; 26,5 en 750, vecino +362 s) y NdC 2026-11-23 06:24 (22,9 y 31,1 MW, vecino +361 s).
- Mecanismo comprobado, no supuesto: el vecino que MIROVA lista con 0 MW existe en nuestros records como escena `escena_invalida` con `celdas_sin_dato` 9.309 y 10.441 (contra 6.927 y 6.417 en la escena completa) y `vrp_mw` 0: NdC 11-14 06:42 y 11-23 06:30 (JSON de la base). Es decir, la lista de MIROVA tiene el gránulo semivacío y no la escena que sí tiene el calor. Los 25 MW de Nevados de Chillán son coherentes con las otras pasadas del mismo volcán esos días (por ejemplo el 2026-11-07 la tabla de MIROVA trae 8,5 a 24,8 MW en 05:30 y 04:48).
- Es un FN de MIROVA, no nuestro; el banco lo manda a `sin_info` (fuera de todo denominador), así que no mueve ninguna métrica.
- Arreglo propuesto: ninguno. Opcional: marcar «sin pareo, vecino semivacío» en la tarjeta de comparación. No es decisión de Nicolás.

### 607 | CONFIRMADO en el hecho, REFUTADO en el mecanismo | gravedad propia 1

- Nevados de Chillán VIIRS NOAA-20 2026-11-07 06:24: NRT 10,954 MW (5 píxeles, commit f8488ed1d). El upgrade a Standard (e4ad84f25, 07-nov 18:51) deja **10,954 MW idéntico**. En 21ea8166b (12-nov 21:37, retro de la vía) pasa a 27,211 MW con 18 píxeles: ×2,48. En VIIRS 750: 10,968 contra 32,231 MW, ×2,94 (`salidas/vd_hist2_ndc_1107_0624_v375.txt`, `..._v750.txt`). No «triplicó» en 375 y no fue el Standard.
- Causa: la vía suma todos los píxeles alertados (como MIROVA, D32); K publicaba el cúmulo principal. Es el cambio de método declarado en la ficha v1.25. MIROVA no tiene fila para esa pasada (ver 606), así que no hay vara externa.
- Arreglo propuesto: ninguno. No es decisión de Nicolás (ya la aprobó en v1.25).

### 608 | CONFIRMADO EN PARTE; REFUTADO como error de posición | gravedad propia 1

- El orden de magnitud sale: NdC MODIS, diferencia (nuestra distancia desde el centro de MIROVA menos la `Distancia_km` de la tabla) con mediana −1,44 km (n 51, 30 días) y −1,39 km (n 81, marzo a diciembre); el auditor da 1,73 km, n 44: no lo reproduzco (`salidas/vd_608_*.txt`, `vd_608.py`). Control: Láscar MODIS −0,20 km (n 79).
- Explicación medida: la `Distancia_km` de MIROVA es la del píxel alertado más lejano (nuestro propio código lo documenta: `pipeline/store.py` l. 652 a 653 en la base, TEXTO: «centre of the furthermost alerted pixel», que cita el paper en sus líneas 510 a 513; yo no releí el paper). Si mido igual (máximo de la distancia de nuestros píxeles alertados desde el centro de MIROVA), la mediana de la diferencia contra la tabla es **−0,17 km** y 78 de 81 pasadas quedan a 1 km o menos; con nuestro `final_hotspot` sólo 26 de 81 (`salidas/vd_608b.txt`, `vd_608b.py`). Control Láscar: +0,05 km y 79 de 79 con la definición del píxel más lejano. La tabla de MIROVA para NdC MODIS sólo toma los valores 1,0; 1,41; 2,0; 2,24; 2,83; 3,16 km (distancias entre centros de píxel de 1 km), y nuestro punto pico está a 0,35 a 0,58 km del centro.
- No afecta qué se publica: `inner_radius_km` de NdC es 5 km y todos están muy adentro.
- Arreglo propuesto: documentar que la comparación de radios debe usar el píxel más lejano (la tabla de la sección 7); el campo `hotspot_dist_km_furthest` existe en `store.py` pero salió `None` en los records que miré (flag `ENABLE_SUM_VRP_REPORTING` apagado). No es decisión de Nicolás.

### 609 | CONFIRMADO EN PARTE | gravedad propia 1

- Reproduzco 20 de 21: de las protegidas no publicadas de marzo a diciembre, 21 son filas sólo OCR; 20 tienen `distance_class` `far` y cúmulo propio con el mismo VRP que MIROVA (cociente nuestro/MIROVA entre 0,78 y 1,15, mediana 1,00; 20 de 20 dentro de ±25 %; 14 de 20 dentro de ±5 %), a 9,2 a 29,2 km del centro de MIROVA, mientras el OCR dice 0,8 a 5,7 km. La 21ª es NdC MODIS 2026-11-30 (la de 8 MW de 605) (`salidas/vd_protegidas_largo.txt`).
- Por qué probablemente son defectos de la referencia: 15 de las 20 son Suomi NPP anteriores al 2026-10-09, donde `scripts/calidad_referencia_mirova.py` l. 34 a 36 (TEXTO) dice que «la distancia y la clase pueden ser de OTRA pasada»; 10 son anteriores al 2026-06-13 (OCR sin medir distancia o mal calibrado).
- Lo que no calza con el título: el universo de protegidas no publicadas en esa ventana es **24**, no 21 (las otras 3 tienen fila CONS: NdC 11-13 de 10,26 MW, NdC 11-29 de 3,46 MW, Chaitén de 1,07 MW). Las 4 que no son «calor lejano OCR» son las 4 MODIS de 605.
- Arreglo propuesto: en el banco, un estrato aparte para filas sólo OCR de Suomi NPP anteriores al 2026-10-09 y OCR anterior al 2026-06-13 (regla A119), de modo que «protegida» no las cuente sin aviso. Decisión de Nicolás: sólo si cambia la lectura A (D-4); como estrato informativo no.

## 5. Hallazgos propios (ID VD-01 en adelante)

### VD-01 | TÍTULO: Nevados de Chillán MODIS diurno no publica 3 alertas protegidas de MIROVA (10,26; 3,46 y 8,00 MW); el recall protegido diurno es 11 de 14 contra 40 de 41 de noche

- ARCHIVO:LÍNEA / SCRIPT:SALIDA: `vd_protegidas.py`, `salidas/vd_protegidas_30d.txt`; `vd_dia_modis.py`, `salidas/vd_dia_modis_30d.txt` y `vd_dia_modis_largo.txt`; records en `data/mirova_equivalent/NevadosDeChillan.json` (e956bd923).
- QUÉ PASA: de día el calor de Nevados de Chillán queda sobre los umbrales de la vía (la celda decisiva de cada pasada falla por margen 0,97; 0,91 y 0,88, con `dayflag` 1 y ángulo solar cenital de 50 a 69°), y MIROVA sí lista 3,5 a 10 MW. El NRT de las dos pasadas vivas (29 y 30 de noviembre) también dio 0 píxeles: no es un asunto NRT contra Standard. La del 13 de noviembre apareció por primera vez el 30 de noviembre (`first_processed_utc` 2026-11-30T02:31): en vivo no existía.
- CÓMO SE VE EN EL DASHBOARD: el operador ve «Sin anomalía» en esas pasadas diurnas cuando MIROVA marca 3 a 10 MW; las pasadas nocturnas del mismo volcán compensan.
- CÓMO REPRODUCIRLO: ver sección 7, `vd_banco.py 2026-11-06 2026-12-05 salidas/vd01_records_30d.csv` y luego `vd_protegidas.py salidas/vd01_records_30d.csv` y `vd_dia_modis.py salidas/vd01_records_30d.csv`.
- CONFIANZA: CONFIRMADO (tres pasadas, NRT y Standard medidos). Causa de fondo (umbral diurno de la vía contra el del `.m`): SOSPECHA.
- GRAVEDAD 3: es el único caso del mes donde MIROVA ve más de 10 MW en un volcán con erupción en curso y nosotros no lo publicamos. Atenúa: MODIS diurno es un régimen nuevo (451 de 749 records diurnos de noviembre aparecieron más de 48 h tarde; ver SEGUIMIENTOS) y las pasadas nocturnas del volcán sí publican.
- Arreglo propuesto: medir el recall MODIS diurno completo contra la tabla (14 protegidas en 30 días, 15 en marzo a diciembre: muestra mínima) y revisar el umbral diurno de la vía en MODIS contra el `.m` de MIROVA (D36 dice que MODIS hereda de 750 sin medirlo aparte). Decisión de Nicolás: sí, toca `pipeline/` y la regla «MIR sólo nocturno».

## 6. SEGUIMIENTOS (fuera de mi eje; archivo:línea y confianza)

- S-01 (CONFIRMADO). El encargo dice que R8FU-103 es posterior a la base; no lo es: está en `pipeline/store.py` l. 744 a 763 de e956bd923 (commit 3de68187a, 2026-12-03). Sólo R11FY-102 es posterior (5c6d0fd7f, 2026-12-06; `store.py` de hoy l. 751 a 774 y `_publica_en_crater` l. 806 a 820).
- S-02 (CONFIRMADO). 451 de 749 records MODIS diurnos de 2026-11-01 a 12-05 (60 %) tienen `first_processed_utc` más de 48 h después de la pasada; aparecieron en bloques los 2026-11-22 (90 y 23) y 11-30 (336) (`salidas/vd_tardios.txt`, `vd_tardios.py`). En vivo, el operador no tuvo MODIS diurno de la primera quincena de noviembre. Por qué importa: cualquier recall diurno del banco mide el reproceso, no lo que se vio en vivo.
- S-03 (CONFIRMADO, de la simulación). `append_record` vuelve a normalizar `vrp_mw` al valor del cúmulo cuando se le entrega un record ya guardado de K (el control D guardó 0,196 con entrada 0,3424). No afecta la decisión rehusar o aceptar; sólo lo anoto para quien reuse el store como instrumento (`salidas/vd_sim_store_hoy.txt`).
- S-04 (CONFIRMADO). Chaitén MODIS tiene un solo pareo `pos` en nueve meses (`vd02_records_largo.csv`): cualquier recall MODIS de Chaitén es 0 de 1 o 1 de 1; no usarlo como estadística.
- S-05 (SOSPECHA). `scripts/banco_paridad.py::indexar_referencia` descarta pasadas diurnas con `es_pasada_diurna_descartada`, que depende del instante de inicio del MODIS diurno calculado desde los datos (`inicio_dia_modis`, l. 397 a 422 de `auto_audit_weekly.py`): un reproceso diurno que se suma tarde adelanta ese inicio y cambia el denominador de MODIS sin cambiar ningún código. No lo medí.

## 7. VERIFICADO LIMPIO, SIN DATO y FUERA DE ALCANCE

VERIFICADO LIMPIO (con el comando y contra qué vara):
- Que mi extracción de la base es la base: `sha256sum` de `latest_consolidado.csv` y `registro_vrp_ocr.csv` en `vd\base\` iguala los del encargo. (Un primer `git archive` con `core.autocrlf=true` los dejaba en CRLF y con otro sha; lo rehice con `-c core.autocrlf=false`.)
- Que el predicado del tablero ejecutado es el de la base: identidad `([0,1,1,1,0],[1,0])` OK en las tres corridas del banco.
- Que el store de hoy rehúsa los dos casos reales y el control positivo reemplaza: `python vd_sim_store.py base` y `python vd_sim_store.py hoy` (resumen al final de cada salida).

SIN DATO:
- Qué habría dado la vía con la radiancia NRT de Cordón Caulle 2026-11-07 06:30 (no se bajan gránulos).
- «4 de 60» (602), «7 de 8» (604), 1,73 km n 44 (608): no tengo la ventana ni el filtro del auditor; mis cifras y sus ventanas están arriba.
- Si K (la serie vieja) habría perdido más alertas en otros casos al pasar a la retro: no hice el inventario completo K contra vía (sólo los 2 casos y las 29 sobrepublicaciones).

FUERA DE ALCANCE: reescribir o arreglar nada; el predicado del tablero fuera de `banco_paridad.correr_node`; los 34 volcanes de la sombra.

### Comandos exactos de reproducción (todos con salida en `salidas\`)

```
# 0) base extraída, byte exacta
cd "C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
mkdir -p D:/vrp-trabajo/temporales/s213-audit/vd/base
git -c core.autocrlf=false archive e956bd923 scripts pipeline frontend volcanoes.yaml latest_consolidado.csv data/mirova_equivalent data/mirova_reference config | tar -x -C D:/vrp-trabajo/temporales/s213-audit/vd/base
# 1) banco 30 días y largo (cada uno escribe su CSV de records y su CSV de la referencia a +-ventana)
cd "C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile/experiments/_s213_audit/vd"
PYTHONIOENCODING=utf-8 python vd_banco.py 2026-11-06 2026-12-05 salidas/vd01_records_30d.csv
PYTHONIOENCODING=utf-8 python vd_banco.py 2026-03-01 2026-12-05 salidas/vd02_records_largo.csv
# 2) por hallazgo
python vd_protegidas.py salidas/vd01_records_30d.csv            # 605, 609
python vd_protegidas.py salidas/vd02_records_largo.csv          # 609
python vd_dia_modis.py salidas/vd01_records_30d.csv             # VD-01
python vd_603.py salidas/vd02_records_largo.csv                 # 603
python vd_604.py salidas/vd01_records_30d.csv 2026-11-06 2026-12-05   # 604
python vd_606.py salidas/vd02_records_largo.csv 900             # 606
python vd_608.py salidas/vd02_records_largo.csv                 # 608
python vd_hist2.py PuyehueCordonCaulle "2026-11-07 06:30" VIIRS_NOAA20          # 601
python vd_hist2.py NevadosDeChillan "2026-11-07 06:24" VIIRS_NOAA20             # 607 (y VIIRS_NOAA20_750)
python vd_nrt.py salidas/vd_casos_overpub93.csv salidas/vd_nrt_overpub93.csv    # 602 (93 casos, tarda varios minutos)
python vd_sim_store.py base ; python vd_sim_store.py hoy          # requiere D:\...\vd\sim_base y sim_hoy (pipeline de e956bd923 y de origin/main) y los JSON de git (ver el script)
python vd_tardios.py                                             # S-02
python vd_608b.py                                                # 608, definicion de distancia de MIROVA (pixel mas lejano)
```
