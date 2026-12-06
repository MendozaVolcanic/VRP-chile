# -*- coding: utf-8 -*-
"""Frente D, S213. Contraste exogeno: escenas SWIR (Landsat 8/9 y Sentinel-2) de NHI-v1 contra los casos discordantes.

Fuente: salida publicada de MendozaVolcanic/NHI-v1 (docs/nhi_data/<volcan>/nhi_timeseries.json), bajada con gh api
el 2026-12-06 (d05_nhi/). Nunca su data/ por disco.

Fenomeno: el SWIR (2,2 um) de dia ve superficies de cientos de grados (lava, domo, fumarola muy caliente) con 20-30 m de
pixel; el MIR nocturno de MODIS/VIIRS ve el mismo calor integrado en 375 m a 1 km. Una escena NHI con pixeles calientes
cerca de la fecha de una publicacion nuestra que MIROVA no tiene es evidencia de que el calor existe (categoria b de
A54); una escena despejada sin pixeles calientes NO prueba que no exista (el SWIR no ve calor de baja temperatura ni
bajo nube, y la pasada es de dia).

P1: si el lector de NHI estuviera roto, Nevados de Chillan (en erupcion, nivel rojo en resumen_global) saldria sin
    escenas calientes: es el control positivo.
P2: una escena con cloud_cover alto y 0 pixeles no cuenta como «no hay calor»: se informa la nubosidad al lado.
"""
import csv
import collections
import json
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAPA = {"Tupungatito": "Tupungatito", "Isluga": "Isluga", "Chaiten": "Chaiten", "NevadosDeChillan": "NevadosdeChillan",
        "Lascar": "Lascar", "PuyehueCordonCaulle": "Puyehue-CordonCaulle"}
nhi = {}
for vol, f in MAPA.items():
    serie = json.load(open(HERE / "d05_nhi" / f"{f}_nhi_timeseries.json", encoding="utf-8"))
    nhi[vol] = sorted([s for s in serie if "2026-10-25" <= s["fecha"] <= "2026-12-06"], key=lambda s: s["fecha"])

with open(HERE / "d05_salida_nhi_escenas_oct25_dic06.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["vol", "fecha", "sensor", "satelite", "cloud_cover", "pixeles_calientes", "alerta", "max_nhiswir"])
    for vol, ss in nhi.items():
        for s in ss:
            w.writerow([vol, s["fecha"], s.get("sensor"), s.get("satelite"), round(s.get("cloud_cover") or -1, 1),
                        s.get("pixeles_calientes"), s.get("alerta"), s.get("max_nhiswir")])
for vol, ss in nhi.items():
    cal = [s for s in ss if (s.get("pixeles_calientes") or 0) > 0]
    print(f"{vol}: {len(ss)} escenas 2026-10-25..12-06; con pixeles calientes {len(cal)}; alerta {sum(1 for s in ss if s.get('alerta'))}")
    for s in cal:
        print("    ", s["fecha"], s.get("sensor"), "nube", round(s.get("cloud_cover") or -1), "px", s["pixeles_calientes"],
              "alerta", s.get("alerta"))

# Casos discordantes de d01 (publicamos sin alerta de MIROVA en la pasada, o MIROVA alerta y no publicamos)
recs = list(csv.DictReader(open(HERE / "d01_salida" / "records_2026-11-06_2026-12-05.csv", encoding="utf-8")))
casos = [r for r in recs if r["escena_invalida"] == "False" and
         ((r["lab"] == "pos" and r["pub"] == "0") or (r["lab"] != "pos" and r["pub"] == "1"))]
out = []
for r in casos:
    ss = nhi.get(r["vol"])
    if ss is None:
        out.append({**{k: r[k] for k in ("vol", "b", "dt", "lab", "pub", "disp")}, "nhi": "SIN_SERIE"})
        continue
    d0 = datetime.strptime(r["dt"][:10], "%Y-%m-%d")
    cerca = [s for s in ss if abs((datetime.strptime(s["fecha"], "%Y-%m-%d") - d0).days) <= 5]
    desp = [s for s in cerca if (s.get("cloud_cover") or 100) < 30]
    out.append({**{k: r[k] for k in ("vol", "b", "dt", "lab", "pub", "disp")},
                "nhi_escenas_5d": len(cerca), "nhi_despejadas_5d": len(desp),
                "nhi_con_calor_5d": sum(1 for s in cerca if (s.get("pixeles_calientes") or 0) > 0),
                "nhi_alerta_5d": sum(1 for s in cerca if s.get("alerta")),
                "nhi_detalle": "; ".join(f'{s["fecha"]} {s.get("sensor")} nube {round(s.get("cloud_cover") or -1)} px {s.get("pixeles_calientes")}' for s in cerca)})
campos = sorted({k for o in out for k in o}, key=lambda k: list(out[0].keys()).index(k) if k in out[0] else 99)
with open(HERE / "d05_salida_casos_contra_nhi.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["vol", "b", "dt", "lab", "pub", "disp", "nhi", "nhi_escenas_5d",
                                       "nhi_despejadas_5d", "nhi_con_calor_5d", "nhi_alerta_5d", "nhi_detalle"])
    w.writeheader(); w.writerows(out)
c = collections.Counter((o["vol"], o.get("nhi_con_calor_5d", "SIN") and "con_calor" if o.get("nhi") != "SIN_SERIE" else "sin_serie") for o in out)
print(c)
