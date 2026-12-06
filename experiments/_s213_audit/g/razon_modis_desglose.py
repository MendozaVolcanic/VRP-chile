"""Desglose de la razón MODIS nuestra / MIROVA (CONS, VRP > 0, pareo 120 s) por satélite, por volcán y por día/noche,
para ver si el +3,5 % de razon_vrp_contra_mirova.py es un factor constante (aparece en todos) o de un subconjunto.
Uso: python razon_modis_desglose.py <repo> <commit> <csv>"""
import bisect, csv, io, json, subprocess, sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
repo, commit, csvp = sys.argv[1:4]
MAIN = Path("D:/vrp-trabajo/temporales/s213-audit/main"); sys.path.insert(0, str(MAIN)); sys.path.insert(0, str(MAIN/"scripts"))
from pipeline.mirova_csv_loader import normalize_sensor, normalize_volcano_name
from clase_mirova import VENTANA_S
git=lambda *a: subprocess.run(["git","-C",repo,*a],capture_output=True,check=True).stdout
t=lambda s:(datetime.strptime(s[:19],"%Y-%m-%d %H:%M:%S") if len(s)>=19 else datetime.strptime(s[:16],"%Y-%m-%d %H:%M"))
ref=[]
for r in csv.DictReader(open(csvp,encoding="utf-8")):
    try: v=float(r["VRP_MW"])
    except: continue
    vol=normalize_volcano_name(r["Volcan"])
    if v>0 and vol and normalize_sensor(r["Sensor"])=="MODIS": ref.append((vol,t(r["Fecha_Satelite_UTC"]),v))
nu=defaultdict(list)
for vol in sorted({x[0] for x in ref}):
    for r in json.loads(git("show",f"{commit}:data/mirova_equivalent/{vol}.json"))["records"]:
        if r.get("via_codigo_mirova") is True and str(r.get("sensor","")).startswith("MODIS"):
            pc=r.get("primary_cluster") or {}; d=r.get("diag_codigo_mirova") or {}
            nu[vol].append((t(r["datetime_utc"]),pc.get("vrp_mw") or 0,r["sensor"],d.get("dayflag"),r.get("n_anomalous_pixels") or 0))
for k in nu: nu[k].sort()
g=defaultdict(list)
for vol,tt,v in ref:
    L=nu.get(vol,[]); i=bisect.bisect_left(L,(tt-timedelta(seconds=VENTANA_S),))
    c=[x for x in L[i:i+4] if abs((x[0]-tt).total_seconds())<=VENTANA_S]
    if not c: continue
    x=min(c,key=lambda y:abs((y[0]-tt).total_seconds()))
    if x[1]<=0: continue
    rz=x[1]/v
    for clave in ("todos",x[2],f"dayflag_{x[3]}",vol,"npix1" if x[4]==1 else "npix>1"): g[clave].append(rz)
for k,v in sorted(g.items(),key=lambda kv:-len(kv[1])):
    a=np.array(v); print(f"{k:28s} n={a.size:4d} mediana={np.median(a):.3f} q1={np.percentile(a,25):.3f} q3={np.percentile(a,75):.3f} media_log={np.exp(np.mean(np.log(a))):.3f}")
