"""Razón de magnitud nuestra / MIROVA en pasadas pareadas, por sensor y por rango (frente G, auditoría S213).

Uso:  python razon_vrp_contra_mirova.py <repo> <commit> <latest_consolidado.csv> <salida.json>

Qué mide: para cada fila CONS de MIROVA con VRP > 0 (tabla latest.php, la canal que la regla A119 y la lección S159
señalan como la más creíble; el OCR se deja fuera porque en MODIS y VIIRS 750 su VRP es truncado), busca el record de
la vía del mismo volcán y sensor a 120 s o menos (clase_mirova.VENTANA_S, importado de la instantánea de main) y
compara nuestro primary_cluster.vrp_mw (lo que lee el tablero) con el de MIROVA. Informa por sensor y por rango de
MIROVA: chico (< 1 MW), medio (1 a 10 MW), grande (> 10 MW): n, mediana de la razón, cuartiles, y cuántas pasadas
pareadas tienen 0 nuestro (no vimos lo que MIROVA vio).
Pregunta 1: si nuestra magnitud estuviera rota por un factor de área o de coeficiente (por ejemplo V375 con el de
750), la mediana saldría lejos de 1 (4,38). Pregunta 2: si el pareo estuviera muerto, n sería 0 y se informa.
Control positivo: el mismo pareo con 30 minutos de corrimiento debe dejar casi sin pares (la ventana sí empareja).
Denominador y ventana: filas CONS con VRP > 0 de los 11 volcanes en el CSV de la base (sha256 a7e85fe4...), sobre los
records de la vía en data/mirova_equivalent en el commit dado.
"""
from __future__ import annotations

import bisect
import csv
import io
import json
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
repo, commit, csv_path, salida = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
MAIN = Path("D:/vrp-trabajo/temporales/s213-audit/main")
sys.path.insert(0, str(MAIN))
sys.path.insert(0, str(MAIN / "scripts"))
from pipeline.mirova_csv_loader import normalize_sensor, normalize_volcano_name  # noqa: E402
from clase_mirova import VENTANA_S  # noqa: E402


def git(*a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, check=True).stdout


def fam(s):
    s = str(s or "")
    return "MODIS" if s.startswith("MODIS") else ("VIIRS750" if s.endswith("_750") else "VIIRS375")


def t(s):
    s = str(s)
    return datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S") if len(s) >= 19 else datetime.strptime(s[:16], "%Y-%m-%d %H:%M")


ref = []
with open(csv_path, encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        try:
            v = float(r["VRP_MW"])
        except (TypeError, ValueError):
            continue
        if v <= 0:
            continue
        vol = normalize_volcano_name(r["Volcan"])
        if vol is None:
            continue
        ref.append((vol, normalize_sensor(r["Sensor"]), t(r["Fecha_Satelite_UTC"]), v, r["Tipo_Registro"]))
volcanes = sorted({x[0] for x in ref})

nuestros = defaultdict(list)
for vol in volcanes:
    try:
        recs = json.loads(git("show", f"{commit}:data/mirova_equivalent/{vol}.json"))["records"]
    except subprocess.CalledProcessError:
        continue
    for r in recs:
        if r.get("via_codigo_mirova") is True and r.get("datetime_utc"):
            pc = r.get("primary_cluster") or {}
            nuestros[(vol, fam(r.get("sensor")))].append((t(r["datetime_utc"]), pc.get("vrp_mw") or 0.0,
                                                         r.get("distance_class"), r.get("n_anomalous_pixels") or 0))
for k in nuestros:
    nuestros[k].sort()


def parear(desfase_s=0):
    out = defaultdict(list)
    for vol, b, tt, v, tipo in ref:
        lista = nuestros.get((vol, b), [])
        if not lista:
            continue
        objetivo = tt + timedelta(seconds=desfase_s)
        i = bisect.bisect_left(lista, (objetivo - timedelta(seconds=VENTANA_S),))
        cand = [x for x in lista[i:i + 4] if abs((x[0] - objetivo).total_seconds()) <= VENTANA_S]
        if not cand:
            continue
        x = min(cand, key=lambda y: abs((y[0] - objetivo).total_seconds()))
        rango = "chico_<1" if v < 1 else ("medio_1_10" if v <= 10 else "grande_>10")
        out[(b, rango)].append((v, x[1], x[2], x[3], vol, str(tt)))
    return out


res = {"commit": commit, "ventana_s": VENTANA_S, "n_filas_cons_vrp_pos": len(ref),
       "ventana_ref": [str(min(x[2] for x in ref)), str(max(x[2] for x in ref))], "por_sensor_rango": {}}
pares = parear(0)
for (b, rango), lst in sorted(pares.items()):
    m = np.array([x[0] for x in lst])
    o = np.array([x[1] for x in lst])
    pos = o > 0
    rz = o[pos] / m[pos]
    res["por_sensor_rango"][f"{b}|{rango}"] = {
        "n_pares": len(lst), "n_nuestro_0": int((~pos).sum()), "n_nuestro_far": sum(1 for x in lst if x[2] == "far"),
        "razon_mediana": round(float(np.median(rz)), 3) if rz.size else None,
        "razon_q1_q3": [round(float(np.percentile(rz, 25)), 3), round(float(np.percentile(rz, 75)), 3)] if rz.size else None,
        "npix_mediana_nuestro": float(np.median([x[3] for x in lst])),
    }
ctrl = parear(1800)
res["control_positivo_desfase_30min_n_pares"] = sum(len(v) for v in ctrl.values())
res["n_pares_total"] = sum(len(v) for v in pares.values())
salida.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1))
