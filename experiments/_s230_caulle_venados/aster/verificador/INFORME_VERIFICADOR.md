# Verificador independiente del PR #1391 (partes ASTER y Sentinel-2)

* Hora del servidor al cerrar: lunes 2026-12-21 04:19 UTC (`date -u`). Caminos de error escritos y sellados a las 04:04 UTC
  (`caminos.md`, sha256 `7e9eea6d391a361f...`, en `caminos.sha256.txt`) antes de leer resultados e informes.
* Modelo: Claude Sonnet 5.5, contexto limpio, código propio en `D:\vrp-trabajo\temporales\s231\caulle_aster\verificador_pr\`
  (`v_aster.py`, `v_geo.py`, `v_ctrl.py`, `v_s2.py`, `v_s2b.py`; salida `mi_aster_pcc.csv`). Python con `-I`.
* Objeto: rama `s231-caulle-venados`, worktree `C:\vrp-trabajo\worktrees\caulle-venados-pr`, 2 commits sobre origin/main
  (530014c63 preregistro ASTER, 7015788f5 todo lo demás).
* NO miré: la parte VIIRS (sólo que INFORME.md no contradiga a los otros informes); la figura `fig_aster_zonas.png` ni los
  mosaicos de Sentinel-2; las 5 escenas de Villarrica que no cubren el cráter; el estado de CI del PR (sólo vi que
  `mergeStateStatus` es UNSTABLE); el texto de la ficha de CMR (apagado de ASTER el 2026-01-16) ni el inventario de Landsat
  (273 escenas diurnas); el DEM; la sensibilidad de ASTER a una fumarola real.
* Dos precisiones sobre mi propio trabajo: mi primera corrida usó una sola zona UTM (32718) para todas las escenas y dio
  falsas discrepancias; las escenas vienen en 32718 y 32719 y el estudio las maneja bien (las discrepancias desaparecieron al
  leer el CRS de cada escena). Mi comparación de ΔT usa mi propia máscara de agua desde `insumos\PuyehueCordonCaulle.geojson`
  y las reglas geométricas del preregistro; para los controles reconstruí la malla desde la descripción de `comun.py`.

## En una pantalla

1. Los números de ASTER se reproducen desde los GeoTIFF crudos: 53 ΔT máximos (5 zonas, escenas de Cordón Caulle) con
   diferencia mediana 0,0 K y máxima 0,1 K; el P95 de los 119 controles de Los Venados coincide en 3 de 4 escenas
   (5,01, 4,21, 5,31) y difiere 0,09 K en la cuarta (5,12 contra 5,21); la geolocalización es correcta (lago de lava de
   Villarrica a 0,04 a 0,38 km del píxel más caliente con la afín completa; 3,0 a 3,9 km sin los términos de giro).
2. Sentinel-2: las reglas NHI coinciden con el código GEE de NHI v1.5; recalculé las clases en los 339 recortes y en los 2 de
   Villarrica: 0 diferencias, 0 píxeles NHI en Cordón Caulle, 6 y 2 en Villarrica; `zonas.csv` suma 0 en las tres columnas NHI.
3. **Hallazgo principal (gravedad 3):** el preregistro dice que si el control positivo (a) falla «no se informa ningún
   veredicto»; falla por su letra (8 de 16 no es mayoría, lo reproduje), el informe lo admite en un párrafo, pero el rótulo
   «con control positivo al límite» no llega al texto para comunicar, a «En una pantalla», a LEEME.md ni a la descripción del PR,
   que dice «al límite» donde el informe dice «falla».
4. Sobreafirmaciones menores: «los cuatro campos muestran un foco de 1 a 3 píxeles» (Trahuilco no lo sostiene: 4 de 11,
   mediana de exceso sobre el P95 de controles -0,7 K), «6 de ellas, unos 6 °C» (mezcla poblaciones: en las 6 la mediana es
   8,5 K), y la QA 48 descrita como «píxeles más fríos» cuando en el lago de Villarrica marca el píxel de 370 K.
5. La conclusión de fondo resiste: con un nulo calibrado por pares de controles fijos (mi cálculo), Las Sopas y El Azufral
   superan a Los Venados (posiciones 99,4 % y 98,6 % del nulo) y Los Venados supera a todos los controles; el cambio post hoc
   (`orden_aster.py`) está declarado y el preregistro de ASTER es el primer commit y no cambió.

Informe: `D:\vrp-trabajo\temporales\s231\caulle_aster\verificador_pr\INFORME_VERIFICADOR.md`.

## Hallazgos

### H1. El control positivo falla por la letra del preregistro y el rótulo no acompaña a los veredictos (gravedad 3, confianza alta)
* Dónde: `aster\PREREGISTRO_ASTER.md:48-49` («Si (a) falla, el método no ve calor y no se informa ningún veredicto»);
  `aster\INFORME_ASTER.md:95-100` (lo admite: «por la letra del preregistro, falla. Se informa igual … Rótulo de los
  veredictos de arriba: «con control positivo al límite»»); pero ese rótulo no aparece en `INFORME_ASTER.md:9-23` («En una
  pantalla» 1 a 3), `:27-36` (texto para comunicar), `:66-72` (tabla), `INFORME.md:223-226` (Decisiones), `LEEME.md:14-16`
  ni en la descripción del PR («quedó al límite de su regla (8 de 16)», que suaviza «falla»).
* Reproducción: 19 escenas de Villarrica en `salida\aster_discos.csv` (tipo `area`, clave `villarrica`); 16 con `util=True`;
  ΔT máx sobre el P95 de sus controles en 8 (2024-01-11, 01-16, 01-28, 02-14, 02-26, 04-12, 05-11, 05-16), con ΔT máx de
  +3,6 a +105,1 K. Coincide con el informe.
* Por qué importa: quien lea sólo el texto para comunicar o el PR recibe «sí aparece un foco» sin saber que la prueba de que el
  método ve calor no se cumplió como se escribió. El informe lo dice honestamente en su sección Controles; el problema es
  dónde NO lo dice. La explicación de por qué falla (lago bajo, costra, nieve) está marcada «no se verificó», bien.
* Sugerencia: llevar el rótulo al texto para comunicar y a la descripción del PR, y escribir «falla por la letra» en vez de
  «al límite» donde corresponda.

### H2. «Los cuatro campos muestran un foco de 1 a 3 píxeles» no se sostiene para Trahuilco; el «una de cada veinte» subestima (gravedad 2 a 3, confianza alta)
* Dónde: `LEEME.md:14` y descripción del PR (mismo texto); `INFORME_ASTER.md:74-75` y tabla `:66-72`.
* Datos (recalculados desde `aster_discos.csv`): Trahuilco, 11 escenas utilizables, sobre el P95 de controles en 4 (2 por ΔT
  medio), mediana de ΔT máx +2,6 K, mediana del exceso sobre el P95 -0,7 K (el propio informe lo da en `:85`); en mi
  nulo con controles fijos su exceso mediano (+1,5 K) queda sobre el 92 % de los controles, no sobre el 95 %. La regla 2 da
  «SE VE» a las cinco zonas, incluida Trahuilco con 4/11 = 36 % contra el umbral de un tercio: la regla no discrimina.
* «Por azar se espera una de cada veinte» vale para una prueba por escena; la regla cuenta ΔT medio O máximo (dos pruebas,
  ~0,0975 por escena si fueran independientes). Con eso P(≥4 de 11) = 0,017 y no 0,0016; y las escenas de un mismo sitio no son
  independientes (desvíos persistentes, lo que el propio INFORME.md:145-147 aprendió con el placebo de VIIRS). No cambia el
  veredicto de Los Venados (6 de 10: P ≈ 0,0001 aun con 0,0975), sí el de Trahuilco.
* Cómo reproducir: `v_ctrl.py` y el bloque de decisión sobre `salida\aster_discos.csv` (ver «Verificado limpio»).

### H3. La QA 48 está descrita como «más fría» y en el lago de Villarrica marca el píxel más caliente (gravedad 2, confianza alta)
* Dónde: `INFORME_ASTER.md:56-58` («48, 176 y 192 marcan pocos píxeles más fríos (probable nube o dudosos). Se usa sólo QA 0»);
  `aster\codigo\medir_aster.py:41` (`bueno = (q == 0) & (a > 2000)`).
* Qué pasa: en Cordón Caulle los píxeles con QA 48 y 176 son 20,0 y 13,9 K más fríos que la mediana de su escena (mediana
  sobre escenas con más de 20 píxeles), coherente con el informe. Pero en el lago de Villarrica el máximo del disco de 1 km
  tiene QA 48 en 2024-01-11 (370,2 K, contra 287,0 K con sólo QA 0) y 2024-01-16 (346,6 K contra 301,2 K). El control positivo
  descarta el píxel del lago en esas dos escenas: su ΔT queda en +5,9 y +25,3 K (informe) y habría sido del orden de +60 a +90 K
  (mi estimación con la mediana de un anillo de 5 a 10 km, no con el anillo del estudio).
* Efecto: el conteo 8 de 16 no cambia (esas dos ya estaban sobre el P95; en las demás escenas el máximo tiene QA 0); en los
  discos de Cordón Caulle no hay ningún píxel con QA distinto de 0 y de relleno, así que sus resultados no cambian. El significado
  de los bits 48/176/128/192 no está en los manuales que trae el repo (SIN DATO).

### H4. «Los Venados sale en 6 de 10 escenas, unos 6 °C» mezcla dos poblaciones (gravedad 2, confianza alta)
* Dónde: texto para comunicar, `INFORME_ASTER.md:29-31` («sí aparece un foco caliente … en 6 de ellas, unos 6 °C sobre su
  entorno»); `:11` («mediana de +6,0 K»).
* Datos: los +6,0 K son la mediana de ΔT máx en las 10 escenas utilizables, incluidas las 4 en que NO supera el P95. En las 6
  que sí lo superan, ΔT máx es 8,8; 9,5; 6,2; 5,8; 8,1 y 11,3 K (mediana 8,5 K), y el P95 de los controles va de 3,4 a 5,3 K:
  dos de las seis (6,2 y 5,8 K) están apenas sobre el P95. Además, 2024-03-02 (sin focos en ninguna zona, «probable nube fina»)
  cuenta como escena utilizable de Los Venados.
* Magnitud pequeña a la vista: la precisión relativa de AST_08 que cita el informe es 0,3 K, pero la absoluta es de 1 a 4 K
  (manual); un exceso de 5 a 6 K sobre el entorno es del orden de lo que da el relieve y el calor residual del día (tomas entre
  22:20 y 00:20 hora local, 2 a 5 horas después de la puesta de sol). El informe lo reconoce en parte (`:61-62`), pero el texto
  para comunicar no.

### H5. «El cráter es lo más caliente del sistema» se apoya en una comparación que la regla 3 no cubría (gravedad 1 a 2, confianza media)
* Dónde: `INFORME_ASTER.md:16-17`, texto para comunicar `:32`, PR. La regla 3 preregistrada sólo ordena los cuatro campos
  (sin el cráter). El cráter sobre el P95: 10 de 10 y de +7,7 a +36,4 K sobre su entorno (reproducido), pero en 2 escenas su exceso
  sobre el P95 de controles es sólo +0,5 y +2,6 K (2025-10-13 y 2024-10-02). La afirmación es razonable (mediana +24 K contra
  +9,9 K del siguiente) pero es una extensión no preregistrada ni declarada como post hoc.

### H6. Menores (gravedad 1)
* `INFORME_ASTER.md:52`: «36 gránulos» (y `PREREGISTRO_ASTER.md:20`: «36 gránulos, unos 60 MB»); en disco hay 35 tomas
  (16 de Cordón Caulle + 19 de Villarrica; los dos duplicados 2025-06-28 y 2025-07-13 se resuelven con el reproceso) y 29 MB
  (`du`). El preregistro era una estimación antes de bajar; el informe repite el 36.
* `INFORME.md:191-192`: «en estos dos años no hubo superficie incandescente expuesta» en el cráter: lo observado es que el NHI
  no marcó nada en las 130 tomas diurnas despejadas del cráter (de 339); «no se vio en las tomas despejadas» es lo que los datos dicen.
* Conteos de «escenas despejadas» distintos según el archivo: `zonas.csv` 130/163/152/156/135 (los del informe, reproducidos)
  y `margen_salida.txt` 123/149/113/113/98 (otra definición). El informe cita sólo el primero.
* `aster\PREREGISTRO_ASTER.sha256.txt:1` guarda una ruta local fuera del repo
  (`/c/vrp-trabajo/temporales/s231/caulle_seguimiento/PREREGISTRO_ASTER.md`); el hash coincide con el archivo commiteado.
* El PR figura `mergeStateStatus = UNSTABLE` a las 04:09 UTC (no investigado).

## VERIFICADO LIMPIO (contra qué vara)

**ASTER**
* Factor y relleno (vara: datos). SKT uint16, escala 1,0 en el archivo; con 0,1 K el lago de lava marca 341,9 a 376,2 K y los
  anillos de Cordón Caulle 260 a 285 K; con otro factor decimal no hay temperaturas posibles. QA 144 ⊂ DN 2000: 2.980.567 píxeles
  QA 144, todos con DN 2000; hay 92 píxeles más con DN 2000 y QA 48 o 128 (el estudio los excluye con `a > 2000`). El manual no
  da el factor (el informe lo dice); la coherencia es indirecta (SIN DATO documental).
* Geolocalización (vara: lago de lava de Villarrica -39,4204, -71,9398; CRS de cada escena y afín completa con giro de 8 a 13°;
  `v_geo.py` y la variante con CRS por escena). Distancia del máximo a 4 km del cráter, con la afín completa: 2024-01-28 0,16 km
  (356,5 K), 02-14 0,26 km (376,2 K), 02-26 0,09 km (341,9 K), 04-12 0,04 km (321,0 K), 05-11 0,38 km (331,0 K), 01-11 0,34 km y
  01-16 0,34 km (con QA 0 sólo; 370,2 y 346,6 K con QA 48 a ~0,25 km). Sin los términos de giro el máximo cae a 3,0 a 3,9 km o a
  píxeles sin relación. El desplazamiento máximo sin giro (20,37 m × 700 filas = 14,3 km) coincide con el «hasta 14 km».
* ΔT máx (vara: mi propio cálculo desde los crudos): 16 escenas × 5 zonas; 53 pares comparables con `aster_discos.csv`;
  diferencia mediana 0,0 K, máxima 0,1 K (con margen de 0,75 km alrededor del calor conocido; con margen 0 la diferencia llega a
  1,7 K en Las Sopas, así que ese margen del preregistro importa y está bien aplicado). Las 9 diferencias de «utilizable» se deben
  todas a fracción buena del anillo < 90 % (0,456 a 0,849). Tres escenas comparadas a mano: 2024-01-04 (cráter 27,0 contra 26,9;
  Azufral 14,0 contra 13,8; Sopas 14,3 contra 13,35; Venados 9,0 contra 8,8; Trahuilco 2,1 contra 2,2), 2025-10-13 (7,8/7,7;
  6,3/6,3; 4,7/5,0; 3,7/3,6; 3,9/3,9) y 2025-06-28 (22,1/22,1; 9,3/9,2; 10,5/9,0; 6,2/6,2; 4,5/4,5), mío contra estudio (las
  diferencias en Sopas vienen del margen de calor conocido que usé en la primera pasada; con 0,75 km coinciden).
* Controles (vara: malla de 1 km a ≤12 km, calor conocido + 1,5 km, sin agua): 119 controles de 0,6 km (el estudio, 119); P95 de
  ΔT máx de los controles en 2024-01-04 5,01 (estudio 5,01), 2025-12-07 4,21 (4,21), 2025-06-28 5,31 (5,31), 2024-07-06 5,12 (5,21).
* Tablas de decisión (vara: `aster_discos.csv` y las reglas del preregistro, recomputadas): utilizables 10/10/12/10/11; sobre
  el P95 (medio o máx) 10/9/9/6/4; medianas de ΔT máx 24,05/9,9/9,1/6,0/2,6; ΔT medio >0 en 7 escenas del cráter; mayor ΔT medio
  en las 10 escenas comunes: Trahuilco 7, Azufral 3, Venados 0; mayor exceso sobre el P95: Sopas 5, Azufral 4, Trahuilco 1,
  Venados 0; medianas +5,07/+4,41/+0,74/-0,67. Todo coincide con el informe.
* Control positivo de Villarrica: 8 de 16 reproducido; ΔT de +3,6 a +105,1 K; las 8 son de enero a mayo de 2024.
* Orden de Los Venados (vara propia, no la del informe): diferencia de la mediana de exceso máx sobre la mediana de controles,
  con pares de controles FIJOS entre escenas (conserva el desvío persistente): Sopas - Venados +3,35 K contra un nulo de P5 a P95
  de -2,33 a +2,30 (posición 99,4 %); Azufral - Venados +3,35 (nulo -2,40 a +2,50, 98,6 %); Trahuilco - Venados -2,70 (nulo
  -2,35 a +2,25, 2,6 %). Los Venados (+4,2 K) supera al 100 % de los controles fijos (máximo de ellos +2,9 K). La conclusión
  «no es el más intenso» queda respaldada, aunque con una vara distinta a la del informe.
* Foco de 1 a 3 píxeles y repetición (vara: mis cálculos): en las 6 escenas sobre el P95, 1 a 2 píxeles dentro de 1,5 K del
  máximo; en 4 de ellas el máximo cae a menos de 120 m del centro del disco (10,-8; -31,36; -1,-46; -115,14 m, este y norte),
  en las otras dos a 210 y 302 m. «Se repite en el mismo punto» es aproximadamente cierto.
* Preregistro (vara: git): `git log` muestra 530014c63 (2026-12-21 00:17:52 -03) como primer commit del PR y 7015788f5 después;
  `git diff 530014c63 HEAD -- .../PREREGISTRO_ASTER.md` vacío; sha256 de la carpeta y del commiteado idénticos
  (`eae85b22...`). Los GeoTIFF crudos tienen fecha de archivo 00:21 a 00:24 (-03), posterior al commit. El cambio post hoc
  (`orden_aster.py`) está declarado en `INFORME_ASTER.md:82`.
* Error de rotación (vara: transformada del archivo): b = 12,96 a 20,37 m por píxel contra a = 87,7 a 89,1 m, es decir 8,3° a
  13,1° de giro, como dice el informe.

**Sentinel-2**
* Reglas (vara: `nhi_tool_source.js` líneas 190-221): SWNIR_S2 = SWNIR>0 y B8A>10 y B12>2 y B5<70 y miss>-0,3; SWIR_S2 = SWIR>0 y
  no SWNIR_S2 y B12>2 y B5<90 y miss>-0,6; EXTREMO = ninguna de las dos y B11≥70 y B5<70. `bajar_nhi.py:37-49` e
  `identidad_clases.py:9-18` son equivalentes. La radiancia (ρ·ESUN·U·cosθ/π) equivale a la del JS.
* Recálculo (vara: mi código sobre `rad703/800/1600/2200`): 339 recortes: 0 píxeles NHI y 0 diferencias con `clase`; 5 recortes al
  azar (semilla 231): 2025-06-25, 2025-01-22, 2026-06-06, 2026-11-10, 2026-04-22, todos 0. `zonas.csv` (23.391 filas, 339 escenas):
  suma de `n_baja_media`, `n_alta`, `n_extrema` = 0. Control Villarrica: 6 y 2 píxeles (clase 1) con 0 diferencias.
* Cifras de INFORME.md reproducidas: 64 controles, 9.073 discos-escena despejados de control, despejadas por zona 130/163/152/156/
  135, margen NHI_SWIR (mediana -0,43 a -0,59; máximo -0,26) y NHI_SWNIR (mediana -0,51 a -0,67; único positivo +0,17 en Los Venados).
* Física (vara: Planck y ESUN): 96 °C da 0,0003 (B11) y 0,044 (B12); 400 °C da 18,9 y 136,5; reflejada con ρ 0,1 a 0,3 y sol a 40°:
  6,0 a 18,1 (B11) y 2,1 a 6,4 (B12). Coinciden con `INFORME.md:186-190`.

**Redacción**
* 0 guiones largos o medios, 0 «pico», sin voseo, sin citas ni paráfrasis de opiniones de personas en INFORME.md, LEEME.md,
  INFORME_ASTER.md ni PREREGISTRO_ASTER.md; la autorización se anota como «aprobadas por Nicolás el 2026-12-21».

## SIN DATO

* Cuántas de las escenas de verano sin lago visible en Villarrica lo estaban realmente (el informe lo marca «no se verificó»).
* Significado de los bits de QA 48, 176, 128 y 192 de AST_08.
* Apagado de ASTER el 2026-01-16 05:10:45 UTC (ficha CMR) y las 273 escenas diurnas de Landsat: no los consulté.
* Si un foco de 5 a 9 K sobre el entorno es geotérmico o de calor residual/relieve: no hay DEM ni escenas de otra hora del día.
* Si el preregistro de Sentinel-2 es anterior a los datos: el informe dice que se escribió con 14 de 339 escenas ya bajadas y su
  commit e917e51cb está en otra rama, fuera de este PR.
* Estado de CI del PR (UNSTABLE).
