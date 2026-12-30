# -*- coding: utf-8 -*-
r"""S253: cifras y figuras para contar al grupo cómo va la paridad con MIROVA.

POR QUÉ. Las figuras del congreso llegan a octubre y usan el método anterior. Desde el 1-sep lo publicado en los 11 volcanes
usa las reglas nuevas, así que la comparación que vale parte ahí. Toda cifra que se muestre sale de este guion.

Qué cuenta, pasada por pasada (satélite y hora):
  alerta de MIROVA = fila ALERTA_TERMICA con potencia > 0 en su tabla consolidada.
  «la vemos»       = el tablero publica esa pasada con potencia > 0.
  «misma cifra»    = publicada y a 1 % o 0,01 MW de la de MIROVA.
  «con MIROVA en 0»= el tablero publica potencia y la fila de MIROVA dice 0.
Lo publicado sale de un árbol de origin/main (--arbol), con la función del tablero ejecutada por node.

Uso: python paridad_grupo.py --arbol DIR --mirova DIR --salida DIR [--desde 2026-09-01] [--hasta 2026-12-28]
"""
import argparse
import collections
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser()
ap.add_argument("--arbol", required=True)
ap.add_argument("--mirova", required=True)
ap.add_argument("--salida", required=True)
ap.add_argument("--desde", default="2026-09-01")
ap.add_argument("--hasta", default="2026-12-28")
ap.add_argument("--solo-cifras", action="store_true")
a = ap.parse_args()
ARBOL, SAL = Path(a.arbol), Path(a.salida)
SAL.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(ARBOL / "experiments" / "_s249_historia"), str(ARBOL / "scripts")]
import comparar_mirova as C  # noqa: E402
from inventario_alertas_reemplazo import publicados, radios_inner  # noqa: E402

def misma(nuestro, suyo):
    # El margen de 1e-9 es por el redondeo: 0,75 - 0,74 da 0,01000000000000001 y la regla es «hasta 0,01 MW».
    return abs(nuestro - suyo) <= max(.01 * suyo, .01) + 1e-9


TIER_A = ("Isluga Lascar Lastarria Tupungatito PlanchonPeteroa NevadosDeChillan Copahue Llaima Villarrica "
          "PuyehueCordonCaulle Chaiten").split()
mir = C.leer_mirova([Path(a.mirova) / "registro_vrp_consolidado.csv"], a.desde, a.hasta)
inner = radios_inner()

pares, cubiertas, distinto_pc = [], set(), 0
for v in TIER_A:
    s = json.loads((ARBOL / "data" / "mirova_equivalent" / f"{v}.json").read_text(encoding="utf-8"))
    rs = [r for r in s["records"] if a.desde <= r["datetime_utc"][:10] <= a.hasta]
    for r, p in zip(rs, publicados(rs, inner.get(v, 5.0))):
        fam, hora = C.familia(r["sensor"]), C.t(r["datetime_utc"].replace("Z", ""))
        val = (r.get("vrp_mw") or 0) if p else 0
        pc = (r.get("primary_cluster") or {}).get("vrp_mw")
        if p and pc is not None and abs(pc - (r.get("vrp_mw") or 0)) > 0.001:
            distinto_pc += 1
        m = C.buscar(mir.get((v, fam), []), hora)
        if m:
            cubiertas.add((v, fam, m[0]))
        pares.append({"v": v, "fam": fam, "sensor": r["sensor"], "hora": hora, "val": val, "pub": bool(p), "m": m, "guardado": r.get("vrp_mw") or 0, "clase": r.get("distance_class")})

alertas = [x for x in pares if x["m"] and x["m"][2] == "ALERTA_TERMICA" and x["m"][1] > 0]
vistas = [x for x in alertas if x["val"] > 0]
iguales = [x for x in vistas if misma(x["val"], x["m"][1])]
a10 = [x for x in vistas if abs(x["val"] - x["m"][1]) <= max(0.1 * x["m"][1], 0.01)]
con_cero = [x for x in pares if x["m"] and x["m"][1] == 0 and x["val"] > 0]
sin_pasada = sorted((k[0], k[1], str(h), mw) for k, filas in mir.items() if k[0] in TIER_A
                    for h, mw, tipo in filas if tipo == "ALERTA_TERMICA" and mw > 0 and (k[0], k[1], h) not in cubiertas)


def grupo(s):
    if s.startswith("MODIS"):
        return "MODIS " + s.split("_")[1].title()
    return "VIIRS Suomi NPP" if "SNPP" in s else "VIIRS NOAA-20 y 21"


por_sat = collections.defaultdict(collections.Counter)
for x in alertas:
    g = por_sat[grupo(x["sensor"])]
    g["alertas"] += 1
    g["vemos"] += x["val"] > 0
    g["misma"] += x in iguales
ocultas = [(x["v"], x["sensor"], str(x["hora"]), x["guardado"], x["m"][1], x["clase"]) for x in alertas
           if not x["pub"] and x["guardado"] > 0]
sin_fila = [x for x in pares if x["m"] is None and x["val"] > 0]
no_vistas = [(x["v"], x["sensor"], str(x["hora"]), x["m"][1]) for x in alertas if x["val"] == 0]
cif = {"publicadas_con_calor_sin_fila_de_mirova": len(sin_fila), "publicadas_con_calor": sum(x["val"] > 0 for x in pares),
       "distintas": [(x["v"], str(x["hora"])[:16], x["m"][1]) for x in alertas if x not in iguales],
       # Qué tan lejos están las de cifra distinta: diferencia respecto de MIROVA, en %, con signo (positivo: damos más).
       "cruces_pct": sorted(round(100 * (x["val"] - x["m"][1]) / x["m"][1], 2) for x in vistas if x not in iguales),
       "no_vistas": no_vistas,
       # S252 contaba como iguales también las que dejamos en 0 con MIROVA en 0,01 MW o menos; aquí se listan.
       "iguales_solo_al_contar_nuestro_cero": [(x["v"], x["sensor"], str(x["hora"]), x["m"][1], x["guardado"]) for x in alertas
                                                if x not in iguales and misma(x["guardado"], x["m"][1])], "alertas_no_publicadas_con_potencia_guardada": ocultas, "ventana": [a.desde, a.hasta], "volcanes": len(TIER_A), "alertas_mirova_con_pasada_nuestra": len(alertas),
       "vemos": len(vistas), "misma_cifra": len(iguales), "a_10_pct": len(a10), "publicadas_con_mirova_0": len(con_cero),
       "alertas_mirova_sin_pasada_nuestra": len(sin_pasada), "detalle_sin_pasada": sin_pasada,
       "pasadas_publicadas_con_vrp_distinto_del_cumulo": distinto_pc,
       "por_satelite": {k: dict(v) for k, v in sorted(por_sat.items())}}

if a.solo_cifras:
    cif["pasadas_pareadas"] = sum(1 for x in pares if x["m"])
    cif["pasadas_con_calor_en_mirova"] = len(alertas)
    (SAL / f"cifras_{a.desde}_{a.hasta}.json").write_text(json.dumps(cif, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in cif.items() if k != "detalle_sin_pasada"}, ensure_ascii=False))
    sys.exit()
AZUL, ROJO, GRIS, GRIS_CL = "#1F3555", "#E0301E", "#3A3A3A", "#8A8A8A"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "axes.edgecolor": GRIS, "figure.facecolor": "white"})
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
INI, FIN = datetime.fromisoformat(a.desde), datetime.fromisoformat(a.hasta)
dm = lambda d: f"{d.day} {MESES[d.month - 1]}"
co = lambda x: f"{x:,}".replace(",", ".")
TXT = []


def limpiar(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(alpha=0.2, lw=0.6)


def serie(vol, nombre, archivo):
    nu, mi = collections.defaultdict(float), collections.defaultdict(float)
    for x in pares:
        if x["v"] == vol and x["fam"] == "VIIRS375" and x["val"] > 0:
            d = datetime.combine(x["hora"].date(), datetime.min.time())
            nu[d] = max(nu[d], x["val"])
    for h, mw, tipo in mir.get((vol, "VIIRS375"), []):
        if tipo == "ALERTA_TERMICA" and mw > 0:
            d = datetime.combine(h.date(), datetime.min.time())
            mi[d] = max(mi[d], mw)

    def energia(dic):
        t = sorted(dic)
        v = np.array([dic[d] for d in t])
        ts = np.array([d.timestamp() for d in t])
        return t, v, np.cumsum(np.concatenate([[0.0], (v[1:] + v[:-1]) / 2 * 1e6 * np.diff(ts)])) / 1e12

    (t, v, e), (tm, vm, em) = energia(nu), energia(mi)
    fig = plt.figure(figsize=(11.83, 4.85))
    b1 = fig.add_axes([0.095, 0.475, 0.865, 0.43])
    b2 = fig.add_axes([0.095, 0.155, 0.865, 0.285], sharex=b1)
    b1.vlines(t, 0, v, color=AZUL, lw=1, alpha=0.35)
    h1 = b1.scatter(t, v, s=30, color=AZUL, zorder=3, label=f"VRP Chile ({len(t)} días)")
    h2 = b1.scatter(tm, vm, s=75, facecolors="none", edgecolors=ROJO, lw=1.8, zorder=4, label=f"MIROVA ({len(tm)} días)")
    b1.legend(handles=[h1, h2], frameon=False, ncol=2, loc="lower right", bbox_to_anchor=(1, 1.0))
    fig.text(0.095, 0.945, nombre, fontsize=17, color=GRIS, weight="bold")
    b1.set_ylabel("Potencia\nVRP (MW)", fontsize=14)
    plt.setp(b1.get_xticklabels(), visible=False)
    b2.plot(t, e, color=AZUL, lw=2.8, label="VRP Chile")
    b2.fill_between(t, 0, e, color=AZUL, alpha=0.12)
    b2.plot(tm, em, color=ROJO, lw=2.6, ls="--", label="MIROVA")
    b2.set_ylabel("Energía\nacumulada (TJ)", fontsize=14)
    b2.legend(frameon=False, loc="upper left")
    b2.set_ylim(0, max(e[-1], em[-1]) * 1.15)
    b2.xaxis.set_major_locator(mdates.MonthLocator())
    b2.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{MESES[mdates.num2date(x).month - 1]} {mdates.num2date(x):%Y}"))
    b1.set_xlim(INI - timedelta(days=2), FIN + timedelta(days=2))
    limpiar(b1)
    limpiar(b2)
    pie = f"VIIRS 375 m, pasadas de día y de noche (la mayor de cada fecha UTC), del {dm(INI)} al {dm(FIN)} de {FIN.year}"
    fig.text(0.5, 0.015, pie, ha="center", fontsize=11, color=GRIS_CL)
    fig.savefig(SAL / archivo, dpi=220)
    plt.close(fig)
    TXT.extend([pie, nombre])
    ambos = sorted(set(nu) & set(mi))
    # Por qué difiere el máximo de una noche: ¿la pasada nuestra más alta tiene fila en la tabla de MIROVA?
    porque = collections.Counter()
    for d in sorted(set(nu)):
        if d in mi and misma(nu[d], mi[d]):
            continue
        alta = max((x for x in pares if x["v"] == vol and x["fam"] == "VIIRS375" and x["val"] > 0
                    and x["hora"].date() == d.date()), key=lambda x: x["val"])
        m = alta["m"]
        porque["sin fila de MIROVA" if m is None else "MIROVA 0" if m[1] == 0 else
               "misma pasada, otra cifra" if not misma(alta["val"], m[1]) else "otra"] += 1
    cif[vol] = {"noches_nuestras": len(t), "noches_mirova": len(tm), "noches_ambos": len(ambos), "noches_distintas_segun_la_pasada_mas_alta": dict(porque),
                "solo_mirova": [str(d.date()) for d in sorted(set(mi) - set(nu))],
                "solo_nuestras": [str(d.date()) for d in sorted(set(nu) - set(mi))],
                "noches_ambos_misma_cifra": sum(misma(nu[d], mi[d]) for d in ambos),
                "max_nuestro_mw": round(float(v.max()), 3), "max_mirova_mw": round(float(vm.max()), 3),
                "energia_tj_nuestra": round(float(e[-1]), 3), "energia_tj_mirova": round(float(em[-1]), 3)}


def paridad(archivo):
    fig = plt.figure(figsize=(11.83, 5.6))
    ax = fig.add_axes([0.08, 0.11, 0.43, 0.70])
    fig.text(0.03, 0.945, f"11 volcanes, del 1 de septiembre al 28 de diciembre de {FIN.year}", fontsize=19, color=GRIS, weight="bold")
    fig.text(0.03, 0.915, "Isluga, Láscar, Lastarria, Tupungatito, Planchón-Peteroa, Nevados de Chillán, Copahue, Llaima, "
             "Villarrica,\nCordón Caulle y Chaitén. Cada punto es una pasada de satélite (MODIS y VIIRS).", fontsize=11, color=GRIS, va="top", linespacing=1.4)
    assert (a.desde, a.hasta) == ("2026-09-01", "2026-12-28")
    lo, hi = 0.01, max(max(x["m"][1] for x in alertas), max(x["val"] for x in vistas)) * 1.5
    ax.plot([lo, hi], [lo, hi], color=GRIS_CL, lw=1)
    ig = [x for x in vistas if x in iguales]
    no = [x for x in vistas if x not in iguales]
    ax.scatter([x["m"][1] for x in ig], [x["val"] for x in ig], s=14, color=AZUL, label=f"misma cifra ({co(len(ig))})")
    ax.scatter([x["m"][1] for x in no], [x["val"] for x in no], s=22, color=ROJO, marker="x", label=f"cifra distinta ({co(len(no))})")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    f = mticker.FuncFormatter(lambda x, _: f"{x:g}".replace(".", ","))
    ax.xaxis.set_major_formatter(f)
    ax.yaxis.set_major_formatter(f)
    ax.set_xlabel("MIROVA (MW)", fontsize=14)
    ax.set_ylabel("VRP Chile (MW)", fontsize=14)
    ax.legend(frameon=False, loc="upper left")
    limpiar(ax)
    # Las cruces por tramo de diferencia (con la cuenta hecha sobre las mismas pasadas que se dibujan).
    d = [100 * abs(x["val"] - x["m"][1]) / x["m"][1] for x in no]
    tramos = [("1 a 5 %", 1, 5), ("5 a 10 %", 5, 10), ("10 a 20 %", 10, 20), ("20 a 50 %", 20, 50), ("más de 50 %", 50, 1e9)]
    cuenta = [sum(lo < v <= hi for v in d) for _, lo, hi in tramos]
    assert sum(cuenta) == len(no) and min(d) > 1
    ax.text(0.97, 0.035, "\n".join([f"Las {len(no)} cruces, según cuánto", "difieren de MIROVA:"]
            + [f"{nom}:  {k}" for (nom, _, _), k in zip(tramos, cuenta)]), transform=ax.transAxes, ha="right", va="bottom",
            fontsize=11.5, color=ROJO, linespacing=1.35, bbox={"facecolor": "white", "edgecolor": "#d0d0d0", "pad": 6})
    n = len(alertas)
    bloques = [(f"{co(len(vistas))} de {co(n)}", "alertas de MIROVA que también vemos"),
               (f"{co(len(iguales))} de {co(n)}", "con la misma cifra (difieren 1 % o menos,\no 0,01 MW en los valores muy chicos)"),
               (co(len(con_cero)), "pasadas en que mostramos calor\ny MIROVA marca 0")]
    for i, (num, txt) in enumerate(bloques):
        y = [0.80, 0.54, 0.25][i]
        fig.text(0.57, y, num, fontsize=34, color=AZUL if i < 2 else ROJO, weight="bold", va="top")
        fig.text(0.57, y - 0.11, txt, fontsize=15, color=GRIS, va="top", linespacing=1.3)
    fig.savefig(SAL / archivo, dpi=220)
    plt.close(fig)
    TXT.extend([t for b in bloques for t in b])


def falta(archivo):
    dif = lambda x: abs(x["val"] - x["m"][1]) / x["m"][1]
    orden = ["VIIRS NOAA-20 y 21", "MODIS Terra", "VIIRS Suomi NPP", "MODIS Aqua"]
    fig = plt.figure(figsize=(11.83, 5.6))
    fig.text(0.03, 0.945, "Lo que nos falta", fontsize=19, color=GRIS, weight="bold")
    fig.text(0.03, 0.885, f"11 volcanes, del 1 de septiembre al 28 de diciembre de {FIN.year}", fontsize=12, color=GRIS)
    ax = fig.add_axes([0.19, 0.11, 0.34, 0.58])
    fig.text(0.03, 0.80, "Alertas de MIROVA según qué tan cerca quedamos", fontsize=13, color=GRIS)
    partes = [("misma cifra", AZUL), ("hasta 10 % de diferencia", "#8FA9C9"), ("más de 10 %", ROJO), ("no la vemos", "#3A3A3A")]
    tabla = {}
    for i, g in enumerate(orden):
        al = [x for x in alertas if grupo(x["sensor"]) == g]
        ig = [x for x in al if x in iguales]
        resto = [x for x in al if x["val"] > 0 and x not in iguales]
        n = [len(ig), sum(dif(x) <= .10 for x in resto), sum(dif(x) > .10 for x in resto), sum(x["val"] == 0 for x in al)]
        assert sum(n) == len(al)
        tabla[g] = dict(zip([p[0] for p in partes], n))
        izq = 0.0
        for (nom, col), k in zip(partes, n):
            ax.barh(i, 100 * k / len(al), left=izq, color=col, label=nom if i == 0 else None)
            izq += 100 * k / len(al)
        ax.text(102, i, f"{co(n[0])} de {co(len(al))}", va="center", fontsize=12, color=GRIS)
    ax.set_yticks(range(len(orden)), orden, fontsize=12)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:g} %"))
    ax.legend(frameon=False, fontsize=10, ncol=4, loc="lower left", bbox_to_anchor=(-0.45, 1.02), handlelength=1.2, columnspacing=1)
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)
    bloques = [(co(len(alertas) - len(vistas)), "alertas de MIROVA que no vemos"),
               (co(len(con_cero)), "pasadas con calor nuestro y MIROVA en 0"),
               (co(len(sin_fila)), "pasadas con calor nuestro que no están en la\ntabla de MIROVA: no se pueden comparar"),
               ("Ene a ago", "todavía sin recalcular")]
    for i, (num, txt) in enumerate(bloques):
        y = 0.82 - i * 0.205
        fig.text(0.685, y, num, fontsize=24, color=ROJO, weight="bold", va="top")
        fig.text(0.685, y - 0.08, txt, fontsize=12, color=GRIS, va="top", linespacing=1.3)
    fig.savefig(SAL / archivo, dpi=220)
    plt.close(fig)
    TXT.extend([t for b in bloques for t in b] + [p[0] for p in partes])
    cif["que_falta_por_satelite"] = tabla


NOMBRE = {"Isluga": "Isluga", "Lascar": "Láscar", "Lastarria": "Lastarria", "Tupungatito": "Tupungatito",
          "PlanchonPeteroa": "Planchón-Peteroa", "NevadosDeChillan": "Nevados de Chillán", "Copahue": "Copahue",
          "Llaima": "Llaima", "Villarrica": "Villarrica", "PuyehueCordonCaulle": "Cordón Caulle", "Chaiten": "Chaitén"}


def dibujar_volcan(ax, v, tam):
    """Cada alerta de MIROVA del volcán en su pasada (todos los sensores): la de MIROVA en círculo, la nuestra en punto."""
    al = sorted((x for x in alertas if x["v"] == v), key=lambda x: x["hora"])
    k = sum(x in iguales for x in al)
    ax.set_title(f"{NOMBRE[v]}: misma cifra en {co(k)} de {co(len(al))}", fontsize=tam + 1, color=GRIS, weight="bold", loc="left")
    if al:
        t = [x["hora"] for x in al]
        ax.scatter(t, [x["m"][1] for x in al], s=tam * 3.2, facecolors="none", edgecolors=ROJO, lw=1, label="MIROVA")
        ax.scatter(t, [x["val"] for x in al], s=tam, color=AZUL, zorder=3, label="VRP Chile")
        ax.set_ylim(min(0, -0.04 * max(x["m"][1] for x in al)), 1.12 * max(max(x["m"][1], x["val"]) for x in al))
    else:
        ax.text(0.5, 0.5, "sin alertas de MIROVA en el período", transform=ax.transAxes, ha="center", fontsize=tam, color=GRIS_CL)
        ax.set_yticks([])
    ax.set_xlim(INI - timedelta(days=3), FIN + timedelta(days=3))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: MESES[mdates.num2date(x).month - 1]))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:g}".replace(".", ",")))
    ax.tick_params(labelsize=tam - 1)
    limpiar(ax)
    return k, len(al)


def por_volcan():
    pie = (f"Del {dm(INI)} al {dm(FIN)} de {FIN.year}. Cada círculo es una alerta de MIROVA; el punto es nuestro valor "
           "para la misma pasada. Potencia en MW, cada volcán con su escala.")
    fig, ejes = plt.subplots(4, 3, figsize=(16, 13))
    suma = [0, 0]
    for v, ax in zip(TIER_A, ejes.flat):
        k, n = dibujar_volcan(ax, v, 10)
        suma = [suma[0] + k, suma[1] + n]
    assert suma == [len(iguales), len(alertas)]
    libre = ejes.flat[11]
    libre.axis("off")
    h, lab = next(ax for ax in ejes.flat if ax.get_legend_handles_labels()[0]).get_legend_handles_labels()
    libre.legend(h, lab, frameon=False, fontsize=14, loc="upper left", markerscale=2)
    libre.text(0.02, 0.42, f"Los 11 volcanes:\nmisma cifra en {co(suma[0])} de {co(suma[1])}", transform=libre.transAxes,
               fontsize=17, color=AZUL, weight="bold")
    fig.suptitle("VRP Chile y MIROVA, volcán por volcán", fontsize=20, color=GRIS, weight="bold", x=0.05, ha="left")
    fig.text(0.05, 0.012, pie, fontsize=12, color=GRIS)
    fig.tight_layout(rect=(0.02, 0.03, 1, 0.95), h_pad=2)
    fig.savefig(SAL / "por_volcan_los_11.png", dpi=170)
    plt.close(fig)
    (SAL / "por_volcan").mkdir(exist_ok=True)
    for v in TIER_A:
        fig, ax = plt.subplots(figsize=(11.83, 4.85))
        dibujar_volcan(ax, v, 14)
        ax.set_ylabel("VRP (MW)", fontsize=14)
        if ax.get_legend_handles_labels()[0]:
            ax.legend(frameon=False, fontsize=13, loc="upper left")
        fig.text(0.5, 0.015, f"Del {dm(INI)} al {dm(FIN)} de {FIN.year}. Alertas de MIROVA y nuestro valor para la misma pasada.",
                 ha="center", fontsize=11, color=GRIS_CL)
        fig.tight_layout(rect=(0, 0.05, 1, 1))
        fig.savefig(SAL / "por_volcan" / f"{v}.png", dpi=200)
        plt.close(fig)
    TXT.append(pie)


por_volcan()
paridad("paridad_11_volcanes.png")
falta("lo_que_falta.png")
serie("NevadosDeChillan", "Nevados de Chillán", "serie_chillan.png")
serie("Lascar", "Láscar", "serie_lascar.png")
assert not any("\u2014" in t or "\u2013" in t for t in TXT)
(SAL / "cifras.json").write_text(json.dumps(cif, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in cif.items() if k != "detalle_sin_pasada"}, ensure_ascii=False))
