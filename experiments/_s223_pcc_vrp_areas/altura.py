# -*- coding: utf-8 -*-
"""S223: altura de cada área contra su anillo de fondo (mismas exclusiones geométricas que medir.py, sin la de 3 MAD)
y la de los controles, con el DEM de la grilla de 375 m de S220 (D:/vrp-trabajo/temporales/s220/senal_persistente/
sopas_viirs/dem_grilla375.npz). POR QUÉ: de noche el aire y el suelo se enfrían con la altura (unos 6,5 K por km en
la atmósfera libre); un área más baja que su anillo sale más tibia sin calor propio, y una más alta, más fría.
Uso: python -I altura.py <carpeta_salida>"""
import io, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
OUT = sys.argv[1]
d = np.load("D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/dem_grilla375.npz")
E, LA, LO = d["elev"].astype(float), d["lat"], d["lon"]
polis = C.poligonos_agua(os.path.join(OUT, "insumos", "PuyehueCordonCaulle.geojson"))
agua = C.en_agua(polis, LA, LO)
excl = agua.copy()
for _, la, lo, r in C.CALOR:
    excl |= C.dist(LA, LO, la, lo) < r + C.MARGEN_FONDO_KM
res = {}
for k, nom, la, lo, R in C.AREAS:
    dd = C.dist(LA, LO, la, lo)
    a = np.nanmean(E[dd <= R]); an = np.nanmedian(E[(dd >= R + 0.75) & (dd <= R + 3) & ~excl & np.isfinite(E)])
    dif = []
    for cla, clo in C.controles(polis, R):
        dc = C.dist(LA, LO, cla, clo)
        dif.append(np.nanmean(E[dc <= R]) - np.nanmedian(E[(dc >= R + 0.75) & (dc <= R + 3) & ~excl & np.isfinite(E)]))
    res[k] = {"elev_area_m": float(a), "elev_anillo_m": float(an), "dif_m": float(a - an),
              "dif_controles_m_p05_p50_p95": [float(x) for x in np.nanpercentile(dif, [5, 50, 95])]}
    print(f"{nom}: área {a:.0f} m, anillo {an:.0f} m, diferencia {a - an:+.0f} m "
          f"(controles P5/P50/P95 {np.nanpercentile(dif, 5):+.0f}/{np.nanpercentile(dif, 50):+.0f}/{np.nanpercentile(dif, 95):+.0f} m)")
json.dump(res, open(os.path.join(OUT, "altura.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
