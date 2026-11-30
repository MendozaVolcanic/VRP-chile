# Plan S207: la ventana de búsqueda conserva lo recibido y el plazo no apaga el barrido (R7FS-101, R7VS-101, R7FS-102)

Origen: ronda 7 de la auditoría de Codex, frente S, verificada por Claude limpio
(`D:\codex-vrp\_salida\ronda7\fs_r7_verificacion\VEREDICTO.md`). Gravedad 2 los tres. Sin cambio científico: sólo qué
gránulos se buscan y qué se anota en la cobertura.

## Qué pasa en el mundo

NASA publica cada pasada dos veces: primero en NRT (LANCE, horas) y después como Standard, por partes, durante varios
días. Nuestra búsqueda pide a CMR, para varios días a la vez (la «ventana»), primero el Standard y después el NRT que
completa lo que el Standard aún no tiene. Desde #1157, cada consulta a CMR gasta de un plazo por volcán (dos bolsas de
600 s: hoy y ayer; días anteriores hasta LANCE_DIAS). Los días más viejos que LANCE_DIAS no tienen plazo.

## Defectos

1. R7FS-101: si falla la consulta NRT de la ventana (plazo agotado o 503), se pierde el Standard ya recibido.
2. R7VS-101: en el barrido de huecos (días 30 a 9) el plazo se agota con la consulta de la ventana, la ventana se apaga
   y los días 11 a 30 (sin plazo) se buscan uno por uno: 53 min contra 16 a 30 s por consulta.
3. R7FS-102: con CMR congelado y LANCE sin respuesta la búsqueda queda «ok» y la cobertura cierra el día como medido.

## Arreglo

1. `_buscar_ventana`: una consulta que falla suelta sólo los días pendientes. Días con Standard en la etapa NRT: guardan
   el Standard y quedan marcados «sin complemento». Días sin nada: `None` (van por día). Lo demás se conserva y sale en
   `_VentanaParcial`; `_desde_ventana` apaga la ventana para consultas nuevas (como antes) pero sirve lo ya resuelto.
2. Si la falla es `CMRSinPlazo`, la ventana sigue con los días sin plazo (su consulta termina en un día sin bolsa) y sólo
   los días con plazo van por día (donde la falta de plazo queda como falla y LANCE puede reponer lo NRT).
3. `_buscar_en_cmr`: un día servido por la ventana con marca «sin complemento» busca su complemento por día
   (`_complementar_por_dia`, extraído sin cambios del camino por día de S205); con el cortacircuito encendido, falla de
   cobertura y el Standard.
4. `_completar_con_lance`: `LanceNoResponde` cuando LANCE se consultó sin falla previa de CMR (congelado o incompleto)
   anota falla de cobertura.
5. Una ventana con días soltados por plazo o sin complemento no se guarda en la caché de disco (otro proceso la
   rehace con su propio plazo).

## Pruebas (primero, en rojo contra main)

`tests/test_ventana_plazo_r7fs_s207.py`: 4 en rojo contra main y 3 controles verdes. Mutaciones M1 a M5 atrapadas por
aserción, control C1 sin falla (`D:\vrp-trabajo\temporales\s207\r7fs\salida_mutaciones.txt`). Se ajusta
`tests/test_cmr_plazo_r6c105_s206.py::test_ventana_que_cruza_lance_dias_gasta_de_su_dia_mas_reciente`: su «ninguna
consulta de ventana sale a la red» pasa a «ninguna consulta que incluya un día con plazo», que es lo que protege.

## Límites que quedan

- Un error inesperado de LANCE (no `LanceNoResponde`) sigue sin falla de cobertura (`search_granules`, R-5 de S203).
- R7FS-102 caso (d) del verificador (sin disparo de LANCE) es el límite previo a S203.
