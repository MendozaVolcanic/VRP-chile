#!/usr/bin/env bash
# S222: reemplaza la serie VIIRS 750 de Copahue con el reproceso de la caja circulo (PR #1327).
# Determinista: lo corre .github/workflows/aplicar-reemplazo.yml en cada intento sobre origin/main fresco.
# Toca solo data/mirova_equivalent/Copahue.json; el informe va junto al script.
# Tope de sin par 0: una pasada nocturna sin par es una descarga fallida del reproceso; si aparece, no se escribe nada.
set -euo pipefail
python experiments/_s222_copahue_circulo_aplicar/aplicar_copahue_v750.py \
  --max-sin-par "${MAX_SIN_PAR:-0}" --informe experiments/_s222_copahue_circulo_aplicar/aplicado/informe.json --aplicar
