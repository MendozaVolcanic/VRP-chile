#!/usr/bin/env bash
# S252: reemplaza septiembre a diciembre de 2026 (1-sep a 28-dic) de los 11 volcanes con lo recalculado con las reglas de MIROVA,
# incluido el recorte al cuadro en MODIS y VIIRS 375 (perfil _s172_retro_s251, código 4071bf93c).
# POR QUÉ: la serie quedó con dos formas de medir, y el escalón que se ve en el gráfico a fines de diciembre no es del volcán.
# Lo corre .github/workflows/aplicar-reemplazo.yml en cada intento sobre origin/main fresco: es determinista y todo o nada.
# Tope de 15 sin par: son dos pasadas diurnas de Aqua (2026-12-11 21:10 y 2026-12-20 21:55 UTC, 0 MW) sin versión definitiva en NASA,
# vistas desde varios volcanes; se conservan como estaban.
# VUELTA ATRÁS: aplicar_historia.py --restaurar-desde con una copia de la serie en el tag previo. No sirve git revert: borraría las noches nuevas.
set -euo pipefail
AQUI=experiments/_s252_etapa1
python experiments/_s249_historia/aplicar_historia.py --perfil _s172_retro_s251 --union "$AQUI/union" \
  --desde 2026-09-01 --hasta 2026-12-28 --codigo-sha 4071bf93cf3ca35bd935f781b624e9fd11f48510 --max-sin-par 15 --max-agregados 0 \
  --informe "$AQUI/aplicado/informe.json" --aplicar
