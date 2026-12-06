# -*- coding: utf-8 -*-
"""Frente D, S213. Filas nocturnas de MIROVA (cualquier tipo) sin record nuestro a +-120 s, 2026-11-06..12-05, base
e956bd923. Mide cobertura en la otra direccion: el banco solo cuenta las ALERTAS sin record (alertas_sin_record).
P1: control positivo, las filas pareadas deben ser la mayoria (si el pareo estuviera roto, todo saldria sin record).
P2: se informa por tipo de fila y por volcan: un volcan entero sin pareo delataria un nombre mal normalizado."""
import collections, csv, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
MAIN = Path(r"D:\vrp-trabajo\temporales\s213-audit\main"); BASE = Path(r"D:\vrp-trabajo\temporales\s213-audit\d\base")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(MAIN)); sys.path.insert(0, str(MAIN / "scripts"))
import banco_paridad as bp
from referencia_mirova_unificada import cargar_referencia_unificada
from clase_mirova import MODO_MINIMAS
coords = bp._coords_por_volcan()
filas = cargar_referencia_unificada(BASE/"ref/latest_consolidado.csv", BASE/"ref/mirova_v1_snapshot/registro_vrp_ocr.csv",
    BASE/"ref/mirova_v1_snapshot/registro_vrp_consolidado_respaldo_20260408.csv", BASE/"ref/union_historica/consolidado_filas_perdidas.csv")
por_vb, ns, nv, n = bp.indexar_referencia(filas, coords, ("2026-11-06", "2026-12-05"), regla_minimas=MODO_MINIMAS)
recs = list(csv.DictReader(open(HERE/"d01_salida/records_2026-11-06_2026-12-05.csv", encoding="utf-8")))
nuestros = collections.defaultdict(list)
for r in recs:   # todos, incluidas escenas invalidas: aqui se pregunta si TENEMOS la pasada
    nuestros[(r["vol"], r["b"])].append(datetime.strptime(r["dt"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc))
c = collections.Counter(); ej = []
for (vol, b), lista in por_vb.items():
    ts = nuestros.get((vol, b), [])
    for dt, f in lista:
        ok = any(abs((t - dt).total_seconds()) <= bp.TOL_S for t in ts)
        c[(b, f["tipo"], "pareada" if ok else "SIN_RECORD")] += 1
        if not ok:
            c[("SIN_RECORD_por_volcan", vol, b)] += 1
            ej.append((vol, b, f["fecha_utc"], f["tipo"], f["source"], f["vrp_mw"]))
for k in sorted(c, key=str): print(k, c[k])
with open(HERE/"d08_salida_filas_mirova_sin_record.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["vol","b","fecha_utc","tipo","source","vrp_mw"]); w.writerows(sorted(ej))
print("total filas nocturnas", n, "sin record", len(ej))
