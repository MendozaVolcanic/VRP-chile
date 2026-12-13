# -*- coding: utf-8 -*-
"""Búsqueda ciega de exceso térmico persistente bajo el umbral (S221, pieza 4): piloto en Cordón Caulle.

Reglas: PREREGISTRO.md de esta carpeta (escrito antes de calcular). Reusa sin modificar las funciones de
D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/v3_apilar.py (lectura de recortes, remuestreo a la grilla
VIIRS 375 de producción, BT) y sus recortes, en sólo lectura. Escribe sólo en esta carpeta.

Uso: python -I ciega.py   (escribe ciega_salida.txt, ciega_resumen.json, ciega_celdas.npz)
"""
import glob, importlib.util, io, json, math, os, sys, time
from datetime import datetime, timedelta
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
SV = "D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs"
spec = importlib.util.spec_from_file_location("v3", os.path.join(SV, "v3_apilar.py"))
V3 = importlib.util.module_from_spec(spec)
sys.argv = [sys.argv[0]]
spec.loader.exec_module(V3)          # sólo define funciones y carga la grilla y el DEM; main() no corre
mvc, G, ELEV, LATC, LONC = V3.mvc, V3.G, V3.ELEV, V3.LATC, V3.LONC
SAL = io.open(os.path.join(AQUI, "ciega_salida.txt"), "w", encoding="utf-8")


def log(*a):
    print(*a, file=SAL, flush=True)
    print(*a, flush=True)


VENTANA = ("2025-12-15", "2026-05-31")            # noche local, inclusive (preregistro)
CENTRO = (-40.495410, -72.160323)                 # centro del recorte de v1_leer.py
SEMI_KM = 12.0
CONOCIDOS = V3.DORSCH + V3.FOCOS                  # cinco campos de Dorsch 2003 y dos focos persistentes
VENT = V3.VENT
POS = {"Crater2011": VENT, "ElAzufral": (-40.5456, -72.1710), "LasSopas": (-40.495410, -72.160323)}
EXTRA = {"LosVenados": (-40.47244, -72.19473), "Trahuilco": (-40.45212, -72.2547)}
P_UMBRAL, F_MIN, N_MIN = 99.5, 0.6, 40


def noche_de(t):
    return (datetime.strptime(str(t)[:16], "%Y-%m-%dT%H:%M") - timedelta(hours=12)).date()


def agua_mask():
    from matplotlib.path import Path as MP
    gj = json.load(open("D:/vrp-trabajo/temporales/s221/areas/datos/agua/PuyehueCordonCaulle.geojson", encoding="utf-8"))
    dentro = np.zeros(LATC.shape, bool)
    pts = np.column_stack([LONC.ravel(), LATC.ravel()])
    for f in gj["features"]:
        g = f["geometry"]
        for anillos in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            m = MP(np.asarray(anillos[0])).contains_points(pts)
            for h in anillos[1:]:
                m &= ~MP(np.asarray(h)).contains_points(pts)
            dentro |= m.reshape(LATC.shape)
    return dentro


def bosque_mask():
    from matplotlib.path import Path as MP
    gj = json.load(open("D:/vrp-trabajo/temporales/s221/areas/vegetacion/PuyehueCordonCaulle.geojson", encoding="utf-8"))
    dentro = np.zeros(LATC.shape, bool)
    pts = np.column_stack([LONC.ravel(), LATC.ravel()])
    for f in gj["features"]:
        a = f["geometry"]["coordinates"]
        m = MP(np.asarray(a[0])).contains_points(pts)
        for h in a[1:]:
            m &= ~MP(np.asarray(h)).contains_points(pts)
        dentro |= m.reshape(LATC.shape)
    return dentro


def dilatar(m, n=1):
    out = m.copy()
    for _ in range(n):
        o = out.copy()
        o[1:, :] |= out[:-1, :]; o[:-1, :] |= out[1:, :]; o[:, 1:] |= out[:, :-1]; o[:, :-1] |= out[:, 1:]
        out = o
    return out


def main():
    t_ini = time.time()
    arch = sorted(glob.glob(os.path.join(SV, "recortes", "*.npz")))
    sel = []
    for a in arch:
        z = np.load(a)
        n = noche_de(z["t"]).isoformat()
        if VENTANA[0] <= n <= VENTANA[1]:
            sel.append((a, n, str(z["plat"]), float(np.nanmedian(z["sensor_zenith"]))))
    log(f"recortes en la ventana {VENTANA}: {len(sel)} de {len(arch)}")
    # celdas dentro del recorte y a >= 1 km del borde
    dlat = np.abs(LATC - CENTRO[0]) * 111.2
    dlon = np.abs(LONC - CENTRO[1]) * 111.2 * math.cos(math.radians(CENTRO[0]))
    interior = (dlat <= SEMI_KM - 1) & (dlon <= SEMI_KM - 1)
    agua = agua_mask()
    agua_m = dilatar(agua, 1)
    bosque = bosque_mask()
    idx = np.argwhere(interior & np.isfinite(ELEV))
    log(f"celdas a analizar (dentro del recorte, a >= 1 km del borde): {len(idx)}")
    # controles de cada celda (preregistro)
    lejos_conocidos = np.ones(LATC.shape, bool)
    for q in CONOCIDOS:
        lejos_conocidos &= V3.dist(LATC, LONC, q) >= 1.5
    lejos_conocidos &= V3.dist(LATC, LONC, VENT) >= 4
    cubierta = (dlat <= SEMI_KM) & (dlon <= SEMI_KM)
    ctrl = []
    for f, k in idx:
        d = V3.dist(LATC, LONC, (LATC[f, k], LONC[f, k]))
        m = cubierta & lejos_conocidos & (np.abs(ELEV - ELEV[f, k]) <= 100) & (d >= 4) & (d <= 12)
        ctrl.append(np.flatnonzero(m))
    nctrl = np.array([len(c) for c in ctrl])
    log(f"controles por celda: mediana {np.median(nctrl):.0f}, mínimo {nctrl.min()}, celdas con < 20 controles {int((nctrl < 20).sum())}")
    N = len(idx)
    flat = idx[:, 0] * LATC.shape[1] + idx[:, 1]
    D = np.full((N, len(sel)), np.nan, np.float32)
    meta = []
    for j, (a, noche, plat, cen) in enumerate(sel):
        C = V3.campos(np.load(a))
        X = C["BT_I04-I05"].ravel()
        I5 = C["BT_I05"].ravel()
        for i in range(N):
            c = ctrl[i]
            if len(c) < 20:
                continue
            ci5 = I5[c]
            med5 = np.nanmedian(ci5)
            okc = np.isfinite(ci5) & (ci5 >= med5 - 8)
            x5 = I5[flat[i]]
            if not np.isfinite(x5) or x5 < med5 - 8 or okc.mean() < 0.5:
                continue
            D[i, j] = X[flat[i]] - np.nanmedian(X[c[okc]])
        meta.append({"noche": noche, "plat": plat, "cenit": cen})
        if j % 50 == 0:
            log(f"  pasada {j + 1} de {len(sel)} ({time.time() - t_ini:.0f} s)")
    par = np.array([datetime.fromisoformat(m["noche"]).toordinal() % 2 == 0 for m in meta])
    cen = np.array([m["cenit"] for m in meta])
    plat = np.array([m["plat"] for m in meta])
    valid = np.isfinite(D)
    nA, nB = (valid & par).sum(1), (valid & ~par).sum(1)
    with np.errstate(invalid="ignore"):
        m_all = np.nanmean(D, 1)
        mA = np.nanmean(np.where(par, D, np.nan), 1)
        mB = np.nanmean(np.where(~par, D, np.nan), 1)
        fpos = np.nansum(D > 0, 1) / valid.sum(1)
    ok = (nA >= N_MIN) & (nB >= N_MIN)
    lat, lon = LATC.ravel()[flat], LONC.ravel()[flat]
    dmin_con = np.min([V3.dist(lat, lon, q) for q in CONOCIDOS + [VENT]], axis=0)
    nulo = ok & (dmin_con >= 3) & ~agua_m.ravel()[flat]
    QA, QB = np.percentile(mA[nulo], P_UMBRAL), np.percentile(mB[nulo], P_UMBRAL)
    cand = ok & (mA > QA) & (mB > QB) & (fpos >= F_MIN) & ~agua.ravel()[flat]
    log(f"celdas con >= {N_MIN} pasadas válidas por mitad: {int(ok.sum())}; conjunto nulo: {int(nulo.sum())}")
    log(f"umbrales (percentil {P_UMBRAL} del nulo): m_A {QA:.3f} K, m_B {QB:.3f} K; candidatas: {int(cand.sum())}")
    # secundario: p empírico contra el nulo y Benjamini-Hochberg
    null_m = np.sort(m_all[nulo])
    p = np.ones(N)
    p[ok] = 1 - np.searchsorted(null_m, m_all[ok], side="left") / len(null_m)
    p = np.maximum(p, 1.0 / (len(null_m) + 1))
    orden = np.argsort(p[ok]); pk = p[ok][orden]; nn = len(pk)
    bh_ok = pk <= 0.05 * (np.arange(1, nn + 1) / nn)
    kmax = np.max(np.nonzero(bh_ok)[0]) + 1 if bh_ok.any() else 0
    bh = np.zeros(N, bool); ii = np.flatnonzero(ok)[orden[:kmax]]; bh[ii] = True
    log(f"secundario BH q 0,05: {int(bh.sum())} celdas; coinciden con el primario: {int((bh & cand).sum())}")
    # sitios: candidatas 8-conexas
    G2 = -np.ones(LATC.shape, int); G2.ravel()[flat[cand]] = np.flatnonzero(cand)
    visto, sitios = set(), []
    pend = list(np.flatnonzero(cand))
    pos = {int(i): (idx[i, 0], idx[i, 1]) for i in pend}
    for i0 in pend:
        if i0 in visto:
            continue
        pila, grupo = [i0], []
        while pila:
            i = pila.pop()
            if i in visto:
                continue
            visto.add(i); grupo.append(i)
            f, k = pos[i]
            for df in (-1, 0, 1):
                for dk in (-1, 0, 1):
                    ff, kk = f + df, k + dk
                    if 0 <= ff < G2.shape[0] and 0 <= kk < G2.shape[1] and G2[ff, kk] >= 0 and G2[ff, kk] not in visto:
                        pila.append(int(G2[ff, kk]))
        sitios.append(grupo)
    # pendiente y orientación del DEM (celdas de 375 m)
    gfila, gx = np.gradient(ELEV, 375.0)                    # filas de NORTE a sur (lat[0,0] > lat[-1,0]), columnas oeste a este
    gn = -gfila                                             # gradiente hacia el norte
    pend_deg = np.degrees(np.arctan(np.hypot(gx, gn)))
    aspecto = (np.degrees(np.arctan2(-gx, -gn)) + 360) % 360  # rumbo hacia donde baja la ladera (0 = norte)
    res_sitios = []
    for g in sorted(sitios, key=lambda g: -max(m_all[g])):
        i = max(g, key=lambda i: m_all[i]); f, k = idx[i]
        dd = {n: float(V3.dist(lat[i], lon[i], q)) for n, q in {**POS, **EXTRA}.items()}
        cercano = min(dd, key=dd.get)
        sub = {}
        for nom, msk in (("cenit<=40", cen <= 40), ("cenit>40", cen > 40), ("NOAA-20", plat == "VJ1"), ("NOAA-21", plat == "VJ2")):
            v = D[i, msk]; v = v[np.isfinite(v)]
            sub[nom] = [int(len(v)), round(float(v.mean()), 3) if len(v) else None]
        res_sitios.append({"lat": round(float(lat[i]), 5), "lon": round(float(lon[i]), 5), "celdas": len(g),
                           "m_K": round(float(m_all[i]), 3), "mA": round(float(mA[i]), 3), "mB": round(float(mB[i]), 3),
                           "f_pos": round(float(fpos[i]), 2), "n_validas": int(valid[i].sum()), "alt_m": round(float(ELEV[f, k])),
                           "en_nulo": bool(nulo[i]), "cercano": cercano, "dist_cercano_km": round(dd[cercano], 2),
                           "bosque": bool(bosque[f, k]), "agua_375m": bool(agua_m[f, k]), "pendiente_deg": round(float(pend_deg[f, k]), 1),
                           "ladera_norte": bool(pend_deg[f, k] > 5 and (aspecto[f, k] >= 315 or aspecto[f, k] <= 45)),
                           "subconjuntos": sub, "bh": bool(bh[i]), "celdas_ij": [[int(idx[j, 0]), int(idx[j, 1])] for j in g]})
    # control positivo: celda del punto o vecina
    log("\nControl positivo (celda del punto o una de sus 8 vecinas es candidata):")
    for n, q in {**POS, **EXTRA}.items():
        f, k = mvc.celda_de(G, *q)
        vecinas = [(f + a, k + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        hit = [i for i in np.flatnonzero(cand) if (idx[i, 0], idx[i, 1]) in vecinas]
        i0 = np.flatnonzero((idx[:, 0] == f) & (idx[:, 1] == k))
        mm = float(m_all[i0[0]]) if len(i0) else float("nan")
        log(f"  {n}{' (extra, no control)' if n in EXTRA else ''}: {'SALE' if hit else 'NO sale'}; m de su celda {mm:+.3f} K"
            + (f", mA {float(mA[i0[0]]):+.3f}, mB {float(mB[i0[0]]):+.3f}, f {float(fpos[i0[0]]):.2f}" if len(i0) else ""))
    log(f"\nSitios candidatos: {len(res_sitios)}; dentro del conjunto nulo (a >= 3 km de todo lo conocido): "
        f"{sum(s['en_nulo'] for s in res_sitios)}")
    for s in res_sitios:
        log(f"  {s['lat']}, {s['lon']} | {s['celdas']} celdas | m {s['m_K']:+.3f} K (A {s['mA']:+.3f}, B {s['mB']:+.3f}) | f {s['f_pos']} | "
            f"{s['alt_m']} m | {s['cercano']} a {s['dist_cercano_km']} km | nulo {s['en_nulo']} | bosque {s['bosque']} | "
            f"agua<375m {s['agua_375m']} | pend {s['pendiente_deg']}° | ladera N {s['ladera_norte']} | {s['subconjuntos']}")
    log(f"\nTiempo: {time.time() - t_ini:.0f} s; recortes leídos del disco: {sum(os.path.getsize(a) for a, *_ in sel) / 1e6:.1f} MB; "
        f"0 bytes descargados (recortes de la etapa 2b)")
    json.dump({"ventana": VENTANA, "n_pasadas": len(sel), "n_celdas": int(N), "n_ok": int(ok.sum()), "n_nulo": int(nulo.sum()),
               "umbral_A": float(QA), "umbral_B": float(QB), "n_candidatas": int(cand.sum()), "n_bh": int(bh.sum()),
               "sitios": res_sitios}, open(os.path.join(AQUI, "ciega_resumen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    np.savez_compressed(os.path.join(AQUI, "ciega_celdas.npz"), lat=lat, lon=lon, m=m_all, mA=mA, mB=mB, f=fpos, ok=ok,
                        nulo=nulo, cand=cand, bh=bh, nA=nA, nB=nB)


if __name__ == "__main__":
    main()
