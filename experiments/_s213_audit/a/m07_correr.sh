#!/bin/bash
export MSYS_NO_PATHCONV=1
REPO="C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
T="D:/vrp-trabajo/temporales/s213-audit/a"
for vi in Isluga:5 Lascar:5 Lastarria:3 Tupungatito:7 PlanchonPeteroa:3 NevadosDeChillan:5 Copahue:4 Llaima:5 Villarrica:5 PuyehueCordonCaulle:20 Chaiten:5; do
  v=${vi%%:*}; k=${vi##*:}
  git -C "$REPO" show e956bd923:data/mirova_equivalent/$v.json > "$T/m07_v.json"
  git -C "$REPO" show e956bd923:data/mirova/$v.json > "$T/m07_m.json"
  node --max-old-space-size=4096 m07_publicadas.js D:/vrp-trabajo/temporales/s213-audit/main/frontend "$T/m07_v.json" "$T/m07_m.json" $v $k "2026-11-20"
done
