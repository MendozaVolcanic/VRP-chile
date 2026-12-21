# -*- coding: utf-8 -*-
"""Altura del terreno (SRTM 90 m, OpenTopoData, servicio público sin clave) en los 8 píxeles publicados y en una
grilla de 15 km alrededor, para ver si el parche cae sobre la cumbre más alta del entorno."""
import sys, io, json, urllib.request, time
import numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PIX = [(-33.35981, -69.76685), (-33.36652, -69.77497), (-33.36657, -69.76691), (-33.36662, -69.75885),
       (-33.36667, -69.75078), (-33.37334, -69.76697), (-33.37339, -69.7589), (-33.37344, -69.75084)]
VENT = (-33.389044, -69.826374)
def alt(pts):
    q = "|".join("%.5f,%.5f" % p for p in pts)
    with urllib.request.urlopen("https://api.opentopodata.org/v1/srtm90m?locations=" + q, timeout=60) as r:
        return [x["elevation"] for x in json.load(r)["results"]]
e_pix = alt(PIX + [VENT]); time.sleep(1.2)
print("altura de los 8 píxeles publicados (m):", e_pix[:8], "| cráter Tupungatito (vent del yaml):", e_pix[8])
lats = np.linspace(-33.50, -33.23, 10); lons = np.linspace(-69.93, -69.60, 10)
g = [(a, b) for a in lats for b in lons]
E = []
for i in range(0, len(g), 100):
    E += alt(g[i:i + 100]); time.sleep(1.2)
E = np.array(E, float)
k = int(np.nanargmax(E))
print("grilla 10 x 10 de 30 x 30 km: máximo %.0f m en %.3f, %.3f | mediana %.0f m | percentil 90 %.0f m" % (
    E[k], g[k][0], g[k][1], np.nanmedian(E), np.nanpercentile(E, 90)))
print("fracción de la grilla más alta que el píxel publicado más bajo (%.0f m): %.2f" % (min(e_pix[:8]), np.mean(E > min(e_pix[:8]))))
