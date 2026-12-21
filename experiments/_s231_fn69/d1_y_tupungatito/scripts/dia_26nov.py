# -*- coding: utf-8 -*-
"""Las alertas diurnas de MIROVA del 26-nov en adelante descartadas por el banco: ¿tenemos record a 7 min y qué publica?"""
import sys, io, os, json
from datetime import datetime, timezone, timedelta
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
MAIN, REF = sys.argv[1:3]
sys.path[:0] = [os.path.join(MAIN, "scripts"), MAIN]
import banco_paridad as bp
from referencia_mirova_unificada import cargar_referencia_unificada
coords = bp._coords_por_volcan()
recs = json.load(open(os.path.join(MAIN, "data/mirova_equivalent/NevadosDeChillan.json"), encoding="utf-8"))["records"]
filas = cargar_referencia_unificada(os.path.join(REF, "registro_vrp_consolidado.csv"), os.path.join(REF, "registro_vrp_ocr.csv"))
print("piso diurno VIIRS del banco:", getattr(bp, "_piso_dia", None))
for f in filas:
    if f["source"] != "CONS" or f["fecha_utc"][:10] < "2026-11-26" or f["fecha_utc"][:10] > "2026-12-19":
        continue
    if not (f["tipo"] == "ALERTA_TERMICA" and (f["vrp_mw"] or 0) >= 1) or f["sensor_bucket"] == "MODIS":
        continue
    dt = datetime.strptime(f["fecha_utc"][:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    lat, lon = coords[f["volcano"]]
    if not bp.es_pasada_diurna_descartada(f["sensor_bucket"], lat, lon, dt):
        continue
    m = [r for r in recs if (("750" in r["sensor"]) == (f["sensor_bucket"] == "VIIRS750")) and "VIIRS" in r["sensor"]
         and abs((datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc) - dt).total_seconds()) <= 420]
    print(f["volcano"], f["sensor_bucket"], f["fecha_utc"][:16], f["vrp_mw"], "| nuestros:",
          [(r["sensor"], r["datetime_utc"], r.get("vrp_mw"), r.get("distance_class")) for r in m] or "sin record")
