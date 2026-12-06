# -*- coding: utf-8 -*-
"""VD: historia git (NRT -> Standard) de un record. Uso: vd_hist.py VOLCAN "YYYY-MM-DD HH:MM" [SENSOR_EXACTO] [REF=e956bd923]
Para cada commit (de mas viejo a mas nuevo) que toco data/mirova_equivalent/<VOL>.json en [fecha-1 dia, fecha+6 dias],
lee el record con ese datetime_utc/sensor y lista las versiones DISTINTAS (product_version, vrp, cluster, sha, processed_utc).
P1: si el record existiera y cambiara, aparecen >=2 versiones; el control es un record NRT->Standard conocido.
P2: si el instrumento no leyera git, 'commits' seria 0 y se imprime.
"""
import sys, json, subprocess, datetime as dt
REPO = r"C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
vol, when, sens = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "")
ref = sys.argv[4] if len(sys.argv) > 4 else "e956bd923"
d0 = dt.datetime.strptime(when, "%Y-%m-%d %H:%M")
since = (d0 - dt.timedelta(days=0)).strftime("%Y-%m-%d"); until = (d0 + dt.timedelta(days=int(sys.argv[5]) if len(sys.argv) > 5 else 5)).strftime("%Y-%m-%d")
path = f"data/mirova_equivalent/{vol}.json"
out = subprocess.run(["git", "-C", REPO, "log", f"--since={since}", f"--until={until}", "--format=%h %cI", ref, "--", path],
                     capture_output=True, text=True, check=True).stdout.split("\n")
commits = [l.split() for l in out if l.strip()][::-1]
print(f"{vol} {when} {sens}: commits que tocan el archivo en [{since},{until}]: {len(commits)} (ref {ref})")
vistas = []
for h, t in commits:
    raw = subprocess.run(["git", "-C", REPO, "show", f"{h}:{path}"], capture_output=True, check=True).stdout
    if when.encode() not in raw:
        continue
    d = json.loads(raw.decode("utf-8"))
    for r in d["records"]:
        if r["datetime_utc"] == when and (r.get("sensor", "") == sens if sens else True):
            pc = r.get("primary_cluster") or {}
            ver = (r.get("product_version"), r.get("vrp_mw"), pc.get("vrp_mw"), r.get("distance_class"),
                   (r.get("regimen") or {}).get("codigo_sha", "")[:8], r.get("processed_utc"), r.get("granule"),
                   r.get("n_anomalous_pixels"), r.get("final_hotspot_dist_km"), r.get("t_max_k"))
            if not vistas or vistas[-1] != ver:
                vistas.append(ver)
                print(f"  {h} {t} | sensor {r['sensor']} | product_version={ver[0]} vrp_mw={ver[1]} cluster_vrp={ver[2]} dc={ver[3]} sha={ver[4]} proc={ver[5]} granule={ver[6]} n_px={ver[7]} dist={ver[8]} tmax={ver[9]}")
if not vistas:
    print("  (el record no aparece en ningun commit del rango)")
