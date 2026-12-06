# -*- coding: utf-8 -*-
"""VD 604: para cada pasada nuestra publicada (pub=1) etiquetada neg_limpio por D-9 SN, muestra las filas CRUDAS de MIROVA
(sin regla D-9) a +-120 s y nuestro record (VRP del tablero, distance_class). P1: si D-9 no tocara nada, la fila cruda
seria RUTINA; el control positivo es que la fila cruda diga ALERTA con VRP <= 0,05 (si no, la afirmacion cae).
Uso: vd_604.py RECORDS_CSV INICIO FIN"""
import sys, csv
from datetime import datetime, timedelta
from pathlib import Path
BASE = Path(r"D:/vrp-trabajo/temporales/s213-audit/vd/base")
sys.path.insert(0, str(BASE)); sys.path.insert(0, str(BASE / "scripts"))
import banco_paridad as bp
rc, ini, fin = sys.argv[1:4]
filas = bp.cargar_referencia_unificada(bp.SNAP_CONS, bp.SNAP_OCR)
raw = {}
for f in filas:
    raw.setdefault((f["volcano"], f["sensor_bucket"]), []).append(f)
rows = list(csv.DictReader(open(rc, encoding="utf-8")))
sel = [r for r in rows if r["lab"] == "neg_limpio" and r["pub"] == "1"]
print(f"ventana {ini}..{fin}: negativos limpios publicados = {len(sel)} por bucket:",
      {b: sum(1 for r in sel if r["b"] == b) for b in ("MODIS", "VIIRS375", "VIIRS750")})
n_min = 0
for r in sorted(sel, key=lambda r: (r["b"], r["vol"], r["dt"])):
    t = datetime.strptime(r["dt"], "%Y-%m-%d %H:%M")
    crudas = [f for f in raw.get((r["vol"], r["b"]), []) if abs((datetime.strptime(f["fecha_utc"][:19], "%Y-%m-%d %H:%M:%S") - t).total_seconds()) <= bp.TOL_S]
    desc = "; ".join(f'{f["source"]}:{f["tipo"]}:{f["vrp_mw"]}' for f in crudas)
    minima = any(f["tipo"].startswith("ALERTA") and f["vrp_mw"] is not None and f["vrp_mw"] <= 0.05 + 1e-9 for f in crudas) and r["b"] == "VIIRS375"
    n_min += minima
    print(f'{r["b"]:9s} {r["vol"]:20s} {r["dt"]} nuestro_disp={r["disp"]} dc={r["dc"]} | cruda: {desc} | minima_D9={minima}')
print("VIIRS375 con fila cruda ALERTA <=0,05 MW:", n_min, "de", sum(1 for r in sel if r["b"] == "VIIRS375"))
