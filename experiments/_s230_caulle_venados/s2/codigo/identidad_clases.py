# -*- coding: utf-8 -*-
"""S230: identidad de clases NHI. Aplica clases() de la sesión de series SWIR y NHI
(C:/vrp-trabajo/temporales/s230/swir_nhi/scripts/s03_nhi_series.py, copiada tal cual abajo) a las radiancias guardadas
en cada .npz y compara con la clase que guardó bajar_nhi.py. Uso: python -I identidad_clases.py <carpeta> [<carpeta>...]"""
import glob, os, sys
import numpy as np


def clases(b):
    eps = 1e-12
    swir = (b["b2200"] - b["b1600"]) / (b["b2200"] + b["b1600"] + eps)
    swnir = (b["b1600"] - b["b800"]) / (b["b1600"] + b["b800"] + eps)
    miss = (b["b2200"] - b["b800"]) / (b["b2200"] + b["b800"] + eps)
    alta = (swnir > 0) & (b["b800"] > 10) & (b["b2200"] > 2) & (b["b703"] < 70) & (miss > -0.3)
    media = (swir > 0) & ~alta & (b["b2200"] > 2) & (b["b703"] < 90) & (miss > -0.6)
    extrema = ~alta & ~media & (b["b1600"] >= 70) & (b["b703"] < 70)
    return media, alta, extrema


n = dif = pix = 0
for c in sys.argv[1:]:
    for f in sorted(glob.glob(os.path.join(c, "*.npz"))):
        d = np.load(f)
        b = {"b703": d["rad703"], "b800": d["rad800"], "b1600": d["rad1600"], "b2200": d["rad2200"]}
        with np.errstate(invalid="ignore"):
            me, al, ex = clases(b)
        k = np.zeros(d["clase"].shape, np.uint8)
        k[me] = 1; k[al] = 2; k[ex] = 3
        k[~d["valido"]] = 0
        n += 1
        dif += int((k != d["clase"]).sum())
        pix += int((k > 0).sum())
print(f"{n} escenas; píxeles NHI según la otra sesión {pix}; píxeles con clase distinta {dif}")
