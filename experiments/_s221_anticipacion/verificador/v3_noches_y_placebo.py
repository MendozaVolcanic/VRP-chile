# -*- coding: utf-8 -*-
import datetime as dt, json, sys
sys.path.insert(0, r"D:\vrp-trabajo\temporales\s221\anticipacion\verificador")
import v1_recalculo as V
R = json.load(open(r"D:\vrp-trabajo\temporales\s221\anticipacion\salida\resultado.json", encoding="utf-8"))
d = V.load("NevadosDeChillan")
for n in ("2026-05-13","2026-05-17","2026-05-18","2026-05-19","2026-05-20","2026-05-23","2026-08-30","2026-09-03","2026-09-04","2026-09-05"):
    n = dt.date.fromisoformat(n); print(n, round(d["mx"].get(n, -1), 4), "prod_sig", n in d["prod_sig"], "mir_sig", n in d["mir_sig"])
# MIROVA y produccion mirando 90 noches antes de T0 (fuera de la ventana de busqueda)
for v, t in (("NevadosDeChillan","2026-06-15"),("NevadosDeChillan","2026-09-25"),("Villarrica","2026-06-03"),("Villarrica","2026-08-16")):
    dd = V.load(v); t0 = dt.date.fromisoformat(t)
    pre = [n for n in V.rng(t0-dt.timedelta(days=90), t0-dt.timedelta(days=31)) if n in dd["mir_sig"]]
    prp = [n for n in V.rng(t0-dt.timedelta(days=90), t0-dt.timedelta(days=31)) if n in dd["prod_sig"]]
    print(v, t, "MIROVA alertas en linea base:", [str(x) for x in pre], "| produccion:", len(prp), "noches")
# placebo: cumulos sostenidos q99 en toda la historia de Chillan y seguimiento de MIROVA
for v in ("NevadosDeChillan", "Villarrica", "Copahue", "Llaima"):
    dd = V.load(v); u = R["costos"][v]["umbral_q99"]
    s = {n for n, m in dd["mx"].items() if m >= u}
    ini = dt.date(2026, 1, 10); fin = max(dd["prod_obs"])
    # inicios de racha sostenida (>=3 en 7) separados por >7 noches sin senal
    ons, last = [], None
    for n in V.rng(ini, fin):
        if n in s and sum(1 for m in V.rng(n, n+dt.timedelta(days=6)) if m in s) >= 3:
            if last is None or (n - last).days > 7: ons.append(n)
            last = n
    # para cada inicio: MIROVA alerta en [n+1, n+30]?
    res = []
    for n in ons:
        sig_antes = any(m in dd["mir_sig"] for m in V.rng(n-dt.timedelta(days=15), n))
        sig_desp = any(m in dd["mir_sig"] for m in V.rng(n+dt.timedelta(days=1), n+dt.timedelta(days=30)))
        res.append((str(n), "MIROVA<=15d antes" if sig_antes else "", "MIROVA 1-30d despues" if sig_desp else ""))
    print(f"\n{v} u={u}: noches q99 {len(s)} de {len(dd['prod_obs'])}; inicios sostenidos desde 2026-01-10: {len(ons)}")
    for r in res: print("   ", r)
