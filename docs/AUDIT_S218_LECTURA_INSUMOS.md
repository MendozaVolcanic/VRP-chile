# Auditoría S218: lectura de insumos satelitales

> 2026-12-10, de 20:50 a 22:10 UTC. Base de código: `origin/main` 9972c0201 (ficha v1.234); #1279 se midió aparte en su
> cabeza c2cf5da76. Plan: `D:\vrp-trabajo\temporales\s218\PLAN_AUDITORIA_S218.md`. Guía:
> `C:\Users\nmend\OneDrive\Escritorio\claude\GUIA_MAESTRA_AUDITORIAS.md`. Auditores: Claude Fable 5.2, esfuerzo `high`;
> verificadores con contexto limpio: Claude Opus 5.5, esfuerzo `high` (otro modelo que el que encontró). Informes
> completos, scripts y salidas fuera del repo, en `D:\vrp-trabajo\temporales\s218\aud_lectura\f1\` a `f5\` y
> `D:\vrp-trabajo\temporales\s218\verif_lectura\v2\`, `vk\` y `v4\`. Insumos comunes (64 archivos, sha256):
> `D:\vrp-trabajo\temporales\s218\insumos\INVENTARIO.md`.

## Por qué

Nicolás, 2026-12-10: «pueden haber errores como estos en otras partes del código? necesitamos una auditoría
profunda». «Estos» es el defecto de S217: el L1B de NASA guarda la muestra I04 saturada de VIIRS 375 como una cuenta
calibrada (~357 K) y el lector la tomaba como dato físico (Chillán 2026-12-03 19:42: 43,66 MW publicados contra
113,55 de MIROVA). Ninguna prueba lo veía, porque cada línea del lector hace lo que dice: sólo aparece al comparar la
lectura contra otra lectura del mismo píxel.

## Eje (nuevo, 100 %)

Lo que leemos, gránulo a gránulo y píxel a píxel, contra una lectura escrita desde la documentación oficial y contra
una segunda fuente (SDR de NOAA, producto de fuego de NASA, otro proveedor de la escena). Cinco frentes disjuntos:
F1 MODIS, F2 VIIRS 375, F3 VIIRS 750, F4 capa SWIR (Sentinel-2 y Landsat), F5 transversal (constantes, hora, día o
noche, versión NRT o Standard). Línea base roja: el instrumento de F2, corrido sobre `origin/main`, tenía que volver a
encontrar la saturación de Chillán; la encontró (43,663 MW, igual a lo publicado). Los demás frentes mostraron su
control positivo con mutaciones inyectadas (F1 todas; F3 6 de 7; F4 17 de 17; F5 las de constantes).

## En una pantalla

1. **La lectura de producción está sana en MODIS, VIIRS 750 y Sentinel-2/Landsat**: 0 diferencias píxel a píxel contra
   la lectura de referencia (F1 4 gránulos Aqua; F3 1.449.218 píxeles; F4 14 escenas S2 y 37 Landsat publicadas
   reproducidas). MODIS pasa bien de la banda 22 saturada a la 21.
2. **El tipo de error de S217 existe en dos lugares más, ninguno visible hoy en Chile**: la saturación de VIIRS 375
   escondida por la agregación a bordo cerca del nadir (F2-202) y la banda 7 de Landsat que llega baja sobre lava muy
   caliente (F4-401). Los dos quedaron confirmados en parte, en gravedad 2.
3. **El techo de #1279 no es una cota inferior** (F2-204, confirmado): es el valor con que NOAA marca la saturada y el
   que reproduce la cifra de MIROVA. La ficha decía lo contrario: corregido en #1282.
4. **La guardia K lee mal varias cosas** (posición MODIS corrida 1,8 km, tope de 500 K, radiancia reconstruida con
   3 a 10 % de sesgo, cenit sin escala en una rama apagada). Ninguna cambió la vigilancia en las pasadas re-corridas.
5. **44 records MODIS de noviembre siguen publicados como NRT** aunque el Standard existe; en el mismo gránulo la
   versión cambia el VRP de Chillán 8 % (32,77 contra 30,14 MW) por 146 m de posición (F5-451, F5-452).

Hallazgos: 60 (2 de gravedad 4, 4 de gravedad 3, 32 de gravedad 2, 22 de gravedad 1, según los auditores). Pasaron
por verificador los de gravedad 3 o más y los defectos de instrumento (corte fijado antes de lanzar): 14 afirmaciones,
0 refutadas.

## Verificados (veredicto del verificador)

| ID | Qué | Veredicto | Gravedad final |
|---|---|---|---|
| F2-201 | I04 saturada entra como medición (línea base roja) | CONFIRMADO; arreglado por #1279 (v1.238) | 4 |
| F2-204 | el techo 4,65933 no es cota inferior; la cita de NASA era de la banda día-noche | CONFIRMADO | 3; texto corregido en #1282 |
| F2-202 | saturación escondida por la agregación a bordo (V375 = 0,39 × V750 en 26 pasadas nocturnas de Chillán; MIROVA 0,38) | EN PARTE: mecanismo documentado en el ATBD de fuego, no demostrado en una pasada nuestra (pide L1A) | 2 |
| F2-203 | picos espurios de I4 por la Anomalía del Atlántico Sur publicados como alertas | EN PARTE: documentado; el caso mirado era real y MIROVA lo publica | 2 |
| F2-205 | `sombra_34` sin el techo | CONFIRMADO; decisión escrita, pero su comentario cita A118 al revés | 2 |
| F2-206, F2-207 | guardia K 375: la saturada pasa a NaN (6,57 MW); radiancia reconstruida con Planck en 3,74 µm, 4 a 13 % baja | CONFIRMADO | 2 |
| F1-304 | guardia K MODIS: interpolación de la grilla de 5 km con desfase de 2 píxeles, 1,77 km de mediana (0,03 km bien interpolada) | CONFIRMADO; 13 de 73 positivas de la guardia a 2,2 km o menos del radio inner: si cambia su clase es SIN DATO | 2 |
| F1-306 | guardia K MODIS: tope de 500 K borra la banda 21 válida (un píxel a 505 K deja la guardia en 0 MW y NaN) | CONFIRMADO; hoy el máximo es 328 K | 2 |
| F1-305, F1-311 | guardia K MODIS: banda 21 con λ del borde (+1,4 K); ángulos sin enmascarar relleno | CONFIRMADO | 1 |
| F3-256 | guardia K 750: radiancia desde BT, NOAA-20 3 a 5 % bajo, NOAA-21 3,5 a 8 % sobre el archivo | EN PARTE (rangos más anchos) | 2 |
| F3-257 = F2-212 | guardia K VIIRS: cenit sin factor 0,01 (rama apagada) | CONFIRMADO, fundidos | 1 |
| VK-551 (nuevo) | guardia K 375: I04 5 a 10 % bajo el archivo en NOAA-21 | CONFIRMADO | 2 |
| F4-401 | Landsat OLI sobre lava: banda 7 llega baja con la 6 en el tope; el piso A no lee el bit de saturación (D-A11, deliberado: el paper trata la saturación con la prueba S) | EN PARTE: La Palma 2021-10-28, 66 saturados sin alerta (2,7 % de la erupción, mismo centroide); no es el núcleo; el bit de B7 falta en 35 de 66 (V4-601); en Chile no se vio | 2 |

## Sin verificar (gravedad 1 y 2, publicados con su conteo)

46 hallazgos. Los que el operador puede leer mal hoy: la «T máx» publicada es la de la celda interpolada, no la del
píxel medido (F1-302, F3-253; hasta 14 K menos); las temperaturas de VIIRS salen corridas por invertir Planck en la λ
nominal (F5-453: I04 +1,7 K); el record de MODIS no dice que la banda 22 saturó (F1-301); el record no guarda el
archivo de geolocalización (F5-456). La hora del record es el inicio del gránulo, igual que MIROVA (F5: pareo a 0 a
2 s): no es defecto de paridad. Capa SWIR: Sentinel-2 no ve cirro sobre 3000 m (F4-402); con la regla vigente ninguna
escena Landsat sale «despejada» (F4-403); lo publicado el 10-dic 06:53 usaba la regla anterior a #1277 (F4-404: se
renueva en la corrida diaria); la banda 10 de Landsat se queda en su tope sin marca (F4-405); la historia de
Sentinel-2 anterior a 2024 no se puede leer y falla en voz alta (F4-408). Lectores con valor por defecto silencioso si
falta `scale_factor` (F2-214, F3-258). Lista completa: `hallazgos.csv` de cada frente.

## Decisiones para Nicolás

1. **Qué cifra publicar en las pasadas VIIRS 375 saturadas.** Hoy (v1.238) el techo, que iguala a MIROVA (116,74
   contra 113,55 MW). Una estimación física con M13, que no satura, da 27,6 a 53,5 MW por vista. Recomendación: seguir
   con el techo en producción (A115: la vara de `mirova_equivalent` es MIROVA) y llevar la estimación con M13 al perfil
   experimental.
2. **Picos de la Anomalía del Atlántico Sur (F2-203).** MIROVA los publica igual. Recomendación: no filtrarlos en
   producción; medir en `experimental` un filtro con M13 de la misma pasada.
3. **Los 44 records MODIS que quedaron NRT (F5-451).** MIROVA lee los NRT de LANCE: pasar a Standard puede alejarnos
   de su cifra. Recomendación: medir primero contra MIROVA cuál calza mejor (pareo de esos 44 y de una semana con los
   dos), y decidir con el número.
4. **Guardia K (A45: `pipeline/process_*.py`).** Recomendación: arreglar F1-304 (posición) y F1-306 (tope) en un PR
   con tag defensivo, porque la guardia sostiene la reversión; el resto se documenta.

## Pruebas de campo (guía §0)

- Chillán, próxima pasada VIIRS 375 saturada: mirar en el tablero que el VRP sube con el techo y compararlo con MIROVA
  el mismo día.
- Chillán, pasadas nocturnas cerca del nadir: V375 contra V750 de la misma pasada (F2-202); si un SDR o L1A muestra la
  saturación escondida, decide si se marca.
- Capa SWIR del 11-dic: confirmar que el rótulo de nube ya usa la regla de #1277 (F4-404).

## Lo que no se miró

Terra (sin gránulo en los insumos), Suomi NPP y NOAA-20 en 375 m, NRT contra Standard en VIIRS, M13/M15 saturadas (0
píxeles con el bit en 41 millones), el DN de Landsat Colección 2 Nivel 1 (pide credencial), la detección y el cálculo
de VRP aguas abajo del primer número físico (auditados contra el código de MIROVA, D34), el scraper de MIROVA y el
tablero.
