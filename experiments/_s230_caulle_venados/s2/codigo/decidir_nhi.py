# -*- coding: utf-8 -*-
"""S230: aplica la regla de PREREGISTRO_S2.md a zonas.csv. Por disco: escenas despejadas, escenas despejadas con algún
píxel NHI, su fracción y el total de píxeles por intensidad; los 64 controles dan el percentil 95 de esa fracción.
SEÑAL TÉRMICA NHI si >= 3 escenas despejadas con NHI y fracción > P95 de los controles; si no, SIN SEÑAL NHI.
Uso: python -I decidir_nhi.py <zonas.csv> <salida.json>"""
import csv, io, json, sys
import numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
f = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
por = {}
for r in f:
    o = por.setdefault(r["disco"], {"tipo": r["tipo"], "escenas": 0, "despejadas": 0, "desp_con_nhi": 0, "baja_media": 0, "alta": 0, "extrema": 0,
                                    "con_nhi_todas": 0})
    o["escenas"] += 1
    n = int(r["n_baja_media"]) + int(r["n_alta"]) + int(r["n_extrema"])
    o["con_nhi_todas"] += n > 0
    if r["despejada"] == "True":
        o["despejadas"] += 1
        o["desp_con_nhi"] += n > 0
        o["baja_media"] += int(r["n_baja_media"]); o["alta"] += int(r["n_alta"]); o["extrema"] += int(r["n_extrema"])
for o in por.values():
    o["fraccion"] = o["desp_con_nhi"] / o["despejadas"] if o["despejadas"] else None
ctl = np.array([o["fraccion"] for o in por.values() if o["tipo"] == "control" and o["fraccion"] is not None])
p95 = float(np.percentile(ctl, 95))
res = {"controles": {"n": int(ctl.size), "p95_fraccion": p95, "media_fraccion": float(ctl.mean()),
                     "controles_con_algun_nhi": int((ctl > 0).sum()),
                     "pixeles_nhi_controles_despejados": int(sum(o["baja_media"] + o["alta"] + o["extrema"] for o in por.values() if o["tipo"] == "control"))}}
print(f"controles: {ctl.size} discos; fracción de escenas despejadas con NHI: media {ctl.mean():.4f}, P95 {p95:.4f}; "
      f"discos con algún NHI {res['controles']['controles_con_algun_nhi']}; píxeles NHI totales {res['controles']['pixeles_nhi_controles_despejados']}")
for k, o in por.items():
    if o["tipo"] != "zona":
        continue
    o["veredicto"] = "SEÑAL TÉRMICA NHI" if o["desp_con_nhi"] >= 3 and o["fraccion"] > p95 else "SIN SEÑAL NHI"
    res[k] = o
    print(f"{k:10s}: {o['escenas']} escenas, {o['despejadas']} despejadas, {o['desp_con_nhi']} despejadas con NHI "
          f"(fracción {o['fraccion']:.4f}); píxeles baja-media {o['baja_media']}, alta {o['alta']}, extrema {o['extrema']}; "
          f"escenas con NHI contando nubladas {o['con_nhi_todas']} -> {o['veredicto']}")
json.dump(res, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
