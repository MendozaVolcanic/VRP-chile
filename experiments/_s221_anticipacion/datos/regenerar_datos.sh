#!/usr/bin/env bash
# Regenera datos/ (copias de origin/main que leyó la corrida sellada; 180 MB, fuera de git). Uso, desde la raíz del repo:
#   bash experiments/_s221_anticipacion/datos/regenerar_datos.sh
# El laboratorio (brazo p250 del primer intento, 2026-02-15 a 2026-11-26) no está en git: se rehace con
# experiments/_s196_lab_piso/unir_lab_p250.py desde las tandas t1 a t12 (ver RESULTADO_CALIBRAR_S203.md).
set -euo pipefail
export MSYS_NO_PATHCONV=1
C=$(cat experiments/_s221_anticipacion/datos/COMMIT_ORIGIN_MAIN.txt)
D=experiments/_s221_anticipacion/datos
git show "$C:volcanoes.yaml" > "$D/volcanoes.yaml"
git show "$C:pipeline/mirova_v750_codigo.py" > "$D/mirova_v750_codigo.py"
for v in Chaiten Copahue Isluga Lascar Lastarria Llaima NevadosDeChillan PlanchonPeteroa PuyehueCordonCaulle Tupungatito Villarrica; do
  for d in mirova mirova_equivalent guardia_k_viirs guardia_k_modis; do
    mkdir -p "$D/$d"; git show "$C:data/$d/$v.json" > "$D/$d/$v.json"
  done
done
echo "datos regenerados desde $C"
