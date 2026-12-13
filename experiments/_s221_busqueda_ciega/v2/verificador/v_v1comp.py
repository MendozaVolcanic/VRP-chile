# Verificador: el estadistico del v1 (mX solo, umbral por el mismo metodo) en los 3x3 de los controles.
import numpy as np, json, importlib.util
from scipy.stats import norm
AQ = "D:/vrp-trabajo/temporales/s221/busqueda_ciega_v2"
spec = importlib.util.spec_from_file_location("mvc", "D:/vrp-trabajo/temporales/s220/senal_persistente/datos/mirova_v750_codigo.py")
mvc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mvc)
for v, Q in (("Lastarria", {"Campo1": (-25.1548, -68.5215)}), ("Copahue", {"LasMaquinas": (-37.8344, -71.0842), "Termas": (-37.8205, -71.0977)})):
    G = mvc.grilla_del_volcan(v, paso_m=375.0); Z = np.load(f"{AQ}/ciega2_{v}_celdas.npz"); n = int(Z["n"]); MX = Z["MX"]; nul = Z["nulo"]
    x = MX[nul]; med = np.median(x); mad = np.median(np.abs(x - med)); T1 = med + norm.ppf(1 - 0.1 / len(x)) * 1.4826 * mad
    print(f"{v}: umbral v1 (mX) {T1:.4f}; max mX nulo {x.max():.3f}; celdas nulas con mX>T1: {int((x > T1).sum())}")
    for nm, q in Q.items():
        f, k = mvc.celda_de(G, *q); vec = np.array([(f + a) * n + (k + b) for a in (-1, 0, 1) for b in (-1, 0, 1)])
        print(f"   {nm}: mX max en el 3x3 = {np.nanmax(MX[vec]):.3f} -> {'SALE' if np.nanmax(MX[vec]) > T1 else 'no sale'} con el estadistico del v1; nulas con mX >= ese valor: {int((x >= np.nanmax(MX[vec])).sum())}")
