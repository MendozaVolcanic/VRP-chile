# -*- coding: utf-8 -*-
"""Figura para lámina: por episodio, el margen nocturno del cráter (producción) alrededor de T0, con las noches en que
cada detector vio calor. Uso: python -I figura.py <salida_del_analizador> <png> [ids separados por coma]"""
import datetime as dt
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TXT1, TXT2, GRID = "#191919", "#666666", "#e6e6e6"
TIT = {"E1": "explosiones y alerta amarilla", "E2": "incandescencia en cámaras, fase efusiva",
       "E3": "incandescencia en cámaras", "E4": "incandescencia intermitente"}
S1, S2, S3, S4 = "#257de0", "#f47230", "#00b894", "#6a4ce2"   # paleta de referencia de la skill dataviz, en orden
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": GRID,
                     "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT2})


def main(sal, png, ids=None):
    S = json.load(open(os.path.join(sal, "series_figura.json"), encoding="utf-8"))
    R = json.load(open(os.path.join(sal, "resultado.json"), encoding="utf-8"))
    fil = {f["id"]: f for f in R["episodios"]}
    ids = ids or list(S)
    fig, axs = plt.subplots(len(ids), 1, figsize=(11, 2.9 * len(ids) + 0.6), squeeze=False)
    for ax, i in zip(axs[:, 0], ids):
        s = S[i]
        t0 = dt.date.fromisoformat(s["T0"])
        x = [(dt.date.fromisoformat(n["n"]) - t0).days for n in s["noches"]]
        y = [n["mx"] for n in s["noches"]]
        xs = [a for a, b in zip(x, y) if b is not None]
        ys = [min(b, 3.0) for b in y if b is not None]
        ax.scatter(xs, ys, s=12, color="#9c9c9c", zorder=2)
        ax.axhline(1.0, color=TXT1, lw=1.2, zorder=1)
        ax.text(62, 1.0, "umbral MIROVA = 1", va="center", fontsize=9, color=TXT1)
        if s.get("umbral_q99") is not None:
            ax.axhline(s["umbral_q99"], color=S1, lw=1.2, ls=(0, (4, 3)), zorder=1)
            ax.text(62, s["umbral_q99"], "umbral bajo del cráter", va="center", fontsize=9, color=TXT2)
        ax.axvline(0, color=TXT2, lw=1, ls=":")
        filas = [("MIROVA", "mir", S2), ("producción", "prod", S1), ("laboratorio", "lab", S3), ("guardia K", "k", S4)]
        top = 3.25
        for j, (nom, cl, col) in enumerate(filas):
            yy = top + 0.34 * j
            xv = [a for a, n in zip(x, s["noches"]) if n.get(cl)]
            ax.scatter(xv, [yy] * len(xv), marker="|", s=90, lw=2, color=col, zorder=3)
            ax.text(62, yy, nom, ha="left", va="center", fontsize=9, color=TXT1)
        ax.set_xlim(-90, 60)
        ax.set_ylim(0, top + 0.34 * len(filas))
        ax.set_yticks([0, 0.5, 1, 1.5, 2, 2.5, 3])
        ax.set_yticklabels(["0", "0,5", "1", "1,5", "2", "2,5", "≥3"])
        ax.grid(axis="y", color=GRID, lw=0.6)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        f = fil.get(i, {})
        pm = f.get("primera_MIROVA")
        nv = {"NevadosDeChillan": "Nevados de Chillán", "Villarrica": "Villarrica", "Lascar": "Láscar"}.get(s["volcan"], s["volcan"])
        ax.set_title(f"{nv}: {TIT.get(i, f.get('tipo', ''))} (T0 = {s['T0']})",
                     loc="left", fontsize=11, color=TXT1)
        ax.set_ylabel("calor en el cráter\n(margen, 1 = alerta)")
    axs[-1, 0].set_xlabel("noches antes (−) y después (+) del primer indicio en terreno (T0, SERNAGEOMIN)")
    fig.text(0.01, 0.005, "Puntos grises: calor nocturno más alto del cráter en producción (≥3 = saturado). Marcas: noches con alerta de cada detector.\nLaboratorio: sólo hasta el 2026-11-26; guardia K: desde noviembre de 2026.", fontsize=8, color=TXT2)
    fig.tight_layout(rect=(0, 0.035, 0.86, 1))
    fig.savefig(png, dpi=180)
    print("figura:", png)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3].split(",") if len(sys.argv) > 3 else None)
