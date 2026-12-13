# -*- coding: utf-8 -*-
import datetime as dt, json, sys
sys.path.insert(0, r"D:\vrp-trabajo\temporales\s221\anticipacion\verificador")
import v1_recalculo as V
R = json.load(open(r"D:\vrp-trabajo\temporales\s221\anticipacion\salida\resultado.json", encoding="utf-8"))
for v in ("NevadosDeChillan", "Villarrica"):
    d = V.load(v); u = R["costos"][v]["umbral_q99"]
    s = {n for n, m in d["mx"].items() if m >= u}
    mir = sorted(d["mir_sig"]); 
    print("\n", v, "MIROVA tabla (noches con alerta en inner):", len(mir))
    print("  ", " ".join(str(x)[5:] for x in mir))
    # tasa base: fraccion de noches (2026-01-10..2026-11-12) con alerta MIROVA en las 30 siguientes
    ini, fin = dt.date(2026,1,10), dt.date(2026,11,12)
    ns = list(V.rng(ini, fin))
    hit = sum(1 for n in ns if any(m in d["mir_sig"] for m in V.rng(n+dt.timedelta(days=1), n+dt.timedelta(days=30))))
    print(f"  tasa base: {hit}/{len(ns)} = {hit/len(ns):.2f} de las noches tienen alerta MIROVA en las 30 siguientes")
    # sin alerta MIROVA en las 15 previas (arranque desde calma)
    calm = [n for n in ns if not any(m in d["mir_sig"] for m in V.rng(n-dt.timedelta(days=15), n))]
    hitc = sum(1 for n in calm if any(m in d["mir_sig"] for m in V.rng(n+dt.timedelta(days=1), n+dt.timedelta(days=30))))
    print(f"  desde calma (sin MIROVA 15 d antes): {hitc}/{len(calm)} = {hitc/len(calm):.2f}")
    # inicios sostenidos q99 desde calma
    ons=[]; last=None
    for n in V.rng(ini, fin):
        if n in s and sum(1 for m in V.rng(n, n+dt.timedelta(days=6)) if m in s) >= 3:
            if last is None or (n-last).days > 7: ons.append(n)
            last = n
    calm_ons = [n for n in ons if not any(m in d["mir_sig"] for m in V.rng(n-dt.timedelta(days=15), n))]
    for n in calm_ons:
        nxt = [m for m in mir if m > n]
        print("   inicio q99 desde calma", n, "-> primera alerta MIROVA siguiente", nxt[0] if nxt else None, "(", (nxt[0]-n).days if nxt else None, "d )")
