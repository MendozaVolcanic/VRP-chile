# -*- coding: utf-8 -*-
"""S223 SAA: ¿MIROVA también publicó las noches-satélite donde nuestra alerta publicada es un destello?
Usa censo_clasificado.json (c11) y la tabla diaria contra MIROVA (comparacion_via_k_main.json). Uso: python -I c13... <carpeta>"""
import collections, io, json, os, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
B = sys.argv[1]
X = json.load(open(os.path.join(B, "censo_clasificado.json"), encoding="utf-8"))
cv = json.load(open(os.path.join(B, "comparacion_via_k_main.json"), encoding="utf-8"))
rows = {(r[0], r[1], r[3]): dict(zip(cv["noches"]["campos"], r)) for r in cv["noches"]["filas"] if r[2] == "VIIRS375"}
for regla, f in (("regla", lambda x: x["destello"]), ("estricta", lambda x: x["destello"] and x.get("dT5") is not None and x["dT5"] < 1)):
    c = collections.Counter()
    for x in X:
        if x["grupo"] != "11" or not x["publicada"] or not f(x):
            continue
        _, vol, sat, t = x["id"].split("_")
        r = rows.get((vol, "VIIRS_" + sat, t[:10]))
        c["sin fila" if r is None else f"tabla={r['lab_tabla']} prot_tabla={r['prot_tabla']} vrp_mirova={r['vrp_mirova'] is not None and r['vrp_mirova'] > 0}"] += 1
    print(regla, dict(c))
r = rows.get(("PlanchonPeteroa", "VIIRS_NOAA20", "2026-09-16")); print("Planchón NOAA20 2026-09-16:", r)
