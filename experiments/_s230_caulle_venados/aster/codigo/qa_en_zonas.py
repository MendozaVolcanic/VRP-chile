# -*- coding: utf-8 -*-
"""S231, tras el hallazgo H3 del verificador del PR #1391: ¿la QA distinta de 0 esconde píxeles calientes dentro de las
cinco zonas? Por escena y zona: píxeles del disco con QA distinta de 0 y relleno no 2000, y su temperatura menos la
mediana del anillo (QA 0). Uso: python -I qa_en_zonas.py <crudo_pcc> <carpeta comun.py> <insumos PCC>"""
import glob, os, sys
import numpy as np
import rasterio
from pyproj import Transformer
CR, COMUN, INS = sys.argv[1:4]
sys.path.insert(0, COMUN); import comun as C  # noqa: E402
tot = 0
for f in sorted(glob.glob(os.path.join(CR, "*_SKT.tif"))):
    r = rasterio.open(f); a = r.read(1).astype(float); q = rasterio.open(f.replace("_SKT.tif", "_SKT_QA_DataPlane.tif")).read(1)
    t = r.transform; cols, rows = np.meshgrid(np.arange(a.shape[1]) + .5, np.arange(a.shape[0]) + .5)
    lon, lat = Transformer.from_crs(r.crs.to_string(), "EPSG:4326", always_xy=True).transform(t.c + cols * t.a + rows * t.b, t.f + cols * t.d + rows * t.e)
    esc = os.path.basename(f)
    for k, nom, la, lo, R in C.AREAS:
        dd = C.dist(lat, lon, la, lo)
        an = (dd >= R + C.ANILLO_INT_KM) & (dd <= R + C.ANILLO_EXT_KM) & (q == 0) & (a > 2000)
        m = (dd <= R) & (q != 0) & (a > 2000)
        if m.any() and an.any():
            tot += int(m.sum())
            dT = a[m] / 10 - np.median(a[an]) / 10
            print(f"{esc[14:18]}-{esc[10:12]}-{esc[12:14]} {k:9s}: {int(m.sum())} píxeles con QA {sorted(set(q[m].tolist()))}, "
                  f"T - anillo de {dT.min():+.1f} a {dT.max():+.1f} K")
print("total píxeles con QA distinta de 0 (y no relleno) dentro de las zonas:", tot)
