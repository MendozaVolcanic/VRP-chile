# -*- coding: utf-8 -*-
"""VD 608: diferencia de radio del foco contra MIROVA (d_mc nuestro desde el centro de MIROVA menos la Distancia_km de la TABLA de MIROVA)
por volcan y sensor. Control: mismo calculo en los demas volcanes MODIS y en VIIRS de NdC (si todos dieran 1,7 km, seria sesgo global
de definicion y no de NdC). La cuantizacion de MODIS (pixel ~1 km nadir, hasta ~2 km+ en el borde) se declara con el cenital.
Uso: vd_608.py RECORDS_CSV"""
import sys, csv, statistics as st, collections
rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
def datos(vol=None, b=None, ini="0000"):
    out = []
    for r in rows:
        if r["lab"] != "pos" or not r["dist_ref_tabla"] or r["d_mc"] == "" or r["dt"][:10] < ini:
            continue
        if (vol is None or r["vol"] == vol) and (b is None or r["b"] == b):
            out.append((float(r["d_mc"]) - float(r["dist_ref_tabla"]), r))
    return out
def linea(nombre, d):
    if not d:
        print(f"{nombre:34s} n=0"); return
    v = [x for x, _ in d]
    print(f"{nombre:34s} n={len(v):4d} mediana(d_mc - tabla)={st.median(v):+6.2f} km | mediana |dif|={st.median([abs(x) for x in v]):5.2f} | p10..p90 = {sorted(v)[int(0.1*len(v))]:+.2f}..{sorted(v)[int(0.9*len(v))-1 if len(v)>1 else 0]:+.2f} | |dif|<=2km: {sum(1 for x in v if abs(x)<=2)}/{len(v)}")
print("== por volcan, MODIS, ventana completa de la entrada")
for vol in ["NevadosDeChillan", "Lascar", "Isluga", "Llaima", "Villarrica", "Copahue", "Lastarria", "Tupungatito", "PlanchonPeteroa", "PuyehueCordonCaulle", "Chaiten"]:
    linea(vol + " MODIS", datos(vol, "MODIS"))
print("== NdC por sensor")
for b in ("MODIS", "VIIRS375", "VIIRS750"):
    linea("NdC " + b, datos("NevadosDeChillan", b))
print("== NdC MODIS por satelite")
for s in ("MODIS_TERRA", "MODIS_AQUA"):
    linea("NdC " + s, [(x, r) for x, r in datos("NevadosDeChillan", "MODIS") if r["sensor"] == s])
print("== NdC MODIS desde 2026-11-02 (la via rige en MODIS desde el 2026-11-02 17:18) y antes")
linea("NdC MODIS >=2026-11-02", datos("NevadosDeChillan", "MODIS", "2026-11-02"))
linea("NdC MODIS <2026-11-02", [(x, r) for x, r in datos("NevadosDeChillan", "MODIS") if r["dt"][:10] < "2026-11-02"])
print("== todas MODIS (11 volcanes)"); linea("MODIS todos", datos(None, "MODIS"))
print("== NdC MODIS: signo y detalle de las ultimas 12")
for x, r in sorted(datos("NevadosDeChillan", "MODIS"), key=lambda z: z[1]["dt"])[-12:]:
    print(f'  {r["dt"]} {r["sensor"]:12s} d_mc={r["d_mc"]:>6s} tabla={r["dist_ref_tabla"]:>5s} dif={x:+5.2f} perfil={r["perfil"]}')
