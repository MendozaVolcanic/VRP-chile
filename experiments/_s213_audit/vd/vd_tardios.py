# -*- coding: utf-8 -*-
"""VD seguimiento: records de la base cuya primera aparicion (first_processed_utc) llego >48 h despues de la pasada, por sensor, dia/noche
y fecha de primera aparicion. P1: control = los records normales (<=48 h) suman el resto; denominador = records del 2026-11-01 al 2026-12-05
de los 11 volcanes en e956bd923."""
import sys, json, datetime as dt, collections
from pathlib import Path
BASE = Path(r"D:/vrp-trabajo/temporales/s213-audit/vd/base")
sys.path.insert(0, str(BASE)); sys.path.insert(0, str(BASE / "scripts"))
import banco_paridad as bp
from auto_audit_weekly import _solar_elevation
coords = bp._coords_por_volcan()
c = collections.Counter(); fp_dia = collections.Counter(); tot = 0
for v in bp.VOLS:
    d = json.load(open(BASE / "data/mirova_equivalent" / f"{v}.json", encoding="utf-8"))
    for r in d["records"]:
        if not ("2026-11-01" <= r["datetime_utc"][:10] <= "2026-12-05"): continue
        fp = r.get("first_processed_utc")
        if not fp: c["sin_first_processed"] += 1; continue
        t = dt.datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M"); f = dt.datetime.strptime(fp, "%Y-%m-%dT%H:%M:%SZ")
        tot += 1
        h = (f - t).total_seconds() / 3600
        el = _solar_elevation(*coords[v], t.replace(tzinfo=dt.timezone.utc))
        k = (bp.bucket(r["sensor"]), "dia" if el > 0 else "noche", ">48h" if h > 48 else "<=48h")
        c[k] += 1
        if h > 48: fp_dia[fp[:10]] += 1
print("records con first_processed_utc:", tot)
for k, n in sorted(c.items(), key=str): print(" ", k, n)
print("primera aparicion de los tardios por dia:", sorted(fp_dia.items()))
