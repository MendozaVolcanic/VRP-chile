#!/bin/bash
# Ventana: 30 dias antes de la base (desde 2026-11-06), el periodo por defecto del tablero.
export MSYS_NO_PATHCONV=1
REPO="C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"; T="D:/vrp-trabajo/temporales/s213-audit/a"
for vi in Isluga:5 Lascar:5 Lastarria:3 Tupungatito:7 PlanchonPeteroa:3 NevadosDeChillan:5 Copahue:4 Llaima:5 Villarrica:5 PuyehueCordonCaulle:20 Chaiten:5; do
  v=${vi%%:*}; k=${vi##*:}
  git -C "$REPO" show e956bd923:data/mirova_equivalent/$v.json > "$T/m09.json"
  node --max-old-space-size=4096 m09_csv_vs_publicado.js D:/vrp-trabajo/temporales/s213-audit/main/frontend "$T/m09.json" $v $k "2026-11-06"
done
