# Bloque de arranque S228 (escrito por S227, 2026-12-15 ~05:35 UTC)

S227 coordinó el loop desde las 02:57 UTC del 15-dic. Contó las pasadas que publica MIROVA, publicó tres cambios del
tablero (#1358, #1359, #1360), corrigió las láminas de Láscar y Chillán de la charla AT8.7 (hoy 13:00 UTC) y preparó
explicaciones simples. Bitácora: `D:\vrp-trabajo\temporales\s223\s223_nota_viva.md` (entradas S227).

**ESTADO FIJADO CON TRABAJO EN CURSO:** la sesión GeoTIFF (`local_4c24e9c0-7e35-42cd-8bf9-fe0ea11957bb`) sigue
trabajando en `C:\vrp-trabajo\worktrees\s227-geotiff` (rama `claude/s227-geotiff`): no tocar ni quitar ese worktree. La
sesión del congreso (`local_187122cc-2c51-49d9-a249-171604de6553`) puede pedir cosas hasta la charla.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.316** | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| #1358 v1.314 | MERGEADO 03:53Z: PNG por pasada y KMZ de las marcadas con la escena | en línea, .js sin 0 bytes |
| #1359 v1.315 | MERGEADO 04:16Z: gráfico del volcán sólo VRP Chile; comparación en comparacion.html | revisado en el sitio público |
| #1360 v1.316 | MERGEADO 05:25Z: 1 mes, 3 meses y 1 año, y franja de nubosidad por noche (Open-Meteo) | verificador Sonnet aprobó (1.890 pruebas); medido en línea 05:27Z |
| Pasadas que publica MIROVA | CERRADO: 12,1 por volcán y día en octubre, 7,0 en diciembre; NASA 12,6 y 7,1 | `C:\vrp-trabajo\temporales\s227\pasadas\INFORME.md` |
| Imágenes que MIROVA no mostró | 24 noches en Láscar y 2 en Chillán (no 39 y 5); abiertas a ojo las 15 pasadas desde el 8-abr | `C:\vrp-trabajo\temporales\s227\grises\INFORME.md` |
| Láminas L8 y L9 | figuras sin curva gris entregadas y puestas en r52 | `C:\vrp-trabajo\temporales\s227\grises\*_sin_curva_gris.png` |
| Láminas L10 y L11 | capturas nuevas entregadas; **sin confirmar que estén puestas** | `C:\vrp-trabajo\temporales\s227\capturas\` |
| GeoTIFF para los 11 | EN CURSO en su sesión; primera entrega: diseño, MB por año y TIF de ejemplo | `C:\vrp-trabajo\temporales\s227_tif\` |
| Explicación simple de la lámina «Cómo funciona» | **SIN HACER: primera tarea de S228** | `C:\vrp-trabajo\temporales\s227\lamina_como_funciona.png` |
| PDF de documentacion/ | sin avance: faltan 37 | `C:\vrp-trabajo\temporales\s226\pdfs\SIGUEN_FALTANDO.md` |
| Sin seguimiento en la raíz | los mismos de S226: `experiments/_s140/`, `_s160_espacial/_censo_s159/` y `data/`, y restos de `_s176_codex/` | `git status` |
| Disco | C: 21 GB, D: 2,7 GB (bajo el umbral de parada de 3 GB) | `df -h` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | GeoTIFF: diseño, retención, repo público o privado | esperar la primera entrega de esa sesión; público si se quiere descargar desde el tablero |
| 2 | Publicar el calor del cráter aunque haya un punto lejano más brillante en la misma pasada (Isluga VIIRS 375, 2026-03-05 05:06: 0,52 MW en el cráter sin publicar por otro a 18 km; 8 casos en el banco de la lámina 7) | medirlo con A/B; toca la regla de posición radiante (D8'), así que pide A45 |
| 3 | Publicar el día como MIROVA, sólo cumbre | sí (S226 §b.1; la fila de ficha ya no es v1.314) |
| 4 | Licencia MIT F1 a F5 | aplicar (S226 §b.2) |
| 5 | Disparo externo del audit semanal (lunes 09:00 UTC) | sí (S226 §b.3) |
| 6 | 37 PDF | los baja Nicolás; la coordinadora los comprueba (S226 §b.4) |
| 7 | Mosaico con los órdenes de index; CSV de todos los datos | chicos, en un PR (S226 §b.5) |

## c. Lo aprendido (memoria `feedback_s227_lecciones.md`)

- REGLA GENERAL: «no está en nuestro CSV» no es «la fuente no lo publicó». Ir al producto original antes de afirmarlo en público.
- REGLA GENERAL: al consultar un catálogo por nombre, deduplicar versiones antes de contar (CMR trae MODIS 6.1 y 7).
- REGLA GENERAL: el registro de origen que vive en la misma sesión puede estar mal dicho: antes de «lo usamos antes que X», leer el primer commit propio. VRP Chile nació el 4-abr e integró NOAA-21 el 24-abr, después de MIROVA (8-abr).
- Proyecto: una pasada VIIRS en el borde del gránulo aparece en MIROVA con la hora del gránulo siguiente (+6 min): parear por satélite (segundos :00, :01, :02) y 7 min, no por ±120 s.
- Proyecto: `latest.php` se salta Suomi NPP (39 % contra 95 % en las Latest10, octubre, 11 volcanes).

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** 36 de las 46 alertas no publicadas de la lámina 7 no tuvieron detección y en 10 el punto más caliente cayó fuera del cráter.
- **CONFIRMADO:** la de 0,90 MW (Villarrica MODIS 2026-09-25) tiene 1.299 celdas sin dato.
- **CONFIRMADO:** 11 de las 49 pasadas que MIROVA no mostró en Láscar o Chillán sí las mostró en otros volcanes. Causa: SIN DATO.
- **SOSPECHA:** las diferencias débiles con MIROVA vienen del remuestreo; MIROVA no publica ese paso.
- **SOSPECHA:** MIROVA no recibió tres pasadas cuyo archivo de NASA es de días después (6-may; 13-oct, dos).
- **SOSPECHA:** la noche del 13-abr en Láscar pudo agregarse más tarde a la lista de MIROVA.
- Heredadas de S226 §d: Mirova-v1#30, MODIS 6.1 contra v7, Aqua del 8 y 9-dic, Laboratorio con serie congelada.

## e. Ya cerrado, no rehacer

- «17 pasadas antes, 9 hoy» es falso: duplicaba MODIS. «MODIS en CMR cuenta el doble» (S226 §d): explicado por las dos versiones.
- Los círculos huecos de Láscar no eran error de OCR: razón 0,99 contra nuestro valor (n 119).
- Versión NRT o Standard como causa de las diferencias: descartada en las 25 pasadas medibles (S220).
- Suomi NPP sí aparecía en las Latest10; último, 2026-11-01 20:18 UTC.
- Cifras de L7 cotejadas con sus datos: 1.439 de 1.485 publicadas; 78 % a 10 % o menos de MIROVA.

## f. Prompt para S228

```
Eres S228, la coordinadora del loop de VRP Chile y la ÚNICA dueña, sesión de primer nivel (si naciste anidada:
mcp__ccd_session_mgmt__detach_session("self")). Español de Chile, sin guiones largos, rutas absolutas, nunca la
palabra retirada (memoria feedback_s222_no_decir_pico.md), nunca citas ni paráfrasis de Nicolás en git o GitHub.
Nicolás autoriza seguir sin preguntar cada paso (cierre a los 550 mil tokens). date -u antes de anotar horas.

1. PRIMERA TAREA, inmediata: explicación simple de la lámina «Cómo funciona» de la charla AT8.7, al estilo de las
   otras: (a) texto para decir de corrido, (b) versión corta, (c) comparación fácil si ayuda, (d) preguntas
   probables, (e) qué no decir. Imagen: C:\vrp-trabajo\temporales\s227\lamina_como_funciona.png. Comprueba cada
   afirmación del texto hablado contra el código y avisa si algo no es exacto.
2. Verifica antes de creer: git fetch --prune; ficha de main (v1.316); gh pr list; git worktree list; df -h de C: y
   D:. Lee tasks/BLOQUE_ARRANQUE_S228.md (loop/activo) y las entradas S227 de
   D:\vrp-trabajo\temporales\s223\s223_nota_viva.md.
3. Hasta las 13:00 UTC del 15-12: atiende primero a Nicolás y a la sesión del congreso
   (local_187122cc-2c51-49d9-a249-171604de6553); confirma que L11 ya no muestre a MIROVA en el gráfico. Antes de esa
   hora no mergees nada más.
4. GeoTIFF: la sesión local_4c24e9c0-7e35-42cd-8bf9-fe0ea11957bb trabaja sola. Revisa su primera entrega y llévale a
   Nicolás las decisiones. No toques C:\vrp-trabajo\worktrees\s227-geotiff.
5. Después de la charla: decisiones §b con recomendación, y la limpieza de S226 §f.8 (pix_*.npz de
   D:\vrp-trabajo\temporales\s224\limite_deteccion\; D: está en 2,7 GB).
6. Con fecha: 19-dic p3/p5 de swir_pcc_b10; 25-dic tanda 2 de umbrales; 30-dic preregistro MODIS de día (#1339).
7. Reglas duras: A45; git add por archivo; nunca experiments/_s176_codex/; verificador limpio en otro modelo en todo
   PR de pipeline, evaluador, tablero o workflows; ficha al mergear (guion:
   C:\vrp-trabajo\temporales\s227\merge\empujar.sh y D:\vrp-trabajo\temporales\s190\mergear_verdes.sh); tras cada
   despliegue, medir que los .js no lleguen en 0 bytes; filtrar noche por el Sol.
8. Si la sesión no alcanza: bloque S229 en loop/activo, memoria y prompt.
```
