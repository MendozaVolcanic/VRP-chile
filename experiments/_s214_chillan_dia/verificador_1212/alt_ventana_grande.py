# Verificador #1212: ventana MAYOR (61x61) con el recorte nativo de 30 km (esquinas fuera del recorte = NaN, no entran a la sigma). Control: n=51 con el mismo metodo.
import sys, json
sys.path.insert(0, "repo")
import numpy as np
from scipy.interpolate import griddata
from pyproj import Transformer
from pipeline import mirova_v750_codigo as MV
ART = "D:/vrp-trabajo/temporales/s214-chillan/art/"
meta = json.load(open(ART + "s214_grillas.json", encoding="utf-8"))["pasadas"]
out = {}
for p in meta:
    v = [v for v in p["versiones"] if v["version"] == "6.1" and v.get("estado") == "ok"][0]
    z = np.load(ART + "grillas/" + v["npz"]); g = json.loads(str(z["grilla"]))
    t = Transformer.from_crs("EPSG:4326", f"EPSG:{g['epsg']}", always_xy=True)
    x, y = t.transform(z["nat_lon"], z["nat_lat"])
    for n in (51, 61):
        k = (n - 51)//2
        g2 = dict(g); g2["n"] = n; g2["ul_x"] = g["ul_x"] - k*g["paso"]; g2["ul_y"] = g["ul_y"] + k*g["paso"]
        X, Y = np.meshgrid(g2["ul_x"] + g["paso"]*(np.arange(n)+.5), g2["ul_y"] - g["paso"]*(np.arange(n)+.5))
        a, b = [griddata(np.column_stack([x[np.isfinite(w)], y[np.isfinite(w)]]), w[np.isfinite(w)], (X, Y), method="linear") for w in (z["nat_mir"], z["nat_tir"])]
        box = np.zeros((n, n)); box[k:k+51, k:k+51] = z["box"]
        pos = (z["pos_crater"][0]+k, z["pos_crater"][1]+k)
        rec = MV.procesar_grilla(a, b, g2, box, int(z["dayflag"]), float(z["sunglint"]), pos, 5, "MODIS", familia="MODIS")
        cd = rec["diag_codigo_mirova"]["s1"].get("celda_decisiva") or {}
        out.setdefault(n, []).append((p["dt"], p["cat"], cd.get("margen")))
for n, L in out.items():
    tp=fp=fn=tn=0
    for dt, cat, m in L:
        if cat == "sin_tabla": continue
        al = (m or 0) >= 1; mir = cat in ("ambos", "solo_mirova")
        tp += al and mir; fp += al and not mir; fn += (not al) and mir; tn += (not al) and not mir
    print(f"n={n}: TP {tp} FP {fp} FN {fn} TN {tn}; perdidas", [(dt[5:], round(m, 3)) for dt, c, m in L if c == "solo_mirova"])
