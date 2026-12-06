# -*- coding: utf-8 -*-
"""VD 605/609: protegidas (alerta de MIROVA >= 1 MW, lectura A, tipo ALERTA, fila con VRP recalculado) no publicadas.
Entrada: records_largo.csv y su _refmirova.csv (de vd_banco.py). Une cada record `pos` con pub=0 a las filas de alerta a +-120 s.
P1: control positivo = las protegidas PUBLICADAS (pub=1) con el mismo codigo salen en el denominador; si el cruce no pareara, 0.
Denominador: protegidas (pasada con fila ALERTA >= 1 MW) que tienen record nuestro; ventana = la de las entradas."""
import sys, csv, collections
from datetime import datetime, timedelta
rc = sys.argv[1]; rr = rc.replace(".csv", "_refmirova.csv")
rows = list(csv.DictReader(open(rc, encoding="utf-8")))
ref = list(csv.DictReader(open(rr, encoding="utf-8")))
idx = collections.defaultdict(list)
for f in ref:
    idx[(f["vol"], f["bucket"])].append((datetime.strptime(f["fecha_utc"][:19], "%Y-%m-%d %H:%M:%S"), f))
prot = []
for r in rows:
    if r["lab"] != "pos":
        continue
    t = datetime.strptime(r["dt"], "%Y-%m-%d %H:%M")
    fs = [f for (tt, f) in idx[(r["vol"], r["b"])] if abs((tt - t).total_seconds()) <= 120 and f["tipo"].startswith("ALERTA")]
    mx = max([float(f["vrp_mw"]) for f in fs if f["vrp_mw"] not in ("", "None")] + [0])
    if mx >= 1.0:
        prot.append((r, fs, mx))
pub = [p for p in prot if p[0]["pub"] == "1"]; nopub = [p for p in prot if p[0]["pub"] == "0"]
print(f"entrada {rc}: pos {sum(1 for r in rows if r['lab']=='pos')} | protegidas (>=1 MW) {len(prot)} | publicadas {len(pub)} | NO publicadas {len(nopub)}")
for r, fs, mx in sorted(nopub, key=lambda p: p[0]["dt"]):
    srcs = sorted({f["source"] for f in fs}); dist = [f["dist_km"] for f in fs]
    print(f'{r["dt"]} {r["vol"]:20s} {r["sensor"]:17s} mirova_max={mx:7.2f} src={"+".join(srcs):8s} dist_km={"/".join(dist)} | nosotros: disp={r["disp"]} dc={r["dc"] or "-"} pc_vrp={r["pc_vrp"] or "-"} d_mc={r["d_mc"] or "-"} perfil={r["perfil"]}')
c = collections.Counter(("solo_OCR" if {f["source"] for f in fs} == {"OCR"} else "CONS" if "CONS" in {f["source"] for f in fs} else "otro") for r, fs, mx in nopub)
print("NO publicadas por fuente:", dict(c))
