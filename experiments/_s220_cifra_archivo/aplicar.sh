#!/usr/bin/env bash
# Paso 2 del reproceso S220, para aplicar-reemplazo.yml (determinista sobre el origin/main del momento).
set -euo pipefail
python experiments/_s220_cifra_archivo/aplicar_valor_archivo.py
