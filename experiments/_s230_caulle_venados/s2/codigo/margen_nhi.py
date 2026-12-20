# -*- coding: utf-8 -*-
"""S230: ¿qué tan lejos del umbral quedó cada zona? Con 0 píxeles NHI en las 339 escenas, un cero exacto se revisa: por
escena despejada y zona, el máximo de NHI_SWIR y de NHI_SWNIR (umbral de ambos: > 0) y la fracción de píxeles válidos.
Si una zona estuviera cerca de 0 en NHI_SWIR, poco calor bastaría para marcarla; si queda muy negativa, no.
Uso: python -I margen_nhi.py <carpeta recortes> <zonas.csv> <salida.txt>"""
import csv, io, math, os, sys
import numpy as np
from pyproj import Transformer
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "scripts"))
import comun as C  # noqa: E402
REC, ZCSV, SAL = sys.argv[1:4]
out = io.open(SAL, "w", encoding="utf-8")
def log(*a):
    print(*a, flush=True); print(*a, file=out, flush=True)
desp = {}
for r in csv.DictReader(open(ZCSV, encoding="utf-8")):
    if r["tipo"] == "zona" and r["despejada"] == "True":
        desp.setdefault(r["escena"], set()).add(r["disco"])
log(f"escenas con al menos una zona despejada: {len(desp)}")
acc = {a[0]: {"swir": [], "swnir": [], "frac_valido": []} for a in C.AREAS}
for esc, zs in sorted(desp.items()):
    d = np.load(os.path.join(REC, esc + ".npz"))
    t = d["transform"]; h, w = d["clase"].shape
    cols, rows = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    lon, lat = Transformer.from_crs(str(d["crs"]), "EPSG:4326", always_xy=True).transform(t[0] + cols * t[1], t[3] + rows * t[5])
    L800, L1600, L2200 = d["rad800"], d["rad1600"], d["rad2200"]
    with np.errstate(invalid="ignore", divide="ignore"):
        sw = (L2200 - L1600) / (L2200 + L1600)
        sn = (L1600 - L800) / (L1600 + L800)
    for a in C.AREAS:
        if a[0] not in zs:
            continue
        m = C.dist(lat, lon, a[2], a[3]) <= a[4]
        # sólo píxeles que pasan la prueba de radiancia común a las dos clases (b2200 > 2): en sombra profunda
        # DN + offset < 0 da radiancia negativa y un índice normalizado fuera de [-1, 1] que el NHI nunca marca.
        mm = m & (L2200 > 2)
        acc[a[0]]["swir"].append(float(np.nanmax(sw[mm])) if mm.any() else np.nan)
        acc[a[0]]["swnir"].append(float(np.nanmax(sn[mm])) if mm.any() else np.nan)
        acc[a[0]]["frac_valido"].append(float(d["valido"][m].mean()))
for k, v in acc.items():
    s, n = np.array(v["swir"]), np.array(v["swnir"])
    s, n = s[np.isfinite(s)], n[np.isfinite(n)]
    log(f"{k:10s}: {s.size} escenas despejadas; máximo de NHI_SWIR en la zona: mediana {np.median(s):+.3f}, mayor {s.max():+.3f}; "
        f"máximo de NHI_SWNIR: mediana {np.median(n):+.3f}, mayor {n.max():+.3f}; píxeles válidos {100 * np.mean(v['frac_valido']):.1f} %")
