#!/usr/bin/env bash
# S254: reemplaza enero a agosto de 2026 de los 11 volcanes con lo recalculado con las reglas de MIROVA (perfil _s172_retro_s251).
# Reemplaza las pasadas publicadas (de noche) y AGREGA las de día, que hoy no se publican en esos meses.
# POR QUÉ: la serie mide con el método anterior hasta el 31 de agosto, y el escalón que se ve en el gráfico no es del volcán.
# Lo corre .github/workflows/aplicar-reemplazo.yml en cada intento sobre origin/main fresco: es determinista y todo o nada.
# VUELTA ATRÁS: aplicar_historia.py --restaurar-desde con una copia de la serie en el tag previo (--max-quitados 27662).
set -euo pipefail
AQUI=experiments/_s254_etapa2_reemplazo
python experiments/_s249_historia/aplicar_historia.py --perfil _s172_retro_s251 --union "$AQUI/union" \
  --desde 2026-01-01 --hasta 2026-08-31 --codigo-sha 3452d1ac2ac7d9cdbdac9f415fc93badbe74b4ab,b8a211516e02e1097220b8c610d6e4c39d4f577d \
  --max-sin-par 0 --max-agregados 27662 --sin-rapidas \
  --informe "$AQUI/aplicado/informe_dia_y_noche.json" --aplicar
