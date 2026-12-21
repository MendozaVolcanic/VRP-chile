# -*- coding: utf-8 -*-
"""S230: ¿los recortes NODD reproducen lo que S223 midió con el L1B de NASA? Compara, noche a noche, el máximo nocturno
de vrp_mw del cráter, El Azufral y Las Sopas (noches.csv) y el piso P95 de cada radio (resumen.json) contra la corrida de
tres meses de S223 (D:/vrp-trabajo/temporales/s223/pcc_vrp_areas/tres_meses). Umbrales en PREREGISTRO.md.
Uso: python -I linea_base.py <carpeta S230> <carpeta S223 tres_meses>"""
import csv, io, json, os, sys
import numpy as np
from scipy.stats import spearmanr
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
A, B = sys.argv[1], sys.argv[2]
SAL = io.open(os.path.join(A, "linea_base_salida.txt"), "w", encoding="utf-8")
def log(*x):
    print(*x, flush=True); print(*x, file=SAL, flush=True)
na = {r["noche"]: r for r in csv.DictReader(open(os.path.join(A, "noches.csv"), encoding="utf-8"))}
nb = {r["noche"]: r for r in csv.DictReader(open(os.path.join(B, "noches.csv"), encoding="utf-8"))}
ra = json.load(open(os.path.join(A, "resumen.json"), encoding="utf-8"))
rb = json.load(open(os.path.join(B, "resumen.json"), encoding="utf-8"))
out = {}
for k in ("crater", "azufral", "sopas"):
    for suf in ("", "_corr"):
        c = f"{k}{suf}_vrp_mw"
        par = [(float(na[n][c]), float(nb[n][c])) for n in sorted(set(na) & set(nb)) if na[n][c] not in ("", "None") and nb[n][c] not in ("", "None")]
        x, y = np.array(par).T
        rho = float(spearmanr(x, y).statistic)
        pa, pb = ra[f"piso{suf}"][k]["p95"], rb[f"piso{suf}"][k]["p95"]
        out[c] = {"noches": len(par), "spearman": rho, "mediana_nodd_menos_l1b": float(np.median(x - y)),
                  "piso_p95_nodd": pa, "piso_p95_l1b": pb, "cociente_pisos": pa / pb,
                  "sobre_ruido_nodd": ra[f"{k}{suf}"]["noches_sobre_ruido"], "sobre_ruido_l1b": rb[f"{k}{suf}"]["noches_sobre_ruido"]}
        log(f"{c:20s} {len(par)} noches; Spearman {rho:.3f}; mediana NODD - L1B {np.median(x - y):+.3f} MW; piso P95 "
            f"{pa:.3f} contra {pb:.3f} (cociente {pa / pb:.2f}); noches sobre el piso {out[c]['sobre_ruido_nodd']} contra {out[c]['sobre_ruido_l1b']}")
json.dump(out, open(os.path.join(A, "linea_base.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
