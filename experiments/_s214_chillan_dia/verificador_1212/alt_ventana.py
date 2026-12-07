# Verificador #1212: sensibilidad al tamano de la ventana de la escena (la sigma es de TODA la grilla). Recorta la grilla guardada al centro.
import sys, json
sys.path.insert(0, "repo")
import numpy as np
from pipeline import mirova_v750_codigo as MV
ART = "D:/vrp-trabajo/temporales/s214-chillan/art/"
meta = json.load(open(ART + "s214_grillas.json", encoding="utf-8"))["pasadas"]
res = {}
for p in meta:
    v = [v for v in p["versiones"] if v["version"] == "6.1" and v.get("estado") == "ok"][0]
    z = np.load(ART + "grillas/" + v["npz"]); g = json.loads(str(z["grilla"]))
    for n in (51, 41, 31):
        k = (51 - n)//2
        g2 = dict(g); g2["n"] = n; g2["ul_x"] = g["ul_x"] + k*g["paso"]; g2["ul_y"] = g["ul_y"] - k*g["paso"]
        sl = (slice(k, k+n), slice(k, k+n))
        pos = (z["pos_crater"][0]-k, z["pos_crater"][1]-k)
        rec = MV.procesar_grilla(z["m13g"][sl], z["m15g"][sl], g2, z["box"][sl], int(z["dayflag"]), float(z["sunglint"]), pos, 5, "MODIS", familia="MODIS")
        cd = rec["diag_codigo_mirova"]["s1"].get("celda_decisiva") or {}
        res.setdefault(n, []).append((p["dt"], p["cat"], cd.get("margen")))
for n, L in res.items():
    tp=fp=fn=tn=0
    for dt, cat, m in L:
        if cat == "sin_tabla": continue
        al = (m or 0) >= 1; mir = cat in ("ambos", "solo_mirova")
        tp += al and mir; fp += al and not mir; fn += (not al) and mir; tn += (not al) and not mir
    loss = [(dt[5:], round(m, 3)) for dt, c, m in L if c == "solo_mirova"]
    print(f"n={n}: TP {tp} FP {fp} FN {fn} TN {tn}; perdidas {loss}")
