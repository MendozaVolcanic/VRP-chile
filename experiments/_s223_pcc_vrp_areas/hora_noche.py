# -*- coding: utf-8 -*-
"""S223, prueba física (después de ver MODIS): ¿el entibiamiento parejo del cráter baja en el curso de la noche?
Calor guardado del día por la roca desnuda (inercia térmica) se va perdiendo de noche; calor volcánico de fondo no.
Usa el desnivel de temperatura de brillo TIR del disco del cráter contra su anillo (dbt5_area_k de pasadas.csv: I5,
M15 o banda 31), que mide el entibiamiento parejo sin depender del coeficiente MIR, en noches despejadas según VIIRS
375. Agrupa por hora local de la pasada (UTC − 3) y por sensor. Los controles del mismo radio dan la referencia.
Uso: python -I hora_noche.py <carpeta V375> <carpeta V750> <carpeta MODIS>"""
import csv, io, os, sys
import numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
desp = {r["noche"] for r in csv.DictReader(open(os.path.join(sys.argv[1], "noches.csv"), encoding="utf-8")) if r["nubes"] == "despejada"}
print(f"noches despejadas (VIIRS 375): {len(desp)}")
filas = []
for d, s in zip(sys.argv[1:4], ("V375", "V750", "MODIS")):
    for r in csv.DictReader(open(os.path.join(d, "pasadas.csv"), encoding="utf-8")):
        if r["clave"] != "crater" or not r["dbt5_area_k"] or r["noche"] not in desp:
            continue
        h = (int(r["t_utc"][11:13]) + int(r["t_utc"][14:16]) / 60 - 3) % 24
        filas.append((s, r["plat"], r["tipo"], h, float(r["dbt5_area_k"])))
tramos = [(21, 24), (0, 3), (3, 6), (6, 9)]
for s in ("V375", "V750", "MODIS", "todos"):
    for a, b in tramos:
        sel = lambda f: (s == "todos" or f[0] == s) and (a <= f[3] < b)
        ar = [f[4] for f in filas if sel(f) and f[2] == "area"]
        ct = [f[4] for f in filas if sel(f) and f[2] == "control"]
        if ar:
            print(f"{s:6s} {a:02d} a {b:02d} h local: cráter ΔT_TIR mediana {np.median(ar):+.2f} K (n {len(ar)} pasadas); "
                  f"controles mediana {np.median(ct):+.2f} K, P95 {np.percentile(ct, 95):+.2f} K")
ar = [(f[3] if f[3] > 12 else f[3] + 24, f[4]) for f in filas if f[2] == "area"]
x, y = np.array(ar).T
b, a0 = np.polyfit(x, y, 1)
print(f"todos los sensores, cráter: pendiente {b:+.3f} K por hora de la noche (r = {np.corrcoef(x, y)[0, 1]:+.2f}, n {len(x)})")
