# -*- coding: utf-8 -*-
"""POST HOC, no preregistrado, no decide: ¿separa la dilución con el cenit (R) los campos reales del nulo? Escrito el
2026-12-13 después de leer los resultados preregistrados de Lastarria y Copahue. Para la mejor celda (máximo S con R>0)
del vecindario 3 x 3 de cada control: cuántas celdas nulas tienen R >= R del control (con S > 0), y cuántas tienen
S >= S y R >= R del control a la vez. Sólo genera una hipótesis para un v3, que habría que preregistrar y probar en
volcanes no vistos.
Uso: python -I posthoc_R.py -> posthoc_R_salida.txt"""
import importlib.util, io, os
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("c2", os.path.join(AQUI, "ciega2.py"))
c2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(c2)
sal = io.open(os.path.join(AQUI, "posthoc_R_salida.txt"), "w", encoding="utf-8")
def log(*a):
    print(*a, file=sal, flush=True); print(*a, flush=True)
log("POST HOC, no preregistrado, no decide.")
for V in ("Lastarria", "Copahue", "PuyehueCordonCaulle"):
    z = np.load(os.path.join(AQUI, f"ciega2_{V}_celdas.npz")); n = int(z["n"])
    S, R, nulo, an, ag = z["S"], z["R"], z["nulo"], z["analiz"], z["agua"]
    G = c2.mvc.grilla_del_volcan(V, paso_m=375.0); C = c2.CONF[V]
    log(f"{V}: nulo {int(nulo.sum())} celdas; R en el nulo con S > 0: percentiles 50, 99, 99,9 = "
        + ", ".join(f"{x:+.3f}" for x in np.percentile(R[nulo & (S > 0)], [50, 99, 99.9])))
    for nom, q in list(C["positivos"].items()) + [(k, v) for k, v in C["informativos"].items() if k != "Crater"]:
        f, k = c2.mvc.celda_de(G, *q)
        vec = np.array([(f + a) * n + (k + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if 0 <= f + a < n and 0 <= k + b < n])
        ok = vec[an[vec] & ~ag[vec] & (R[vec] > 0)]
        if not len(ok):
            continue
        b = ok[np.argmax(S[ok])]
        n1 = int((nulo & (S > 0) & (R >= R[b])).sum())
        n2 = int((nulo & (S >= S[b]) & (R >= R[b])).sum())
        log(f"  {nom}: S {S[b]:+.3f}, R {R[b]:+.3f}; celdas nulas con S > 0 y R >= R del control: {n1}; con S >= S y R >= R: {n2}")
