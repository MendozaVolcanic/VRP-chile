# -*- coding: utf-8 -*-
"""S223 Callaqui, paso 2: posiciones de las pasadas con detección, distancia a la fumarola, nulo y agua.

Sigue PREREGISTRO.md (escrito antes de leer las posiciones). Entradas en datos/ (copias de origin/main c889efcb):
historia_34_Callaqui.json, sombra_34_Callaqui.json, agua_Callaqui.geojson, repo/ (código de la vía para las cajas),
dem/cop30.tif (Copernicus GLO-30). Fumarola F: salidas/fumarola_mapa.csv (s01).

Salidas: salidas/pasadas_callaqui.csv (una fila por pasada con detección), salidas/s02_salida.txt
"""
import csv, io, json, math, os, sys
from datetime import datetime, timedelta
import numpy as np
import rasterio
from pyproj import Transformer
from shapely.geometry import Point, shape
from shapely.ops import unary_union, transform as sh_transform

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
BASE = os.path.dirname(os.path.abspath(__file__))
DAT = os.path.join(BASE, "datos")
OUT = os.path.join(BASE, "salidas")
sys.path.insert(0, os.path.join(DAT, "repo"))
from pipeline import mirova_v750_codigo as via  # noqa: E402

NSIM = 10000
SEMILLA = 223
R_K = 1.0
def _punto_yaml():
    """Punto de Callaqui en volcanoes.yaml de origin/main (S190: ficha RNVV, -37,93). Es el cráter que recibe caja_v375
    cuando el yaml no trae vent_lat (pipeline/process_viirs.py:781). Se lee del archivo: una versión anterior de este
    script lo tenía escrito a mano con el valor viejo de GVP (-37,92), error que encontró el verificador (H4)."""
    import yaml
    for v in yaml.safe_load(open(os.path.join(DAT, "repo", "volcanoes.yaml"), encoding="utf-8"))["volcanoes"]:
        if v["name"] == "Callaqui":
            return float(v["lat"]), float(v["lon"])


YAML_PT = _punto_yaml()
C_PT = (-37.93, -71.45)


def hav(a1, o1, a2, o2):
    r = np.pi / 180
    a1, o1, a2, o2 = map(np.asarray, (a1, o1, a2, o2))
    x = np.sin((a2 - a1) * r / 2) ** 2 + np.cos(a1 * r) * np.cos(a2 * r) * np.sin((o2 - o1) * r / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(x))


def familia(s):
    return "MODIS" if s.startswith("MODIS") else ("V750" if s.endswith("_750") else "V375")


def fumarola():
    for r in csv.DictReader(open(os.path.join(OUT, "fumarola_mapa.csv"), encoding="utf-8")):
        if r["variante"] == "media":
            return float(r["lat_wgs84"]), float(r["lon_wgs84"])


def cumbre():
    with rasterio.open(os.path.join(DAT, "dem", "cop30.tif")) as s:
        r0, c0 = s.index(-71.53, -37.865); r1, c1 = s.index(-71.37, -37.975)
        a = s.read(1, window=((r0, r1), (c0, c1)))
        i, j = np.unravel_index(np.argmax(a), a.shape)
        lon, lat = s.xy(r0 + i, c0 + j)
        return float(lat), float(lon), float(a[i, j])


def cota(lats, lons):
    with rasterio.open(os.path.join(DAT, "dem", "cop30.tif")) as s:
        return [float(v[0]) for v in s.sample(list(zip(lons, lats)))]


def cajas():
    """Extensión (en UTM de la grilla) de la caja sensible de cada familia, celda por celda desde el código."""
    out = {}
    for fam, paso, lado, anillo in (("V750", 750.0, 7, 21), ("MODIS", 1000.0, 5, 15), ("V375", 375.0, 13, None)):
        g = via.grilla_del_volcan("Callaqui", paso_m=paso)
        if fam == "V375":
            b = via.caja_v375(g, YAML_PT[0], YAML_PT[1])
        else:
            b = via.caja_roi("def", n=g["n"], lado_sensible=lado, lado_anillo=anillo, paso_m=paso)
        f, c = np.where(b == 2)
        xs = g["ul_x"] + paso * (c + 0.5); ys = g["ul_y"] - paso * (f + 0.5)
        out[fam] = dict(epsg=g["epsg"], x0=xs.min() - paso / 2, x1=xs.max() + paso / 2,
                        y0=ys.min() - paso / 2, y1=ys.max() + paso / 2, n=int((b == 2).sum()))
    return out


def leer():
    vistos, filas = set(), []
    for fuente in ("historia_34", "sombra_34"):
        recs = json.load(open(os.path.join(DAT, f"{fuente}_Callaqui.json"), encoding="utf-8"))["records"]
        for r in recs:
            k = (r["sensor"], r["datetime_utc"][:16])
            if k in vistos:
                continue
            vistos.add(k)
            pc = r.get("primary_cluster") or {}
            if not (pc.get("vrp_mw") and pc["vrp_mw"] > 0):
                continue
            d = r.get("diag_codigo_mirova") or {}
            pcd = pc.get("centroid_dist_km")
            filas.append(dict(fuente=fuente, sensor=r["sensor"], familia=familia(r["sensor"]),
                              datetime_utc=r["datetime_utc"][:16], dayflag=d.get("dayflag"),
                              noche=str((datetime.strptime(r["datetime_utc"][:16], "%Y-%m-%d %H:%M") - timedelta(hours=12)).date()),
                              vrp_mw=pc["vrp_mw"], n_pix=pc.get("n_pixels"), pc_dist_km=pcd,
                              lat=r.get("final_hotspot_lat"), lon=r.get("final_hotspot_lon"),
                              fh_source=r.get("final_hotspot_source"), cenit=r.get("sensor_zenith_deg"),
                              publicada=int(pcd is not None and pcd <= 5.0)))
    return filas


def main():
    F = fumarola(); S = cumbre(); cj = cajas()
    filas = leer()
    agua_g = json.load(open(os.path.join(DAT, "agua_Callaqui.geojson"), encoding="utf-8"))
    t_utm = Transformer.from_crs(4326, 32719, always_xy=True)
    agua = unary_union([shape(f["geometry"]) for f in agua_g["features"]])
    agua_u = sh_transform(lambda x, y, z=None: t_utm.transform(x, y), agua)
    for r in filas:
        r["dF_km"] = round(float(hav(r["lat"], r["lon"], *F)), 3)
        r["dS_km"] = round(float(hav(r["lat"], r["lon"], S[0], S[1])), 3)
        r["dC_km"] = round(float(hav(r["lat"], r["lon"], *C_PT)), 3)
        x, y = t_utm.transform(r["lon"], r["lat"])
        r["d_agua_km"] = round(agua_u.distance(Point(x, y)) / 1000, 3)
    cotas = cota([r["lat"] for r in filas], [r["lon"] for r in filas])
    for r, z in zip(filas, cotas):
        r["cota_m"] = round(z, 0)
    campos = list(filas[0].keys())
    with open(os.path.join(OUT, "pasadas_callaqui.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos); w.writeheader(); w.writerows(filas)

    L = [f"F (fumarola, media de variantes) = {F}; S (cumbre DEM) = ({S[0]:.5f}, {S[1]:.5f}) {S[2]:.0f} m; C = {C_PT}",
         f"F-S {float(hav(*F, S[0], S[1])):.3f} km; F-C {float(hav(*F, *C_PT)):.3f} km; S-C {float(hav(S[0], S[1], *C_PT)):.3f} km",
         f"cajas sensibles: " + "; ".join(f"{k} {v['n']} celdas, {(v['x1']-v['x0'])/1000:.3f} x {(v['y1']-v['y0'])/1000:.3f} km" for k, v in cj.items()),
         f"pasadas con primary_cluster.vrp_mw > 0: {len(filas)}"]
    fh = {}
    for r in filas:
        fh[r["fh_source"]] = fh.get(r["fh_source"], 0) + 1
    L.append(f"final_hotspot_source: {fh}")
    for etq, sel in (("TODAS (vrp>0)", lambda r: True), ("PUBLICADAS (<=5 km)", lambda r: r["publicada"] == 1),
                     ("PUBLICADAS NOCTURNAS (conjunto principal)", lambda r: r["publicada"] == 1 and r["dayflag"] == 0)):
        g = [r for r in filas if sel(r)]
        L.append(f"\n== {etq}: {len(g)} pasadas, {len(set(r['noche'] for r in g))} fechas")
        for fam in ("MODIS", "V750", "V375", "todas"):
            gg = g if fam == "todas" else [r for r in g if r["familia"] == fam]
            if not gg:
                L.append(f"  {fam}: 0"); continue
            dF = np.array([r["dF_km"] for r in gg]); dS = np.array([r["dS_km"] for r in gg]); dC = np.array([r["dC_km"] for r in gg])
            la = np.median([r["lat"] for r in gg]); lo = np.median([r["lon"] for r in gg])
            L.append(f"  {fam}: n={len(gg)}; mediana dF {np.median(dF):.3f} km, dS {np.median(dS):.3f}, dC {np.median(dC):.3f}; "
                     f"K(<=1 km de F) {int((dF <= R_K).sum())}; posición mediana ({la:.5f}, {lo:.5f}) a {float(hav(la, lo, *F)):.3f} km de F; "
                     f"agua a <=1 km: {sum(r['d_agua_km'] <= 1 for r in gg)}; dist mín al agua {min(r['d_agua_km'] for r in gg):.2f} km; "
                     f"VRP mediana {np.median([r['vrp_mw'] for r in gg]):.4f} MW; cota mediana {np.median([r['cota_m'] for r in gg]):.0f} m")

    # ---------------- nulo ----------------
    P = [r for r in filas if r["publicada"] == 1 and r["dayflag"] == 0]
    rng = np.random.default_rng(SEMILLA)
    t_inv = {}
    obs_d = float(np.median([r["dF_km"] for r in P])); obs_k = int(sum(r["dF_km"] <= R_K for r in P))
    fams = [r["familia"] for r in P]
    sims_d1, sims_k1, sims_d2, sims_k2 = [], [], [], []
    xc, yc = t_utm.transform(C_PT[1], C_PT[0])
    inv = Transformer.from_crs(32719, 4326, always_xy=True)
    for s in range(NSIM):
        xs = np.empty(len(P)); ys = np.empty(len(P))
        for i, fam in enumerate(fams):
            b = cj[fam]
            xs[i] = rng.uniform(b["x0"], b["x1"]); ys[i] = rng.uniform(b["y0"], b["y1"])
        lo, la = inv.transform(xs, ys)
        d = hav(la, lo, *F); sims_d1.append(np.median(d)); sims_k1.append(int((d <= R_K).sum()))
        rr = 5000 * np.sqrt(rng.uniform(0, 1, len(P))); th = rng.uniform(0, 2 * np.pi, len(P))
        lo, la = inv.transform(xc + rr * np.cos(th), yc + rr * np.sin(th))
        d = hav(la, lo, *F); sims_d2.append(np.median(d)); sims_k2.append(int((d <= R_K).sum()))
    sims_d1, sims_k1, sims_d2, sims_k2 = map(np.array, (sims_d1, sims_k1, sims_d2, sims_k2))
    L.append(f"\n== NULO ({NSIM} sim, semilla {SEMILLA}) sobre el conjunto principal, n={len(P)}")
    L.append(f"  observado: D_med {obs_d:.3f} km, K {obs_k}")
    for nom, sd, sk in (("N1 caja sensible", sims_d1, sims_k1), ("N2 disco 5 km", sims_d2, sims_k2)):
        pd_ = (np.sum(sd <= obs_d) + 1) / (NSIM + 1); pk = (np.sum(sk >= obs_k) + 1) / (NSIM + 1)
        L.append(f"  {nom}: D_med simulada mediana {np.median(sd):.3f} km (p1 {np.percentile(sd,1):.3f}); "
                 f"K simulado mediana {np.median(sk):.0f} (p99 {np.percentile(sk,99):.0f}); p_D {pd_:.4f}; p_K {pk:.4f}")
    # ---------------- nulo por sitio (POSTERIOR al preregistro, por el hallazgo H1 del verificador) ----------------
    # POR QUÉ: 7 de las 8 pasadas cercanas a F son las mismas dos celdas vistas en noches distintas. Que se repitan mide
    # persistencia (ya medida en S222), no que estén en F. Para «¿la fuente está en F?» la unidad es el sitio distinto
    # (familia, lat, lon). Mismo nulo N1 (caja sensible de su familia), una posición por sitio.
    sitios = sorted({(r["familia"], r["lat"], r["lon"]) for r in P})
    dsit = np.array([float(hav(la, lo, *F)) for _, la, lo in sitios])
    ks_obs = int((dsit <= R_K).sum()); ds_obs = float(np.median(dsit))
    rng2 = np.random.default_rng(SEMILLA + 1)
    ks, dss = [], []
    for s_ in range(NSIM):
        xs = np.array([rng2.uniform(cj[f]["x0"], cj[f]["x1"]) for f, _, _ in sitios])
        ys = np.array([rng2.uniform(cj[f]["y0"], cj[f]["y1"]) for f, _, _ in sitios])
        lo, la = inv.transform(xs, ys)
        d = hav(la, lo, *F); ks.append(int((d <= R_K).sum())); dss.append(float(np.median(d)))
    ks, dss = np.array(ks), np.array(dss)
    L.append(f"\n== NULO POR SITIO (posterior al preregistro; {NSIM} sim, semilla {SEMILLA + 1})")
    L.append(f"  sitios distintos: {len(sitios)} ({', '.join(f'{f}:{d:.2f} km' for (f, _, _), d in zip(sitios, dsit))})")
    L.append(f"  observado: K_sitio {ks_obs}, mediana {ds_obs:.3f} km; p_K {(np.sum(ks >= ks_obs) + 1) / (NSIM + 1):.4f}, "
             f"p_D {(np.sum(dss <= ds_obs) + 1) / (NSIM + 1):.4f}")
    v375 = [d for (f, _, _), d in zip(sitios, dsit) if f == "V375"]
    b = cj["V375"]; gx = np.arange(b["x0"] + 187.5, b["x1"], 375.0); gy = np.arange(b["y0"] + 187.5, b["y1"], 375.0)
    GX, GY = np.meshgrid(gx, gy); lo, la = inv.transform(GX.ravel(), GY.ravel())
    q = float(np.mean(hav(la, lo, *F) <= R_K))
    from scipy.stats import binom
    k5 = int(sum(d <= R_K for d in v375))
    L.append(f"  sólo sitios V375: {k5} de {len(v375)} a <= 1 km de F; fracción de celdas de la caja a <= 1 km de F q = {q:.3f}; "
             f"binomial P(X >= {k5}) = {binom.sf(k5 - 1, len(v375), q):.4f}")
    txt = "\n".join(L)
    open(os.path.join(OUT, "s02_salida.txt"), "w", encoding="utf-8").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
