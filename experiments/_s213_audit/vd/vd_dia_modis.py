# -*- coding: utf-8 -*-
"""VD 605 (nuevo): recall de protegidas (>=1 MW MIROVA) por sensor y por dia/noche (elevacion solar de la pasada > 0 = dia).
P1: el control es que la tabla por (sensor, dia/noche) suma exactamente las protegidas totales de vd_protegidas.py.
Denominador: protegidas con record nuestro. Ventana: la de la entrada."""
import sys, csv, collections
from datetime import datetime, timezone
from pathlib import Path
BASE = Path(r"D:/vrp-trabajo/temporales/s213-audit/vd/base")
sys.path.insert(0, str(BASE)); sys.path.insert(0, str(BASE / "scripts"))
import banco_paridad as bp
from auto_audit_weekly import _solar_elevation
rc = sys.argv[1]; rr = rc.replace(".csv", "_refmirova.csv")
coords = bp._coords_por_volcan()
rows = list(csv.DictReader(open(rc, encoding="utf-8"))); ref = list(csv.DictReader(open(rr, encoding="utf-8")))
idx = collections.defaultdict(list)
for f in ref:
    idx[(f["vol"], f["bucket"])].append((datetime.strptime(f["fecha_utc"][:19], "%Y-%m-%d %H:%M:%S"), f))
tab = collections.defaultdict(lambda: [0, 0])
casos = []
for r in rows:
    if r["lab"] != "pos":
        continue
    t = datetime.strptime(r["dt"], "%Y-%m-%d %H:%M")
    fs = [f for (tt, f) in idx[(r["vol"], r["b"])] if abs((tt - t).total_seconds()) <= 120 and f["tipo"].startswith("ALERTA")]
    mx = max([float(f["vrp_mw"]) for f in fs if f["vrp_mw"] not in ("", "None")] + [0])
    if mx < 1.0:
        continue
    lat, lon = coords[r["vol"]]
    el = _solar_elevation(lat, lon, t.replace(tzinfo=timezone.utc))
    k = (r["b"], "dia" if el > 0 else "noche")
    tab[k][1] += 1; tab[k][0] += int(r["pub"] == "1")
    if r["pub"] == "0":
        casos.append((r["dt"], r["vol"], r["sensor"], round(el, 1), mx, r["dc"]))
print(f"{rc}: protegidas por (sensor, dia/noche): publicadas/total")
for k, v in sorted(tab.items()):
    print(f"  {k[0]:9s} {k[1]:5s} {v[0]}/{v[1]} = {v[0]/v[1]:.3f}")
print("total", sum(v[1] for v in tab.values()))
print("no publicadas con elevacion solar:")
for c in sorted(casos): print("  ", c)
