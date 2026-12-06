# -*- coding: utf-8 -*-
"""Frente D, S213. Lectura de la corrida larga de d01 (2026-03-01 a 2026-12-05, base e956bd923) para los pendientes
heredados de mi eje. Vara: etiqueta de banco_paridad.etiquetar con D-9 SN; protegida = alerta de MIROVA de 1 MW o mas en
la pasada (lectura A, clase_mirova.UMBRAL_PROTEGIDA_MW) tomando el mayor VRP de las filas de alerta pareadas.

(a) Protegidas no publicadas por mes, sensor y volcan (filas 22 y 24 de la puerta; pérdidas aceptadas).
(b) D12: recall de alertas MODIS de Lascar con la via, por mes.
(c) R8FV-V202: alertas de MIROVA pareadas a un record anulado por reflejo (motivo_vacio sunglint) u otra escena
    invalida. El banco las saca del denominador: aqui se cuentan aparte, porque el operador ve 0 MW.
(d) Alertas de MIROVA sin record nuestro (alertas_sin_record), con detalle.
(e) Origen de la distancia (Tupungatito, Cordon Caulle): d14 sobre la ventana larga.

P1: (a) control positivo, el total de protegidas publicadas debe ser > 0 y la tasa por mes se imprime con su n;
    (c) se cuentan los records anulados por motivo, aunque no tengan alerta pareada.
P2: un mes sin filas de MIROVA (n_pos 0) sale como SIN DATO, no como recall 1.
Advertencia A119: la ventana pisa tramos con defectos de la referencia (OCR antes del 2026-06-13 sin distancia):
por eso se estratifica por mes y por fuente.
"""
import collections
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
I, F = "2026-03-01", "2026-12-05"
R = list(csv.DictReader(open(HERE / "d01_salida" / f"records_{I}_{F}.csv", encoding="utf-8")))
S = list(csv.DictReader(open(HERE / "d01_salida" / f"alertas_sin_record_{I}_{F}.csv", encoding="utf-8")))

def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None

val = [r for r in R if r["escena_invalida"] == "False"]
pos = [r for r in val if r["lab"] == "pos"]
prot = [r for r in pos if (f(r["ref_vrp_alerta_max"]) or 0) >= 1.0]
print(f"(a) pasadas pos {len(pos)}, protegidas {len(prot)}, protegidas publicadas {sum(r['pub']=='1' for r in prot)}")
m = collections.defaultdict(lambda: [0, 0])
for r in prot:
    m[(r["dt"][:7], r["b"])][0] += r["pub"] == "1"; m[(r["dt"][:7], r["b"])][1] += 1
for k in sorted(m):
    print("    ", k, "publicadas", m[k][0], "de", m[k][1])
perd = [r for r in prot if r["pub"] == "0"]
print("    protegidas NO publicadas:", len(perd))
with open(HERE / "d15_salida_protegidas_no_publicadas.csv", "w", newline="", encoding="utf-8") as fh:
    cols = ["vol", "b", "sensor", "dt", "dc", "pc_vrp", "pc_dist", "d_mc", "disp", "n_px", "producto", "ref_tipos",
            "ref_fuentes", "ref_vrp_alerta_max", "dist_ref_tabla", "motivo_vacio"]
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(perd)
for r in perd:
    print("     ", r["vol"], r["b"], r["dt"], "dc", r["dc"], "pc_vrp", r["pc_vrp"], "pc_dist", r["pc_dist"], "d_mc", r["d_mc"],
          "n_px", r["n_px"], "| MIROVA", r["ref_vrp_alerta_max"], "MW a", r["dist_ref_tabla"], r["ref_fuentes"], r["producto"])

print("(b) D12, Lascar MODIS alertas de MIROVA publicadas por mes (via):")
mm = collections.defaultdict(lambda: [0, 0, 0, 0])
for r in pos:
    if r["vol"] == "Lascar" and r["b"] == "MODIS":
        p = (f(r["ref_vrp_alerta_max"]) or 0) >= 1.0
        mm[r["dt"][:7]][0] += r["pub"] == "1"; mm[r["dt"][:7]][1] += 1
        mm[r["dt"][:7]][2] += p and r["pub"] == "1"; mm[r["dt"][:7]][3] += p
for k in sorted(mm):
    print("    ", k, "alertas publicadas", mm[k][0], "de", mm[k][1], "| protegidas", mm[k][2], "de", mm[k][3])

print("(c) records invalidos por motivo y si MIROVA alerto en esa pasada:")
c = collections.Counter()
for r in R:
    if r["escena_invalida"] == "True":
        al = "ALERTA" in (r["ref_tipos"] or "") and "SIN_GEOMETRIA" not in (r["ref_tipos"] or "")
        c[(r["b"], r["motivo_vacio"], "MIROVA_alerta" if al else "sin_alerta")] += 1
for k in sorted(c, key=str):
    print("    ", k, c[k])
for r in R:
    if r["escena_invalida"] == "True" and "ALERTA" in (r["ref_tipos"] or "") and "SIN_GEOMETRIA" not in (r["ref_tipos"] or ""):
        print("      ", r["vol"], r["b"], r["dt"], r["motivo_vacio"], "MIROVA", r["ref_vrp_alerta_max"], "MW", r["ref_tipos"])

print("(d) alertas de MIROVA sin record valido nuestro:", len(S))
pr = [s for s in S if (f(s["vrp_mw"]) or 0) >= 1.0]
print("    de ellas protegidas (fila con >= 1 MW):", len(pr))
for s in S:
    print("     ", s["vol"], s["b"], s["fecha_ref"], s["tipo"], s["source"], s["vrp_mw"], "MW", s["dist_km"], "km",
          "| record invalido a +-120 s:", s["record_escena_invalida"])
