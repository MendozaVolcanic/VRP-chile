# Reemplazo de enero a agosto de 2026 en los 11 volcanes (S254), APLICADO el 2026-12-31 (commit d46ef2222, tag previo pre-s255-etapa2)

**Por qué.** Hasta el 31 de agosto lo publicado mide con el método anterior; desde septiembre, con las reglas de MIROVA.

**Qué hay.** `union/`: todo lo recalculado desde los recortes del run 52588700314 con `_s172_retro_s251`. `union_noche/`: sólo las pasadas
que ya están publicadas. Dos guiones para `.github/workflows/aplicar-reemplazo.yml`: `aplicar_etapa2.sh` (reemplaza y agrega el día) y
`aplicar_etapa2_noche.sh` (sólo reemplaza). `ensayo/`: comparación con MIROVA e inventario de alertas de cada variante, sobre origin/main.

**Resultado** (regla: `tasks/S251_PREREG_ETAPA2.md`, condición D; lectura completa en `experiments/_s254_etapa2/` de la rama `s254-etapa2`)

- Condiciones 2, 3, 4 y 5 se cumplen; la 1 también (0 pasadas sin par).
- De noche dan la cifra de MIROVA: Terra 41 de 41 (antes 6), Aqua 10 de 53 (antes 1), VIIRS 375 989 de 1.010 (antes 725), VIIRS 750 258 de
  260 (antes 166). De día, MODIS 0 de 5 y VIIRS 19 de 23.
- **Terra y Aqua no tienen ninguna alerta de MIROVA entre las pasadas no miradas antes:** para MODIS la prueba se apoya en pasadas ya usadas.
- Suomi NPP aparte, de noche y sin mirar: VIIRS 375 da 15 de 23 (antes 12). La corrección con la posición de NOAA quedó SIN DATO y no entra.
  Esa medición fue casi sólo de noche: no había posiciones de NOAA para las pasadas de día.
- Publicamos con MIROVA en 0, de noche: de 53 a 22 pasadas.
- Dejan de publicarse 77 alertas (una es alerta de MIROVA: Láscar 2026-04-23 08:00 Aqua, 0,19 MW). Aparecen 70 de noche y, con día, 43 más.
- Entre las 77 hay tres de 1,10 a 1,34 MW sin fila de MIROVA (Llaima 9-feb, Cordón Caulle 9 y 24-ene).
- El archivo más grande de un volcán pasa a 23 MB (noche) o 30 MB (con día).

De las 77, 41 no tienen fila de MIROVA: la explicación dice qué cambió, no por qué.

**Condiciones que se cumplieron antes de aplicar** (texto de cuando estaba pendiente)

1. El dueño elige la variante y aprueba las 77 pérdidas: `alertas_perdidas_propuestas.json` va sin `aprobado_por` ni `fecha`. Con el sí,
   se llenan y se agregan a `docs/alertas_perdidas_explicadas.json` en el mismo PR. Sin eso el flujo se detiene.
2. Los records dicen medidos en dos commits de la rama `s254-etapa2` (3452d1ac2 y b8a211516, iguales en `pipeline/`): etiquetarla antes de
   borrarla.
3. Tag defensivo antes, como pide el flujo.

**Vuelta atrás.** `aplicar_historia.py --restaurar-desde` con la serie del tag (con `--max-quitados` si se agregó el día). Probada en el ensayo:
en las dos variantes los 11 vuelven a los mismos records. No sirve `git revert`: borraría las noches nuevas.
