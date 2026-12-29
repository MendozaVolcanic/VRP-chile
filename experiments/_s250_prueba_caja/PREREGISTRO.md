# La caja sensible de 14 x 14 de VIIRS 375, en alertas del borde. Preregistro, S250, 2026-12-29

Escrito antes de bajar un gránulo. No cambia producción. Rama de prueba, no se mergea.

**Por qué.** La prueba de S249 (run 52431964326, ya leída) dejó esta regla SIN DATO: de 1.129 alertas nocturnas sólo 2 distinguían entre las dos cajas, las dos a favor de la nueva, y pedía 6. No falló: casi ninguna alerta toca el borde.
Es la misma regla, sin mover un número, en pasadas elegidas para que sí lo toquen.

**La regla.** Zona sensible de 14 x 14 celdas centrada en (X0, Y0), filas y columnas 60 a 73 (`_s249_prueba_v375/reglas.py`, `CAJA_NUEVA`). Hoy: 13 x 13 en el cráter. En los ocho volcanes con la caja al centro. Las otras dos reglas de S249 puestas.

**Cohorte** (`objetivos.json`, semilla 2502). Archivo público de MIROVA (OSF v2.5), NOAA-20 de noche, 2022 a 2025, alertas de menos de 1 MW cuya celda más lejana está a la distancia de las celdas en que las dos cajas difieren (dato de MIROVA, ninguna cifra nuestra), sin las de S249:
120 de Láscar, 110 de Peteroa, 60 de Lastarria, 50 de Copahue y todas las de Isluga, Villarrica y Llaima. Son 386.

**Acierta:** el mismo número de celdas que MIROVA y la misma radiancia caliente a 0,2 %. Gana y pierde: cambia el acierto.

**Previo.** 95 % bajado y «hoy» igual a producción (0,002 MW) en 99 % de una de cada diez.

**Decisión, la de S249.** CUMPLE si p < 0,05 en la prueba de signos, sin Chillán gana al menos lo que pierde y no se pierde ninguna de 1 MW o más. SIN DATO si gana más pierde suma menos de 6. NO CUMPLE en otro caso.
Las noches quietas ya se midieron en S249: 0 encendidas nuevas de 585 (cota 0,51 %). Si CUMPLE aquí, vale para 2026 y para la historia desde 2022.

**Informa.** Copahue con la caja de 7 km contra la de 14 x 14, y cada volcán por separado.

**Límite.** Son alertas elegidas por su distancia: la proporción de aciertos no vale para el total.
