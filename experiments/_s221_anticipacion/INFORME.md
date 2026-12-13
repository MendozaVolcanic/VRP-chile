# ¿Podemos detectar anomalías térmicas antes que MIROVA? Estado de los umbrales y estudio de anticipación (S221)

Sin cambio de la detección ni de valores publicados: es un análisis retrospectivo sobre datos de `origin/main` en
`fc2ceba20` (2026-12-13), que `datos/regenerar_datos.sh` vuelve a copiar (180 MB, fuera de git). Cada cifra sale de un
script con su salida al lado; la ruta va junto a la cifra. Las rutas sin carpeta son de
`experiments/_s221_anticipacion/`. Preregistro sellado antes de correr: `PREREGISTRO.md` (§10, sha256).

## 0. Respuesta corta

**Todavía no se puede afirmar. Hoy la respuesta honesta es «no demostrado»: en el mejor caso, una noche antes, en un
solo episodio.**

- **Resultado por la regla sellada: «SÍ por la regla»** (2 de 4 episodios evaluables con anticipación «creíble» del
  umbral bajo del cráter; `salida_anticipacion.txt`). Ese resultado queda escrito tal cual, pero **no resiste la
  revisión noche a noche** y la lectura honesta es **0 a 1 noche en 1 de 4 episodios**:
  - Chillán, junio (E1): los «28 días» son un artefacto del borde de la ventana. MIROVA ya había alertado el 13 de
    mayo, tres noches antes de que empezara la ventana de búsqueda.
  - Chillán, fase efusiva (E2): los «5 días» los abre una sola noche MODIS aislada (30 de agosto, margen 0,80) seguida
    de tres noches frías. La racha de calor real empieza el 3 de septiembre, **una noche antes** que MIROVA (4 de
    septiembre), con margen 1,00, justo en el umbral.
  - El «costo cero» de la regla salió de pocas noches tranquilas (55 en Chillán, 5 en Villarrica). Medido sobre 354
    noches tranquilas de Chillán, el mismo umbral bajo da **1,4 noches falsas por mes y una falsa alarma sostenida por
    año** (análisis posterior, declarado como tal).
- En Villarrica, los umbrales más bajos no ganan nada: o ven la misma noche que MIROVA (E3), o ya estaban encendidos
  antes del episodio (E4).
- El laboratorio real (zona A, piso 0,0025) quedó «ya encendido» en tres de los cuatro episodios: antes del episodio
  ya publicaba calor en el 23 al 43 % de las noches. Es su costo en falsas alarmas visto de otro lado: no deja
  distinguir una «primera noche». La guardia K no cubre ningún episodio: empezó en noviembre de 2026.
- **Lo que sí aparece con claridad, y no es del experimental: el satélite ve antes que las cámaras.** MIROVA y
  producción (el mismo código, la misma noche) vieron el primer calor del cráter 21 a 28 días antes del primer indicio
  reportado en terreno en tres de los cuatro episodios evaluables (§2.3). Eso es una capacidad del monitoreo térmico
  satelital, no una ventaja sobre MIROVA.
- El verificador limpio llega a lo mismo por su cuenta, y agrega un placebo: las rachas del umbral bajo aparecen
  antes de un inicio de MIROVA tan seguido como en noches tranquilas cualquiera (50 a 60 % contra 49 a 57 %).
- **Por qué no se adelanta**: en los episodios medidos, el cambio de fase llega como un salto del calor del cráter, de
  la mitad del umbral a saturado de una noche a otra, no como una subida lenta que un umbral más bajo pueda
  adelantar (figura). Antes del salto hay parpadeos aislados que MIROVA también publica.

## 1. Estado del arte de los umbrales en VRP Chile (una página)

| control | qué hace | qué se midió | resultado | fuente (verificada) |
|---|---|---|---|---|
| **Producción («la vía»)** | código operacional de MIROVA en los tres sensores; umbral contextual del `.m` con pisos 0,003 en la región sensible | paridad con MIROVA | por diseño ve lo mismo que MIROVA; publica algo en 8,26 % de las noches en que MIROVA miró y no vio nada (127 de 1.538) | `experiments/_s196_lab_piso/salida_tasas_calibrar_s203.txt` (origin/main), fila «control» |
| **Laboratorio, zona A** (`pipeline/profiles/laboratorio.yaml`; `piso_zona_a` y `s_zona_a` en `pipeline/mirova_v750_codigo.py:942,951`) | dentro del círculo del cráter, multiplicador s 3 (no 5) y piso 0,0025 (no 0,003); sólo de noche; no corre en ningún workflow | tasa de publicación en noches negativas limpias; vara NHI (SWIR) | publica en 24,77 % de las noches sin MIROVA (381 de 1.538); contra NHI **NO CUMPLE**: exceso significativo sólo en Planchón-Peteroa (4 de 12 contra 2 de 45, p 0,015, tras la corrección S204), hacían falta 4 volcanes; la persistencia no supera al sorteo | misma salida, fila 0,0025; `experiments/_s196_lab_piso/salida_nhi_s203.txt` y `RESULTADO_NHI_S203.md` (cabecera S204) |
| **Laboratorio, segundo intento con vara SWIR** (S220, #1304) | mismas noches juzgadas con Sentinel 2 a 20 m | vía rápida en Chillán y Villarrica | **no informativa**: en Villarrica 1 confirmada de 10 juzgadas (6 eran días sin fuente visible en el cráter); Chillán no evaluable. La prospectiva (tandas desde el 2026-11-27 hasta el 2027-04-30) sigue en curso y **no se abrió** | `D:\vrp-trabajo\temporales\s220\lab_umbrales_swir\via_rapida\resumen_via_rapida.txt`; `INFORME_VIA_RAPIDA.md`; `CALENDARIO_PROSPECTIVA.md` |
| **Guardia K** (`pipeline/profiles/guardia_k_viirs.yaml`, `guardia_k_modis.yaml`) | el detector anterior (N·σ con piso C1, sin Test 1 integrado), sólo de noche, en carpeta aparte; no publica | Las Sopas, Cordón Caulle | **la guardia ve Las Sopas y producción no**: guardia K VIIRS, píxel a menos de 0,4 km en 10 noches distintas desde el 2026-11-03, contra 0 en los 17 puntos de control; producción, 0 de 7.367 pasadas nocturnas | `D:\vrp-trabajo\temporales\s220\senal_persistente\p8_salida.txt` l. 14 y 55; `p7_salida.txt` l. 15 |
| **Apilado de noches (Las Sopas)** | sumar cientos de noches de verano en el píxel | exceso de I04 menos I05 | +0,81 K en verano (IC +0,66 a +0,98), bajo cualquier umbral por pasada | `D:\vrp-trabajo\temporales\s220\senal_persistente\INFORME_SOPAS_VIIRS.md` (tabla estacional) |
| **Perfil `experimental`** (sombra C0) | detector anterior congelado | sin cron desde el 2026-11-23 | serie congelada; no sirve para episodios nuevos | `D:\vrp-trabajo\temporales\s220\estado_experimental\INFORME.md` §1 |

Lectura en una línea: hay **controles de umbral reales** (zona A, guardia K, apilado) y todos **ven más calor que
MIROVA**. Ninguno ha probado aún que ese calor extra sea volcánico y útil: NHI no lo confirmó, el SWIR no puede ver
calor de baja temperatura por física, y la prospectiva SWIR termina en abril de 2027.

## 2. Estudio de anticipación

### 2.1 Cómo se hizo (antes de mirar)

- Preregistro con sha256 del analizador, de su prueba sintética y de la lista de episodios
  (`PREREGISTRO.md` §10). La prueba sintética pasa (rampa conocida, control margen 1,0 = producción).
- Episodios con fecha independiente del satélite térmico (cámaras, explosiones, cambio de alerta), de reportes de
  SERNAGEOMIN, SEGEMAR y prensa que los cita (`fuentes_episodios\EPISODIOS_FUENTES.md`). Regla para T0: el primer
  indicio en superficie. La lista se fijó antes de correr: E1 y E2 Chillán (2026-06-15 y 09-25), E3 y E4 Villarrica
  (06-03 y 08-16), E5 Láscar (02-09), y dos controles sin superficie (C1 Tupungatito, C2 Cordón Caulle).
- Detectores por noche: MIROVA (tabla), producción, guardia K, laboratorio real (brazo p250, hasta el 2026-11-26) y un
  **umbral más bajo emulado** en el cráter con el «margen» que cada pasada de producción guarda (contraste dividido por
  umbral en el 7 × 7 del cráter; 1 = alerta): fijos 0,8 y 0,6, y calibrados al cuantil 95 y 99 del tiempo tranquilo.
- Costo: noches con señal y falsas alarmas sostenidas en tiempo tranquilo del mismo volcán.

### 2.2 Resultado sellado (`salida_anticipacion.txt`, `salida\resultado.json`)

Fechas: primera noche con alerta / primera noche de una racha (3 noches en 7).

| episodio | T0 (terreno) | MIROVA | producción | umbral bajo q99 (0,73) | laboratorio p250 | guardia K |
|---|---|---|---|---|---|---|
| E1 Chillán, explosiones | 06-15 | 06-15 / sin racha | 05-18 / sin racha | 05-18 / 05-18 «CREÍBLE» | ya encendido (23 %) | sin datos |
| E2 Chillán, fase efusiva | 09-25 | 09-04 / 09-27 | 09-04 / 09-13 | 08-30 / 08-30 «CREÍBLE» | ya encendido (37 %) | sin datos |
| E3 Villarrica | 06-03 | 05-10 / 05-10 | 05-10 / 05-10 | 05-10 / 05-10 (igual) | 05-04 / 05-10 (sin costo medible) | sin datos |
| E4 Villarrica | 08-16 | 07-19 / 08-12 | 07-19 / 08-12 | ya encendido (25 %) | ya encendido (43 %) | sin datos |
| E5 Láscar | 02-09 | ya alertaba al empezar la referencia | ya encendido (92 %) | ya encendido | no evaluable | sin datos |
| C1 Tupungatito, C2 Cordón Caulle | 02-01, 01-07 | calor crónico | ya encendido | ya encendido | | |

Regla §6: 4 evaluables, 2 «creíbles» en el detector primario → **SÍ por la regla**. Control del instrumento: producción
igual a MIROVA en E2, E3 y E4; **falla en E1** (producción 28 días antes), lo que según el preregistro obliga a
investigar antes de leer.

### 2.3 Investigación posterior (no preregistrada, declarada)

`investigacion\i1_noches.py` → `i1_salida.txt` (noche a noche) e `investigacion\i2_costo_ampliado.py` →
`i2_salida.txt` (costo sobre más noches).

1. **E1 es un artefacto del borde.** El 2026-05-13 MIROVA ya publicó 0,06 MW a 0,38 km del cráter, tres noches antes
   del inicio de la ventana (05-16). La «primera noche» de producción (05-18) es otra pasada de 0,06 MW, justo sobre el
   piso de 0,05 MW con que se cuenta VIIRS 375 (D-9), en una pasada que la tabla de MIROVA no lista (verificador). El margen del cráter en mayo oscilaba entre
   0,4 y 1,15: el volcán estaba al borde del umbral desde antes, y la ventana de 30 noches eligió la fecha.
2. **E2 se reduce a una noche.** La racha del umbral bajo la abre la pasada MODIS Terra de la noche del 08-30
   (margen 0,80), seguida de tres noches bajo 0,5. La racha real empieza el 09-03 (margen 1,00, sin publicación de
   producción) y sigue el 09-04 (1,33, MIROVA y producción alertan) y el 09-05 (0,97). Además, MIROVA tenía alertas el
   08-17 y 08-19 (línea base): el calor del cráter parpadeaba desde mediados de agosto.
3. **El costo cero no está medido en la corrida sellada.** Con 55 noches tranquilas en Chillán y 5 en Villarrica, cero
   falsas alarmas sostenidas no prueba nada. Sobre 354 noches tranquilas de Chillán (2025-02-14 a 2026-03-05; sin
   publicación de producción a ±15 noches como sustituto de MIROVA antes de 2026), el umbral bajo q99 (0,73) da 17
   noches con señal (1,44 por 30) y 1 falsa alarma sostenida (0,08 por 30; p de azar en 30 noches 0,08). En Villarrica,
   156 noches: 3 noches con señal (0,58 por 30) y 0 sostenidas. El «q99» de 55 noches resulta ser, en la muestra
   larga, un umbral de casi 5 % de noches falsas, no de 1 %.
4. **Satélite antes que las cámaras** (de la misma corrida): primera noche de MIROVA 21 días antes de T0 en E2, 24 en
   E3 y 28 en E4; 0 en E1. En racha (3 de 7): E3 24 días antes; E4 4 días antes; E2 2 días después en MIROVA y 12 antes
   en producción (producción publicó el 09-13, 09-14 y 09-17; la tabla de MIROVA sólo el 09-13).

### 2.4 Verificador limpio

Subagente Sonnet, effort high, que vio preregistro, código y salidas, no este informe
(`verificador/VEREDICTO.md`, scripts `v1` a `v10` en la misma carpeta). **Veredicto: la regla da SÍ, pero el SÍ no se sostiene; a lo más 1 noche en 1 de 4 episodios.**

- Sellos: los cuatro sha256 coinciden y la corrida se reproduce byte a byte (`cmp`). Recálculo independiente (otra
  fórmula solar, sin importar el analizador): coinciden las primeras noches de MIROVA y producción en E1 a E4, la
  racha q99, los umbrales y las 55 y 5 noches tranquilas.
- Sin discrepancias de gravedad 3 en el código: el defecto está en la regla. Gravedad 2: con 0 noches de línea base
  (E5, C1, C2) el detector queda OK con «primera noche» = inicio de la referencia; seis volcanes sin noches tranquilas
  (sin q99); la racha se compara con la primera noche simple de MIROVA. Gravedad 1: el T0 de E2 no sigue al pie de la
  letra la regla del §7 (las fuentes traen una columna de 380 m el 09-18); con T0 = 09-18 el umbral bajo no anticipa.
- E1: la «primera noche» de producción es una pasada VIIRS 375 de 0,06 MW que la tabla de MIROVA no lista (sin dato,
  no «no vio»); la racha q99 está al filo (0,737 contra 0,7298): con umbral 0,75 pasa a 12 días **después**.
- E2: la subida real es el 09-03 con margen 0,9985, una noche antes que MIROVA.
- p de azar = 0 es degenerado: con 0 cúmulos en 55 noches la cota de Poisson al 95 % da p ≈ 0,81; con 1 cúmulo en
  354 noches (i2) el intervalo llega a p ≈ 0,33 en 30 noches.
- **Placebo (no preregistrado)**: una racha q99 en las 30 noches previas aparece antes de 3 de 5 inicios de MIROVA en
  Chillán (60 %) y de 3 de 6 en Villarrica (50 %), y en noches tranquilas cualquiera en el 49 y el 57 %: **no hay
  elevación sobre el azar.**
- Recomendación del verificador antes de presentar cifras: enmienda fechada (cota de λ, ventana desde antes de la
  primera alerta de MIROVA, no contar la noche aislada que abre la racha, sólo pasadas que MIROVA también lista) y E2
  con T0 = 09-18. No se corrió: queda como enmienda fechada y propuesta en `ENMIENDA_PROPUESTA_2026-12-13.md`, sin rehacer la corrida
  sellada. Lo esperable es que no cambie la respuesta hacia «sí», porque el placebo ya no muestra señal.

## 3. Figura para lámina

`figura_anticipacion.png` (Chillán fase efusiva y Villarrica; los cuatro episodios en
`figura_anticipacion_todos.png`; la rehace `figura.py salida figura_anticipacion.png E2,E3`). Puntos grises: el calor nocturno más alto del cráter (margen, 1 =
umbral de MIROVA); línea punteada: el umbral bajo del cráter; marcas: noches con alerta de MIROVA, producción,
laboratorio y guardia K. Se lee el salto de la fase efusiva en T0 y los parpadeos aislados de antes. `figura.py` cambió después del sello sólo en presentación
(títulos, etiquetas, pie): su sha256 ya no es el del §10 del preregistro; no toca ninguna cifra.

## 4. Lo que se puede decir en público

**Sí**: «El monitoreo térmico satelital, el de MIROVA y el nuestro, vio el primer calor en el cráter tres a cuatro
semanas antes de que las cámaras reportaran incandescencia en Villarrica y en la fase efusiva de Nevados de Chillán.
Con el perfil experimental podemos bajar el umbral en el cráter y ver más calor que MIROVA; en los episodios de 2026
eso adelantó la alerta a lo más una noche, en uno de cuatro episodios, a un costo cercano a una noche falsa por mes.
Con cuatro episodios no podemos afirmar anticipación, y todavía estamos midiendo cuánto de ese calor extra es
volcánico.»

**No**: «Detectamos erupciones antes que MIROVA», «con días de anticipación», o cualquier cifra de 5 o 28 días.

## 5. Qué haría falta para responder de verdad

1. Más episodios con inicio limpio (volcán frío antes): con cuatro, y tres de ellos sobre volcanes que ya parpadeaban,
   no hay poder. La tabla de episodios OVDAS (decisión D4 de S190, nunca llenada) es la fuente natural.
2. Definir «inicio» por un cambio de régimen y no por la primera noche, porque Chillán y Villarrica parpadean semanas
   antes; por ejemplo, la primera semana con calor en la mayoría de las noches.
3. Medir el costo sobre un año entero de tiempo tranquilo por volcán, con la tabla de MIROVA (que empieza el
   2026-01-10) o con producción como sustituto, antes de elegir el umbral.
4. Apilado real tipo Las Sopas en las semanas previas (necesita los gránulos crudos; no cupo aquí): es la única vía
   que podría ver un calentamiento lento bajo el umbral.
5. Esperar la prospectiva SWIR (abril de 2027) para saber si el calor extra del laboratorio es una fuente caliente real.

## 6. Archivos

En `experiments/_s221_anticipacion/`: `PREREGISTRO.md` (+ `PREREGISTRO.sha256`), `anticipacion.py`,
`test_anticipacion.py` (prueba sintética; necesita `datos/volcanoes.yaml`, la copia `datos/regenerar_datos.sh`),
`episodios.csv`, `figura.py`, `salida_anticipacion.txt`, `salida/`, `investigacion/` (análisis posteriores, no
sellados), `fuentes_episodios/EPISODIOS_FUENTES.md`, `verificador/` (veredicto y scripts del verificador),
`ENMIENDA_PROPUESTA_2026-12-13.md`, `figura_anticipacion.png`, `figura_anticipacion_todos.png`. Fuera de git: `datos/`
(regenerable) y el brazo p250 del laboratorio (`D:\vrp-trabajo\temporales\s203\lab_p250_completo\`, reproducible con
`experiments/_s196_lab_piso/unir_lab_p250.py`).

Reproducir, desde la raíz del repo:

```bash
bash experiments/_s221_anticipacion/datos/regenerar_datos.sh
cd experiments/_s221_anticipacion
python -I test_anticipacion.py
python -I anticipacion.py datos episodios.csv <carpeta_lab_p250> salida
```
