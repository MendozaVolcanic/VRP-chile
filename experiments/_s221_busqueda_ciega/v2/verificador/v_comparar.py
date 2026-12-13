# Verificador: compara mi recalculo completo (v_recalc_*.npz) con celdas.npz del autor; T, candidatas y sitios desde MI S.
import sys, json, numpy as np, importlib.util
from scipy import ndimage
from scipy.stats import norm
volcan = sys.argv[1]; AQ = "D:/vrp-trabajo/temporales/s221/busqueda_ciega_v2"
spec = importlib.util.spec_from_file_location("mvc", "D:/vrp-trabajo/temporales/s220/senal_persistente/datos/mirova_v750_codigo.py")
mvc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mvc)
G = mvc.grilla_del_volcan(volcan, paso_m=375.0)
A = np.load(f"{AQ}/ciega2_{volcan}_celdas.npz"); V = np.load(f"{AQ}/verificador/v_recalc_{volcan}.npz"); M = np.load(f"{AQ}/verificador/v_masks_{volcan}.npz")
n = int(A["n"]); J = json.load(open(f"{AQ}/ciega2_{volcan}_resumen.json"))
mapa = [("S", "S"), ("R", "R"), ("M4", "M4"), ("M5", "M5"), ("MX", "MX"), ("MXb", "MXb"), ("MXa", "MXa")]
ok = A["analiz"] & V["analiz"]
mismo = (M["nctrl"] == A["nctrl"]) & (M["nctrl"] < 300) & (M["nctrl"] > 0)   # sin submuestra y mismo conteo de controles
print(f"{volcan}: analizables autor {int(A['analiz'].sum())}, propio {int(V['analiz'].sum())}, difieren {int((A['analiz'] != V['analiz']).sum())}")
print("nval: celdas con nval distinto:", int((A["nval"] != V["nval"]).sum()), " nbaja distinto:", int((A["nbaja"] != V["nb"]).sum()), " nalta distinto:", int((A["nalta"] != V["na"]).sum()))
for etiqueta, mk in (("todas las analizables", ok), ("sin submuestra y mismo numero de controles", ok & mismo), ("con submuestra (300 controles)", ok & (A["nctrl"] == 300))):
    print(f" [{etiqueta}] {int(mk.sum())} celdas:")
    for a, b in mapa:
        d = np.abs(A[a][mk] - V[b][mk]); d = d[np.isfinite(d)]
        print(f"     {a:3s}: dif abs max {d.max():.5f}  p99 {np.quantile(d, .99):.5f}  mediana {np.median(d):.6f}  (el autor redondea a float32; n={d.size})")
# muestra aleatoria de 300 celdas del nulo (semilla propia)
rng = np.random.default_rng(20261213); nul = np.flatnonzero(A["nulo"] & ok); muestra = rng.choice(nul, 300, replace=False)
print(" muestra aleatoria de 300 celdas del nulo (semilla 20261213):")
for a, b in mapa[:2] + mapa[2:5]:
    d = np.abs(A[a][muestra] - V[b][muestra]); print(f"     {a:3s}: dif abs max {d.max():.5f} mediana {np.median(d):.6f}")
# T y conteos con MI S
nulo = V["analiz"] & M["nulogeo"] & ~M["AG"]
v = V["S"][nulo]; med = np.median(v); mad = np.median(np.abs(v - med)); z = norm.ppf(1 - 0.1 / len(v)); T = med + z * 1.4826 * mad
print(f" MI nulo {int(nulo.sum())} (autor {J['n_nulo']}); mediana {med:.4f} (autor {J['mediana_S_nulo']:.4f}); MAD {mad:.4f} ({J['mad_S_nulo']:.4f}); T {T:.4f} (autor {J['umbral_T']:.4f}); max S nulo {v.max():.4f} ({J['max_S_nulo']:.4f})")
cand = V["analiz"] & (V["S"] > T) & (V["R"] > 0) & ~M["AG"]
lab, nl = ndimage.label(cand.reshape(n, n), structure=np.ones((3, 3), int))
print(f" MIS candidatas {int(cand.sum())} (autor {J['n_candidatas']}); sitios {nl} (autor {J['n_sitios']}); sitios con celda nula {sum(1 for k in range(1, nl + 1) if nulo[lab.ravel() == k].any())}")
# controles con mi S
Q = {"Lastarria": {"Campo1": (-25.1548, -68.5215)}, "Copahue": {"LasMaquinas": (-37.8344, -71.0842), "Termas": (-37.8205, -71.0977)}}[volcan]
for nm, q in Q.items():
    f, k = mvc.celda_de(G, *q); c0 = f * n + k; vec = np.array([(f + a) * n + (k + b) for a in (-1, 0, 1) for b in (-1, 0, 1)])
    print(f"  {nm} ({f},{k}): MI punto S {V['S'][c0]:.3f} R {V['R'][c0]:.3f} m4 {V['M4'][c0]:.3f} m5 {V['M5'][c0]:.3f} mX {V['MX'][c0]:.3f} nval {V['nval'][c0]} | autor S {A['S'][c0]:.3f} R {A['R'][c0]:.3f} m4 {A['M4'][c0]:.3f} m5 {A['M5'][c0]:.3f} mX {A['MX'][c0]:.3f} | MI max S 3x3 {np.nanmax(V['S'][vec]):.3f} (autor {np.nanmax(A['S'][vec]):.3f}); MI candidata en 3x3: {bool(cand[vec].any())}; MI nulas con S>= max3x3: {int((v >= np.nanmax(V['S'][vec])).sum())}")
    print("     diferencias 3x3 |S propio - S autor|: max", float(np.nanmax(np.abs(V['S'][vec] - A['S'][vec]))))
