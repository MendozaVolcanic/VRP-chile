# Caminos de ruptura (escritos antes de abrir salida_foco_nuevo.txt, resultado.json ni avisos_todos.csv.gz)

Leído: PREREGISTRO.md, foco_nuevo.py, particion.py (Areas.asignar, es_nocturna, noche_de).

1. Bordes de ventana: [T0-30, T0+60] ambos incluidos = 91 noches; T0 es fecha UTC y la noche es UTC-12 h (desfase 0 a 1 día).
2. Noche UTC-12 h: pasadas 00-11:59 UTC pertenecen a la noche del día anterior. DESDE se compara como cadena con datetime_utc (la
   noche 2025-02-14 entra por pasadas del 02-15 madrugada).
3. Noche observada: cualquier record vía nocturno sin motivo_vacio. Si el pipeline escribe un record por cada pasada (también
   nubladas, sin alertas), toda noche con pasada sería "observada" y la exigencia N/2 no filtra nada (lectura).
4. Vecindad 3x3 de celdas: floor(x), floor(y) en km locales; base excluye d; persistencia cuenta noches donde cualquier vecina alerta.
5. Agrupación 8-conexa por noche d: dict por noche; 'disparo' = min.
6. Noches evaluables: d en [primera+N, ultima-(K-1)] con base observada*2 >= N. d mismo no necesita ser observada.
7. Placebo: ventanas de 91 noches cualquier inicio dentro de [min ev, max ev], sin solape con ventanas de TODOS los episodios y
   controles del volcán, con >=46 noches evaluables; p = frac con >= k avisos. Ventanas solapadas entre sí (autocorrelación, p no independiente).
8. C1: media <= 1,0 y max <= 3,0. C2: media*10 <= ref con ref = celda N30 M1 (con vecindad 3x3 y N/2, NO la de m0d cruda
   sin vecindad que dice el preregistro §5 "cuenta de m0d sin persistencia"): ref menor => C2 más difícil. Lectura.
9. C3: hits incluye AZAR; C4: >=2 CREIBLE. Recomendación: orden (veredicto, -creibles, M, N, celda antes que sector).
10. Sector: "resto" a 20+ km y "flanco" amplios: aviso no necesariamente del edificio (lectura). Sectores con pocas unidades: un
    sector que se calla N noches y vuelve es frecuente; un único sector 'crater' persistente nunca da aviso.
11. Los 11 volcanes: conf['volcanes'] debe ser los 11 Tier A.
12. Rate: len(avs)/(len(ev)/30,4375); promedio simple entre volcanes.
13. Episodios: control C1/C2 no entran en C3/C4 (correcto según §4).
