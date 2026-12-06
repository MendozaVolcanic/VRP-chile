# -*- coding: utf-8 -*-
"""Frente D, S213. Origen de la distancia: nosotros clasificamos cráter/lejano desde el vent (pc_dist, ancla de
deteccion); MIROVA desde el centro de su grilla (d_mc mide nuestro punto desde ese centro). En Tupungatito y Cordon
Caulle los dos puntos estan a ~5 y ~7,6 km. Cuenta pasadas que cambian de lado del limite segun el origen.
Uso: python d14_origen_radio.py <records.csv>   (salida de d01). Limite = inner_radius_km del tablero (banco).
P1: control positivo, el caso Tupungatito 2026-11-17 06:36 (MIROVA FALSO_POSITIVO a 8,05 km; nuestro punto a 7,887 km
del centro y 4,659 km del vent) debe salir como «publica, fuera del limite de MIROVA» si cae en la ventana.
P2: records sin punto final (d_mc vacio) se cuentan aparte."""
import csv, collections, sys
from pathlib import Path
MAIN = Path(r"D:\vrp-trabajo\temporales\s213-audit\main"); sys.path.insert(0, str(MAIN)); sys.path.insert(0, str(MAIN/"scripts"))
import banco_paridad as bp
inner = bp.inner_desde_html()
R = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
c = collections.Counter(); ej = []
for r in R:
    if r["escena_invalida"] != "False" or not r["pc_vrp"] or float(r["pc_vrp"] or 0) <= 0: continue
    if not r["d_mc"]: c[(r["vol"], "sin_d_mc")] += 1; continue
    lim = inner[r["vol"]]; dentro_mirova = float(r["d_mc"]) <= lim
    clave = (r["vol"], r["b"], "publica" if r["pub"] == "1" else "no_publica", "dentro_lim_MIROVA" if dentro_mirova else "FUERA_lim_MIROVA")
    c[clave] += 1
    if (r["pub"] == "1") != dentro_mirova:
        ej.append((r["vol"], r["b"], r["dt"], "pub", r["pub"], "dc", r["dc"], "pc_dist", r["pc_dist"], "d_mc", r["d_mc"], "lim", lim,
                   "lab", r["lab"], "ref", r["ref_tipos"], "dist_tabla", r["dist_ref_tabla"], "disp", r["disp"]))
print("limites (inner_radius_km del tablero):", inner)
for k in sorted(c, key=str): print(k, c[k])
print("discrepancias publica != dentro del limite medido desde el centro de MIROVA:", len(ej))
for e in ej: print("  ", e)
