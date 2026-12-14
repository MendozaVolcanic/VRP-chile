# -*- coding: utf-8 -*-
"""S225 Villarrica (análisis posterior al sello, declarado): las alertas VIIRS375 de MIROVA (> 0,05 MW) de cada noche
con su Distancia_km, separando las del cráter (<= 5 km, inner_radius_km del KML de MIROVA) de las lejanas, y la suma
del círculo de 0,41 km del laboratorio esas noches. Uso: python -I mirova_distancia.py <registro.csv> <analisis.json>"""
import csv, json, sys, io
from datetime import datetime, timedelta
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
A = json.load(open(sys.argv[2], encoding="utf-8"))
o = A["lecturas"]["vrp_mw"]; piso = o["piso_p95"]; lab = {s["noche"]: s["area"] for s in o["serie"]}
oc = A["lecturas"]["vrp_corr_max1_mw"]; pc = oc["piso_p95"]; labc = {s["noche"]: s["area"] for s in oc["serie"]}
por = {}
for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")):
    if r["Volcan"] != "Villarrica" or r["Sensor"] != "VIIRS375":
        continue
    t = r["Fecha_Satelite_UTC"]
    if not 0 <= int(t[11:13]) <= 11:
        continue
    n = (datetime.strptime(t[:16], "%Y-%m-%d %H:%M") - timedelta(hours=12)).date().isoformat()
    if not "2026-09-14" <= n <= "2026-12-13" or float(r["VRP_MW"] or 0) <= 0.05:
        continue
    por.setdefault(n, []).append((t[:16], float(r["VRP_MW"]), float(r["Distancia_km"] or "nan")))
cr = lej = 0
sob = {"cráter": [0, 0], "lejos": [0, 0]}
for n in sorted(por):
    c = any(d <= 5 for _, _, d in por[n])
    k = "cráter" if c else "lejos"
    sob[k][0] += lab[n] is not None and lab[n] > piso
    sob[k][1] += labc[n] is not None and labc[n] > pc
    cr += c; lej += not c
    print(n, k, por[n], f"lab suma {lab[n]:.3f} ({'sobre' if lab[n] > piso else 'bajo'} {piso:.3f}); "
          f"píxel más caliente 2a medida {labc[n]:.3f} ({'sobre' if labc[n] > pc else 'bajo'} {pc:.3f})")
print(f"noches con alerta MIROVA en el cráter (<= 5 km): {cr}; sólo lejanas: {lej}")
print(f"laboratorio sobre el piso (suma, medida total / píxel más caliente, segunda medida): {sob}")
