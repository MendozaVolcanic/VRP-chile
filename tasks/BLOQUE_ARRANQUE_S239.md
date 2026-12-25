# Bloque de arranque S239 (escrito por S238, 2026-12-25)

S238 coordinó desde las 02:52 hasta las 09:05 UTC del 2026-12-25 y cerró por contexto (550 mil).
Bitácora: `C:\vrp-trabajo\temporales\s238\NOTA_VIVA.md`. **Verificar todo antes de creerlo.**

## a. Todo en una pantalla

| Qué | Estado al escribir | Evidencia |
|---|---|---|
| main | ficha v1.387 | mergeados #1438 a #1442, #1444 a #1452 y #1454 |
| #1456, nota D15 del catálogo | ficha v1.388 puesta, no draft, `pytest` corriendo; **sin nadie esperándolo** | `a38d58d3a`; verificador APROBAR en `5bcd51556` |
| #1453, auditoría de noche y día | borrador; CI y verificador corriendo sobre `14eda4a4e` | sesión `local_32eb211f-e994-404f-89ec-12ade4a55bae`; `s238\informe_acta17.md` |
| #1457, «Series por volcán» en el menú | borrador; CI corriendo; 55 pruebas del visor pasan y probado en navegador con Láscar | `44e35cd80`, rama `s238-menu`; sin verificador |
| #1455, atrasos del NRT (riesgo alto) | borrador; CI verde en `25b233f47`; faltan veredicto y quizás un commit de pruebas | sesión `local_2dcd72b2-5963-4c41-8457-23037ffc1534`; `s238\informe_escrituras.md` |
| Codex, ronda 19 | preparada, sin lanzar; señuelos 0 fallas en los cuatro perfiles | sesión `local_b234ab14-7613-42dd-a240-4d7241a892db`; alarma 26-dic 20:07 de Chile; `s238\informe_codex19.md` |
| Variante NHI | descargando: 500 leídas y 894 por leer a las 08:58 UTC, 5,2 por minuto; nada evaluado | sesión `local_0b5fdfe5-61f5-45b4-88e1-8cb399a02922` (cuelga de S237); `s237\bajar_tenaz.log`; proceso separado de la app |
| Potencia y destellos | terminados: no cambiar nada | `s238\informe_potencia.md`, `s238\informe_destellos.md`; sesión `local_ec0213e6-e4f5-4c43-ab60-e9e4b8610f71`, archivarla al entrar #1456 |
| NRT | verde a las 08:10 UTC, en 6 min | |
| Disco | C: 16 GB libres (eran 53 a las 03:00 UTC); D: 17 GB | `pagefile.sys` ocupa 23 GB y usa 98 MB: se recupera al reiniciar el PC |

**El estado se fijó con trabajo en curso:** las sesiones de la tabla y las CI. S238 detuvo todas sus esperas de merge.

## b. Cola, en orden

1. **#1456:** `bash C:/vrp-trabajo/temporales/s238/subir_y_mergear.sh 1456 s238-d15 C:/vrp-trabajo/worktrees/s238-d15`, en segundo plano. Después archivar la sesión de potencia.
2. **#1453** (merge autorizado): con CI y APROBAR sobre el sha final, ficha siguiente (fila en su informe), merge y `audit-weekly.yml` a mano. Resultado esperado: VERDE, con MODIS «sin juzgar» de noche (12 de 15) y de día (4 de 15).
3. **#1457** (menú): verificador corto, ficha, merge y mirar el sitio. Se le anunció al dueño que se publica al pasar las pruebas.
4. **#1455** (NRT): al tener veredicto, **mostrárselo al dueño y pedir su sí**. Mergear sin un NRT corriendo y mirar la corrida siguiente: los 11 suben y cada «NRT update» toca sólo su volcán. Después lanzar `sombra-34.yml` con un volcán.
5. **NHI:** al terminar la descarga, cuántas quedaron sin leer y en qué prueba caen; evaluar UNA vez con el criterio de `8d9714b6e`. El resultado no cambia el visor.
6. **Codex 19:** si la alarma no suena, escribir «sigue» a su sesión después del 26-dic 22:48 UTC. Si un señuelo se lee, no se lanza y decide el dueño.
7. **Limpieza de worktrees:** los de PR mergeados están limpios y subidos (s237-banda, -experimental, -juzgadas, -series, -sinrec1 a 3, -tablero; s238-actas, -despertar, -escrituras, -ficha-nocturna, -ficha-pagina, -panel-pasada, -prelim, -sitio). s237-turno es de #1443, cerrado sin mergear: su rama está en el remoto. Leer antes DETALLE, sección Worktrees. No tocar s228-diahist, s237-nhi ni s237-variante.
8. Ideas ofrecidas al dueño, sin respuesta: historia de los 10 preliminares nuevos; calor débil de Cordón Caulle con Landsat térmico.
9. Pendientes anteriores: `BLOQUE_ARRANQUE_S237.md`, sección b, punto 9, salvo los destellos, ya medidos.

## c. Aprobado por el dueño el 2026-12-25

- Actas 16 y 17 de Codex; banda semanal sin las pérdidas aceptadas; visor por volcán; marca de despertar (0,1 MW en 3 noches de 7 días, mismo punto, o una pasada de 10 MW; 30 días en la tarjeta); ficha nocturna. Todo en main.
- #1453, con límites del día: por pasada, n de 15, MODIS 70 %, VIIRS 375 80 %, VIIRS 750 80 %.
- **El correo al turno se canceló:** #1443 cerrado. No reabrir.
- A45 sigue rigiendo: nada en `process_*.py`, `store.py` ni `mirova_equivalent.yaml` sin su sí.

## d. Decisiones que espera el dueño

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | Aplicar el arreglo de los atrasos del NRT (#1455) | Sí, cuando tenga veredicto; hasta entonces basta no mergear durante el NRT |
| 2 | Cuatro alertas diurnas de septiembre sólo por OCR (Isluga 4 y 14, Chaitén 11, Láscar 19) | Dejarlas sin aceptar; ese canal era poco fiable y ya salieron de la ventana |
| 3 | R17-03: retirar la suma opcional por píxel de `store.py` (A45) | Sí, con calma: el flag está apagado y nadie lo lee |

Sólo él puede: iniciar sesión en Google Earth Engine (`C:\vrp-trabajo\temporales\s231\nhi_gee\INSTRUCCIONES.md`); revocar el token de GitHub de `settings.json` (comprobado: sigue ahí); borrar `D:\codex-vrp-0ac5b898c`; reiniciar el PC si falta espacio en C:.

## e. Hipótesis y hallazgos

- CONFIRMADO: `borde` funciona con archivos reales (15 de 34 en la primera corrida) y la alarma de los 11 da OK.
- CONFIRMADO en repo local: un merge a main durante el NRT hace bajar toda la historia del segundo padre. En la corrida 51737324363 costó 734 s en Planchón-Peteroa.
- DESCARTADO: que la demora de la corrida de las 01:10 (51699520010) sea lo mismo: los dos registros leídos trajeron main en 2 s. Causa sin explicar.
- DESCARTADO: el ángulo del satélite como causa principal de las diferencias de potencia (p 0,46 en la dispersión). Son celdas al borde del umbral: 17 de 1.142 pares (1,5 %).
- DESCARTADO: que los destellos nos separen de MIROVA: en 33 de 34 pasadas ella también las ubica fuera de la cumbre.
- DESCARTADO: 0,5 MW para la marca de despertar: dejaba fuera a Lastarria y Copahue.
- SOSPECHA: tres de los ocho pares de potencia siguen sin causa.

## f. Lecciones

1. No mergear con un NRT corriendo: `s238\mergear.sh` ya espera.
2. Una espera que lee GitHub debe distinguir «sin respuesta» de «no mergeado»: `cadena4.sh` se detuvo en falso y ahora reintenta.
3. Un umbral pensado sobre los preliminares se prueba antes en los 11 con actividad conocida.
4. Una página nueva se enlaza desde el menú: con un solo enlace profundo el dueño no la encontró.
5. Comprobar que un puerto local esté libre: en Windows dos servidores escuchan el mismo y responde el ajeno.
6. No dejar ayudantes con nombres genéricos en la carpeta temporal compartida: una sesión importó el de otra y ejecutó su cambio.
7. Una descarga larga atada a la sesión muere con ella sin aviso: proceso separado, registro propio y vigilancia.

## g. Reglas para S239

Primer nivel, no anidada. Única que mergea. A45, A47, `git add` por archivo, ficha al mergear (`C:\vrp-trabajo\temporales\s236\ficha.py`; fila en `s238\fila_N.txt`, sha en `s238\headN`; `subir_y_mergear.sh PR RAMA WORKTREE`, y `tras.sh PREVIO PR RAMA WORKTREE` para encadenar), verificador limpio en otro modelo, lanzar a mano cada flujo cambiado, medir el sitio. Lo pesado del PC va de a uno: `python C:/dev/turno_cpu/turno.py "VRP: que es" -- comando`. Agentes: `C:\vrp-trabajo\temporales\s236\REGLAS_AGENTES.md`. No tocar `s228-diahist` ni los archivos sin seguimiento de la raíz. Cierra hacia 300 o 400 mil tokens.
