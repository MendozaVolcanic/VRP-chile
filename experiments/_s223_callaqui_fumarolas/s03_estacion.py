# -*- coding: utf-8 -*-
"""S223 Callaqui, paso 3 (EXPLORATORIO, no estaba en el preregistro): ¿las detecciones de la cumbre se juntan en
verano más de lo que explica el número de noches válidas de verano?

POR QUÉ: 6 de las 8 detecciones a <= 1 km de la fumarola caen entre diciembre y enero. Si es porque en verano hay más
noches despejadas, la tasa por noche válida no cambia; si la tasa sube en verano, hay un factor estacional (cumbre sin
nieve, roca expuesta) que la posición sola no separa de la fumarola.
Noche válida V375: record VIIRS 375 nocturno (dayflag 0) con diag_codigo_mirova.motivo_vacio None, una por fecha.
OJO (hallazgo H5 del verificador): «noche válida» aquí es «hubo una pasada procesable», no «cielo despejado» (las
667 fechas con record nocturno son todas válidas), así que el denominador no corrige por nubosidad. Y las detecciones
no son independientes: se agregan también por episodio (noches a 15 días o menos de la anterior = mismo episodio).
Salida: salidas/s03_salida.txt
"""
import csv, io, json, os, sys
from datetime import datetime, timedelta
from scipy.stats import fisher_exact

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
BASE = os.path.dirname(os.path.abspath(__file__))
DAT = os.path.join(BASE, "datos"); OUT = os.path.join(BASE, "salidas")
VERANO = {12, 1, 2, 3}


def noche(s):
    return (datetime.strptime(s[:16], "%Y-%m-%d %H:%M") - timedelta(hours=12)).date()


validas = set(); vistos = set()
for fuente in ("historia_34", "sombra_34"):
    for r in json.load(open(os.path.join(DAT, f"{fuente}_Callaqui.json"), encoding="utf-8"))["records"]:
        k = (r["sensor"], r["datetime_utc"][:16])
        if k in vistos:
            continue
        vistos.add(k)
        s = r["sensor"]
        if s.startswith("MODIS") or s.endswith("_750"):
            continue
        d = r.get("diag_codigo_mirova") or {}
        if d.get("dayflag") == 0 and d.get("motivo_vacio") is None:
            validas.add(noche(r["datetime_utc"]))
det = set()
for r in csv.DictReader(open(os.path.join(OUT, "pasadas_callaqui.csv"), encoding="utf-8")):
    if r["publicada"] == "1" and r["dayflag"] == "0" and r["familia"] == "V375" and float(r["dF_km"]) <= 1.0:
        det.add(noche(r["datetime_utc"]))
vv = sum(1 for n in validas if n.month in VERANO); vr = len(validas) - vv
dv = sum(1 for n in det if n.month in VERANO); dr = len(det) - dv
odds, p = fisher_exact([[dv, vv - dv], [dr, vr - dr]])
L = [f"noches válidas V375: {len(validas)} (dic-mar {vv}, abr-nov {vr}); rango {min(validas)} a {max(validas)}",
     f"noches con detección V375 a <= 1 km de F: {len(det)} (dic-mar {dv}, abr-nov {dr})",
     f"tasa dic-mar {dv/vv:.4f}, abr-nov {dr/vr:.4f}; Fisher dos colas p = {p:.4f}, odds {odds:.2f}",
     "noches con detección: " + ", ".join(str(n) for n in sorted(det))]
eps = []
for n in sorted(det):
    if eps and (n - eps[-1][-1]).days <= 15:
        eps[-1].append(n)
    else:
        eps.append([n])
ev = sum(1 for e in eps if e[0].month in VERANO); er = len(eps) - ev
o2, p2 = fisher_exact([[ev, vv - ev], [er, vr - er]])
L.append(f"episodios (<= 15 días entre noches): {len(eps)} (dic-mar {ev}, abr-nov {er}); Fisher dos colas p = {p2:.4f}, odds {o2:.2f}")
txt = "\n".join(L); open(os.path.join(OUT, "s03_salida.txt"), "w", encoding="utf-8").write(txt + "\n"); print(txt)
