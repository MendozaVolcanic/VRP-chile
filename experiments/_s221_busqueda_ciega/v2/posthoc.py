# -*- coding: utf-8 -*-
"""POST HOC (no preregistrado, no decide nada): costo en falsos de ver cada control positivo. Escrito el 2026-12-13
DESPUÉS de leer el resultado preregistrado de Lastarria. Para cada control, el umbral más bajo que lo dejaría salir es
S de su mejor celda candidata posible (vecindario 3 x 3, con R > 0); a ese umbral se cuentan las celdas y los sitios
(8-conexos) del nulo con S >= umbral y R > 0, y su densidad por 1.000 km². También la posición del control en el nulo
con la condición conjunta. Lee ciega2_<Volcan>_celdas.npz y ciega2_<Volcan>_resumen.json.
Uso: python -I posthoc.py <Volcan>   -> posthoc_<Volcan>_salida.txt
"""
import importlib.util, io, json, os, sys
import numpy as np
from scipy import ndimage

AQUI = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1]
spec = importlib.util.spec_from_file_location("c2", os.path.join(AQUI, "ciega2.py"))
c2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c2)
C = c2.CONF[V]
z = np.load(os.path.join(AQUI, f"ciega2_{V}_celdas.npz"))
r = json.load(open(os.path.join(AQUI, f"ciega2_{V}_resumen.json"), encoding="utf-8"))
n = int(z["n"])
S, R, nulo, analiz, agua = z["S"], z["R"], z["nulo"], z["analiz"], z["agua"]
G = c2.mvc.grilla_del_volcan(V, paso_m=375.0)
sal = io.open(os.path.join(AQUI, f"posthoc_{V}_salida.txt"), "w", encoding="utf-8")


def log(*a):
    print(*a, file=sal, flush=True)
    print(*a, flush=True)


log(f"POST HOC, no preregistrado. {V}: umbral preregistrado T = {r['umbral_T']:.3f} K; máximo de S en el nulo {r['max_S_nulo']:.3f} K; "
    f"nulo {r['n_nulo']} celdas ({r['area_nulo_km2']:.0f} km²)")
cuant = np.percentile(S[nulo], [50, 90, 99, 99.9])
log(f"S en el nulo: percentiles 50, 90, 99, 99,9 = {', '.join(f'{x:+.3f}' for x in cuant)} K; "
    f"con R > 0: {100 * np.mean(R[nulo] > 0):.1f} % de las celdas nulas")
for nom, q in list(C["positivos"].items()) + list(C["informativos"].items()):
    f, k = c2.mvc.celda_de(G, *q)
    vec = np.array([(f + a) * n + (k + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if 0 <= f + a < n and 0 <= k + b < n])
    ok = vec[analiz[vec] & (R[vec] > 0) & ~agua[vec]]
    if not len(ok):
        log(f"  {nom}: ninguna celda del vecindario con R > 0 analizable"); continue
    b = ok[np.argmax(S[ok])]
    u = S[b]
    m = analiz & ~agua & (S >= u) & (R > 0)
    lab, nl = ndimage.label(m.reshape(n, n), structure=np.ones((3, 3), int))
    sit_nulo = sum(1 for kk in range(1, nl + 1) if nulo[lab.ravel() == kk].any())
    log(f"  {nom}: umbral mínimo para que salga = {u:+.3f} K (R {R[b]:+.3f}); a ese umbral, celdas nulas con S >= umbral y R > 0: "
        f"{int((m & nulo).sum())}; sitios con celda nula: {sit_nulo} ({sit_nulo / r['area_nulo_km2'] * 1000:.2f} por 1.000 km²); "
        f"sitios en toda la grilla: {nl}")
