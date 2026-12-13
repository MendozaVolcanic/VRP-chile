# -*- coding: utf-8 -*-
"""Investigación posterior (no sellada, declarada en el informe): noche a noche en las ventanas de E1 y E2, qué pasadas
dieron el margen máximo, si MIROVA tenía pasadas esa noche y qué publicó producción."""
import datetime as dt, json, sys
sys.path.insert(0, r"D:\vrp-trabajo\temporales\s221\anticipacion")
import anticipacion as A
D = r"D:\vrp-trabajo\temporales\s221\anticipacion\datos"
v, lat, lon, inner = "NevadosDeChillan", -36.863, -71.377, 5.0
P = json.load(open(D + r"\mirova_equivalent\%s.json" % v, encoding="utf-8"))["records"]
M = json.load(open(D + r"\mirova\%s.json" % v, encoding="utf-8"))
mir_pas = {}
for s, l in M["pasadas_tabla"]["rutina"].items():
    for ts in l:
        if A.zenit_solar(ts, lat, lon) > 90:
            mir_pas.setdefault(A.noche(ts), []).append(s + " " + ts[11:])
mir_rec = {}
for r in M["records"]:
    if not r.get("dia"):
        mir_rec.setdefault(A.noche(r["datetime_utc"]), []).append(f"{r['sensor']} {r['datetime_utc'][11:]} {r['VRP_MW']}MW d{r['distancia_km']} {r['source']}")
for a, b in ((dt.date(2026, 5, 10), dt.date(2026, 6, 20)), (dt.date(2026, 8, 24), dt.date(2026, 9, 8))):
    print(f"\n=== {a} a {b}")
    for n in A.rango_noches(a, b):
        ps = [r for r in P if A.es_noche_rec(r) and A.noche(r["datetime_utc"]) == n]
        best = max(ps, key=lambda r: A.margen(r) or -1, default=None)
        pub = [f"{r['sensor']} {r['vrp_mw']:.2f}MW d{r.get('final_hotspot_dist_km')}" for r in ps if (r.get('vrp_mw') or 0) > 0]
        bm = A.margen(best) if best else None
        cd = ((best or {}).get("diag_codigo_mirova") or {}).get("s1", {}).get("celda_decisiva") or {}
        print(f"{n} np {len(ps):2d} mx {bm if bm is None else round(bm,2)} [{best['sensor'] if best else ''} {best['datetime_utc'][11:] if best else ''} cen {best.get('sensor_zenith_deg') if best else ''} zona {cd.get('zona')} f{cd.get('fila')}c{cd.get('col')}]"
              f" | prod {pub} | MIROVA pasadas {len(mir_pas.get(n, []))} alertas {mir_rec.get(n, [])}")
