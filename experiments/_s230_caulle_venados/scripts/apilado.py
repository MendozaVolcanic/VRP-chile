# -*- coding: utf-8 -*-
"""S223, cambio declarado 3 (METODO.md): apilado del mes. Un campo geotermal débil y persistente queda bajo el ruido
de una noche, pero el promedio de N pasadas baja el ruido ~raíz de N. Se compara el promedio de cada área con los
promedios de sus controles del mismo radio (mismo cálculo); la posición del área entre los controles es la prueba.
Dos conjuntos: todas las pasadas válidas, y sólo las de cenit < 40° (píxel cercano al de nadir).
Uso: python -I apilado.py <carpeta_salida>; escribe apilado.json y apilado_salida.txt."""
import csv, io, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
OUT = sys.argv[1]
SAL = io.open(os.path.join(OUT, "apilado_salida.txt"), "w", encoding="utf-8")
def log(*a):
    print(*a, flush=True); print(*a, file=SAL, flush=True)
filas = list(csv.DictReader(open(os.path.join(OUT, "pasadas.csv"), encoding="utf-8")))
cen = {r["t_utc"] + r["plat"]: float(r["cenit"]) for r in filas if r["tipo"] == "area" and r["clave"] == "crater"}
res = {}
for conj, filtro in (("todas", lambda r: True), ("cenit<40", lambda r: cen.get(r["t_utc"] + r["plat"], 99) < 40)):
    for med in ("vrp_mw", "vrp_corr_mw", "dbt4_area_k", "dbt5_area_k"):
        for k, nom, *_ in C.AREAS:
            v = {}
            for r in filas:
                if r["clave"] != k or not r[med] or not filtro(r):
                    continue
                v.setdefault(r["id"], []).append(float(r[med]))
            a = np.mean(v[k]); n = len(v[k])
            ctl = np.array([np.mean(x) for i, x in v.items() if i != k and len(x) >= 0.5 * n])
            rango = float((ctl < a).mean())
            z = float((a - ctl.mean()) / ctl.std(ddof=1))
            res[f"{conj}|{med}|{k}"] = {"media_area": float(a), "n_pasadas": n, "n_controles": int(ctl.size),
                                        "ctrl_media": float(ctl.mean()), "ctrl_p95": float(np.percentile(ctl, 95)),
                                        "fraccion_controles_bajo_el_area": rango, "z": z}
            log(f"{conj:9s} {med:12s} {nom:17s} media área {a:7.3f} (n {n:2d}) | controles {ctl.size:3d}: media {ctl.mean():7.3f} "
                f"P95 {np.percentile(ctl, 95):7.3f} | área sobre {100 * rango:5.1f} % de los controles, z {z:5.2f}")
json.dump(res, open(os.path.join(OUT, "apilado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
