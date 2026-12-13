# Verificador: recalculo completo e independiente del apilado (todas las celdas) desde el cache de pasadas remuestreadas
# y los conjuntos de controles propios (v_masks.py). Compara con celdas.npz del autor.
import sys, pickle, time, json
import numpy as np
from scipy import ndimage
from scipy.stats import norm
volcan = sys.argv[1]; SCR = "C:/Users/nmend/AppData/Local/Temp/claude/s/251642858234/scratchpad/cache"
AQ = "D:/vrp-trabajo/temporales/s221/busqueda_ciega_v2"
C = np.load(f"{SCR}/cache_{volcan}.npz"); B4, B5, ZE = C["B4"], C["B5"], C["ZE"]
NP, n, _ = B4.shape; N = n * n
B4 = B4.reshape(NP, N); B5 = B5.reshape(NP, N); ZE = ZE.reshape(NP, N); plat = C["plat"]
sets = pickle.load(open(f"{AQ}/verificador/v_ctrlsets_{volcan}.pkl", "rb"))
M = np.load(f"{AQ}/verificador/v_masks_{volcan}.npz"); Z = np.load(f"{AQ}/ciega2_{volcan}_celdas.npz")
S_ = np.full(N, np.nan); R_ = S_.copy(); M4_ = S_.copy(); M5_ = S_.copy(); MX_ = S_.copy(); MXb_ = S_.copy(); MXa_ = S_.copy()
nval_ = np.zeros(N, int); nb_ = np.zeros(N, int); na_ = np.zeros(N, int)
X = B4 - B5
t0 = time.time()
for k, (c, ci) in enumerate(sets.items()):
    v5 = B5[:, ci]; v4 = B4[:, ci]
    fin = np.isfinite(v5)
    with np.errstate(all="ignore"):
        med5 = np.nanmedian(np.where(fin, v5, np.nan), axis=1)
        ok = fin & (v5 >= med5[:, None] - 8.0)
        nfin = fin.sum(1); frac = ok.sum(1) / np.maximum(nfin, 1)
        b4, b5 = B4[:, c], B5[:, c]
        valida = np.isfinite(b4) & np.isfinite(b5) & (b5 >= med5 - 8.0) & (frac >= 0.5) & (nfin >= 10)
        m4 = np.nanmedian(np.where(ok, v4, np.nan), axis=1); m5 = np.nanmedian(np.where(ok, v5, np.nan), axis=1)
        mx = np.nanmedian(np.where(ok, X[:, ci], np.nan), axis=1)
    d4 = (b4 - m4)[valida]; d5 = (b5 - m5)[valida]; dx = (X[:, c] - mx)[valida]; z = ZE[valida, c]
    nval_[c] = valida.sum()
    if nval_[c] == 0: continue
    lo = z <= 40.0; hi = z > 40.0
    nb_[c], na_[c] = lo.sum(), hi.sum()
    M4_[c], M5_[c], MX_[c] = d4.mean(), d5.mean(), dx.mean()
    if lo.any(): MXb_[c] = dx[lo].mean()
    if hi.any(): MXa_[c] = dx[hi].mean()
    if k % 3000 == 0: print(k, len(sets), round(time.time() - t0), flush=True)
S_ = np.minimum(MX_, M5_); R_ = MXb_ - MXa_
analiz = (M["nivel"] > 0) & (nval_ >= 60) & (nb_ >= 20) & (na_ >= 20)
np.savez_compressed(f"{AQ}/verificador/v_recalc_{volcan}.npz", S=S_, R=R_, M4=M4_, M5=M5_, MX=MX_, MXb=MXb_, MXa=MXa_, nval=nval_, nb=nb_, na=na_, analiz=analiz)
print("FIN recalculo", round(time.time() - t0), "s")
