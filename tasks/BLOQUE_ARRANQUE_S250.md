# Bloque de arranque S250 (escrito por S249, 2026-12-29 02:50 UTC)

S249 coordinó del 28-dic 21:30 al 29-dic 02:50 UTC. Cerró porque Nicolás pidió pasar a la siguiente coordinadora y seguir toda la noche. Bitácora con horas: `C:\vrp-trabajo\temporales\s249\NOTA_VIVA.md`.
**Verificar todo antes de creerlo.** Las rutas cortas son de `C:\vrp-trabajo\temporales\`.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| Método del 28-dic en producción | **visto**: VIIRS desde las 20:10 UTC, MODIS desde las 23:30, Aqua rápida con la definitiva al lado, tarjetas en el sitio | Chillán V750 18:36: 36,609 contra 36,61 de MIROVA; 62 pasadas con MIROVA en 0, publicamos 0 |
| Herramienta para reemplazar la historia | en main, v1.449, con verificador en dos vueltas | PR 1528, `experiments/_s249_historia/`, tests/test_historia_s249.py (64) |
| Arreglos menores | en main, v1.450 | PR 1530 |
| Bajar cada imagen una sola vez | en main, v1.451; **falta el piloto con imágenes reales** | PR 1529, `scripts/reproc_compartido.py` |
| Piloto de la historia, Láscar y Chillán, 17 al 27-dic | hecho: 279 de 279, 0 sin par; V750 15 a 31 de 31, V375 17 a 33 de 38, Aqua 1 a 8 de 11 | run 52390720314, `s249\pil` |
| Etapa 1 | **cancelada a propósito** con 29 de 83 trozos listos: V375 y MODIS cambian de reglas. V750 de esos trozos sirve | run 52398295594 (artefactos 30 días), tag `s249-historia-etapa1` |
| Tres reglas nuevas de VIIRS 375 | verificadas en la cohorte donde se hallaron; **prueba sellada corriendo** | run 52431964326, rama y tag `s249-prereg-v375-sellado`; `tasks/S249_FRENTE_V375.md` |
| Reglas nuevas de MODIS (banda 32, caja de Chaitén y Copahue) | verificadas; **falta la prueba con noches quietas** | rama `s249-prueba-modis`; `tasks/S249_FRENTE_MODIS.md` |
| Limpieza (encargo de S1 Workspace) | entregada, sólo revisión | `C:\Users\nmend\OneDrive\Escritorio\claude\LIMPIEZA_2026-12-28\VRP.md` |
| Cola `cola-historia.yml` | PAUSADA, seguir así | hasta terminar la etapa 4 |

**En vuelo al cerrar:** la prueba V375 (18 trozos, unas 2 h desde las 02:18 UTC) y un agente de S249 (Fable) que termina de armar y sellar la prueba MODIS en `C:\vrp-trabajo\worktrees\s249-prueba-modis`. S249 te avisa por mensaje cuando acabe. Si a las 03:45 UTC la rama no está en GitHub, termínala tú.

## b. Qué autorizó Nicolás y hasta dónde

**Aprobado por Nicolás el 2026-12-29:** trabajar toda la noche sin pedir permiso, con commits, PR, merges y las sesiones y corridas que hagan falta, probando todo lo que acerque a la paridad; él revisa en la mañana. Fable, si hace falta.

Así lo leyó S249, y así conviene seguir:
- **Sin preguntar:** pruebas, agentes, corridas de NASA (una a la vez), código nuevo en main **con su bandera apagada en producción**, y el recálculo completo de la historia en carpeta propia.
- **Listo para que él decida en la mañana:** encender reglas nuevas en producción (A45), reemplazar lo publicado, y publicar o no los reflejos solares. No lo dijo expresamente, y son cambios visibles para quien usa el tablero. Dejarlo a un sí de distancia no atrasa nada.

## c. Cola de la noche, en orden

1. **Leer la prueba V375.** Bajar los `res-*` y correr `python experiments/_s249_prueba_v375/evaluar.py CARPETA` en el worktree `s249-prueba-v375`. Aplicar la regla sellada tal cual. Guardar los recortes. El techo puede quedar SIN DATO (hay tres saturadas): se repite con pasadas nuevas de Chillán.
   Con los recortes nuevos, buscar la caja de Cordón Caulle y Chaitén, eligiendo en una mitad y juzgando en la otra.
2. **Lanzar la prueba MODIS** cuando termine la anterior: banda 32 con temperatura de la 31 o de la 32, caja mayor, sin corte de reflejo (informa), y 2024 y 2025. Falta sobre todo ver que no encienda noches quietas.
3. **Piloto de imágenes compartidas** (comandos en el cuerpo del PR 1529 y abajo). Si da igual que el flujo de siempre, usarlo para el recálculo.
4. **Implementar las reglas que CUMPLAN**, cada una con bandera, apagada en `mirova_equivalent` y encendida en un perfil de reproceso nuevo (`_s172_retro_s250`), con prueba antes, verificador en otro modelo, ficha y divergencias (D42 en adelante). Tag defensivo antes de tocar el detector.
   Ojo: `aplicar_historia.py` reconoce el método nuevo por `triangulos` y `fondo`; hay que darle la marca de las reglas nuevas, o creerá que lo escrito desde el 28-dic ya está al día.
5. **Etapa 1 con las reglas definitivas** (1-sep a 27-dic, y el 28 aparte), y seguir con 2, 3 y 4 si alcanza. Regla en `experiments/_s249_historia/REGLA_ETAPA1.md`; comparar con `comparar_mirova.py`. Aqua del 21 al 28-dic se rehace con `rapidas_aqua.py` desde los recortes rescatados.
   Las ventanas no pueden cruzar el 1 ni el 16 de octubre de 2026: `2026-09-01:2026-09-30,2026-10-01:2026-10-16,2026-10-17:2026-12-27`.
6. **Seguir buscando paridad** en lo que quede sin explicar (sección e), con agentes que sólo usen datos en disco mientras NASA esté ocupada.
7. **30-dic: lectura sellada de la demora de MODIS de día**, por un agente que no haya leído `s246\causas.txt`. No abrir antes `latencia_14dic_salida.txt` ni `latencia_salida.txt`.
8. Respaldar los recortes únicos de Aqua rápida (43 MB, `D:\claude\vrp-chile\vrp-trabajo\temporales\s248_aqua_rapida\rec`): hoy sólo están en D: y en un artefacto que vence a fines de enero.
9. **En la mañana, para Nicolás:** un resumen corto con qué cumplió, qué no, la tabla antes y después contra MIROVA, y las decisiones de la sección d con recomendación.

Piloto del punto 3 (nunca dos a la vez):
```
gh workflow run reproc-compartido.yml -f profile=_s172_retro_paquete -f volcanoes=Calbuco,Osorno,Hudson -f ventanas=2026-09-15:2026-09-16 -f max_days=2
gh workflow run reproc-historia-via.yml -f profile=_s172_retro_paquete -f volcanoes=Calbuco,Osorno,Hudson -f ventanas=2026-09-15:2026-09-16 -f max_days=2
```
Bajar con `gh run download` en A y B; `separar_trozos.py --perfil _s172_retro_paquete --volcanes Calbuco,Osorno,Hudson --ventanas 2026-09-15:2026-09-16 --salida A2 A`; `unir_trozos.py` de A2 y de B; `comparar_piloto.py UA UB` debe salir 0.

## d. Decisiones que espera Nicolás

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | Encender en producción las reglas de V375 y MODIS que cumplan su prueba | Sí, sólo las que cumplan | 29-dic |
| 2 | Reflejo solar: MIROVA sólo anula en VIIRS 750. Igualarla muestra unas 16 alertas lejanas en 78 días que parecen reflejos, no calor | No publicarlas, o sólo en la vista con lejanas y rotuladas | 29-dic |
| 3 | Reemplazar lo publicado, etapa por etapa, con el resultado a la vista | Sí, si cumple la regla | 28-dic |
| 4 | Publicar o no el día de enero a agosto de 2026 | Decidir con el recálculo | 28-dic |
| 5 | Borrar lo de clase A de `VRP.md` (4,4 GB en C:) y los worktrees de la sección g | Sí | 28-dic |
| 6 | OVDAS: captura de su tabla, PC encendido, 30 días en paralelo, titular y suplente de los avisos | Igual que en el bloque S249, sección c | 28-dic |
| 7 | Si la presentación traía otros gráficos | Pedirle la imagen | 25-dic |

Sólo él puede: **revocar el token de GitHub de `settings.json`**, renovar el permiso de NASA antes del 15-ene (vence el 2027-01-22), avisar a OVDAS que la historia aparecerá como actualizada, borrar en cron-job.org el despacho de la sombra de los 11 e iniciar sesión en Google Earth Engine.

## e. Hallazgos, problemas e hipótesis

- CONFIRMADO en su cohorte, con verificador: VIIRS 375 usa 367 K (4,54325) para la muestra saturada; caja sensible de 14 x 14 centrada en (X0, Y0), salvo Caulle y Tupungatito; de día es más exigente fuera de la caja. Que sean 20 desviaciones exactas es SOSPECHA (17 a 24 casi igual). De 343 a 382 de 396.
- CONFIRMADO con verificador: MODIS calcula el NTI con la banda 32 (también en las miniaturas de MIROVA, 106 de 106 Terra). La temperatura aparente con la 31 es SOSPECHA. Chaitén y Copahue tienen caja mayor que 5 x 5; el tamaño es SOSPECHA.
- CONFIRMADO con verificador: el corte por reflejo solar sólo existe en VIIRS 750.
- CONFIRMADO en un caso y SOSPECHA fuerte en dos: MIROVA procesó de día con umbral de noche. No es regla: no adoptarlo. Marca Día o Noche de los archivos, sin mirar.
- Una alerta nueva con MIROVA en 0 en el piloto: Chillán Aqua 22-dic 21:35, 4,275 MW, 1,2 % sobre el umbral. Con la regla de la etapa 1 cuenta como incumplimiento si se repite.
- SIN EXPLICAR: 5 diurnas de Chillán con NOAA-21 en V375; Lastarria 25-dic 20:15 Aqua (4,41, lejana); Láscar 4-jun; Chillán 9 y 14-nov Terra a 61 grados; costura de gránulos en Villarrica 25-sep (falta el recorte vecino); Suomi NPP parece usar otra posición, sólo importa para la historia.
- El archivo de MIROVA hasta 2025 trae 49 celdas saturadas con 4,6593: no aplicar 367 K a esos años sin probarlo.

## f. Cerrado, no rehacer

- V375 y el ángulo de mira: la imagen ya es idéntica de 0 a 70 grados (GeoTIFF de MIROVA). No es el remuestreo.
- MODIS: umbral con factor fijo, sin segunda pasada, media de 8 vecinas y K1 en -0,8: descartados con números en el informe.
- El comando de la etapa 1 del plan de S248 se rehusaba por el límite de octubre: corregido arriba.
- «Los archivos de OVDAS no incluyen 2024»: falso, ya lo incluyen.

## g. Lecciones y reglas

1. Antes de una corrida de muchas horas, agotar lo que falta del método: la etapa 1 se canceló a las 4 horas porque la investigación partió después. REGLA GENERAL.
2. Un verificador que muta el código encontró 16 huecos en pruebas que estaban en verde. Pedir siempre mutaciones en una herramienta que escribe datos publicados. REGLA GENERAL.
3. Un perfil nuevo pide declarar sus interruptores y sumarse a cuatro listas (S153, S193, S216, S217): correr esas pruebas antes de subir. CI de 22 minutos perdida.
4. Una pieza que se da por «límite aceptado» se reabre cuando otro sensor muestra una regla nueva (D39). REGLA GENERAL.

Qué trabó: un corte de red botó a un agente (se retomó sin pérdida) y una prueba con límite de 110 segundos se cortó.

**Reglas:** las de la sección h de `tasks/BLOQUE_ARRANQUE_S247.md`. Una sola tanda de NASA a la vez. Parar bajo 3 GB. Máximo tres agentes. Ficha: `s236\ficha.py` y su fila en `s238\fila_X.txt`; merge: sha en `s238\headN` y `s241\subir_y_mergear.sh`.
Worktrees de S249 ya mergeados y subidos (1,3 GB): `s249-historia`, `s249-compartida`, `s249-menores`. Se suman a los siete de S248 (3,0 GB). Temporales grandes de S249, borrables después de leer las pruebas: `s249\f375\rec`, `s249\fmodis`, `s249\verif_375` (2,2 GB).

## h. Prompt para retomar

```
Título: S250 VRP Chile: coordinadora del loop
Eres S250, coordinadora del loop de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Lo primero: get_session("self"); si no estás en el primer nivel, detach_session("self").
Lee C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\tasks\BLOQUE_ARRANQUE_S250.md (rama loop/activo) y contrástalo con el remoto. Sigue la sección c en orden, con los límites de la sección b.
Archiva S249 y las anteriores del proyecto si nada suyo corre.
```
