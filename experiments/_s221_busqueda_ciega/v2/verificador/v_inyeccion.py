# Verificador: pregunta "si el metodo funcionara, podria esta prueba dar exito". Inyecta una senal sintetica conocida en una celda del nulo
# (offset constante o con dilucion por cenit) en todas las pasadas y mide S, R con el mismo estadistico; compara con el T del autor.
import sys, pickle, json
import numpy as np
volcan = sys.argv[1]; SCR = "C:/Users/nmend/AppData/Local/Temp/claude/s/251642858234/scratchpad/cache"; AQ = "D:/vrp-trabajo/temporales/s221/busqueda_ciega_v2"
C = np.load(f"{SCR}/cache_{volcan}.npz"); B4, B5, ZE = C["B4"], C["B5"], C["ZE"]
NP, n, _ = B4.shape; N = n * n; B4 = B4.reshape(NP, N); B5 = B5.reshape(NP, N); ZE = ZE.reshape(NP, N)
sets = pickle.load(open(f"{AQ}/verificador/v_ctrlsets_{volcan}.pkl", "rb")); Z = np.load(f"{AQ}/ciega2_{volcan}_celdas.npz")
T = json.load(open(f"{AQ}/ciega2_{volcan}_resumen.json"))["umbral_T"]
X = B4 - B5
def estadistico(c, b4, b5):
    ci = sets[c]; v5 = B5[:, ci]; v4 = B4[:, ci]; fin = np.isfinite(v5)
    with np.errstate(all="ignore"):
        med5 = np.nanmedian(np.where(fin, v5, np.nan), axis=1); ok = fin & (v5 >= med5[:, None] - 8.0)
        frac = ok.sum(1) / np.maximum(fin.sum(1), 1)
        val = np.isfinite(b4) & np.isfinite(b5) & (b5 >= med5 - 8.0) & (frac >= 0.5) & (fin.sum(1) >= 10)
        m4 = np.nanmedian(np.where(ok, v4, np.nan), axis=1); m5 = np.nanmedian(np.where(ok, v5, np.nan), axis=1); mx = np.nanmedian(np.where(ok, X[:, ci], np.nan), axis=1)
    d5 = (b5 - m5)[val]; dx = ((b4 - b5) - mx)[val]; d4 = (b4 - m4)[val]; z = ZE[val, c]
    lo, hi = z <= 40, z > 40
    return min(dx.mean(), d5.mean()), dx[lo].mean() - dx[hi].mean(), d4.mean(), d5.mean(), dx.mean()
rng = np.random.default_rng(11)
cand = [c for c in np.flatnonzero(Z["nulo"]) if Z["nivel"][c] == 1 and Z["nval"][c] >= 380 and Z["nbaja"][c] >= 100]
cells = list(rng.choice(cand, 4, replace=False))
print(f"{volcan}: T del autor = {T:.3f} K. Celdas del nulo elegidas (semilla 11):", [(int(c // n), int(c % n)) for c in cells])
combos = [(0, 0, "cero"), (2.0, 1.3, "como Campo1 (m4 2.0, m5 1.3)"), (3, 1.5, "I04+3, I05+1.5"), (4, 2, ""), (5, 2.5, ""), (6, 3, ""), (8, 4, ""), (10, 5, ""), (4, 4, "parejo (mX=0)")]
for c in cells:
    print(f" celda ({c//n},{c%n}) S del autor {Z['S'][c]:+.3f}")
    for d4, d5, txt in combos:
        # offset constante
        s, r, m4, m5, mx = estadistico(c, B4[:, c] + d4, B5[:, c] + d5)
        # con dilucion: x1.25 con cenit<=40 y x0.75 con cenit>40 (el foco chico pesa menos en el pixel grande)
        f = np.where(ZE[:, c] <= 40, 1.25, 0.75)
        s2, r2, *_ = estadistico(c, B4[:, c] + d4 * f, B5[:, c] + d5 * f)
        print(f"   d4 {d4:4.1f} d5 {d5:3.1f} ({txt:28s}) constante: S {s:+.3f} R {r:+.3f} candidata {bool(s > T and r > 0)} | con dilucion: S {s2:+.3f} R {r2:+.3f} candidata {bool(s2 > T and r2 > 0)}")
