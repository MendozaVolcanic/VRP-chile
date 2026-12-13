# -*- coding: utf-8 -*-
"""Variante (no preregistrada, diagnostico): contar solo pasadas de produccion que MIROVA tambien listo (fila de la tabla
del mismo producto +-3 min), para separar 'umbral mas bajo' de 'MIROVA no tiene esa pasada'."""
import datetime as dt, json, sys
sys.path.insert(0, r"D:\vrp-trabajo\temporales\s221\anticipacion\verificador")
import v1_recalculo as V
from v6_pasadas_en_tabla import tabla_pasadas
R = json.load(open(r"D:\vrp-trabajo\temporales\s221\anticipacion\salida\resultado.json", encoding="utf-8"))
def fam(s): return "MODIS" if s.startswith("MODIS") else ("VIIRS" if s.endswith("_750") else "VIIRS375")
for v, eps in (("NevadosDeChillan", [("E1","2026-06-15"),("E2","2026-09-25")]),):
    d = V.load(v); tab = tabla_pasadas(d["M"]); u = R["costos"][v]["umbral_q99"]
    mx = {}
    for r in d["P"]:
        sz = r.get("solar_zenith_deg")
        if sz is None or sz <= 90: continue
        t = dt.datetime.strptime(r["datetime_utc"][:16], "%Y-%m-%d %H:%M")
        if not any(s == fam(r["sensor"]) and abs((t0-t).total_seconds()) <= 180 for s, t0 in tab): continue
        m = ((r["diag_codigo_mirova"].get("s1") or {}).get("celda_decisiva") or {}).get("margen")
        if m is not None: n = V.night(r["datetime_utc"]); mx[n] = max(mx.get(n, -9), m)
    for eid, t in eps:
        t0 = dt.date.fromisoformat(t); a, b = t0-dt.timedelta(days=30), t0+dt.timedelta(days=60)
        fm = V.first(d["mir_sig"], a, b)
        for nom, uu in (("margen>=1.0", 1.0), ("q99", u)):
            s = {n for n, m in mx.items() if m >= uu}
            print(eid, nom, "primera", V.first(s, a, b), "sost", V.first(s, a, b, True), "| MIROVA", fm)
