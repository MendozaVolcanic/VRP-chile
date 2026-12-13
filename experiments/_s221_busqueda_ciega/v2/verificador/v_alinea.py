# Verificador: alineacion DEM-BT. Correlacion entre la BT5 media por celda y la altura, desplazando la altura (di, dj) celdas.
import sys, numpy as np
volcan = sys.argv[1]; AQ = "D:/vrp-trabajo/temporales/s221/busqueda_ciega_v2"; SCR = "C:/Users/nmend/AppData/Local/Temp/claude/s/251642858234/scratchpad/cache"
C = np.load(f"{SCR}/cache_{volcan}.npz"); B5 = C["B5"]; B4 = C["B4"]; n = B5.shape[1]
M5 = np.nanmean(B5, axis=0); E = np.load(f"{AQ}/dem_{volcan}.npz")["elev"]
cob = np.isfinite(B5).mean(axis=0); print(volcan, "cobertura por celda (fraccion de pasadas con dato): min %.2f, mediana %.2f, celdas con <50 %%: %d" % (cob.min(), np.median(cob), int((cob < .5).sum())))
fcob = np.isfinite(B5.reshape(B5.shape[0], -1)).mean(axis=1); print("  cobertura por pasada (fraccion de celdas con dato): min %.2f, p5 %.2f, mediana %.2f; pasadas con <90 %% de la grilla: %d de %d" % (fcob.min(), np.quantile(fcob, .05), np.median(fcob), int((fcob < .9).sum()), len(fcob)))
m = np.isfinite(M5) & np.isfinite(E)
def corr(di, dj):
    a = M5[max(0, di):n + min(0, di), max(0, dj):n + min(0, dj)]; b = E[max(0, -di):n + min(0, -di), max(0, -dj):n + min(0, -dj)]
    k = np.isfinite(a) & np.isfinite(b); return np.corrcoef(a[k], b[k])[0, 1]
print("  correlacion BT5 media con altura (sin desplazar):", round(corr(0, 0), 4))
res = {(di, dj): corr(di, dj) for di in range(-3, 4) for dj in range(-3, 4)}
mejor = min(res, key=res.get); print("  desplazamiento (filas, cols) con correlacion mas negativa:", mejor, round(res[mejor], 4), "| vecinos:", {k: round(v, 4) for k, v in res.items() if k in [(0, 1), (1, 0), (0, -1), (-1, 0), (2, 0), (0, 2)]})
# pendiente BT5 contra altura (lapse rate K por 100 m)
k = np.isfinite(M5) & np.isfinite(E); p = np.polyfit(E[k], M5[k], 1); print("  pendiente BT5 vs altura: %.2f K por 100 m (esperable ~ -0.5 a -1.0 de noche con inversion variable)" % (p[0] * 100))
# BT5 media de un par de celdas conocidas
