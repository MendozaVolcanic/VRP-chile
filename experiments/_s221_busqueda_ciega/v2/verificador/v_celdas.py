# Verificador: desde celdas.npz del autor recalcula T, candidatas, sitios, rangos de controles y barrido de umbral.
import sys, json, math, importlib.util
import numpy as np
from scipy import ndimage
from scipy.stats import norm
volcan = sys.argv[1]; AQ = "D:/vrp-trabajo/temporales/s221/busqueda_ciega_v2"
spec = importlib.util.spec_from_file_location("mvc", "D:/vrp-trabajo/temporales/s220/senal_persistente/datos/mirova_v750_codigo.py")
mvc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mvc)
G = mvc.grilla_del_volcan(volcan, paso_m=375.0)
Z = np.load(f"{AQ}/ciega2_{volcan}_celdas.npz"); J = json.load(open(f"{AQ}/ciega2_{volcan}_resumen.json", encoding="utf-8"))
n = int(Z["n"]); S, R, an, nulo, prueba, ag = Z["S"], Z["R"], Z["analiz"], Z["nulo"], Z["prueba"], Z["agua"]
v = S[nulo]; med = np.median(v); mad = np.median(np.abs(v - med)); z = norm.ppf(1 - 0.1 / len(v)); T = med + z * 1.4826 * mad
print(f"N nulo {len(v)}; mediana {med:.4f}; MAD {mad:.4f}; z {z:.4f}; T {T:.4f}  | autor T {J['umbral_T']:.4f} med {J['mediana_S_nulo']:.4f} MAD {J['mad_S_nulo']:.4f} z {J['z']:.4f}")
print(f"max S nulo {v.max():.4f} (autor {J['max_S_nulo']:.4f}); max S todas las analizables {np.nanmax(S[an]):.4f}; max S region de prueba {np.nanmax(S[prueba]):.4f}; max S celdas con agua {np.nanmax(S[an & ag]):.4f}")
cand = an & (S > T) & (R > 0) & ~ag
print("candidatas propias", int(cand.sum()), "autor", J["n_candidatas"], "| celdas analizables con S>T (sin R, incl. agua):", int((an & (S > T)).sum()))
print("T como cuantil del nulo:", float((v < T).mean()), " | S del nulo: cuantiles 50, 90, 99, 99.9, 99.99, max:", [round(float(np.quantile(v, q)), 3) for q in (.5, .9, .99, .999, .9999, 1)])
sig = 1.4826 * mad
print("   cuantiles de una normal(med, 1.4826 MAD) en los mismos niveles:", [round(float(med + norm.ppf(q) * sig), 3) for q in (.5, .9, .99, .999, .9999)], "esperado del maximo con N celdas:", round(float(med + norm.ppf(1 - 1 / len(v)) * sig), 3))
print("   asimetria del nulo (cola alta vs baja): p0.1% y p99.9% respecto de la mediana:", round(float(np.quantile(v, .001) - med), 3), round(float(np.quantile(v, .999) - med), 3))
# barrido de umbral: celdas nulas y sitios nulos con S>t y R>0
def sitios_nulo(t, pedirR=True):
    c = an & (S > t) & ~ag
    if pedirR: c &= (R > 0)
    lab, nl = ndimage.label(c.reshape(n, n), structure=np.ones((3, 3), int)); lab = lab.ravel()
    nul = sum(1 for k in range(1, nl + 1) if nulo[lab == k].any())
    return int((c & nulo).sum()), nul, nl
print("barrido de umbral (celdas nulas, sitios con celda nula, sitios totales), con K1 y K2:")
for t in sorted(set([round(T, 3), 1.0, 0.8, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.0] + [round(float(np.quantile(v, q)), 3) for q in (.999, .9999)])):
    print(f"   t={t:6.3f}: {sitios_nulo(t)}")
# controles: rango y posicion
print("controles (3x3):")
def cuenta_ctrl(nom, q):
    f, k = mvc.celda_de(G, *q); vec = [(f + a) * n + (k + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
    c0 = f * n + k; vs = np.array(vec)
    mejor = vs[np.argmax(S[vs])]
    print(f"   {nom}: celda ({f},{k}) nivel {int(Z['nivel'][c0])} ncontroles {int(Z['nctrl'][c0])} nvalidas {int(Z['nval'][c0])}; punto S={S[c0]:.3f} R={R[c0]:.3f} m4={Z['M4'][c0]:.3f} m5={Z['M5'][c0]:.3f} mX={Z['MX'][c0]:.3f} | 3x3 max S={S[mejor]:.3f} en ({mejor//n},{mejor%n}) R={R[mejor]:.3f} | #nulas con S>= punto: {int((v >= S[c0]).sum())}, >= mejor3x3: {int((v >= S[mejor]).sum())} | candidata en 3x3: {bool(cand[vs].any())}")
    print("      S 3x3:", np.round(S[vs].reshape(3, 3), 2).tolist(), " R 3x3:", np.round(R[vs].reshape(3, 3), 2).tolist())
Q = {"Lastarria": {"Campo1": (-25.1548, -68.5215), "CeldaSinFuente": (-25.160, -68.515), "Crater": (-25.168, -68.507)},
     "Copahue": {"LasMaquinas": (-37.8344, -71.0842), "Termas": (-37.8205, -71.0977), "Maquinitas": (-37.8195, -71.0888), "Anfiteatro": (-37.8183, -71.1142), "Crater": (-37.856, -71.183)}}[volcan]
for nm, q in Q.items(): cuenta_ctrl(nm, q)
# densidad y falsos esperados
print("area nulo", len(v) * 0.375 ** 2, "area prueba", int(prueba.sum()) * 0.375 ** 2)
