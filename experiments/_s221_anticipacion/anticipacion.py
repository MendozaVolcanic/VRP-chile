# -*- coding: utf-8 -*-
"""Estudio retrospectivo de anticipación (S221). Sólo lectura de copias de origin/main y del brazo p250 del laboratorio.

POR QUÉ: la pregunta es si algún umbral más bajo que el de MIROVA ve la primera noche de un episodio antes que MIROVA,
y a qué costo de falsas alarmas en tiempo tranquilo (A98). Las reglas están en PREREGISTRO.md; este archivo las
implementa sin elegir nada a la vista de los datos. Uso:
    python -I anticipacion.py <carpeta_datos> <episodios.csv> <carpeta_lab_o_-> <carpeta_salida>
"""
import csv
import datetime as dt
import json
import math
import os
import sys

# ------------------------------------------------------------------ parámetros sellados (PREREGISTRO §4)
W_PRE = 30          # noches antes de T0 donde se busca la primera señal
W_POST = 60         # noches después de T0
BASE_INI, BASE_FIN = 90, 31   # línea base: [T0-90, T0-31]
CRONICO = 0.20      # fracción de noches observadas con señal en la línea base que vuelve «ya encendido» al detector
SOST_N, SOST_K = 7, 3          # sostenida: >= 3 noches con señal en [n, n+6]
QUIETO_MARGEN = 15  # noches sin señal de MIROVA a cada lado para que una noche sea tranquila
SEP_CUMULO = 7      # noches sin señal que separan dos cúmulos de falsa alarma
P_AZAR_MAX = 0.10   # anticipación CREÍBLE si la probabilidad de un falso cúmulo en la ventana es menor
APILADO_N = 5       # noches observadas en la media móvil del apilado
FIJOS = (1.0, 0.8, 0.6)
CUANTILES = (0.95, 0.99)
VIIRS375_PISO = 0.05            # D-9: alertas VIIRS 375 <= 0,05 MW cuentan como «MIROVA no vio nada»
INICIO_MIROVA = dt.date(2026, 1, 10)   # primera pasada de la tabla de MIROVA en el CSV (rutina)
TIER_A = ["Chaiten", "Copahue", "Isluga", "Lascar", "Lastarria", "Llaima", "NevadosDeChillan", "PlanchonPeteroa",
          "PuyehueCordonCaulle", "Tupungatito", "Villarrica"]


def noche(ts):
    """Fecha de la noche: UTC menos 12 h (misma convención que S220, senal_persistente)."""
    t = dt.datetime.strptime(ts[:16], "%Y-%m-%d %H:%M")
    return (t - dt.timedelta(hours=12)).date()


def zenit_solar(ts, lat, lon):
    """Ángulo cenital solar (grados), algoritmo NOAA simplificado; sólo para decidir día o noche de una pasada de la
    tabla de MIROVA, que no trae la marca."""
    t = dt.datetime.strptime(ts[:16], "%Y-%m-%d %H:%M")
    n = t.timetuple().tm_yday
    hora = t.hour + t.minute / 60
    g = 2 * math.pi / 365 * (n - 1 + (hora - 12) / 24)
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g)
                    - 0.040849 * math.sin(2 * g))
    tst = hora * 60 + eqt + 4 * lon
    ha = math.radians(tst / 4 - 180)
    la = math.radians(lat)
    c = math.sin(la) * math.sin(decl) + math.cos(la) * math.cos(decl) * math.cos(ha)
    return math.degrees(math.acos(max(-1, min(1, c))))


def es_noche_rec(r):
    z = r.get("solar_zenith_deg")
    if z is not None:
        return z > 90
    d = r.get("diag_codigo_mirova") or {}
    return d.get("dayflag") == 0


def margen(r):
    d = r.get("diag_codigo_mirova") or {}
    cd = (d.get("s1") or {}).get("celda_decisiva")
    if cd and cd.get("margen") is not None and math.isfinite(cd["margen"]):
        return float(cd["margen"])
    return None


def cerca(r, inner):
    dk = r.get("final_hotspot_dist_km")
    return dk is not None and dk <= inner


def serie_records(recs, inner):
    """Por noche: observada, señal publicada (vrp > 0 dentro del inner) y margen máximo del 7 x 7 del cráter."""
    out = {}
    for r in recs:
        if not es_noche_rec(r):
            continue
        n = noche(r["datetime_utc"])
        o = out.setdefault(n, {"obs": True, "sig": False, "mx": None})
        if (r.get("vrp_mw") or 0) > 0 and cerca(r, inner):
            o["sig"] = True
        m = margen(r)
        if m is not None and (o["mx"] is None or m > o["mx"]):
            o["mx"] = m
    return out


def serie_mirova(d, lat, lon, inner, con_ocr):
    out = {}
    for sens, lst in (d.get("pasadas_tabla", {}).get("rutina", {}) or {}).items():
        for ts in lst:
            if zenit_solar(ts, lat, lon) > 90:
                out.setdefault(noche(ts), {"obs": True, "sig": False})
    for r in d.get("records", []):
        if r.get("dia"):
            continue
        if r.get("source") == "ocr" and not con_ocr:
            continue
        n = noche(r["datetime_utc"])
        o = out.setdefault(n, {"obs": True, "sig": False})
        v = r.get("VRP_MW") or 0
        piso = VIIRS375_PISO if r.get("sensor") == "VIIRS375" else 0.0
        dk = r.get("distancia_km")
        dentro = (dk is not None and dk <= inner) or (dk is None and r.get("source") == "ocr")
        if v > piso and dentro:
            o["sig"] = True
    return out


def rango_noches(a, b):
    n = a
    while n <= b:
        yield n
        n += dt.timedelta(days=1)


def primera(sig, obs, a, b, sostenida=False):
    """Primera noche con señal en [a, b]; sostenida: además >= SOST_K noches con señal en [n, n+SOST_N-1]."""
    for n in rango_noches(a, b):
        if not sig.get(n):
            continue
        if not sostenida:
            return n
        k = sum(1 for m in rango_noches(n, n + dt.timedelta(days=SOST_N - 1)) if sig.get(m))
        if k >= SOST_K:
            return n
    return None


def frac_base(sig, obs, t0):
    a, b = t0 - dt.timedelta(days=BASE_INI), t0 - dt.timedelta(days=BASE_FIN)
    no = [n for n in rango_noches(a, b) if obs.get(n)]
    if not no:
        return None, 0
    return sum(1 for n in no if sig.get(n)) / len(no), len(no)


def cumulos(sig, noches_validas):
    """Cúmulos de noches con señal separados por >= SEP_CUMULO noches sin señal, sobre un conjunto de noches."""
    ns = sorted(n for n in noches_validas if sig.get(n))
    grupos = []
    for n in ns:
        if grupos and (n - grupos[-1][-1]).days <= SEP_CUMULO:
            grupos[-1].append(n)
        else:
            grupos.append([n])
    return grupos


def cuantil(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    i = q * (len(xs) - 1)
    lo, hi = math.floor(i), math.ceil(i)
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)


def apilado(prod):
    """Media móvil del margen máximo nocturno sobre las últimas APILADO_N noches observadas con margen."""
    ns = sorted(n for n, o in prod.items() if o["mx"] is not None)
    out = {}
    for i in range(APILADO_N - 1, len(ns)):
        out[ns[i]] = sum(prod[m]["mx"] for m in ns[i - APILADO_N + 1:i + 1]) / APILADO_N
    return out


def main(carpeta, f_epis, carpeta_lab, salida):
    os.makedirs(salida, exist_ok=True)
    import yaml
    vy = yaml.safe_load(open(os.path.join(carpeta, "volcanoes.yaml"), encoding="utf-8"))
    vy = {x["name"]: x for x in (vy["volcanoes"] if isinstance(vy, dict) else vy)}
    epis = list(csv.DictReader(open(f_epis, encoding="utf-8")))
    for e in epis:
        e["T0"] = dt.date.fromisoformat(e["T0"])
    resultados, costos, series_fig = [], {}, {}
    for v in TIER_A:
        lat, lon, inner = vy[v]["lat"], vy[v]["lon"], float(vy[v]["inner_radius_km"])
        prod = serie_records(json.load(open(os.path.join(carpeta, "mirova_equivalent", v + ".json"),
                                            encoding="utf-8"))["records"], inner)
        k = {}
        for s in ("guardia_k_viirs", "guardia_k_modis"):
            for n, o in serie_records(json.load(open(os.path.join(carpeta, s, v + ".json"), encoding="utf-8"))
                                      ["records"], inner).items():
                q = k.setdefault(n, {"obs": True, "sig": False, "mx": None})
                q["sig"] = q["sig"] or o["sig"]
        k_ini = min(k) if k else None
        lab, lab_ini, lab_fin = {}, None, None
        if carpeta_lab != "-" and os.path.exists(os.path.join(carpeta_lab, v + ".json")):
            lab = serie_records(json.load(open(os.path.join(carpeta_lab, v + ".json"), encoding="utf-8"))["records"],
                                inner)
            lab_ini, lab_fin = (min(lab), max(lab)) if lab else (None, None)
        md = json.load(open(os.path.join(carpeta, "mirova", v + ".json"), encoding="utf-8"))
        mir = serie_mirova(md, lat, lon, inner, False)
        mir_ocr = serie_mirova(md, lat, lon, inner, True)
        apil = apilado(prod)
        if not prod:
            continue

        # ---------- tiempo tranquilo (PREREGISTRO §5)
        ultima = max(prod)
        sig_m = {n for n, o in mir_ocr.items() if o["sig"]}
        excl = set()
        for e in epis:
            if e["volcan"] == v:
                excl |= set(rango_noches(e["T0"] - dt.timedelta(days=BASE_INI), e["T0"] + dt.timedelta(days=W_POST)))
        quietas = []
        for n in rango_noches(INICIO_MIROVA, ultima):
            if n in excl or not prod.get(n) or not mir_ocr.get(n):
                continue
            if any((n + dt.timedelta(days=d)) in sig_m for d in range(-QUIETO_MARGEN, QUIETO_MARGEN + 1)):
                continue
            quietas.append(n)
        mx_q = [prod[n]["mx"] for n in quietas if prod[n]["mx"] is not None]
        ap_q = [apil[n] for n in quietas if n in apil]
        umbrales = {f"margen>={L}": L for L in FIJOS}
        for q in CUANTILES:
            u = cuantil(mx_q, q)
            if u is not None:
                umbrales[f"margen>=q{int(q*100)}"] = u
        u_ap = cuantil(ap_q, 0.99)

        dets = {"MIROVA": ({n: o["sig"] for n, o in mir.items()}, {n: True for n in mir}),
                "MIROVA+OCR": ({n: o["sig"] for n, o in mir_ocr.items()}, {n: True for n in mir_ocr}),
                "produccion": ({n: o["sig"] for n, o in prod.items()}, {n: True for n in prod}),
                "guardia_K": ({n: o["sig"] for n, o in k.items()}, {n: True for n in k}),
                "laboratorio_p250": ({n: o["sig"] for n, o in lab.items()}, {n: True for n in lab})}
        for nom, u in umbrales.items():
            dets[nom] = ({n: (o["mx"] is not None and o["mx"] >= u) for n, o in prod.items()}, {n: True for n in prod})
        if u_ap is not None:
            dets["apilado5>=q99"] = ({n: x >= u_ap for n, x in apil.items()}, {n: True for n in apil})

        # ---------- costo en tiempo tranquilo, por detector (sólo noches tranquilas que el detector observó)
        costos[v] = {"n_quietas": len(quietas), "umbral_q95": umbrales.get("margen>=q95"),
                     "umbral_q99": umbrales.get("margen>=q99"), "umbral_apilado_q99": u_ap, "det": {}}
        for nom, (sig, obs) in dets.items():
            qv = [n for n in quietas if obs.get(n)]
            if not qv:
                costos[v]["det"][nom] = None
                continue
            ns = sum(1 for n in qv if sig.get(n))
            gr = cumulos(sig, qv)
            gr_s = [g for g in gr if primera(sig, obs, g[0], g[-1], sostenida=True) is not None]
            costos[v]["det"][nom] = {"noches_obs": len(qv), "noches_senal": ns,
                                     "noches_falsas_por_30": round(30 * ns / len(qv), 2),
                                     "cumulos_sostenidos": len(gr_s),
                                     "cumulos_sost_por_30": round(30 * len(gr_s) / len(qv), 3),
                                     "lambda_sost_por_noche": len(gr_s) / len(qv)}

        # ---------- episodios
        for e in [x for x in epis if x["volcan"] == v]:
            t0 = e["T0"]
            a, b = t0 - dt.timedelta(days=W_PRE), t0 + dt.timedelta(days=W_POST)
            fila = {"id": e["id"], "volcan": v, "T0": t0.isoformat(), "tipo": e["tipo"], "det": {}}
            for nom, (sig, obs) in dets.items():
                cub = [n for n in rango_noches(a, b) if obs.get(n)]
                if len(cub) < 0.5 * (W_PRE + W_POST + 1):
                    fila["det"][nom] = {"estado": "SIN_COBERTURA", "noches_obs": len(cub)}
                    continue
                fb, nb = frac_base(sig, obs, t0)
                if fb is not None and fb > CRONICO:
                    fila["det"][nom] = {"estado": "YA_ENCENDIDO", "frac_base": round(fb, 3), "noches_base": nb}
                    continue
                p1 = primera(sig, obs, a, b)
                ps = primera(sig, obs, a, b, sostenida=True)
                fila["det"][nom] = {"estado": "OK", "frac_base": None if fb is None else round(fb, 3),
                                    "noches_base": nb, "primera": p1 and p1.isoformat(),
                                    "primera_sost": ps and ps.isoformat(),
                                    "dias_vs_T0": None if p1 is None else (t0 - p1).days,
                                    "dias_sost_vs_T0": None if ps is None else (t0 - ps).days}
            # anticipación contra MIROVA (sólo si MIROVA está OK y vio algo)
            m = fila["det"].get("MIROVA", {})
            tm = dt.date.fromisoformat(m["primera"]) if m.get("estado") == "OK" and m.get("primera") else None
            fila["evaluable"] = tm is not None and fila["det"].get("produccion", {}).get("estado") == "OK"
            fila["primera_MIROVA"] = tm and tm.isoformat()
            for nom, r in fila["det"].items():
                if r.get("estado") != "OK" or tm is None:
                    continue
                for clave, campo in (("primera", "antic_dias"), ("primera_sost", "antic_sost_dias")):
                    r[campo] = None if r.get(clave) is None else (tm - dt.date.fromisoformat(r[clave])).days
                c = costos[v]["det"].get(nom)
                g = sum(1 for n in rango_noches(a, tm - dt.timedelta(days=1)) if dets[nom][1].get(n))
                if c is None:
                    r["p_azar"], r["veredicto"] = None, "SIN_COSTO"
                    continue
                pa = 1 - math.exp(-c["lambda_sost_por_noche"] * g)
                r["p_azar"] = round(pa, 3)
                r["noches_ventana_previa"] = g
                ant = r.get("antic_sost_dias")
                if ant is None or ant < 1:
                    r["veredicto"] = "NO_ANTICIPA"
                elif pa < P_AZAR_MAX:
                    r["veredicto"] = "CREIBLE"
                else:
                    r["veredicto"] = "ANTICIPA_PERO_AZAR"
            resultados.append(fila)
            series_fig[e["id"]] = {
                "T0": t0.isoformat(), "volcan": v, "umbral_q99": umbrales.get("margen>=q99"),
                "noches": [{"n": n.isoformat(), "mx": prod[n]["mx"] if prod.get(n) else None,
                            "prod": bool(prod.get(n, {}).get("sig")), "mir": bool(mir.get(n, {}).get("sig")),
                            "mir_obs": bool(mir.get(n)), "k": bool(k.get(n, {}).get("sig")),
                            "lab": bool(lab.get(n, {}).get("sig")) if lab else None}
                           for n in rango_noches(t0 - dt.timedelta(days=BASE_INI), b)]}

    # ---------- respuesta (PREREGISTRO §6): detector primario margen>=q99 sostenido
    ev = [f for f in resultados if f["evaluable"]]
    prim = "margen>=q99"
    cre = [f for f in ev if f["det"].get(prim, {}).get("veredicto") == "CREIBLE"]
    control = [f for f in ev if f["det"]["produccion"].get("antic_dias") is not None]
    if len(ev) < 3:
        resp = "NO_SE_PUEDE_SABER"
    elif len(cre) == 0:
        resp = "NO"
    elif len(cre) >= 2 and len(cre) >= len(ev) / 2:
        resp = "SI"
    else:
        resp = "DEPENDE"
    resumen = {"respuesta": resp, "detector_primario": prim, "n_episodios": len(resultados), "n_evaluables": len(ev),
               "n_creibles_primario": len(cre),
               "control_produccion_antic_dias": {f["id"]: f["det"]["produccion"]["antic_dias"] for f in control},
               "creibles_por_detector": {}}
    noms = sorted({k for f in ev for k in f["det"]})
    for nom in noms:
        resumen["creibles_por_detector"][nom] = sum(1 for f in ev if f["det"].get(nom, {}).get("veredicto") == "CREIBLE")
    json.dump({"resumen": resumen, "episodios": resultados, "costos": costos},
              open(os.path.join(salida, "resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1,
              default=str)
    json.dump(series_fig, open(os.path.join(salida, "series_figura.json"), "w", encoding="utf-8"))
    print(json.dumps(resumen, ensure_ascii=False, indent=1))
    for f in resultados:
        print(f"\n== {f['id']} {f['volcan']} T0 {f['T0']} ({f['tipo']}) evaluable={f['evaluable']} "
              f"primera MIROVA={f['primera_MIROVA']}")
        for nom, r in f["det"].items():
            print(f"   {nom:18s} {json.dumps(r, ensure_ascii=False, default=str)}")
    print("\n== costo en tiempo tranquilo (noches falsas por 30 noches observadas; cúmulos sostenidos por 30)")
    for v, c in costos.items():
        print(f"-- {v}: {c['n_quietas']} noches tranquilas; q95={c['umbral_q95']} q99={c['umbral_q99']} "
              f"apilado_q99={c['umbral_apilado_q99']}")
        for nom, r in c["det"].items():
            if r:
                print(f"   {nom:18s} obs {r['noches_obs']:4d} senal {r['noches_senal']:4d} "
                      f"falsas/30 {r['noches_falsas_por_30']:6.2f} cumulos_sost/30 {r['cumulos_sost_por_30']:6.3f}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
