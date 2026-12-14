# -*- coding: utf-8 -*-
"""S223, diagnóstico: ¿de dónde sale el exceso del cráter? Para cada pasada del cráter sobre el piso, reparte la VRP del
disco de 2,2 km entre los 5 píxeles de mayor exceso y el resto, y mide el exceso medio del resto en I4 y en I5
(un desnivel parejo en I4 e I5 es contraste de superficie; un exceso sólo en I4 concentrado es foco caliente).
Uso: python -I diag_crater.py <carpeta_salida>"""
import csv, io, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C
from scipy import ndimage
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
OUT = sys.argv[1]
polis = C.poligonos_agua(os.path.join(OUT, "insumos", "PuyehueCordonCaulle.geojson"))
filas = [r for r in csv.DictReader(open(os.path.join(OUT, "pasadas.csv"), encoding="utf-8"))
         if r["tipo"] == "area" and r["clave"] == "crater" and r["vrp_mw"]]
filas.sort(key=lambda r: -float(r["vrp_mw"]))
la0, lo0, R = C.AREAS[0][2], C.AREAS[0][3], C.AREAS[0][4]
print("t_utc plat VRP_disco top5_MW resto_MW dL4_resto_medio dBT4_resto dBT5_resto dBT5_top5 cenit")
for r in filas[:12] + filas[-4:]:
    b = f"{r['plat']}_{r['t_utc'][:13]}{r['t_utc'][14:16]}.npz"
    f = next(p for p in (os.path.join(OUT, "recortes375_dic", b),
                         os.path.join("D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/recortes", b)) if os.path.exists(p))
    d = np.load(f)
    lat, lon = d["lat"].astype(float), d["lon"].astype(float)
    L, B4, B5 = d["I04_rad"].astype(float), d["I04_bt"].astype(float), d["I05_bt"].astype(float)
    dd = C.dist(lat, lon, la0, lo0)
    agua = C.en_agua(polis, np.nan_to_num(lat), np.nan_to_num(lon))
    excl = ndimage.binary_dilation(agua, structure=np.ones((3, 3), bool))
    for _, a, o, rr in C.CALOR:
        excl |= C.dist(lat, lon, a, o) < rr + C.MARGEN_FONDO_KM
    an = np.isfinite(L) & (dd >= R + 0.75) & (dd <= R + 3) & ~excl
    x = L[an]; m = np.median(x); s = np.median(np.abs(x - m)) * 1.4826; k = an.copy(); k[an] = x <= m + 3 * s
    fondo = np.median(L[k]); b4 = np.median(B4[k]); b5 = np.median(B5[k])
    den = np.isfinite(L) & (dd <= R)
    ex = L[den] - fondo
    o = np.argsort(-ex)
    top, rest = o[:5], o[5:]
    print(f"{r['t_utc']} {r['plat']} {float(r['vrp_mw']):6.2f} {C.COEF_MW*ex[top].sum():6.2f} {C.COEF_MW*ex[rest].sum():6.2f} "
          f"{ex[rest].mean():.4f} {np.nanmean(B4[den][rest]) - b4:5.2f} {np.nanmean(B5[den][rest]) - b5:5.2f} "
          f"{np.nanmean(B5[den][top]) - b5:5.2f} {r['cenit']}")
