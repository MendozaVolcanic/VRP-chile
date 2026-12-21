# -*- coding: utf-8 -*-
"""Códigos crudos (relleno) de I4 e I5 alrededor del parche de Tupungatito 2026-07-31, NOAA-21 y NOAA-20."""
import sys, io, glob, os, collections
import numpy as np, h5py
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
D = sys.argv[1]
LAT0, LON0 = -33.36829, -69.76188
for sat, ts in (("j02", ("t0627078", "t0628337")), ("j01", ("t0541374",))):
    for t in ts:
        g = glob.glob(os.path.join(D, "GITCO_%s_*_%s_*.h5" % (sat, t)))[0]
        with h5py.File(g) as h:
            gg = h["All_Data/VIIRS-IMG-GEO-TC_All"]; la = gg["Latitude"][()]; lo = gg["Longitude"][()]
            sz = gg["SatelliteZenithAngle"][()]
        d = np.hypot((la - LAT0) * 111.2, (lo - LON0) * 111.2 * np.cos(np.radians(LAT0)))
        m = (d < 4) & (la > -900)
        if not m.any():
            print(sat, t, "sin píxeles a < 4 km"); continue
        for b in ("SVI04", "SVI05"):
            f = glob.glob(os.path.join(D, "%s_%s_*_%s_*.h5" % (b, sat, t)))[0]
            with h5py.File(f) as h:
                k = [x for x in h["All_Data"]][0]
                raw = h["All_Data"][k]["BrightnessTemperature"][()]
                qf = h["All_Data"][k].get("QF1_VIIRSIBANDSDR")
                qf = None if qf is None else qf[()]
            v = raw[m]
            c = collections.Counter(int(x) for x in v if x >= 65528)
            print(sat, t, b, "píxeles a < 4 km:", m.sum(), "| con relleno:", sum(c.values()), dict(c),
                  "| cenit satélite med %.1f" % np.median(sz[m]),
                  "| QF1 no cero:", None if qf is None else int((qf[m] != 0).sum()),
                  "valores QF1:", None if qf is None else dict(collections.Counter(int(x) for x in qf[m] if x != 0)))
        # filas (scan) y columnas de los píxeles con relleno
        rows, cols = np.where(m)
        print("   filas", rows.min(), rows.max(), "columnas", cols.min(), cols.max(), "de", la.shape)
