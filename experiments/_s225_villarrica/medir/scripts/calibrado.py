# -*- coding: utf-8 -*-
"""Cambio declarado 1 (después del verificador limpio, hallazgo H1): la prueba noche a noche calibrada contra los propios
controles. POR QUÉ: la binomial con p = 0,05 por noche supone que un disco sin calor supera el piso P95 en noches
independientes; pero cada disco tiene un sesgo persistente (ladera, suelo, altura), así que algunos lo superan mucho
más seguido. El verificador midió 17 a 18 % de discos de control que salían «resultado». Aquí el área se compara con
la distribución del mismo conteo en sus controles independientes (separados >= 2R, voraz por lat y lon como
cortes_r.py): p = (1 + controles con k >= k del área) / (N + 1). Saturación: cada disco descarta sus propias pasadas con
muestra saturada (D38). Uso: python -I calibrado.py  -> ../calibrado.md y ../calibrado.json"""
import io, json, math, os, sys
import numpy as np, pandas as pd
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MED = ["vrp_mw", "vrp_corr_mw", "vrp_max1_mw", "vrp_corr_max1_mw"]
PT = {"Chillan": (-36.863, -71.377), "PCC": (-40.495410, -72.160323), "PCCr": (-40.495410, -72.160323)}
CASOS = [("Chillan_actual", ["crater", "termas", "aguascal"]), ("Chillan_set1", ["crater", "aguascal"]),
         ("Chillan_set2", ["crater"]), ("Chillan_set3", ["crater"]),
         ("PCC_actual", ["crater", "azufral", "sopas"]), ("PCC_set1", ["crater", "azufral"]), ("PCC_set2", ["crater", "azufral", "sopas"]),
         ("PCC_set3", ["crater"]),
         ("PCCr_actual", ["crater", "azufral", "sopas"]), ("PCCr_set1", ["crater", "azufral"]), ("PCCr_set2", ["crater", "azufral", "sopas"]),
         ("PCCr_set3", ["crater"])]
res, out = [], ["# Prueba noche a noche calibrada con los controles (cambio declarado 1; escrito por calibrado.py)", "",
                "| Juego | Área | Radio km | Lectura | Noches sobre el piso (área) | Controles independientes | Controles con tantas o más noches | p calibrado |",
                "|---|---|---|---|---|---|---|---|"]
for juego, claves in CASOS:
    pt = PT[juego.split("_")[0]]
    kx, ky = 111.2 * math.cos(math.radians(pt[0])), 111.2
    df = pd.read_csv(os.path.join(B, "salidas", juego, "pasadas.csv"), usecols=["noche", "t_utc", "plat", "tipo", "clave", "id", "lat", "lon", "radio_km", "n_sat"] + MED)
    for k in claves:
        d = df[(df["clave"] == k) & (df["n_sat"].fillna(0) == 0)]
        R = float(d["radio_km"].iloc[0])
        ctr = d[d["tipo"] == "control"][["id", "lat", "lon"]].drop_duplicates("id")
        orden = sorted(zip(ctr["lat"], ctr["lon"], ctr["id"]))
        eleg = []
        for la, lo, i in orden:
            if all(math.hypot((la - a) * ky, (lo - b) * kx) >= 2 * R for a, b, _ in eleg):
                eleg.append((la, lo, i))
        indep = {i for _, _, i in eleg}
        for m in MED:
            nm = d.dropna(subset=[m]).groupby(["id", "noche"])[m].max().reset_index()
            ctrl = nm[nm["id"] != k]
            p95 = float(np.percentile(ctrl[m], 95))
            kk = nm[nm[m] > p95].groupby("id").size()
            k_area = int(kk.get(k, 0)); n_area = int((nm["id"] == k).sum())
            kc = np.array([int(kk.get(i, 0)) for i in indep])
            N = len(kc); ge = int((kc >= k_area).sum()); p = (1 + ge) / (N + 1)
            res.append({"juego": juego, "clave": k, "radio_km": R, "lectura": m, "k_area": k_area, "noches": n_area,
                        "piso_p95": p95, "N_indep": N, "controles_ge": ge, "p_calibrado": p,
                        "k_ctrl_p50": float(np.median(kc)), "k_ctrl_p95": float(np.percentile(kc, 95))})
            out.append(f"| {juego} | {k} | {str(R).replace('.', ',')} | {m} | {k_area} de {n_area} | {N} | {ge} (mediana de los controles {np.median(kc):.0f}, P95 {np.percentile(kc, 95):.0f}) | {p:.3f} |".replace("0.", "0,"))
json.dump(res, open(os.path.join(B, "calibrado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(os.path.join(B, "calibrado.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out))
