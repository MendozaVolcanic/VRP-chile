# -*- coding: utf-8 -*-
"""Investigación posterior (NO sellada): costo de los umbrales del sello medido sobre un tiempo tranquilo más largo.
POR QUÉ: el sello sólo tuvo 55 noches tranquilas en Chillán y 5 en Villarrica; λ = 0 con tan pocas noches no prueba
costo cero. Aquí: noches desde el 2025-02-15 observadas por producción, sin señal publicada de producción a ±15 noches
(producción es el clon de MIROVA: proxy de «MIROVA no vio nada» antes del 2026-01-10), fuera de las ventanas de los
episodios. Se usan los umbrales q95/q99 que fijó la corrida sellada (salida/resultado.json), sin recalcularlos."""
import datetime as dt, json, math, sys
sys.path.insert(0, r"D:\vrp-trabajo\temporales\s221\anticipacion")
import anticipacion as A
B = r"D:\vrp-trabajo\temporales\s221\anticipacion"
R = json.load(open(B + r"\salida\resultado.json", encoding="utf-8"))
epis = [e for e in R["episodios"]]
inner = {"NevadosDeChillan": 5.0, "Villarrica": 5.0}
for v in inner:
    prod = A.serie_records(json.load(open(B + r"\datos\mirova_equivalent\%s.json" % v, encoding="utf-8"))["records"], inner[v])
    sigp = {n for n, o in prod.items() if o["sig"]}
    excl = set()
    for e in epis:
        if e["volcan"] == v:
            t0 = dt.date.fromisoformat(e["T0"])
            excl |= set(A.rango_noches(t0 - dt.timedelta(days=90), t0 + dt.timedelta(days=60)))
    q = [n for n in sorted(prod) if n not in excl and not any((n + dt.timedelta(days=d)) in sigp for d in range(-15, 16))]
    c = R["costos"][v]
    print(f"== {v}: {len(q)} noches tranquilas ampliadas ({q[0] if q else ''} a {q[-1] if q else ''})")
    for nom, u in (("margen>=0.8", 0.8), ("margen>=q95", c["umbral_q95"]), ("margen>=q99", c["umbral_q99"])):
        sig = {n: (prod[n]["mx"] is not None and prod[n]["mx"] >= u) for n in prod}
        ns = sum(1 for n in q if sig[n])
        gr = [g for g in A.cumulos(sig, q) if A.primera(sig, None, g[0], g[-1], sostenida=True) is not None]
        lam = len(gr) / len(q) if q else float("nan")
        for G in (30,):
            p = 1 - math.exp(-lam * G)
        print(f"   {nom:12s} umbral {u:.3f}: noches con señal {ns} ({30*ns/len(q):.2f} por 30), cúmulos sostenidos {len(gr)} "
              f"({30*len(gr)/len(q):.2f} por 30), p_azar en 30 noches {p:.2f}")
