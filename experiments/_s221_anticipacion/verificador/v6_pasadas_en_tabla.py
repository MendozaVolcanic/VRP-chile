# -*- coding: utf-8 -*-
"""¿La pasada de produccion que da el margen maximo de una noche existe en la tabla de MIROVA (rutina o alerta)?"""
import datetime as dt, json, sys
sys.path.insert(0, r"D:\vrp-trabajo\temporales\s221\anticipacion\verificador")
import v1_recalculo as V
def tabla_pasadas(M):
    out = []
    for s, l in M["pasadas_tabla"]["rutina"].items():
        for ts in l: out.append((s, dt.datetime.strptime(ts[:16], "%Y-%m-%d %H:%M")))
    for r in M["records"]:
        out.append((r["sensor"], dt.datetime.strptime(r["datetime_utc"][:16], "%Y-%m-%d %H:%M")))
    return out
def ok(tab, sens, t, tol=4):
    fam = ("MODIS",) if sens.startswith("MODIS") else (("VIIRS375", "VIIRS") )
    return any(s in fam and abs((t0 - t).total_seconds()) <= tol*60 for s, t0 in tab)
def f375(sens): return not sens.endswith("_750") and not sens.startswith("MODIS")
for v, dias in (("NevadosDeChillan", ["2026-05-13","2026-05-17","2026-05-18","2026-05-19","2026-05-23","2026-08-30","2026-09-03","2026-09-04"]),):
    d = V.load(v); tab = tabla_pasadas(d["M"])
    for n in dias:
        n = dt.date.fromisoformat(n); best = None
        for r in d["P"]:
            sz = r.get("solar_zenith_deg")
            if sz is None or sz <= 90 or V.night(r["datetime_utc"]) != n: continue
            m = ((r["diag_codigo_mirova"].get("s1") or {}).get("celda_decisiva") or {}).get("margen")
            if m is not None and (best is None or m > best[0]): best = (m, r["sensor"], r["datetime_utc"])
        t = dt.datetime.strptime(best[2][:16], "%Y-%m-%d %H:%M")
        print(n, "pasada del margen max:", best, "| en tabla MIROVA:", ok(tab, best[1], t))
# cobertura global (VIIRS 375 y MODIS, no 750) de las pasadas nocturnas de produccion en la tabla, 2026-01-10 en adelante
for v in ("NevadosDeChillan", "Villarrica"):
    d = V.load(v); tab = tabla_pasadas(d["M"]); tot = en = 0
    por = {}
    for r in d["P"]:
        sz = r.get("solar_zenith_deg")
        if sz is None or sz <= 90 or r["datetime_utc"] < "2026-01-10" or r["sensor"].endswith("_750"): continue
        tot += 1; e = ok(tab, r["sensor"], dt.datetime.strptime(r["datetime_utc"][:16], "%Y-%m-%d %H:%M"))
        en += e; k = r["sensor"]; a = por.setdefault(k, [0, 0]); a[0] += 1; a[1] += e
    print(v, f"pasadas nocturnas de produccion (375 y MODIS) con fila en la tabla: {en}/{tot}", {k: f"{b}/{a}" for k, (a, b) in por.items()})
