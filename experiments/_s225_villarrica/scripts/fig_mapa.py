# -*- coding: utf-8 -*-
"""S225 Villarrica: mapa para la lámina. Sentinel-2 L2A del 2026-11-27 (B12 2,2 µm, B11 1,6 µm, B8A 0,86 µm en rojo,
verde y azul: la lava caliente brilla en rojo-amarillo), con el círculo principal (0,41 km) sobre el lago de lava y el
círculo de 5 km de la cumbre. Panel derecho: acercamiento de 2 x 2 km con un píxel VIIRS 375 de referencia.
Sin título general, fondo blanco, 300 ppp. Uso: python -I fig_mapa.py <s2.npz> <escenas_swir.json> <salida.png>"""
import json, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
from pyproj import Transformer

z = np.load(sys.argv[1])
tr = Transformer.from_crs("EPSG:4326", "EPSG:32719", always_xy=True)
a, b, c, d, e, f = z["B12_transform"]
ny, nx = z["B12"].shape
ext = [c, c + a * nx, f + e * ny, f]


def estirar(x, lo, hi):
    return np.clip((x - lo) / (hi - lo), 0, 1)


def pct(x):
    return estirar(x, *np.nanpercentile(x, [2, 99.5]))


rgb = np.dstack([pct(z["B12"]), pct(z["B11"]), pct(z["B8A"])])   # números digitales de L2A, estirados 2 a 99,5 %
cx, cy = tr.transform(-71.93970, -39.42020)
vx, vy = tr.transform(-71.939876, -39.420227)
esc = [x for x in json.load(open(sys.argv[2], encoding="utf-8"))["escenas"] if x["fecha_utc"].startswith("2026-11-27T14:43")]
pix = [tr.transform(q[1], q[0]) for q in esc[0]["piso_a"]["pixeles"]] if esc else []

fig, ax = plt.subplots(1, 2, figsize=(11, 5.4), facecolor="white", gridspec_kw={"width_ratios": [1, 1]})
for k, (semi, a_) in enumerate(((6.5, ax[0]), (1.0, ax[1]))):
    a_.imshow(rgb, extent=ext, origin="upper", interpolation="nearest")
    a_.set_xlim(cx - semi * 1000, cx + semi * 1000)
    a_.set_ylim(cy - semi * 1000, cy + semi * 1000)
    a_.add_patch(Circle((cx, cy), 410, fill=False, ec="#00e5ff", lw=2.2 if k else 1.6))
    if k == 0:
        a_.add_patch(Circle((vx, vy), 5000, fill=False, ec="white", lw=1.6, ls="--"))
        a_.text(vx, vy + 5150, "Círculo de 5 km (cumbre)", color="white", ha="center", va="bottom", fontsize=10)
        a_.add_patch(Rectangle((cx - 1000, cy - 1000), 2000, 2000, fill=False, ec="yellow", lw=1))
        a_.plot([cx + 4300, cx + 6300], [cy - 6000, cy - 6000], color="white", lw=3)
        a_.text(cx + 5300, cy - 5850, "2 km", color="white", ha="center", va="bottom", fontsize=10)
    else:
        for x, y in pix:
            a_.add_patch(Rectangle((x - 10, y - 10), 20, 20, fill=False, ec="white", lw=0.8))
        a_.add_patch(Rectangle((cx + 450, cy - 900), 375, 375, fill=False, ec="#ffd54f", lw=1.6))
        a_.text(cx + 637, cy - 500, "un píxel\nVIIRS", color="#ffd54f", ha="center", va="bottom", fontsize=9)
        a_.text(cx, cy + 450, "Círculo de 0,41 km", color="#00e5ff", ha="center", va="bottom", fontsize=11)
        a_.text(cx - 950, cy - 950, "cuadros blancos: lava caliente vista por\nSentinel-2 (20 m) el 27 de noviembre",
                color="white", ha="left", va="bottom", fontsize=8.5)
        a_.plot([cx - 950, cx - 450], [cy + 880, cy + 880], color="white", lw=3)
        a_.text(cx - 700, cy + 900, "500 m", color="white", ha="center", va="bottom", fontsize=9)
    a_.set_xticks([])
    a_.set_yticks([])
fig.text(0.01, 0.01, "Sentinel-2, 27-nov-2026, bandas 2,2 / 1,6 / 0,86 µm", fontsize=8, color="0.3")
plt.tight_layout(rect=(0, 0.03, 1, 1))
plt.savefig(sys.argv[3], dpi=300, facecolor="white")
print("listo", sys.argv[3], len(pix), "píxeles SWIR")
