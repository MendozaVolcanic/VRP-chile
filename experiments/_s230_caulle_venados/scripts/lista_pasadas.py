# -*- coding: utf-8 -*-
"""S230 Caulle, Los Venados (laboratorio): lista de pasadas nocturnas VIIRS 375 (NOAA-20 = VJ1, NOAA-21 = VJ2) de
Puyehue Cordón Caulle a leer en NODD, tomada de los records de la vía (data/mirova_equivalent/PuyehueCordonCaulle.json de
origin/main, copia en ../insumos). Adaptado de S225 (lista_pasadas.py de Villarrica). La hora del record es el inicio
del gránulo L1B de NASA, la misma que nombra los recortes L1B de S220 y S223. Centro: Las Sopas (comun.PT, el centro de
los recortes de S223); semi_km 17: el lector L1B de S223 guardaba el rectángulo del barrido que contiene el círculo de
12 × 1,42 = 17,0 km; aquí la caja de ±17 km por eje lo contiene.
Uso: python -I lista_pasadas.py <PuyehueCordonCaulle.json> <noche_ini> <noche_fin> <salida.json>"""
import json, sys, io, collections
from datetime import datetime, timedelta
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
d = json.load(open(sys.argv[1], encoding="utf-8"))
ini, fin, sal = sys.argv[2], sys.argv[3], sys.argv[4]
CENTRO = [-40.495410, -72.160323]
SAT = {"VIIRS_NOAA20": "VJ1", "VIIRS_NOAA21": "VJ2"}
def noche(t):
    return (datetime.strptime(t[:16].replace(" ", "T"), "%Y-%m-%dT%H:%M") - timedelta(hours=12)).date().isoformat()
L, vistos = [], set()
for r in d["records"]:
    if r["sensor"] not in SAT or not 0 <= int(r["datetime_utc"][11:13]) <= 11:
        continue
    n = noche(r["datetime_utc"])
    if not ini <= n <= fin:
        continue
    t = r["datetime_utc"][:16].replace(" ", "T")
    idn = f"{SAT[r['sensor']]}_{t[:13]}{t[14:16]}"
    if idn in vistos:
        continue
    vistos.add(idn)
    L.append({"id": idn, "sat": SAT[r["sensor"]], "t": t, "centro": CENTRO, "semi_km": 17.0, "noche": n})
L.sort(key=lambda x: x["id"])
json.dump(L, open(sal, "w", encoding="utf-8"), indent=0)
noches = [(datetime.fromisoformat(ini) + timedelta(days=i)).date().isoformat()
          for i in range((datetime.fromisoformat(fin) - datetime.fromisoformat(ini)).days + 1)]
por = collections.Counter(x["noche"] for x in L)
print(f"{len(L)} pasadas en {len(noches)} noches ({ini} a {fin}); por satélite {collections.Counter(x['sat'] for x in L)}")
print(f"noches sin ninguna pasada en los records: {[n for n in noches if not por[n]]}")
