# -*- coding: utf-8 -*-
"""S223 SAA: figura para lámina (PNG 300 ppp, fondo blanco). Todas las cifras salen de los JSON de c6, c10, c11.

A: un destello en el dato crudo (I4, I5 y M13 alrededor del píxel; Guallatiri y Parinacota, NOAA-20, 2026-09-29 05:12
   UTC, la misma pasada que la vía publicó como 4,3 y 4,1 MW en las dos grillas).
B: cociente r = M13 observado / M13 mínimo que el calor real le entregaría (c10). Calor persistente (a 1 km o menos del
   cráter y con alerta en otra pasada de la noche) contra alertas de un píxel en lugar único.
C: destellos (definición conservadora de c15) por 1000 pasadas nocturnas VIIRS 375 según la latitud del volcán (censo
   de la ventana NODD; pasadas de c11).
Uso: python -I c9_figura.py <carpeta ruido_saa>
"""
import io, json, os, sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
B = sys.argv[1]
X = json.load(open(os.path.join(B, "censo_clasificado.json"), encoding="utf-8"))
Q = json.load(open(os.path.join(B, "cuantificacion.json"), encoding="utf-8"))
EJ = "P_Guallatiri_NOAA20_2026-09-29T0512"

plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans"})
fig = plt.figure(figsize=(14, 5.0), facecolor="white")
gs = GridSpec(2, 6, figure=fig, width_ratios=[1, 1, 1, 0.12, 2.1, 2.1], height_ratios=[1, 0.08], wspace=0.45)

# A
z = np.load(os.path.join(B, "censo", "crudo", EJ + ".npz"))
fila = [x for x in X if x["id"] == EJ][0]
i, j = fila["i"], fila["j"]
f0, c0 = int(z["f0"]), int(z["c0"])
mi, mj = (f0 + i) // 2 - f0 // 2, (c0 + j) // 2 - c0 // 2
paneles = [("I4 (3,7 µm, 375 m)", z["I04_bt"][i - 4:i + 5, j - 4:j + 5]),
           ("I5 (11 µm, 375 m)", z["I05_bt"][i - 4:i + 5, j - 4:j + 5]),
           ("M13 (4,0 µm, 750 m)", z["M13_bt"][mi - 2:mi + 3, mj - 2:mj + 3])]
for k, (tit, A) in enumerate(paneles):
    ax = fig.add_subplot(gs[0, k])
    fondo = np.nanmedian(A)
    im = ax.imshow(A - fondo, cmap="inferno", vmin=-3, vmax=50, interpolation="nearest")
    ax.set_title(tit, fontsize=8)
    ax.set_xticks([]); ax.set_yticks([])
    ax.text(0.03, 0.03, f"máx. +{np.nanmax(A) - fondo:.0f} K", transform=ax.transAxes, color="white", fontsize=7.5)
    if k == 0:
        ax.text(0, -0.32, "A. Un destello en el dato crudo", transform=ax.transAxes, fontsize=10, ha="left", va="top")
        ax.text(0, -0.45, "Guallatiri, NOAA-20, 2026-09-29 05:12 UTC", transform=ax.transAxes, fontsize=7.5, ha="left", va="top")
        ax.text(0, -0.56, "publicado como 4,3 MW (y 4,1 MW en Parinacota)", transform=ax.transAxes, fontsize=7.5, ha="left", va="top")
cax = fig.add_subplot(gs[1, 0:3])
cb = fig.colorbar(im, cax=cax, orientation="horizontal")
cb.set_label("diferencia con la mediana del recuadro (K)", fontsize=7.5)
cb.ax.tick_params(labelsize=7)

# B
ax = fig.add_subplot(gs[:, 4])
pers = [x["r"] for x in X if x.get("r") is not None and x["dist_final_km"] <= 1 and x["n_vec_alerta"] >= 1]
unico = [x["r"] for x in X if x.get("r") is not None and x["id"].startswith("U_")]
grupos = [(pers, "calor persistente\n(≤ 1 km del cráter,\nse repite esa noche)", "#b2182b"),
          (unico, "1 píxel aislado,\nlugar que\nno se repite", "#2166ac")]
rng = np.random.default_rng(3)
for p, (xs, lab, c) in enumerate(grupos):
    xs = np.clip(np.array(xs), -1.5, 5)
    ax.scatter(p + rng.uniform(-0.28, 0.28, len(xs)), xs, s=10, color=c, alpha=0.6, lw=0)
    ax.text(p, 5.3, f"n={len(xs)}\nbajo 0,3: {100 * np.mean(xs < 0.3):.0f} %", ha="center", fontsize=7.5, va="bottom")
ax.axhline(0.3, color="k", ls="--", lw=1)
ax.axhline(1.0, color="#777777", ls=":", lw=1)
ax.text(1.36, 0.36, "0,3", fontsize=8)
ax.text(1.36, 1.06, "1 = calor", fontsize=7, color="#555555")
ax.set_xticks([0, 1]); ax.set_xticklabels([g[1] for g in grupos], fontsize=7.5)
ax.set_xlim(-0.6, 1.75); ax.set_ylim(-1.6, 6.4)
ax.set_ylabel("M13 observado / M13 mínimo si fuera calor")
ax.set_title("B. ¿Le llega al M13 lo que daría el calor?", loc="left", fontsize=10)
ax.grid(alpha=0.3, axis="y")

# C
ax = fig.add_subplot(gs[:, 5])
# Tasa con la definición conservadora (c15: salto de I4 >= 15 K, máximo local, dT5 < 1 K, r < 0,3), por alerta
def cons(x):
    return (x.get("r") is not None and x["dT4"] >= 15 and x["dT4min"] > 0 and x.get("dT5") is not None
            and x["dT5"] < 1 and x["r"] < 0.3)
nc = {}
for x in X:
    if cons(x):
        nc[x["id"].split("_")[1]] = nc.get(x["id"].split("_")[1], 0) + 1
F = [dict(f, tasa_1000=1000 * nc.get(f["vol"], 0) / f["pasadas"]) for f in Q["por_volcan"]]
g11 = set(x["vol"] for x in X if x["grupo"] == "11")
for grupo, c, lab in (("32", "#999999", "otros 32 volcanes (sombra)"), ("11", "#d6604d", "11 volcanes del NRT")):
    xs = [f for f in F if (f["vol"] in g11) == (grupo == "11")]
    ax.scatter([f["tasa_1000"] for f in xs], [f["lat"] for f in xs], s=26, color=c, label=lab, zorder=3)
for f in F:
    if f["vol"] in g11:
        ax.text(f["tasa_1000"] + 2, f["lat"], f["vol"].replace("PuyehueCordonCaulle", "Cordón Caulle")
                .replace("NevadosDeChillan", "N. de Chillán").replace("PlanchonPeteroa", "Planchón-Peteroa"), fontsize=6.5, va="center")
ax.set_xlabel("destellos seguros por 1000 pasadas nocturnas\n(15-sep a 13-dic de 2026)")
ax.set_ylabel("latitud del volcán (°)")
ax.set_title("C. Dónde: más hacia el norte", loc="left", fontsize=10)
ax.legend(fontsize=7.5, frameon=False, loc="lower right")
ax.grid(alpha=0.3)
ax.set_xlim(-3, max(f["tasa_1000"] for f in F) * 1.3)
fig.subplots_adjust(left=0.03, right=0.985, top=0.9, bottom=0.2)
out = os.path.join(B, "figura_saa.png")
fig.savefig(out, dpi=300, facecolor="white")
print(out)
