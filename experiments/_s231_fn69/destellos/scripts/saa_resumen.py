# -*- coding: utf-8 -*-
"""Resume saa_crudo.json con la regla conservadora de S223 sin r (dT4 >= 15, dT4min > 0, dT5 < 1) y la amplia (dT4 >= 5)."""
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
X = json.load(open(sys.argv[1], encoding='utf-8'))
n = {"conservadora_sin_r": 0, "amplia_solo": 0, "no": 0}
print("| Pasada | Lejano (km) | VRP cúmulo (MW) | dT4 | dT4min | dT5 | Cráter dT4 / dT5 | Cenit | Lectura |")
print("|---|---|---|---|---|---|---|---|---|")
for x in X:
    l, c = x["lejano"], x["crater"]
    if l["dT4"] >= 15 and l["dT4min"] > 0 and l["dT5"] is not None and l["dT5"] < 1:
        lec = "destello (conservadora de S223 sin el M13)"; n["conservadora_sin_r"] += 1
    elif l["dT4"] >= 5 and l["dT4min"] > 0 and l["dT5"] is not None and l["dT5"] < 1:
        lec = "firma de destello bajo 15 K (regla amplia)"; n["amplia_solo"] += 1
    else:
        lec = "sin firma de destello en I4"; n["no"] += 1
    print("| %s | %.1f | %.2f | %.1f | %.1f | %.2f | %.1f / %.1f | %.0f | %s |" % (
        x["id"].replace("_", " "), x["dist_lejano_km"], x["vrp_cumulo"], l["dT4"], l["dT4min"], l["dT5"], c["dT4"], c["dT5"], x["cenit"], lec))
print()
print("conteo:", n, "| nulo: puntos al azar con dT4 >= 15:", sum(x["nulo_dT4_ge15"] for x in X), "de", sum(x["nulo_n"] for x in X))
print("control (píxel del cráter, calor que MIROVA también alertó): dT5 >= 1 en", sum(1 for x in X if x["crater"]["dT5"] >= 1), "de", len(X))
