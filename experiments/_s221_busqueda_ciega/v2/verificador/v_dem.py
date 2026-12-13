# Verificador: comprueba la altura DEM de ~14 celdas leyendo el bloque de 30 m entero de cada celda (promedio de todos los pixeles) desde Copernicus GLO-30 en AWS.
import sys, math, numpy as np, rasterio, importlib.util
from rasterio.windows import from_bounds
from pyproj import Transformer
volcan = sys.argv[1]; AQ = "D:/vrp-trabajo/temporales/s221/busqueda_ciega_v2"
spec = importlib.util.spec_from_file_location("mvc", "D:/vrp-trabajo/temporales/s220/senal_persistente/datos/mirova_v750_codigo.py")
mvc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mvc)
G = mvc.grilla_del_volcan(volcan, paso_m=375.0); n = G["n"]
D = np.load(f"{AQ}/dem_{volcan}.npz"); E = D["elev"]
inv = Transformer.from_crs(f"EPSG:{G['epsg']}", "EPSG:4326", always_xy=True)
rng = np.random.default_rng(7); cells = [(int(a), int(b)) for a, b in rng.integers(2, n - 2, size=(12, 2))]
cells += [mvc.celda_de(G, G["centro_lat"], G["centro_lon"])]
cells += [mvc.celda_de(G, -25.1548, -68.5215)] if volcan == "Lastarria" else [mvc.celda_de(G, -37.8205, -71.0977)]
res = []
for (i, j) in cells:
    x0 = G["ul_x"] + 375 * j; y1 = G["ul_y"] - 375 * i
    lo0, la0 = inv.transform(x0, y1 - 375); lo1, la1 = inv.transform(x0 + 375, y1)
    lat_t, lon_t = math.floor((la0 + la1) / 2), math.floor((lo0 + lo1) / 2)
    nombre = f"Copernicus_DSM_COG_10_{'S' if lat_t < 0 else 'N'}{abs(lat_t):02d}_00_{'W' if lon_t < 0 else 'E'}{abs(lon_t):03d}_00_DEM"
    with rasterio.Env(GDAL_HTTP_NETRC="NO", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES"):
        with rasterio.open("/vsicurl/" + f"https://copernicus-dem-30m.s3.amazonaws.com/{nombre}/{nombre}.tif") as ds:
            w = from_bounds(min(lo0, lo1), min(la0, la1), max(lo0, lo1), max(la0, la1), ds.transform)
            a = ds.read(1, window=w, boundless=True, fill_value=np.nan).astype(float)
    res.append((i, j, float(np.nanmean(a)), float(E[i, j]), a.size))
    print(f"celda ({i},{j}): bloque completo {np.nanmean(a):8.1f} m ({a.size} px) | DEM del autor {E[i, j]:8.1f} m | dif {E[i, j] - np.nanmean(a):+6.1f}", flush=True)
d = np.array([r[3] - r[2] for r in res]); print("dif |max|", np.abs(d).max(), "media", d.mean())
