# -*- coding: utf-8 -*-
import datetime as dt, json, math, sys
sys.path.insert(0, r"D:\vrp-trabajo\temporales\s221\anticipacion\verificador")
import v1_recalculo as V
import numpy as np
R = json.load(open(r"D:\vrp-trabajo\temporales\s221\anticipacion\salida\resultado.json", encoding="utf-8"))
EPI = {"NevadosDeChillan": [("E1", "2026-06-15"), ("E2", "2026-09-25")], "Villarrica": [("E3", "2026-06-03"), ("E4", "2026-08-16")]}
EPS_ALL = {"NevadosDeChillan": [("E1", "2026-06-15"), ("E2", "2026-09-25")], "Villarrica": [("E3", "2026-06-03"), ("E4", "2026-08-16")]}
for v in EPI:
    d = V.load(v)
    # MIROVA+OCR señal
    M = d["M"]; inner = d["inner"]
    mo = set(d["mir_sig"]); mo_obs = set(d["mir_obs"])
    for r in M["records"]:
        if r.get("dia") or r["source"] != "ocr": continue
        n = V.night(r["datetime_utc"]); mo_obs.add(n)
        pis = 0.05 if r["sensor"] == "VIIRS375" else 0
        dk = r.get("distancia_km")
        if (r["VRP_MW"] or 0) > pis and (dk is None or dk <= inner): mo.add(n)
    excl = set()
    for _, t in EPS_ALL[v]:
        t0 = dt.date.fromisoformat(t); excl |= set(V.rng(t0 - dt.timedelta(days=90), t0 + dt.timedelta(days=60)))
    last = max(d["prod_obs"])
    q = []
    for n in V.rng(dt.date(2026, 1, 10), last):
        if n in excl or n not in d["prod_obs"] or n not in mo_obs: continue
        if any(n + dt.timedelta(days=k) in mo for k in range(-15, 16)): continue
        q.append(n)
    mxq = [d["mx"][n] for n in q if n in d["mx"]]
    print(v, "quietas", len(q), "(corrida", R["costos"][v]["n_quietas"], ")", "q99", np.quantile(mxq, .99), "q95", np.quantile(mxq, .95), "corrida", R["costos"][v]["umbral_q99"], R["costos"][v]["umbral_q95"])
    print("   rango quietas:", q[0], q[-1], "meses:", sorted({n.strftime('%Y-%m') for n in q}))
    print("   margen quietas ordenado top5:", sorted(mxq)[-5:])
    # sensibilidad al umbral
    for eid, t in EPS_ALL[v]:
        t0 = dt.date.fromisoformat(t); a, b = t0 - dt.timedelta(days=30), t0 + dt.timedelta(days=60)
        fm = V.first(d["mir_sig"], a, b)
        print(f"  {eid} MIROVA primera {fm}")
        for u in (0.6, 0.65, 0.70, 0.7298, 0.74, 0.75, 0.77, 0.80, 0.85, 0.9, 1.0):
            s = {n for n, m in d["mx"].items() if m >= u}
            f1, fs = V.first(s, a, b), V.first(s, a, b, True)
            base = [n for n in V.rng(t0 - dt.timedelta(days=90), t0 - dt.timedelta(days=31)) if n in d["prod_obs"]]
            fb = sum(1 for n in base if n in s) / len(base)
            print(f"     u={u:<6} base {fb:.2f}{' YA' if fb>0.2 else '   '} primera {f1} sost {fs} antic_sost {(fm-fs).days if (fm and fs) else None}")
