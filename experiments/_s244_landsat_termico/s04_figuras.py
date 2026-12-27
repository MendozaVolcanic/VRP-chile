"""Un gráfico por volcán: cráter contra ocho controles, de noche y de día, sólo tomas despejadas."""
from comun import *
import json, datetime as dt, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as md
D = lambda s: dt.datetime.fromisoformat(s[:19].rstrip("Z"))
from swir.termico_landsat import lectura
C = json.loads((RAIZ / "data/laboratorio_termico/comparacion.json").read_text(encoding="utf-8"))
for i in IDS:
    s = json.loads((RAIZ / f"data/laboratorio_termico/{i}/serie.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(2, 1, figsize=(11, 7.6), sharex=True, facecolor="#fcfcfb")
    for a, d, n in ((ax[0], False, "De noche"), (ax[1], True, "De día")):
        t = [x for x in s["tomas"] if x["dia"] == d and x["despejada"] and x["util"]]
        a.set_facecolor("#fcfcfb"); a.axhline(0, color="#b9b8b2", lw=.8); a.grid(axis="y", color="#e8e7e3", lw=.7); a.set_axisbelow(True)
        for k in ("top", "right", "left"): a.spines[k].set_visible(False)
        x = [D(q["fecha_utc"]) for q in t]
        if x:
            c = [[v for v in q["dif_controles"] if v is not None] for q in t]
            a.vlines(x, [min(v) for v in c], [max(v) for v in c], color="#a9a8a2", lw=2.4, label="los ocho controles sin calor (mínimo a máximo)")
            a.scatter(x, [q["dif"] for q in t], s=30, color="#eb6834", edgecolor="#fcfcfb", lw=.8, zorder=3, label="cráter")
            # POR QUÉ se muestran: la máscara de nubes de USGS bota tomas en que el cráter se ve muy caliente (la lava de Chillán).
            q = [t for t in s["tomas"] if t["dia"] == d and not t["despejada"] and t.get("dif") is not None and t["dif"] >= 20]
            if q: a.scatter([D(t["fecha_utc"]) for t in q], [t["dif"] for t in q], s=26, facecolor="none", edgecolor="#eb6834", lw=1, label="cráter 20 °C o más, pero toma marcada con nube (no se usa)")
        else: a.text(.5, .5, "Landsat no toma este volcán de noche en el período", transform=a.transAxes, ha="center", color="#52514e"); a.set_yticks([])
        sin = [D(q + "T00:00:00") for q in s["noches_sin_bajar"]] if not d else []
        if sin:
            y0 = a.get_ylim()[0]; a.plot(sin, [y0] * len(sin), "|", color="#7a5cc4", ms=9, label="noche con toma, sin bajar (no dice nada del calor)", clip_on=False)
        k = "dia" if d else "noche"; c1 = lambda n: f"{n:.1f}".replace(".", ",")
        def juicio(p):
            v = s["veredicto"][p][k]
            return {"si": f"pasa el criterio, controles ±{c1(v.get('ruido', 0))} °C", "no": "no pasa el criterio", "no_se_puede_decir": "no se puede decir"}[lectura(s, p, k)] + f" ({v['n']} despejadas)"
        # POR QUÉ se cuentan los sin dato: que no haya VRP publicado no prueba que hubiera calma.
        g = C[i].get(k, {}); q = g.get("calma_o_sin_dato", {}).get("cambio_hasta_9_dias", {})
        propio = (f"\nSin VRP publicado de 1 MW o más, el cráter solo ya cambia hasta {c1(q['p95'])} °C entre tomas vecinas ({q['pares']} pares; "
                  f"{g['sin_dato_de_vrp']['tomas']} de {g['calma_o_sin_dato']['tomas']} tomas sin dato de VRP)") if q.get("pares") else ""
        a.set_title(n + (f"\nDesde 09-2022: {juicio('toda')}. Últimos 12 meses: {juicio('12_meses')}{propio}" if x else ""), loc="left", fontsize=10, color="#0b0b0b")
        a.set_ylabel("°C sobre el entorno" if x else "", color="#52514e"); a.tick_params(colors="#52514e", length=0)
        if x: a.legend(loc="upper left", bbox_to_anchor=(0, 1.0), fontsize=8.5, frameon=False, ncol=2)
        lo, hi = a.get_ylim(); a.set_ylim(lo, hi + .24 * (hi - lo))
    ax[1].set_xlim(D(s["desde"] + "T00:00:00"), D(s["hasta"] + "T00:00:00")); ax[1].xaxis.set_major_formatter(md.DateFormatter("%m-%Y"))
    fig.suptitle(f"{s['area']['nombre']}. Banda térmica de Landsat 8/9, temperatura de brillo", x=.01, ha="left", fontsize=12.5, color="#0b0b0b")
    fig.tight_layout(); fig.savefig(Path(__file__).parent / f"fig_{i}.png", dpi=110); print(i)
