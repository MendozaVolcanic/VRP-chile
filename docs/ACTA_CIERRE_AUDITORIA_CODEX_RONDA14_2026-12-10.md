# Acta de la auditoría externa con Codex, ronda 14

**Aprobada por Nicolás el 2026-12-10 con todas las recomendaciones** (antes: «Propuesta, no aprobada»). Su respuesta,
textual: «sí, AGPL y CC BY 4.0, y apruebo el acta, tenemos que respetar las licencias de donde nos basamos también» (lo
de las licencias no es una decisión de esta acta). Escrita por S217 el 2026-12-10 a partir del pase ciego y la confrontación de Codex del
frente AB y del veredicto de su verificador Claude de contexto limpio. Como las rondas 10 a 13, la ronda 14 tuvo un solo
frente y no hizo cierre informado aparte: esta acta lo reemplaza. Nicolás decide cada fila de la tabla «Acta»; hasta su
sí, los hallazgos vigentes de esta ronda figuran como VIGENTES en `docs/ESTADO_HALLAZGOS_CODEX.md`. Una decisión ya
está tomada: la del cirro (R14FAB-105), que Nicolás respondió el 2026-12-10 (decisión 4).

## Por qué existe este documento

Entre la copia auditada en la ronda 13 (`4accd1870`) y la base de esta ronda entraron a `main` 16 merges: #1255 a #1265
y #1268 a #1272 (#1266 y #1267 son issues, no PR). Lo más nuevo es la **capa SWIR** (#1261 a #1265): una página aparte
que mira los volcanes con Sentinel-2 y Landsat 8/9 en el infrarrojo de onda corta (bandas de 1,6 y 2,2 micrones), donde
la lava y los focos muy calientes brillan aunque sean más chicos que un píxel de VIIRS; tiene una réplica del algoritmo
SWIR de MIROVA (piso A, Massimetti et al. 2020) y un piso experimental (piso B, Layana et al. 2020) que no es MIROVA.
La nube tapa ese calor: por eso un cero con nube en la caja se rotula «no descarta calor». Entraron también un solo
registro de **pérdidas aceptadas** para las vigilancias y la semanal (#1269; una pérdida aceptada es una pasada en que
MIROVA alertó y nosotros no, y Nicolás juzgó la diferencia; si MIROVA relee la pasada y sube su VRP, la vigilancia
vuelve a avisar), el commit de la auditoría semanal sin `-X theirs` (#1270) y los arreglos de la ronda 13 (#1256 a
#1259). El **frente AB** preguntó si esos cambios hacen lo que dicen sin perder alertas publicadas, sin publicar lo que
no debe (en particular, sin mezclar la capa SWIR con la vista clon de MIROVA) y sin dejar muda una vigilancia.

## Qué se cerró y sobre qué

| Qué | Valor |
|---|---|
| Copia auditada | main `1abad50c9` (ficha v1.229, merges hasta #1272). #1273, abierto cuando se fijó la base, quedó fuera y el encargo ciego lo dice. Entre la base y `origin/main` `1600b3b43` el código sólo cambió en #1273 (`scripts/perdidas_aceptadas.py`, `scripts/vigilancia_sombra.py`, `.github/workflows/audit-weekly.yml`, sus pruebas y la ficha) |
| Cambios delicados del encargo | capa SWIR #1261 a #1265, #1269, #1270, #1257 y #1259 |
| Registro | 12 hallazgos del auditor (R14FAB-101 a 112; 7 del pase ciego y 5 de la confrontación): `D:\codex-vrp\_salida\ronda14\fab_r14\hallazgos.csv` y `hallazgos_pase_ciego.csv` (fuera del repo) |
| Informe del auditor | `D:\codex-vrp\_salida\ronda14\fab_r14\INFORME.md` (agente Codex, sin red); cruce con las rondas anteriores en `confrontacion.csv` |
| Corridas | pase ciego de 15:29 a 15:59 UTC y confrontación de 15:59 a 16:17 UTC del 2026-12-10, las dos con salida 0 y sin guardias disparadas; señuelo del sandbox: 0 fallas de 28 en cada perfil antes y después de refrescar la copia (`D:\vrp-trabajo\temporales\s217\r14\INFORME.md`) |
| Cupo de Codex | antes de correr, ventana 0 % y semana 0 %; tras el ciego, 26 % y 4 %; tras la confrontación, **ventana 42 % y semana 6 %**; ningún techo tocado (mismo informe) |
| Veredicto | `D:\vrp-trabajo\temporales\s217\verif_r14\VEREDICTO.md`: 12 CONFIRMADO, ninguno FALSO ni NO REPRODUCIDO; 101, 102, 103, 104, 106 y 108 reproducidos con scripts propios (`repro_p5.py`, `swir_marca.js`, `g106/`, en la misma carpeta) |
| Conteos de esta acta | `D:\vrp-trabajo\temporales\s217\acta14\contar_r14.py` y su salida `contar_r14_salida.txt` (lee el registro, el pase ciego y el veredicto; comprueba que la gravedad de Codex que cita el verificador es la del registro: 0 diferencias) |

## Conteo

| Gravedad | Codex | Verificador |
|---|---|---|
| 5 | 2 (101 y 108) | 0 |
| 4 | 1 (102) | 0 |
| 3 | 3 (104, 105 y 106) | 0 al verificar; 1 (105) con la respuesta de Nicolás del 2026-12-10 |
| 2 | 1 (103) | 6 (101, 102, 104, 105, 106 y 108) |
| 1 | 5 (107, 109, 110, 111 y 112) | 6 (103, 107, 109, 110, 111 y 112) |

El verificador dejó la gravedad de 105 en «2, o 3 si Nicolás cuenta el cirro como nube». Nicolás respondió que sí
(decisión 4), así que 105 queda en 3. De los 12, **4 ya están cerrados en `main` por #1273** (102, 108, 109 y 110) y
**8 siguen vigentes**: 101, 103, 104, 105, 106, 107, 111 y 112. [2026-12-10, al aprobarse el acta: 107 pasa a LÍMITE
(decisión 6) y 112 se corrige en el PR de esta acta (decisión 7); 101, 103, 104, 105, 106 y 111 siguen VIGENTES hasta
su PR.] Codex los dejó todos CONFIRMADO salvo 106, que quedó
como SOSPECHA porque su sandbox no pudo crear el repositorio git de prueba (`Permission denied`); el verificador lo
reprodujo con git real.

**Por qué Codex exageró 101, 102 y 108.** Codex puntúa por capacidad: qué es lo peor que el mecanismo permite. El
verificador puntúa lo alcanzable. Los tres dependen de que alguien escriba a mano en el JSON de pérdidas aceptadas una
entrada inválida o repetida: la misma pasada dos veces con 1 y 50 MW (101), un entero de 401 dígitos (102), o
`Infinity` o `NaN` como VRP (108). Las 6 pérdidas aceptadas reales son válidas y no tienen duplicados, y ninguno de los
tres pierde ni inventa una alerta publicada: lo peor es una vigilancia más callada que la semanal. La confrontación de
Codex lo dice en su propia fila de 108: el verificador de #1269 le dio 1 «por probabilidad» y Codex 5 «por capacidad».
102 y 108 además ya los cerró #1273.

## Lo que decide la ronda

**Ningún cambio auditado hizo perder ni inventó una alerta en lo publicado, y la capa SWIR no se mezcla con la vista
clon de MIROVA.** Lo que la ronda encontró, por tema:

- **Lo que dice la capa SWIR cuando ve un cero** (R14FAB-104 y 105). Un cero del piso A con nube en la caja no descarta
  calor, porque la nube puede estar justo sobre el cráter; la página lo promete así para cualquier nube (#1264). Dos
  caminos lo rompen. (104) El orquestador redondea la fracción nublada a 4 decimales antes de decidir
  (`swir/correr.py:52`): con 1 a 12 píxeles nublados de 251.001 (Sentinel-2) o 1 a 5 de 112.225 (Landsat) la fracción
  queda en 0,0 y la página rotula «cero» limpio; con 13 ya dice «cero_dudoso». La brecha es chica (hasta 0,005 % de la
  caja) y la página es experimental, pero el rótulo afirma lo que no se midió. (105) En Landsat la máscara de nube usa
  sólo el bit 3 de QA_PIXEL (nube opaca; `swir/lector_landsat.py:48` y `:397`, fijado por
  `tests/test_swir_leer_s216.py:479`); el cirro (bit 2), nube alta y delgada de hielo que deja pasar parte de la
  radiación pero la atenúa, no cuenta, y una caja con cirro sale «cero» y «caja despejada». En Sentinel-2 el cirro sí
  cuenta. Cuánto atenúa el cirro una anomalía real es SIN DATO. Nicolás decidió que el cirro cuenta como nube.
- **El registro de pérdidas aceptadas** (R14FAB-101, 102, 103 y 108). #1269 juntó en un solo lector las pasadas que
  Nicolás juzgó, pero cada vigilancia conserva su lector estricto. Si la misma pasada aparece dos veces con VRP
  distinto, la semanal acepta el menor y avisa (`scripts/perdidas_aceptadas.py:110` a `:116`), y la vigilancia se queda
  con la última (`scripts/vigilancia_sombra.py:240`): con 1 y 50 MW, si MIROVA relee la pasada a 10 MW, la semanal
  vuelve a avisar y la vigilancia calla (101). Una fecha imposible como `2026-99-99 88:77` pasa la validación, que mira
  la forma y no el calendario (`scripts/perdidas_aceptadas.py:83`, `scripts/vigilancia_sombra.py:229`); nunca calza con
  una pasada real, así que la alerta sigue saliendo como flag, que es la dirección segura (103). El entero enorme (102)
  y el VRP no finito (108) ya no pasan desde #1273: la semanal no los acepta y avisa, la vigilancia cae.
- **El commit de la auditoría semanal** (R14FAB-106). En el paso que publica la semanal rige `set +e`
  (`.github/workflows/audit-weekly.yml:108`) y nadie mira si `git commit` (`:114`) falló: si falla, el pull y el push
  de `:116` dicen «Everything up-to-date» y el paso sale 0, verde, sin publicar nada. Con `-X theirs` (antes de #1270)
  el mismo caso salía 1. #1270 convirtió un fallo ruidoso en uno silencioso. El disparador realista es casi ninguno (el
  runner no tiene hooks y la identidad está fijada) y el issue del veredicto se abre igual, pero el arreglo es una línea.
- **Detalles** (R14FAB-107, 111 y 112). La página SWIR pide sus datos con ruta relativa (`frontend/swir.js:508`): en
  GitHub Pages resuelve bien, porque Pages copia `frontend/` a la raíz del sitio; sólo falla si alguien sirve el repo
  desde su raíz en su computador, y la página avisa que no hay datos (107). La fila de `n_pix_dudosos_planck` del
  esquema (`docs/SWIR_ESQUEMA.md:70`) no dice que `null` es «no medido» y 0 es «medido sin dudosos», aunque el código
  sí los distingue (`swir/detector_piso_b.py:448`) (111). `docs/ESTADO_HALLAZGOS_CODEX.md` seguía dando VIGENTES
  R13FAA-102, 106, 107 y 108, ya arreglados en `main` (112; se corrige en el PR de esta acta).
- **Cerrados en `main` por #1273** (R14FAB-102, 108, 109 y 110): además de 102 y 108, la semanal ya no abre otro aviso
  FUERA_DE_BANDA si la repite la misma semana (109) y el cuerpo del aviso dice si `latest.json` llegó a `main` (110).

**Lo que Codex dio por limpio** (lectura de Codex en su confrontación; el verificador comprobó los 12 hallazgos, no
estas afirmaciones): la separación de la capa SWIR respecto de las cuatro vistas clon se sostiene en las rutas
inspeccionadas; los umbrales de las Ec. 1 a 4 del piso A coinciden con la página 7 de Massimetti et al. 2020, vista
como imagen; el CSV de la validación respalda 56 de 65 escenas iguales a MOUNTS; #1256, #1258 y #1259 cierran sus
hallazgos de la ronda 13 en los casos medidos, y #1257 cierra el de VIIRS. **MODIS queda sin piso** en la frontera del
día de la semanal, como declara #1257, a la espera de Nicolás (decisión 8).

## Los hallazgos y su estado

Gravedad del verificador; entre paréntesis, la de Codex. Líneas de `origin/main` `1600b3b43`, dadas por `grep -n`
sobre ese árbol.

[2026-12-10, S218: los seis hallazgos que esta tabla da VIGENTES hasta su PR (R14FAB-101, 103, 104, 105, 106 y 111) tienen su arreglo en `main`: #1275 (106, 101 y 103) y #1277 (104, 105 y 111), por las decisiones 1 a 5 de esta acta (hallazgo R15FAC-114 de la ronda 15). Los estados de la tabla de abajo se conservan como estaban (A113); el estado vigente está en `docs/ESTADO_HALLAZGOS_CODEX.md`. De la decisión 4 sigue pendiente lo del piso B: #1277 midió que 4 bloques y 1 marca cambiarían si la máscara de cirro también se aplicara allí, y no lo aplicó.]

| ID | Qué | Gravedad | Estado | Dónde |
|---|---|---|---|---|
| R14FAB-105 | una caja Landsat con cirro (bit 2 de QA_PIXEL) se rotula «cero» y «caja despejada» | 3 (3) | VIGENTE; Nicolás decidió el 2026-12-10 que el cirro cuenta como nube (decisión 4) | `swir/lector_landsat.py:48`, `:397` |
| R14FAB-106 | un `git commit` fallido de la semanal termina en un paso verde sin publicar nada | 2 (3, SOSPECHA) | VIGENTE hasta su PR; arreglo aprobado el 2026-12-10 (decisión 1; antes: «arreglo propuesto») | `.github/workflows/audit-weekly.yml:108`, `:114`, `:116` |
| R14FAB-101 | una pasada repetida con dos VRP queda con el menor en la semanal y con el último en la vigilancia | 2 (5) | VIGENTE hasta su PR; arreglo aprobado el 2026-12-10 (decisión 2; antes: «arreglo propuesto») | `scripts/perdidas_aceptadas.py:110`; `scripts/vigilancia_sombra.py:240` |
| R14FAB-104 | con 1 a 12 píxeles nublados la fracción se redondea a 0 y el cero sale limpio | 2 (3) | VIGENTE hasta su PR; arreglo aprobado el 2026-12-10 (decisión 3; antes: «arreglo propuesto») | `swir/correr.py:52`; `frontend/swir.js:103` |
| R14FAB-102 | un entero JSON enorme hacía caer la importación de la semanal y las vigilancias | 2 (4) | CERRADO en #1273 (`1600b3b43`) | `scripts/perdidas_aceptadas.py` (`vrp_valido`) |
| R14FAB-108 | un VRP `Infinity` o `NaN` dejaba una pasada juzgada para siempre | 2 (5) | CERRADO en #1273 (`1600b3b43`) | `scripts/perdidas_aceptadas.py` (`vrp_valido`) |
| R14FAB-103 | la validación de fecha acepta `2026-99-99 88:77`; la alerta sigue como flag | 1 (2) | VIGENTE hasta su PR; aprobado el 2026-12-10 para el PR de detalles (decisión 5; antes: «propuesto en el PR de detalles») | `scripts/perdidas_aceptadas.py:83`; `scripts/vigilancia_sombra.py:229` |
| R14FAB-111 | el esquema no dice que `n_pix_dudosos_planck` en `null` es «no medido» | 1 (1) | VIGENTE hasta su PR; aprobado el 2026-12-10 para el PR de detalles (decisión 5; antes: «propuesto en el PR de detalles») | `docs/SWIR_ESQUEMA.md:70` |
| R14FAB-107 | la página SWIR no encuentra sus datos si se sirve el repo desde su raíz en local | 1 (1) | LÍMITE, aceptado el 2026-12-10 (decisión 6; antes: «VIGENTE; propuesto aceptarlo») | `frontend/swir.js:508` |
| R14FAB-112 | el estado de hallazgos daba VIGENTES cuatro arreglos de la ronda 13 ya en `main` | 1 (1) | se corrige en el PR de esta acta (decisión 7) | `docs/ESTADO_HALLAZGOS_CODEX.md` |
| R14FAB-109 | repetir la semanal abría otro aviso FUERA_DE_BANDA | 1 (1) | CERRADO en #1273 (`1600b3b43`) | `.github/workflows/audit-weekly.yml` |
| R14FAB-110 | el aviso semanal no distinguía el resultado del runner del publicado | 1 (1) | CERRADO en #1273 (`1600b3b43`) | `.github/workflows/audit-weekly.yml` |

## Acta

Aprobada por Nicolás el 2026-12-10 con todas las recomendaciones (antes: «Propuesta el 2026-12-10, salvo la decisión 4,
ya tomada por Nicolás»). Ninguna decisión toca `pipeline/process_*.py`,
`pipeline/store.py` ni `pipeline/profiles/mirova_equivalent.yaml`: ninguna pide A45, y ninguna cambia la vía ni la
vista clon. Cada arreglo va en su propio PR con prueba que falla antes y verificador limpio con mutaciones, salvo los
detalles de la decisión 5, que van juntos. Los costos son estimaciones del tamaño del cambio, no mediciones.

| # | Decisión | Recomendación | Propuesta | Responsable, costo, límite y revisión |
|---|---|---|---|---|
| 1 | R14FAB-106 | arreglar con prueba | `git commit ... \|\| exit 1` en el paso de `audit-weekly.yml`, para que un commit fallido deje el paso en rojo como antes de #1270 | sesión del loop; costo: una línea y una prueba; el repositorio de prueba con un pre-commit que falla de `g106/` del verificador sirve de rojo (hoy sale 0) |
| 2 | R14FAB-101 | arreglar con prueba | que el lector estricto de la vigilancia (`leer_juzgadas`) caiga ante una pasada repetida con VRP o motivo distintos, como ya cae ante cualquier entrada mal escrita (su comentario: «mejor que el script caiga»); la misma pasada anotada idéntica dos veces se acepta una vez, como en la semanal. Alternativa: que la vigilancia también se quede con el menor | sesión del loop; costo: unas cinco líneas y una prueba con el caso de 1 y 50 MW de `repro_p5.py`; con cualquiera de las dos, la vigilancia nunca queda más callada que la semanal |
| 3 | R14FAB-104 | arreglar con prueba | no redondear a 0 una fracción nublada mayor que 0: publicar también el número de píxeles nublados y que `frontend/swir.js` decida «cero_dudoso» con ese conteo (o redondear hacia arriba) | sesión del loop; costo: unas pocas líneas en `swir/correr.py` y `frontend/swir.js` y una prueba con 1 y 12 píxeles nublados (`swir_marca.js` del verificador); sólo la capa SWIR, la vista clon no cambia |
| 4 | R14FAB-105: ¿el cirro cuenta como nube para el rótulo de la capa SWIR? | **decidida por Nicolás el 2026-12-10: «sí, el cirro cuenta como nube»** | arreglar con prueba: en Landsat, el bit 2 de QA_PIXEL (cirro) también marca la caja como «con nube, no descarta calor», el lado prudente, igual que Sentinel-2. Lo que eso cambie en el piso B (que también usa la máscara de nube) se mide y se decide aparte | sesión del loop; costo: el lector guarda el cirro, el rótulo lo usa, y se cambia la prueba que hoy fija «nube sólo bit 3» (`tests/test_swir_leer_s216.py:479`); antes de tocar la máscara que entra al piso B, medir cuántas escenas cambian y llevarlo a Nicolás |
| 5 | R14FAB-103 y 111 | arreglar en un PR de detalles | 103: validar el calendario de `fecha_utc` (con `datetime.strptime`) en `_valida` y en `leer_juzgadas`; así la semanal avisa y la vigilancia cae ante una fecha que nunca calzaría, en vez de dar por aplicada una aceptación que no se aplica. 111: una línea en `docs/SWIR_ESQUEMA.md`: `null` es «no medido», 0 es «medido sin dudosos» | sesión del loop; costo: dos líneas de código, una prueba con `2026-99-99 88:77` y una línea de documento. Son baratos y quitan dos confusiones a quien lee el registro o el JSON |
| 6 | R14FAB-107 | aceptar como límite | no se toca: el sitio publicado resuelve la ruta (Pages copia `frontend/` a la raíz), sólo falla sirviendo el repo desde su raíz en local, y la página avisa que no hay datos | sin costo; se revisa si cambia `pages-deploy.yml` o la ruta de `swir.js` |
| 7 | R14FAB-112 | arreglar | hecho en el PR de esta acta: R13FAA-102, 106, 107 y 108 pasan a cerrados con nota fechada y el texto viejo conservado (A113), en `docs/ESTADO_HALLAZGOS_CODEX.md` y en el acta de la ronda 13 | S217; sin costo adicional |
| 8 | R13FAA-102 en MODIS (pregunta de #1257, si no la respondiste ya ahí): ¿piso de fecha también para la frontera del día de MODIS? | dejar MODIS sin piso | no se toca. La frontera de datos de MODIS es 2026-10-31 12:35 y el piso sería 2026-11-14 (`DIA_DESDE` MODIS 2026-11-21 menos 7 días); hay 325 records MODIS diurnos de los 11 Tier A antes del piso, y el piso sacaría de la semanal 9 alertas MODIS diurnas de MIROVA de Chillán (2 al 13-nov) que tienen record nuestro, 8 con VRP positivo (descripción de #1257). Esa historia diurna es legítima y contigua, y el verificador de #1257 respalda dejarlo así | aprobada por Nicolás el 2026-12-10: MODIS sin piso queda como LÍMITE (antes: «Nicolás decide»); sin costo; una prueba de #1257 ya fija «MODIS sin piso» |
| 9 | Ronda 14 | terminarla | terminada al aprobar estas decisiones: aprobada el 2026-12-10 | Nicolás |

## Qué obliga a repetir parte de esta ronda

| Cambio futuro | Repetir |
|---|---|
| Cambiar cómo se leen o validan las pérdidas aceptadas (`scripts/perdidas_aceptadas.py`, `leer_juzgadas`, `juzgada`) | R14FAB-101, 102, 103 y 108: `repro_p5.py` del verificador y `medir_perdidas.py` de Codex |
| Cambiar el paso que commitea y empuja la semanal | R14FAB-106: `g106/` del verificador |
| Cambiar la máscara de nube, el cálculo de `frac_nube_caja` o el rótulo de un cero en la capa SWIR | R14FAB-104 y 105: `swir_marca.js` del verificador, `medir_swir.py` y `medir_nube_landsat.py` de Codex |
| Cambiar cómo Pages publica `frontend/` o la ruta de datos de `swir.js` | R14FAB-107: `medir_publicacion_js.js` de Codex |
| Cambiar cuándo la semanal abre o comenta el aviso FUERA_DE_BANDA | R14FAB-109 y 110: las pruebas de #1273 |
