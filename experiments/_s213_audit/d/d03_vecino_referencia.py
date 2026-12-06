# -*- coding: utf-8 -*-
"""Frente D, S213. Para cada pasada nuestra que publica sin fila de MIROVA a +-120 s (sin_info sin fila), ¿hay una fila
de MIROVA cerca en el tiempo? Distingue «MIROVA no listo esa pasada» de «el pareo a 120 s no la encontro» (R5FCD-101).

P1: si el pareo perdiera filas por un desfase de reloj, la distribucion de |dt| al vecino mas cercano de TODAS las
    pasadas tendria una cola entre 120 s y 15 min; se informa el histograma completo, no solo los casos.
P2: si la referencia estuviera vacia para un volcan o sensor, todos sus vecinos saldrian None: se cuenta aparte.
Control positivo: una pasada pareada (lab pos) debe dar |dt| <= 120 s.
Base e956bd923; ventana 2026-11-06 a 2026-12-05 (la de d01). Lee la referencia con el mismo cargador.
"""
import collections
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

MAIN = Path(r"D:\vrp-trabajo\temporales\s213-audit\main")
BASE = Path(r"D:\vrp-trabajo\temporales\s213-audit\d\base")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(MAIN)); sys.path.insert(0, str(MAIN / "scripts"))
import banco_paridad as bp  # noqa: E402
from referencia_mirova_unificada import cargar_referencia_unificada  # noqa: E402

filas = cargar_referencia_unificada(BASE / "ref" / "latest_consolidado.csv",
                                    BASE / "ref" / "mirova_v1_snapshot" / "registro_vrp_ocr.csv",
                                    BASE / "ref" / "mirova_v1_snapshot" / "registro_vrp_consolidado_respaldo_20260408.csv",
                                    BASE / "ref" / "union_historica" / "consolidado_filas_perdidas.csv")
idx = collections.defaultdict(list)
for f in filas:
    if "2026-11-04" <= f["fecha_utc"][:10] <= "2026-12-07":
        dt = datetime.strptime(f["fecha_utc"][:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        idx[(f["volcano"], f["sensor_bucket"])].append((dt, f))

recs = list(csv.DictReader(open(HERE / "d01_salida" / "records_2026-11-06_2026-12-05.csv", encoding="utf-8")))
hist = collections.Counter()
out = []
for r in recs:
    if r["escena_invalida"] == "True":
        continue
    t = datetime.strptime(r["dt"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    cand = idx.get((r["vol"], r["b"]), [])
    if not cand:
        hist["sin_referencia_para_vol_sensor"] += 1
        continue
    dmin, fmin = min(((abs((d - t).total_seconds()), f) for d, f in cand), key=lambda x: x[0])
    k = ("<=120" if dmin <= 120 else "120-600" if dmin <= 600 else "600-1800" if dmin <= 1800 else ">1800")
    hist[(r["lab"], k)] += 1
    if r["pub"] == "1" and r["lab"] == "sin_info":
        out.append({"vol": r["vol"], "b": r["b"], "dt": r["dt"], "disp": r["disp"], "n_px": r["n_px"],
                    "ref_tipos_pareo": r["ref_tipos"], "vecino_s": int(dmin), "vecino_hora": fmin["fecha_utc"],
                    "vecino_tipo": fmin["tipo"], "vecino_src": fmin["source"], "vecino_vrp": fmin["vrp_mw"],
                    "noche_con_alerta_sensor": r["noche_con_alerta_sensor"]})
with open(HERE / "d03_salida_sin_info_publicadas.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
for k in sorted(hist, key=str):
    print(k, hist[k])
for o in out:
    print(o)
