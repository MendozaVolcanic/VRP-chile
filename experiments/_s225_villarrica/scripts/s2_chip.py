# -*- coding: utf-8 -*-
"""S225 Villarrica: recorte de Sentinel-2 L2A (earth-search, COG público, sin token) de la escena del 2026-11-27 (la
misma pasada en que la capa SWIR del repo ve 6 píxeles calientes en L1C), bandas B12 (2,2 µm), B11 (1,6 µm) y B8A, en
un cuadrado de 13 x 13 km centrado en el foco, para el mapa de la lámina. Uso: python -I s2_chip.py <salida.npz>"""
import sys
import numpy as np, rasterio
from rasterio.windows import from_bounds
from pyproj import Transformer
BASE = "https://e84-earth-search-sentinel-data.s3.us-west-2.amazonaws.com/sentinel-2-c1-l2a/19/H/BS/2026/11/S2A_T19HBS_20261127T143936_L2A/"
C = (-39.42020, -71.93970)
tr = Transformer.from_crs("EPSG:4326", "EPSG:32719", always_xy=True)
x, y = tr.transform(C[1], C[0])
S = 6500
out = {}
for b in ("B12", "B11", "B8A"):
    with rasterio.open(BASE + b + ".tif") as r:
        w = from_bounds(x - S, y - S, x + S, y + S, r.transform)
        out[b] = r.read(1, window=w).astype(np.float32)
        out[b + "_transform"] = np.array(r.window_transform(w))[:6]
        out["crs"] = str(r.crs)
out["centro_utm"] = np.array([x, y])
np.savez_compressed(sys.argv[1], **out)
print({k: v.shape for k, v in out.items() if hasattr(v, "shape")})
