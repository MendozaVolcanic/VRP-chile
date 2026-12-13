# -*- coding: utf-8 -*-
"""Placebo: con el umbral q99 de la corrida, ¿que fraccion de ventanas de 30 noches AL AZAR (terminando una noche calma
cualquiera) contiene un inicio sostenido de q99, comparada con las ventanas que terminan en un inicio de MIROVA?"""
import datetime as dt, json, sys
sys.path.insert(0, r"D:\vrp-trabajo\temporales\s221\anticipacion\verificador")
import v1_recalculo as V
R = json.load(open(r"D:\vrp-trabajo\temporales\s221\anticipacion\salida\resultado.json", encoding="utf-8"))
ini, fin = dt.date(2026,1,10), dt.date(2026,12,10)
for v in ("NevadosDeChillan", "Villarrica"):
    d = V.load(v); u = R["costos"][v]["umbral_q99"]
    s = {n for n, m in d["mx"].items() if m >= u}
    def sost(n): return n in s and sum(1 for m in V.rng(n, n+dt.timedelta(days=6)) if m in s) >= 3
    mir = d["mir_sig"]
    def calma(n): return not any(m in mir for m in V.rng(n-dt.timedelta(days=15), n-dt.timedelta(days=1)))
    onsets = [n for n in V.rng(ini+dt.timedelta(days=15), fin) if n in mir and calma(n)]
    def hay(n):  # algun noche sostenida q99 en [n-30, n-1]
        return any(sost(m) and d["mx"].get(m) is not None for m in V.rng(n-dt.timedelta(days=30), n-dt.timedelta(days=1)))
    hits = [hay(n) for n in onsets]
    nulo = [n for n in V.rng(ini+dt.timedelta(days=30), fin) if calma(n) and n not in mir]
    ph = sum(hay(n) for n in nulo)/len(nulo)
    print(f"{v}: inicios MIROVA desde calma {len(onsets)} {[str(x)[5:] for x in onsets]}; con q99 sostenido en los 30 d previos: {sum(hits)}/{len(onsets)}; "
          f"nulo (noches calmas cualquiera): {ph:.2f} de {len(nulo)} noches")
