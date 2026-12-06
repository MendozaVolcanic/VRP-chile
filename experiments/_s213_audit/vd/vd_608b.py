# -*- coding: utf-8 -*-
"""VD 608 (segunda mirada): la Distancia_km de la tabla de MIROVA contra tres definiciones nuestras, para NdC MODIS (lab pos con distancia de
la tabla): (a) distancia del pixel alertado MAS LEJANO desde el centro de MIROVA, (b) la del MAS CERCANO, (c) final_hotspot desde el centro.
P1: si MIROVA midiera el pico, (c) daria ~0 y (a) quedaria lejos; el resultado distingue las tres. Control: Lascar MODIS con la misma cuenta.
P2: n impreso; si anomaly_pixels estuviera vacio n seria 0.
Denominador: pasadas pos MODIS con distancia de tabla y pixeles guardados, 2026-03-01..2026-12-05 (e956bd923)."""
import json, csv, math, statistics as st, yaml, collections
BASE = r"D:/vrp-trabajo/temporales/s213-audit/vd/base"
REC = r"C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile/experiments/_s213_audit/vd/salidas/vd02_records_largo.csv"
vols = {x["name"]: x for x in yaml.safe_load(open(f"{BASE}/volcanoes.yaml", encoding="utf-8"))["volcanoes"]}
def hav(a, b, c, e):
    p = math.radians; x = math.sin(p(c - a) / 2) ** 2 + math.cos(p(a)) * math.cos(p(c)) * math.sin(p(e - b) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(x))
for vol in ("NevadosDeChillan", "Lascar"):
    mc = (vols[vol]["mirova_center_lat"], vols[vol]["mirova_center_lon"])
    ref = {}
    for r in csv.DictReader(open(REC, encoding="utf-8")):
        if r["vol"] == vol and r["b"] == "MODIS" and r["lab"] == "pos" and r["dist_ref_tabla"]:
            ref[(r["dt"], r["sensor"])] = float(r["dist_ref_tabla"])
    d = json.load(open(f"{BASE}/data/mirova_equivalent/{vol}.json", encoding="utf-8"))
    filas = []
    for r in d["records"]:
        k = (r["datetime_utc"], r["sensor"])
        if k not in ref: continue
        ds = [hav(mc[0], mc[1], p["lat"], p["lon"]) for p in (r.get("anomaly_pixels") or []) if p.get("lat") is not None]
        if ds and r.get("final_hotspot_lat") is not None:
            filas.append((ref[k], max(ds), min(ds), hav(mc[0], mc[1], r["final_hotspot_lat"], r["final_hotspot_lon"]), len(ds)))
    print(f"{vol} MODIS (n={len(filas)}, centro MIROVA {mc}):")
    print(f"  mediana(mas lejano - tabla) = {st.median([f[1]-f[0] for f in filas]):+.2f} km | mediana(mas cercano - tabla) = {st.median([f[2]-f[0] for f in filas]):+.2f} | mediana(final_hotspot - tabla) = {st.median([f[3]-f[0] for f in filas]):+.2f} | mediana n px = {st.median([f[4] for f in filas])}")
    print(f"  |mas lejano - tabla| <= 1 km: {sum(1 for f in filas if abs(f[1]-f[0])<=1)}/{len(filas)}; |final_hotspot - tabla| <= 1 km: {sum(1 for f in filas if abs(f[3]-f[0])<=1)}/{len(filas)}")
    print("  valores de la tabla:", dict(collections.Counter(f[0] for f in filas).most_common(8)))
