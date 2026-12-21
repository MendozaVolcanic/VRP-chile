# -*- coding: utf-8 -*-
"""S231, laboratorio: Los Venados y las otras zonas de Cordón Caulle en la temperatura cinética nocturna de ASTER (AST_08
v004, 90 m), contra discos de control del mismo radio en la misma escena. Reglas en PREREGISTRO_ASTER.md.

POR QUÉ ASTER: el píxel de 90 m tiene unas 17 veces menos área que el de VIIRS 375 (0,0081 contra 0,14 km²); un campo
geotermal de unos cientos de metros llena varios píxeles en vez de diluirse en uno. POR QUÉ de noche: sin sol, la
diferencia de temperatura de superficie la ponen el calor interno, la inercia térmica y el relieve, no la insolación.
Datos: SKT en uint16; factor 0,1 K (no lo dice el manual consultado: se infiere del rango, 2720 a 3063 = 272 a 306 K,
el único factor decimal con temperaturas posibles); 2000 = relleno fuera de la franja, que la QA marca con 144. Píxel
bueno = QA 0 (48, 176 y 192 aparecen en pocos píxeles más fríos, probablemente nube o dudosos; se excluyen).
Geometría: la de S223 (`comun.py`: áreas, calor conocido, agua, anillo 0,75 a 3,0 km del borde, controles de malla de
1 km a 12 km o menos de Las Sopas). Villarrica: disco de 0,3 km en el cráter, controles propios (ver PREREGISTRO).
Uso: python -I medir_aster.py <carpeta crudo_pcc> <carpeta crudo_villarrica> <carpeta comun.py> <insumos PCC> <agua Villarrica> <salida>
"""
import csv, glob, io, json, math, os, sys
import numpy as np
import rasterio
from pyproj import Transformer
from scipy import ndimage
if __name__ == "__main__":
    CRUDO_PCC, CRUDO_V, COMUN, INS, AGUA_V, OUT = sys.argv[1:7]
    sys.path.insert(0, COMUN)   # importado desde otro guion, éste pone comun.py en sys.path antes
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
    os.makedirs(OUT, exist_ok=True)
import comun as C  # noqa: E402
FACTOR = 0.1
VILLA = ("villarrica", "Villarrica, lago de lava", -39.4205, -71.9393, 0.3)


def leer(f):
    with rasterio.open(f) as r:
        a = r.read(1).astype(float)
        t, crs = r.transform, r.crs.to_string()
    q = rasterio.open(f.replace("_SKT.tif", "_SKT_QA_DataPlane.tif")).read(1)
    cols, rows = np.meshgrid(np.arange(a.shape[1]) + 0.5, np.arange(a.shape[0]) + 0.5)
    # POR QUÉ la afín completa: el AST_08 v004 viene en la geometría de la órbita, girado respecto del norte de la UTM
    # (términos b y d de 13 a 20 m por píxel); sin ellos el disco se corre hasta 14 km (lo atrapó el control positivo).
    x, y = t.c + cols * t.a + rows * t.b, t.f + cols * t.d + rows * t.e
    lon, lat = Transformer.from_crs(crs, "EPSG:4326", always_xy=True).transform(x, y)
    T = a * FACTOR
    bueno = (q == 0) & (a > 2000)
    T[~bueno] = np.nan
    return T, bueno, lat, lon


def medir(T, bueno, lat, lon, excl, la, lo, R):
    d = C.dist(lat, lon, la, lo)
    disco = d <= R
    anillo = (d >= R + C.ANILLO_INT_KM) & (d <= R + C.ANILLO_EXT_KM) & ~excl
    nd, na = int(disco.sum()), int(anillo.sum())
    if nd == 0 or na == 0:
        return None
    fd, fa = float(bueno[disco].mean()), float(bueno[anillo].mean())
    if fd < 0.9 or fa < 0.9:
        return {"util": False, "frac_bueno_disco": fd, "frac_bueno_anillo": fa}
    fondo = float(np.nanmedian(T[anillo & bueno]))
    td = T[disco & bueno]
    return {"util": True, "dT_medio": float(np.nanmean(td) - fondo), "dT_max": float(np.nanmax(td) - fondo),
            "fondo_K": fondo, "n_disco": nd, "frac_bueno_disco": fd, "frac_bueno_anillo": fa}


def controles_villarrica(polis):
    out, kx = [], 111.2 * math.cos(math.radians(VILLA[2]))
    for dx in np.arange(-8, 8.01, 1.0):
        for dy in np.arange(-8, 8.01, 1.0):
            if math.hypot(dx, dy) > 8 or math.hypot(dx, dy) - VILLA[4] - VILLA[4] < 1.5:
                continue
            la, lo = VILLA[2] + dy / 111.2, VILLA[3] + dx / kx
            s = np.arange(-VILLA[4], VILLA[4] + 1e-9, 0.1)
            sx, sy = np.meshgrid(s, s)
            k = np.hypot(sx, sy) <= VILLA[4]
            if C.en_agua(polis, la + sy[k] / 111.2, lo + sx[k] / kx).any():
                continue
            out.append((round(la, 5), round(lo, 5)))
    return out


def main():
    filas = []
    polis = C.poligonos_agua(os.path.join(INS, "PuyehueCordonCaulle.geojson"))
    ctrl = {a[0]: C.controles(polis, a[4]) for a in C.AREAS}
    print("controles por radio:", {k: len(v) for k, v in ctrl.items()}, flush=True)
    for f in sorted(glob.glob(os.path.join(CRUDO_PCC, "*_SKT.tif"))):
        T, bueno, lat, lon = leer(f)
        esc = os.path.basename(f)[:-8]
        fecha = f"{esc[14:18]}-{esc[10:12]}-{esc[12:14]}T{esc[18:20]}:{esc[20:22]}"  # AST_08_004MMDDYYYYHHMMSS
        agua = C.en_agua(polis, lat, lon)
        excl = ndimage.binary_dilation(agua, structure=np.ones((3, 3), bool))
        for _, la, lo, r in C.CALOR:
            excl |= C.dist(lat, lon, la, lo) < r + C.MARGEN_FONDO_KM
        for k, nom, la, lo, R in C.AREAS:
            m = medir(T, bueno, lat, lon, excl, la, lo, R)
            filas.append({"escena": esc, "fecha_utc": fecha, "tipo": "area", "clave": k, "id": k, "radio_km": R, **(m or {"util": False})})
            for j, (cla, clo) in enumerate(ctrl[k]):
                m = medir(T, bueno, lat, lon, excl, cla, clo, R)
                filas.append({"escena": esc, "fecha_utc": fecha, "tipo": "control", "clave": k, "id": f"{k}_c{j:03d}", "radio_km": R, **(m or {"util": False})})
    polv = C.poligonos_agua(AGUA_V)
    cv = controles_villarrica(polv)
    print("controles Villarrica:", len(cv), flush=True)
    for f in sorted(glob.glob(os.path.join(CRUDO_V, "*_SKT.tif"))):
        T, bueno, lat, lon = leer(f)
        esc = os.path.basename(f)[:-8]
        fecha = f"{esc[14:18]}-{esc[10:12]}-{esc[12:14]}T{esc[18:20]}:{esc[20:22]}"  # AST_08_004MMDDYYYYHHMMSS
        agua = C.en_agua(polv, lat, lon)
        excl = ndimage.binary_dilation(agua, structure=np.ones((3, 3), bool)) | (C.dist(lat, lon, VILLA[2], VILLA[3]) < VILLA[4] + C.MARGEN_FONDO_KM)
        m = medir(T, bueno, lat, lon, excl, VILLA[2], VILLA[3], VILLA[4])
        filas.append({"escena": esc, "fecha_utc": fecha, "tipo": "area", "clave": "villarrica", "id": "villarrica", "radio_km": VILLA[4], **(m or {"util": False})})
        for j, (cla, clo) in enumerate(cv):
            m = medir(T, bueno, lat, lon, excl, cla, clo, VILLA[4])
            filas.append({"escena": esc, "fecha_utc": fecha, "tipo": "control", "clave": "villarrica", "id": f"villarrica_c{j:03d}", "radio_km": VILLA[4], **(m or {"util": False})})
    campos = ["escena", "fecha_utc", "tipo", "clave", "id", "radio_km", "util", "dT_medio", "dT_max", "fondo_K", "n_disco", "frac_bueno_disco", "frac_bueno_anillo"]
    with open(os.path.join(OUT, "aster_discos.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, campos, extrasaction="ignore"); w.writeheader(); w.writerows(filas)
    print(len(filas), "filas", flush=True)


if __name__ == "__main__":
    main()
