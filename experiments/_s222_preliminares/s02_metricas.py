# -*- coding: utf-8 -*-
"""S222 preliminares, paso 2: metricas por deteccion publicada y por volcan.

Entrada: salidas/pasadas.csv y salidas/pixeles.csv (s01_extraer.py), datos/frontend/agua/<V>.geojson (capa JRC del
tablero), datos/volcanoes.yaml.

Por deteccion publicada nocturna (dayflag 0, publicada 1):
  - fuente fija: cuantas NOCHES distintas del mismo volcan tienen una publicada con maximo a R_FIJA km o menos de este maximo.
  - replica independiente (A109): otra pasada VALIDA del mismo volcan, la misma noche, de otro sobrepaso (otro satelite
    u otra hora, > 10 min), con algun pixel alertado a R_REPLICA km o menos del maximo; se cuenta tambien cuantas
    detecciones tenian al menos una pasada independiente valida disponible (denominador honesto).
  - replica de banda: mismo satelite y misma hora, otra familia (V375 contra V750), pixel a R_REPLICA km o menos.
  - agua: fraccion de la celda del maximo (lado 0,375 / 0,75 / 1 km) cubierta por agua JRC >= 50 %, misma cuenta que
    frontend/agua.js (fraccionAgua); sobre agua si >= 0,5.
  - vecino: el maximo esta mas cerca de otro volcan de volcanoes.yaml que del propio.
  - firmas S190 (experiments/_s190_escenarios_fp): borde de barrido (cenit >= 55 y 1 pixel), escena incompleta
    (celdas_sin_dato > 0 o L_bk == 0), nieve/gradiente (n_abs 0, < 1 MW, t_bg < 255 K, dT < 8 K), solo contraste
    (n_abs == 0, es decir ningun pixel paso el umbral absoluto de NTI).
Umbrales declarados aqui, antes de mirar resultados por volcan: R_FIJA = 1,0 km, R_REPLICA = 1,5 km.

Salidas: salidas/det_publicadas.csv, salidas/resumen_volcan.csv, salidas/s02_salida.txt
"""
import csv, json, math, os, sys, io
from collections import defaultdict
from datetime import datetime
import pandas as pd
import numpy as np

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "salidas")
AGUA = os.path.join(BASE, "datos", "frontend", "agua")
R_FIJA = 1.0
R_REPLICA = 1.5
KM_POR_GRADO = 111.32


def hav(a1, o1, a2, o2):
    r = math.pi / 180
    x = math.sin((a2 - a1) * r / 2) ** 2 + math.cos(a1 * r) * math.cos(a2 * r) * math.sin((o2 - o1) * r / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(x))


# ---- agua: puerto de frontend/agua.js (fraccionAgua, areaRecortada) ----
_capas = {}


def capa(v):
    if v not in _capas:
        p = os.path.join(AGUA, v + ".geojson")
        if not os.path.exists(p):
            _capas[v] = None
        else:
            g = json.load(open(p, encoding="utf-8"))
            idx = []
            for f in g.get("features", []):
                geo = f.get("geometry") or {}
                polys = [geo["coordinates"]] if geo.get("type") == "Polygon" else geo.get("coordinates", []) if geo.get("type") == "MultiPolygon" else []
                for an in polys:
                    if an:
                        xs = [p_[0] for p_ in an[0]]; ys = [p_[1] for p_ in an[0]]
                        idx.append((an, (min(xs), min(ys), max(xs), max(ys))))
            _capas[v] = (g.get("properties", {}), idx)
    return _capas[v]


def area_recortada(an, x0, y0, x1, y1):
    pts = an
    dentro = [lambda p: p[0] >= x0, lambda p: p[0] <= x1, lambda p: p[1] >= y0, lambda p: p[1] <= y1]
    cortes = [lambda a, b: [x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / (b[0] - a[0])],
              lambda a, b: [x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / (b[0] - a[0])],
              lambda a, b: [a[0] + (b[0] - a[0]) * (y0 - a[1]) / (b[1] - a[1]), y0],
              lambda a, b: [a[0] + (b[0] - a[0]) * (y1 - a[1]) / (b[1] - a[1]), y1]]
    for k in range(4):
        if not pts:
            break
        sal = []
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            ia, ib = dentro[k](a), dentro[k](b)
            if ia:
                sal.append(a)
            if ia != ib:
                sal.append(cortes[k](a, b))
        pts = sal
    s = 0.0
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        s += a[0] * b[1] - b[0] * a[1]
    return abs(s) / 2


def fraccion_agua(v, lat, lon, lado):
    c = capa(v)
    if c is None:
        return None
    props, idx = c
    cos = math.cos(lat * math.pi / 180)
    hl = lado / 2 / KM_POR_GRADO; hn = lado / 2 / (KM_POR_GRADO * cos)
    x0, x1, y0, y1 = lon - hn, lon + hn, lat - hl, lat + hl
    if all(k in props for k in ("lat", "lon", "media_ventana_km")):
        vl = props["media_ventana_km"] / KM_POR_GRADO
        vn = props["media_ventana_km"] / (KM_POR_GRADO * math.cos(props["lat"] * math.pi / 180))
        if y0 < props["lat"] - vl or y1 > props["lat"] + vl or x0 < props["lon"] - vn or x1 > props["lon"] + vn:
            return None
    agua = 0.0
    for an, cj in idx:
        if cj[2] <= x0 or cj[0] >= x1 or cj[3] <= y0 or cj[1] >= y1:
            continue
        agua += area_recortada(an[0], x0, y0, x1, y1)
        for h in an[1:]:
            agua -= area_recortada(h, x0, y0, x1, y1)
    return min(1.0, max(0.0, agua / ((x1 - x0) * (y1 - y0))))


LADO = {"MODIS": 1.0, "V750": 0.75, "V375": 0.375}


def main():
    p = pd.read_csv(os.path.join(OUT, "pasadas.csv"), low_memory=False)
    px = pd.read_csv(os.path.join(OUT, "pixeles.csv"), low_memory=False)
    p["t"] = pd.to_datetime(p["datetime_utc"])
    noct = p[(p.dayflag == 0)].copy()
    pub = noct[noct.publicada == 1].copy()
    # pixeles por (volcan, sensor, datetime)
    pxg = {k: g[["lat", "lon"]].to_numpy() for k, g in px.groupby(["volcan", "sensor", "datetime_utc"])}
    # pasadas validas nocturnas por (volcan, noche)
    validas = {k: g for k, g in noct[noct.valida == 1].groupby(["volcan", "noche"])}
    filas = []
    for (grupo, v), g in pub.groupby(["grupo", "volcan"]):
        arr = g.reset_index(drop=True)
        lat = arr.pico_lat.to_numpy(); lon = arr.pico_lon.to_numpy(); noches = arr.noche.to_numpy()
        for i, r in arr.iterrows():
            # fuente fija
            ns = set()
            for j in range(len(arr)):
                if hav(lat[i], lon[i], lat[j], lon[j]) <= R_FIJA:
                    ns.add(noches[j])
            # replica independiente y de banda
            otras = validas.get((v, r.noche))
            n_ind = rep_ind = n_banda = rep_banda = 0
            if otras is not None:
                for _, o in otras.iterrows():
                    if o.sensor == r.sensor and o.datetime_utc == r.datetime_utc:
                        continue
                    dtm = abs((o.t - r.t).total_seconds()) / 60
                    mismo_sobrepaso = (o.satelite == r.satelite and dtm <= 10)
                    pts = pxg.get((v, o.sensor, o.datetime_utc))
                    hit = False
                    if pts is not None:
                        hit = any(hav(r.pico_lat, r.pico_lon, a, b) <= R_REPLICA for a, b in pts)
                    if mismo_sobrepaso:
                        n_banda += 1; rep_banda += int(hit)
                    else:
                        n_ind += 1; rep_ind += int(hit)
            fa = fraccion_agua(v, r.pico_lat, r.pico_lon, LADO[r.familia])
            filas.append(dict(grupo=grupo, volcan=v, sensor=r.sensor, familia=r.familia, datetime_utc=r.datetime_utc,
                              noche=r.noche, mes=int(r.datetime_utc[5:7]), vrp_mw=r.pc_vrp_mw, n_pix=r.n_pix,
                              pc_dist_km=r.pc_dist_km, pico_lat=r.pico_lat, pico_lon=r.pico_lon, pico_dist_km=r.pico_dist_km,
                              pico_bt_k=r.pico_bt_k, t_bg_k=r.t_bg_k, dT_pico_k=r.dT_pico_k, n_abs=r.n_abs,
                              cenit=r.cenit_sensor, celdas_sin_dato=r.celdas_sin_dato, L_bk=r.L_bk,
                              noches_fuente_fija=len(ns), n_ind_disp=n_ind, n_ind_rep=rep_ind,
                              n_banda_disp=n_banda, n_banda_rep=rep_banda,
                              frac_agua=None if fa is None else round(fa, 3),
                              sobre_agua=None if fa is None else int(fa >= 0.5),
                              vecino=r.vecino, pico_dist_vecino_km=r.pico_dist_vecino_km,
                              mas_cerca_vecino=r.pico_mas_cerca_de_vecino,
                              f_borde=int((r.cenit_sensor or 0) >= 55 and r.n_pix == 1),
                              f_incompleta=int((r.celdas_sin_dato or 0) > 0 or r.L_bk == 0),
                              f_solo_contraste=int(r.n_abs == 0),
                              f_nieve=int(r.n_abs == 0 and (r.pc_vrp_mw or 0) < 1 and pd.notna(r.t_bg_k) and r.t_bg_k < 255
                                          and pd.notna(r.dT_pico_k) and r.dT_pico_k < 8)))
    d = pd.DataFrame(filas)
    d.to_csv(os.path.join(OUT, "det_publicadas.csv"), index=False)
    # resumen por volcan
    nval = noct[noct.valida == 1].groupby(["grupo", "volcan"]).noche.nunique().rename("noches_validas")
    npas = noct[noct.valida == 1].groupby(["grupo", "volcan"]).size().rename("pasadas_validas")
    ndet_lejos = noct[(noct.vrp_mw > 0) & (noct.publicada == 0)].groupby(["grupo", "volcan"]).size().rename("det_no_publicadas")
    fecha = noct.groupby(["grupo", "volcan"]).agg(desde=("datetime_utc", "min"), hasta=("datetime_utc", "max"))
    rs = []
    for (grupo, v), g in d.groupby(["grupo", "volcan"]):
        top = g.noches_fuente_fija.max()
        disp = g[g.n_ind_disp > 0]
        bdisp = g[g.n_banda_disp > 0]
        rs.append(dict(grupo=grupo, volcan=v, publicadas=len(g), noches_pub=g.noche.nunique(),
                       vrp_mediana=round(g.vrp_mw.median(), 3), vrp_max=round(g.vrp_mw.max(), 3),
                       frac_1pix=round((g.n_pix == 1).mean(), 2), frac_abs=round((g.n_abs > 0).mean(), 2),
                       dT_mediana=round(g.dT_pico_k.median(), 1), max_noches_fuente_fija=int(top),
                       con_ind_disp=len(disp), con_ind_rep=int((disp.n_ind_rep > 0).sum()),
                       con_banda_disp=len(bdisp), con_banda_rep=int((bdisp.n_banda_rep > 0).sum()),
                       sobre_agua=int(g.sobre_agua.fillna(0).sum()), mas_cerca_vecino=int(g.mas_cerca_vecino.fillna(0).sum()),
                       f_borde=int(g.f_borde.sum()), f_incompleta=int(g.f_incompleta.sum()), f_nieve=int(g.f_nieve.sum()),
                       familias=",".join(f"{k}:{n}" for k, n in g.familia.value_counts().items())))
    R = pd.DataFrame(rs).set_index(["grupo", "volcan"])
    R = R.join(nval).join(npas).join(ndet_lejos).join(fecha).reset_index()
    R["det_no_publicadas"] = R["det_no_publicadas"].fillna(0).astype(int)
    R["tasa_noches_pub"] = (R.noches_pub / R.noches_validas).round(4)
    # volcanes preliminares sin ninguna publicada
    todos = sorted(noct[noct.grupo == "preliminar"].volcan.unique())
    sin = [v for v in todos if v not in set(R[R.grupo == "preliminar"].volcan)]
    R.to_csv(os.path.join(OUT, "resumen_volcan.csv"), index=False)
    with open(os.path.join(OUT, "s02_salida.txt"), "w", encoding="utf-8") as f:
        f.write(f"R_FIJA={R_FIJA} km, R_REPLICA={R_REPLICA} km\n")
        f.write(f"preliminares con datos nocturnos: {len(todos)}\n")
        f.write(f"preliminares sin ninguna publicada nocturna: {len(sin)}: {', '.join(sin)}\n")
        f.write(f"publicadas nocturnas preliminares: {int((d.grupo=='preliminar').sum())}; controles: {int((d.grupo=='control').sum())}\n")
        f.write("diurnas preliminares con deteccion en data/: " + str(int(((p.grupo=='preliminar')&(p.dayflag==1)&(p.vrp_mw>0)).sum())) + "\n\n")
        with pd.option_context("display.width", 250, "display.max_columns", 40, "display.max_rows", 200):
            f.write(R.sort_values(["grupo", "publicadas"], ascending=[False, False]).to_string(index=False))
    print(open(os.path.join(OUT, "s02_salida.txt"), encoding="utf-8").read())


if __name__ == "__main__":
    main()
