# -*- coding: utf-8 -*-
"""Búsqueda ciega v2 (S221): altura media de cada celda de la grilla VIIRS 375 de la vía de un volcán, desde
Copernicus GLO-30 (bucket público de AWS, sin credencial). Mismo método que
D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/v2_dem.py (5 x 5 puntos cada 75 m por celda), con los
mosaicos calculados de la extensión de la grilla.
Uso: python -I dem2.py <Volcan>   -> dem_<Volcan>.npz (elev, lat, lon) y dem_<Volcan>_salida.txt
"""
import importlib.util, io, math, os, sys
import numpy as np
import rasterio
from rasterio.windows import from_bounds
from pyproj import Transformer

AQUI = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("mvc", "D:/vrp-trabajo/temporales/s220/senal_persistente/datos/mirova_v750_codigo.py")
mvc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mvc)
volcan = sys.argv[1]
sal = io.open(os.path.join(AQUI, f"dem_{volcan}_salida.txt"), "w", encoding="utf-8")
g = mvc.grilla_del_volcan(volcan, paso_m=375.0)
n, paso = g["n"], g["paso"]
inv = Transformer.from_crs(f"EPSG:{g['epsg']}", "EPSG:4326", always_xy=True)
sub = (np.arange(5) - 2) * 75.0
jj, ii = np.meshgrid(np.arange(n), np.arange(n))
xs = g["ul_x"] + paso * (jj + 0.5)
ys = g["ul_y"] - paso * (ii + 0.5)
lonc, latc = inv.transform(xs, ys)
dx, dy = np.meshgrid(sub, sub)
LON, LAT = inv.transform(xs[..., None, None] + dx, ys[..., None, None] - dy)
elev = np.full(LON.shape, np.nan)
URL = "https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif"
for lat_t in range(math.floor(LAT.min()), math.floor(LAT.max()) + 1):
    for lon_t in range(math.floor(LON.min()), math.floor(LON.max()) + 1):
        ns = ("S" if lat_t < 0 else "N") + f"{abs(lat_t):02d}"
        ew = ("W" if lon_t < 0 else "E") + f"{abs(lon_t):03d}"
        nombre = f"Copernicus_DSM_COG_10_{ns}_00_{ew}_00_DEM"
        sel = (LAT >= lat_t) & (LAT < lat_t + 1) & (LON >= lon_t) & (LON < lon_t + 1)
        if not sel.any():
            continue
        with rasterio.Env(GDAL_HTTP_NETRC="NO", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES"):
            with rasterio.open("/vsicurl/" + URL.format(n=nombre)) as ds:
                w = from_bounds(LON[sel].min() - 0.01, LAT[sel].min() - 0.01, LON[sel].max() + 0.01, LAT[sel].max() + 0.01, ds.transform)
                a = ds.read(1, window=w, boundless=True, fill_value=np.nan).astype(float)
                tr = ds.window_transform(w)
        c = np.floor((LON[sel] - tr.c) / tr.a).astype(int)
        r = np.floor((LAT[sel] - tr.f) / tr.e).astype(int)
        ok = (r >= 0) & (r < a.shape[0]) & (c >= 0) & (c < a.shape[1])
        v = np.full(r.shape, np.nan)
        v[ok] = a[r[ok], c[ok]]
        elev[sel] = v
        print(nombre, "ventana", a.shape, "puntos", int(sel.sum()), file=sal, flush=True)
celda = np.nanmean(elev, axis=(2, 3))
np.savez_compressed(os.path.join(AQUI, f"dem_{volcan}.npz"), elev=celda, lat=latc, lon=lonc)
print(volcan, "grilla", n, "x", n, "celdas con altura", int(np.isfinite(celda).sum()), "min", round(float(np.nanmin(celda))),
      "max", round(float(np.nanmax(celda))), "m", file=sal, flush=True)
