# Verificador: remuestrea cada recorte con las funciones de produccion y guarda b4, b5 y cenit por pasada (cache para mi recalculo).
import sys, glob, os, time, importlib.util
import numpy as np
from datetime import datetime, timedelta
volcan = sys.argv[1]; OUT = sys.argv[2]
spec = importlib.util.spec_from_file_location("mvc", "D:/vrp-trabajo/temporales/s220/senal_persistente/datos/mirova_v750_codigo.py")
mvc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mvc)
G = mvc.grilla_del_volcan(volcan, paso_m=375.0); n = G["n"]
fs = sorted(glob.glob(f"C:/Users/nmend/vrp-recortes/ciega_v2/{volcan}/*.npz"))
def noche(t): return (datetime.strptime(str(t)[:16], "%Y-%m-%dT%H:%M") - timedelta(hours=12)).date().isoformat()
sel = []
for f in fs:
    z = np.load(f); nch = noche(z["t"])
    if "2025-12-15" <= nch <= "2026-05-31": sel.append((f, str(z["t"]), str(z["plat"]), nch))
NP = len(sel); B4 = np.full((NP, n, n), np.nan, np.float32); B5 = B4.copy(); ZE = B4.copy()
t0 = time.time()
for j, (f, t, pl, nch) in enumerate(sel):
    z = np.load(f)
    L4, L5 = mvc.remuestrear_grilla(z["lat"], z["lon"], z["I04_rad"], z["I05_rad"], G)
    zen, _ = mvc.remuestrear_grilla(z["lat"], z["lon"], z["sensor_zenith"], z["sensor_zenith"], G)
    B4[j] = mvc.radiancia_a_temperatura(L4, mvc.LAMBDA_I4); B5[j] = mvc.radiancia_a_temperatura(L5, mvc.LAMBDA_I5); ZE[j] = zen
    if j % 50 == 0: print(volcan, j, NP, round(time.time() - t0), flush=True)
np.savez(os.path.join(OUT, f"cache_{volcan}.npz"), B4=B4, B5=B5, ZE=ZE, t=np.array([s[1] for s in sel]), plat=np.array([s[2] for s in sel]),
         noche=np.array([s[3] for s in sel]), archivos=np.array([os.path.basename(s[0]) for s in sel]))
print("FIN", volcan, NP, round(time.time() - t0), flush=True)
