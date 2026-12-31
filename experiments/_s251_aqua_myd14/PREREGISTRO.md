# Aqua 2026 con la posición rápida reconstruida: regla de juicio

Escrita 2026-12-29T19:43:48Z, antes de bajar un MYD14. Todavía no existe ningún corrimiento de 2026 medido por este camino.

**Por qué.** MIROVA midió Aqua con la posición rápida de NASA. Para 2024 y principios de 2025 se recupera restando los focos de incendio
de INPE y los de FIRMS definitivos, y con ella sale la cifra de MIROVA en 100 de 108 alertas (28 con la definitiva, 0 perdidas). Para
2026 FIRMS aún no publica los definitivos: se usan los MYD14, con la misma cuenta (`scripts/posicion_aqua.py`).

**Qué se prueba.** Pasadas de Aqua del 1-sep al 27-dic-2026 en los 11 volcanes con recorte. Dos brazos con el mismo perfil y los mismos
recortes: D, posición definitiva; C, corregida. Pasada sin 3 focos que concuerden (dispersión de 15 m o menos): queda la definitiva en los
dos y se cuenta aparte. El módulo y sus constantes quedan como están en el PR; un cambio después de ver una cifra obliga a otra regla.

**Primero, la posición (sin mirar cifras).**
1. Verdad directa: en las pasadas del 21 al 27-dic con las dos versiones guardadas, diferencia de 3 m o menos en la trayectoria en 9 de cada 10.
2. Control: en las demás, contra el corrimiento medido con las miniaturas de MIROVA, mediana de la diferencia de 3 m o menos. Las miniaturas
   sólo controlan: no entran en ningún record.
Si falla 1, no se sigue. Si falla 2, se busca la causa antes de abrir las cifras.

**Después, la cifra.** «Da la cifra»: a 1 % o 0,01 MW de la tabla de MIROVA, a 2 minutos o menos. CUMPLE si, juntando noche y día:
1. gana 6 o más y al menos el triple de lo que pierde;
2. gana más que el control con el corrimiento de otra pasada del mismo turno;
3. entre las pasadas con MIROVA en 0, enciende a lo más 1 de noche y a lo más 1 de cada 200 en total;
4. no deja en 0 ninguna alerta de 1 MW o más que D ve.
Con menos de 6 cambios, SIN CASOS SUFICIENTES. Noche, día y «falso positivo» de MIROVA van por separado, pero no deciden.

**Caso avisado.** Nevados de Chillán, 3-nov 08:10: D da 0,637 MW y MIROVA 0. Las miniaturas dan 31 m hacia atrás y con eso se apaga.
Predicción: el corrimiento sale entre -27 y -36 m y la celda se apaga. Si no, la explicación por posición queda REFUTADA para ese caso.

**Lo que ya se vio.** Las cifras de 2026 corregidas con las miniaturas (de 27 a 64 de 69 alertas, ninguna quieta encendida). Es esperable que
esta prueba se parezca: confirma la fuente, no es una muestra nueva.

**Lista.** `granulos.txt`: por cada pasada con recorte y 3 focos de INPE o más, los dos gránulos de 5 minutos con más focos; primero los de
pasadas con calor en MIROVA. 458 archivos de unos 0,45 MB. De 86 pasadas con calor, 13 no tienen focos y quedan con la definitiva.
