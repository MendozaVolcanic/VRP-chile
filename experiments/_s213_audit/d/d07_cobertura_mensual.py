# -*- coding: utf-8 -*-
"""Frente D, S213. Pasadas por mes, sensor y dia/noche en la base (e956bd923, 11 volcanes), y lo mismo en la
referencia de MIROVA (latest_consolidado.csv de la base). Pregunta: ¿la baja de records VIIRS de noviembre (d06) es de
noche (cobertura que el operador pierde) o de dia (no se mira)? P1: MIROVA da la vara de cuantas pasadas nocturnas
hay; si nuestra cuenta nocturna cae y la de MIROVA no, la caida es nuestra. P2: un mes sin filas de MIROVA sale 0 y se ve."""
import collections, json, sys, csv
from datetime import datetime, timezone
from pathlib import Path
MAIN = Path(r"D:\vrp-trabajo\temporales\s213-audit\main"); BASE = Path(r"D:\vrp-trabajo\temporales\s213-audit\d\base")
sys.path.insert(0, str(MAIN)); sys.path.insert(0, str(MAIN / "scripts"))
import banco_paridad as bp
from referencia_mirova_unificada import leer_pasadas
coords = bp._coords_por_volcan()
c = collections.Counter()
for vol in bp.VOLS:
    for r in json.load(open(BASE / "data/mirova_equivalent" / f"{vol}.json", encoding="utf-8"))["records"]:
        b = bp.bucket(r.get("sensor"))
        try: dt = datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        except Exception: continue
        if dt.strftime("%Y-%m") < "2026-08": continue
        dia = bp.es_pasada_diurna_descartada(b, *coords[vol], dt)
        c[("nuestro", dt.strftime("%Y-%m"), b, "dia" if dia else "noche")] += 1
for f in leer_pasadas(BASE / "ref/latest_consolidado.csv", "CONS", "principal"):
    if f["volcano"] not in coords or f["fecha_utc"][:7] < "2026-08": continue
    dt = datetime.strptime(f["fecha_utc"][:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    dia = bp.es_pasada_diurna_descartada(f["sensor_bucket"], *coords[f["volcano"]], dt)
    c[("mirova_cons", f["fecha_utc"][:7], f["sensor_bucket"], "dia" if dia else "noche")] += 1
for k in sorted(c): print(k, c[k])
