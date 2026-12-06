#!/bin/bash
# Viejo: c8357fdc3 (2026-11-29 10:31 UTC, ultimo commit del JSON antes del 29-nov 12:00); nuevo: base e956bd923.
# Ventana: pasadas del 2026-11-22 al 2026-11-29 06:00 UTC (ya publicadas en el viejo).
export MSYS_NO_PATHCONV=1
REPO="C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
T="D:/vrp-trabajo/temporales/s213-audit/a"
F=D:/vrp-trabajo/temporales/s213-audit/main/frontend
for vi in Isluga:5 Lascar:5 Lastarria:3 Tupungatito:7 PlanchonPeteroa:3 NevadosDeChillan:5 Copahue:4 Llaima:5 Villarrica:5 PuyehueCordonCaulle:20 Chaiten:5; do
  v=${vi%%:*}; k=${vi##*:}
  git -C "$REPO" show c8357fdc3:data/mirova_equivalent/$v.json > "$T/m08_a.json"
  git -C "$REPO" show e956bd923:data/mirova_equivalent/$v.json > "$T/m08_b.json"
  node --max-old-space-size=4096 m08_standard_da_vuelta.js $F "$T/m08_a.json" "$T/m08_b.json" $v $k "2026-11-22" "2026-11-29 06:00"
done
echo CONTROL_POSITIVO_identidad
node --max-old-space-size=4096 m08_standard_da_vuelta.js $F "$T/m08_b.json" "$T/m08_b.json" Chaiten 5 "2026-11-22" "2026-11-29 06:00"
