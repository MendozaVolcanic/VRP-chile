# -*- coding: utf-8 -*-
"""S223: figuras 16:9 para lámina (VRP por área en Cordón Caulle). Lee noches.csv, pasadas.csv y apilado.json de
medir.py y apilado.py; no calcula nada nuevo salvo las medias mensuales por control (las mismas de apilado.py).
Uso: python -I figuras.py <carpeta_salida> [t_utc_mapa plat_mapa]"""
import csv, json, os, sys
from datetime import date
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Patch
from matplotlib.lines import Line2D
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C

OUT = sys.argv[1]
DPI = int(os.environ.get("VRP_DPI", "150"))            # 300 para imprenta o congreso; el archivo lleva el sufijo
SUF = os.environ.get("VRP_SUFIJO", "")                 # p. ej. "_300ppp"
LAMINA = os.environ.get("VRP_LAMINA") == "1"           # versión para proyectar: sólo la fig1, sin título ni pie, letra grande


ETQ = {"V375": dict(nombre="VIIRS 375 m", banda="banda I4 (3,74 µm)", coef="18,0", mir="I4", tir="I5", lam="3,74",
                    tag=""),
       "V750": dict(nombre="VIIRS 750 m", banda="banda M13 (4,05 µm)", coef="19,7", mir="M13", tir="M15", lam="4,05",
                    tag="_v750"),
       "MODIS": dict(nombre="MODIS 1 km", banda="banda 22 (3,96 µm; 21 si satura)", coef="18,9", mir="B22",
                     tir="B31", lam="3,96", tag="_modis")}[C.SENSOR]
# Áreas que el píxel del sensor no separa (METODO.md, cambio 7): barras en gris y nota en el panel.
NO_RESUELVE = {"V375": {},
               "V750": {"azufral": "píxel de 0,75 km: el borde del cráter queda a 0,02 km, puede entrar su calor",
                        "sopas": "el área (0,8 km²) cabe en 1 o 2 píxeles de 0,56 km²"},
               "MODIS": {"azufral": "a 1 km NO se separa del cráter: los bordes están a 0,02 km y el píxel mide 1 km",
                         "sopas": "a 1 km NO se resuelve: el área (0,8 km²) es menor que un píxel (0 o 1 por pasada)"}}[C.SENSOR]


def guardar(fig, nombre):
    base, ext = os.path.splitext(nombre)
    base += ETQ["tag"]
    fig.savefig(os.path.join(OUT, base + SUF + ext), dpi=DPI, facecolor="white")
T_MAPA, P_MAPA = (sys.argv[2], sys.argv[3]) if len(sys.argv) > 3 else ("2026-11-28T05:36", "VJ2")
COL = {"crater": "#257de0", "azufral": "#f47230", "sopas": "#00b894"}   # slots 1 a 3 de la paleta validada (dataviz)
INK, INK2, GRIS, NUBE = "#1f1f1f", "#5c5c5c", "#b5b5b5", "#e3e9f1"
plt.rcParams.update({"font.size": 15, "axes.titlesize": 17, "axes.labelsize": 15, "xtick.labelsize": 13,
                     "ytick.labelsize": 13, "legend.fontsize": 13, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "font.family": "DejaVu Sans"})
if LAMINA:
    plt.rcParams.update({"font.size": 18, "axes.labelsize": 19, "xtick.labelsize": 17, "ytick.labelsize": 17})
FS = 1.2 if LAMINA else 1.0
noches = list(csv.DictReader(open(os.path.join(OUT, "noches.csv"), encoding="utf-8")))
pasadas = list(csv.DictReader(open(os.path.join(OUT, "pasadas.csv"), encoding="utf-8")))
res = json.load(open(os.path.join(OUT, "resumen.json"), encoding="utf-8"))
api = json.load(open(os.path.join(OUT, "apilado.json"), encoding="utf-8"))
f = lambda x: None if x in ("", None) else float(x)
X = np.arange(len(noches))
etq = [date.fromisoformat(n["noche"]).strftime("%d-%m") for n in noches]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
_d0, _d1 = date.fromisoformat(noches[0]["noche"]), date.fromisoformat(noches[-1]["noche"])
PERIODO = f"{_d0.day}-{MESES[_d0.month - 1]} a {_d1.day}-{MESES[_d1.month - 1]} {_d1.year}"
npix = {k: int(np.median([int(r["n_pix"]) for r in pasadas if r["tipo"] == "area" and r["clave"] == k and r["n_pix"]]))
        for k, *_ in C.AREAS}


def serie(suf, archivo, titulo, sub, formula="Σ (L − L_fondo)"):
    fig, axs = plt.subplots(3, 1, figsize=(13.333, 7.5), sharex=True, dpi=150)
    for ax, (k, nom, la, lo, R) in zip(axs, C.AREAS):
        for i, n in enumerate(noches):
            if n["nubes"] == "nublada":
                ax.axvspan(i - 0.5, i + 0.5, color=NUBE, zorder=0, lw=0)
        p05 = np.array([f(n[f"{k}{suf}_ctrl_p05"]) or np.nan for n in noches])
        p95 = np.array([f(n[f"{k}{suf}_ctrl_p95"]) or np.nan for n in noches])
        ax.fill_between(X, p05, p95, step="mid", color=GRIS, alpha=0.55, lw=0, zorder=1)
        piso = res[f"piso{suf}"][k]["p95"]
        ax.axhline(piso, color=INK2, ls="--", lw=1.6, zorder=2)
        ax.axhline(0, color=INK2, lw=0.8, zorder=2)
        v = np.array([f(n[f"{k}{suf}_vrp_mw"]) if f(n[f"{k}{suf}_vrp_mw"]) is not None else np.nan for n in noches])
        ax.bar(X, v, width=0.62, color=GRIS if k in NO_RESUELVE else COL[k], zorder=3)
        if k in NO_RESUELVE:
            ax.text(0.005, 0.76, NO_RESUELVE[k], transform=ax.transAxes, va="top", ha="left", fontsize=12.5 * FS,
                    color="#b00020", fontweight="bold", bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.2), zorder=7)
        if k == "crater":
            vv = [f(n["via_vrp_max_mw"]) or 0 for n in noches]
            mm = [f(n["mirova_vrp_max_mw"]) or 0 for n in noches]
            ax.plot([i for i in X if vv[i] > 0], [x for x in vv if x > 0], "D", ms=8, color=INK, mec="white", mew=1.5, zorder=5)
            ax.plot([i for i in X if mm[i] > 0], [x for x in mm if x > 0], "X", ms=10, color="#ec4647", mec="white", mew=1.2, zorder=6)
            sin_m = [i for i, n in zip(X, noches) if int(n["mirova_pasadas"] or 0) == 0 and int(n["pasadas"] or 0) > 0]
            ax.plot(sin_m, [0] * len(sin_m), "o", ms=8, mfc="white", mec="#ec4647", mew=1.6, zorder=6)
            c = res.get(f"control{suf}_via_vrp_max_mw")
            nota = (("~80 % de la barra es un entibiamiento parejo (~3,5 K) de todo el campo de lava 2011-2012, no el foco"
                     if C.SENSOR == "V375" else
                     "la barra incluye el entibiamiento parejo de todo el campo de lava 2011-2012, no sólo el foco")
                    if suf == "" else
                    (f"noches con alerta: {c['mediana_ratio']:.1f} veces la vía en mediana (de {c['min_ratio']:.1f} a "
                     f"{c['max_ratio']:.1f})".replace(".", ",") if c else "la vía no alertó en el cráter con este sensor en el período"))
            ax.text(0.005, 0.76, nota, transform=ax.transAxes, va="top", ha="left", fontsize=12.5 * FS, color=INK,
                    bbox=dict(fc="white", ec="none", alpha=0.8, pad=1.2), zorder=7)
        ax.text(0.005, 0.95, f"{nom}  (radio {str(R).replace('.', ',')} km, ~{npix[k]} {'píxel' if npix[k] == 1 else 'píxeles'})", transform=ax.transAxes,
                va="top", ha="left", fontsize=16 * FS, fontweight="bold", color=INK,
                bbox=dict(fc="white", ec="none", alpha=0.8, pad=1.5), zorder=7)
        ax.text(0.995, 0.95, f"sobre el ruido: {res[k + suf]['noches_sobre_ruido']} de {res[k + suf]['noches_con_dato']} noches",
                transform=ax.transAxes, va="top", ha="right", fontsize=14 * FS, color=INK,
                bbox=dict(fc="white", ec="none", alpha=0.8, pad=1.5), zorder=7)
        ax.set_ylabel("MW")
        lo_, hi_ = np.nanmin(np.r_[v, p05, 0]), np.nanmax(np.r_[v, p95, piso])
        if k == "crater":
            hi_ = max(hi_, max(vv + mm))
        ax.set_ylim(lo_ - 0.08 * (hi_ - lo_), hi_ + (0.8 if k == "crater" else 0.45) * (hi_ - lo_))
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#e6e6e6", lw=0.8, zorder=0)
    paso = 2 if len(X) <= 35 else 7
    axs[-1].set_xticks(X[::paso])
    axs[-1].set_xticklabels(etq[::paso], rotation=0)
    axs[-1].set_xlim(-0.6, len(X) - 0.4)
    axs[-1].set_xlabel("noche (fecha local)" if LAMINA else
                       {"V375": "noche (fecha local de la tarde; pasadas de NOAA-20 y NOAA-21 entre 01 y 04 h)",
                        "V750": "noche (fecha local de la tarde; pasadas de NOAA-20 y NOAA-21 entre 01 y 04 h)",
                        "MODIS": "noche (fecha local de la tarde; Terra ~22 a 00 h, hasta la noche del 30-11; Aqua ~03 a 06 h, con huecos en diciembre)"}[C.SENSOR])
    hand = [Patch(color="#8c8c8c", label="VRP del área (máx. de la noche)"),
            Patch(color=GRIS, alpha=0.55, label="controles del flanco (P5 a P95)"),
            Line2D([], [], color=INK2, ls="--", lw=1.6, label="piso de ruido" if LAMINA else "piso de ruido (P95 del período)"),
            Patch(color=NUBE, label="noche cubierta o dudosa"),
            Line2D([], [], marker="D", ls="", color=INK, ms=8, label="VRP Chile: alerta en el cráter" if LAMINA else "vía: alerta en el cráter"),
            Line2D([], [], marker="X", ls="", color="#ec4647", ms=10, label="MIROVA: alerta en el cráter"),
            Line2D([], [], marker="o", ls="", mfc="white", mec="#ec4647", mew=1.6, ms=8, label="MIROVA: sin registro")]
    if not LAMINA:
        fig.legend(handles=hand, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.925), fontsize=11.5 * FS, columnspacing=1.2, handletextpad=0.5)
    if LAMINA:
        fig.legend(handles=hand, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.0), fontsize=16,
                   columnspacing=1.5, handletextpad=0.4)
        fig.subplots_adjust(left=0.065, right=0.98, top=0.835, bottom=0.085, hspace=0.12)
        guardar(fig, archivo)
        plt.close(fig)
        return
    fig.suptitle(titulo, x=0.01, ha="left", y=0.995, fontsize=20 * FS, fontweight="bold", color=INK)
    fig.text(0.01, 0.935, sub, fontsize=13.5 * FS, color=INK2, ha="left", va="bottom")
    fig.text(0.01, 0.005, f"{ETQ['nombre']}, {ETQ['banda']}. VRP = {ETQ['coef']} × A_pix × {formula}; fondo = mediana de un anillo de "
             f"{str(C.ANILLO_INT_KM).replace('.', ',')} a {str(C.ANILLO_EXT_KM).replace('.', ',')} km del borde.\n"
             f"Cielo según la imagen{'' if C.SENSOR == 'V375' else ' VIIRS 375 de esa noche'}: despejada si alguna pasada muestra "
             "el relieve (desvío de T_I5 ≥ 2,5 K) y la diferencia I4 − I5 de la escena está entre −1 y +1 K.",
             fontsize=10.5 * FS, color=INK2, ha="left", va="bottom")
    fig.subplots_adjust(left=0.06, right=0.99, top=0.80, bottom=0.14, hspace=0.12)
    guardar(fig, archivo)
    plt.close(fig)


serie("", "fig1_serie_vrp_tres_areas.png",
      f"Cordón Caulle, {ETQ['nombre']}: VRP de cada noche en tres áreas, con o sin alerta",
      f"{PERIODO}. Medida total: todo el exceso de radiancia a {ETQ['lam']} µm sobre el entorno, sin umbral")
if LAMINA:
    print("lámina escrita en", OUT)
    sys.exit(0)
serie("_corr", "fig4_anexo_serie_foco_caliente.png",
      f"Cordón Caulle, {ETQ['nombre']}: exceso a {ETQ['lam']} µm que no explica la banda de 11 µm",
      f"{PERIODO}. Quita la mayor parte del entibiamiento parejo del suelo; no es sólo el foco (ver informe)",
      formula=f"Σ (L_{ETQ['mir']} − B(T_{ETQ['tir']} + desfase) − fondo)")

# ---------- figura 2: apilado del mes, área contra controles
fig, axs = plt.subplots(2, 3, figsize=(13.333, 7.5), dpi=150)
rng = np.random.default_rng(2026)
for fila, (med, nmed) in enumerate((("vrp_mw", "Medida total"), ("vrp_corr_mw", f"{ETQ['mir']} que no explica {ETQ['tir']}"))):
    for col, (k, nom, la, lo, R) in enumerate(C.AREAS):
        ax = axs[fila, col]
        v = {}
        for r in pasadas:
            if r["clave"] == k and r[med]:
                v.setdefault(r["id"], []).append(float(r[med]))
        n = len(v[k])
        ctl = np.array([np.mean(x) for i, x in v.items() if i != k and len(x) >= 0.5 * n])
        a = api[f"todas|{med}|{k}"]
        assert abs(a["media_area"] - np.mean(v[k])) < 1e-9 and a["n_controles"] == ctl.size
        ax.scatter(rng.uniform(-0.28, 0.28, ctl.size), ctl, s=26, color=GRIS, edgecolor="none", zorder=2)
        ax.axhline(np.percentile(ctl, 95), color=INK2, ls="--", lw=1.4, zorder=1)
        ax.scatter([0], [a["media_area"]], s=260, color="#8c8c8c" if k in NO_RESUELVE else COL[k], edgecolor="white",
                   linewidth=2, zorder=4)
        if k in NO_RESUELVE and fila == 0:
            ax.text(0.5, 0.97, "no se resuelve con este sensor" if k == "sopas" or C.SENSOR == "MODIS" else "puede mezclarse con el cráter",
                    transform=ax.transAxes, ha="center", va="top", fontsize=12, color="#b00020", fontweight="bold",
                    bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.2), zorder=5)
        ax.set_xlim(-0.6, 0.6)
        ax.set_xticks([])
        ax.spines[["top", "right", "bottom"]].set_visible(False)
        ax.grid(axis="y", color="#e6e6e6", lw=0.8, zorder=0)
        if fila == 0:
            ax.set_title(nom, fontweight="bold", color=INK)
        if col == 0:
            ax.set_ylabel(f"{nmed}\nMW, media del mes")
        ax.text(0.5, 0.02, f"sobre el {100 * a['fraccion_controles_bajo_el_area']:.0f} % de {ctl.size} controles",
                transform=ax.transAxes, ha="center", va="bottom", fontsize=13, color=INK,
                bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.5), zorder=5)
        y0, y1 = ax.get_ylim()
        ax.set_ylim(y0 - 0.18 * (y1 - y0), y1)
hand = [Line2D([], [], marker="o", ls="", color=GRIS, ms=7, label="un control del flanco (mismo tamaño, sin calor conocido)"),
        Line2D([], [], marker="o", ls="", color="#8c8c8c", ms=14, mec="white", label="el área"),
        Line2D([], [], color=INK2, ls="--", label="P95 de los controles")]
fig.legend(handles=hand, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.915), fontsize=13)
fig.suptitle(f"{ETQ['nombre']}, {'un mes apilado' if len(noches) <= 35 else 'tres meses apilados'} ({res['pasadas']} pasadas): ¿se distingue cada área del ruido?", x=0.01, ha="left", y=0.99,
             fontsize=20, fontweight="bold", color=INK)
polis_ctl = C.poligonos_agua(os.path.join(os.environ.get("VRP_BASE", OUT), "insumos", "PuyehueCordonCaulle.geojson"))


def disjuntos(R):
    """Cuántos discos de control no se tocan entre sí (selección voraz en el orden de la malla)."""
    ok = []
    for la, lo in C.controles(polis_ctl, R):
        if all(C.dist(la, lo, a, b) >= 2 * R for a, b in ok):
            ok.append((la, lo))
    return len(ok)


ind = {k: disjuntos(R) for k, _, _, _, R in C.AREAS}
fig.text(0.01, 0.005, f"Los controles se solapan (malla de 1 km): discos que no se tocan, unos {ind['crater']} del radio del cráter, "
         f"{ind['azufral']} de El Azufral y {ind['sopas']} de Las Sopas. El porcentaje no es una probabilidad.",
         fontsize=11, color=INK2, ha="left", va="bottom")
fig.text(0.01, 0.925, f"Promedio de las pasadas nocturnas, {PERIODO}; cada punto gris: la misma cuenta en un disco del "
         "mismo radio en el flanco", fontsize=13, color=INK2, ha="left", va="bottom")
fig.subplots_adjust(left=0.09, right=0.99, top=0.82, bottom=0.07, hspace=0.18, wspace=0.28)
guardar(fig, "fig2_apilado_mes.png")
plt.close(fig)

# ---------- figura 3: mapa de las áreas sobre la grilla de una pasada despejada
if C.SENSOR != "V375" and len(sys.argv) <= 3:
    # pasada despejada (según la imagen) de menor cenit en el cráter
    cand = [r for r in pasadas if r["tipo"] == "area" and r["clave"] == "crater" and r["despejada_imagen"] == "True" and r["vrp_mw"]]
    r0 = min(cand, key=lambda r: float(r["cenit"]))
    T_MAPA, P_MAPA = r0["t_utc"], r0["plat"]
b = f"{P_MAPA}_{T_MAPA[:13]}{T_MAPA[14:16]}.npz"
BASE = os.environ.get("VRP_BASE", OUT)
ruta = next(p for p in (os.path.join(x, b) for x in C.dirs_recortes(BASE)) if os.path.exists(p))
d = np.load(ruta)
lat, lon = d["lat"].astype(float), d["lon"].astype(float)
bt = C.bandas(d)[2]
x, y = C.xy(lat, lon)
cerca = np.hypot(x, y) <= 11
anom = bt - np.nanmedian(bt[cerca])
fig, ax = plt.subplots(figsize=(13.333, 7.5), dpi=150)
sc = ax.scatter(x[cerca], y[cerca], c=anom[cerca], cmap="RdBu_r", vmin=-8, vmax=8, s=34 * (C.SENSORES[C.SENSOR]["pix_km"] / 0.375) ** 2,
                marker="s", edgecolor="none", zorder=1)
polis = C.poligonos_agua(os.path.join(BASE, "insumos", "PuyehueCordonCaulle.geojson"))
for ext, _ in polis:
    v = ext.vertices
    px, py = C.xy(v[:, 1], v[:, 0])
    ax.fill(px, py, facecolor="#9fb3c8", edgecolor="#6b8299", lw=0.8, alpha=0.75, zorder=2)
for k, nom, la, lo, R in C.AREAS:
    cx, cy = C.xy(la, lo)
    ax.add_patch(Circle((cx, cy), R, fill=False, ec=COL[k], lw=3.2, zorder=4))
    for rr in (R + C.ANILLO_INT_KM, R + C.ANILLO_EXT_KM):
        ax.add_patch(Circle((cx, cy), rr, fill=False, ec=COL[k], lw=1.2, ls=":", zorder=3))
    dx = {"crater": (2.6, -2.9), "azufral": (-7.6, 1.2), "sopas": (-5.6, 2.3)}[k]
    ax.annotate(nom, (cx, cy), xytext=(cx + dx[0], cy + dx[1]), fontsize=16, fontweight="bold", color=INK,
                arrowprops=dict(arrowstyle="-", color=INK, lw=1.2),
                bbox=dict(fc="white", ec=COL[k], lw=2, pad=3), zorder=6)
for nom, la, lo, r in C.OTROS_CALOR:
    cx, cy = C.xy(la, lo)
    ax.add_patch(Circle((cx, cy), r, fill=False, ec=INK2, lw=1.2, ls="--", zorder=3))
ctl = C.controles(polis, 0.5)
cxs, cys = C.xy(np.array([c[0] for c in ctl]), np.array([c[1] for c in ctl]))
ax.plot(cxs, cys, "+", color=INK2, ms=6, mew=1.1, zorder=3)
vx, vy = C.xy(C.AREAS[0][2], C.AREAS[0][3])
ax.plot(vx, vy, "*", ms=18, color="#ffd400", mec=INK, mew=1.2, zorder=7)
ax.set_aspect("equal")
ax.set_xlim(-10.5, 10.5)
ax.set_ylim(-10.5, 8.5)
ax.set_xlabel("km al este de Las Sopas")
ax.set_ylabel("km al norte")
cb = fig.colorbar(sc, ax=ax, shrink=0.85, pad=0.01)
cb.set_label(f"temperatura de brillo {ETQ['mir']} menos la mediana de la escena (K)")
hand = [Line2D([], [], color=INK2, lw=1.2, ls=":", label=f"anillo del fondo\n({str(C.ANILLO_INT_KM).replace('.', ',')} a {str(C.ANILLO_EXT_KM).replace('.', ',')} km del borde)"),
        Line2D([], [], color=INK2, lw=1.2, ls="--", label="otro calor conocido\n(fuera del fondo)"),
        Line2D([], [], marker="+", ls="", color=INK2, ms=8, label="centros de control de 0,5 km"),
        Patch(facecolor="#9fb3c8", edgecolor="#6b8299", label="agua (excluida)"),
        Line2D([], [], marker="*", ls="", color="#ffd400", mec=INK, ms=14, label="vent 2011-2012")]
fig.legend(handles=hand, loc="center left", bbox_to_anchor=(0.005, 0.45), fontsize=12.5, frameon=False)
cen = next(r["cenit"] for r in pasadas if r["tipo"] == "area" and r["clave"] == "crater" and r["t_utc"] == T_MAPA and r["plat"] == P_MAPA)
fig.suptitle(f"Las tres áreas sobre los píxeles {ETQ['nombre']}", x=0.01, ha="left", y=0.985, fontsize=20, fontweight="bold", color=INK)
fig.text(0.01, 0.905, f"Una noche despejada:\n{T_MAPA.replace('T', ' ')} UTC\n{ {'VJ2': 'NOAA-21', 'VJ1': 'NOAA-20', 'MYD': 'Aqua', 'MOD': 'Terra'}[P_MAPA] }, "
         f"cenit {cen.replace('.', ',')}°\n\nEl patrón de ±8 K\nde la escena sigue\nel relieve: por eso\ncada área se compara\n"
         "con su propio anillo.", fontsize=13, color=INK2, ha="left", va="top")
fig.subplots_adjust(left=0.26, right=0.99, top=0.93, bottom=0.09)
guardar(fig, "fig3_mapa_areas.png")
plt.close(fig)
print("figuras escritas en", OUT)
