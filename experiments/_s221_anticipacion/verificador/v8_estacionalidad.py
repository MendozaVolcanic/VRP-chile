# -*- coding: utf-8 -*-
import datetime as dt, json, sys, collections
sys.path.insert(0, r"D:\vrp-trabajo\temporales\s221\anticipacion\verificador")
import v1_recalculo as V
R = json.load(open(r"D:\vrp-trabajo\temporales\s221\anticipacion\salida\resultado.json", encoding="utf-8"))
for v in ("NevadosDeChillan", "Villarrica"):
    d = V.load(v); u = R["costos"][v]["umbral_q99"]
    c = collections.defaultdict(lambda: [0, 0, []])
    for n in V.rng(dt.date(2025,2,15), dt.date(2026,12,10)):
        if n not in d["mx"]: continue
        if any((n+dt.timedelta(days=k)) in d["prod_sig"] for k in range(-15,16)): continue   # sin alerta de produccion a +-15
        k = n.strftime("%Y-%m"); c[k][0] += 1; c[k][1] += d["mx"][n] >= u; c[k][2].append(d["mx"][n])
    print(v, "u99 =", round(u,3), "(noches sin alerta de produccion a +-15; fraccion >= u99; mediana del margen max)")
    import statistics
    print("  " + "  ".join(f"{k}:{b}/{a}({statistics.median(m):.2f})" for k,(a,b,m) in sorted(c.items()) if a>=5))
