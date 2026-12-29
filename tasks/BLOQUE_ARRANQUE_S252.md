# Bloque de arranque S252 (escrito por S251, 2026-12-29)

Bitácora con horas: `C:\vrp-trabajo\temporales\s251\NOTA_VIVA.md`. **Verificar todo antes de creerlo.** Rutas cortas: `C:\vrp-trabajo\temporales\`.

## a. En una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| Nueve reglas de MIROVA en los 11, en vivo | mergeado, v1.454, desde el NRT de las 13:10 UTC del 29-dic | PR 1534, merge feeb467a3; tag `pre-s251-encender-reglas` |
| Pasada partida y rótulo de MIROVA | mergeado y visto en el sitio, v1.456 | PR 1537 (incluye 1536) |
| Etapa 1, 1-sep a 28-dic | completa, 119 días por 11 volcanes | runs 52479162580 y 52565548182 |
| Regla del borde (D48, D49, S192) | en código, apagada; prueba sellada leída | PR 1538 (c3441037a o posterior; la CI se cortaba a los 30 minutos y la lateral subió el tope a 45 en `tests.yml`), `s251\juez_AB.txt` y `juez_AC.txt` |
| Encenderla en MODIS y VIIRS 375 | PR en preparación por la lateral constantes, apilado sobre s251-recorte | |
| Las reglas en los 42 | PR 1539, ficha v1.457 puesta, verificador dice que sí; el CI falló por dos textos, corregidos, y corre de nuevo; la cadena de S251 lo mergea sola si sale verde | `s251\verif_1539\INFORME.md` |
| Etapa 2, enero a agosto de 2026 | corriendo desde 18:43 UTC, unas 17 horas | run 52588700314 |

## b. Aprobado por Nicolás el 2026-12-29 (cada cosa con su condición)

1. **PR 1539:** mergear con el CI verde. S251 agregó un verificador: si halla algo de gravedad 3 o más, se le cuenta antes.
2. **Encender el recorte en MODIS y VIIRS 375:** si el verificador del 1538 dice que sí (`s251\verif_1538\INFORME.md`, agente en Fable) y el CI está verde. VIIRS 750 NO: encendió Láscar 14-dic 17:18.
3. **Reemplazar la historia de septiembre a diciembre de los 11 por la recalculada:** con respaldo previo, y después de encender 2.

**Corriendo dentro de S251 al abrir S252** (no archivarla hasta que terminen): la cadena que mergea el 1539 con el CI verde y el verificador en Fable del 1538. Los dos dejan su resultado en disco o en GitHub.

## c. Cola, en orden

1. Mergear 1539 (la cabeza está en `s238\head1539`; cadena `s241\subir_y_mergear.sh 1539 s251-encender-42 WORKTREE`). Si el modo automático bloquea, preguntar; no rodear.
2. 1538 y el PR que lo enciende: fichas v1.458 y v1.459; tag previo; sin NRT corriendo.
3. **Reemplazo.** El ensayo ya está hecho: `s251\final_e1.sh` (unión en `s251\e1n\tot\U`, comparación en `comp.txt`). Repetirlo sobre el `origin/main` del momento, con `--max-sin-par 15` (dos pasadas diurnas de Aqua, 11-dic 21:10 y 20-dic 21:55, 0 MW, sin versión definitiva en NASA). Tag previo. Mirar cómo publica `aplicar_historia.py` y el orden con el NRT. Después: el tramo del 29-dic hasta el encendido se recalcula aparte, y se revisa el tablero en el navegador.
4. Etapa 2: al terminar, relanzar lo que falte con el mismo tag; leer con `tasks/S251_PREREG_ETAPA2.md`. Los recortes permiten medir cualquier regla sin NASA (`scripts/rehacer_desde_recortes.py`, unos 5 minutos por trozo con 3 procesos).
5. **Aqua:** la posición rápida se reconstruye (`s251\aqua\INFORME.md`): 2024 y 2025 con datos públicos, de 28 a 98 de 108 alertas; 2026 pide unos 460 archivos chicos de NASA. La lateral aqua escribe el flujo y el módulo; se lanza cuando NASA quede libre.
6. Alertadas todas sin fondo (Láscar 14-dic, Peteroa 10-dic, Lastarria 10-oct): MIROVA da 0; hipótesis C de `S251_PREREG_ETAPA2.md`. La lateral constantes la investiga; si se explica, D48 en VIIRS 750 se vuelve a juzgar.
7. **30-dic: lectura sellada de la demora de MODIS de día**, por un agente que no haya leído `s246\causas.txt`, `latencia_14dic_salida.txt` ni `latencia_salida.txt`.
8. Etapas 3 a 6 del plan de la historia (`tasks/S248_PLAN_HISTORIA.md`). `scripts/cola_historia.py:40` todavía usa el método anterior: la cola sigue pausada.

## d. Paridad, 1-sep a 28-dic (alertas de MIROVA en que damos su cifra)

| Satélite | Publicado hoy | Con el reemplazo |
|---|---|---|
| VIIRS 375, noche y día | 474 de 744; 30 de 75 | 730; 72 |
| VIIRS 750, noche y día | 96 de 237; 30 de 60 | 234; 57 |
| Terra, noche y día | 2 de 32; 0 de 10 | 31; 10 |
| Aqua, noche y día | 6 de 61; 0 de 17 | 31; 6 |

Publicamos con MIROVA en 0: 42 pasadas hoy, 11 con el reemplazo. Parte de estas pasadas sirvió para hallar las reglas. Condición 4 de la regla: falla en Aqua de noche por un caso, Chillán 3-nov 08:10, explicado por la posición (`s251\aqua\CHILLAN_3NOV.md`, sin verificador).

## e. Hallazgos

- Suomi NPP: la posición de NOAA acerca, pero NO CUMPLE su prueba. Queda sellada bajo 50 grados para enero a agosto (`S251_PREREG_ETAPA2.md`, A).
- La caja de 2,5 km y el fondo desde el sur CUMPLEN en siete volcanes ajenos (`experiments/_s251_preliminares/RESULTADO.md`).
- GITCO de NOAA no se borra a los 91 días (GMTCO sí): corregir la memoria.
- Ningún otro valor heredado de VIIRS 750 tiene un rival mejor (`s251\constantes\INFORME.md`, censo).

## f. Espacio

Quitados 11 worktrees cerrados. `s251\INVENTARIO_ESPACIO.md`: 1,2 GB borrables sin pérdida; Nicolás no ha respondido. `s251\rec_sellados` (5 GB) y `D:\claude\vrp-chile\vrp-trabajo\s251_recortes` (5 GB): no borrar hasta hacer el reemplazo; GitHub los guarda 90 días.

## g. Lecciones

1. `aplicar_historia.py` rehúsa todo si falta un día y deja la copia igual: comparar entonces da «0 cambios». Exigir que la copia haya cambiado. REGLA GENERAL.
2. No medir desde un árbol que otra sesión edita: copia aparte fija en un commit. REGLA GENERAL.
3. Guardar el recorte de cada pasada cambió el costo: una regla se prueba en cuatro meses en una hora.
4. La diferencia entre versiones de un archivo de NASA puede ser sólo de posición, y otra agencia puede guardar la versión perdida.

**Laterales abiertas:** constantes (`local_8e382f1c-ce2c-4209-98b7-fc7a9cb2d137`), aqua (`local_9ce4fb42-89e0-41db-8c1c-73900b157b51`), preliminares (`local_2294a632-87fc-46db-bce0-f4b81606a859`, se archiva al mergear 1539). **Reglas:** sección h de `tasks/BLOQUE_ARRANQUE_S247.md`. El token de GitHub sigue en `settings.json`: recordárselo.

## h. Prompt para retomar

```
Título: S252 VRP Chile: coordinadora del loop
Eres S252, coordinadora del loop de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Lo primero: get_session("self"); si no estás en el primer nivel, detach_session("self").
Lee tasks/BLOQUE_ARRANQUE_S252.md (rama loop/activo) y contrástalo con el remoto. Sigue la sección c en orden; lo aprobado y sus condiciones están en la b.
Archiva S251 si nada suyo corre.
```
