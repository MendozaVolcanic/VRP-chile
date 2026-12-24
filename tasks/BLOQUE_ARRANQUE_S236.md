# Bloque de arranque S236 (escrito por S235, 2026-12-24)

S235 coordinó desde las 18:00 UTC del 2026-12-23 y cerró por contexto (550 mil).
Bitácora: `C:\vrp-trabajo\temporales\s235\NOTA_VIVA.md`. Informe al dueño: `C:\vrp-trabajo\temporales\s235\INFORME_NICOLAS_S235.md`. **Verificar todo antes de creerlo.**

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| main | ficha v1.357 | #1418 (v1.353), #1419 (v1.354), #1421 (v1.355), #1420 (v1.356), #1422 (v1.357) |
| NRT | verde; pasadas nuevas con el orden de #1411 desde el 23-dic 17:42 UTC, 0 perdidas | `C:\vrp-trabajo\temporales\s234\r9fw\comparar.py` |
| Sombra de los 34 | verde el 24-dic; #1396 cerrado; la alarma mira datos perdidos | runs 51409033214 y 51409039008 |
| Cobertura de la sombra | 42 revisados, 0 con error, con #1422 | corrida a mano del 24-dic 17:33 UTC |
| Laboratorio NHI | variante publicada y medida; corrida 51619474756 verde, sin tomas nuevas | falta ver una toma nueva con su variante |
| Consultas a mirovaweb.it | 3.459 el 23-dic (antes unas 58.600) | README de `mirova-tif-archive` corregido |
| Avisos abiertos | #1399, #1401, #1402 | diurnas de Chillán, decisión 3 |
| Disco | C: 12 GB | crítico bajo 3 GB |

## b. En curso

**Ronda 18 de Codex** (sesión codex-r18, local_2d17c507-dce1-4df6-924c-7bd9d555e340; carpeta `C:\vrp-trabajo\temporales\s235\codex_r18\`).
- Frente A (arreglos recientes): 12 hallazgos, ninguna alerta real perdida. Frente B (laboratorio): 12 del ciego; B-01 a B-06 confirmados, B-01 de gravedad 3. La confrontación de B espera cupo desde las 20:46 UTC del 24-dic. Falta el acta propuesta.
- **#1423** (un corte por rechazo de NASA deja escrito qué no se midió; toca `pipeline/fetch.py`): APROBAR CON CAMBIOS. El arreglo obligatorio (`ofrecidas: []` en las búsquedas del día cortado) se pidió a codex-r18. Al volver: unir main, ficha v1.358, CI, merge. Informe del verificador resumido en la bitácora; reproducción en `C:\vrp-trabajo\temporales\s235\verif_r18pr\`.
- PR del visor NHI (B-01 a B-04) en preparación: worktree `C:\vrp-trabajo\worktrees\r18-visor`. Pide verificador, ficha y medición en el sitio.

**Cómo se mergea:** `C:\vrp-trabajo\temporales\s235\ficha.py` (fila y cabecera; cambiar la fecha que lleva escrita) y `mergear.sh <pr> <sha>` como tarea en segundo plano.

**Worktrees:** `r18-cobertura` y `r18-visor` son de codex-r18. No tocar `s228-diahist` ni `swir-nhi` (374 cambios sin commitear).

## c. Decisiones del dueño

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | Tarjeta «SIN ANOMALÍA» cuando la nube tapó todas las pasadas de 48 h (el 24-dic: Copahue, Llaima, Villarrica y Chaitén) | Decir «SIN DETECCIÓN, CUBIERTO (nube según modelo)» |
| 2 | Que la paridad pasada a pasada decida los avisos de la auditoría semanal | Sí: tabla sola, de noche; avisar sobre 17 pérdidas en VIIRS 375, 14 en VIIRS 750 y 7 en MODIS |
| 3 | Diurnas de Chillán (#1399, #1401, #1402) y las 5 MODIS diurnas | Aceptarlas como límite, con causa desconocida |
| 4 | Aviso al turno cuando aparece calor en un cráter | Sí, en prueba. Faltan canal y umbral |
| 5 | Otras mejoras del tablero: línea «Anoche», calor sólo de día, desde cuándo y si es más que lo normal | Empezar por «Anoche» |
| 6 | Día histórico, 16-ene al 31-ago | No publicarlo todavía |
| 7 | Destellos que deciden la posición | Medirlos con criterio escrito antes |
| 8 | Grilla de los 44 preliminares, corrida 1 m | No reprocesar la historia |
| 9 | Plantilla para otro observatorio: repositorio de prueba y titular del código | Sí al repositorio con otro token; consultar el titular |
| 10 | `CLAUDE.md` línea 56 | Corregir a 48.334 de 48.360 filas |
| 11 | 34 JSON de abril del detector anterior en Pages | Sacarlos del sitio, sin borrar datos |
| 12 | Borrar `C:\vrp-trabajo\temporales\s234\modis_diurno\l1b` (1,3 GB, público de NASA) | Sí |
| 13 | Actas 16 y 17; variante NHI sin restricción; correos a USGS y GitHub; Google Earth Engine | Ver el bloque S235, sección c |

## d. Resultados de S235

1. **Datos publicados:** completos y coherentes, sin hallazgos nuevos de gravedad 2. Potencia recalculada desde radiancias, identidad, cobertura y sitio contra repo. `C:\vrp-trabajo\temporales\s235\aud_datos\INFORME.md`. Propone pasar `controles.py` a vigilancia semanal.
2. **Paridad, 25-oct a 23-dic, tabla sola:** 724 de 741 alertas publicadas (611 de 621 de noche, 113 de 120 de día); 8 pérdidas de 1 MW o más, ninguna nueva. En 3 de las 17 pasadas de 1 MW o más donde MIROVA dio 0, su imagen está cortada en el cráter. `C:\vrp-trabajo\temporales\s235\aud_paridad\INFORME.md`
3. **Tablero:** 1.407 de 1.407 detecciones iguales entre vistas y datos; hallazgos T1 a T12. `C:\vrp-trabajo\temporales\s235\aud_tablero\INFORME.md`
4. **Sombra:** del 6 al 23-dic ninguna pasada no medida de los 42 esperó más de 20 h, y a ninguno le faltó un día de VIIRS.
5. **NHI:** 12 tomas de 2026 nunca leídas en Láscar y Chillán, ofrecidas por el catálogo desde el primer día.

## e. Hipótesis

- SOSPECHA: esas 12 tomas fallaron al leerse en la carga histórica; `errores_ultima_corrida` se sobrescribe y borró el rastro. El flujo diario puede perder en silencio una toma que falle 15 días.
- SOSPECHA: Terra del 2026-08-01 03:00 miraba inclinado (cenit de 66 a 76 grados): maniobra, sin aviso de NASA consultado.
- DESCARTADO: que esas tomas llegaran tarde al catálogo.

## f. Lecciones

1. Una alarma que lee un insumo publicado por otro flujo necesita vigilar también a ese flujo y sus faltas parciales: #1418 dejó ese hueco y lo cerraron el verificador y Codex.
2. El reinicio de la app corta las esperas en segundo plano; un merge que espera la CI se pierde y el bot puede dejar el PR en conflicto. Comprobarlo al volver.
3. Trabajo partido por año en carpetas propias: Láscar bajó de unos 48 a unos 15 minutos.
4. No anotar en la bitácora algo que todavía no ocurre.

## g. Prompt para S236

```
Eres S236, coordinadora del loop de VRP Chile y única dueña, en el primer nivel.
1. Lee tasks/BLOQUE_ARRANQUE_S236.md (rama loop/activo) y C:\vrp-trabajo\temporales\s235\NOTA_VIVA.md. Comprueba: ficha de main (v1.357 o más), PR abiertos, NRT, sombra, laboratorio, disco.
2. Recoge la ronda 18 de Codex (sesión codex-r18): #1423 con su arreglo y ficha v1.358, el PR del visor NHI, el acta propuesta. Mergea sólo lo verificado y mide el sitio.
3. Lleva las decisiones de la sección c en un solo mensaje corto y ejecuta las aprobadas, partiendo por la tarjeta bajo nube.
Reglas: A45, A47, git add por archivo, ficha al mergear, verificador limpio en otro modelo, español de Chile, sin guiones largos ni la palabra vetada para máximos, rutas absolutas, nada de citas del dueño ni de contactos externos en git. Sesiones paralelas anidadas.
Bitácora: C:\vrp-trabajo\temporales\s236\NOTA_VIVA.md.
```
