# -*- coding: utf-8 -*-
"""Frente D, S213. Posicion del foco contra MIROVA en las pasadas pareadas con alerta (lab pos) que publicamos,
2026-11-06..12-05, base e956bd923. Vara: Distancia_km de la TABLA de MIROVA (dist_ref_tabla, desde su centro de grilla)
contra nuestro punto final medido desde el mismo centro (d_mc, banco_paridad.cargar_nuestros). Es diferencia de RADIOS
(A93): cota inferior de la separacion real; un radio igual no prueba el mismo punto.
P1: si nuestro punto estuviera en otro lado, |d_mc - dist| creceria: se informa la distribucion por volcan y sensor.
    Control: con nuestro radio desde el VENT (pc_dist) en vez del centro, Tupungatito y Cordon Caulle (centro y vent a
    5 y 7,6 km) deben empeorar; si no empeoran, la medicion no ve el origen.
P2: filas sin distancia de tabla (solo OCR) se cuentan aparte, no como acierto."""
import csv, collections, statistics
from pathlib import Path
HERE = Path(__file__).resolve().parent
recs = [r for r in csv.DictReader(open(HERE/"d01_salida/records_2026-11-06_2026-12-05.csv", encoding="utf-8"))
        if r["escena_invalida"] == "False" and r["lab"] == "pos" and r["pub"] == "1"]
g = collections.defaultdict(list); gv = collections.defaultdict(list); sin = collections.Counter()
for r in recs:
    if not r["dist_ref_tabla"] or not r["d_mc"]:
        sin[(r["vol"], r["b"])] += 1; continue
    g[(r["vol"], r["b"])].append(abs(float(r["d_mc"]) - float(r["dist_ref_tabla"])))
    if r["pc_dist"]:
        gv[(r["vol"], r["b"])].append(abs(float(r["pc_dist"]) - float(r["dist_ref_tabla"])))
print("vol | sensor | n | mediana |d_mc-dist| | p90 | frac>2km | mediana con origen vent | sin distancia de tabla")
out = []
for k in sorted(set(g) | set(sin)):
    x = sorted(g.get(k, [])); v = sorted(gv.get(k, []))
    fila = [k[0], k[1], len(x), round(statistics.median(x), 2) if x else None,
            round(x[int(0.9*(len(x)-1))], 2) if x else None, round(sum(1 for e in x if e > 2)/len(x), 3) if x else None,
            round(statistics.median(v), 2) if v else None, sin.get(k, 0)]
    out.append(fila); print(*fila, sep=" | ")
casos = [(r["vol"], r["b"], r["dt"], r["d_mc"], r["dist_ref_tabla"], r["pc_dist"], r["disp"]) for r in recs
         if r["dist_ref_tabla"] and r["d_mc"] and abs(float(r["d_mc"]) - float(r["dist_ref_tabla"])) > 2]
print("casos con |d_mc - dist| > 2 km:", len(casos))
for c in casos: print("   ", c)
