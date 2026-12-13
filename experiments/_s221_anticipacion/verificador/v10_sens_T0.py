# -*- coding: utf-8 -*-
import datetime as dt, json, sys
sys.path.insert(0, r"D:\vrp-trabajo\temporales\s221\anticipacion\verificador")
import v1_recalculo as V
R = json.load(open(r"D:\vrp-trabajo\temporales\s221\anticipacion\salida\resultado.json", encoding="utf-8"))
d = V.load("NevadosDeChillan"); u = R["costos"]["NevadosDeChillan"]["umbral_q99"]
s = {n for n, m in d["mx"].items() if m >= u}
print("E2 con otros T0 (todo lo demas igual):")
for t in ("2026-09-18","2026-09-22","2026-09-25","2026-09-29"):
    t0 = dt.date.fromisoformat(t); a, b = t0-dt.timedelta(days=30), t0+dt.timedelta(days=60)
    base = [n for n in V.rng(t0-dt.timedelta(days=90), t0-dt.timedelta(days=31)) if n in d["prod_obs"]]
    fb = sum(1 for n in base if n in s)/len(base)
    fm = V.first(d["mir_sig"], a, b)
    print(f"  T0 {t}: MIROVA primera {fm}; q99 base {fb:.2f}{' (YA_ENCENDIDO)' if fb>0.2 else ''}; q99 primera {V.first(s,a,b)} sost {V.first(s,a,b,True)}")
print("E1 con T0 +-3 d:")
for t in ("2026-06-12","2026-06-15","2026-06-18"):
    t0 = dt.date.fromisoformat(t); a, b = t0-dt.timedelta(days=30), t0+dt.timedelta(days=60)
    base = [n for n in V.rng(t0-dt.timedelta(days=90), t0-dt.timedelta(days=31)) if n in d["prod_obs"]]
    print(f"  T0 {t}: MIROVA primera {V.first(d['mir_sig'],a,b)}; q99 primera {V.first(s,a,b)} sost {V.first(s,a,b,True)}")
