# Verificador #1212: causa alternativa no medida por el PR: el interpolador de la grilla (lineal vs vecino mas cercano
# vs promedio por celda). Usa el recorte nativo de 30 km guardado; las celdas sin recorte (esquinas) se rellenan con la
# grilla lineal guardada (control: el hibrido lineal debe reproducir el margen guardado).
import sys, json, glob, os
sys.path.insert(0, "repo")
import numpy as np
from scipy.interpolate import griddata
from pyproj import Transformer
from pipeline import mirova_v750_codigo as MV
ART = "D:/vrp-trabajo/temporales/s214-chillan/art/"
meta = json.load(open(ART + "s214_grillas.json", encoding="utf-8"))["pasadas"]
def regrid(z, g, method):
    n = int(g["n"]); paso = float(g["paso"])
    t = Transformer.from_crs("EPSG:4326", f"EPSG:{g['epsg']}", always_xy=True)
    x, y = t.transform(z["nat_lon"], z["nat_lat"])
    X, Y = np.meshgrid(g["ul_x"] + paso*(np.arange(n)+.5), g["ul_y"] - paso*(np.arange(n)+.5))
    out = []
    for v in (z["nat_mir"], z["nat_tir"]):
        ok = np.isfinite(v)
        pts = np.column_stack([x[ok], y[ok]])
        if method == "mean":
            # promedio de los pixeles nativos cuyo centro cae en la celda
            ci = np.floor((x[ok]-g["ul_x"])/paso).astype(int); ri = np.floor((g["ul_y"]-y[ok])/paso).astype(int)
            s = np.zeros((n, n)); c = np.zeros((n, n))
            m = (ci>=0)&(ci<n)&(ri>=0)&(ri<n)
            np.add.at(s, (ri[m], ci[m]), v[ok][m]); np.add.at(c, (ri[m], ci[m]), 1)
            with np.errstate(invalid="ignore", divide="ignore"):
                a = np.where(c>0, s/c, np.nan)
            out.append(a)
        else:
            out.append(griddata(pts, v[ok], (X, Y), method=method))
    return out
rows = []
for p in meta:
    v = [v for v in p["versiones"] if v["version"] == "6.1" and v.get("estado") == "ok"]
    if not v: continue
    z = np.load(ART + "grillas/" + v[0]["npz"]); g = json.loads(str(z["grilla"]))
    res = {}
    for method in ("linear", "nearest", "mean"):
        a, b = regrid(z, g, method)
        a = np.where(np.isfinite(a), a, z["m13g"]) if method != "mean" else a
        b = np.where(np.isfinite(b), b, z["m15g"]) if method != "mean" else b
        if method == "mean":   # celdas vacias (dos pixeles nativos no caen en cada celda): rellenar con el lineal guardado
            a = np.where(np.isfinite(a), a, z["m13g"]); b = np.where(np.isfinite(b), b, z["m15g"])
        rec = MV.procesar_grilla(a, b, g, z["box"], int(z["dayflag"]), float(z["sunglint"]), tuple(z["pos_crater"]), 5, "MODIS", familia="MODIS")
        cd = rec["diag_codigo_mirova"]["s1"].get("celda_decisiva") or {}
        res[method] = (cd.get("margen"), rec.get("vrp_mw"))
    rows.append((p["dt"], p["cat"], v[0]["A"]["celda_decisiva"]["margen"], res))
    print(f"{p['dt']} {p['cat']:11s} guardado {v[0]['A']['celda_decisiva']['margen']:.3f} | lineal {res['linear'][0]:.3f} | vecino {res['nearest'][0]:.3f} | promedio {res['mean'][0]:.3f}", flush=True)
# concordancia con MIROVA (alerta si margen>=1) en categorias con tabla
for met in ("linear", "nearest", "mean"):
    tp=fp=fn=tn=0
    for dt, cat, ms, res in rows:
        if cat == "sin_tabla": continue
        al = res[met][0] >= 1
        mir = cat in ("ambos", "solo_mirova")
        tp += al and mir; fp += al and not mir; fn += (not al) and mir; tn += (not al) and not mir
    print(met, "TP", tp, "FP", fp, "FN", fn, "TN", tn)
