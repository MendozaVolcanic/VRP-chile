# -*- coding: utf-8 -*-
"""S231: mapas de temperatura ASTER nocturna (AST_08, 90 m) alrededor de cada zona, en escala de diferencia contra la
mediana de su anillo (la misma de medir_aster.py), para las escenas utilizables por las cinco zonas. Círculo = zona.
Uso: python -I fig_aster.py <crudo_pcc> <carpeta comun.py> <decision_aster.json> <png>"""
import glob, json, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
CR, COMUN, DEC, PNG = sys.argv[1:5]
sys.path.insert(0, COMUN); import comun as C  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from medir_aster import leer  # noqa: E402 (mismo lector y misma geolocalización con la afín completa)
d = json.load(open(DEC, encoding="utf-8"))
zon = [a for a in C.AREAS]
ok = sorted(set.intersection(*[{x["escena"] for x in d["tabla"][a[0]] if x["util"]} for a in zon]))
fig, ax = plt.subplots(len(ok), len(zon), figsize=(2.6 * len(zon), 2.5 * len(ok)), squeeze=False)
for i, esc in enumerate(ok):
    T, bueno, lat, lon = leer(os.path.join(CR, esc + "_SKT.tif"))
    for j, (k, nom, la, lo, R) in enumerate(zon):
        dd = C.dist(lat, lon, la, lo)
        an = (dd >= R + C.ANILLO_INT_KM) & (dd <= R + C.ANILLO_EXT_KM) & bueno
        dT = T - np.nanmedian(T[an])
        w = dd <= R + 1.0
        ii, jj = np.nonzero(w)
        sub = np.where(w, dT, np.nan)[ii.min():ii.max() + 1, jj.min():jj.max() + 1]
        A = ax[i][j]
        im = A.imshow(sub, cmap="RdBu_r", vmin=-10, vmax=10, interpolation="nearest")
        dsub = dd[ii.min():ii.max() + 1, jj.min():jj.max() + 1]
        A.contour(dsub, levels=[R], colors="k", linewidths=0.8)
        x = [r for r in d["tabla"][k] if r["escena"] == esc][0]
        A.set_title(f"{nom[:16]} {esc[14:18]}-{esc[10:12]}-{esc[12:14]}\nΔT máx {x['dT_max']:+.1f} K (P95 ctrl {x['dT_max_ctrl_p95']:+.1f})", fontsize=7)
        A.axis("off")
fig.colorbar(im, ax=ax, shrink=0.4, label="T - mediana del anillo (K)")
fig.suptitle("ASTER AST_08 nocturno (90 m): temperatura de superficie respecto del anillo de cada zona. Laboratorio.", fontsize=9)
fig.savefig(PNG, dpi=90)
print(len(ok), "escenas")
