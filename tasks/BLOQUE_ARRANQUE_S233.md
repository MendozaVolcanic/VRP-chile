# Bloque de arranque S233 (escrito por S232, 2026-12-22 14:39 UTC)

S232 coordinó desde las 10:56 UTC del 2026-12-22 y cerró por contexto. Bitácora: `C:\vrp-trabajo\temporales\s232\NOTA_VIVA.md`.
Informe al dueño: `C:\vrp-trabajo\temporales\s232\INFORME_NICOLAS_S232.md`. **Verificar todo antes de creerlo.**

## a. Estado

| Qué | Estado |
|---|---|
| main | ficha v1.344. Mergeados: #1406 (v1.342), #1405 (v1.343), #1404 (v1.344) |
| PR abiertos | #1407 datos NHI (turno v1.345, en CI, lo mergea nhi-plan); después PR-A del NHI (v1.346) y el de la variante; #913 no tocar |
| Issues | #1399, #1401 y #1402: diurnas de Chillán, abiertas, NO anotar como juzgadas. #1396: descargas LAADS |
| Disco | C: 17 GB, D: 13 GB |

## b. Sesiones vivas

| Sesión | Id | Qué hace |
|---|---|---|
| nhi-plan | local_07a0126c-89f0-43c1-b9aa-c19268d04867 | #1407, PR-A (flujo diario para más volcanes), variante NHI con su control de falsos positivos, Chillán Landsat cuando USGS quede libre |
| diahist-antes-sep | local_c18e64fd-c8ff-4440-a9ea-82db668b25fe | Día histórico 16-ene a 31-ago: A verde; B y C en cola; falta D, veredicto e integración |
| alta-resolucion-plan | local_a91fa1f2-08cf-4f13-93e8-29405b27e579 | Landsat de noche en Villarrica (157 noches, criterio sellado); usa USGS ahora |
| repo-presentable | local_e4b4f0c5-1e8c-4910-b7d9-97975b25a342 | Portada, orden del repo y correcciones aprobadas el 2026-12-22 |
| otro-observatorio | local_a9161291-a373-4418-9ba3-d59b90c01fca | Diseño y prueba para que otro observatorio agregue sus volcanes |
| ronda-17 | local_bb88370f-afe4-42c9-baae-2a459d03332c | Terminada; espera las 12 decisiones del acta |

Una sola carga a la vez contra USGS M2M (cuenta compartida con swir-diario). Ya se pueden archivar, con el sí del dueño: laboratorio-nhi-landsat
(local_d5c5a140), prelim-tablero (local_bc00ca7e) y chillan-4-diurnas (local_564bf3a4).

## c. Resultados de S232

1. **Chillán diurno.** Las miniaturas Latest10NTI prueban que MIROVA usa nuestra grilla (20 de 20) y la geolocalización de NASA (19 de 20). Se
   descartan grilla, geolocalización, interpolación e imagen; queda su decisión, no verificable. `C:\vrp-trabajo\temporales\s232\chillan\INFORME.md`.
2. **NHI y la lámina.** Quitar `b800 > 10` y `b703 < 70` de v1.5 reproduce sus colores en Villarrica. Peteroa: 0 píxeles agregados en 306 tomas; falta
   Villarrica. v1.5 sigue por defecto. `C:\vrp-trabajo\temporales\s232\nhi_lamina\INFORME.md`.
3. **Cordón Caulle.** El NHI no puede ver campos bajo 200 °C. Landsat térmico con nieve muestra focos en Las Sopas, El Azufral y Los Venados; de
   noche ECOSTRESS no los confirma. Laboratorio. `C:\vrp-trabajo\temporales\s232\caulle\INFORME.md`.
4. **Peso del repo.** Es mal empaquetado: main baja de 10,45 a 1,07 GB con los mismos objetos. `C:\vrp-trabajo\temporales\s232\repo\PLAN_REPO.md`.

## d. Paso en curso: reempaquetar la copia local (aprobado por Nicolás el 2026-12-22 si la prueba sale bien)

Paquete con todas las ramas y etiquetas: `C:\vrp-trabajo\temporales\s232\repack\todo-0a26f778*.pack` (1,2 GB, pack-objects salió con 0). **Falta
`git verify-pack`**: estaba corriendo al cerrar; repetirlo. Sólo si pasa, y con las sesiones quietas: copiar pack, idx y rev a `.git/objects/pack`,
`git fsck --connectivity-only`, comparar las refs con `refs_antes.txt` (las que cambien por fetch se explican), y recién entonces retirar los
paquetes viejos conservando los objetos que no estén en el nuevo. Nunca `git gc --prune=now`. Los `tmp_pack` son restos de fetch cortados.

## e. Decisiones del dueño pendientes

R9FW-111 (publicar lo procesado cuando el NRT falla; recomendado sí) y el resto del acta de la ronda 17; acta de la ronda 16; titular del código;
correo a USGS (`C:\vrp-trabajo\temporales\s232\alta_resolucion\CORREO_USGS.md`) y pedido a GitHub Support, que envía él; las de S231 §d que sigan abiertas.

El frente de apertura a otros observatorios tiene sus documentos en `C:\vrp-trabajo\temporales\s232\apertura\`: son locales y no van al repo.

## f. Lecciones

1. Una causa que recupera los casos no es la causa hasta compararla con lo que hace MIROVA: la geolocalización de NOAA recuperaba dos y era falsa.
2. «Exit 0» de una tarea con varios comandos no dice que el principal funcionó: leer su salida.
3. `git pack-objects` escribe en el disco del repo: la salida va en ese mismo disco.
4. Una etiqueta por umbral cambia con el sorteo de controles: informar la distribución.
