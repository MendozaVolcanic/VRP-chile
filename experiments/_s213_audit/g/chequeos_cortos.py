"""Chequeos cortos de unidades (frente G, auditoría S213). Uso: python chequeos_cortos.py <raiz_main>

C1. grillas_mirova.yaml: (x0, y0) en metros UTM contra (centro_lat, centro_lon) en grados, transformados con el epsg
    de la entrada; zona UTM del epsg contra la longitud; distancia de volcanoes.yaml (lat, lon) y del cráter (vent) al
    centro de la grilla en km; entradas sin gvp_id. Control positivo: la misma cuenta con el epsg de la zona vecina
    tiene que dar cientos de km de error.
C2. D15: ¿Distancia_km de MIROVA (latest_consolidado.csv de la base, filas con VRP > 0) cae en la red de distancias
    entre centros de celda sqrt(i^2 + j^2) x paso del sensor (0,375 / 0,75 / 1 km)? Se informa la fracción que cae a
    0,01 km o menos de un nodo, por sensor. Control negativo: la misma prueba con un paso falso (0,6 km) tiene que
    dar una fracción mucho menor.
C3. D20: temperatura de un píxel lleno que cruza u_abs = -0,7 y NTI de cuerpo negro a 270 y 300 K con la banda 31
    (11,03 um, la de la vía) y con la 32 (12,02 um, la del paper), Planck del .m.
"""
import csv
import io
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml
from pyproj import Transformer

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
raiz = Path(sys.argv[1])
sys.path.insert(0, str(raiz))
from pipeline import mirova_v750_codigo as MV  # noqa: E402
from pipeline.mirova_csv_loader import normalize_sensor  # noqa: E402

out = {}
# C1
g = yaml.safe_load((raiz / "pipeline/grillas_mirova.yaml").read_text(encoding="utf-8"))["volcanes"]
vy = {v["name"]: v for v in yaml.safe_load((raiz / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
filas, peor, sin_gvp, ctrl = [], 0.0, [], []
for nom, r in g.items():
    epsg = int(r["epsg"])
    x, y = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True).transform(r["centro_lon"], r["centro_lat"])
    err = math.hypot(x - r["x0"], y - r["y0"])
    peor = max(peor, err)
    zona = epsg % 100
    zona_lon = int((r["centro_lon"] + 180) // 6) + 1
    vecino = epsg + 1 if zona < 60 else epsg - 1
    xv, yv = Transformer.from_crs("EPSG:4326", f"EPSG:{vecino}", always_xy=True).transform(r["centro_lon"], r["centro_lat"])
    ctrl.append(math.hypot(xv - r["x0"], yv - r["y0"]) / 1000)
    v = vy.get(nom)
    d_vol = d_vent = None
    if v:
        d_vol = float(MV._haversine(np.array(float(v["lat"])), np.array(float(v["lon"])), r["centro_lat"], r["centro_lon"]))
        if v.get("vent_lat") is not None:
            d_vent = float(MV._haversine(np.array(float(v["vent_lat"])), np.array(float(v["vent_lon"])),
                                         r["centro_lat"], r["centro_lon"]))
    if "gvp_id" not in r:
        sin_gvp.append(nom)
    filas.append({"volcan": nom, "epsg": epsg, "err_x0y0_m": round(err, 2), "zona_epsg": zona, "zona_por_lon": zona_lon,
                  "dist_volcanoes_yaml_km": None if d_vol is None else round(d_vol, 3),
                  "dist_vent_km": None if d_vent is None else round(d_vent, 3), "en_volcanoes_yaml": v is not None,
                  "inner_radius_km": (v or {}).get("inner_radius_km"), "roi_v750": r.get("roi_v750", "def"),
                  "roi_modis": r.get("roi_modis", "def")})
out["C1"] = {"n_grillas": len(g), "peor_err_x0y0_m": round(peor, 2),
             "zona_distinta_de_la_longitud": [f["volcan"] for f in filas if f["zona_epsg"] != f["zona_por_lon"]],
             "dist_volcan_al_centro_km_max": max((f["dist_volcanoes_yaml_km"] or 0) for f in filas),
             "mayores_a_1km": [(f["volcan"], f["dist_volcanoes_yaml_km"], f["dist_vent_km"]) for f in filas
                               if (f["dist_volcanoes_yaml_km"] or 0) > 1 or (f["dist_vent_km"] or 0) > 1],
             "no_estan_en_volcanoes_yaml": [f["volcan"] for f in filas if not f["en_volcanoes_yaml"]],
             "volcanoes_yaml_sin_grilla": sorted(set(vy) - set(g)),
             "sin_gvp_id": sin_gvp, "control_positivo_epsg_vecino_err_km_min": round(min(ctrl), 1)}
(Path(sys.argv[2]) / "grillas_tabla.json").write_text(json.dumps(filas, ensure_ascii=False, indent=1), encoding="utf-8")

# C2
paso = {"VIIRS375": 0.375, "VIIRS750": 0.75, "MODIS": 1.0}
dist = {k: [] for k in paso}
with open(raiz / "latest_consolidado.csv", encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        try:
            v, d = float(r["VRP_MW"]), float(r["Distancia_km"])
        except (TypeError, ValueError):
            continue
        b = normalize_sensor(r["Sensor"])
        if v > 0 and b in dist:
            dist[b].append(d)


def nodos(p, dmax=30):
    n = int(dmax / p) + 2
    s = {round(math.hypot(i, j) * p, 6) for i in range(n) for j in range(i, n)}
    return np.array(sorted(s))


c2 = {}
for b, ds in dist.items():
    a = np.array(ds)
    for etiqueta, p in (("paso_real", paso[b]), ("paso_falso_0.6", 0.6)):
        nd = nodos(p)
        idx = np.clip(np.searchsorted(nd, a), 1, len(nd) - 1)
        cerca = np.minimum(np.abs(a - nd[idx]), np.abs(a - nd[idx - 1]))
        c2[f"{b}|{etiqueta}"] = {"n": int(a.size), "frac_a_0.01km_de_un_nodo": round(float((cerca <= 0.01).mean()), 3),
                                 "frac_cero": round(float((a == 0).mean()), 3)}
out["C2_D15"] = c2

# C3
c3 = {}
for nombre_b, lam_t in (("B31_11.03", 11.03), ("B32_12.02", 12.02)):
    lm = MV.LAMBDA_MODIS_B22
    f = lambda T: (MV.temperatura_a_radiancia(T, lm) - MV.temperatura_a_radiancia(T, lam_t)) / (
        MV.temperatura_a_radiancia(T, lm) + MV.temperatura_a_radiancia(T, lam_t))
    lo, hi = 250.0, 600.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < -0.7 else (lo, mid)
    c3[nombre_b] = {"T_pixel_lleno_u_abs_-0.7_K": round(lo, 2), "NTI_270K": round(float(f(270.0)), 5),
                    "NTI_300K": round(float(f(300.0)), 5)}
out["C3_D20"] = c3
print(json.dumps(out, ensure_ascii=False, indent=1))
