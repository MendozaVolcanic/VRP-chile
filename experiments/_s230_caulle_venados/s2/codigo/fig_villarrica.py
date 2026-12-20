# -*- coding: utf-8 -*-
"""S230: control positivo del NHI. Los recortes de Villarrica (27 y 28-nov-2026, caja de ±2 km) con los píxeles NHI
pintados con los colores del mosaico de Cordón Caulle (fondo gris, media de B12, B11 y B8A estiradas; baja-media amarillo,
alta rojo, extrema magenta). Uso: python -I fig_villarrica.py <carpeta control_villarrica> <png>"""
import glob, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
COL = {1: (1.0, 1.0, 0.0), 2: (1.0, 0.27, 0.0), 3: (0.8, 0.0, 0.8)}
fs = sorted(glob.glob(os.path.join(sys.argv[1], "*.npz")))
fig, ax = plt.subplots(1, len(fs), figsize=(3.4 * len(fs), 3.8))
for A, f in zip(np.atleast_1d(ax), fs):
    d = np.load(f)
    rgb = []
    for b in ("rad2200", "rad1600", "rad800"):
        a = d[b]
        lo, hi = np.nanpercentile(a, [2, 98])
        rgb.append(np.clip((a - lo) / (hi - lo + 1e-9), 0, 1))
    g = np.nan_to_num(np.mean(rgb, axis=0))
    rgb = np.dstack([g, g, g])  # fondo gris: un píxel caliente en falso color ya se ve amarillo
    for k, c in COL.items():
        rgb[d["clase"] == k] = c
    ii, jj = np.nonzero(d["clase"] > 0)
    ci, cj = (int(ii.mean()), int(jj.mean())) if ii.size else (rgb.shape[0] // 2, rgb.shape[1] // 2)
    ci, cj = min(max(ci, 40), rgb.shape[0] - 40), min(max(cj, 40), rgb.shape[1] - 40)
    A.imshow(rgb[ci - 40:ci + 40, cj - 40:cj + 40], interpolation="nearest")
    A.set_title(f"{str(d['fecha_utc'])[:10]}: baja-media {int((d['clase'] == 1).sum())}, alta {int((d['clase'] == 2).sum())}, "
                f"extrema {int((d['clase'] == 3).sum())}\n(1,6 x 1,6 km centrados en los píxeles NHI)", fontsize=8)
    A.axis("off")
fig.suptitle("Control positivo: lago de lava de Villarrica, Sentinel-2 L1C, NHI con el mismo código", fontsize=9)
fig.tight_layout()
fig.savefig(sys.argv[2], dpi=120)
print("ok")
