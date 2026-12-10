# Cribado de pasadas VIIRS 375 de los 11 Tier A (ultimos 30 dias) candidatas a I4 saturado en la caja.
import json, sys, yaml, collections
sys.stdout.reconfigure(encoding="utf-8")
REPO = sys.argv[1]
vy = yaml.safe_load(open(f"{REPO}/volcanoes.yaml", encoding="utf-8"))
vols = vy["volcanoes"] if isinstance(vy, dict) and "volcanoes" in vy else vy
tierA = [v for v in vols if float(v.get("radius_km", 0)) == 25]
print("Tier A:", [v["name"] for v in tierA])
DESDE = "2026-11-10"
filas = []
for v in tierA:
    d = json.load(open(f"{REPO}/data/mirova_equivalent/{v['name']}.json", encoding="utf-8"))
    for r in d["records"]:
        if r.get("sensor") not in ("VIIRS_SNPP", "VIIRS_NOAA20", "VIIRS_NOAA21"):
            continue
        if str(r.get("datetime_utc")) < DESDE:
            continue
        dg = r.get("diag_codigo_mirova") or {}
        filas.append({"volcan": v["name"], "dt": r["datetime_utc"], "granule": r.get("granule"), "vrp": r.get("vrp_mw"),
                      "tmax": r.get("t_max_k"), "sat": dg.get("px_saturados_crater"), "via": r.get("via_codigo_mirova")})
print("records V375 Tier A desde", DESDE, ":", len(filas))
print("granulos unicos:", len({f["granule"] for f in filas}))
c = collections.Counter()
for f in filas:
    t = f["tmax"]
    c["sin_tmax" if t is None else (">=340" if t >= 340 else (">=330" if t >= 330 else (">=320" if t >= 320 else "<320")))] += 1
print(c)
cand = [f for f in filas if (f["tmax"] or 0) >= 330 or (f["sat"] or 0) > 0]
for f in sorted(cand, key=lambda x: x["dt"]):
    print(f)
json.dump(filas, open("D:/vrp-trabajo/temporales/s217/saturacion/records_v375_30d.json", "w"), indent=0)
