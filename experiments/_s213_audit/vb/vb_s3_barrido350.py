# vb_s3_barrido350.py (verificador B, S213). Desglosa las 350 diurnas MODIS cuyo first_processed_utc es 2026-11-30 y
# cuyo datetime esta en 31oct-21nov: min/max datetime, por volcan, por satelite, y alertas. Control: las mismas medidas para
# las diurnas con first_processed 2026-11-22..24 (NRT hacia atras) como placebo de "ruta documentada".
import json, sys, glob, os, collections
base = sys.argv[1]
grp = collections.defaultdict(list)
for f in sorted(glob.glob(os.path.join(base, "data", "mirova_equivalent", "*.json"))):
    d = json.load(open(f, encoding="utf-8")); v = d["volcano"]
    for r in d["records"]:
        s = r.get("sensor", "")
        if not s.upper().startswith("MODIS"): continue
        sz = r.get("solar_zenith_deg")
        if sz is None or sz >= 90: continue
        dt = r["datetime_utc"]; fp = (r.get("first_processed_utc") or r.get("processed_utc") or "")[:10]
        if not ("2026-10-31" <= dt[:10] <= "2026-11-21"): continue
        grp["barrido_1130" if fp == "2026-11-30" else ("nrt_1122_24" if fp in ("2026-11-22","2026-11-23","2026-11-24") else "otro:"+fp)].append((v, s, dt, r.get("vrp_mw") or 0))
for k, L in grp.items():
    dts = [x[2] for x in L]
    print(k, "n", len(L), "min", min(dts), "max", max(dts), "vrp>0", sum(1 for x in L if x[3] > 0))
    print("  por volcan", dict(collections.Counter(x[0] for x in L)))
    print("  por sensor", dict(collections.Counter(x[1] for x in L)))
