# -*- coding: utf-8 -*-
"""Frente D, S213. Nevados de Chillan MODIS: ¿la diferencia de radio con MIROVA (mediana 1,73 km, d09) viene de usar el
centroide del cumulo (final_hotspot) en vez del pixel pico (hotspot_*)? Mismo origen (centro de MIROVA). Base e956bd923.
P1: si pico y centroide coincidieran siempre, las dos columnas serian iguales y la prueba no discrimina: se informa.
Control: VIIRS 375 de Nevados de Chillan, mismo calculo."""
import csv, json, math, statistics, sys
from pathlib import Path
MAIN = Path(r"D:\vrp-trabajo\temporales\s213-audit\main"); HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(MAIN)); sys.path.insert(0, str(MAIN/"scripts"))
import banco_paridad as bp
mc = bp.centros_mirova()["NevadosDeChillan"]
d = json.load(open(r"D:\vrp-trabajo\temporales\s213-audit\d\base\data\mirova_equivalent\NevadosDeChillan.json", encoding="utf-8"))
idx = {(r["sensor"], r["datetime_utc"]): r for r in d["records"]}
recs = [r for r in csv.DictReader(open(HERE/"d01_salida/records_2026-11-06_2026-12-05.csv", encoding="utf-8"))
        if r["vol"] == "NevadosDeChillan" and r["lab"] == "pos" and r["pub"] == "1" and r["dist_ref_tabla"]]
for b in ("MODIS", "VIIRS375"):
    ec, ep, dists = [], [], []
    for r in recs:
        if r["b"] != b: continue
        x = idx[(r["sensor"], r["dt"])]
        dp = bp._hav_km(x["hotspot_lat"], x["hotspot_lon"], *mc)
        ec.append(abs(float(r["d_mc"]) - float(r["dist_ref_tabla"]))); ep.append(abs(dp - float(r["dist_ref_tabla"])))
        dists.append(float(r["dist_ref_tabla"]))
    print(b, "n", len(ec), "mediana |centroide-MIROVA|", round(statistics.median(ec), 2), "| mediana |pico-MIROVA|",
          round(statistics.median(ep), 2), "| valores de Distancia_km de MIROVA:", sorted(set(dists)))
