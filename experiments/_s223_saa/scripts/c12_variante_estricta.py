# -*- coding: utf-8 -*-
"""S223 SAA, POST HOC: variante estricta de la regla (además I5 plano, dT5 < 1 K) sobre censo_clasificado.json.
POR QUÉ. En la validación, 16 de las 140 «destello» estaban junto al cráter con I5 claramente arriba (dT5 de 1,7 a 13 K):
calor real con un M13 de vecinos también tibios (r bajo o negativo). El destello no toca I5 (Schroeder 2014, p. PDF 4).
La variante estricta da la cota baja; la regla de la enmienda 2, la alta. Ninguna está validada en datos nuevos.
Uso: python -I c12_variante_estricta.py <carpeta ruido_saa>"""
import io, json, os, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
B = sys.argv[1]
X = json.load(open(os.path.join(B, "censo_clasificado.json"), encoding="utf-8"))
def est(x):
    return x["destello"] and x.get("dT5") is not None and x["dT5"] < 1.0
for g in ("11", "32"):
    xs = [x for x in X if x["grupo"] == g]
    for nom, sub in (("todas", xs), ("publicadas", [x for x in xs if x["publicada"]]),
                     ("1 MW o más", [x for x in xs if (x["vrp_mw"] or 0) >= 1]),
                     ("1 MW o más publicadas", [x for x in xs if (x["vrp_mw"] or 0) >= 1 and x["publicada"]])):
        print(f"  {g} {nom:24s} n={len(sub):4d} regla {sum(x['destello'] for x in sub):4d}  estricta {sum(est(x) for x in sub):4d}")
print("publicadas (11) estrictas:", [(x["id"], x["vrp_mw"], round(x["dist_final_km"], 2)) for x in X if x["grupo"] == "11" and x["publicada"] and est(x)])
val = [x for x in X if x["id"].startswith("M_")]
d = [x for x in val if est(x)]
print("validación con la estricta (informativo, no preregistrado): a más de 3 km", sum(x["dist_final_km"] > 3 for x in d), "de", len(d))
