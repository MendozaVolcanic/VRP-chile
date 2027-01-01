#!/usr/bin/env bash
# S255 (D43): vuelve a medir Cordón Caulle en VIIRS 375, del 1-ene al 29-dic-2026, con el borde norte de la caja sensible en 8375 m.
# POR QUÉ: con el borde en 8750 entraba una fila de más y el 2026-11-29 04:36 salía 0,891 MW; MIROVA da 0,78 y ahora sale 0,775.
# Lo corre .github/workflows/aplicar-reemplazo.yml en cada intento sobre origin/main fresco: es determinista y todo o nada.
# Tope de 3 sin par: tres diurnas de Aqua en 0 MW que ya estaban con el método anterior y siguen como estaban.
# VUELTA ATRÁS: aplicar_historia.py --volcanes PuyehueCordonCaulle --restaurar-desde con la serie del tag previo.
set -euo pipefail
AQUI=experiments/_s255_caulle_reemplazo
python experiments/_s249_historia/aplicar_historia.py --union "$AQUI/union" \
  --perfil _s172_retro_s251 --volcanes PuyehueCordonCaulle --desde 2026-01-01 --hasta 2026-12-29 --codigo-sha 653f53f978f2868d666339ec24765e7734f072cd --reglas-retiradas v375_caja_2500m_r-4000_-250_5000_8750 --max-sin-par 3 --max-agregados 0 --sin-rapidas \
  --informe "$AQUI/aplicado/informe.json" --aplicar
