# -*- coding: utf-8 -*-
"""Alertas diurnas de la tabla de MIROVA (1-mar a 19-dic) en instantes que el pipeline aún no procesaba
(es_pasada_diurna_descartada del banco, como tabla.py), por tramo respecto del PR #1378 (día del 1-sep al 25-nov)."""
import sys, io, os, collections
from datetime import datetime, timezone
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
MAIN, REF = sys.argv[1:3]
sys.path[:0] = [os.path.join(MAIN, "scripts"), MAIN]
import banco_paridad as bp
from referencia_mirova_unificada import cargar_referencia_unificada
coords = bp._coords_por_volcan()
filas = cargar_referencia_unificada(os.path.join(REF, "registro_vrp_consolidado.csv"), os.path.join(REF, "registro_vrp_ocr.csv"))
c = collections.Counter(); mx = collections.defaultdict(float); vol = collections.Counter()
for f in filas:
    if f["source"] != "CONS" or not ("2026-03-01" <= f["fecha_utc"][:10] <= "2026-12-19"):
        continue
    if not (f["tipo"] == "ALERTA_TERMICA" and (f["vrp_mw"] or 0) > 0):
        continue
    dt = datetime.strptime(f["fecha_utc"][:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    lat, lon = coords[f["volcano"]]
    if not bp.es_pasada_diurna_descartada(f["sensor_bucket"], lat, lon, dt):
        continue
    d = f["fecha_utc"][:10]
    tramo = "antes del 1-sep" if d < "2026-09-01" else ("1-sep a 25-nov (PR #1378)" if d <= "2026-11-25" else "despues del 25-nov")
    g = ">=1MW" if f["vrp_mw"] >= 1 else "<1MW"
    c[(tramo, f["sensor_bucket"], g)] += 1
    mx[tramo] = max(mx[tramo], f["vrp_mw"])
    if f["vrp_mw"] >= 1:
        vol[(tramo, f["volcano"])] += 1
print("total", sum(c.values()))
for k in sorted(c): print(k, c[k])
print("maximo por tramo", dict(mx))
print(">=1 MW por volcan", dict(sorted(vol.items())))
