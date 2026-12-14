# -*- coding: utf-8 -*-
"""S225 Villarrica: serie noche a noche para la lámina. Suma del círculo de 0,41 km (lectura «suma, medida total») de
cada noche, con el piso de ruido (P95 de los círculos de control) y, encima, lo que MIROVA publicó esa noche (VIIRS 375,
alertas de más de 0,05 MW). Sin título general, fondo blanco, 300 ppp. Todo número sale de analisis.json.
Uso: python -I fig_serie.py <analisis.json> <salida.png> [lectura]"""
import json, sys
from datetime import date
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

A = json.load(open(sys.argv[1], encoding="utf-8"))
lect = sys.argv[3] if len(sys.argv) > 3 else "vrp_mw"
o = A["lecturas"][lect]
piso = o["piso_p95"]
S = o["serie"]
sat = set(A["noches_area_con_pasada_saturada"])
x = [date.fromisoformat(s["noche"]) for s in S]
v = np.array([np.nan if s["area"] is None else s["area"] for s in S])
fig, ax = plt.subplots(figsize=(11, 5.0), facecolor="white")
ax.axhline(piso, color="0.35", ls="--", lw=1.2)
ax.fill_between([min(x), max(x)], -100, piso, color="0.88", zorder=0)
sobre = v > piso
ax.vlines(x, 0, v, color="0.75", lw=0.8, zorder=1)
ax.scatter([d for d, s in zip(x, sobre) if s], v[sobre], s=26, color="#1f4e79", zorder=3,
           label="Laboratorio: suma del círculo sobre el ruido")
bajo = ~sobre & np.isfinite(v)
ax.scatter([d for d, s in zip(x, bajo) if s], v[bajo], s=22, facecolor="white", edgecolor="#1f4e79", zorder=3,
           label="Laboratorio: bajo el ruido")
mx = [(date.fromisoformat(s["noche"]), s["mirova_max"]) for s in S if s["mirova"] == "alerta"]
ax.scatter([d for d, _ in mx], [m for _, m in mx], marker="v", s=46, color="#d9480f", zorder=4,
           label="MIROVA publica alerta (su VRP)")
sd = [date.fromisoformat(s["noche"]) for s in S if s["mirova"] == "sin dato"]
for d in sd:
    ax.axvspan(d, d + (x[1] - x[0]), color="#fff3bf", zorder=0, lw=0)
sx = [d for d, s in zip(x, S) if s["noche"] in sat]
ymax = np.nanmax(np.concatenate([v[np.isfinite(v)], [m for _, m in mx] or [0], [piso]])) * 1.12
if sx:
    ax.scatter(sx, [ymax * 0.97] * len(sx), marker="*", s=40, color="#c92a2a", zorder=4,
               label="Noche con píxel saturado en el cráter (fuera de la cuenta)")
ax.text(min(x), piso, "  ruido de los círculos de control (95 %)", va="bottom", ha="left", fontsize=9, color="0.3")
ax.set_ylim(min(np.nanmin(v) * 1.1, -0.5), ymax)
ax.set_ylabel("Potencia radiante (MW)")
MES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 15]))
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda t, p: f"{mdates.num2date(t).day}-{MES[mdates.num2date(t).month - 1]}"))
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), fontsize=9, frameon=False, ncol=3)
for s_ in ("top", "right"):
    ax.spines[s_].set_visible(False)
if sd:
    fig.text(0.01, 0.01, "Franjas amarillas: noches sin dato de MIROVA. VIIRS 375 m, NOAA-20 y NOAA-21; una marca por noche (la pasada más alta).",
             fontsize=8, color="0.3")
plt.tight_layout(rect=(0, 0.03, 1, 1))
plt.savefig(sys.argv[2], dpi=300, facecolor="white")
print("listo", sys.argv[2])
