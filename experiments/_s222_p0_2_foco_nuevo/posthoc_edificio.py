# -*- coding: utf-8 -*-
"""S222, análisis POSTERIOR (no preregistrado) del aviso de foco nuevo: se escribió después de ver
salida_foco_nuevo.txt y no cambia el veredicto sellado. Lo que muestra se lee como descripción.

POR QUÉ: en la corrida sellada la mayoría de los avisos caen en «resto», a 15 a 35 km del cráter, fuera de cualquier
edificio volcánico, y varios se repiten en la misma casilla cada pocos meses (fuentes intermitentes que vuelven tras N
noches). Dos preguntas:
  1. Si el aviso se limita al edificio (celda: alertado más caliente a <= radio_flanco_km del cráter, 10 km provisional
     en los 11; sector: cráter, flanco y campos geotermales), ¿cuál es la tasa y qué pasa con los episodios?
  2. De cada aviso, ¿su vecindad 3 x 3 ya había alertado alguna vez antes de la base de N noches (zona que VUELVE), o
     nunca desde 2025-02-15 (zona NUNCA VISTA)?

Uso: python experiments/_s222_p0_2_foco_nuevo/posthoc_edificio.py   (escribe salida_posthoc_edificio.txt)
"""
import collections
import datetime as dt
import sys
from pathlib import Path

import yaml

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import foco_nuevo as F  # noqa: E402

EDIFICIO_SECTORES = ("crater", "flanco")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    raiz = F.RAIZ_DEF
    conf = yaml.safe_load((raiz / "config" / "areas_laboratorio.yaml").read_text(encoding="utf-8"))
    vy = {v["name"]: v for v in yaml.safe_load((raiz / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
    volcanes = list(conf["volcanes"])
    datos = {}
    for v in volcanes:
        obs, cel, sec, br = F.cargar(v, raiz, conf, vy)
        flanco = float(conf["volcanes"][v].get("radio_flanco_km", conf["radio_flanco_km_defecto"]))
        datos[v] = {"obs": obs, "celda": cel, "sector": sec, "brillo": br, "primera": min(obs), "ultima": max(obs),
                    "flanco": flanco}

    L = []
    out = L.append
    out("S222, análisis POSTERIOR (no preregistrado): avisos limitados al edificio y zonas que vuelven.")
    out("Edificio: celda con su alertado más caliente a <= radio_flanco_km (10 km en los 11, provisional); sector "
        "cráter, flanco o geotermia.")
    out("")
    out("%-18s %6s %6s %7s %7s  %8s %8s  %s" % ("combinación", "todos", "edif.", "media", "máx", "vuelven", "nunca",
                                                 "episodios en el edificio (avisos, p)"))
    detalle = {}
    for unidad in ("celda", "sector"):
        for N in F.NS:
            for M in F.MS:
                clave = f"{unidad}_N{N}_M{M}"
                tot = ed = vuelven = nunca = 0
                tasas = []
                por_v = {}
                for v in volcanes:
                    D = datos[v]
                    vec = F.vecinos_celda if unidad == "celda" else F.vecinos_sector
                    ini, ev = F.inicios(D["obs"], D[unidad], N, M, vec, D["primera"], D["ultima"])
                    avs = F.agrupar_celdas(ini) if unidad == "celda" else F.avisos_sector(ini)
                    tot += len(avs)
                    keep = []
                    for a in avs:
                        if unidad == "celda":
                            bs = [D["brillo"][(a["noche"], c)] for c in a["celdas"] if (a["noche"], c) in D["brillo"]]
                            b = max(bs)
                            a["sector"], a["dist_km"] = b[1], b[2]
                            dentro = b[2] <= D["flanco"]
                            unidades = a["celdas"]
                        else:
                            dentro = a["sector"] in EDIFICIO_SECTORES or a["sector"].startswith("geotermia:")
                            a["dist_km"] = None
                            unidades = [a["sector"]]
                        if not dentro:
                            continue
                        # ¿su vecindad alertó alguna vez antes de la base [d - N, d - 1]?
                        corte = a["noche"] - dt.timedelta(days=N)
                        antes = False
                        for n, us in D[unidad].items():
                            if n < corte and any(w in us for u in unidades for w in vec(u)):
                                antes = True
                                break
                        a["vuelve"] = antes
                        vuelven += antes
                        nunca += (not antes)
                        keep.append(a)
                    ed += len(keep)
                    meses = len(ev) / F.DIAS_MES
                    tasas.append(len(keep) / meses)
                    por_v[v] = {"avs": keep, "ev": ev}
                eps = []
                for eid, v, t0s, _x in F.EPISODIOS:
                    a, b = F.ventana_de(F.fecha(t0s))
                    noches = [x["noche"] for x in por_v[v]["avs"]]
                    k = F.contar_en(noches, a, b)
                    excl = [F.ventana_de(F.fecha(t)) for _e, vv, t, _y in F.EPISODIOS if vv == v]
                    p, _n = F.placebo(noches, por_v[v]["ev"], excl, (b - a).days + 1, k) if k else (None, 0)
                    eps.append("%s:%d%s" % (eid, k, ("/%.2f" % p) if p is not None else ""))
                out("%-18s %6d %6d %7.2f %7.2f  %8d %8d  %s" % (clave, tot, ed, sum(tasas) / len(tasas), max(tasas),
                                                               vuelven, nunca, " ".join(eps)))
                detalle[clave] = por_v
    for clave in ("celda_N30_M2", "celda_N60_M2", "celda_N90_M2", "sector_N30_M2"):
        out("")
        out("Avisos en el edificio, %s (volcán, noche del primer calor, noche de disparo, sector, distancia, "
            "vuelve o nunca vista):" % clave)
        for v in volcanes:
            for a in detalle[clave][v]["avs"]:
                out("  %-20s %s %s %-28s %6s  %s" % (v, a["noche"], a["disparo"], a["sector"],
                                                     "" if a["dist_km"] is None else "%.2f" % a["dist_km"],
                                                     "vuelve" if a["vuelve"] else "NUNCA VISTA"))
    (AQUI / "salida_posthoc_edificio.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
