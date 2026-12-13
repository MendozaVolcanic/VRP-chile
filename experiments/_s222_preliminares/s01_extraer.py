# -*- coding: utf-8 -*-
"""S222 preliminares, paso 1: extrae todas las pasadas de los 42 preliminares (historia_34 + sombra_34) y de 4
volcanes Tier A de control (Lascar, Villarrica, Llaima, Lastarria) a CSV compactos.

Salidas (en salidas/):
  pasadas.csv     una fila por record (pasada): volcan, fuente, sensor, satelite, datetime, noche, dayflag, valida,
                  vrp, n_pix, centroide y maximo, distancias, diag (n_abs, n_p1, n_p2), t_max, t_bg, cenit, publicada.
  pixeles.csv     una fila por pixel alertado (solo pasadas con deteccion).
  resumen_extraccion.txt

Reglas:
- "publicada" = copia del predicado del tablero para preliminares (frontend/index.html, mirovaEqVrp con
  RADIO_CUMBRE_SOMBRA_KM = 5): primary_cluster.vrp_mw > 0 y primary_cluster.centroid_dist_km <= 5.
  Para los Tier A de control se usa su inner_radius_km de volcanoes.yaml y distance_class == summit.
- "noche" = fecha de (datetime_utc - 12 h): agrupa las pasadas de una misma noche chilena (01 a 11 UTC).
- "valida" = diag_codigo_mirova.motivo_vacio es None (escena procesable).
- Distancias desde el lat/lon de volcanoes.yaml (A3), haversine.
"""
import csv, glob, json, math, os, sys, io
from datetime import datetime, timedelta
import yaml

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
BASE = os.path.dirname(os.path.abspath(__file__))
DAT = os.path.join(BASE, "datos")
OUT = os.path.join(BASE, "salidas")
os.makedirs(OUT, exist_ok=True)

VOL = {v["name"]: v for v in yaml.safe_load(open(os.path.join(DAT, "volcanoes.yaml"), encoding="utf-8"))["volcanoes"]}
CONTROLES = ["Lascar", "Villarrica", "Llaima", "Lastarria"]


def hav(a1, o1, a2, o2):
    r = math.pi / 180
    x = math.sin((a2 - a1) * r / 2) ** 2 + math.cos(a1 * r) * math.cos(a2 * r) * math.sin((o2 - o1) * r / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(x))


def satelite(sensor):
    s = sensor.replace("_750", "")
    return s  # MODIS_TERRA, MODIS_AQUA, VIIRS_NOAA20, VIIRS_NOAA21, VIIRS_SNPP


def familia(sensor):
    if sensor.startswith("MODIS"):
        return "MODIS"
    return "V750" if sensor.endswith("_750") else "V375"


def vecino_mas_cercano(nombre, lat, lon):
    best = (None, 1e9)
    for n, v in VOL.items():
        if n == nombre:
            continue
        d = hav(lat, lon, v["lat"], v["lon"])
        if d < best[1]:
            best = (n, d)
    return best


CAMPOS = ["grupo", "volcan", "fuente", "sensor", "familia", "satelite", "datetime_utc", "noche", "dayflag", "valida",
          "motivo_vacio", "vrp_mw", "pc_vrp_mw", "n_pix", "pc_n_pix", "pc_lat", "pc_lon", "pc_dist_km", "pico_lat",
          "pico_lon", "pico_dist_km", "pico_bt_k", "t_bg_k", "dT_pico_k", "n_abs", "n_p1", "n_p2", "L_hot", "L_bk",
          "celdas_sin_dato", "cenit_sensor", "cenit_solar", "publicada", "vecino", "vecino_dist_km",
          "pico_dist_vecino_km", "pico_mas_cerca_de_vecino"]


def filas(grupo, nombre, fuente, path):
    v = VOL[nombre]
    inner = 5.0 if grupo == "preliminar" else float(v.get("inner_radius_km") or 5)
    recs = json.load(open(path, encoding="utf-8"))["records"]
    for r in recs:
        if grupo == "control" and not r.get("via_codigo_mirova"):
            continue
        d = r.get("diag_codigo_mirova") or {}
        pc = r.get("primary_cluster") or {}
        dt = datetime.strptime(r["datetime_utc"][:16], "%Y-%m-%d %H:%M")
        noche = (dt - timedelta(hours=12)).date().isoformat()
        px = [p for p in (r.get("anomaly_pixels") or []) if p.get("lat") is not None]
        maximo = max(px, key=lambda p: p.get("bt_k") or -1) if px else None
        pcv = pc.get("vrp_mw")
        pcd = pc.get("centroid_dist_km")
        if grupo == "preliminar":
            pub = bool(pcv and pcv > 0 and pcd is not None and pcd <= 5.0)
        else:
            pub = bool(pcv and pcv > 0 and r.get("distance_class") == "summit" and (pcd is None or pcd <= inner))
        row = dict(grupo=grupo, volcan=nombre, fuente=fuente, sensor=r["sensor"], familia=familia(r["sensor"]),
                   satelite=satelite(r["sensor"]), datetime_utc=r["datetime_utc"][:16], noche=noche,
                   dayflag=d.get("dayflag"), valida=int(d.get("motivo_vacio") is None),
                   motivo_vacio=d.get("motivo_vacio") or "", vrp_mw=r.get("vrp_mw") or 0, pc_vrp_mw=pcv if pcv is not None else "",
                   n_pix=r.get("n_anomalous_pixels") or 0, pc_n_pix=pc.get("n_pixels") or "",
                   pc_lat=pc.get("centroid_lat") or "", pc_lon=pc.get("centroid_lon") or "", pc_dist_km=pcd if pcd is not None else "",
                   n_abs=d.get("n_abs"), n_p1=d.get("n_p1"), n_p2=d.get("n_p2"), L_hot=d.get("L_hot"), L_bk=d.get("L_bk"),
                   celdas_sin_dato=d.get("celdas_sin_dato"), cenit_sensor=r.get("sensor_zenith_deg"),
                   cenit_solar=r.get("solar_zenith_deg"), publicada=int(pub), t_bg_k=r.get("t_bg_k") or "")
        if maximo:
            row.update(pico_lat=maximo["lat"], pico_lon=maximo["lon"], pico_dist_km=round(hav(v["lat"], v["lon"], maximo["lat"], maximo["lon"]), 3),
                       pico_bt_k=maximo.get("bt_k"))
            if r.get("t_bg_k") and maximo.get("bt_k"):
                row["dT_pico_k"] = round(maximo["bt_k"] - r["t_bg_k"], 2)
            vn, vd = vecino_mas_cercano(nombre, maximo["lat"], maximo["lon"])
            row.update(vecino=vn, pico_dist_vecino_km=round(vd, 3),
                       vecino_dist_km=round(hav(v["lat"], v["lon"], VOL[vn]["lat"], VOL[vn]["lon"]), 3),
                       pico_mas_cerca_de_vecino=int(vd < row["pico_dist_km"]))
        yield row, px


def main():
    fp = open(os.path.join(OUT, "pasadas.csv"), "w", newline="", encoding="utf-8")
    fx = open(os.path.join(OUT, "pixeles.csv"), "w", newline="", encoding="utf-8")
    wp = csv.DictWriter(fp, fieldnames=CAMPOS, extrasaction="ignore")
    wx = csv.writer(fx)
    wp.writeheader()
    wx.writerow(["grupo", "volcan", "sensor", "datetime_utc", "lat", "lon", "dist_km", "bt_k"])
    vistos = set()
    n = {}
    fuentes = [("preliminar", "historia_34"), ("preliminar", "sombra_34")]
    for grupo, fuente in fuentes:
        for path in sorted(glob.glob(os.path.join(DAT, "data", fuente, "*.json"))):
            nombre = os.path.basename(path)[:-5]
            for row, px in filas(grupo, nombre, fuente, path):
                k = (nombre, row["sensor"], row["datetime_utc"])
                if k in vistos:
                    n["duplicado"] = n.get("duplicado", 0) + 1
                    continue
                vistos.add(k)
                wp.writerow(row)
                n[(grupo, fuente)] = n.get((grupo, fuente), 0) + 1
                for p in px:
                    wx.writerow([grupo, nombre, row["sensor"], row["datetime_utc"], p["lat"], p["lon"],
                                 round(hav(VOL[nombre]["lat"], VOL[nombre]["lon"], p["lat"], p["lon"]), 3), p.get("bt_k")])
    for nombre in CONTROLES:
        path = os.path.join(DAT, "control_tierA", nombre + ".json")
        for row, px in filas("control", nombre, "mirova_equivalent", path):
            wp.writerow(row)
            n[("control", nombre)] = n.get(("control", nombre), 0) + 1
            for p in px:
                wx.writerow(["control", nombre, row["sensor"], row["datetime_utc"], p["lat"], p["lon"],
                             round(hav(VOL[nombre]["lat"], VOL[nombre]["lon"], p["lat"], p["lon"]), 3), p.get("bt_k")])
    fp.close(); fx.close()
    with open(os.path.join(OUT, "resumen_extraccion.txt"), "w", encoding="utf-8") as f:
        f.write("commit origin/main de los datos: " + open(os.path.join(DAT, "COMMIT.txt")).read().strip() + "\n")
        for k, val in sorted(n.items(), key=str):
            f.write(f"{k}: {val}\n")
    print(open(os.path.join(OUT, "resumen_extraccion.txt"), encoding="utf-8").read())


if __name__ == "__main__":
    main()
