# -*- coding: utf-8 -*-
"""Frente D, S213. De las 60 pasadas que publicamos sin alerta de MIROVA (d01, 30 dias, base e956bd923), ¿cuantas
tienen en la referencia CRUDA (sin D-9) una fila ALERTA de VIIRS 375 de 0,05 MW o menos a +-120 s? Esas son pasadas
donde la tabla de MIROVA SI dice ALERTA_TERMICA y la regla D-9 la convirtio en «no vio nada».
P1: control, se cuenta lo mismo con regla original via banco (etiqueta sin D-9): debe haber pos nuevos.
P2: se imprime el n de cada grupo."""
import csv, collections, sys
from datetime import datetime, timezone
from pathlib import Path
MAIN = Path(r"D:\vrp-trabajo\temporales\s213-audit\main"); BASE = Path(r"D:\vrp-trabajo\temporales\s213-audit\d\base")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(MAIN)); sys.path.insert(0, str(MAIN/"scripts"))
import banco_paridad as bp
from referencia_mirova_unificada import cargar_referencia_unificada
filas = cargar_referencia_unificada(BASE/"ref/latest_consolidado.csv", BASE/"ref/mirova_v1_snapshot/registro_vrp_ocr.csv",
    BASE/"ref/mirova_v1_snapshot/registro_vrp_consolidado_respaldo_20260408.csv", BASE/"ref/union_historica/consolidado_filas_perdidas.csv")
idx = collections.defaultdict(list)
for f in filas:
    if "2026-11-05" <= f["fecha_utc"][:10] <= "2026-12-06":
        idx[(f["volcano"], f["sensor_bucket"])].append((datetime.strptime(f["fecha_utc"][:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc), f))
R = [r for r in csv.DictReader(open(HERE/"d01_salida/records_2026-11-06_2026-12-05.csv", encoding="utf-8"))
     if r["escena_invalida"] == "False" and r["lab"] != "pos" and r["pub"] == "1"]
c = collections.Counter()
for r in R:
    t = datetime.strptime(r["dt"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    fs = [f for d, f in idx.get((r["vol"], r["b"]), []) if abs((d - t).total_seconds()) <= 120]
    al = [f for f in fs if bp.es_alerta(f["tipo"])]
    k = "MIROVA_ALERTA_cruda_<=0,05" if al and all((f["vrp_mw"] or 0) <= 0.05 + 1e-9 for f in al) else ("MIROVA_ALERTA_cruda_>0,05" if al else "sin_alerta_cruda")
    c[(r["b"], r["lab"], k)] += 1
    if al: print("  ", r["vol"], r["b"], r["dt"], r["lab"], "publicamos", r["disp"], "| MIROVA cruda", [(f["tipo"], f["vrp_mw"]) for f in al])
for k in sorted(c): print(k, c[k])
print("total", len(R))
