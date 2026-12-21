# -*- coding: utf-8 -*-
"""Efecto del piso propio de la auditoría (2026-09-01) sobre la frontera del día de VIIRS, con los datos reales.
Frontera con el piso viejo (DIA_DESDE - 7 días) y con el nuevo; alertas VIIRS diurnas de la tabla de MIROVA entre las
dos fronteras (todas y de 1 MW o más) y cuántas tienen pasada nuestra publicada (VRP > 0, clase cumbre) a 7 minutos.
Uso: python -I impacto_piso.py <worktree> <dir_datos> <csv_tabla> <csv_ocr>"""
import sys, io, os, json
from datetime import datetime, timezone
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
WT, DATOS, TAB, OCR = sys.argv[1:5]
sys.path[:0] = [os.path.join(WT, "scripts"), WT]
import auto_audit_weekly as aa
import importlib.util
# el worktree es sparse (sin data/): el cargador de la referencia se toma del árbol completo de S230 (b66b3d78)
_sp = importlib.util.spec_from_file_location("ref_unif", "C:/vrp-trabajo/temporales/s230/discrepancias/main/scripts/referencia_mirova_unificada.py")
_m = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_m)
cargar_referencia_unificada = _m.cargar_referencia_unificada
nuevo = aa.inicio_dia_viirs(DATOS)
aa._INICIO_DIA_VIIRS.clear()
guard = dict(aa.PISO_DIA_AUDITORIA); aa.PISO_DIA_AUDITORIA.clear()
viejo = aa.inicio_dia_viirs(DATOS)
aa.PISO_DIA_AUDITORIA.update(guard)
print("frontera VIIRS diurna con el piso viejo:", viejo, "| con el nuevo:", nuevo)
coords = aa._coords_por_volcan()
recs = {}
for f in os.listdir(DATOS):
    if f.endswith(".json"):
        recs[f[:-5]] = [r for r in json.load(open(os.path.join(DATOS, f), encoding="utf-8"))["records"] if str(r.get("sensor", "")).startswith("VIIRS")]
def b(s): return "VIIRS750" if s.endswith("_750") else "VIIRS375"
n = {"todas": [0, 0], ">=1MW": [0, 0]}; sin = []
for f in cargar_referencia_unificada(TAB, OCR):
    if f["source"] != "CONS" or not f["sensor_bucket"].startswith("VIIRS"): continue
    if not (f["tipo"] == "ALERTA_TERMICA" and (f["vrp_mw"] or 0) > 0): continue
    dt = datetime.strptime(f["fecha_utc"][:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    if not (nuevo <= dt < viejo): continue
    lat, lon = coords[f["volcano"]]
    if aa._solar_elevation(lat, lon, dt) <= 0: continue
    pub = any(b(r["sensor"]) == f["sensor_bucket"] and (r.get("vrp_mw") or 0) > 0 and r.get("distance_class") == "summit"
              and abs((datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc) - dt).total_seconds()) <= 420
              for r in recs.get(f["volcano"], []))
    for k in ("todas",) + ((">=1MW",) if f["vrp_mw"] >= 1 else ()):
        n[k][0] += 1; n[k][1] += pub
    if f["vrp_mw"] >= 1 and not pub: sin.append((f["volcano"], f["sensor_bucket"], f["fecha_utc"][:16], f["vrp_mw"]))
print("alertas VIIRS diurnas de MIROVA que entran a la paridad [alertas, publicadas por nosotros]:", n)
print("de 1 MW o más sin publicar:", sin)
