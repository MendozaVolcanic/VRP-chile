# Verificación independiente del fondo MODIS (S248)

## Veredictos
| Punto | Veredicto |
|---|---|
| (a) filas repetidas por latitud | CONFIRMADO en Terra; en Aqua sólo la muestra de 2026 lo distingue |
| (b) triángulos en grados | CONFIRMADO |
| (c) media de vecinas no alertadas | CONFIRMADO 3x3 (1 a 4 alertadas) y 5x5 (5 a 18). 7x7 y el corte en 30: SIN DATO |
| Producción no hace ninguna | CONFIRMADO (código, y reproduce lo publicado en 215 de 216) |

## Objetivos (csv30.py)
30 filas al azar, y las 279 completas, calzan con el CSV en número de celdas, radiancia caliente, fondo, cenit, satélite y día o noche. La potencia del CSV viene en watts (V = VRP/1e6). Una fila marcada noche es de las 20:10 UTC (Chaitén 2025-05-14, Aqua): conviene revisar su rótulo.

## Meses pares, noche, n 132 (an25.py): hoy / nuevo
| Grupo | n | mismas celdas | caliente 0,1 % | caliente 0,5 % | fondo 0,5 % en esas | potencia 1 % |
|---|---|---|---|---|---|---|
| Todos | 132 | 70/80 % | 36/50 % | 48/62 % | 17/96 % (79 de 82) | 7/51 % |
| Terra | 61 | 74/89 | 62/87 | 64/87 | 18/100 | 7/87 |
| Aqua | 71 | 68/72 | 13/18 | 34/41 | 17/90 | 7/20 |
| Láscar | 110 | 78/81 | 39/51 | 53/64 | 19/97 | 8/52 |
| Resto | 22 | 32/73 | 18/45 | 23/55 | 0/92 | 0/45 |

## Orden de la elección (signos.py, perN.py)
La 3x3 preregistrada sola da 69 de 82 (84 %) en los pares, sobre el 70 % exigido (gana 56, pierde 1). El veredicto no depende de la ampliación.
La ampliación a 5 y 7 no fue una prueba ciega: se decidió tras ver fallar los pares. En los impares hay sólo 2 pasadas con 5 o más alertadas y radiancia igual (5x5 2 de 2, 3x3 0 de 2). En los pares, 5x5 10 de 10 y 3x3 0 de 10. El máximo de alertadas es 18: la ventana 7 no tiene ningún dato.
Además, la grilla y la regla salieron de muchos intentos en los impares (90 reglas, 2 bandas, 3 grillas según ELEGIDA.md, que no recomprobé).

## Ablación 2026, potencia a 1 % o 0,01 MW (abl.py)
a = filas, b = grados, c = fondo.
| Turno | n | hoy | a | b | c | ab | ac | bc | abc |
|---|---|---|---|---|---|---|---|---|---|
| Noche Terra | 66 | 8 | 7 | 8 | 28 | 7 | 30 | 47 | 58 |
| Noche Aqua | 104 | 7 | 9 | 4 | 9 | 5 | 12 | 22 | 35 |
| Día Terra | 12 | 0 | 0 | 0 | 1 | 0 | 2 | 6 | 10 |
| Día Aqua | 20 | 0 | 0 | 0 | 1 | 0 | 1 | 3 | 3 |

## Regla de filas según el sentido (dia.py)
Potencia a 1 %, quitar la fila del barrido posterior (la regla propuesta) / la del anterior / ninguna:
2025 noche Terra 110/91/96 de 123; Aqua 23/21/24 de 140. 2026 noche Terra 58/45/47; Aqua 35/25/22. 2026 día Terra 10/6/6 de 12; Aqua 3/4/3 de 20.
La regla necesita el signo del recorrido (norte o sur); aplicada con él funciona en Terra de noche y de día. En Aqua de día no se distingue nada.

## Bordes (bordes.py)
Con la regla 3/5/7 no hubo ninguna alertada sin vecina libre (con 3x3 fija, 2 pasadas en 2025 y 1 en 2026), ninguna en el borde de la grilla, ninguna vecina sin dato ni potencia menor o igual a 0. Son casos NO PROBADOS: hay que definir qué hacer antes de producción (mi guion sumaría fondo 0 a esa celda, que infla la potencia).

## Aqua (aqua2.py, shift.py)
Calza 12 a 18 % a 0,1 % en todos los ángulos de vista (Terra 83 a 96 %), y ni la regla de filas ni la banda 21 lo arreglan. Entre pasadas con las mismas celdas la diferencia va para los dos lados (percentiles 10 y 90: -1,1 % y +1,8 %). Ningún corrimiento común de geolocalización mejora. La prueba de corrimiento por pasada no informa nada (su nulo da lo mismo).
La hipótesis del producto rápido de NASA queda como SOSPECHA sin prueba: no hay recortes NRT para compararla. (aqua.py usa las N celdas más radiantes como sustituto del detector y resultó mal instrumento: no citarlo.)

## Sin comprobar
Negativas de día (no corrí esa cohorte: no hallé sus recortes); las negativas de noche no traen ángulo del Sol; la causa de Aqua; la ventana 7.

## Casos, uno por uno (salida de casos.py)

```
=== y25 n=277 MIROVA>0: 277 | MIROVA=0: 0
publica hoy/nuevo en MIROVA=0: 0 0
PIERDE 0 
GANA 1 Counter({('noche', 'TERRA'): 1})
ENCIENDE falsa 0 
APAGA falsa 0 
PEOR >10 pts 15 Counter({('noche', 'AQUA'): 12, ('noche', 'TERRA'): 3})
    Lascar 2025-02-21 07:05:00 AQUA noche MIR 0.693 hoy 0.615 nuevo 0.413 n 2 1 summit
    Lascar 2025-03-12 06:25:00 AQUA noche MIR 0.892 hoy 0.958 nuevo 0.694 n 3 3 summit
    Lascar 2025-03-15 06:45:00 AQUA noche MIR 1.578 hoy 1.394 nuevo 2.022 n 4 4 summit
    Lascar 2025-03-17 06:25:00 AQUA noche MIR 0.623 hoy 0.832 nuevo 0.265 n 2 1 summit
    Lascar 2025-03-22 06:25:00 AQUA noche MIR 0.749 hoy 0.833 nuevo 1.157 n 3 4 summit
    Lascar 2025-04-10 07:20:00 AQUA noche MIR 1.599 hoy 1.61 nuevo 1.778 n 4 5 summit
    Lascar 2025-04-12 07:00:00 AQUA noche MIR 0.744 hoy 0.719 nuevo 0.851 n 2 2 summit
    Lascar 2025-04-14 06:40:00 AQUA noche MIR 0.786 hoy 1.11 nuevo 1.335 n 4 4 summit
    Lascar 2025-05-07 06:50:00 AQUA noche MIR 2.497 hoy 2.531 nuevo 3.187 n 6 6 summit
    Lascar 2025-05-15 07:05:00 AQUA noche MIR 1.674 hoy 1.672 nuevo 1.442 n 3 3 summit
    Lascar 2025-05-24 02:30:00 TERRA noche MIR 0.577 hoy 0.685 nuevo 0.879 n 3 3 summit
    Lascar 2025-07-10 02:15:00 TERRA noche MIR 0.398 hoy 0.552 nuevo 0.742 n 1 2 summit
    Lascar 2025-07-14 06:40:00 AQUA noche MIR 0.184 hoy 0.33 nuevo 0.425 n 2 2 summit
    Lascar 2025-08-21 02:00:00 TERRA noche MIR 2.11 hoy 2.207 nuevo 2.509 n 2 3 summit
    Lascar 2025-11-14 07:25:00 AQUA noche MIR 0.212 hoy 0.268 nuevo 0.347 n 1 1 summit
=== y26 n=216 MIROVA>0: 202 | MIROVA=0: 14
publica hoy/nuevo en MIROVA=0: 14 7
PIERDE 0 
GANA 6 Counter({('dia', 'AQUA'): 3, ('noche', 'TERRA'): 1, ('dia', 'TERRA'): 1, ('noche', 'AQUA'): 1})
ENCIENDE falsa 0 
APAGA falsa 7 Counter({('noche', 'TERRA'): 3, ('dia', 'AQUA'): 2, ('dia', 'TERRA'): 1, ('noche', 'AQUA'): 1})
    Llaima 2026-07-24 01:05 TERRA noche MIR 0 hoy 0.114 nuevo 0 n 1 0 None
    NevadosDeChillan 2026-10-25 01:00 TERRA noche MIR 0 hoy 2.198 nuevo 0 n 3 0 None
    NevadosDeChillan 2026-10-27 20:35 AQUA dia MIR 0 hoy 5.656 nuevo 0 n 1 0 None
    NevadosDeChillan 2026-11-04 13:35 TERRA dia MIR 0 hoy 4.784 nuevo 0 n 2 0 None
    NevadosDeChillan 2026-11-29 00:50 TERRA noche MIR 0 hoy 1.791 nuevo 0 n 2 0 None
    NevadosDeChillan 2026-12-01 21:25 AQUA dia MIR 0 hoy 8.022 nuevo 0 n 1 0 None
    Lascar 2026-08-04 07:45 AQUA noche MIR 0 hoy 0.389 nuevo 0 n 1 0 None
PEOR >10 pts 9 Counter({('noche', 'AQUA'): 4, ('dia', 'AQUA'): 3, ('noche', 'TERRA'): 2})
    NevadosDeChillan 2026-10-17 20:50 AQUA dia MIR 11.94 hoy 14.053 nuevo 7.448 n 1 1 summit
    NevadosDeChillan 2026-11-08 21:40 AQUA dia MIR 23.97 hoy 28.908 nuevo 12.845 n 3 2 summit
    NevadosDeChillan 2026-11-09 00:55 TERRA noche MIR 6.37 hoy 6.249 nuevo 7.79 n 7 9 summit
    NevadosDeChillan 2026-12-03 21:05 AQUA dia MIR 24.45 hoy 30.14 nuevo 14.037 n 2 1 summit
    Lascar 2026-04-09 07:15 AQUA noche MIR 0.28 hoy 0.302 nuevo 0.567 n 1 2 summit
    Lascar 2026-04-20 01:30 TERRA noche MIR 1.36 hoy 1.355 nuevo 1.675 n 1 2 summit
    Lascar 2026-04-25 07:35 AQUA noche MIR 1.28 hoy 1.112 nuevo 0.964 n 1 1 summit
    Lascar 2026-05-29 07:55 AQUA noche MIR 0.24 hoy 0.263 nuevo 0.309 n 1 1 summit
    Lascar 2026-06-29 07:55 AQUA noche MIR 0.51 hoy 0.541 nuevo 0.658 n 1 1 summit
=== neg n=411 MIROVA>0: 0 | MIROVA=0: 411
publica hoy/nuevo en MIROVA=0: 13 12
PIERDE 0 
GANA 0 
ENCIENDE falsa 0 
APAGA falsa 1 Counter({('noche', 'TERRA'): 1})
    Llaima 2026-07-24 01:05 TERRA noche MIR 0 hoy 0.114 nuevo 0 n 1 0 None
PEOR >10 pts 0 
```
