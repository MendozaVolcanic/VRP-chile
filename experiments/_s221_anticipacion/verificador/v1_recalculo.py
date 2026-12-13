# -*- coding: utf-8 -*-
"""Verificador independiente: recalcula desde los JSON crudos, SIN importar anticipacion.py.
Posicion solar: Astronomical Almanac (baja precision), distinta a la formula NOAA del analizador."""
import datetime as dt, json, math, sys, yaml
import numpy as np
D = r"D:\vrp-trabajo\temporales\s221\anticipacion\datos"
EP = {"E1": ("NevadosDeChillan", "2026-06-15"), "E2": ("NevadosDeChillan", "2026-09-25"),
      "E3": ("Villarrica", "2026-06-03"), "E4": ("Villarrica", "2026-08-16")}
VY = {x["name"]: x for x in yaml.safe_load(open(D + r"\volcanoes.yaml", encoding="utf-8"))["volcanoes"]}


def zen(ts, lat, lon):
    t = dt.datetime.strptime(ts[:16], "%Y-%m-%d %H:%M")
    jd = 367 * t.year - int(7 * (t.year + int((t.month + 9) / 12)) / 4) + int(275 * t.month / 9) + t.day + 1721013.5 \
        + (t.hour + t.minute / 60) / 24
    n = jd - 2451545.0
    L = (280.460 + 0.9856474 * n) % 360
    g = math.radians((357.528 + 0.9856003 * n) % 360)
    lam = math.radians(L + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g))
    eps = math.radians(23.439 - 0.0000004 * n)
    ra = math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam))
    dec = math.asin(math.sin(eps) * math.sin(lam))
    gmst = (280.46061837 + 360.98564736629 * n) % 360
    H = math.radians((gmst + lon) % 360) - ra
    la = math.radians(lat)
    c = math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(H)
    return math.degrees(math.acos(max(-1, min(1, c))))


def night(ts):
    t = dt.datetime.strptime(ts[:16], "%Y-%m-%d %H:%M")
    return (t - dt.timedelta(hours=12)).date()


def rng(a, b):
    while a <= b:
        yield a
        a += dt.timedelta(days=1)


def load(v):
    vy = VY[v]
    M = json.load(open(D + rf"\mirova\{v}.json", encoding="utf-8"))
    P = json.load(open(D + rf"\mirova_equivalent\{v}.json", encoding="utf-8"))["records"]
    lat, lon, inner = vy["lat"], vy["lon"], float(vy["inner_radius_km"])
    mir_obs, mir_sig = set(), set()
    for s, l in M["pasadas_tabla"]["rutina"].items():
        for ts in l:
            if zen(ts, lat, lon) > 90:
                mir_obs.add(night(ts))
    for r in M["records"]:
        if r.get("dia") or r["source"] == "ocr":
            continue
        n = night(r["datetime_utc"])
        mir_obs.add(n)
        pis = 0.05 if r["sensor"] == "VIIRS375" else 0
        if (r["VRP_MW"] or 0) > pis and r["distancia_km"] is not None and r["distancia_km"] <= inner:
            mir_sig.add(n)
    prod_obs, prod_sig, mx = set(), set(), {}
    nz = 0
    for r in P:
        sz = r.get("solar_zenith_deg")
        isn = (sz > 90) if sz is not None else (r["diag_codigo_mirova"].get("dayflag") == 0)
        if not isn:
            continue
        n = night(r["datetime_utc"])
        prod_obs.add(n)
        if (r.get("vrp_mw") or 0) > 0 and r.get("final_hotspot_dist_km") is not None and r["final_hotspot_dist_km"] <= inner:
            prod_sig.add(n)
        cd = ((r.get("diag_codigo_mirova") or {}).get("s1") or {}).get("celda_decisiva")
        if cd and cd.get("margen") is not None:
            m = cd["margen"]
            mx[n] = max(mx.get(n, -9), m)
    return dict(mir_obs=mir_obs, mir_sig=mir_sig, prod_obs=prod_obs, prod_sig=prod_sig, mx=mx, inner=inner, M=M, P=P)


def first(sig, a, b, sost=False):
    for n in rng(a, b):
        if n in sig:
            if not sost:
                return n
            if sum(1 for m in rng(n, n + dt.timedelta(days=6)) if m in sig) >= 3:
                return n
    return None


def run():
    R = json.load(open(r"D:\vrp-trabajo\temporales\s221\anticipacion\salida\resultado.json", encoding="utf-8"))
    ep = {f["id"]: f for f in R["episodios"]}
    cache = {}
    for eid, (v, t0s) in EP.items():
        d = cache.setdefault(v, load(v))
        t0 = dt.date.fromisoformat(t0s)
        a, b = t0 - dt.timedelta(days=30), t0 + dt.timedelta(days=60)
        fm, fp = first(d["mir_sig"], a, b), first(d["prod_sig"], a, b)
        u99 = R["costos"][v]["umbral_q99"]
        s99 = {n for n, m in d["mx"].items() if m >= u99}
        f99, f99s = first(s99, a, b), first(s99, a, b, True)
        o = ep[eid]["det"]
        print(f"{eid} {v} T0 {t0}: MIROVA {fm} (corrida {o['MIROVA'].get('primera')}) | prod {fp} (corrida {o['produccion'].get('primera')})"
              f" | q99>={u99:.4f} primera {f99} sost {f99s} (corrida {o['margen>=q99'].get('primera')} / {o['margen>=q99'].get('primera_sost')})")
    return cache


if __name__ == "__main__":
    run()
