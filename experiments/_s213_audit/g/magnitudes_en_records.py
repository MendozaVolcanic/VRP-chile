"""Magnitudes y unidades en los records de la vía «código MIROVA» guardados en la base (frente G, auditoría S213).

Uso:  python magnitudes_en_records.py <repo> <commit> <carpeta_datos> <salida.json>
      (carpeta_datos: data/mirova_equivalent o data/sombra_34; lee cada JSON con git show <commit>:<ruta>, uno a la
      vez, sin tocar el checkout)

Qué mide, por sensor (VIIRS375, VIIRS750, MODIS según la etiqueta del record):
 U1. Coherencia de unidades del VRP: vrp_mw contra (L_hot - L_bk) x coef de la familia (mirova_v750_codigo.FAMILIAS de
     la instantánea de main). Si un record se calculó con el coeficiente o el área de otro sensor, la razón sale lejos
     de 1 (V375 con el de 750 daría 4,38). Control positivo: la misma cuenta con el coeficiente de otra familia tiene
     que fallar en casi todos los records. Denominador: records de la vía con npix > 0 y L_hot, L_bk finitos.
 U2. Distancia: distance_class contra centroid_dist_km e inner_radius_km de volcanoes.yaml (km contra km).
 U3. Bordes de magnitud: vrp_mw < 0, primary_cluster.vrp_mw < 0, 0 < vrp <= 0,05 MW (borde D-9), fondo perdido en
     parte (0 < alertados_sin_fondo < npix), fondo perdido entero, t_max_k sobre el techo del almacén, vrp > 50 GW.
 U4. Distribución de vrp_mw publicada (records con vrp_mw > 0): mínimo, percentiles 10, 50, 90, máximo.
Ventana: todos los records del archivo en el commit (se informa la fecha mínima y máxima de los records de la vía).
"""
from __future__ import annotations

import io
import json
import math
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import yaml

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
repo, commit, carpeta, salida = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
MAIN = Path("D:/vrp-trabajo/temporales/s213-audit/main")
sys.path.insert(0, str(MAIN))
from pipeline import mirova_v750_codigo as MV  # noqa: E402
from pipeline.store import techo_bt_k, SANITY_CAP_VRP_MW  # noqa: E402

COEF = {f: MV.FAMILIAS[f]["coef"] for f in MV.FAMILIAS}
OTRA = {"VIIRS375": "VIIRS750", "VIIRS750": "MODIS", "MODIS": "VIIRS375"}


def git(*a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, check=True).stdout


volcanes = {v["name"]: v for v in yaml.safe_load(git("show", f"{commit}:volcanoes.yaml").decode("utf-8"))["volcanoes"]}
archivos = [l.split("\t")[1] for l in git("ls-tree", commit, carpeta + "/").decode().splitlines() if l.endswith(".json")]


def familia(sensor):
    s = str(sensor or "")
    if s.startswith("MODIS"):
        return "MODIS"
    if s.endswith("_750"):
        return "VIIRS750"
    return "VIIRS375"


acc = defaultdict(lambda: defaultdict(list))
cnt = defaultdict(lambda: defaultdict(int))
ejemplos = defaultdict(list)
fechas = []
for ruta in archivos:
    nombre = Path(ruta).stem
    data = json.loads(git("show", f"{commit}:{ruta}"))
    recs = data.get("records", data) if isinstance(data, dict) else data
    if isinstance(recs, dict):
        recs = [r for v in recs.values() if isinstance(v, list) for r in v]
    inner = (volcanes.get(nombre) or {}).get("inner_radius_km")
    for r in recs:
        if not isinstance(r, dict) or r.get("via_codigo_mirova") is not True:
            continue
        f = familia(r.get("sensor"))
        c = cnt[f]
        c["records_via"] += 1
        fechas.append(str(r.get("datetime_utc") or r.get("datetime") or ""))
        d = r.get("diag_codigo_mirova") or {}
        npix = r.get("n_anomalous_pixels") or 0
        vrp = r.get("vrp_mw")
        pc = r.get("primary_cluster") or {}
        Lh, Lb = d.get("L_hot"), d.get("L_bk")
        if npix > 0:
            c["con_alertados"] += 1
        # U1
        if npix > 0 and isinstance(Lh, (int, float)) and isinstance(Lb, (int, float)) and pc.get("vrp_mw") is not None:
            esperado = (Lh - Lb) * COEF[f]
            pcv = pc["vrp_mw"]
            if abs(esperado) > 0.01:
                razon = pcv / esperado
                acc[f]["razon_pc_sobre_LxCoef"].append(razon)
                acc[f]["razon_con_coef_de_otra"].append(pcv / ((Lh - Lb) * COEF[OTRA[f]]))
                if abs(razon - 1) > 0.01:
                    c["U1_fuera_1pct"] += 1
                    if len(ejemplos[f"U1_{f}"]) < 5:
                        ejemplos[f"U1_{f}"].append((nombre, r.get("datetime_utc"), pcv, round(esperado, 4)))
        # U2
        cd = pc.get("centroid_dist_km")
        if inner is not None and cd is not None and r.get("distance_class") in ("summit", "far"):
            c["U2_evaluados"] += 1
            esp = "summit" if cd <= inner else "far"
            if esp != r["distance_class"]:
                c["U2_discrepa"] += 1
                if len(ejemplos[f"U2_{f}"]) < 5:
                    ejemplos[f"U2_{f}"].append((nombre, r.get("datetime_utc"), cd, inner, r["distance_class"]))
        # U3
        if isinstance(vrp, (int, float)) and vrp < 0:
            c["vrp_mw_negativo"] += 1
        if isinstance(pc.get("vrp_mw"), (int, float)) and pc["vrp_mw"] < 0:
            c["pc_vrp_negativo"] += 1
            if len(ejemplos[f"pcneg_{f}"]) < 5:
                ejemplos[f"pcneg_{f}"].append((nombre, r.get("datetime_utc"), pc["vrp_mw"], vrp))
        if isinstance(vrp, (int, float)) and 0 < vrp <= 0.05 + 1e-9:
            c["vrp_0_a_0.05"] += 1
            if r.get("distance_class") == "summit":
                c["vrp_0_a_0.05_summit"] += 1
        sf = d.get("alertados_sin_fondo")
        if npix > 0 and isinstance(sf, int):
            if 0 < sf < npix:
                c["fondo_perdido_en_parte"] += 1
                if len(ejemplos[f"fpp_{f}"]) < 5:
                    ejemplos[f"fpp_{f}"].append((nombre, r.get("datetime_utc"), sf, npix, vrp))
            elif sf == npix:
                c["fondo_perdido_entero"] += 1
        if d.get("motivo_vacio") == "fondo_no_estimado":
            c["motivo_fondo_no_estimado"] += 1
        tmax = r.get("t_max_k")
        if isinstance(tmax, (int, float)):
            acc[f]["t_max_k"].append(tmax)
            if tmax > techo_bt_k(r.get("sensor")):
                c["t_max_sobre_techo"] += 1
        if isinstance(vrp, (int, float)) and vrp > SANITY_CAP_VRP_MW:
            c["vrp_sobre_50GW"] += 1
        if isinstance(vrp, (int, float)) and vrp > 0:
            acc[f]["vrp_pos"].append(vrp)
        if npix > 0:
            acc[f]["npix"].append(npix)
    del data, recs

out = {"commit": commit, "carpeta": carpeta, "n_archivos": len(archivos),
       "ventana_records": [min(x for x in fechas if x) if fechas else None, max(fechas) if fechas else None],
       "por_sensor": {}}
for f in sorted(set(cnt) | set(acc)):
    o = dict(cnt[f])
    rz = np.array(acc[f]["razon_pc_sobre_LxCoef"])
    ro = np.array(acc[f]["razon_con_coef_de_otra"])
    if rz.size:
        o["U1_n"] = int(rz.size)
        o["U1_razon_mediana"] = round(float(np.median(rz)), 6)
        o["U1_razon_p1_p99"] = [round(float(np.percentile(rz, 1)), 6), round(float(np.percentile(rz, 99)), 6)]
        o["U1_control_positivo_otra_familia_mediana"] = round(float(np.median(ro)), 4)
        o["U1_control_positivo_fuera_1pct"] = int((np.abs(ro - 1) > 0.01).sum())
    v = np.array(acc[f]["vrp_pos"])
    if v.size:
        o["U4_vrp_pos"] = {"n": int(v.size), "min": round(float(v.min()), 4),
                           "p10": round(float(np.percentile(v, 10)), 4), "p50": round(float(np.median(v)), 4),
                           "p90": round(float(np.percentile(v, 90)), 3), "max": round(float(v.max()), 2)}
    t = np.array(acc[f]["t_max_k"])
    if t.size:
        o["t_max_k_max"] = round(float(t.max()), 2)
        o["techo_almacen_k"] = techo_bt_k({"VIIRS375": "VIIRS_SNPP", "VIIRS750": "VIIRS_SNPP_750",
                                            "MODIS": "MODIS_AQUA"}[f])
    n = np.array(acc[f]["npix"])
    if n.size:
        o["npix_p50_p99_max"] = [int(np.median(n)), int(np.percentile(n, 99)), int(n.max())]
        o["npix_mayor_30_halo_7"] = int((n > 30).sum())
        o["npix_mayor_4_halo_5"] = int(((n > 4) & (n <= 30)).sum())
    out["por_sensor"][f] = o
out["ejemplos"] = dict(ejemplos)
salida.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
