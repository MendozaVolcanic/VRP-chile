# -*- coding: utf-8 -*-
"""S224 radios térmicos: copia de cortes.py de areas-mas-meses con tres cambios declarados (PREREGISTRO.md de
radios_termicos): alfa por prueba desde VRP_ALFA (corrección por número de candidatos y lecturas), el mínimo de
controles independientes para tener potencia sale del alfa (N >= 1/alfa - 1; con 0,025 da 39, como el original), y el
centro de km y el área que presta su radio al área al azar desde VRP_PT y VRP_AZAR_DE. Texto original: S224, areas-mas-meses: las dos pruebas de PREREGISTRO.md (sellado) sobre un pasadas.csv ya calculado.
(a) noche a noche: binomial unilateral, p = 0,05 por noche; (b) apilado contra controles independientes en tres cortes
(todas, cenit < 40°, sólo despejadas). Alfa 0,025 por medida (dos medidas). Más el área al azar (semilla 20261215).
No recalcula ninguna VRP: lee pasadas.csv de medir_v.py (Chillán, Lastarria) o de medir.py de pcc (Cordón Caulle).

Uso: python -I cortes.py <etiqueta> <volcan> <sensor> <pasadas.csv> <pasadas_v375.csv> <noches_v375.csv> <salida.json>
"""
import csv, io, json, math, os, sys
from collections import defaultdict
from datetime import datetime
import numpy as np
from scipy.stats import binom

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
ETQ, VOL, SEN, F_PAS, F_P375, F_N375, F_OUT = sys.argv[1:8]
ALFA = float(os.environ.get("VRP_ALFA", "0.025"))
N_MIN = int(math.ceil(1.0 / ALFA - 1.0 - 1e-9))
SEMILLA = 20261215
import os
MEDIDAS = tuple(os.environ.get("VRP_MEDIDAS", "vrp_mw,vrp_corr_mw").split(","))   # ENMIENDA_2: + exceso_max_L
# centro usado por cada código para pasar grados a km (comun.PT de pcc; vent en comun_v)
PT = tuple(float(x) for x in os.environ["VRP_PT"].split(","))
KX, KY = 111.2 * math.cos(math.radians(PT[0])), 111.2
# área cuyo radio usa el área al azar: el campo geotermal más chico (PREREGISTRO.md)
AZAR_DE = os.environ["VRP_AZAR_DE"]


def dist(a, b):
    return math.hypot((a[0] - b[0]) * KY, (a[1] - b[1]) * KX)


def num(x):
    return None if x in ("", None, "None", "nan") else float(x)


filas = list(csv.DictReader(open(F_PAS, encoding="utf-8")))
areas = []
for r in filas:
    if r["tipo"] == "area" and r["clave"] not in areas:
        areas.append(r["clave"])

# cielo por pasada (imagen VIIRS 375 de la misma pasada) y por noche
p375 = {}
for r in csv.DictReader(open(F_P375, encoding="utf-8")):
    if r["tipo"] == "area":
        p375[(r["plat"], r["t_utc"])] = r["despejada_imagen"] == "True"
nubes = {r["noche"]: r["nubes"] for r in csv.DictReader(open(F_N375, encoding="utf-8"))}


def t_dt(t):
    return datetime.strptime(t[:16].replace(" ", "T"), "%Y-%m-%dT%H:%M")


def despejada_pasada(plat, t, noche):
    if SEN == "modis":
        return nubes.get(noche) == "despejada"
    tt = t_dt(t)
    cand = [v for (p, tv), v in p375.items() if p == plat and abs((t_dt(tv) - tt).total_seconds()) <= 600]
    return bool(cand) and cand[0]


def no_solapados(centros, R):
    elegidos = []
    for c in centros:
        if all(dist(c, e) >= 2 * R for e in elegidos):
            elegidos.append(c)
    return elegidos


res = {"etiqueta": ETQ, "volcan": VOL, "sensor": SEN, "pasadas_csv": F_PAS, "areas": {}}
lineas = []


def evaluar(k, nombre_obj, ids_obj, ctrl_ids, centro_obj, R, cenit_de, sat_de):
    """ids_obj: id del objeto (área o control al azar); ctrl_ids: ids de sus controles (sin el objeto)."""
    # por pasada: valores
    por_pasada = defaultdict(dict)   # (t, plat) -> id -> fila
    noche_de = {}
    for r in filas:
        if r["clave"] != k:
            continue
        por_pasada[(r["t_utc"], r["plat"])][r["id"]] = r
        noche_de[(r["t_utc"], r["plat"])] = r["noche"]
    npx = [num(r["n_pix"]) for (tp, d) in por_pasada.items() for i, r in d.items() if i == ids_obj and num(r["n_pix"])]
    med_npx = float(np.median(npx)) if npx else 0.0
    out = {"radio_km": R, "mediana_n_pix": med_npx, "resuelve": med_npx >= 3}
    if not out["resuelve"]:
        return out
    pas_sat = {tp for tp, d in por_pasada.items() if ids_obj in d and int(float(d[ids_obj]["n_sat"] or 0)) > 0}
    out["pasadas_saturadas_excluidas"] = len(pas_sat)
    centros = {}
    for r in filas:
        if r["clave"] == k and r["tipo"] == "control":
            centros[r["id"]] = (float(r["lat"]), float(r["lon"]))
    orden = sorted((v, i) for i, v in centros.items() if i in ctrl_ids)
    indep_c = no_solapados([v for v, i in orden], R)
    indep = {i for v, i in orden if v in indep_c}
    for med in MEDIDAS:
        o = {}
        # (a) noche a noche
        noche_max = defaultdict(dict)
        noche_sat = defaultdict(dict)   # máximo de la noche en pasadas saturadas del objeto (sólo para dibujar, D38)
        for tp, d in por_pasada.items():
            n = noche_de[tp]
            for i, r in d.items():
                v = num(r.get(med))
                if v is None:
                    continue
                if i == ids_obj and tp in pas_sat:
                    if v > noche_sat[n].get(i, -1e99):
                        noche_sat[n][i] = v
                    continue
                if i != ids_obj and i not in ctrl_ids:
                    continue
                if v > noche_max[n].get(i, -1e99):
                    noche_max[n][i] = v
        ctrl_vals = np.array([v for n, d in noche_max.items() for i, v in d.items() if i != ids_obj])
        if ctrl_vals.size == 0:
            continue
        p95 = float(np.percentile(ctrl_vals, 95))
        noches_obj = {n: d[ids_obj] for n, d in noche_max.items() if ids_obj in d}
        kk = sum(v > p95 for v in noches_obj.values())
        nn = len(noches_obj)
        pa = float(binom.sf(kk - 1, nn, 0.05)) if nn else None
        serie = {}
        for n in sorted(set(noche_max) | set(noche_sat)):
            cv = [v for i, v in noche_max[n].items() if i != ids_obj]
            serie[n] = {"v": noche_max[n].get(ids_obj), "v_saturada": noche_sat[n].get(ids_obj),
                        "ctrl_p05": float(np.percentile(cv, 5)) if cv else None,
                        "ctrl_p95": float(np.percentile(cv, 95)) if cv else None}
        o["serie"] = serie
        o["a"] = {"piso_p95": p95, "noches_sobre": int(kk), "noches": nn, "p": pa, "pasa": bool(pa is not None and pa < ALFA),
                  "esperadas_azar": round(0.05 * nn, 2),
                  "noches_sobre_lista": sorted(n for n, v in noches_obj.items() if v > p95)}
        # (b) apilado en tres cortes
        for corte in ("todas", "cenit<40", "despejadas"):
            vals = defaultdict(list)
            for tp, d in por_pasada.items():
                if tp in pas_sat or ids_obj not in d:
                    continue
                if corte == "cenit<40" and not (cenit_de(tp) is not None and cenit_de(tp) < 40):
                    continue
                if corte == "despejadas" and not despejada_pasada(tp[1], tp[0], noche_de[tp]):
                    continue
                for i, r in d.items():
                    v = num(r.get(med))
                    if v is not None and (i == ids_obj or i in indep):
                        vals[i].append(v)
            if ids_obj not in vals:
                o[corte] = {"n_pasadas": 0}
                continue
            m = float(np.mean(vals[ids_obj]))
            n = len(vals[ids_obj])
            ctl = np.array([np.mean(x) for i, x in vals.items() if i != ids_obj and len(x) >= 0.5 * n])
            N = int(ctl.size)
            p = (1 + int((ctl >= m).sum())) / (N + 1)
            o[corte] = {"n_pasadas": n, "media": m, "N_indep": N, "p": p, "sin_potencia": N < N_MIN,
                        "pasa": bool(N >= N_MIN and p < ALFA),
                        "percentil": float((ctl < m).mean()) if N else None,
                        "z": float((m - ctl.mean()) / ctl.std(ddof=1)) if N >= 3 else None,
                        "ctrl_medias": [float(x) for x in ctl], "ctrl_p95": float(np.percentile(ctl, 95)) if N else None}
        out[med] = o
    # decisión (PREREGISTRO.md)
    a_pasa = any(out.get(med, {}).get("a", {}).get("pasa") for med in MEDIDAS)
    b_res, b_algo, cortes_pasan = False, False, []
    for med in MEDIDAS:
        o = out.get(med, {})
        con_pot = [c for c in ("todas", "cenit<40", "despejadas") if o.get(c, {}).get("N_indep", 0) >= N_MIN]
        pasan = [c for c in con_pot if o[c]["pasa"]]
        cortes_pasan += [f"{med}:{c}" for c in pasan]
        if con_pot and len(pasan) == len(con_pot):
            b_res = True
        if pasan:
            b_algo = True
    out["decision"] = "resultado" if (a_pasa or b_res) else ("pista" if b_algo else "sin señal")
    out["a_pasa"], out["b_cortes_que_pasan"] = a_pasa, cortes_pasan
    return out


ctrl_por_area = {}
for k in areas:
    ids = []
    for r in filas:
        if r["clave"] == k and r["tipo"] == "control" and r["id"] not in ids:
            ids.append(r["id"])
    ctrl_por_area[k] = sorted(ids, key=lambda i: int(i.rsplit("_c", 1)[1]))   # orden de generación del código (j numérico)
cenit_pas = {}
for r in filas:
    if r["tipo"] == "area":
        cenit_pas[(r["clave"], (r["t_utc"], r["plat"]))] = num(r["cenit"])
radios = {r["clave"]: float(r["radio_km"]) for r in filas if r["tipo"] == "area"}
centros_area = {r["clave"]: (float(r["lat"]), float(r["lon"])) for r in filas if r["tipo"] == "area"}

for k in areas:
    o = evaluar(k, k, k, set(ctrl_por_area[k]), centros_area[k], radios[k], lambda tp, k=k: cenit_pas.get((k, tp)),
                None)
    res["areas"][k] = o
# área al azar
ka = AZAR_DE
lista = ctrl_por_area.get(ka, [])
if lista:
    j = int(np.random.default_rng(SEMILLA).integers(len(lista)))
    ida = lista[j]
    c = [r for r in filas if r["id"] == ida][0]
    o = evaluar(ka, "azar", ida, set(lista) - {ida}, (float(c["lat"]), float(c["lon"])), radios[ka],
                lambda tp: cenit_pas.get((ka, tp)), None)
    o.update({"id": ida, "indice": j, "de_n": len(lista), "lat": float(c["lat"]), "lon": float(c["lon"])})
    res["areas"]["azar"] = o

json.dump(res, open(F_OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def f(x, d=3):
    return "s/d" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))


print(f"== {ETQ} | {VOL} | {SEN}")
for k, o in res["areas"].items():
    if not o.get("resuelve"):
        print(f"  {k:9s} no lo resuelve (mediana {o['mediana_n_pix']:.1f} píxeles)")
        continue
    print(f"  {k:9s} DECISIÓN {o['decision'].upper()}  (sat. excluidas {o['pasadas_saturadas_excluidas']})"
          + (f"  [azar: control {o['id']}, índice {o['indice']} de {o['de_n']}]" if k == "azar" else ""))
    for med in MEDIDAS:
        x = o.get(med)
        if not x:
            continue
        a = x["a"]
        s = (f"    {med:11s} (a) {a['noches_sobre']}/{a['noches']} sobre P95 {a['piso_p95']:.3f} (azar {a['esperadas_azar']}),"
             f" p {a['p']:.3g} {'PASA' if a['pasa'] else '-'} |")
        for cte in ("todas", "cenit<40", "despejadas"):
            b = x.get(cte, {})
            if not b.get("n_pasadas"):
                s += f" {cte}: sin pasadas |"
                continue
            s += (f" {cte}: n{b['n_pasadas']} N{b['N_indep']} pct {100 * (b['percentil'] or 0):.1f} p {b['p']:.3f}"
                  f" {'PASA' if b['pasa'] else ('sinpot' if b['sin_potencia'] else '-')} |")
        print(s)
