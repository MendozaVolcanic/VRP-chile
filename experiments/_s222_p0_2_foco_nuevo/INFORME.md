# Aviso de «foco nuevo» por celda o por sector: tasa medida y recomendación (S222, P0 (2) del plan S196)

Sin cambio de la detección ni de valores publicados: análisis retrospectivo de los records de la vía en
`data/mirova_equivalent/` de los 11 Tier A, en `origin/main` `bbed6f6ab` (2026-12-13), desde el 2025-02-15. Va al
perfil experimental, no a la réplica (`docs/MISSION.md`). Preregistro sellado antes de correr: `PREREGISTRO.md`
(sha256 en `PREREGISTRO.sha256`, commit `9ab46810e` de la rama `s222-p0-2-foco-nuevo`, subido antes de la corrida).
Cada cifra sale de `salida_foco_nuevo.txt` (corrida sellada), `salida_posthoc_edificio.txt` (análisis posterior,
declarado como tal) o `resultado.json`; ninguna se transcribió a mano fuera de esas salidas. Las rutas sin carpeta son
de `experiments/_s222_p0_2_foco_nuevo/`.

## 0. Respuesta corta

- **Por la regla sellada, ninguna de las 18 combinaciones sirve como aviso** (ninguna UTIL_AVISO). Sin persistencia
  (M 1) la tasa es inmanejable: 6,65 a 7,38 avisos por volcán y mes en celdas, hasta 17,27 en Lastarria. Con
  persistencia (M 2 o 3) la tasa media baja a 0,20 o menos y queda revisable a mano en las 12 combinaciones con M 2
  o 3 (veredicto INVENTARIO, igual que sector con M 1), pero los avisos no se juntan alrededor de los episodios con fecha de terreno más que en
  cualquier otro tramo del mismo volcán: nunca hay dos episodios CREÍBLE en la misma combinación.
- **La combinación que elige la regla es celda, N 60, M 2 (INVENTARIO)**: 0,17 avisos por volcán y mes de media,
  0,51 como máximo (Lastarria). La eligió por un único episodio CREÍBLE, Láscar (E5), y ese CREÍBLE no es volcánico:
  sus dos avisos están en «resto», a 20,5 y 20,9 km del cráter (`salida_foco_nuevo.txt`), fuera de cualquier edificio.
- **Lo que deja ver el análisis posterior (no preregistrado)**: 33 de los 46 avisos de celda N 30, M 2 caen fuera del
  edificio (más de 10 km del cráter), y muchos son la misma casilla que vuelve cada pocos meses (Láscar a ~21 km,
  Copahue a ~24 y ~26 km, Planchón-Peteroa a ~20 km). Limitado al edificio quedan **13 avisos en unos 21 meses en los 11
  volcanes** (0,06 por volcán y mes), 11 en zonas que ya habían alertado alguna vez antes y 2 en zonas nunca vistas
  desde 2025-02-15 (Lastarria, flanco a 2,0 km, 2026-03-29; Llaima, 4,6 km, 2025-06-15).
- **Episodios**: el aviso no se adelanta a nada. En Chillán (E2) marca una casilla nueva a 2,1 km del cráter la noche
  del 2026-09-27, dos días después de la incandescencia en cámaras (T0 09-25) y cuando MIROVA y producción ya veían
  calor en el cráter desde el 09-04 (estudio de anticipación). En Villarrica (E3) marca el cráter el 2026-05-10, la
  misma noche que MIROVA. Lo útil, si algo, es el **dónde**: una casilla nueva dentro del edificio, no el **cuándo**.
- **Recomendación**: mostrarlo en la pestaña Laboratorio sólo como **inventario de zonas nuevas para revisar a mano**,
  no como aviso ni con color de alerta: celda de 1 km, M 2 de K 7, limitado al edificio (10 km provisional, o el radio
  que fije D-H), con N 30 (13 entradas en 21 meses) o N 60 (6 entradas). La regla sellada elige N 60; yo prefiero N 30
  porque el desempate de la regla lo decidió un CREÍBLE espurio fuera del edificio, y con N 30 entran los regresos del
  cráter tras un mes callado (Villarrica, Isluga, Planchón-Peteroa), que un geólogo querría ver. El límite al edificio
  es posterior a ver los datos: antes de mostrarlo como algo más que inventario hace falta medirlo de nuevo en
  prospectiva.

## 1. Qué se midió (definición sellada)

- **Fenómeno.** Un foco nuevo en otra parte del edificio (fisura, domo, fumarola que se calienta) se pierde en la
  publicación de la réplica, que da una posición y una potencia por pasada (regla «radiante», D8'; suma de
  alertados, D32). La partición por sectores (#1323, #1326) dice dónde cae cada alertado; el aviso pregunta si
  aparece calor donde no lo había.
- **Unidad celda**: casilla de 1 × 1 km desde el cráter, con vecindad 3 × 3 (el centro de un píxel cambia de casilla
  entre pasadas). **Unidad sector**: cráter, cada campo geotermal, agua, vegetación, flanco y resto
  (`config/areas_laboratorio.yaml`).
- **Inicio** en la noche d: la unidad alerta en d, su vecindad no alertó en las N noches previas (con al menos N/2
  observadas), y la vecindad alerta en al menos M de las noches [d, d + 6]. Las celdas con inicio la misma noche y
  contiguas son un aviso.
- Barrido N 30, 60, 90 y M 1, 2, 3 en las dos unidades. Vara: episodios E1 a E5 con fecha de terreno y controles C1 y
  C2 del estudio de anticipación (`experiments/_s221_anticipacion/PREREGISTRO.md` §7), ventana [T0 − 30, T0 + 60] y
  placebo con todas las ventanas de 91 noches del mismo volcán fuera de las de episodio.
- Criterios: C1 carga (media ≤ 1 por volcán y mes, ningún volcán sobre 3), C2 reducción (10 veces bajo celda N 30
  M 1), C3 aviso en al menos 2 episodios y la mitad, C4 al menos 2 episodios CREÍBLE (p < 0,10).

## 2. Resultado sellado (`salida_foco_nuevo.txt`)

| combinación | media | máx | veredicto | episodios con aviso (estado, avisos, p) |
|---|---|---|---|---|
| celda N 30 M 1 (referencia) | 7,38 | 17,27 | NO_REVISABLE | E1 AZAR (19; 0,12), E2 AZAR (11; 0,87), E3 AZAR (6; 0,80), E4 CREÍBLE (10; 0,00), E5 AZAR (41; 0,91), C1 AZAR (19; 1,00), C2 AZAR (3; 1,00) |
| celda N 30 M 2 | 0,20 | 0,48 | INVENTARIO | E2 AZAR (1; 0,28), E3 AZAR (1; 0,47), E5 AZAR (2; 0,17) |
| celda N 60 M 2 (**elegida por la regla**) | 0,17 | 0,51 | INVENTARIO | E2 AZAR (1; 0,30), E5 CREÍBLE (2; 0,09) |
| celda N 90 M 2 | 0,15 | 0,37 | INVENTARIO | E2 AZAR (1; 0,33), E5 CREÍBLE (2; 0,00) |
| sector N 30 M 1 | 0,72 | 1,40 | INVENTARIO | los 7 con aviso, todos AZAR (p 0,23 a 1,00) |
| sector N 90 M 1 | 0,24 | 0,48 | INVENTARIO | E3 AZAR, E4 AZAR, **C2 CREÍBLE (2; 0,08)** |

Las 18 filas están en `salida_foco_nuevo.txt`. Lo que dicen:

1. **La persistencia hace casi todo el trabajo.** De M 1 a M 2 la tasa media de celdas cae de 7,38 a 0,20 (N 30);
   subir N de 30 a 90 casi no la mueve (7,38 a 6,65 con M 1). La mayoría de los «focos nuevos» de una sola noche son
   píxeles sueltos en el resto de la grilla de 51 km.
2. **Los avisos no son más frecuentes alrededor de los episodios.** Con M 1 hay muchos avisos en cada ventana, pero
   tantos como en cualquier tramo de 91 noches (p 0,12 a 0,91), salvo Villarrica E4 (10 avisos, p 0,00), casi todos en
   vegetación, agua y resto a 7 a 25 km del cráter (uno en el cráter). Con M 2 o más, a lo sumo dos avisos por
   episodio.
3. **Un control enciende el método**: Cordón Caulle C2 (enjambre sin superficie) sale CREÍBLE en sector N 90 M 1, con
   dos avisos en agua y vegetación a 25 y 39 km. Es la alarma que el preregistro pedía mirar: el placebo por volcán no
   basta cuando los avisos lejanos dependen de la estación (incendios de verano, lagos).
4. **Todas las noches cuentan como observadas** (667 de 667 en los 11 volcanes): la vía escribe un record por pasada
   aunque esté vacía, y una noche nublada no se distingue de una despejada sin calor. La exigencia de N/2 noches
   observadas no filtra nada; «sin historia» quiere decir «sin alertas», no «mirado y frío».

## 3. Análisis posterior, limitado al edificio (`salida_posthoc_edificio.txt`, no preregistrado)

Escrito después de ver la corrida sellada; no cambia el veredicto. Edificio: celda con su alertado más caliente a
10 km o menos del cráter (radio de flanco provisional de los 11); sector cráter, flanco o geotermia.

| combinación | avisos en total | en el edificio | media | máx | vuelven | nunca vistas |
|---|---|---|---|---|---|---|
| celda N 30 M 1 | 1.682 | 263 | 1,15 | 2,46 | 121 | 142 |
| celda N 30 M 2 | 46 | 13 | 0,06 | 0,14 | 11 | 2 |
| celda N 60 M 2 | 36 | 6 | 0,03 | 0,15 | 4 | 2 |
| celda N 90 M 2 | 30 | 3 | 0,01 | 0,05 | 1 | 2 |
| sector N 30 M 2 | 23 | 7 | 0,03 | 0,10 | 7 | 0 |

«Vuelve»: la vecindad ya había alertado alguna vez antes de la base de N noches. «Nunca vista»: nunca desde el
2025-02-15.

Los 13 avisos en el edificio de celda N 30 M 2: Isluga cráter 2026-02-26 y 06-09; Lastarria flanco 2026-03-29
(2,0 km, nunca vista), 08-22 (9,7 km) y 10-14 (2,6 km); Planchón-Peteroa cráter 2026-01-12; Nevados de Chillán cráter
2026-08-17 (0,7 km) y 09-27 (2,1 km); Llaima 2025-06-15 (4,6 km, nunca vista); Villarrica cráter 2025-12-04, 2026-02-18
y 05-10; Cordón Caulle, campo geotermal El Azufral, 2026-10-20.

Lectura:

- En Chillán los dos avisos del edificio rodean la fase efusiva (E2): 0,7 km el 08-17, 39 días antes de T0, y 2,1 km
  el 09-27, dos días después. En ese volcán el placebo da p 0,00 porque no hay otro aviso en el edificio en 21 meses;
  con un solo volcán y un solo episodio es un caso, no una demostración.
- Ninguno se adelanta a MIROVA: los alertados son los de producción, que replica a MIROVA.
- En Villarrica los tres avisos son el mismo cráter que vuelve tras un mes callado; es información de seguimiento
  (el lago de lava se reactiva), no un foco en otra parte del edificio.
- Fuera del cráter, en 21 meses: tres en el flanco de Lastarria (uno nunca visto, a 2,0 km, cerca del campo
  fumarólico 1 pero fuera de su círculo) y uno en El Azufral. Son pocos y se pueden mirar uno por uno contra Sentinel 2
  o Landsat.

## 4. Recomendación

1. **N y M**: celda de 1 km, **M 2 de K 7**. N 30 si se quieren ver también los regresos del cráter tras un mes
   callado (13 entradas en 21 meses en el edificio); N 60, el elegido por la regla sellada, si sólo interesa lo que
   estuvo callado dos meses (6). Recomiendo N 30 (§0).
2. **Pestaña Laboratorio**: sí, pero sólo como **inventario de zonas nuevas por revisar a mano**, limitado al
   edificio, con la fecha del primer calor, el sector, la distancia, «vuelve» o «nunca vista» y un enlace a la imagen
   SWIR más cercana. Sin color de alerta y sin la palabra «aviso»: la medición no muestra relación con los episodios
   más allá del azar, y el límite al edificio se fijó después de ver los datos.
3. **Antes de llamarlo aviso**: medirlo en prospectiva con el límite al edificio sellado (desde hoy hasta tener al
   menos dos episodios nuevos con fecha de terreno), y agregar la nubosidad de ERA5 que ya cachea
   `experiments/_s221_series/` para que «sin historia» exija noches despejadas.
4. **Lo que este aviso no puede hacer**: marcar un foco que el detector de producción no alertó. Un foco escondido por
   el umbral fuera de la región sensible (P0 (3) y (4) del plan S196) nunca lo dispara.

## 5. Verificación

Verificador limpio en otro modelo (subagente Sonnet, sin este contexto), según el §6 del preregistro. Escribió sus
caminos de ruptura antes de abrir ninguna salida del autor (`verificador/caminos.md`, sha256 `bb48986a...`, 2026-12-13
15:46:48 UTC) y rehízo todo con scripts propios que no importan `foco_nuevo.py` (`verificador/verif.py`, `calc.py`,
`comp.py`, `lect.py`). Informe: `verificador/INFORME_VERIFICADOR.md`.

- **Código**: 324 comparaciones sin ninguna diferencia (avisos, noches evaluables y p del placebo de las 18
  combinaciones en los 11 volcanes y los 7 episodios). Las cifras que se le pidieron (celda N 30 M 2, media 0,202 y
  máximo 0,482; sector N 30 M 1, media 0,724 y máximo 1,399; E2 1 aviso, p 0,280; E3 1 aviso, p 0,466) coinciden.
- **Lectura** (H1 a H3), la misma de este informe: (H1) las 667 noches salen observadas porque la vía escribe un record
  por pasada aunque esté vacía, así que la exigencia de N/2 noches no filtra nada y el docstring de `inicios` promete
  una protección contra rachas nubladas que no opera (el código sellado no se edita; queda dicho aquí); (H2) 24 de los
  36 avisos de celda N 60 M 2 caen en «resto», a 12 a 32 km; (H3) el único CREÍBLE que sostiene la elección de la
  regla es Láscar E5 a 20,5 y 20,9 km, y el control C2 sale CREÍBLE en sector N 90 M 1 sin que la salida lo marque.
- **Menores**: (H5) la referencia de C2 tiene vecindad y agrupación, a diferencia de `m0d`, y por eso es más exigente
  que lo descrito; sólo sector N 30 M 1 queda en el borde (0,724 contra 0,738) y su veredicto no cambia; (H4) las
  ventanas del placebo se solapan, así que los p tienen menos resolución de la que aparentan; (H6) T0 es fecha
  calendario y la noche es UTC menos 12 h, desfase de 0 a 1 día frente a 91; (H7) en celda, el sector y la distancia
  de un aviso son los de su píxel más caliente aunque la agrupación toque dos sectores.
- Ninguno cambia un veredicto. La causa del calor en «resto» (salares, faenas, bordes de nube) no se investigó
  (SIN DATO en los dos informes).

## 6. Archivos

- `PREREGISTRO.md`, `PREREGISTRO.sha256`: sello (commit `9ab46810e`).
- `foco_nuevo.py`, `test_foco_nuevo.py` (7 casos sintéticos, pasan): analizador sellado y su prueba.
- `salida_foco_nuevo.txt`, `resultado.json`: corrida sellada (resultado.json trae por combinación las tasas por
  volcán, los episodios con sus avisos y la lista de avisos de la combinación elegida).
- `posthoc_edificio.py`, `salida_posthoc_edificio.txt`: análisis posterior.
- `verificador/`: informe, caminos de ruptura y scripts del verificador limpio (sus pickles intermedios quedan fuera
  de git, en `D:\vrp-trabajo\temporales\s222_p0_2\verificador\`).
- Fuera de git: `D:\vrp-trabajo\temporales\s222_p0_2\avisos_todos.csv.gz` (los avisos de las 18 combinaciones; se
  regenera con `python experiments/_s222_p0_2_foco_nuevo/foco_nuevo.py`).
