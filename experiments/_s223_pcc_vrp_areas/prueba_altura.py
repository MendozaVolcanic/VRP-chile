# -*- coding: utf-8 -*-
"""S223, prueba de artefacto (A54/A62): ¿la segunda medida (exceso MIR que no explica el TIR) depende de la diferencia
de altura entre el disco y su anillo? Entre los controles de cada radio: regresión de su media de vrp_corr_mw contra
Δz = altura media del disco − mediana del anillo (DEM de 375 m de S220), y el valor que esa regresión predice para el
área. Si el área queda dentro de lo que predice su Δz, su exceso se explica por la altura y no por calor.
Uso: VRP_SENSOR=<sensor> python -I prueba_altura.py <carpeta_con_pasadas.csv> <carpeta_base_insumos>"""
import csv, io, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
OUT, BASE = sys.argv[1], sys.argv[2]
d = np.load("D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/dem_grilla375.npz")
E, LA, LO = d["elev"].astype(float), d["lat"], d["lon"]
polis = C.poligonos_agua(os.path.join(BASE, "insumos", "PuyehueCordonCaulle.geojson"))
excl = C.en_agua(polis, LA, LO)
for _, la, lo, r in C.CALOR:
    excl |= C.dist(LA, LO, la, lo) < r + C.MARGEN_FONDO_KM


def dz(la, lo, R):
    dd = C.dist(LA, LO, la, lo)
    ani = (dd >= R + C.ANILLO_INT_KM) & (dd <= R + C.ANILLO_EXT_KM) & ~excl & np.isfinite(E)
    return float(np.nanmean(E[dd <= R]) - np.nanmedian(E[ani]))


filas = list(csv.DictReader(open(os.path.join(OUT, "pasadas.csv"), encoding="utf-8")))
print(f"sensor {C.SENSOR}; {OUT}")
for med in ("vrp_corr_mw", "vrp_mw"):
    for k, nom, la0, lo0, R in C.AREAS:
        v, pos = {}, {}
        for r in filas:
            if r["clave"] == k and r[med]:
                v.setdefault(r["id"], []).append(float(r[med]))
                pos[r["id"]] = (float(r["lat"]), float(r["lon"]))
        ids = [i for i in v if i != k and len(v[i]) >= 0.5 * len(v[k])]
        x = np.array([dz(*pos[i], R) for i in ids])
        y = np.array([np.mean(v[i]) for i in ids])
        ok = np.isfinite(x) & np.isfinite(y)
        b, a = np.polyfit(x[ok], y[ok], 1)
        res = y[ok] - (a + b * x[ok])
        xa, ya = dz(la0, lo0, R), np.mean(v[k])
        ra = ya - (a + b * xa)
        print(f"{med:12s} {nom:17s} Δz área {xa:+5.0f} m (controles P5 a P95 {np.percentile(x[ok], 5):+.0f} a {np.percentile(x[ok], 95):+.0f}, "
              f"mín a máx {x[ok].min():+.0f} a {x[ok].max():+.0f}); "
              f"r = {np.corrcoef(x[ok], y[ok])[0, 1]:+.2f}, pendiente {b * 100:+.3f} MW por 100 m; área {ya:+.3f}, predicho "
              f"{a + b * xa:+.3f}, residuo {ra:+.3f} = z {ra / res.std(ddof=2):+.2f} (sobre el {100 * (res < ra).mean():.0f} % de los residuos)")
