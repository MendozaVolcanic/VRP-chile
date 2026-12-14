# -*- coding: utf-8 -*-
"""S223 SAA, POST HOC tras el verificador: definición conservadora de destello y conteo por píxel físico.

POR QUÉ. El verificador mostró que con saltos de I4 de 5 a 10 K el calor real sube M13 sólo 0,7 a 1,5 K, así que
r < 0,3 cae dentro del ruido del terreno, y que en grillas solapadas un mismo píxel crudo cuenta en dos volcanes.
Conservadora = salto de I4 de 15 K o más (el mínimo del rango de Schroeder 2014, p. PDF 4, donde el M13 de un calor real
subiría unos 2,5 K o más) Y máximo local (dT4min > 0) Y I5 plano (dT5 < 1 K) Y r < 0,3. Es una cota baja razonable,
no validada en datos nuevos. Píxel físico = (satélite, gránulo GMTCO, fila y columna I absolutas).
Uso: python -I c15_conservadora.py <carpeta ruido_saa>"""
import collections, io, json, os, sys
import numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
B = sys.argv[1]
X = json.load(open(os.path.join(B, "censo_clasificado.json"), encoding="utf-8"))
def cons(x):
    return (x.get("r") is not None and x["dT4"] >= 15 and x["dT4min"] > 0 and x.get("dT5") is not None
            and x["dT5"] < 1 and x["r"] < 0.3)
for x in X:
    sub = "validacion" if x["id"].startswith("M_") else "censo"
    z = np.load(os.path.join(B, sub, "crudo", x["id"] + ".npz"))
    x["px"] = (x["id"].split("_")[2], str(z["gmtco"]), int(z["f0"]) + x["i"], int(z["c0"]) + x["j"]) if x.get("i") is not None else ("sin", x["id"])
res = {}
for g in ("11", "32"):
    xs = [x for x in X if x["grupo"] == g]
    for nom, sub in (("todas", xs), ("publicadas", [x for x in xs if x["publicada"]]),
                     ("no publicadas", [x for x in xs if not x["publicada"]]),
                     ("1 MW o más", [x for x in xs if (x["vrp_mw"] or 0) >= 1]),
                     ("1 MW o más publicadas", [x for x in xs if (x["vrp_mw"] or 0) >= 1 and x["publicada"]])):
        c = [x for x in sub if cons(x)]
        print(f"  {g} {nom:24s} alertas {len(sub):4d} | conservadora {len(c):4d} alertas, {len({x['px'] for x in c}):4d} píxeles físicos "
              f"| regla enmienda 2 {sum(x['destello'] for x in sub):4d}")
        res[f"{g}|{nom}"] = [len(sub), len(c), len({x['px'] for x in c})]
todos = [x for x in X if cons(x)]
print("TOTAL conservadora:", len(todos), "alertas,", len({x["px"] for x in todos}), "píxeles físicos")
print("publicadas (11) conservadoras:", [(x["id"], x["vrp_mw"], round(x["dist_final_km"], 2), round(x["dT4"], 1)) for x in X if x["grupo"] == "11" and x["publicada"] and cons(x)])
cv = json.load(open(os.path.join(B, "comparacion_via_k_main.json"), encoding="utf-8"))
rows = [dict(zip(cv["noches"]["campos"], f)) for f in cv["noches"]["filas"]]
rows = [r for r in rows if r["b"] == "VIIRS375" and r["noche"] >= "2026-09-15" and r["via_pub"] == 1]
ns = collections.defaultdict(list)
for x in X:
    _, vol, sat, t = x["id"].split("_")
    ns[(vol, "VIIRS_" + sat, t[:10])].append(x)
for lab in ("lab_tabla", "lab_comb"):
    solo = [r for r in rows if r[lab] == "neg"]
    ex = [r for r in solo if any(x["publicada"] for x in ns.get((r["vol"], r["sat"], r["noche"]), []))
          and all(cons(x) for x in ns[(r["vol"], r["sat"], r["noche"])] if x["publicada"])]
    print(f"  sólo nosotros {lab}: {len(solo)}, explicadas sólo por destellos conservadores: {len(ex)}", [(r["vol"], r["noche"]) for r in ex])
    res["solo_" + lab] = [len(solo), len(ex)]
# U en el crudo con la conservadora
u = [x for x in X if x["id"].startswith("U_")]
print("U (lugar único) conservadora:", sum(cons(x) for x in u), "de", len(u))
pers = [x for x in X if x.get("r") is not None and x["dist_final_km"] <= 1 and x["n_vec_alerta"] >= 1]
print("calor persistente con la conservadora:", sum(cons(x) for x in pers), "de", len(pers))
json.dump(res, open(os.path.join(B, "conservadora.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
