# -*- coding: utf-8 -*-
"""¿El parche se distingue del ruido en las bandas I? Mediana de I4, I5 e I4-I5 en un círculo de 1,5 km sobre el
centroide publicado, contra la misma mediana en 2000 círculos al azar de 1,5 km con centro entre 3 y 15 km (misma escena)."""
import sys, io, glob, os
import numpy as np, h5py
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
D = sys.argv[1]
LAT0, LON0 = -33.36829, -69.76188
cosl = np.cos(np.radians(LAT0))
rng = np.random.default_rng(20261220)
for sat, ts in (("j02", ("t0627078", "t0628337")), ("j01", ("t0541374",))):
    LA, LO, B4, B5 = [], [], [], []
    for t in ts:
        with h5py.File(glob.glob(os.path.join(D, "GITCO_%s_*_%s_*.h5" % (sat, t)))[0]) as h:
            g = h["All_Data/VIIRS-IMG-GEO-TC_All"]; la = g["Latitude"][()].ravel(); lo = g["Longitude"][()].ravel()
        bb = []
        for b in ("SVI04", "SVI05"):
            with h5py.File(glob.glob(os.path.join(D, "%s_%s_*_%s_*.h5" % (b, sat, t)))[0]) as h:
                k = [x for x in h["All_Data"]][0]
                raw = h["All_Data"][k]["BrightnessTemperature"][()].ravel().astype(float)
                fac = h["All_Data"][k]["BrightnessTemperatureFactors"][()]
            v = raw * fac[0] + fac[1]; v[raw >= 65528] = np.nan; bb.append(v)
        x = (lo - LON0) * 111.2 * cosl; y = (la - LAT0) * 111.2
        m = (np.hypot(x, y) < 20) & (la > -900)
        LA.append(y[m]); LO.append(x[m]); B4.append(bb[0][m]); B5.append(bb[1][m])
    y, x, i4, i5 = map(np.concatenate, (LA, LO, B4, B5))
    ok = np.isfinite(i4) & np.isfinite(i5); y, x, i4, i5 = y[ok], x[ok], i4[ok], i5[ok]; btd = i4 - i5
    def med(cx, cy):
        s = np.hypot(x - cx, y - cy) < 1.5
        return (np.median(i4[s]), np.median(i5[s]), np.median(btd[s]), s.sum()) if s.sum() >= 5 else None
    p = med(0, 0)
    az = []
    while len(az) < 2000:
        r = rng.uniform(3, 15); a = rng.uniform(0, 2 * np.pi)
        q = med(r * np.cos(a), r * np.sin(a))
        if q: az.append(q)
    az = np.array(az)
    print(sat, "parche: I4 %.2f I5 %.2f I4-I5 %.2f (n=%d)" % p)
    for j, nom in enumerate(("I4", "I5", "I4-I5")):
        print("   %s: fracción de círculos al azar con mediana >= la del parche: %.3f (percentiles 50/95 al azar %.2f / %.2f)" % (
            nom, np.mean(az[:, j] >= p[j]), np.percentile(az[:, j], 50), np.percentile(az[:, j], 95)))
