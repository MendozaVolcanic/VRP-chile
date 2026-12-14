# -*- coding: utf-8 -*-
"""S223 SAA: distribución temporal de las aisladas de lugar único (U, 90 % destellos en el crudo de la ventana) por mes,
como tasa por 1000 pasadas nocturnas V375 de la vía en los 43 volcanes, y de los destellos del censo por hora UTC.
Uso: python -I c14_tiempo.py <carpeta ruido_saa>"""
import collections, json, os, sys
B = sys.argv[1]
sys.path.insert(0, os.path.join(B, "scripts"))
import c1_candidatas as C  # noqa: E402
cl = json.load(open(os.path.join(B, "clases.json"), encoding="utf-8"))
u = collections.Counter(a["t"][:7] for a in cl if not a["recurrente"])
p = collections.Counter()
for vol, (g, R) in C.cargar().items():
    for r in R:
        if r.get("sensor") in C.V375 and C.noche(r):
            p[r["datetime_utc"][:7]] += 1
print("mes      pasadas  U   tasa_por_1000")
for m in sorted(p):
    print(f"{m}  {p[m]:6d} {u[m]:4d} {1000 * u[m] / p[m]:6.1f}")
X = json.load(open(os.path.join(B, "censo_clasificado.json"), encoding="utf-8"))
h = collections.Counter(x["id"].split("_")[3][11:13] for x in X if x["destello"])
print("destellos del censo por hora UTC:", sorted(h.items()))
