# -*- coding: utf-8 -*-
"""Alertas diurnas de MIROVA >= 1 MW del 1-sep al 25-nov (tramo del PR #1378) y qué tiene el record del PR a 7 min.
Con la misma regla K del preregistro aplicada al record del PR (margen de la celda decisiva)."""
import sys, io, os, json
from datetime import datetime, timezone
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
MAIN, REF, PR = sys.argv[1:4]
sys.path[:0] = [os.path.join(MAIN, "scripts"), MAIN]
import banco_paridad as bp
from referencia_mirova_unificada import cargar_referencia_unificada
coords = bp._coords_por_volcan()
filas = cargar_referencia_unificada(os.path.join(REF, "registro_vrp_consolidado.csv"), os.path.join(REF, "registro_vrp_ocr.csv"))
recs = {v: json.load(open(os.path.join(PR, v + ".json"), encoding="utf-8"))["records"] for v in ("NevadosDeChillan", "Lascar")}
def bucket(s):
    return "MODIS" if "MODIS" in s else ("VIIRS750" if s.endswith("750") else "VIIRS375")
n = 0; nopub = []
for f in filas:
    if f["source"] != "CONS" or not ("2026-09-01" <= f["fecha_utc"][:10] <= "2026-11-25"):
        continue
    if not (f["tipo"] == "ALERTA_TERMICA" and (f["vrp_mw"] or 0) >= 1):
        continue
    dt = datetime.strptime(f["fecha_utc"][:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    lat, lon = coords[f["volcano"]]
    if not bp.es_pasada_diurna_descartada(f["sensor_bucket"], lat, lon, dt):
        continue
    n += 1
    m = [r for r in recs[f["volcano"]] if bucket(r["sensor"]) == f["sensor_bucket"] and
         abs((datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc) - dt).total_seconds()) <= 420]
    pub = [r for r in m if (r.get("vrp_mw") or 0) > 0 and r.get("distance_class") == "summit"]
    if not pub:
        nopub.append((f, m))
print("alertas diurnas >= 1 MW de MIROVA en el tramo del PR:", n, "| sin record nuestro publicado (summit, VRP > 0) a 7 min:", len(nopub))
for f, m in nopub:
    print(f["volcano"], f["sensor_bucket"], f["fecha_utc"][:16], f["vrp_mw"], "MW a", f["dist_km"], "km")
    for r in m:
        dg = r.get("diag_codigo_mirova") or {}
        print("   ", r["sensor"], r["datetime_utc"], "vrp", r.get("vrp_mw"), "clase", r.get("distance_class"), "px",
              r.get("n_anomalous_pixels"), "sin_dato", dg.get("celdas_sin_dato"), "motivo", dg.get("motivo_vacio"),
              "decisiva", (dg.get("s1") or {}).get("celda_decisiva"), "cenit", r.get("sensor_zenith_deg"))
    if not m:
        print("    sin record a 7 min")
