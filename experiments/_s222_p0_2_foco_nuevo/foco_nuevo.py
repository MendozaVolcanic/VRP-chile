# -*- coding: utf-8 -*-
"""S222, P0 (2) del plan experimental S196 (§2b): aviso de «foco nuevo» por celda de 1 km o por sector.

POR QUÉ: la réplica publica una posición y una potencia por pasada (regla «radiante», D8'; suma de alertados, D32).
Un foco nuevo y débil en otra parte del edificio entra a la suma y desaparece en la posición de la anomalía conocida.
La partición por sectores (config/areas_laboratorio.yaml, experiments/_s194_areas/particion.py) dice DÓNDE cayó cada
alertado; este script mide cuántas veces aparece calor en una celda o un sector que estuvo callado N noches y que
persiste M noches de las K siguientes, y si esos avisos se juntan cerca de episodios con fecha de terreno más que en
tiempo tranquilo. No toca la detección ni nada publicado: lee los records de la vía (data/mirova_equivalent/).

Definiciones (selladas en PREREGISTRO.md de esta carpeta; no cambiar sin enmienda):
  * Noche = fecha UTC menos 12 h (particion.noche_de). Pasada nocturna = particion.es_nocturna. Sólo la vía
    (via_codigo_mirova true), los tres sensores juntos, desde 2025-02-15.
  * Noche observada: al menos una pasada nocturna sin motivo_vacio. Alertados: anomaly_pixels de esas pasadas.
  * Celda: casilla de 1 x 1 km en coordenadas locales desde el cráter (mismo marco que recurrencia.py y m0d). Su
    vecindad es el 3 x 3 de casillas.
    POR QUÉ la vecindad: el centro de un mismo píxel cambia de casilla entre pasadas (geolocalización y paso de 375 m a
    1 km); sin ella, el 10 a 47 % de las casillas «nuevas» de m0d estaban pegadas a una ya alertada (salida_m0d).
  * Sector: el área de particion.Areas.asignar (cráter, cada campo geotermal por separado, agua, vegetación, flanco,
    resto). Su vecindad es él mismo.
  * Inicio en la noche d de la unidad u: u alerta en d; ningún alertado en la vecindad de u en las N noches previas
    [d-N, d-1]; al menos N/2 de esas noches observadas; y la vecindad de u alerta en al menos M noches distintas de
    [d, d+K-1] (d cuenta). K = 7.
  * Aviso (celda): las celdas con inicio en la misma noche d, unidas por vecindad 8-conexa, son UN aviso.
    Aviso (sector): cada sector con inicio es un aviso.
  * Noche evaluable: d desde la primera noche + N y hasta la última noche - (K - 1), con la base observada >= N/2.

Uso (desde la raíz del repo):
    python experiments/_s222_p0_2_foco_nuevo/foco_nuevo.py [--raiz RUTA] [--tmp DIR]
Salidas: salida_foco_nuevo.txt y resultado.json en esta carpeta; avisos de todas las combinaciones en --tmp
(avisos_todos.csv.gz, por defecto D:/vrp-trabajo/temporales/s222_p0_2).
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import gzip
import json
import math
import sys
from pathlib import Path

import yaml

AQUI = Path(__file__).resolve().parent
RAIZ_DEF = AQUI.parents[1]
sys.path.insert(0, str(RAIZ_DEF / "experiments" / "_s194_areas"))
import particion as P  # noqa: E402  (Areas, es_nocturna, noche_de, familia_de, FAMILIAS)

DESDE = "2025-02-15"
K = 7
NS = (30, 60, 90)
MS = (1, 2, 3)
REF = ("celda", 30, 1)                 # referencia de la reducción (C2): la cuenta de m0d sin persistencia
C1_MEDIA, C1_MAX = 1.0, 3.0            # avisos por volcán y mes
C2_FACTOR = 10.0                       # la tasa media tiene que bajar al menos 10 veces contra REF
VENTANA = (-30, 60)                    # noches desde T0, ambos bordes incluidos (91 noches)
FRAC_EVAL = 0.5                        # fracción mínima de noches evaluables en una ventana
P_CREIBLE = 0.10
DIAS_MES = 30.4375

# Episodios con fecha de terreno (T0), los mismos del estudio de anticipación (experiments/_s221_anticipacion/
# PREREGISTRO.md §7, fuentes en fuentes_episodios/EPISODIOS_FUENTES.md). E = episodio, C = control sin superficie.
EPISODIOS = [
    ("E1", "NevadosDeChillan", "2026-06-15", "explosiones de ceniza, sube a Amarilla"),
    ("E2", "NevadosDeChillan", "2026-09-25", "incandescencia recurrente, inicio de la fase efusiva"),
    ("E3", "Villarrica", "2026-06-03", "incandescencia aislada en cámaras"),
    ("E4", "Villarrica", "2026-08-16", "incandescencia intermitente, lleva a Amarilla"),
    ("E5", "Lascar", "2026-02-09", "columna de más de 1000 m en cámara"),
    ("C1", "Tupungatito", "2026-02-01", "enjambre VT sin cambios en superficie (control)"),
    ("C2", "PuyehueCordonCaulle", "2026-01-07", "enjambre VT, sólo sísmico (control)"),
]
TRANQUILOS = ("Copahue", "Llaima", "Chaiten")   # sin episodio con fecha independiente en la ventana (informativo)


def fecha(s: str) -> dt.date:
    return dt.date.fromisoformat(s[:10])


# ---------------------------------------------------------------------------------------------------------------------
# Lectura: por noche, si fue observada y qué celdas y sectores alertaron
# ---------------------------------------------------------------------------------------------------------------------
def cargar(volcan: str, raiz: Path, conf: dict, vy: dict):
    """Devuelve (obs, celdas, sectores, brillo) por noche (date).

    obs: set de noches observadas. celdas/sectores: dict noche -> set de unidades. brillo: dict (noche, celda) ->
    (bt_k máx, sector de ese píxel), para rotular cada aviso con el sector de su alertado más caliente."""
    areas = P.Areas(volcan, raiz, conf, vy[volcan])
    d = json.loads((raiz / "data" / "mirova_equivalent" / f"{volcan}.json").read_text(encoding="utf-8"))
    obs = set()
    celdas = collections.defaultdict(set)
    sectores = collections.defaultdict(set)
    brillo = {}
    for r in d["records"]:
        if r.get("via_codigo_mirova") is not True or r.get("datetime_utc", "") < DESDE:
            continue
        if not P.es_nocturna(r):
            continue
        if (r.get("diag_codigo_mirova") or {}).get("motivo_vacio"):
            continue
        n = fecha(P.noche_de(r["datetime_utc"]))
        obs.add(n)
        medio = P.FAMILIAS[P.familia_de(r["sensor"])]["paso_m"] / 2000.0
        for q in r.get("anomaly_pixels") or []:
            if q.get("lat") is None:
                continue
            area, _borde, campo = areas.asignar(q["lat"], q["lon"], q["dist_km"], medio)
            sec = f"geotermia:{campo}" if area == "geotermia" else area
            x, y = areas.a_km(q["lat"], q["lon"])
            c = (math.floor(x), math.floor(y))
            celdas[n].add(c)
            sectores[n].add(sec)
            b = brillo.get((n, c))
            if b is None or q["bt_k"] > b[0]:
                brillo[(n, c)] = (q["bt_k"], sec, q["dist_km"])
    return obs, celdas, sectores, brillo


# ---------------------------------------------------------------------------------------------------------------------
# Núcleo: inicios y avisos (funciones puras, las prueba test_foco_nuevo.py)
# ---------------------------------------------------------------------------------------------------------------------
def vecinos_celda(c):
    return [(c[0] + a, c[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]


def vecinos_sector(s):
    return [s]


def inicios(obs: set, alertas: dict, N: int, M: int, vecinos, primera: dt.date, ultima: dt.date, k: int = K):
    """Inicios (d, u, noche_de_disparo) y set de noches evaluables.

    POR QUÉ exigir N/2 noches observadas en la base: una racha nublada de N noches no es «sin historia», es «sin
    mirar»; sin esa exigencia, cada invierno nublado fabricaría zonas nuevas al despejar."""
    un = dt.timedelta(days=1)
    evaluables = set()
    out = []
    d = primera + dt.timedelta(days=N)
    fin = ultima - dt.timedelta(days=k - 1)
    while d <= fin:
        base = [d - dt.timedelta(days=i) for i in range(1, N + 1)]
        if sum(1 for b in base if b in obs) * 2 >= N:
            evaluables.add(d)
            hoy = alertas.get(d)
            if hoy:
                prev = set()
                for b in base:
                    prev |= alertas.get(b, set())
                for u in hoy:
                    vec = vecinos(u)
                    if any(v in prev for v in vec):
                        continue
                    noches_con = [d + i * un for i in range(k)
                                  if any(v in alertas.get(d + i * un, ()) for v in vec)]
                    if len(noches_con) >= M:
                        out.append((d, u, noches_con[M - 1]))
        d += un
    return out, evaluables


def agrupar_celdas(ini):
    """Celdas con inicio la misma noche, unidas por vecindad 8-conexa: un aviso por grupo.

    POR QUÉ: un foco de 1 km visto por el VIIRS 375 cae en 1 a 4 casillas a la vez; contarlas por separado inflaría la
    tasa de un solo evento."""
    por_noche = collections.defaultdict(dict)
    for d, c, disp in ini:
        por_noche[d][c] = disp
    avisos = []
    for d in sorted(por_noche):
        resto = dict(por_noche[d])
        while resto:
            semilla = next(iter(resto))
            grupo, pila = [], [semilla]
            while pila:
                c = pila.pop()
                if c not in resto:
                    continue
                grupo.append((c, resto.pop(c)))
                pila.extend(v for v in vecinos_celda(c) if v in resto)
            avisos.append({"noche": d, "celdas": sorted(g[0] for g in grupo), "disparo": min(g[1] for g in grupo)})
    return avisos


def avisos_sector(ini):
    return [{"noche": d, "sector": u, "disparo": disp} for d, u, disp in sorted(ini)]


def ventana_de(t0: dt.date):
    return t0 + dt.timedelta(days=VENTANA[0]), t0 + dt.timedelta(days=VENTANA[1])


def contar_en(noches_aviso, a, b):
    return sum(1 for n in noches_aviso if a <= n <= b)


def placebo(noches_aviso, evaluables, excluir, largo, obs_count):
    """p de una ventana: fracción de ventanas del mismo largo, del mismo volcán, que no se solapan con ninguna ventana
    de episodio (excluir) y tienen >= FRAC_EVAL noches evaluables, con tantos avisos o más que la observada.

    POR QUÉ un sorteo de ventanas y no una tasa: un volcán con calor crónico da avisos a ritmo propio; la pregunta es si
    alrededor del episodio hay más que en cualquier otro tramo de 91 noches del mismo volcán (A98, lección S131)."""
    if not evaluables:
        return None, 0
    ini, fin = min(evaluables), max(evaluables)
    un = dt.timedelta(days=1)
    s = ini
    total = mayores = 0
    while s + (largo - 1) * un <= fin:
        e = s + (largo - 1) * un
        if not any(not (e < a or s > b) for a, b in excluir):
            nev = sum(1 for i in range(largo) if s + i * un in evaluables)
            if nev >= FRAC_EVAL * largo:
                total += 1
                if contar_en(noches_aviso, s, e) >= obs_count:
                    mayores += 1
        s += un
    return (mayores / total if total else None), total


# ---------------------------------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raiz", default=str(RAIZ_DEF))
    ap.add_argument("--tmp", default="D:/vrp-trabajo/temporales/s222_p0_2")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    raiz = Path(args.raiz)
    tmp = Path(args.tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    conf = yaml.safe_load((raiz / "config" / "areas_laboratorio.yaml").read_text(encoding="utf-8"))
    vy = {v["name"]: v for v in yaml.safe_load((raiz / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
    volcanes = list(conf["volcanes"])

    datos = {}
    for v in volcanes:
        obs, cel, sec, br = cargar(v, raiz, conf, vy)
        datos[v] = {"obs": obs, "celda": cel, "sector": sec, "brillo": br,
                    "primera": min(obs), "ultima": max(obs)}

    lineas = []
    out = lambda s="": lineas.append(s)  # noqa: E731
    out("S222, P0 (2): aviso de foco nuevo. Datos: data/mirova_equivalent/ del árbol en --raiz; la vía, de noche, "
        "los tres sensores, desde %s; K = %d." % (DESDE, K))
    for v in volcanes:
        D = datos[v]
        out("  %-20s noches observadas %4d, de %s a %s" % (v, len(D["obs"]), D["primera"], D["ultima"]))

    res = {"K": K, "desde": DESDE, "combos": {}}
    f_av = gzip.open(tmp / "avisos_todos.csv.gz", "wt", encoding="utf-8", newline="")
    w = csv.writer(f_av)
    w.writerow(["unidad", "N", "M", "volcan", "noche", "disparo", "sector", "dist_km", "bt_k", "n_celdas", "celdas"])

    for unidad in ("celda", "sector"):
        for N in NS:
            for M in MS:
                clave = f"{unidad}_N{N}_M{M}"
                por_v = {}
                for v in volcanes:
                    D = datos[v]
                    vec = vecinos_celda if unidad == "celda" else vecinos_sector
                    ini, ev = inicios(D["obs"], D[unidad], N, M, vec, D["primera"], D["ultima"])
                    avs = agrupar_celdas(ini) if unidad == "celda" else avisos_sector(ini)
                    for a in avs:
                        if unidad == "celda":
                            bs = [D["brillo"][(a["noche"], c)] for c in a["celdas"] if (a["noche"], c) in D["brillo"]]
                            b = max(bs) if bs else (None, None, None)
                            a["sector"], a["dist_km"], a["bt_k"] = b[1], b[2], b[0]
                        else:
                            a["dist_km"] = a["bt_k"] = None
                        w.writerow([unidad, N, M, v, a["noche"], a["disparo"], a["sector"], a["dist_km"], a["bt_k"],
                                    len(a.get("celdas", [])), ";".join("%d,%d" % c for c in a.get("celdas", []))])
                    meses = len(ev) / DIAS_MES
                    por_mes = collections.Counter(a["noche"].strftime("%Y-%m") for a in avs)
                    por_v[v] = {"avisos": len(avs), "noches_evaluables": len(ev),
                                "tasa_mes": (len(avs) / meses) if meses else None,
                                "max_en_un_mes": max(por_mes.values()) if por_mes else 0,
                                "por_sector": dict(collections.Counter(a["sector"] for a in avs)),
                                "_noches": [a["noche"] for a in avs], "_ev": ev, "_avs": avs}
                tasas = [p["tasa_mes"] for p in por_v.values() if p["tasa_mes"] is not None]
                res["combos"][clave] = {"unidad": unidad, "N": N, "M": M, "por_volcan": por_v,
                                        "tasa_media": sum(tasas) / len(tasas), "tasa_max": max(tasas)}
    f_av.close()

    ref = res["combos"]["%s_N%d_M%d" % REF]["tasa_media"]
    for clave, c in res["combos"].items():
        c["C1"] = c["tasa_media"] <= C1_MEDIA and c["tasa_max"] <= C1_MAX
        c["C2"] = c["tasa_media"] * C2_FACTOR <= ref
        # Episodios
        eps = {}
        for eid, v, t0s, _txt in EPISODIOS:
            pv = c["por_volcan"][v]
            a, b = ventana_de(fecha(t0s))
            largo = (b - a).days + 1
            nev = sum(1 for i in range(largo) if a + dt.timedelta(days=i) in pv["_ev"])
            if nev < FRAC_EVAL * largo:
                eps[eid] = {"estado": "NO_EVALUABLE", "noches_evaluables": nev}
                continue
            k = contar_en(pv["_noches"], a, b)
            excl = [ventana_de(fecha(t)) for _e, vv, t, _x in EPISODIOS if vv == v]
            p, nplac = placebo(pv["_noches"], pv["_ev"], excl, largo, k)
            if k == 0:
                est = "SIN_AVISO"
            elif p is None:
                est = "SIN_PLACEBO"
            else:
                est = "CREIBLE" if p < P_CREIBLE else "AZAR"
            dentro = [x for x in pv["_avs"] if a <= x["noche"] <= b]
            eps[eid] = {"estado": est, "avisos": k, "p": p, "ventanas_placebo": nplac, "noches_evaluables": nev,
                        "detalle": [{"noche": str(x["noche"]), "disparo": str(x["disparo"]), "sector": x["sector"],
                                     "dist_km": x.get("dist_km")} for x in dentro]}
        c["episodios"] = eps
        ev_e = [e for e in eps if e.startswith("E") and eps[e]["estado"] != "NO_EVALUABLE"]
        hits = [e for e in ev_e if eps[e]["estado"] in ("CREIBLE", "AZAR", "SIN_PLACEBO")]
        cre = [e for e in ev_e if eps[e]["estado"] == "CREIBLE"]
        c["C3"] = len(hits) >= 2 and 2 * len(hits) >= len(ev_e)
        c["C4"] = len(cre) >= 2
        c["evaluables"], c["con_aviso"], c["creibles"] = ev_e, hits, cre
        if not (c["C1"] and c["C2"]):
            c["veredicto"] = "NO_REVISABLE"
        elif c["C3"] and c["C4"]:
            c["veredicto"] = "UTIL_AVISO"
        else:
            c["veredicto"] = "INVENTARIO"

    # Recomendación (regla sellada): mejor veredicto; luego más episodios CREIBLE; luego M menor; luego N menor;
    # luego celda antes que sector.
    rango = {"UTIL_AVISO": 0, "INVENTARIO": 1, "NO_REVISABLE": 2}
    orden = sorted(res["combos"].items(), key=lambda kv: (rango[kv[1]["veredicto"]], -len(kv[1]["creibles"]),
                                                          kv[1]["M"], kv[1]["N"], kv[1]["unidad"] != "celda"))
    rec_clave, rec = orden[0]
    res["recomendada"] = rec_clave
    res["referencia"] = {"clave": "%s_N%d_M%d" % REF, "tasa_media": ref}

    # ----- Informe de texto -----
    out()
    out("Referencia de la reducción (C2): %s_N%d_M%d, tasa media %.2f avisos por volcán y mes." % (*REF, ref))
    out("Criterios: C1 tasa media <= %.1f y máxima <= %.1f por volcán y mes; C2 tasa media <= referencia / %.0f; "
        "C3 aviso en >= 2 episodios evaluables y en al menos la mitad; C4 >= 2 episodios CREIBLE (p < %.2f)."
        % (C1_MEDIA, C1_MAX, C2_FACTOR, P_CREIBLE))
    out()
    out("%-18s %7s %7s  %-3s %-3s %-3s %-3s  %-12s  %s" % ("combinación", "media", "máx", "C1", "C2", "C3", "C4",
                                                          "veredicto", "episodios (estado, avisos, p)"))
    for clave, c in res["combos"].items():
        ep = " ".join("%s:%s%s" % (e, {"CREIBLE": "CRE", "AZAR": "AZA", "SIN_AVISO": "---", "NO_EVALUABLE": "n/e",
                                      "SIN_PLACEBO": "s/p"}[x["estado"]],
                                  ("(%d,%.2f)" % (x["avisos"], x["p"])) if x.get("p") is not None and x.get("avisos")
                                  else "")
                      for e, x in c["episodios"].items())
        sn = lambda b: "sí" if b else "no"  # noqa: E731
        out("%-18s %7.2f %7.2f  %-3s %-3s %-3s %-3s  %-12s  %s" % (clave, c["tasa_media"], c["tasa_max"], sn(c["C1"]),
                                                                 sn(c["C2"]), sn(c["C3"]), sn(c["C4"]),
                                                                 c["veredicto"], ep))
    out()
    out("Recomendada por la regla sellada: %s (%s)." % (rec_clave, rec["veredicto"]))
    for clave in [rec_clave, "celda_N30_M1"]:
        c = res["combos"][clave]
        out()
        out("Por volcán, %s: avisos, noches evaluables, tasa por mes, máximo en un mes, sectores" % clave)
        for v in volcanes:
            p = c["por_volcan"][v]
            out("  %-20s %5d %5d %6.2f %4d  %s" % (v, p["avisos"], p["noches_evaluables"], p["tasa_mes"] or 0,
                                                  p["max_en_un_mes"], dict(sorted(p["por_sector"].items()))))
        for e, x in c["episodios"].items():
            if x.get("detalle"):
                out("  %s: %s" % (e, "; ".join("%s %s %s" % (d["noche"], d["sector"],
                                                              "" if d["dist_km"] is None else "%.1f km" % d["dist_km"])
                                                for d in x["detalle"])))
    (AQUI / "salida_foco_nuevo.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n".join(lineas))

    # ----- JSON (sin los campos internos) -----
    for c in res["combos"].values():
        for p in c["por_volcan"].values():
            for kk in ("_noches", "_ev", "_avs"):
                p.pop(kk, None)
    res["avisos_recomendada"] = [
        {"volcan": r[3], "noche": r[4], "disparo": r[5], "sector": r[6], "dist_km": r[7], "bt_k": r[8]}
        for r in _leer_avisos(tmp, rec["unidad"], rec["N"], rec["M"])
    ] if rec["veredicto"] != "NO_REVISABLE" else []
    (AQUI / "resultado.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str) + "\n",
                                         encoding="utf-8")


def _leer_avisos(tmp, unidad, N, M):
    with gzip.open(tmp / "avisos_todos.csv.gz", "rt", encoding="utf-8") as f:
        r = csv.reader(f)
        next(r)
        return [x for x in r if x[0] == unidad and int(x[1]) == N and int(x[2]) == M]


if __name__ == "__main__":
    main()
