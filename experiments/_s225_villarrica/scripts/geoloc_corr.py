# -*- coding: utf-8 -*-
"""S225 Villarrica (sensibilidad, posterior al sello): copia de recortes NODD con la latitud y longitud llevadas a la
geolocalización de NASA restando el corrimiento mediano por satélite medido en la prueba de identidad (Chillán, 3
pasadas por satélite; identidad.json). Radiancias sin cambio. Uso: python -I geoloc_corr.py <identidad.json> <entrada> <salida>"""
import glob, json, os, sys
import numpy as np
idn = json.load(open(sys.argv[1], encoding="utf-8"))["pixel"]
corr = {}
for s in ("VJ1", "VJ2"):
    f = [r for r in idn if r["pasada"].startswith(s)]
    corr[s] = (float(np.median([r["corrimiento_este_km"] for r in f])), float(np.median([r["corrimiento_norte_km"] for r in f])))
print("corrimiento mediano NOAA menos NASA (este, norte) km:", corr)
os.makedirs(sys.argv[3], exist_ok=True)
for g in glob.glob(os.path.join(sys.argv[2], "*.npz")):
    z = dict(np.load(g))
    s = os.path.basename(g)[:3]
    lat0 = float(np.nanmean(z["lat"]))
    z["lat"] = (z["lat"] - corr[s][1] / 111.2).astype(np.float32)
    z["lon"] = (z["lon"] - corr[s][0] / (111.2 * np.cos(np.radians(lat0)))).astype(np.float32)
    z["geoloc_corr_km"] = np.array(corr[s])
    np.savez_compressed(os.path.join(sys.argv[3], os.path.basename(g)), **z)
print("listo", len(glob.glob(os.path.join(sys.argv[3], "*.npz"))))
