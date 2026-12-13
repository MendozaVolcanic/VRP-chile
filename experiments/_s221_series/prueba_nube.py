# Prueba de instrumento (A110/A116): ¿la nubosidad ERA5 (Open-Meteo, models=era5) en el cráter separa pasadas con y sin
# calor? Uso (desde la raíz del repo): python experiments/_s221_series/prueba_nube.py Volcan lat lon
# Corrida S221 sobre los JSON de origin/main 1f4202549 (salida en prueba_nube_salida.txt). Baja su propio ERA5 a
# D:/vrp-trabajo/temporales/s221/areas/era5/ (no es el caché de series.py).
import json, sys, os, datetime as dt, collections, importlib.util, urllib.request
V, la, lo = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[2]
os.makedirs("D:/vrp-trabajo/temporales/s221/areas/era5", exist_ok=True)
os.chdir("D:/vrp-trabajo/temporales/s221/areas/era5")
spec=importlib.util.spec_from_file_location("P", RAIZ / "experiments" / "_s194_areas" / "particion.py"); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
f=f"{V}.json"
if not os.path.exists(f):
    u=f"https://archive-api.open-meteo.com/v1/archive?latitude={la}&longitude={lo}&start_date=2025-02-14&end_date=2026-12-11&hourly=cloud_cover&models=era5&timezone=GMT"
    open(f,"wb").write(urllib.request.urlopen(u, timeout=120).read())
e=json.load(open(f)); h=dict(zip(e["hourly"]["time"], e["hourly"]["cloud_cover"]))
d=json.load(open(RAIZ / "data" / "mirova_equivalent" / f"{V}.json",encoding="utf-8"))
b=collections.defaultdict(lambda:[0,0])
for r in d["records"]:
    if r.get("via_codigo_mirova") is not True or not P.es_nocturna(r) or P.familia_de(r["sensor"])!="VIIRS375": continue
    if (r.get("diag_codigo_mirova") or {}).get("motivo_vacio"): continue
    t=dt.datetime.strptime(r["datetime_utc"][:16],"%Y-%m-%d %H:%M"); t=(t+dt.timedelta(minutes=30)).replace(minute=0)
    cc=h.get(t.strftime("%Y-%m-%dT%H:00"))
    if cc is None: continue
    k=min(int(cc)//20,4); b[k][0]+=1; b[k][1]+= bool(r.get("n_anomalous_pixels"))
print(V, "celda ERA5", e["latitude"], e["longitude"])
for k in sorted(b): print(f"  nubosidad {k*20}-{k*20+20}%: pasadas VIIRS375 {b[k][0]}, con calor {b[k][1]} ({100*b[k][1]/b[k][0]:.0f} %)")
