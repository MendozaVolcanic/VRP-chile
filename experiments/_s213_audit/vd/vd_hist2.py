# -*- coding: utf-8 -*-
"""VD: historia completa de un record entre su primer commit y la base, por biseccion (log2 de commits en vez de todos).
Supone que si dos commits tienen la misma version, entre ellos no hubo A->B->A (se declara en la salida).
Uso: vd_hist2.py VOL "YYYY-MM-DD HH:MM" SENSOR_EXACTO [REF=e956bd923]"""
import sys, json, subprocess, functools
REPO = r"C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
vol, when, sens = sys.argv[1:4]
ref = sys.argv[4] if len(sys.argv) > 4 else "e956bd923"
path = f"data/mirova_equivalent/{vol}.json"
import datetime as _dt
since = (_dt.datetime.strptime(when, "%Y-%m-%d %H:%M") - _dt.timedelta(days=1)).strftime("%Y-%m-%d")
cs = [l.split() for l in subprocess.run(["git", "-C", REPO, "log", "--reverse", f"--since={since}", "--format=%h %cI", ref, "--", path],
      capture_output=True, text=True).stdout.split("\n") if l.strip()]
print(f"{vol} {when} {sens}: {len(cs)} commits desde {since} hasta {ref}")
@functools.lru_cache(None)
def ver(i):
    h = cs[i][0]
    raw = subprocess.run(["git", "-C", REPO, "show", f"{h}:{path}"], capture_output=True).stdout
    if when.encode() not in raw:
        return None
    for r in json.loads(raw.decode("utf-8"))["records"]:
        if r["datetime_utc"] == when and r["sensor"] == sens:
            pc = r.get("primary_cluster") or {}
            return (r.get("product_version"), r.get("vrp_mw"), pc.get("vrp_mw"), r.get("distance_class"), r.get("n_anomalous_pixels"),
                    r.get("final_hotspot_dist_km"), ((r.get("regimen") or {}).get("codigo_sha") or "")[:8], r.get("processed_utc"),
                    (r.get("diag_codigo_mirova") or {}).get("motivo_vacio"), json.dumps(r.get("standard_alternativo"), sort_keys=True) if r.get("standard_alternativo") else None)
    return None
cambios = []
def rec(lo, hi):
    if ver(lo) == ver(hi) or hi - lo <= 1:
        if hi - lo <= 1 and ver(lo) != ver(hi):
            cambios.append(hi)
        return
    m = (lo + hi) // 2
    rec(lo, m); rec(m, hi)
rec(0, len(cs) - 1)
for i in sorted(set([0] + cambios)):
    v = ver(i)
    print(f"  {cs[i][0]} {cs[i][1]} | " + ("(record ausente)" if v is None else f"pv={v[0]} vrp_mw={v[1]} cluster_vrp={v[2]} dc={v[3]} n_px={v[4]} dist={v[5]} sha={v[6]} proc={v[7]} motivo_vacio={v[8]} alt={v[9]}"))
print(f"  final ({cs[-1][0]} {cs[-1][1]}): " + str(ver(len(cs) - 1)))
