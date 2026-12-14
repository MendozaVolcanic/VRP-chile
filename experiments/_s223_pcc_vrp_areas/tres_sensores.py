# -*- coding: utf-8 -*-
"""S223: figura que junta los tres sensores (VIIRS 375, VIIRS 750, MODIS) por área y por noche, medida total.
Cada sensor con su piso de ruido (P95 de sus controles); MODIS no se dibuja en El Azufral ni en Las Sopas porque a 1 km
no los resuelve (METODO.md, cambio 7). Lee noches.csv y resumen.json de cada carpeta; no calcula nada nuevo.
Uso: python -I tres_sensores.py <carpeta_V375> <carpeta_V750> <carpeta_MODIS> <archivo_png> [dpi]"""
import csv, json, os, sys
from datetime import date
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

D375, D750, DMOD, SALIDA = sys.argv[1:5]
DPI = int(sys.argv[5]) if len(sys.argv) > 5 else 150
INK, INK2, NUBE = "#1f1f1f", "#5c5c5c", "#e3e9f1"
SENS = [("V375", "VIIRS 375 m", D375, "#257de0", "o"), ("V750", "VIIRS 750 m", D750, "#f47230", "s"),
        ("MODIS", "MODIS 1 km", DMOD, "#00b894", "^")]
AREAS = [("crater", "Cráter 2011-2012 (radio 2,2 km)"), ("azufral", "El Azufral (radio 0,85 km)"),
         ("sopas", "Las Sopas (radio 0,5 km)")]
NO_RESUELVE = {("MODIS", "azufral"), ("MODIS", "sopas")}
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
plt.rcParams.update({"font.size": 15, "xtick.labelsize": 13, "ytick.labelsize": 13, "axes.edgecolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "font.family": "DejaVu Sans"})
datos = {}
for s, nom, d, col, mk in SENS:
    datos[s] = (list(csv.DictReader(open(os.path.join(d, "noches.csv"), encoding="utf-8"))),
                json.load(open(os.path.join(d, "resumen.json"), encoding="utf-8")))
noches = [r["noche"] for r in datos["V375"][0]]
for s in datos:
    assert [r["noche"] for r in datos[s][0]] == noches, f"{s}: noches distintas"
X = np.arange(len(noches))
fig, axs = plt.subplots(3, 1, figsize=(13.333, 7.5), sharex=True, dpi=DPI)
for ax, (k, titulo) in zip(axs, AREAS):
    for i, r in enumerate(datos["V375"][0]):
        if r["nubes"] == "nublada":
            ax.axvspan(i - 0.5, i + 0.5, color=NUBE, zorder=0, lw=0)
    ax.axhline(0, color=INK2, lw=0.8)
    off = {"V375": -0.22, "V750": 0.0, "MODIS": 0.22} if len(X) <= 35 else {"V375": 0, "V750": 0, "MODIS": 0}
    txt = []
    for s, nom, d, col, mk in SENS:
        if (s, k) in NO_RESUELVE:
            txt.append(f"{nom}: no resuelve esta área")
            continue
        filas, res = datos[s]
        v = np.array([float(r[f"{k}_vrp_mw"]) if r[f"{k}_vrp_mw"] not in ("", None) else np.nan for r in filas])
        ax.plot(X + off[s], v, mk, ms=7 if len(X) <= 35 else 4, color=col, mec="white", mew=0.8, zorder=3)
        ax.axhline(res["piso"][k]["p95"], color=col, ls="--", lw=1.4, zorder=2)
        txt.append(f"{nom}: {res[k]['noches_sobre_ruido']} de {res[k]['noches_con_dato']} noches sobre su piso")
    ax.text(0.005, 0.96, titulo, transform=ax.transAxes, va="top", ha="left", fontsize=16, fontweight="bold", color=INK,
            bbox=dict(fc="white", ec="none", alpha=0.8, pad=1.2), zorder=6)
    ax.text(0.995, 0.96, "\n".join(txt), transform=ax.transAxes, va="top", ha="right", fontsize=11.5, color=INK,
            bbox=dict(fc="white", ec="none", alpha=0.8, pad=1.2), zorder=6)
    ax.set_ylabel("MW")
    y0, y1 = ax.get_ylim()
    ax.set_ylim(y0, y1 + 0.55 * (y1 - y0))
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e6e6e6", lw=0.8, zorder=0)
etq = [date.fromisoformat(n).strftime("%d-%m") for n in noches]
paso = 2 if len(X) <= 35 else 7
axs[-1].set_xticks(X[::paso])
axs[-1].set_xticklabels(etq[::paso])
axs[-1].set_xlim(-0.7, len(X) - 0.3)
axs[-1].set_xlabel("noche (fecha local de la tarde)")
d0, d1 = date.fromisoformat(noches[0]), date.fromisoformat(noches[-1])
hand = [Line2D([], [], marker=mk, ls="", color=col, ms=9, label=nom) for s, nom, d, col, mk in SENS]
hand += [Line2D([], [], color=INK2, ls="--", label="piso de ruido de cada sensor (P95)"),
         plt.Rectangle((0, 0), 1, 1, color=NUBE, label="noche cubierta o dudosa (VIIRS 375)")]
fig.legend(handles=hand, loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 0.925), fontsize=12)
fig.suptitle("Cordón Caulle: VRP de cada noche en tres áreas con tres sensores", x=0.01, ha="left", y=0.995,
             fontsize=20, fontweight="bold", color=INK)
fig.text(0.01, 0.935, f"{d0.day}-{MESES[d0.month - 1]} a {d1.day}-{MESES[d1.month - 1]} {d1.year}. Medida total (todo el "
         "exceso MIR sobre el entorno, sin umbral; máximo de la noche)", fontsize=13.5, color=INK2, ha="left", va="bottom")
fig.text(0.01, 0.005, "VRP = coef × A_pix de nadir × Σ (L_MIR − L_fondo): VIIRS 375 I4 18,0 × 0,14 km²; VIIRS 750 M13 19,7 × "
         "0,56 km²; MODIS banda 22 18,9 × 1 km².\nLos sensores no se comparan en magnitud (píxel, cenit y hora distintos), "
         "sino en si sobrepasan su propio piso. En el cráter la suma incluye\nel entibiamiento parejo del campo de lava. "
         "MODIS: Terra hasta la noche del 30-11; Aqua con huecos en diciembre.", fontsize=10.5, color=INK2, ha="left", va="bottom")
fig.subplots_adjust(left=0.06, right=0.99, top=0.82, bottom=0.16, hspace=0.12)
fig.savefig(SALIDA, dpi=DPI, facecolor="white")
print("figura escrita en", SALIDA)
