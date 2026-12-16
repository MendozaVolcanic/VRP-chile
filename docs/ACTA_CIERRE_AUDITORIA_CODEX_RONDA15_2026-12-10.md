# Acta de la auditoría externa con Codex, ronda 15

**Aprobada por Nicolás el 2026-12-11 con todas las recomendaciones** (antes: propuesta no aprobada, a la espera de su
sí). Escrita por S218 el 2026-12-10 a partir del pase ciego y la
confrontación de Codex del frente AC y del veredicto de su verificador Claude de contexto limpio. Como las rondas 10 a
14, la ronda 15 tuvo un solo frente y no hizo cierre informado aparte: esta acta lo reemplaza. Nicolás decide cada fila de
la tabla «Acta»; hasta su sí, los hallazgos vigentes de esta ronda figuran como VIGENTES en
`docs/ESTADO_HALLAZGOS_CODEX.md`. Ninguna decisión está tomada de antemano.

## Por qué existe este documento

Entre la base de la ronda 14 (`1abad50c9`, ficha v1.229) y la base de esta ronda (`2cab264a0`, ficha v1.239) entraron a
`main` los PR #1273 a #1282. El más delicado es **#1279**, que cambia valores publicados: cuando un foco de lava muy
caliente (en Nevados de Chillán, el domo y la colada nueva) llena el canal de 3,74 micrones de VIIRS 375 (I4), el
detector llega a su cuenta máxima y la radiancia real queda sin medir; el archivo de NASA guarda entonces un valor más
bajo que el máximo del sensor, y la potencia (VRP) de las pasadas más energéticas salía baja. #1279 lleva esas muestras
saturadas al «techo» del canal (4,65933 W m-2 sr-1 um-1) para que la vía iguale a MIROVA; #1282 corrigió después en texto
que ese techo **no es una cota inferior ni una medición**. Entraron también #1278 (el día de VIIRS del 26-nov al 2-dic,
que agrega records), #1273 y #1275 (el registro de pérdidas aceptadas), #1276 (licencias), #1277 (la capa SWIR), #1280 (una prueba que vigila
los avisos legales) y #1281 (la trazabilidad de la ficha).

El **frente AC** tuvo dos partes: (1) el delta desde la base de la ronda 14 hasta la base nueva, con #1279 y #1278 a la
cabeza; (2) una **lectura de insumos** de los cinco lectores (MODIS, VIIRS 375, VIIRS 750, Sentinel-2, Landsat) contra la
documentación oficial y contra una segunda lectura del mismo píxel hecha por Codex con otro código. La pregunta de fondo
es la que dejó S217: ¿la vía lee lo que el archivo dice, y lo que publica dice la verdad sobre cuánto se midió?

## Qué se cerró y sobre qué

| Qué | Valor |
|---|---|
| Copia auditada | main `2cab264a0` (ficha v1.239, #1273 a #1282 dentro, 0 fuera y 0 posteriores: `D:\vrp-trabajo\temporales\s218\r15\INFORME.md`). Entre esa base y `origin/main` `8e16b91c2` el código no cambió: sólo entraron #1283 (el informe de la auditoría Claude de lectura, `docs/AUDIT_S218_LECTURA_INSUMOS.md`), la fila de la ficha, el índice y datos del NRT (`git diff --stat 2cab264a0 origin/main`, sin `data/`) |
| Cambios delicados del encargo | #1279 y #1282 (techo de I04 saturada), #1278 (día de VIIRS), #1273 y #1275 (pérdidas aceptadas), #1277 (rótulos SWIR), #1276, #1280 y #1281, más lo posterior (vacío) |
| Registro | 17 hallazgos del auditor (R15FAC-101 a 117; 13 del pase ciego y 4 de la confrontación, 114 a 117): `D:\codex-vrp\_salida\ronda15\fac_r15\hallazgos.csv` y `hallazgos_pase_ciego.csv` (fuera del repo) |
| Informe del auditor | `D:\codex-vrp\_salida\ronda15\fac_r15\INFORME.md` (Codex, sin red ni credenciales); cruce con la auditoría Claude de lectura (71 filas: 9 iguales, 53 no mirados por el ciego, 9 sólo Codex) en `cruce_auditoria_claude.csv` |
| Corridas | pase ciego de 22:14 a 22:57 UTC y confrontación de 22:57 a 23:21 UTC del 2026-12-10, las dos con salida 0 y sin guardias disparadas; señuelo del sandbox: 0 fallas de 40 en cada perfil, antes y después de refrescar la copia (`D:\vrp-trabajo\temporales\s218\r15\INFORME.md`) |
| Línea base roja | con el flag del techo apagado, el caso C1 (Chillán, 2026-12-03 19:42) da 43,663 MW, lo publicado; con el flag encendido, 116,736 MW. El instrumento ve el defecto |
| Cupo de Codex | antes de correr, ventana 0 % y semana 6 %; tras la confrontación, **ventana 63 % y semana 16 %**; ningún techo tocado (88 % y 90 %) (mismo informe) |
| Veredicto | `D:\vrp-trabajo\temporales\s218\verif_r15\VEREDICTO.md` (Claude Sonnet 5.5, esfuerzo bajo, contexto limpio; escribió los 17 veredictos con mediciones propias antes de abrir el informe de Codex): 10 CONFIRMADO, 6 CONFIRMADO EN PARTE, 1 REFUTADO (112), 0 SIN DATO completos. Agregó 4 hallazgos propios (V15-701 a 704) |
| Conteos de esta acta | `D:\vrp-trabajo\temporales\s218\acta15\contar_r15.py` y su salida `contar_r15_salida.txt` (lee el registro y la tabla del veredicto; comprueba que la gravedad de Codex que cita el verificador es la del registro: 0 diferencias) |

**Lo que el verificador no miró** (su propia lista): el reproceso de las 32 pasadas (#1284); el L1B de las dos pasadas de
R15FAC-103 (no hay gránulo local y bajarlo pide Earthdata); MODIS de día; las escenas C3b y C3c; Sentinel-2 y Landsat con
escenas reales (sólo con arreglos sintéticos); la suite completa de pytest.

## Conteo

| Gravedad | Codex | Verificador |
|---|---|---|
| 3 | 5 (101, 103, 104, 108 y 111) | 0 |
| 2 | 5 (102, 107, 109, 110 y 115) | 8 (101, 102, 103, 104, 107, 108, 111 y 115) |
| 1 | 7 (105, 106, 112, 113, 114, 116 y 117) | 8 (105, 106, 109, 110, 113, 114, 116 y 117) |
| 0 (refutado) | 0 | 1 (112) |

El verificador **bajó 8 gravedades**: 101, 103, 104, 108 y 111 de 3 a 2; 109 y 110 de 2 a 1; 112 de 1 a 0 (refutado). Ninguna
quedó en 3. Por qué: Codex puntúa por capacidad (lo peor que el mecanismo permite) y el verificador por lo alcanzable. El
techo ya reproduce a MIROVA y su carácter no físico ya está escrito (101); la prueba que no mata el mutante (104) es un
hueco de prueba sin efecto hoy en producción; el plegado de I04 (108) está a más de 89 km de cualquier volcán del catálogo; la diferencia de M13
(109) es de 0,14 %.

De los 17: **2 se cierran con esta acta** (112, refutado sin cambio; 114, el registro de hallazgos, que se corrige en el
PR de esta acta) y **15 siguen vigentes** (101 a 111, 113, 115, 116 y 117), de los cuales la propuesta arregla 5 con PR
propio (102, 104, 111, 115 y 117), uno ya está cubierto por un PR abierto (103) y uno se decide en la auditoría Claude
(107).

## Lo que decide la ronda

**Ningún hallazgo demuestra una alerta protegida perdida con el código de hoy.** Lo que sí queda de #1279 es una
herencia del código anterior: dos pasadas de Chillán publicadas con la cifra baja, una en 0 MW contra 11,11 de MIROVA
(103); las corrige #1284, abierto. Por tema:

- **El techo de I04 saturada** (R15FAC-101, 102, 103, 104, 110 y 117, y V15-701 a 704). El techo reproduce la vara de
  MIROVA: C1 pasa de 43,663 a 116,736 MW (MIROVA 113,55, +2,8 %) y C2 (Chillán, 2026-12-09 19:30) de 4,597 a 32,303
  (MIROVA 31,57, +2,3 %). Pero **no es radiancia medida**: el SDR de NOAA satura en 4,6510 (DN 65527, bandera 9) y el
  L1B de NASA guarda 3,43 (la cuenta saturada calibrada). El FRP del producto de fuego de NASA, que no depende del techo,
  tampoco lo acota: 27,6 a 53,5 MW contra 116,7 en C1 y 48 a 49 contra 32,3 en C2 (V15-702; FRP y VRP no son la misma
  cantidad, sirve sólo como escala). Por eso el techo no es ni mínimo ni máximo. «Limitaciones» de la ficha y D38 ya lo
  dicen desde #1282. Queda por corregir: (102) el aviso del tablero sigue diciendo que la potencia de los píxeles
  saturados «es un mínimo» (`frontend/crater_no_medido.js:79`), y una prueba fija esa frase
  (`tests/test_tablero_crater_no_medido_s194.py:110`); (117 y V15-701) el comentario del código dice que NASA «no aplica
  esa regla» y que para I04 es «inferencia», pero la **nota 1 de la Tabla C.1 (pág. 41) de la guía de VIIRS L1B sí
  documenta la regla de las bandas I y M**: un DN crudo de 4095 o más enciende Saturation, se fija en 4095 y se calibra,
  que es justo por qué NASA guarda 3,43 y no el Reported Range; el techo 4,65933 es otra cosa, el máximo de escala de la
  guía y del SDR de NOAA (V15-701); además «la misma cifra cuantizada» es 4,651, no 4,659 (V15-703); (104) las 30 pruebas
  del techo no matan una máscara que agregue otro bit (los 4 mutantes aditivos 0b110, 0b101, 0b1100 y 0b10000100 pasan las
  30; los que reemplazan el bit mueren), y la pasada real C3a (Villarrica, de noche) trae 477 píxeles con el bit 2 sin el
  bit 4 (V15-704): son el caso que una máscara equivocada confundiría. Hoy la máscara es la correcta (bit 4 =
  Saturation, página 40 de la guía) y C3a no cambia con el mutante. (103) El JSON de Chillán publicado conserva dos pasadas
  con una muestra saturada y el código anterior a #1279 (`px_saturados_crater` = 1, sin `px_saturados_al_techo`): 2026-11-26
  19:30 (NOAA-20, 15,159 MW; MIROVA 20,94) y 2026-11-29 19:18 (NOAA-21, 0 MW; MIROVA 11,11). El reproceso de #1284, que
  reemplaza las 32 pasadas VIIRS 375 saturadas de la historia, las incluye y las lleva a 21,54 y 11,578 MW
  (`D:\vrp-trabajo\temporales\s218\reproc_sat\aplicado_salida.txt`). (110) El techo y la vía 375 quedan encendidos en 54
  perfiles distintos de `mirova_equivalent`; son A/B históricos que sólo corren por
  `workflow_dispatch`, el conjunto está fijado por una prueba (`test_perfiles_que_heredan_el_techo_con_la_via_de_375_son_los_declarados`)
  y de los 13 `--profile` distintos que usan los workflows, ninguno es de producción salvo los declarados.
- **Lectura de los insumos** (R15FAC-105, 106, 107, 108 y 109). Los cinco lectores leen lo que el archivo dice; lo que se
  encontró son bordes que el dato mismo trae. (105) La guía de VIIRS de 2021 trae la escala de I05 diez veces menor que
  el producto real (3,815221E-5 en la página 21; el archivo trae 3,815221e-4): errata de la guía, el código lee el
  atributo del archivo y ninguna cifra publicada depende. (106) El proxy del inventario no veía una banda 22 saturada en
  MODIS (1 píxel en C4a); el lector la deja en NaN y la vía cae a la banda 21, que es el método de MIROVA. (107) La
  geolocalización NRT de MODIS difiere de la Standard hasta 0,29 y 0,61 km con la misma radiancia, y el VRP de Chillán pasa
  de 30,14 a 32,77 MW (+8,7 %, un caso y 2 píxeles alertados: no es una tasa); es inherente al NRT y es el mismo tema que
  F5-451 y F5-452 de la auditoría Claude, ya llevado a su decisión 3. (108) El producto de fuego de NASA pliega a 367 K
  dos píxeles de I04 sin el bit de saturación (2 de 14 en C5a; el volcán del catálogo más cercano, Irruputuncu, está a 89 km y el verificador los pone a unos 390 km de Láscar; sin caso en un volcán nuestro);
  la vía no promete cubrir ese modo de falla. (109) M13 de ganancia mixta difiere 0,008 W entre NASA y NOAA en un foco de
  C5b: 0,14 %, unos 0,09 MW sobre 144 MW.
- **La capa SWIR** (R15FAC-111 y 115). (111) El lector de Sentinel-2 calibra como antiguo un metadato moderno al que le
  falta `RADIO_ADD_OFFSET`: con baseline 05.13 sin offsets la reflectancia de un DN de 1500 sale 0,15 en vez de 0,05, sin
  excepción ni aviso, y la prueba sólo cubre el caso antiguo (02.09). Barato de arreglar: el lector ya distingue la época
  (`trae_mascaras_jp2(baseline)`). (115) El piso A (la réplica del algoritmo SWIR de MIROVA) conserva un cero cuando las
  dos bandas SWIR están saturadas y la reflectancia es baja: con SWIR1 y SWIR2 saturados el detector da 0 píxeles de
  alerta, y un píxel caliente medido sí da 1; `calidad.pix_saturados` vale 1 pero el rótulo del cero sólo mira nube y
  dato parcial, así que sale limpio. Es F4-401 de la auditoría Claude (visto en La Palma 2021, no en Chile); que el piso A
  ignore el bit de saturación es una decisión escrita (D-A11), lo que se propone es sólo el rótulo, como ya hace el piso B.
- **Registros y documentos** (R15FAC-112, 113, 114 y 116). (112) El cuerpo del aviso semanal con comillas simples: Codex
  sospechó que los backticks se ejecutaban; el verificador lo **refutó** (están dentro de un `printf` de comillas simples
  y salen literales; Codex también lo refutó en su confrontación). (113) `volcanoes.yaml` tiene 55 entradas y el
  `AGENTS.md` de Codex dice 45; el `CLAUDE.md` del repo ya dice 55, así que el desfase está en la copia de Codex, fuera del
  repo. (114) `docs/ESTADO_HALLAZGOS_CODEX.md` seguía dando VIGENTES seis hallazgos de la ronda 14 (R14FAB-101, 103, 104,
  105, 106 y 111) ya arreglados en #1275 y #1277; se corrige en el PR de esta acta, igual que se hizo con la ronda 13.
  (116) Si la misma pasada aparece en dos archivos de pérdidas aceptadas con VRP distinto (1 y 50 MW), el registro del
  audit no acepta ninguna (avisa y vuelve el flag), pero cada vigilancia lee su propio archivo sin caer: el audit queda del
  lado seguro; es un caso de edición a mano, no una falla de alerta publicada.

**Lo que Codex dio por limpio** (lectura de Codex; el verificador comprobó los 17 hallazgos, no estas afirmaciones): la
aritmética de lectura de las bandas activas de los casos NASA coincide con sus atributos y las fórmulas oficiales; las
banderas no pasan a radiancia finita en los recortes actuales; P1 separa el bit 4 de otros bits y conserva NaN; P2 cumple
conteos, ventana de procedencia y unicidad; las seis pérdidas aceptadas vigentes son válidas para ambos lectores; P4
distingue nube, cirro y sin dato. Codex advierte que esto no declara limpio todo el pipeline; las escenas reales de
Sentinel-2 y Landsat, los otros productos y versiones, y la ejecución real de Actions quedan SIN DATO.

## Los hallazgos y su estado

Gravedad del verificador; entre paréntesis, la de Codex. Líneas de `origin/main` `8e16b91c2`, dadas por `grep -n` sobre
ese árbol (el código es el de `2cab264a0`).

| ID | Qué | Gravedad | Estado | Dónde |
|---|---|---|---|---|
| R15FAC-102 | el tablero dice que la potencia de las muestras saturadas «es un mínimo» aunque lleven el techo, que no es mínimo ni cota | 2 (2) | [2026-12-15, S228: CERRADO en #1292, mergeado el 2026-12-11] VIGENTE; arreglo propuesto (decisión 1) | `frontend/crater_no_medido.js:79`; `frontend/diario.html:980`; `tests/test_tablero_crater_no_medido_s194.py:110` |
| R15FAC-115 | el cero del piso A sale limpio aunque SWIR1 y SWIR2 estén saturadas | 2 (2) | [2026-12-15, S228: CERRADO en #1288, mergeado el 2026-12-11] VIGENTE; arreglo propuesto (decisión 2) | `swir/lector_landsat.py:393`; `swir/detector_piso_a.py:108`; `frontend/swir.js:107` |
| R15FAC-104 | las 30 pruebas del techo no matan una máscara que agrega otro bit a la de saturación | 2 (3) | [2026-12-15, S228: CERRADO en #1291, mergeado el 2026-12-11] VIGENTE; arreglo propuesto (decisión 3) | `pipeline/mirova_v750_codigo.py:153`; `tests/test_v375_saturadas_al_techo_s217.py` |
| R15FAC-111 | un metadato Sentinel-2 moderno sin offsets se calibra como antiguo, sin aviso | 2 (3) | [2026-12-15, S228: CERRADO en #1289, mergeado el 2026-12-11] VIGENTE; arreglo propuesto (decisión 4) | `swir/lector_s2.py:81`; `swir/lector_s2.py:319` |
| R15FAC-103 | dos pasadas de Chillán con muestra saturada quedaron con el código anterior a #1279 (una en 0 MW) | 2 (3) | VIGENTE hasta el merge de #1284 (decisión 6) | `data/mirova_equivalent/NevadosDeChillan.json` (records 584818 y 591467) |
| R15FAC-117 | el comentario del techo dice que NASA «no aplica esa regla» después de #1282 (con V15-701 y V15-703) | 1 (1) | [2026-12-15, S228: CERRADO en #1290, mergeado el 2026-12-11] VIGENTE; arreglo propuesto (decisión 5) | `pipeline/mirova_v750_codigo.py:158`, `:161` |
| R15FAC-107 | la geolocalización NRT cambia el VRP de MODIS con radiancias idénticas a la Standard | 2 (2) | VIGENTE; se decide en la decisión 3 de la auditoría Claude (decisión 7) | `pipeline/mirova_v750_codigo.py:1309`; `pipeline/product_version.py:43` |
| R15FAC-101 | el techo iguala a MIROVA pero no es radiancia medida | 2 (3) | VIGENTE; propuesto LÍMITE (decisión 8) | `pipeline/mirova_v750_codigo.py:387` |
| R15FAC-108 | el producto de fuego de NASA pliega a 367 K dos píxeles de I04 sin el bit de saturación | 2 (3) | VIGENTE; propuesto LÍMITE (decisión 9) | `pipeline/mirova_v750_codigo.py:1119`; `:397` |
| R15FAC-109 | M13 de ganancia mixta difiere 0,008 W entre NASA y NOAA en un foco de C5b | 1 (2) | VIGENTE; propuesto LÍMITE (decisión 10) | `pipeline/mirova_v750_codigo.py:1103` |
| R15FAC-110 | el techo y la vía 375 están encendidos en 54 perfiles distintos de `mirova_equivalent` | 1 (2) | VIGENTE; propuesto LÍMITE declarado (decisión 11) | `pipeline/profile.py:67`; `tests/test_v375_saturadas_al_techo_s217.py` |
| R15FAC-105 | la guía de VIIRS de 2021 trae la escala de I05 diez veces menor que el archivo | 1 (1) | VIGENTE; propuesto LÍMITE (decisión 12) | `pipeline/mirova_v750_codigo.py:1101` |
| R15FAC-106 | C4a trae una banda 22 saturada que el proxy del inventario no veía | 1 (1) | VIGENTE; propuesto LÍMITE (decisión 13) | `pipeline/process_modis.py:260` |
| R15FAC-113 | `AGENTS.md` de Codex dice 45 volcanes; `volcanoes.yaml` tiene 55 | 1 (1) | VIGENTE; propuesto cerrar sin cambio en el repo (decisión 14) | `volcanoes.yaml`; `D:\codex-vrp\AGENTS.md:65` (fuera del repo) |
| R15FAC-116 | la misma pasada con dos VRP en dos archivos no cae en las vigilancias individuales | 1 (1) | VIGENTE; propuesto LÍMITE (decisión 15) | `scripts/perdidas_aceptadas.py:27`; `scripts/vigilancia_sombra.py:245` |
| R15FAC-114 | el registro de hallazgos daba VIGENTES seis arreglos de la ronda 14 ya en `main` | 1 (1) | se corrige en el PR de esta acta (decisión 16) | `docs/ESTADO_HALLAZGOS_CODEX.md` |
| R15FAC-112 | backticks sin escapar en el cuerpo del aviso semanal | 0 (1) | REFUTADO: no se ejecutan (decisión 17) | `.github/workflows/audit-weekly.yml:179`, `:193` |

Hallazgos propios del verificador: **V15-701** (gravedad 1; la regla de NASA sí está escrita en la nota 1 de la Tabla C.1,
pág. 41), **V15-703** (gravedad 1; 4,651 contra 4,659) y **V15-704** (gravedad 1; C3a trae 477 píxeles con bit 2 y sin bit
4) entran en las decisiones 5 y 3; **V15-702** (gravedad 2; el FRP de NASA no acota al techo) es la evidencia de 101 y 102.

## Acta

Aprobada el 2026-12-11 con todas las recomendaciones (antes: «Propuesta el 2026-12-10, sin decisión tomada»). Ninguna decisión toca `pipeline/process_*.py`, `pipeline/store.py` ni
`pipeline/profiles/mirova_equivalent.yaml`: ninguna pide A45, y ninguna cambia la vía (la 5 sólo corrige comentarios de
`pipeline/mirova_v750_codigo.py`, que no está en la lista de A45; igual lleva su fila de ficha al mergear, regla S185).
Cada arreglo va en su propio PR con prueba que falla antes y verificador limpio con mutaciones. Ya hecho hoy y no se
propone de nuevo: **#1279** (el techo de I04 saturada, v1.238), **#1282** (el techo no es cota inferior, v1.239),
**#1283** (el informe de la auditoría Claude, v1.240) y, abierto y en verificación, **#1284** (reproceso de las 32 pasadas
saturadas de la historia). Los costos son estimaciones del tamaño del cambio, no mediciones.

| # | Decisión | Recomendación | Propuesta | Responsable, costo, límite y revisión |
|---|---|---|---|---|
| 1 | R15FAC-102 (con V15-702) | arreglar con prueba | que el aviso del tablero deje de decir «es un mínimo» cuando el record lleva `px_saturados_al_techo`: por ejemplo, «el detector llegó a su cuenta máxima; la potencia de esos píxeles es una estimación con el techo del sensor, no una medición ni un mínimo». El texto exacto lo fija el PR; qué texto va en los records sin el flag (la radiancia que guarda el archivo sí es una cota inferior, #1282) y en los de MODIS es SIN DATO aquí | sesión del loop; costo: cambiar el texto en `crater_no_medido.js:20, 61, 79, 112, 132`, `diario.html:698, 980`, `mosaico.html:776, 811` e `index.html:5152`, y la prueba de `test_tablero_crater_no_medido_s194.py:110`; sólo display, la vía no cambia; tras el PR, ver la pasada en el tablero real |
| 2 | R15FAC-115 (= F4-401 de la auditoría Claude) | arreglar con prueba | que `calidad.pix_saturados` mayor que 0 vuelva «cero dudoso» el rótulo del cero del piso A en `frontend/swir.js` (como ya hace el piso B con `saturado`). El detector no cambia (D-A11 sigue) | sesión del loop; costo: pocas líneas en `swir.js` y una prueba con el caso sintético SWIR1 y SWIR2 saturadas (control: un píxel caliente medido sí alerta); sólo la capa SWIR, experimental; si alguna vez el piso A alimentara una decisión, la gravedad sube |
| 3 | R15FAC-104 (con V15-704) | arreglar con prueba | agregar a la prueba del techo una muestra con un bit distinto del 4 (por ejemplo el bit 2 de C3a, 477 píxeles reales) que no cuente como saturada | sesión del loop; costo: una prueba; debe matar los 4 mutantes aditivos (0b110, 0b101, 0b1100, 0b10000100) y seguir matando los que reemplazan (0b10, 0b1000); sin efecto en producción (C3a no cambia con el mutante) |
| 4 | R15FAC-111 | arreglar con prueba | que un metadato Sentinel-2 con baseline 04.00 o posterior y sin `RADIO_ADD_OFFSET` falle en voz alta en `swir/lector_s2.py` en vez de calibrarse como antiguo (baseline anterior a 04.00 sigue con offset 0) | sesión del loop; costo: pocas líneas y dos pruebas (05.13 sin offsets cae; 02.09 sin offsets sigue pasando; control 05.13 con `-1000`); capa SWIR experimental |
| 5 | R15FAC-117 y V15-701 (con V15-703) | corregir el comentario | reescribir los comentarios de `pipeline/mirova_v750_codigo.py` (`:154` a `:166` y `:393`) y D38 (`docs/MIROVA_DIVERGENCES.md:3944` a `:3948`): la nota 1 de la Tabla C.1 (pág. 41) documenta que en I y M un DN crudo de 4095 o más se fija en 4095 y se calibra, por eso NASA guarda 3,43; el techo 4,65933 es el máximo de escala de la guía y del SDR de NOAA (4,651) y se usa porque reproduce a MIROVA. «La misma cifra cuantizada» pasa a 4,651. Sin cambio numérico | sesión del loop; costo: sólo texto, en un PR junto con la decisión 1 si conviene; revisar si la ficha repite la frase (no la encontré con `grep` de «inferencia» ni «no aplica esa regla» en `docs/FICHA_SDA_VRP_CHILE.md`) |
| 6 | R15FAC-103 | cubierto por #1284 | no se propone otro arreglo: #1284 reprocesa las 32 pasadas VIIRS 375 saturadas de la historia, entre ellas las dos de R15FAC-103, que pasan de 15,159 a 21,54 MW (2026-11-26 19:30; MIROVA 20,94) y de 0 a 11,578 MW (2026-11-29 19:18; MIROVA 11,11). El hallazgo se cierra al mergear #1284 | #1284 está en verificación y cambia valores publicados; mergearlo cierra 103. Si #1284 se descarta o cambia, 103 sigue vigente |
| 7 | R15FAC-107 (= F5-451 y F5-452) | no duplicar: se decide en la decisión 3 de `docs/AUDIT_S218_LECTURA_INSUMOS.md` | la recomendación de esa decisión es medir primero contra MIROVA cuál calza mejor (pareo de los 44 records MODIS que quedaron NRT y de una semana con los dos) y decidir con el número; esta acta no agrega otra | sin costo adicional aquí; la fila de 107 se cierra con lo que decida esa decisión; hasta entonces, límite inherente al NRT (el record lleva `product_version` y el Standard lo reemplaza) |
| 8 | R15FAC-101 | aceptar como límite | no se toca: el techo cumple la vara de MIROVA (+2,8 % y +2,3 %) y «Limitaciones» y D38 ya dicen que no es radiancia medida, cota inferior ni máximo (#1282) | sin costo; se revisa si cambia la vara de producción (decisión 1 de la auditoría Claude: seguir con el techo y llevar la estimación con M13 al perfil experimental) |
| 9 | R15FAC-108 | aceptar como límite | no se toca: el plegado a 367 K del producto de fuego es otro modo de falla que la bandera de saturación no promete cubrir; el caso (2 píxeles de C5a) está lejos de los volcanes del catálogo (a 89 km del más cercano, Irruputuncu, y a unos 390 km de Láscar) y no hay uno en un volcán nuestro. Si se quisiera cubrir, hay que decidir antes qué hace la vía con una cuenta que no trae bit | sin costo; se revisa si aparece un caso dentro del recorte de algún volcán del catálogo |
| 10 | R15FAC-109 | aceptar como límite | no se toca: 0,14 % de diferencia en una pasada, unos 0,09 MW sobre 144 MW | sin costo; la efectividad de M13 de ganancia mixta en toda la historia es SIN DATO (una sola pasada medida) |
| 11 | R15FAC-110 | aceptar como límite declarado | no se toca: los 54 perfiles históricos son A/B que sólo corren por `workflow_dispatch`, y la prueba `test_perfiles_que_heredan_el_techo_con_la_via_de_375_son_los_declarados` fija el conjunto | sin costo; si se agrega un perfil que hereda el techo con la vía 375, esa prueba cae y obliga a declararlo |
| 12 | R15FAC-105 | aceptar como límite (documentar y cerrar) | errata de la guía de 2021 (escala de I05 en la página 21): el código lee el atributo del archivo y ninguna cifra publicada depende | sin costo |
| 13 | R15FAC-106 | aceptar como límite (documentar y cerrar) | la banda 22 saturada de C4a la deja en NaN el lector y la vía cae a la banda 21 (método de MIROVA, D21); la nota «C4b NO EXISTE» del inventario de la auditoría (`D:\vrp-trabajo\temporales\s218\insumos\INVENTARIO.md`, fuera del repo) se corrige a «C4a es C4b» | sin costo en el repo |
| 14 | R15FAC-113 | cerrar sin cambio en el repo | el `CLAUDE.md` del repo ya dice 55; el desfase está en `D:\codex-vrp\AGENTS.md:65`, que se actualiza a 55 al preparar la ronda 16 | sin costo; no entra al repo |
| 15 | R15FAC-116 | aceptar como límite (documentar y cerrar) | no se toca: el registro del audit queda del lado seguro (avisa y vuelve el flag) y cada vigilancia es dueña de su archivo; caso de edición a mano, las 6 pérdidas aceptadas vigentes son válidas | sin costo |
| 16 | R15FAC-114 | arreglar | hecho en el PR de esta acta: R14FAB-101, 103, 104, 105, 106 y 111 pasan a CERRADOS con nota fechada y evidencia del merge (#1275 y #1277), con el texto viejo conservado (A113), en `docs/ESTADO_HALLAZGOS_CODEX.md` y en el acta de la ronda 14 | S218; sin costo adicional. El efecto de la máscara de cirro en el piso B, que la decisión 4 del acta r14 dejó para medir y decidir aparte, sigue pendiente (#1277 midió que 4 bloques y 1 marca cambiarían, sin aplicarlo) |
| 17 | R15FAC-112 | cerrar: refutado | los backticks quedan literales dentro del `printf` de comillas simples (control reproducido por el verificador); no hay nada que arreglar | sin costo |
| 18 | Ronda 15 | terminarla | terminada al aprobar estas decisiones | Nicolás |

## Qué obliga a repetir parte de esta ronda

| Cambio futuro | Repetir |
|---|---|
| Cambiar el techo de I04 saturada, su máscara (`BIT_SATURACION_VIIRS`) o los perfiles que lo heredan | R15FAC-101, 104 y 110: `mutar_p1.py` y `consumidores.py` de Codex; `mut104_salida.txt` y `p18.py` del verificador |
| Cambiar el texto o la fuente del aviso de píxeles saturados del tablero | R15FAC-102: `sonda_tablero.js` de Codex |
| Reprocesar o agregar pasadas VIIRS 375 saturadas (#1284 y siguientes) | R15FAC-103: `censo.py` de Codex y `p12.py` del verificador (el censo lista las pasadas saturadas sin `px_saturados_al_techo`) |
| Cambiar cómo se leen VIIRS 375, VIIRS 750 o MODIS (escala, bandera, geolocalización) | R15FAC-105, 106, 107, 108 y 109: `sonda_viirs.py`, `sonda_modis.py` y `plegado_y_discrepancias.py` de Codex, contra una segunda lectura del mismo píxel |
| Cambiar el lector de Sentinel-2 o Landsat, o el rótulo de un cero del piso A | R15FAC-111 y 115: `adicionales.py` y `medir_confrontacion.py` de Codex; `p19.py` y `p20.py` del verificador |
| Cambiar cómo se leen o se validan las pérdidas aceptadas | R15FAC-116: `p21.py` del verificador |
