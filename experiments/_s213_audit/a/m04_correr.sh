#!/bin/bash
# Corre m04 sobre los 11 JSON de data/mirova_equivalent en e956bd923, uno a la vez.
export MSYS_NO_PATHCONV=1
REPO="C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
TMP="D:/vrp-trabajo/temporales/s213-audit/a/m04_v.json"
for vi in Isluga:5 Lascar:5 Lastarria:3 Tupungatito:7 PlanchonPeteroa:3 NevadosDeChillan:5 Copahue:4 Llaima:5 Villarrica:5 PuyehueCordonCaulle:20 Chaiten:5; do
  v=${vi%%:*}; k=${vi##*:}
  git -C "$REPO" show e956bd923:data/mirova_equivalent/$v.json > "$TMP"
  node --max-old-space-size=4096 m04_tres_copias.js D:/vrp-trabajo/temporales/s213-audit/main/frontend "$TMP" $v $k
done
