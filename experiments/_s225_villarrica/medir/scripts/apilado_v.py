# -*- coding: utf-8 -*-
"""S223, vrp-areas-otros: apilado del mes (cambio declarado 3 de Cordón Caulle, apilado.py de pcc-vrp-areas). Un calor
débil y persistente queda bajo el ruido de una noche, pero el promedio de N pasadas baja el ruido; se compara el
promedio del área con los promedios de sus controles (mismo cálculo). Dos conjuntos: todas las pasadas válidas y sólo
las de cenit < 40°. Igual que apilado.py, salvo dos cosas declaradas en METODO.md (punto 10): las pasadas con alguna
muestra saturada en el área no entran (ni para el área ni para sus controles), y se informa además cuántos controles
no se solapan entre sí (el verificador de Cordón Caulle mostró que «sobre el X % de N controles» exagera la potencia
cuando los discos se solapan).
Uso: python -I apilado_v.py <sensor> <Volcan>; escribe apilado.json y apilado_salida.txt en ../salidas/<Volcan>/<sensor>/."""
import csv, io, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun_v as C
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
SEN, VOL = sys.argv[1], sys.argv[2]
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "salidas", VOL, SEN)
G = C.Geo(VOL)
C.configurar(SEN)
SAL = io.open(os.path.join(OUT, "apilado_salida.txt"), "w", encoding="utf-8")


def log(*a):
    print(*a, flush=True)
    print(*a, file=SAL, flush=True)


def no_solapados(centros, R):
    """Cuenta voraz de discos que no se solapan (separación >= 2R)."""
    elegidos = []
    for la, lo in centros:
        if all(float(G.dist(la, lo, a, b)) >= 2 * R for a, b in elegidos):
            elegidos.append((la, lo))
    return len(elegidos)


filas = list(csv.DictReader(open(os.path.join(OUT, "pasadas.csv"), encoding="utf-8")))
cen = {r["t_utc"] + r["plat"]: float(r["cenit"]) for r in filas if r["tipo"] == "area" and r["clave"] == G.areas[0][0]}
res = {}
for a in G.areas:
    k, nom, R = a[0], a[1], a[4]
    sat = {r["t_utc"] + r["plat"] for r in filas if r["tipo"] == "area" and r["clave"] == k and int(r["n_sat"] or 0) > 0}
    centros = sorted({(float(r["lat"]), float(r["lon"])) for r in filas if r["tipo"] == "control" and r["clave"] == k})
    indep = no_solapados(centros, R)
    for conj, filtro in (("todas", lambda r: True), ("cenit<40", lambda r: cen.get(r["t_utc"] + r["plat"], 99) < 40)):
        for med in ("vrp_mw", "vrp_corr_mw", "dbt_mir_area_k", "dbt_tir_area_k"):
            v = {}
            for r in filas:
                if r["clave"] != k or not r[med] or not filtro(r) or (r["t_utc"] + r["plat"]) in sat:
                    continue
                v.setdefault(r["id"], []).append(float(r[med]))
            if k not in v:
                continue
            m = float(np.mean(v[k]))
            n = len(v[k])
            ctl = np.array([np.mean(x) for i, x in v.items() if i != k and len(x) >= 0.5 * n])
            if ctl.size < 3:
                continue
            rango = float((ctl < m).mean())
            z = float((m - ctl.mean()) / ctl.std(ddof=1))
            res[f"{conj}|{med}|{k}"] = {"media_area": m, "n_pasadas": n, "n_controles": int(ctl.size),
                                        "controles_no_solapados": indep, "ctrl_media": float(ctl.mean()),
                                        "ctrl_p95": float(np.percentile(ctl, 95)),
                                        "fraccion_controles_bajo_el_area": rango, "z": z,
                                        "pasadas_saturadas_excluidas": len(sat)}
            log(f"{conj:9s} {med:15s} {nom:31s} media área {m:8.3f} (n {n:2d}) | controles {ctl.size:3d} "
                f"(~{indep} sin solape): media {ctl.mean():8.3f} P95 {np.percentile(ctl, 95):8.3f} | área sobre "
                f"{100 * rango:5.1f} % de los controles, z {z:5.2f}; saturadas excluidas {len(sat)}")
json.dump(res, open(os.path.join(OUT, "apilado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
