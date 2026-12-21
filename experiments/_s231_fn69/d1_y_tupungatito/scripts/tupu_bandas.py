# -*- coding: utf-8 -*-
r"""Tupungatito 2026-07-31: bandas I4/I5 (375 m) y DNB de NODD alrededor del parche publicado en VIIRS 750.

Uso: python -I tupu_bandas.py <carpeta_nodd> <prefijo_sat j01|j02> <t1,t2,...> <salida_png> <salida_txt>
Sólo lee. Imprime: BT I4, I5 e I4-I5 en el parche (radio 1,5 km del centroide publicado) y en anillos de 3-15 km,
por separado la nieve-fondo; luna (fracción iluminada y cenit lunar) y radiancia DNB.
"""
import sys, io, os, glob
import numpy as np, h5py
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
D, SAT, TS, PNG, TXT = sys.argv[1:6]
TS = TS.split(",")
LAT0, LON0 = -33.36829, -69.76188        # centroide del cúmulo publicado (record)
CRATER = (-33.40, -69.80)                 # sólo para el dibujo; la distancia se mide desde el centroide
PIX = [(-33.35981, -69.76685), (-33.36652, -69.77497), (-33.36657, -69.76691), (-33.36662, -69.75885),
       (-33.36667, -69.75078), (-33.37334, -69.76697), (-33.37339, -69.7589), (-33.37344, -69.75084)]


def leer(prod, var, t):
    f = glob.glob(os.path.join(D, "*_%s_d20260731_%s_*.h5" % (SAT, t)))
    f = [x for x in f if os.path.basename(x).startswith(prod)]
    if not f:
        return None
    with h5py.File(f[0], "r") as h:
        g = [k for k in h["All_Data"]][0]
        a = h["All_Data"][g][var][()]
        fac = h["All_Data"][g].get(var + "Factors")
        if fac is not None:
            fac = fac[()]
            a = a.astype(float)
            bad = a >= 65528
            a = a * fac[0] + fac[1]
            a[bad] = np.nan
        else:
            a = a.astype(float)
            a[a < -900] = np.nan
        return a


def km(lat, lon):
    return np.hypot((lat - LAT0) * 111.2, (lon - LON0) * 111.2 * np.cos(np.radians(LAT0)))


out = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

I4, I5, LA, LO = [], [], [], []
for t in TS:
    la = leer("GITCO", "Latitude", t); lo = leer("GITCO", "Longitude", t)
    b4 = leer("SVI04", "BrightnessTemperature", t); b5 = leer("SVI05", "BrightnessTemperature", t)
    if la is None or b4 is None or b5 is None:
        p("falta", t); continue
    LA.append(la.ravel()); LO.append(lo.ravel()); I4.append(b4.ravel()); I5.append(b5.ravel())
la, lo, i4, i5 = map(np.concatenate, (LA, LO, I4, I5))
d = km(la, lo)
sel = d < 20
la, lo, i4, i5, d = la[sel], lo[sel], i4[sel], i5[sel], d[sel]
btd = i4 - i5
p("píxeles I a < 20 km:", sel.sum())
for nom, m in (("parche (<1,5 km del centroide)", d < 1.5), ("anillo 1,5-3 km", (d >= 1.5) & (d < 3)),
               ("anillo 3-8 km", (d >= 3) & (d < 8)), ("anillo 8-15 km", (d >= 8) & (d < 15))):
    if m.sum():
        p("%-32s n=%4d  I4 med %.1f max %.1f | I5 med %.1f max %.1f min %.1f | I4-I5 med %.2f max %.2f" % (
            nom, m.sum(), np.nanmedian(i4[m]), np.nanmax(i4[m]), np.nanmedian(i5[m]), np.nanmax(i5[m]), np.nanmin(i5[m]),
            np.nanmedian(btd[m]), np.nanmax(btd[m])))
# píxeles más calientes en I4 dentro de 3 km
m = d < 3
idx = np.argsort(-np.nan_to_num(i4[m], nan=-1))[:8]
p("8 píxeles I más tibios en I4 a < 3 km (lat, lon, I4, I5, I4-I5, km):")
for j in idx:
    p("  %.4f %.4f  %.1f  %.1f  %.2f  %.2f" % (la[m][j], lo[m][j], i4[m][j], i5[m][j], btd[m][j], d[m][j]))
# correlación I4 contra I5 en 8 km: superficie da pendiente ~1 (los dos suben); nube fina da I4 sube con I5 plano o bajando
m8 = (d < 8) & np.isfinite(i4) & np.isfinite(i5)
p("pendiente I4 contra I5 (<8 km): %.2f, r = %.2f" % (np.polyfit(i5[m8], i4[m8], 1)[0], np.corrcoef(i5[m8], i4[m8])[0, 1]))
# DNB
dn = []
for t in TS:
    la2 = leer("GDNBO", "Latitude", t); lo2 = leer("GDNBO", "Longitude", t); r = leer("SVDNB", "Radiance", t)
    lz = leer("GDNBO", "LunarZenithAngle", t)
    if la2 is None or r is None:
        continue
    f = glob.glob(os.path.join(D, "GDNBO_%s_d20260731_%s_*.h5" % (SAT, t)))[0]
    with h5py.File(f, "r") as h:
        g = [k for k in h["All_Data"]][0]
        mif = h["All_Data"][g].get("MoonIllumFraction")
        mif = None if mif is None else float(np.ravel(mif[()])[0])
    dn.append((la2.ravel(), lo2.ravel(), r.ravel(), lz.ravel(), mif))
if dn:
    la2 = np.concatenate([x[0] for x in dn]); lo2 = np.concatenate([x[1] for x in dn]); r = np.concatenate([x[2] for x in dn])
    lz = np.concatenate([x[3] for x in dn]); d2 = km(la2, lo2)
    m = d2 < 20
    p("DNB: fracción de luna iluminada", [x[4] for x in dn], "| cenit lunar mediano %.1f" % np.nanmedian(lz[m]))
    for nom, mm in (("parche", d2 < 1.5), ("1,5-3 km", (d2 >= 1.5) & (d2 < 3)), ("3-8 km", (d2 >= 3) & (d2 < 8)),
                    ("8-15 km", (d2 >= 8) & (d2 < 15))):
        p("DNB %-10s n=%4d radiancia med %.3e p10 %.3e p90 %.3e" % (nom, mm.sum(), np.nanmedian(r[mm]),
          np.nanpercentile(r[mm], 10), np.nanpercentile(r[mm], 90)))
open(TXT, "w", encoding="utf-8").write("\n".join(out) + "\n")

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ncol = 4 if dn else 3
fig, ax = plt.subplots(1, ncol, figsize=(5 * ncol, 5))
m = d < 15
for a, v, tit, cm in ((ax[0], i4, "I4 3,74 µm (K)", "inferno"), (ax[1], i5, "I5 11,45 µm (K)", "viridis"),
                      (ax[2], btd, "I4 - I5 (K)", "RdBu_r")):
    s = a.scatter(lo[m], la[m], c=v[m], s=6, cmap=cm, marker="s",
                  vmin=np.nanpercentile(v[m], 2), vmax=np.nanpercentile(v[m], 99.5))
    plt.colorbar(s, ax=a); a.set_title(tit)
if dn:
    mm = d2 < 15
    s = ax[3].scatter(lo2[mm], la2[mm], c=np.log10(np.clip(r[mm], 1e-11, None)), s=10, cmap="gray", marker="s")
    plt.colorbar(s, ax=ax[3]); ax[3].set_title("DNB log10 radiancia")
for a in ax:
    a.plot([q[1] for q in PIX], [q[0] for q in PIX], "c+", ms=8, label="píxeles publicados (750 m)")
    a.plot(-69.826374, -33.389044, "k^", ms=8, label="Tupungatito")
    a.set_aspect(1 / np.cos(np.radians(LAT0)))
ax[0].legend(fontsize=7, loc="lower left")
fig.suptitle("Tupungatito %s %s" % (SAT, ",".join(TS)))
fig.tight_layout(); fig.savefig(PNG, dpi=110)
print("png", PNG)
