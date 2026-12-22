# Bloque de arranque S232 (escrito por S231, 2026-12-22 10:55 UTC)

S231 coordinó el loop del 2026-12-20 11:58 UTC al 2026-12-22 10:55 UTC y cerró por contexto (551 mil tokens).
Bitácora con horas: `C:\vrp-trabajo\temporales\s231\NOTA_VIVA.md`. Informe al dueño con todas las decisiones:
`C:\vrp-trabajo\temporales\s231\INFORME_NICOLAS_S231.md`.

## a. Estado verificado al cerrar

| Qué | Estado |
|---|---|
| `main` | ficha **v1.341** (`git show origin/main:docs/FICHA_SDA_VRP_CHILE.md`) |
| Mergeados en S231 | #1378 (día histórico 1-sep a 25-nov, v1.329), #1380, #1381, #1382, #1384, #1387, #1388, #1389 (banco: día VIIRS desde 1-sep), #1390, #1391, #1392 (clase anterior al 9-dic desde X0,Y0, v1.337), #1393, #1394 (visor NHI, v1.339), #1395 (Landsat y Caulle, v1.340), #1398 (v1.341) |
| PR abiertos | #1405 preliminares fase 3 (v1.342, mergea su sesión); #1404 NHI Láscar y Chillán (v1.343, detrás de #1405); #1406 ronda 17 C-06 y A-02 (detrás); #913 plan antiguo, no tocar |
| Issues | #1399 semanal FUERA_DE_BANDA = 4 diurnas de Chillán (lo investiga una sesión, NO aceptarlas sin su informe); #1396 sombra 34 sin verde: sólo el control de cobertura falla por descargas LAADS (502 el 21-dic); los jobs procesan y hacen commit |
| NRT 11 | sano, verde cada hora |
| Laboratorio NHI | `laboratorio-nhi.yml` hizo su commit de datos el 21-dic 22:44 UTC; #1397 cerrado |
| Disco | C: 20 GB, D: 13 GB |

## b. Sesiones vivas (todas a primer nivel; la coordinadora nueva las sigue y les da turno de ficha)

| Sesión | Id | Qué hace |
|---|---|---|
| diahist-antes-sep | local_c18e64fd-c8ff-4440-a9ea-82db668b25fe | Día histórico del 16-ene al 31-ago: tanda A verde; B con 11 trozos relanzados (502 de LAADS); C en cola (run 51035192433); falta D, veredicto e integración. Criterio sellado con C2 y C7 escalados por tramo (decisión informada al dueño) |
| nhi-plan-ejecucion | local_07a0126c-89f0-43c1-b9aa-c19268d04867 | Ejecuta `C:\vrp-trabajo\temporales\s231\nhi_plan\2026-12-21-nhi-automatizado-tablero.md` con las decisiones del dueño; espera #1404 |
| laboratorio-nhi-landsat | local_d5c5a140-30c3-4984-8d39-c889213f96bc | #1404 (Láscar y Chillán); después el PR de su historia de datos |
| chillan-4-diurnas | local_564bf3a4-7d6f-4ca8-9b8d-22a9d7a92be2 | Investiga las 4 alertas diurnas de MIROVA sin publicar (#1399); informe en `C:\vrp-trabajo\temporales\s231\chillan_4_diurnas\` |
| ronda-17 Codex | local_bb88370f-afe4-42c9-baae-2a459d03332c | Verifica el frente B (8 hallazgos), acta propuesta de la ronda 17, #1406 |
| prelim-tablero | local_bc00ca7e-3c32-4b23-979d-574412980811 | Mergea #1405 y mide el sitio |

Cola de fichas: #1405 v1.342, #1404 v1.343, luego #1406 y los que lleguen. Quien choque une main y renumera con
`D:/vrp-trabajo/temporales/s190/ficha_al_mergear.py`.

## c. Decisiones del dueño en S231 (ya aplicadas)

Sí a todas las recomendaciones del informe S231; clase anterior al 9-dic rehecha con la medición completa (35, 11, 24);
respuestas a Codex (VRP es un parámetro del análisis multiparamétrico; paridad pasada a pasada día y noche, mismo
satélite y sensor; todo el cupo necesario; revisión humana posterior); NHI: Chillán y Láscar, radio por volcán,
absorber NHI-v1 por fases (Copernicus-v1 lo consume), plan ejecutándose; las 4 diurnas de Chillán se investigan.
El dueño tiene cuenta de Google Earth Engine pero debe registrar un proyecto de Cloud; guion listo en
`C:\vrp-trabajo\temporales\s231\nhi_gee\` (lo corre él).

## d. Pendientes del dueño

Ver §4 del informe S231: R9FW-111 (el NRT perdió publicación 7 h 41 min el 17-18 dic; arreglo en `nrt.yml`, lo
decide él), acta de la ronda 16 (11 decisiones) y la de la 17 cuando llegue, Guallatiri y la regla de posición,
destellos SAA en la regla de posición radiante, tomas nocturnas de Landsat sobre Cordón Caulle, carpetas `congreso_*`
de D: (7,9 GB), calor de día en las tarjetas, #913, rebase de la rama `rescate/mascara-nubes-aoi` de NHI-Tool, pedir al
autor de la lámina sus códigos de Earth Engine y qué día, tesela y centro usó.

## e. Lecciones de S231 (en memoria `feedback_s231_lecciones`)

1. Medir el efecto completo antes de pedir una decisión: S231 describió la clase anterior al 9-dic como 6 cambios y
   eran 35, con 24 detecciones que desaparecían; se detuvo y se volvió a preguntar con la cifra real.
2. La app limita las sesiones que se abren sin tarjeta por mensaje del dueño (10, 5 a la vez) y no abre sesiones en
   turnos iniciados por otra sesión: proponer con tarjeta.
3. Un cierre o reinicio de la app detiene todas las sesiones y sus esperas: al volver, revisar cada una y retomarla.
