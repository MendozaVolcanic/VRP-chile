# Reemplazo de septiembre a diciembre de 2026 en los 11 volcanes (S252)

**Por qué.** Desde el 28 de diciembre la serie mide con más reglas de MIROVA. Lo anterior quedó con el método viejo, y el escalón del gráfico no es del volcán.

**Qué hay.** `union/`: lo recalculado con `_s172_retro_s251` (código 4071bf93c), 119 días por volcán. `aplicar_etapa1.sh`: lo que corre `.github/workflows/aplicar-reemplazo.yml`. `ensayo/`: la comparación con MIROVA y el inventario de alertas, sobre main en e6bbcf599.

**Resultado del ensayo** (regla: `experiments/_s249_historia/REGLA_ETAPA1.md`)

- Dan la cifra de MIROVA 1.134 de 1.158 alertas de VIIRS y Terra; antes, 632. En Aqua, 37 de 78; antes, 6.
- Publicamos con MIROVA en 0: 11 pasadas; antes, 42.
- **La condición 4 no se cumple por un caso:** Nevados de Chillán 2026-11-03 08:10 Aqua, 0,637 MW con MIROVA en 0. Se explica por unos 31 metros de diferencia entre la posición rápida y la definitiva; esa explicación no pasó por un verificador.
- Dejan de publicarse 43 alertas, explicadas una por una en `docs/alertas_perdidas_explicadas.json`, y aparecen 43.
- 15 pasadas sin par se conservan: dos diurnas de Aqua en 0 MW que NASA no tiene en versión definitiva, vistas desde varios volcanes.
- Las pruebas del repositorio que leen esta serie se corrieron con ella ya reemplazada; una reconocía las pasadas de día por el perfil y se corrigió (`tests/test_aplicar_pcc_crater_s184.py`).
- 37 pasadas MODIS no vieron el cráter entero; ninguna borra una alerta.

**Vuelta atrás.** `aplicar_historia.py --restaurar-desde` con la serie del tag previo. En el ensayo repone los 11 archivos idénticos. No sirve `git revert`: borraría las noches nuevas.
