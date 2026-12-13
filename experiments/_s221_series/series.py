# -*- coding: utf-8 -*-
"""S221, laboratorio: historia nocturna de cada sector de cada volcán (cráter, geotermia, agua, vegetación, flanco,
resto), desde que hay historia de producción (2025-02-15), para una lámina sobre el perfil experimental.

POR QUÉ: cada pasada se publica como un punto con una VRP total (D32). Repartida por sector
(experiments/_s194_areas/particion.py, config/areas_laboratorio.yaml) dice si el calor de una noche vino del cráter,
de un campo geotermal conocido o de un bosque (probable incendio). El VRP publicado no cambia: aquí sólo se reparte.

Qué dibuja, por volcán:
  * Una franja con el estado de cada noche (noche local = UTC menos 12 h, como particion.noche_de):
      con calor (algún alertado en alguna pasada nocturna de la vía);
      sin calor, cielo despejado o parcial;
      sin calor, probablemente nublada: TODAS sus pasadas con nubosidad total de ERA5 >= NUBE_PCT en el cráter;
      sin calor, sin dato de nubosidad: alguna pasada sin hora de ERA5 (llega con unos 5 días de atraso) y ninguna
        pasada con nubosidad conocida bajo NUBE_PCT;
      sin dato: sin pasada nocturna o sólo escenas inválidas (motivo_vacio).
    POR QUÉ ERA5: las pasadas vacías no guardan temperatura de fondo ni otra señal de nube (MIROVA no usa máscara de
    nubes). ERA5 (Hersbach et al. 2020, vía Open-Meteo, CC BY 4.0) es un reanálisis a 0,25°: no ve la nube sobre el
    píxel, sólo el cielo de la región. Medido en los 11 (experiments/_s221_series/prueba_nube_salida.txt), fracción de
    pasadas VIIRS 375 con calor bajo 0 a 20 % de nubosidad contra 80 a 100 %: Cordón Caulle 72 contra 24 %,
    Tupungatito 60 contra 24, Lastarria 57 contra 28, Láscar 71 contra 46, Isluga 69 contra 46, Planchón-Peteroa 33
    contra 17, Chaitén 25 contra 5. Donde el calor es raro no se puede medir (Copahue 7 contra 5, Villarrica 7 contra
    3, Llaima 4 contra 4) y en Chillán manda el cambio de actividad (15 contra 13): ahí la etiqueta se aplica igual,
    sin validación propia. NUBE_PCT = 80 es el tramo con menos detecciones.
  * Una fila por sector: palito por noche con la VRP repartida a ese sector (máximo entre las pasadas de la noche, MW,
    escala logarítmica, como los gráficos de MIROVA). Máximo y no suma porque dos pasadas de la misma noche miden el
    mismo calor. Un sector con alertados pero VRP repartida <= 0 (el fondo de la escena se reparte por partes iguales
    entre los alertados, particion.repartir, y a un alertado débil le puede tocar más fondo que su radiancia) se dibuja
    en el piso del eje con un triángulo: hubo alerta, la VRP repartida no pasa de 0,01 MW.

Uso (desde la raíz del repo):
    python experiments/_s221_series/series.py [--bajar-era5] [Volcan ...]
--bajar-era5 rehace el caché experiments/_s221_series/era5/<Volcan>.json (red); sin él se usa el caché.
Salidas: experiments/_s221_series/png/<Volcan>.png, series_salida.txt y frontend/experimental/areas/series.json.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import importlib.util
import json
import sys
import urllib.request
from pathlib import Path

import yaml

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
_spec = importlib.util.spec_from_file_location("particion", RAIZ / "experiments" / "_s194_areas" / "particion.py")
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)

NUBE_PCT = 80
DESDE = P.DESDE
ERA5_URL = ("https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date={ini}"
            "&end_date={fin}&hourly=cloud_cover&models=era5&timezone=GMT")
NOMBRE = {"crater": "Cráter", "geotermia": "Geotermia", "agua": "Agua", "vegetacion": "Vegetación",
          "flanco": "Flanco", "resto": "Resto de la grilla"}
# Paleta validada con dataviz/scripts/validate_palette.js (modo claro, pares adyacentes: todas las pruebas pasan).
COLOR = {"crater": "#ec4647", "geotermia": "#f2a600", "agua": "#257de0", "vegetacion": "#008a17",
         "flanco": "#6a4ce2", "resto": "#ee7fac"}
ESTADOS = [("calor", "con calor", "#191919"), ("despejada", "sin calor, cielo despejado o parcial", "#d4d4d4"),
           ("nublada", f"sin calor, probablemente nublada (ERA5 >= {NUBE_PCT} %)", "#7d8b99"),
           ("sin_nube", "sin calor, sin dato de nubosidad", "#ffffff"),
           ("sin_dato", "sin dato (sin pasada nocturna o escena inválida)", "#ffffff")]
TRAMA = {"sin_nube": "////"}
NOMBRE_VOLCAN = {"Lascar": "Láscar", "Isluga": "Isluga", "Lastarria": "Lastarria", "Tupungatito": "Tupungatito",
                 "PlanchonPeteroa": "Planchón-Peteroa", "NevadosDeChillan": "Nevados de Chillán",
                 "Copahue": "Copahue", "Llaima": "Llaima", "Villarrica": "Villarrica",
                 "PuyehueCordonCaulle": "Puyehue-Cordón Caulle", "Chaiten": "Chaitén"}


def era5(volcan, lat, lon, fin, bajar):
    f = AQUI / "era5" / f"{volcan}.json"
    if bajar or not f.exists():
        d = json.loads(urllib.request.urlopen(ERA5_URL.format(lat=lat, lon=lon, ini="2025-02-14", fin=fin),
                                              timeout=180).read())
        f.parent.mkdir(exist_ok=True)
        t = d["hourly"]["time"]
        f.write_text(json.dumps({"fuente": "ERA5 (Hersbach et al. 2020, doi 10.1002/qj.3803) vía Open-Meteo, "
                                           "models=era5, CC BY 4.0", "celda_lat": d["latitude"],
                                 "celda_lon": d["longitude"], "t0": t[0], "paso_h": 1,
                                 "cloud_cover_pct": d["hourly"]["cloud_cover"]}, separators=(",", ":")),
                     encoding="utf-8")
    e = json.loads(f.read_text(encoding="utf-8"))
    t0 = dt.datetime.strptime(e["t0"], "%Y-%m-%dT%H:%M")
    return t0, e["cloud_cover_pct"], (e["celda_lat"], e["celda_lon"])


def nube_de(t0, cc, datetime_utc):
    """Nubosidad ERA5 (%) en la hora más cercana a la pasada, o None si no hay dato."""
    t = dt.datetime.strptime(datetime_utc[:16], "%Y-%m-%d %H:%M")
    # Media hora redondea hacia arriba (como prueba_nube.py); round() de Python redondea al par y cambiaba la hora.
    i = int((t - t0).total_seconds() + 1800) // 3600
    return cc[i] if 0 <= i < len(cc) else None


def noches_de(volcan, conf, vy, bajar):
    areas = P.Areas(volcan, RAIZ, conf, vy[volcan])
    d = json.loads((RAIZ / "data" / "mirova_equivalent" / f"{volcan}.json").read_text(encoding="utf-8"))
    recs = [r for r in d["records"] if r.get("via_codigo_mirova") is True and r.get("datetime_utc", "") >= DESDE
            and P.es_nocturna(r)]
    fin = max(r["datetime_utc"] for r in recs)[:10]
    t0, cc, celda = era5(volcan, areas.lat0, areas.lon0, fin, bajar)
    n = collections.defaultdict(lambda: {"pasadas": 0, "validas": 0, "nubladas": 0, "sin_nube_dato": 0,
                                         "con_calor": 0, "vrp": collections.defaultdict(lambda: -1e9),
                                         "n": collections.Counter(),
                                         "campos": collections.Counter()})
    cierre = collections.Counter()
    for r in recs:
        if P.noche_de(r["datetime_utc"]) < DESDE:      # la madrugada del 15 es la noche del 14: fuera de la serie
            continue
        o = n[P.noche_de(r["datetime_utc"])]
        o["pasadas"] += 1
        if (r.get("diag_codigo_mirova") or {}).get("motivo_vacio"):
            continue
        o["validas"] += 1
        c = nube_de(t0, cc, r["datetime_utc"])
        if c is None:
            o["sin_nube_dato"] += 1
        elif c >= NUBE_PCT:
            o["nubladas"] += 1
        if not r.get("n_anomalous_pixels"):
            continue
        o["con_calor"] += 1
        p = P.repartir(r, areas)
        cierre["ok" if p["cierre_ok"] else "falla"] += 1
        for a in P.AREAS:
            if p["areas"][a]["n"]:
                o["n"][a] += p["areas"][a]["n"]
                o["vrp"][a] = max(o["vrp"][a], p["areas"][a]["vrp_mw"])
        for q in p["pix"]:
            if q["campo"]:
                o["campos"][q["campo"]] += 1
    # La última noche es la de la última pasada (noche local): una fecha de calendario posterior aún no tiene noche.
    return areas, n, cierre, celda, max(n)


def estado(o):
    if o is None or o["validas"] == 0:
        return "sin_dato"
    if o["con_calor"]:
        return "calor"
    if o["nubladas"] == o["validas"]:
        return "nublada"
    if o["nubladas"] + o["sin_nube_dato"] == o["validas"]:
        return "sin_nube"
    return "despejada"


def sectores(areas):
    out = ["crater"]
    if areas.campos:
        out.append("geotermia")
    if areas.lagos:
        out.append("agua")
    if areas.bosques:
        out.append("vegetacion")
    return out + ["flanco", "resto"]


def dibujar(volcan, areas, noches, fin, ruta):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    d0 = dt.date.fromisoformat(DESDE)
    d1 = dt.date.fromisoformat(fin)
    dias = [d0 + dt.timedelta(days=i) for i in range((d1 - d0).days + 1)]
    secs = sectores(areas)
    vmax = max([o["vrp"][a] for o in noches.values() for a in secs if o["n"][a]] or [1.0])
    ymin, ymax = 0.01, 10 ** (len(str(int(max(vmax, 1)))) + 0.15)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": "#9c9c9c",
                         "axes.labelcolor": "#191919", "xtick.color": "#666666", "ytick.color": "#666666"})
    fig = plt.figure(figsize=(13.33, 7.5), dpi=150)
    alto = [0.55] + [1.0] * len(secs)
    gs = fig.add_gridspec(len(alto), 1, height_ratios=alto, hspace=0.18, left=0.165, right=0.885, top=0.845,
                          bottom=0.125)
    ax0 = fig.add_subplot(gs[0])
    colores = {k: c for k, _, c in ESTADOS}
    cuenta = collections.Counter()
    for dia in dias:
        e = estado(noches.get(dia.isoformat()))
        cuenta[e] += 1
        if e in TRAMA:
            ax0.axvspan(dia, dia + dt.timedelta(days=1), facecolor=colores[e], edgecolor="#9c9c9c", hatch=TRAMA[e],
                        lw=0)
        else:
            ax0.axvspan(dia, dia + dt.timedelta(days=1), color=colores[e], lw=0)
    ax0.set_yticks([])
    ax0.set_ylabel("Noche", rotation=0, ha="right", va="center", fontsize=11, color="#191919")
    ax0.tick_params(labelbottom=False)
    for s in ax0.spines.values():
        s.set_color("#9c9c9c")
    ejes = [ax0]
    for i, a in enumerate(secs):
        ax = fig.add_subplot(gs[i + 1], sharex=ax0)
        xs = [dt.date.fromisoformat(k) + dt.timedelta(hours=12) for k, o in noches.items() if o["n"][a]]
        ys = [max(o["vrp"][a], ymin) for o in noches.values() if o["n"][a]]
        ax.vlines(xs, ymin, ys, color=COLOR[a], lw=1.1)
        piso = [x for x, o in zip(xs, [o for o in noches.values() if o["n"][a]]) if o["vrp"][a] <= ymin]
        ax.plot(piso, [ymin] * len(piso), ls="none", marker="^", ms=4, color=COLOR[a], clip_on=False)
        ax.set_yscale("log")
        ax.set_ylim(ymin, ymax)
        ax.yaxis.set_major_locator(matplotlib.ticker.LogLocator(base=10, numticks=6))
        ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
            lambda v, _: f"{v:g}".replace(".", ",")))
        ax.grid(axis="y", color="#e6e6e6", lw=0.6)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        etq = NOMBRE[a]
        if a == "geotermia":
            etq += "\n" + ", ".join(f["nombre"] for f in areas.campos)
        ax.set_ylabel(etq, rotation=0, ha="right", va="center", fontsize=11, color="#191919")
        nn = len(xs)
        ax.text(1.008, 0.5, f"{nn} noches" if nn != 1 else "1 noche", transform=ax.transAxes, va="center",
                ha="left", fontsize=10, color="#666666")
        if i < len(secs) - 1:
            ax.tick_params(labelbottom=False)
        ejes.append(ax)
    ax = ejes[-1]
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
    ax.xaxis.set_minor_locator(mdates.MonthLocator())
    meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda v, _: f"{meses[mdates.num2date(v).month - 1]} {mdates.num2date(v).year}"))
    ax0.set_xlim(d0, d1 + dt.timedelta(days=1))
    fig.text(0.035, 0.955, f"{NOMBRE_VOLCAN.get(volcan, volcan)}: calor nocturno por sector, "
             f"{d0.strftime('%d-%m-%Y')} a {d1.strftime('%d-%m-%Y')}", fontsize=17, weight="bold", color="#191919")
    fig.text(0.035, 0.915, "VRP de cada noche repartida por sector (MW, escala logarítmica; máximo entre las pasadas "
             "de la noche). Los sectores no se traslapan: un píxel alertado", fontsize=10.5, color="#666666")
    fig.text(0.035, 0.89, "va al primero que lo contiene, en el orden de las filas. El VRP publicado no cambia: es la "
             "suma de todos los sectores (perfil experimental, pestaña Laboratorio).", fontsize=10.5, color="#666666")
    ley = [Patch(facecolor=c, edgecolor="#9c9c9c", hatch=TRAMA.get(k), label=f"{t} ({cuenta[k]})")
           for k, t, c in ESTADOS if cuenta[k] or k not in ("sin_nube", "sin_dato")]
    fig.legend(handles=ley, loc="lower left", bbox_to_anchor=(0.03, 0.022), ncol=len(ley) if len(ley) <= 4 else 3, frameon=False, fontsize=9.5,
               handlelength=1.4, columnspacing=1.4)
    fig.text(0.985, 0.008, "Fuentes: VRP Chile, vía código MIROVA; vegetación ESA WorldCover 2021 v200; agua JRC "
             "GSW v1.4; nubosidad ERA5 (Open-Meteo)", ha="right", fontsize=7.5, color="#9c9c9c")
    fig.savefig(ruta, facecolor="white")
    plt.close(fig)
    return cuenta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("volcanes", nargs="*")
    ap.add_argument("--bajar-era5", action="store_true")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    conf = yaml.safe_load((RAIZ / "config" / "areas_laboratorio.yaml").read_text(encoding="utf-8"))
    vy = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
    vols = args.volcanes or list(conf["volcanes"])
    (AQUI / "png").mkdir(exist_ok=True)
    salida = []
    web = {"desde": DESDE, "nube_pct": NUBE_PCT, "sectores": NOMBRE, "colores": COLOR, "volcanes": {}}
    for v in vols:
        areas, noches, cierre, celda, fin = noches_de(v, conf, vy, args.bajar_era5)
        cuenta = dibujar(v, areas, noches, fin, AQUI / "png" / f"{v}.png")
        secs = sectores(areas)
        lin = (f"{v}: hasta {fin}; celda ERA5 {celda}; cierre {dict(cierre)}; noches "
               + ", ".join(f"{k} {cuenta[k]}" for k, _, _ in ESTADOS) + "; noches con calor por sector: "
               + ", ".join(f"{a} {sum(1 for o in noches.values() if o['n'][a])} (VRP <= 0 en "
                            f"{sum(1 for o in noches.values() if o['n'][a] and o['vrp'][a] <= 0)})" for a in secs))
        campos = collections.Counter()
        for o in noches.values():
            for c in o["campos"]:
                campos[c] += 1
        if campos:
            lin += "; noches con calor por campo: " + ", ".join(f"{c} {k}" for c, k in campos.most_common())
        print(lin)
        salida.append(lin)
        web["volcanes"][v] = {"nombre": NOMBRE_VOLCAN.get(v, v), "hasta": fin, "sectores": secs,
                              "campos": [f["nombre"] for f in areas.campos],
                              "noches": {k: {"e": estado(o), **{a: round(o["vrp"][a], 4) for a in secs
                                                                 if o["n"][a]}}
                                         for k, o in sorted(noches.items())}}
    if not args.volcanes:
        (AQUI / "series_salida.txt").write_text("\n".join(salida) + "\n", encoding="utf-8")
        dest = RAIZ / "frontend" / "experimental" / "areas"
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "series.json").write_text(json.dumps(web, ensure_ascii=False, separators=(",", ":")) + "\n",
                                          encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
