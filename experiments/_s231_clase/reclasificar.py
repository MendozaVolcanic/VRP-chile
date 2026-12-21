# -*- coding: utf-8 -*-
"""S231: rehace la clase cumbre o lejana de lo publicado antes del 2026-12-09 desde (X0, Y0), como la escribe hoy la vía.

POR QUÉ: desde 0f78939c6 (S216, decisión 6) la vía mide la clase desde el centro de la grilla de MIROVA, sólo hacia
adelante; el dueño aprobó el 2026-12-21 aplicarla también a la historia publicada para que la serie tenga una sola regla.
La detección, el VRP y la posición no cambian: sólo el origen de la distancia que decide la clase. Por eso se recalcula
desde los campos del record, igual que procesar_grilla con pos_clase (pipeline/mirova_v750_codigo.py):
  distance_class = summit si d_centro <= inner_km; primary_cluster.centroid_dist_km = d_centro (3 decimales);
  primary_cluster.centroid_dist_vent_km = la distancia al cráter que tenía; origen_dist_clase; origen_clase_lat/lon;
  anomaly_pixels[].dist_clase_km (2 decimales). final_hotspot_dist_km, hotspot_* y dist_km siguen desde el cráter.
d se mide plana en la UTM de la grilla (lo mismo que celdas por paso en procesar_grilla) desde las lat/lon guardadas.

Control (A110): sobre los records que la vía YA escribió con la regla nueva, el mismo cálculo debe reproducir sus campos
(sin tocarlos). Sólo se reescriben records de la vía sin origen_dist_clase. Todo o nada.
Uso: python reclasificar.py --repo DIR [--aplicar] --salida JSON
"""
import argparse, collections, json, math, sys
from pathlib import Path

import yaml
from pyproj import Transformer

VOLS = "Chaiten Copahue Isluga Lascar Lastarria Llaima NevadosDeChillan PlanchonPeteroa PuyehueCordonCaulle Tupungatito Villarrica".split()
ORIGEN = "centro_grilla_x0y0"
TOL_D3, TOL_D2, TOL_LL = 0.0015, 0.015, 2e-5  # media unidad del redondeo guardado, más el de lat/lon a 5 decimales


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--repo", required=True); ap.add_argument("--salida", required=True)
    ap.add_argument("--aplicar", action="store_true"); a = ap.parse_args()
    repo = Path(a.repo)
    yg = yaml.safe_load(open(repo / "pipeline" / "grillas_mirova.yaml", encoding="utf-8"))["volcanes"]
    yv = {v["name"]: v for v in yaml.safe_load(open(repo / "volcanoes.yaml", encoding="utf-8"))["volcanoes"]}
    inf, mal, esc = {}, [], []
    ctl = collections.Counter()
    for v in VOLS:
        g = yg[v]; epsg = g["epsg"]; x0, y0 = float(g["x0"]), float(g["y0"]); inner = float(yv[v]["inner_radius_km"])
        fw = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
        inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
        olon, olat = inv.transform(x0, y0); olat, olon = round(olat, 5), round(olon, 5)

        def d(lat, lon):
            x, y = fw.transform(lon, lat); return math.hypot(x - x0, y - y0) / 1000.0

        ruta = repo / "data" / "mirova_equivalent" / f"{v}.json"
        crudo = ruta.read_bytes().decode("utf-8").replace("\r\n", "\n"); op = json.loads(crudo)
        if json.dumps(op, indent=2) != crudo.rstrip("\n"): mal.append(f"{v}: no se reescribe idéntico con indent=2")
        cambios = []
        for r in op["records"]:
            pc = r.get("primary_cluster") or {}
            if r.get("distance_class") not in ("summit", "far") or pc.get("centroid_lat") is None:
                continue
            if not r.get("via_codigo_mirova"):
                mal.append(f"{v} {r['datetime_utc']} {r['sensor']}: con clase y sin via_codigo_mirova"); continue
            dc = d(pc["centroid_lat"], pc["centroid_lon"])
            if r.get("origen_dist_clase") == ORIGEN:
                # control: la vía ya lo escribió así; el cálculo debe reproducirlo
                ok = (abs(dc - pc["centroid_dist_km"]) <= TOL_D3
                      and (("summit" if pc["centroid_dist_km"] <= inner else "far") == r["distance_class"])
                      and abs(r.get("origen_clase_lat", 1e9) - olat) <= TOL_LL and abs(r.get("origen_clase_lon", 1e9) - olon) <= TOL_LL
                      and all(abs(d(p["lat"], p["lon"]) - p["dist_clase_km"]) <= TOL_D2 for p in r.get("anomaly_pixels") or []
                              if "dist_clase_km" in p))
                ctl["ok" if ok else "falla"] += 1
                if not ok and ctl["falla"] <= 5:
                    mal.append(f"control {v} {r['datetime_utc']} {r['sensor']}: d={dc:.4f} guardada={pc['centroid_dist_km']} "
                               f"origen=({r.get('origen_clase_lat')},{r.get('origen_clase_lon')}) calc=({olat},{olon})")
                continue
            if r.get("origen_dist_clase") is not None:
                mal.append(f"{v} {r['datetime_utc']}: origen_dist_clase desconocido {r.get('origen_dist_clase')!r}"); continue
            antes = r["distance_class"]
            pc["centroid_dist_vent_km"] = pc["centroid_dist_km"]
            pc["centroid_dist_km"] = round(dc, 3)
            r["distance_class"] = "summit" if round(dc, 3) <= inner else "far"
            r["origen_dist_clase"] = ORIGEN
            r["origen_clase_lat"], r["origen_clase_lon"] = olat, olon
            for p in r.get("anomaly_pixels") or []:
                p["dist_clase_km"] = round(d(p["lat"], p["lon"]), 2)
            if antes != r["distance_class"]:
                cambios.append([r["datetime_utc"], r["sensor"], antes, r["distance_class"], pc["centroid_dist_vent_km"],
                                pc["centroid_dist_km"], pc.get("vrp_mw")])
        inf[v] = {"reescritos": sum(1 for r in op["records"] if r.get("origen_dist_clase") == ORIGEN), "cambian_clase": cambios}
        print(v, "cambian clase", len(cambios))
        esc.append((ruta, op))
    print("control sobre records ya escritos por la vía:", dict(ctl))
    if ctl["falla"]: mal.append(f"control: {ctl['falla']} records de la vía no se reproducen")
    if a.aplicar and not mal:
        for ruta, op in esc:
            tmp = ruta.with_suffix(".json.tmp")
            with open(tmp, "w", newline="\n", encoding="utf-8") as f: json.dump(op, f, indent=2)
            tmp.replace(ruta)
    inf["_"] = {"aplicado": bool(a.aplicar and not mal), "control": dict(ctl), "problemas": mal}
    json.dump(inf, open(a.salida, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("TOTAL cambian clase", sum(len(inf[v]["cambian_clase"]) for v in VOLS), "| aplicado", inf["_"]["aplicado"],
          "| PROBLEMAS", mal or 0)
    return 1 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
