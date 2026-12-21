# -*- coding: utf-8 -*-
"""S230, Los Venados (laboratorio, perfil experimental): ¿qué campo geotermal de Cordón Caulle irradia más de noche?
Escrito antes de tener los datos (PREREGISTRO.md). Lee pasadas.csv de medir.py.

POR QUÉ apilar y comparar por pares de pasadas. Un campo geotermal débil queda bajo el ruido de una noche (S223); el
promedio de N pasadas baja el ruido. Comparar dos áreas en las MISMAS pasadas cancela lo que cambia de noche en noche
(nube, cenit, nieve). El intervalo se toma remuestreando noches enteras (las pasadas de una noche no son
independientes). El placebo hace la misma comparación entre discos de control (sin calor conocido): la fracción de
pares que «se distinguen» es la tasa de falsas diferencias del instrumento.

Uso: python -I comparar.py <carpeta con pasadas.csv>; escribe comparar.json y comparar_salida.txt.
"""
import csv, io, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
OUT = sys.argv[1]
SAL = io.open(os.path.join(OUT, "comparar_salida.txt"), "w", encoding="utf-8")
NBOOT, NBOOT_PLACEBO, NPLACEBO, SEMILLA = 2000, 400, 200, 230
RADIO = {a[0]: a[4] for a in C.AREAS}


def log(*a):
    print(*a, flush=True)
    print(*a, file=SAL, flush=True)


filas = list(csv.DictReader(open(os.path.join(OUT, "pasadas.csv"), encoding="utf-8")))
cen = {r["t_utc"] + r["plat"]: float(r["cenit"]) for r in filas if r["tipo"] == "area" and r["clave"] == "crater"}
CONJ = {"todas": lambda p: True, "cenit<40": lambda p: cen.get(p, 99) < 40}


def tabla(med):
    """{id: {pasada: valor}} y {pasada: noche} para la medida med."""
    v, noche = {}, {}
    for r in filas:
        if r[med] in ("", None):
            continue
        p = r["t_utc"] + r["plat"]
        v.setdefault(r["id"], {})[p] = float(r[med])
        noche[p] = r["noche"]
    return v, noche


def diferencia(a, b, noche, filtro, nboot, rng):
    """Media de a - b en las pasadas donde ambos valen; intervalo 95 % por remuestreo de noches."""
    ps = [p for p in a if p in b and filtro(p)]
    if len(ps) < 10:
        return None
    por = {}
    for p in ps:
        por.setdefault(noche[p], []).append(a[p] - b[p])
    ns = sorted(por)
    s = np.array([sum(por[n]) for n in ns])
    c = np.array([len(por[n]) for n in ns])
    est = s.sum() / c.sum()
    idx = rng.integers(0, len(ns), size=(nboot, len(ns)))
    bt = s[idx].sum(1) / c[idx].sum(1)
    lo, hi = np.percentile(bt, [2.5, 97.5])
    return {"dif": float(est), "ic95": [float(lo), float(hi)], "n_pasadas": len(ps), "n_noches": len(ns)}


def veredicto(d, a, b):
    if d is None:
        return "SIN DATO"
    if d["ic95"][0] > 0:
        return f"{a} SUPERA A {b}"
    if d["ic95"][1] < 0:
        return f"{b} SUPERA A {a}"
    return "NO SE DISTINGUEN"


res = {"apilado": {}, "pares": {}, "placebo": {}}
rng = np.random.default_rng(SEMILLA)
for med in ("vrp_mw", "vrp_corr_mw"):
    v, noche = tabla(med)
    for conj, f in CONJ.items():
        # apilado de cada área contra sus controles del mismo radio (como apilado.py de S223)
        for k, nom, la, lo, R in C.AREAS:
            xs = [x for p, x in v.get(k, {}).items() if f(p)]
            if not xs:
                continue
            a = float(np.mean(xs))
            ctl = np.array([np.mean([x for p, x in vv.items() if f(p)]) for i, vv in v.items()
                            if i.startswith(k + "_c") and sum(f(p) for p in vv) >= 0.5 * len(xs)])
            fr = float((ctl < a).mean())
            res["apilado"][f"{med}|{conj}|{k}"] = {"media_mw": a, "densidad_mw_km2": a / (math.pi * R * R), "n_pasadas": len(xs),
                                                  "n_controles": int(ctl.size), "ctrl_p95": float(np.percentile(ctl, 95)),
                                                  "fraccion_controles_bajo_el_area": fr,
                                                  "veredicto": "SOBRE EL RUIDO APILADO" if fr >= 0.95 else "DENTRO DEL RUIDO"}
            log(f"{med:12s} {conj:9s} {nom:17s} media {a:7.3f} MW ({a / (math.pi * R * R):6.3f} MW/km2, n {len(xs)}) | "
                f"{ctl.size} controles, P95 {np.percentile(ctl, 95):7.3f} | sobre {100 * fr:5.1f} % -> "
                f"{res['apilado'][f'{med}|{conj}|{k}']['veredicto']}")
        # pares: Los Venados contra cada área, en total (MW) y por km2
        for otro in ("azufral", "sopas", "crater", "trahuilco"):
            for escala in ("total", "densidad"):
                fa = 1.0 if escala == "total" else 1 / (math.pi * RADIO["venados"] ** 2)
                fb = 1.0 if escala == "total" else 1 / (math.pi * RADIO[otro] ** 2)
                a = {p: x * fa for p, x in v.get("venados", {}).items()}
                b = {p: x * fb for p, x in v.get(otro, {}).items()}
                d = diferencia(a, b, noche, f, NBOOT, rng)
                ver = veredicto(d, "VENADOS", otro.upper())
                res["pares"][f"{med}|{conj}|{escala}|venados-{otro}"] = {**(d or {}), "veredicto": ver}
                if d:
                    log(f"  {med} {conj} {escala:8s} Venados - {otro:9s}: {d['dif']:+.3f} [{d['ic95'][0]:+.3f}, "
                        f"{d['ic95'][1]:+.3f}] ({d['n_pasadas']} pasadas, {d['n_noches']} noches) -> {ver}")
        # placebo: pares de discos de control (R 0,6 contra R 0,5 y contra R 0,85), sin calor conocido
        for otro in ("sopas", "azufral"):
            for escala in ("total", "densidad"):
                ca = sorted(i for i in v if i.startswith("venados_c"))
                cb = sorted(i for i in v if i.startswith(otro + "_c"))
                prng = np.random.default_rng(SEMILLA + 1)
                dist = 0
                n_ok = 0
                for _ in range(NPLACEBO):
                    ia, ib = ca[prng.integers(len(ca))], cb[prng.integers(len(cb))]
                    fa = 1.0 if escala == "total" else 1 / (math.pi * RADIO["venados"] ** 2)
                    fb = 1.0 if escala == "total" else 1 / (math.pi * RADIO[otro] ** 2)
                    d = diferencia({p: x * fa for p, x in v[ia].items()}, {p: x * fb for p, x in v[ib].items()},
                                   noche, f, NBOOT_PLACEBO, prng)
                    if d is None:
                        continue
                    n_ok += 1
                    dist += veredicto(d, "A", "B") != "NO SE DISTINGUEN"
                tasa = dist / n_ok if n_ok else None
                res["placebo"][f"{med}|{conj}|{escala}|ctrl_venados-ctrl_{otro}"] = {"pares": n_ok, "distinguidos": dist, "tasa": tasa}
                log(f"  placebo {med} {conj} {escala:8s} control R0,6 - control R{RADIO[otro]}: {dist} de {n_ok} pares "
                    f"«se distinguen» (tasa {tasa if tasa is None else round(tasa, 3)})")
json.dump(res, open(os.path.join(OUT, "comparar.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
