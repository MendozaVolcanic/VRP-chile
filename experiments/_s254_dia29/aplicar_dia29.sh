#!/usr/bin/env bash
# S254: rehace el 29-dic-2026 de los 11 volcanes con las reglas de MIROVA (perfil _s172_retro_s251).
# POR QUÉ: ese día quedó entre el reemplazo de septiembre a diciembre (hasta el 28) y las reglas nuevas del vivo, con pasadas medidas
# de dos formas. Aqua entra con la versión rápida, que es la que MIROVA publica (rescatada antes de que NASA la borre).
# Dos commits de código con el mismo pipeline: 9be5c6ce2 (reproceso) y 0cd2515d7 (medición de las rápidas).
# Lo corre .github/workflows/aplicar-reemplazo.yml. VUELTA ATRÁS: aplicar_historia.py --restaurar-desde con la serie del tag previo.
set -euo pipefail
AQUI=experiments/_s254_dia29
python experiments/_s249_historia/aplicar_historia.py --perfil _s172_retro_s251 --union "$AQUI/union" \
  --desde 2026-12-29 --hasta 2026-12-29 --codigo-sha 9be5c6ce2dbbf7c5982370511638233ec6250604,0cd2515d7db57faa401cd297041f833a2bc9c8f7 --max-sin-par 0 --max-agregados 0 \
  --informe "$AQUI/aplicado/informe.json" --aplicar
