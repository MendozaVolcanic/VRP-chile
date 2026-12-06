# -*- coding: utf-8 -*-
"""VD 606: borde de granule. Busca pasadas nuestras PUBLICADAS (pub=1) sin fila de MIROVA a +-120 s (lab sin_info o sin_geometria... se
toman todas las pub=1 que no tienen pareo) y que tengan una fila de MIROVA RUTINA (0 MW, CONS) del mismo volcan y bucket entre 121 y 900 s.
P1: control = pasadas sin vecino alguno se cuentan aparte; si el pareo estuviera muerto todo caeria en 'sin vecino'.
Uso: vd_606.py RECORDS_CSV [max_s]"""
import sys, csv, collections
from datetime import datetime
rc = sys.argv[1]; mx = int(sys.argv[2]) if len(sys.argv) > 2 else 900
rr = rc.replace(".csv", "_refmirova.csv")
rows = list(csv.DictReader(open(rc, encoding="utf-8"))); ref = list(csv.DictReader(open(rr, encoding="utf-8")))
idx = collections.defaultdict(list)
for f in ref:
    idx[(f["vol"], f["bucket"])].append((datetime.strptime(f["fecha_utc"][:19], "%Y-%m-%d %H:%M:%S"), f))
res = collections.Counter(); casos = []
for r in rows:
    if r["pub"] != "1":
        continue
    t = datetime.strptime(r["dt"], "%Y-%m-%d %H:%M")
    todas = idx[(r["vol"], r["b"])]
    pareo = [f for tt, f in todas if abs((tt - t).total_seconds()) <= 120]
    if pareo:
        res["con_pareo"] += 1; continue
    vec = [(round((tt - t).total_seconds()), f) for tt, f in todas if 120 < abs((tt - t).total_seconds()) <= mx]
    if not vec:
        res["sin_pareo_sin_vecino_%ds" % mx] += 1; continue
    res["sin_pareo_con_vecino"] += 1
    casos.append((r, vec))
print(f"{rc}: pasadas publicadas {sum(1 for r in rows if r['pub']=='1')}:", dict(res))
for r, vec in sorted(casos, key=lambda c: c[0]["dt"]):
    print(f'{r["dt"]} {r["vol"]:18s} {r["sensor"]:17s} pub={r["disp"]:>7s} MW dc={r["dc"]:6s} | vecinos MIROVA: ' + "; ".join(f'{d:+d}s {f["tipo"]} {f["vrp_mw"]}MW {f["source"]}' for d, f in vec))
