"""Relieve Copernicus GLO-30 (AWS, abierto) y controles. No lee ninguna imagen del volcán."""
from comun import *
import math
for i in IDS:
    f = TMP / f"dem_{i}.npz"
    if not f.exists():
        z = np.full((LADO, LADO), np.nan); la, lo = AREAS[i]["lat"], AREAS[i]["lon"]
        for a in {math.floor(la + d) for d in (-.08, .08)}:
            for o in {math.floor(lo + d) for d in (-.1, .1)}:
                n = f"Copernicus_DSM_COG_10_S{-a:02d}_00_W{-o:03d}_00_DEM"
                q = leer(f"/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif", i, "bilinear", -9999).astype(float)
                z = np.where((q > 0) & np.isnan(z), q, z)
        np.savez_compressed(f, z=z)
    g = geometria(i)
    print(i, "huecos", int(np.isnan(g.z).sum()), "cráter: altura", round(g.z[g.crater].mean()), "pendiente", round(g.pend[g.crater].mean(), 1), "píxeles", int(g.crater.sum()))
    for (x, y), k in zip(g.controles, g.discos):
        print("   control a %4d m, altura %d, pendiente %.1f" % (math.hypot(x - g.cx, y - g.cy), g.z[k].mean(), g.pend[k].mean()))
