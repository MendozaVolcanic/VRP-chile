# Seguimiento del estudio de las 69 D1 (S231): destellos en las 8 K2, Tupungatito anotado y frontera del día VIIRS

- Encargo de la coordinadora S231 tras la aprobación de Nicolás del 2026-12-21 de las recomendaciones de
  `C:\vrp-trabajo\temporales\s230\fn69\INFORME.md` (copiado al repo en `experiments/_s231_fn69/d1_y_tupungatito/`).
- Autor: sesión Claude Opus 5.5 (esfuerzo fijado por quien la lanzó). Verificador limpio: ver §4.
- Worktree propio `C:\vrp-trabajo\worktrees\s231-fn69-dia-viirs`, rama `s231-fn69-dia-viirs`, sparse (sin `data/` ni
  `experiments/` en disco). Datos de main medidos: `origin/main` `6caad1a0e` (2026-12-21), copias en
  `D:\vrp-trabajo\temporales\s231\fn69_datos\`. Referencia de MIROVA: la del estudio S230 (bajada el 2026-12-20 06:35
  UTC).
- **Qué NO miré**: el M13 de las 8 pasadas K2 (NODD ya no lo guarda para esas fechas), las imágenes de MIROVA, la clase
  anterior al 9-dic (la lleva S231) y el día anterior al 1-sep (otra sesión).

## En una pantalla

1. **(a) Destellos.** En 6 de las 8 pasadas que perdimos por la regla de posición radiante, el píxel lejano que decidió
   la clase tiene en el crudo la firma de un destello de la Anomalía del Atlántico Sur. 4 cumplen la definición
   conservadora de S223 sin el M13 (salto aislado de I4 de 15,7 a 24,7 K, I5 plano) y 2 tienen la misma firma con 13,2
   y 14,2 K. En el nulo, 0 de 160 puntos al azar de las mismas escenas dan un salto de 15 K. Las otras 2 no tienen firma
   en I4: Láscar VIIRS 750 08-26, que alertó en M13 y no se ve en las bandas I, y Lastarria VIIRS 375 08-09, con la grilla
   incompleta. Es una medición: la regla no se toca sin nueva decisión.
2. **(b) Tupungatito 2026-07-31 06:24** queda anotado como artefacto aceptado en `docs/SINTOMAS.md` §2, sin tocar el
   record. El estudio completo y su verificador van a `experiments/_s231_fn69/`.
3. **(c) Frontera del día VIIRS en la auditoría.** Pasa del 2026-12-02 17:36 al 2026-09-01 17:12 (primer record diurno
   desde el piso nuevo), con un piso propio de la auditoría (`PISO_DIA_AUDITORIA`) separado de `DIA_DESDE` del barrido.
   Entran a la paridad 93 alertas VIIRS diurnas de MIROVA (88 de 1 MW o más) y publicamos 89 (84). Las 4 de 1 MW o más sin
   publicar son de Chillán y de borde (ya diagnosticadas en S230: margen 76 a 98,5 %).
4. **Efecto que bloquea el merge hasta decidir** (verificador V1): con los datos de hoy, la auditoría semanal completa pasa
   de VERDE a FUERA_DE_BANDA con 4 banderas (las 4 pérdidas diurnas de Chillán, que no están en `PERDIDAS_ACEPTADAS`) y
   el workflow abre un issue solo. No es un cambio del detector, sino de lo que la auditoría mira; hay que decidir antes
   si se aceptan como borde o se deja que el issue se abra.

## 1. (a) ¿Los píxeles lejanos de las 8 K2 son destellos?

Lo físico (S223, Schroeder et al. 2014): sobre la anomalía magnética, de noche, una partícula de alta energía golpea un
detector de I4 y sube un píxel aislado 15 a 30 K sin tocar I5. El calor real sube también I5. Medido como S223
(`c6_medir_crudo.py`): dT4 = I4 menos la mediana de 8 vecinos, dT4min = I4 menos el más caliente de los 8 (positivo si el
píxel es un máximo aislado), dT5 igual en I5. La regla conservadora de S223 pide además el cociente r con M13, que no se
puede calcular sin el M13.

Crudo SDR de NOAA en NODD (anónimo); recortes de 41 × 41 píxeles en `salidas\crudo\`. Guiones `scripts\casos.py`,
`scripts\saa_crudo.py`, `scripts\saa_resumen.py`; salidas `salidas\saa_crudo.json`, `salidas\saa_crudo_salida.txt`,
`salidas\saa_resumen.md`:

| Pasada | Lejano (km) | VRP cúmulo (MW) | dT4 | dT4min | dT5 | Cráter dT4 / dT5 | Cenit | Lectura |
|---|---|---|---|---|---|---|---|---|
| Isluga NOAA-20 V375 2026-03-05 05:06 | 18,2 | 0,77 | 13,2 | 12,6 | 0,83 | 0,8 / 0,5 | 57 | firma de destello bajo 15 K |
| Láscar NOAA-20 V750 2026-08-26 05:48 | 16,5 | 1,27 | 2,0 | 0,0 | 1,70 | 15,2 / 8,8 | 13 | sin firma en I4 |
| Láscar NOAA-21 V375 2026-06-28 05:00 | 22,2 | 0,58 | 14,2 | 12,3 | 0,46 | 13,1 / 6,5 | 56 | firma de destello bajo 15 K |
| Láscar NOAA-21 V375 2026-08-29 05:36 | 8,9 | 0,48 | 17,4 | 16,7 | -0,74 | 11,9 / 6,0 | 1 | destello (conservadora sin M13) |
| Isluga NOAA-21 V375 2026-08-02 05:42 | 25,6 | 0,44 | 15,7 | 13,2 | -0,68 | 13,7 / 5,2 | 6 | destello (conservadora sin M13) |
| Lastarria NOAA-20 V375 2026-08-21 05:42 | 12,2 | 0,49 | 24,7 | 21,3 | -0,46 | 8,0 / 4,2 | 0 | destello (conservadora sin M13) |
| Lastarria NOAA-20 V375 2026-08-09 06:12 | 10,6 | 0,23 | 1,6 | -2,6 | 1,55 | 8,0 / 2,1 | 40 | sin firma en I4 |
| Isluga NOAA-21 V375 2026-09-19 05:42 | 7,9 | 0,47 | 17,6 | 17,1 | -0,01 | 6,9 / 1,7 | 3 | destello (conservadora sin M13) |

Controles: el píxel del cráter de la misma pasada, calor que MIROVA también alertó, sube I5 1 K o más en 7 de 8 (el
destello no lo hace); en 160 puntos al azar de las mismas escenas, ninguno tiene un salto de I4 de 15 K o más.

Lectura: SOSPECHA fuerte de destello en 4, compatible en 2, no en 2. Sin el M13 no se llega a la marca de seguro de
S223. Qué implica para la regla de posición radiante (D8'): en al menos 4 y quizás 6 de las 8 pasadas perdidas, la clase
la decidió un destello de un píxel y no un calor. Qué hacer con eso es decisión del dueño (por ejemplo, que un cúmulo de
un píxel con firma de destello no pueda ganar la clase). No se tocó nada.

## 2. (b) Tupungatito 2026-07-31 06:24

Entrada nueva en `docs/SINTOMAS.md` §2 (sobre-publicación) como artefacto aceptado, con el puntero al estudio. El record
no cambia. Ese mismo PR lleva una entrada en §4 con el resultado de las 69 y de (a).

## 3. (c) Frontera del día de VIIRS en la auditoría

Por qué: la auditoría semanal cuenta una alerta VIIRS diurna de MIROVA sólo desde la frontera, que es el primer record
VIIRS diurno de la serie desde un piso. Desde R13FAA-102, ese piso era `DIA_DESDE` del barrido (2026-12-09) menos 7 días, o
sea el 2-dic. Con #1378 mergeado, el día de VIIRS está completo desde el 1-sep: del 1-sep al 19-dic hay de 4 a 12 records
diurnos por volcán y día, y ningún día sin record en los 11 volcanes (`scripts\cobertura_desde_1sep.py`,
`salidas\cobertura_desde_1sep_salida.txt`).

Cambio (`scripts/auto_audit_weekly.py`): `PISO_DIA_AUDITORIA = {("mirova_equivalent", "VIIRS"): 2026-09-01 00:00 UTC}`.
`_piso_dia` usa ese piso si el perfil lo tiene; si no, la regla de R13FAA-102. `DIA_DESDE` no cambia: decide qué baja el
barrido. Es una fecha fija y no derivada de la cobertura, porque R13FAA-102 existe justamente para que un record suelto
no mueva la frontera. El comentario dice que se corre hacia atrás cuando entre el día anterior al 1-sep.

Prueba roja primero (`tests/test_piso_dia_viirs_auditoria_s231.py`, salida `salidas\prueba_roja.txt`): sin el cambio
fallan 4 de 5 por aserción. La quinta, que la sombra de los 34 no herede el piso, es una guarda y pasa en los dos. Con el
cambio pasan las 5. Las 7 de `tests/test_frontera_dia_viirs_piso_r13faa102_s216.py` siguen probando la regla derivada: su
fixture vacía `PISO_DIA_AUDITORIA` (marca A113 en su docstring).

Efecto con los datos reales (`scripts\impacto_piso.py`, `salidas\impacto_piso_salida.txt`): la frontera pasa de
2026-12-02 17:36 a 2026-09-01 17:12; entran 93 alertas VIIRS diurnas de MIROVA, 88 de 1 MW o más; publicamos 89 y 84. Las
4 de 1 MW o más sin publicar: Chillán V750 2026-10-24 18:12 (8,41 MW), V375 11-04 18:48 (4,40), V750 11-18 18:42 (3,36) y
V375 11-28 18:54 (3,58), todas de borde diurno (margen 76 a 98,5 %). **Corrección de una cifra mía:** a S231 le dije
«73 y 70»; esas 73 incluían 6 de MODIS. En VIIRS el tramo del 1-sep al 25-nov tiene 67 de 1 MW o más (publicamos 64), y
con las 21 del 26-nov al 2-dic suman 88 (84).

## 4. Verificador limpio

Subagente Sonnet (`effort: high` fijado al lanzarlo), contexto limpio; escribió sus caminos antes de abrir este informe
(`verificador\CAMINOS.md`) y corrió todo con código propio en árboles privados (1.424 s, 277.972 tokens, 62 llamadas).
Veredicto: `C:\vrp-trabajo\temporales\s231\fn69_seguimiento\verificador\VEREDICTO.md`.

- **Confirma**: la frontera pasa del 2026-12-02 17:36 al 2026-09-01 17:12; 93 alertas (88 de 1 MW o más), publicamos 89
  (84). Cobertura: 0 días sin record diurno en 110 días, en los 11 volcanes y en 375 y 750 por separado. Las pruebas matan
  7 de 7 mutaciones por aserción y el ajuste del fixture es necesario. Los 5 archivos de prueba relacionados pasan (53
  pruebas). Destellos: sus dT4, dT4min y dT5 coinciden con los míos (diferencia máxima 0,005 K) y la lectura 4 / 2 / 2 se
  sostiene.
- **V1 (confianza 5)**: la semanal real de hoy pasa de VERDE a FUERA_DE_BANDA con 4 banderas y abriría un issue. Corregido
  arriba («puede marcar» decía yo).
- **V2 (4)**: mis 93 son de la tabla sola; con el universo de la auditoría (tabla más filas OCR) son 98 (93 de 1 MW o
  más), con 8 sin publicar; las 4 extra son OCR de septiembre con clase lejana, fuera de la ventana semanal de hoy.
- **V3 (sin medir)**: el piso cambia también la cuenta de otros 6 scripts que usan `es_pasada_diurna_descartada`
  (banco, clasificación, evaluador común y las vigilancias de la guardia K y de la sombra). En las vigilancias el efecto
  es SIN DATO: sus datos no estaban en disco.
- **V4**: el tramo del 1-sep al 25-nov es Standard, no NRT; si las 4 pérdidas se repiten con NRT es SIN DATO.
- **V5**: nada obliga a correr el piso hacia atrás cuando se reprocese el día anterior al 1-sep; lo dice el comentario,
  no una prueba.
- **V6 (2)**: en el recorte de Lastarria 08-09 hay otro píxel aislado con dT4 de 21 K a unos 2,6 km del objetivo; no
  cambia la lectura del píxel alertado.

## 5. Decisiones que quedan para el dueño

0. Resuelto por la coordinadora S231: #1389 se mergea tal cual y la semanal abre su issue. **Las 4 pérdidas diurnas de
   Chillán (V750 10-24, V375 11-04, V750 11-18, V375 11-28) esperan la decisión del dueño**; no se agregaron a
   `PERDIDAS_ACEPTADAS`.

1. Si la regla de posición radiante debe impedir que un cúmulo de un píxel con firma de destello gane la clase (en 4 a 6
   de 8 pérdidas fue eso). Pide primero el M13 o una regla sin M13 validada.
2. Las 4 pérdidas protegidas diurnas de Chillán que la auditoría pasará a contar (borde diurno): aceptarlas como borde o
   estudiar el umbral diurno de VIIRS.
