# -*- coding: utf-8 -*-
"""S230: serie nocturna (máximo por noche) de las cinco áreas con su piso P95, en las dos medidas. Uso: python -I figura.py <carpeta medir_corr>"""
import csv, json, os, sys
from datetime import date
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = sys.argv[1]
N = list(csv.DictReader(open(os.path.join(D, "noches.csv"), encoding="utf-8")))
R = json.load(open(os.path.join(D, "resumen.json"), encoding="utf-8"))
NOM = [("crater", "Cráter 2011-2012 (2,2 km)"), ("azufral", "El Azufral (0,85 km)"), ("sopas", "Las Sopas (0,5 km)"),
       ("venados", "Los Venados (0,6 km)"), ("trahuilco", "Trahuilco (0,3 km)")]
x = [date.fromisoformat(n["noche"]) for n in N]
fig, ax = plt.subplots(5, 2, figsize=(14, 13), sharex=True)
for j, (suf, tit) in enumerate((("", "vrp_mw (preregistrada)"), ("_corr", "vrp_corr_mw (sin el entibiamiento parejo de I4 e I5)"))):
    for i, (k, nom) in enumerate(NOM):
        a = ax[i, j]
        y = [float(n[f"{k}{suf}_vrp_mw"]) if n[f"{k}{suf}_vrp_mw"] not in ("", "None") else float("nan") for n in N]
        col = ["0.6" if n["nubes"] == "nublada" else "C3" for n in N]
        a.bar(x, y, color=col, width=0.8)
        a.axhline(R[f"piso{suf}"][k]["p95"], color="k", ls="--", lw=1, label="piso P95 de los controles")
        a.axhline(0, color="k", lw=0.5)
        a.set_title(f"{nom}: {tit}", fontsize=9)
        a.set_ylabel("MW")
        if i == 0 and j == 0:
            a.legend(fontsize=8)
fig.suptitle("Puyehue Cordón Caulle, VIIRS 375 nocturno (NOAA-20 y NOAA-21, SDR NODD), máximo por noche, 13-sep a 13-dic 2026.\n"
             "Rojo: noche despejada según la imagen; gris: nublada. Laboratorio, no es lo publicado.", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(D)), "fig_serie_cinco_areas.png"), dpi=110)
print("ok")
