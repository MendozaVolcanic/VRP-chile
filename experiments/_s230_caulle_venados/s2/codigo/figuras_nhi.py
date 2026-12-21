# -*- coding: utf-8 -*-
"""S230, laboratorio: (1) mosaico por zona de recortes Sentinel-2 por fecha con los píxeles NHI pintados por intensidad
(baja-media amarillo, alta rojo, extrema magenta), al estilo de la herramienta NHI; (2) serie por zona de cuántos
píxeles de cada intensidad tiene cada escena, junto a los discos de control del flanco.
Fondo de cada recorte: gris, media de B12, B11 y B8A en radiancia TOA, cada una estirada (percentiles 2 y
98 de la propia caja de la escena), para que se vea si hay nube o nieve. Fechas del mosaico: la primera escena despejada
en la zona de cada mes (y, aparte, todas las escenas con algún píxel NHI en la zona, si las hay).
Uso: python -I figuras_nhi.py <carpeta recortes> <zonas.csv> <carpeta salida>"""
import csv, glob, io, math, os, sys
from datetime import datetime
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from pyproj import Transformer
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "scripts"))
import comun as C  # noqa: E402
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
REC, ZCSV, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
COL = {1: (1.0, 1.0, 0.0), 2: (1.0, 0.27, 0.0), 3: (0.8, 0.0, 0.8)}
NOMBRE = {a[0]: a[1] for a in C.AREAS}
filas = list(csv.DictReader(open(ZCSV, encoding="utf-8")))
for r in filas:
    for k in ("n_baja_media", "n_alta", "n_extrema", "n_pix", "n_validos"):
        r[k] = int(r[k])
    r["despejada"] = r["despejada"] == "True"


def recorte(f, la, lo, R):
    d = np.load(f)
    t = d["transform"]
    h, w = d["clase"].shape
    tr = Transformer.from_crs("EPSG:4326", str(d["crs"]), always_xy=True)
    x0, y0 = tr.transform(lo, la)
    c0, f0 = (x0 - t[0]) / t[1], (y0 - t[3]) / t[5]
    m = int(math.ceil(R * 1.25 * 1000 / abs(t[1])))
    sl = (slice(max(0, int(f0) - m), min(h, int(f0) + m + 1)), slice(max(0, int(c0) - m), min(w, int(c0) + m + 1)))
    rgb = []
    for b in ("rad2200", "rad1600", "rad800"):
        a = d[b]
        lo_, hi_ = np.nanpercentile(a, [2, 98])
        rgb.append(np.clip((a[sl] - lo_) / (hi_ - lo_ + 1e-9), 0, 1))
    g = np.nan_to_num(np.mean(rgb, axis=0))
    rgb = np.dstack([g, g, g])  # fondo gris: en falso color un píxel caliente ya se ve amarillo y se confunde con la clase
    cl = d["clase"][sl]
    yy, xx = np.mgrid[sl[0], sl[1]]
    dist_km = np.hypot((xx + 0.5 - c0) * abs(t[1]), (yy + 0.5 - f0) * abs(t[5])) / 1000
    dentro = dist_km <= R
    for k, c in COL.items():
        rgb[(cl == k) & dentro] = c
    rgb[dist_km > R * 1.02] = 0.12
    return rgb


def mosaico(zona, escenas, titulo, archivo):
    if not escenas:
        return
    n = len(escenas)
    nc = min(6, n)
    nf = math.ceil(n / nc)
    a = [x for x in C.AREAS if x[0] == zona][0]
    fig, ax = plt.subplots(nf, nc, figsize=(2.1 * nc, 2.3 * nf + 0.8), squeeze=False)
    for i in range(nf * nc):
        A = ax[i // nc][i % nc]
        A.axis("off")
        if i < n:
            r = escenas[i]
            A.imshow(recorte(os.path.join(REC, r["escena"] + ".npz"), a[2], a[3], a[4]), interpolation="nearest")
            A.set_title(f"{r['fecha_utc'][:10]}\n{r['n_baja_media']}/{r['n_alta']}/{r['n_extrema']} px", fontsize=7)
    fig.legend(handles=[Patch(color=COL[3], label="extrema"), Patch(color=COL[2], label="alta"),
                        Patch(color=COL[1], label="baja-media")], loc="lower center", ncol=3, fontsize=8)
    fig.suptitle(titulo, fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    fig.savefig(os.path.join(OUT, archivo), dpi=110)
    plt.close(fig)


def main():
    res = {}
    for a in C.AREAS:
        k = a[0]
        z = sorted([r for r in filas if r["disco"] == k], key=lambda r: r["fecha_utc"])
        desp = [r for r in z if r["despejada"]]
        por_mes = {}
        for r in desp:
            por_mes.setdefault(r["fecha_utc"][:7], r)
        mosaico(k, list(por_mes.values()), f"{a[1]} (radio {a[4]} km), Sentinel-2 L1C, primera escena despejada de cada mes; "
                f"NHI (Genzano et al. 2020) por intensidad; px = baja-media/alta/extrema. Laboratorio.", f"mosaico_{k}.png")
        con = [r for r in z if r["n_baja_media"] + r["n_alta"] + r["n_extrema"] > 0]
        mosaico(k, con[:36], f"{a[1]}: escenas con algún píxel NHI en la zona (despejadas o no). Laboratorio.", f"mosaico_{k}_con_nhi.png")
        res[k] = {"escenas": len(z), "despejadas": len(desp), "con_nhi": len(con),
                  "con_nhi_despejadas": sum(1 for r in con if r["despejada"])}
        print(k, res[k], flush=True)
    # serie
    fig, ax = plt.subplots(len(C.AREAS) + 1, 1, figsize=(13, 2.2 * (len(C.AREAS) + 1)), sharex=True)
    for i, a in enumerate(C.AREAS):
        z = sorted([r for r in filas if r["disco"] == a[0]], key=lambda r: r["fecha_utc"])
        t = [datetime.fromisoformat(r["fecha_utc"][:19]) for r in z]
        b1 = np.array([r["n_baja_media"] for r in z]); b2 = np.array([r["n_alta"] for r in z]); b3 = np.array([r["n_extrema"] for r in z])
        A = ax[i]
        A.bar(t, b1, width=2, color=COL[1], label="baja-media")
        A.bar(t, b2, width=2, bottom=b1, color=COL[2], label="alta")
        A.bar(t, b3, width=2, bottom=b1 + b2, color=COL[3], label="extrema")
        A.scatter([x for x, r in zip(t, z) if not r["despejada"]], [-0.3] * sum(not r["despejada"] for r in z), marker="|", color="0.6", s=20,
                  label="escena nublada en la zona")
        A.scatter([x for x, r in zip(t, z) if r["despejada"]], [-0.3] * sum(r["despejada"] for r in z), marker="|", color="k", s=20,
                  label="escena despejada")
        A.set_ylabel("píxeles NHI")
        A.set_title(f"{a[1]} (radio {a[4]} km, {z[0]['n_pix'] if z else 0} píxeles de 20 m)", fontsize=9)
        A.set_ylim(-0.6, max(3, (b1 + b2 + b3).max() * 1.15 if len(z) else 3))
        if i == 0:
            A.legend(fontsize=7, ncol=5, loc="upper left")
    ctl = {}
    for r in filas:
        if r["tipo"] == "control" and r["despejada"]:
            ctl.setdefault(r["fecha_utc"], []).append(r["n_baja_media"] + r["n_alta"] + r["n_extrema"])
    tt = sorted(ctl)
    A = ax[-1]
    A.bar([datetime.fromisoformat(x[:19]) for x in tt], [sum(ctl[x]) for x in tt], width=2, color="0.3")
    A.set_ylabel("píxeles NHI")
    A.set_title("Controles: suma de píxeles NHI en los discos de flanco despejados (0,6 km, sin calor conocido)", fontsize=9)
    fig.suptitle("Puyehue Cordón Caulle, Sentinel-2 L1C (20 m), píxeles NHI por escena y zona. Laboratorio, no es lo publicado.", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(os.path.join(OUT, "serie_nhi_zonas.png"), dpi=110)
    tot = {"escenas_control_despejadas": len(tt), "pixeles_nhi_en_controles": int(sum(sum(v) for v in ctl.values())),
           "discos_control_despejados": int(sum(len(v) for v in ctl.values()))}
    print("controles", tot, flush=True)


if __name__ == "__main__":
    main()
