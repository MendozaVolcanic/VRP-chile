# Verificador: rango del maximo 3x3 de los controles frente a los maximos 3x3 de ventanas del nulo, y umbral justo por debajo del control.
import sys, numpy as np, importlib.util
from scipy import ndimage
volcan = sys.argv[1]; AQ = "D:/vrp-trabajo/temporales/s221/busqueda_ciega_v2"
spec = importlib.util.spec_from_file_location("mvc", "D:/vrp-trabajo/temporales/s220/senal_persistente/datos/mirova_v750_codigo.py")
mvc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mvc)
G = mvc.grilla_del_volcan(volcan, paso_m=375.0)
Z = np.load(f"{AQ}/ciega2_{volcan}_celdas.npz"); n = int(Z["n"]); S = Z["S"].reshape(n, n); R = Z["R"].reshape(n, n)
an = Z["analiz"].reshape(n, n); nulo = Z["nulo"].reshape(n, n); ag = Z["agua"].reshape(n, n)
Sm = np.where(an, S, -np.inf)
mx3 = ndimage.maximum_filter(Sm, size=3, mode="constant", cval=-np.inf)
# ventanas del nulo: centro nulo y las 9 celdas nulas
nul9 = ndimage.minimum_filter(nulo.astype(np.uint8), size=3, mode="constant", cval=0) > 0
v = mx3[nul9]; print(f"{volcan}: ventanas 3x3 totalmente en el nulo: {len(v)}; maximo 3x3 mediana {np.median(v):.3f}, p99 {np.quantile(v,.99):.3f}, p99.9 {np.quantile(v,.999):.3f}, max {v.max():.3f}")
Q = {"Lastarria": {"Campo1": (-25.1548, -68.5215), "CeldaSinFuente": (-25.160, -68.515)}, "Copahue": {"LasMaquinas": (-37.8344, -71.0842), "Termas": (-37.8205, -71.0977)}}[volcan]
import json
from scipy import ndimage as ndi
cand_dummy = None
for nm, q in Q.items():
    f, k = mvc.celda_de(G, *q); val = mx3[f, k]
    print(f"  {nm}: maximo 3x3 = {val:.3f}; ventanas del nulo con maximo 3x3 >= : {int((v >= val).sum())} de {len(v)} ({(v >= val).mean()*100:.3f} %)")
    # sitios en el nulo con S>t y R>0 para t justo bajo el control (K1,K2,K3)
    t = val - 1e-6
    c = an & (S > t) & (R > 0) & ~ag
    lab, nl = ndi.label(c, structure=np.ones((3, 3), int))
    nul = sum(1 for kk in range(1, nl + 1) if nulo[lab == kk].any())
    print(f"     umbral t justo bajo ese valor ({t:.4f}): celdas nulas candidatas {int((c & nulo).sum())}; sitios con celda nula {nul}; sitios totales {nl}")
