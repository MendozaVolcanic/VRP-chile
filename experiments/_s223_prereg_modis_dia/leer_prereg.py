#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lectura sellada del preregistro S223: MODIS de día, VRP Chile contra MIROVA (latencia hasta el tablero).

POR QUÉ. La cifra de la última semana de S222 (2,14 h contra 2,02) salió de un corte elegido después de mirar. Este
script fija ANTES de ver los datos nuevos cómo se lee la salida de latencia.py, para que la lectura no tenga grados de
libertad: misma métrica, mismo umbral, mismo remuestreo con semilla fija, misma regla de veredicto, mismo texto final.

Entradas: la carpeta --out de latencia.py (pasadas.csv, resumen.json, registro_vrp_consolidado.csv, pages_runs.json,
pages_conteo.json de bajar_pages_por_dia.py) y el worktree --repo donde corrió (coordenadas y elevación solar, las
mismas funciones que usa latencia.py). Salida: veredicto.json en --out y el mismo contenido por pantalla.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

UMBRAL_H = 0.25          # 15 min: PREREGISTRO.md, «Umbral de empate»
MIN_PAREADAS = 40
MIN_DIAS = 8
SEMILLA = 20261213
B = 10000
BLOQUE_DIAS = 3          # remuestreo circular por bloques de 3 días seguidos: PREREGISTRO.md, «Intervalo»
TOL = timedelta(minutes=3)
# Copiado tal cual de experiments/_s196_latencia/latencia.py (blob 4a6de528):
NOMBRE_MIROVA = {"Puyehue-Cordon Caulle": "PuyehueCordonCaulle", "Nevados de Chillan": "NevadosDeChillan",
                 "Planchon-Peteroa": "PlanchonPeteroa", "Planchon Peteroa": "PlanchonPeteroa"}


def _utc(s, fmt):
    return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)


def ic90_bloques(por_dia):
    """IC 90 % de la mediana por remuestreo circular de bloques de BLOQUE_DIAS días seguidos (en el orden de los días
    con dato). Por qué bloques: un cambio de régimen (un arreglo del cron, Aqua que deriva) hace que días vecinos se
    parezcan; remuestrear días sueltos los trataría como independientes y daría un intervalo demasiado angosto."""
    dias = sorted(por_dia)
    n = len(dias)
    rng = random.Random(SEMILLA)
    meds = []
    for _ in range(B):
        xs, tomados = [], 0
        while tomados < n:
            i0 = rng.randrange(n)
            for k in range(BLOQUE_DIAS):
                if tomados == n:
                    break
                xs.extend(por_dia[dias[(i0 + k) % n]])
                tomados += 1
        meds.append(statistics.median(xs))
    meds.sort()
    return meds[int(0.05 * B) - 1], meds[int(0.95 * B) - 1]


def regla(lo, hi):
    if hi < -UMBRAL_H:
        return "ADELANTE"
    if lo > UMBRAL_H:
        return "ATRAS"
    if lo >= -UMBRAL_H and hi <= UMBRAL_H:
        return "EMPATE"
    return "INDETERMINADO"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--desde", required=True)
    ap.add_argument("--hasta", required=True)
    ap.add_argument("--sin-control-pages", action="store_true", help="sólo para corridas en seco con --bajar-pages")
    a = ap.parse_args(argv)
    out, repo = Path(a.out), Path(a.repo)
    for p in (repo, repo / "scripts"):
        sys.path.insert(0, str(p))
    from pipeline.store import _solar_elevation  # noqa: E402
    from banco_paridad import VOLS  # noqa: E402
    from auto_audit_weekly import _coords_por_volcan  # noqa: E402
    coords = _coords_por_volcan()
    desde = _utc(a.desde, "%Y-%m-%d")
    hasta_excl = _utc(a.hasta, "%Y-%m-%d") + timedelta(days=1)

    filas = list(csv.DictReader(open(out / "pasadas.csv", encoding="utf-8")))
    resumen = json.loads((out / "resumen.json").read_text(encoding="utf-8"))
    dia = [f for f in filas if f["b"] == "MODIS" and f["franja"] == "dia"]
    par = [f for f in dia if f["h_mirova"] not in ("", None) and f["h_tablero"] not in ("", None)]
    por_dia = defaultdict(list)
    for f in par:
        por_dia[f["acq"][:10]].append(float(f["h_tablero"]) - float(f["h_mirova"]))
    difs = [x for v in por_dia.values() for x in v]
    n_par, n_dias = len(difs), len(por_dia)
    d_res = resumen["grupos"].get("MODIS|dia", {}).get("diferencia_tablero_menos_mirova", {"n": 0})

    # Cobertura y peor caso: pasadas MODIS diurnas de MIROVA (11 Tier A, ventana, sin duplicados por volcán y minuto)
    # sin pasada PAREADA nuestra a 3 min o menos. Son pasadas que no publicamos, que entraron por relleno a más de 48 h
    # o que no llegaron al tablero: en el peor caso cuentan como atraso infinito.
    nuestras = defaultdict(list)
    for f in par:
        nuestras[f["vol"]].append(_utc(f["acq"], "%Y-%m-%d %H:%M"))
    vistas, faltan_por_dia = set(), defaultdict(int)
    cubiertas = 0
    with open(out / "registro_vrp_consolidado.csv", encoding="utf-8", errors="replace") as fh:
        for r in csv.DictReader(fh):
            vol = NOMBRE_MIROVA.get(r.get("Volcan"), r.get("Volcan"))
            if vol not in VOLS or r.get("Sensor") != "MODIS":
                continue
            try:
                acq = _utc(r["Fecha_Satelite_UTC"][:19], "%Y-%m-%d %H:%M:%S")
            except (KeyError, ValueError):
                continue
            if not (desde <= acq < hasta_excl):
                continue
            lat, lon = coords[vol]
            if _solar_elevation(lat, lon, acq) <= 0:
                continue
            clave = (vol, acq.strftime("%Y-%m-%d %H:%M"))
            if clave in vistas:
                continue
            vistas.add(clave)
            if any(abs(t - acq) <= TOL for t in nuestras[vol]):
                cubiertas += 1
            else:
                faltan_por_dia[acq.strftime("%Y-%m-%d")] += 1
    n_mirova = len(vistas)
    peor = defaultdict(list, {k: list(v) for k, v in por_dia.items()})
    for k, m in faltan_por_dia.items():
        peor[k].extend([math.inf] * m)

    v = {"ventana": [a.desde, a.hasta], "n_pareadas": n_par, "n_dias_con_pareadas": n_dias,
         "n_pasadas_modis_dia": len(dia),
         "por_satelite": {s: sum(f["sensor"] == s for f in dia) for s in sorted({f["sensor"] for f in dia})},
         "mediana_h": round(statistics.median(difs), 2) if difs else None,
         "resumen_json_diferencia": d_res,
         "mirova_pasadas_modis_dia": n_mirova, "pareadas_por_vrp": cubiertas,
         "sin_pareo_vrp": sum(faltan_por_dia.values()),
         "cobertura": round(cubiertas / n_mirova, 3) if n_mirova else None,
         "umbral_h": UMBRAL_H, "semilla": SEMILLA, "B": B, "bloque_dias": BLOQUE_DIAS}
    if difs:
        v["consistente_con_resumen"] = (d_res.get("n") == n_par and d_res.get("mediana_h") == v["mediana_h"])
        v["p90_h"] = d_res.get("p90_h")
        v["fraccion_mas_de_1h_atras"] = round(sum(x > 1.0 for x in difs) / n_par, 3)
        v["fraccion_mirova_mas_de_4h"] = round(sum(float(f["h_mirova"]) > 4.0 for f in par) / n_par, 3)
        v["mediana_por_dia"] = {k: round(statistics.median(x), 2) for k, x in sorted(por_dia.items())}

    # Control de la bajada de Pages (tope de 1000 de la API): pages_conteo.json debe existir y cuadrar.
    if a.sin_control_pages:
        v["control_pages"] = "OMITIDO (corrida en seco con --bajar-pages)"
        pages_ok = True
    else:
        pc = json.loads((out / "pages_conteo.json").read_text(encoding="utf-8"))
        runs = json.loads((out / "pages_runs.json").read_text(encoding="utf-8"))
        pages_ok = pc["total"] == len(runs) == sum(pc["por_dia"].values())
        v["control_pages"] = "OK" if pages_ok else "FALLA"

    if not pages_ok or (difs and not v["consistente_con_resumen"]):
        v["veredicto"] = "SIN_LECTURA_INCONSISTENTE"
    elif n_par < MIN_PAREADAS or n_dias < MIN_DIAS:
        v["veredicto"] = "SIN_LECTURA"
    else:
        lo, hi = ic90_bloques(por_dia)
        plo, phi = ic90_bloques(peor)
        v["ic90_h"] = [round(lo, 2), round(hi, 2)]
        v["mediana_peor_caso_h"] = round(statistics.median([x for y in peor.values() for x in y]), 2)
        v["ic90_peor_caso_h"] = [round(plo, 2), round(phi, 2) if math.isfinite(phi) else "inf"]
        v["veredicto_pareadas"] = regla(lo, hi)
        v["veredicto_peor_caso"] = regla(plo, phi)
        v["veredicto"] = v["veredicto_pareadas"] if v["veredicto_pareadas"] == v["veredicto_peor_caso"] else "INDETERMINADO"
    v["a_la_par"] = {"ADELANTE": "SI", "EMPATE": "SI", "ATRAS": "NO", "INDETERMINADO": "NO_SE_SABE",
                     "SIN_LECTURA": "SIN_LECTURA", "SIN_LECTURA_INCONSISTENTE": "SIN_LECTURA"}[v["veredicto"]]
    v["frase"] = (f"MODIS de día, {a.desde} a {a.hasta} UTC: {v['veredicto']} (a la par: {v['a_la_par']}); "
                  f"VRP menos MIROVA mediana {v['mediana_h']} h, IC 90 % {v.get('ic90_h')}, p90 {v.get('p90_h')} h, "
                  f"{n_par} pasadas pareadas en {n_dias} días; peor caso {v.get('veredicto_peor_caso')} "
                  f"con {v['sin_pareo_vrp']} pasadas de MIROVA sin pareo nuestro (cobertura {v['cobertura']}).")
    v["sha256_pasadas_csv"] = hashlib.sha256((out / "pasadas.csv").read_bytes()).hexdigest()
    (out / "veredicto.json").write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(v, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
