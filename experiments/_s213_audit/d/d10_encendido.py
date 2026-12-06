# -*- coding: utf-8 -*-
"""Frente D, S213. Pendiente S179-2.6/5.5 (#981): ¿la fecha de encendido que las vigilancias deducen de los datos
(menor processed_utc de un record de la via con perfil de produccion o sin perfil, vigilancia_guardia_modis.py:134-161)
cae en el merge real despues de reescribir la historia? Vara: ADOPCION de scripts/comparacion_via_k.py:77
(MODIS 2026-11-02, VIIRS 2026-11-11) y la bitacora. Base e956bd923.
P1: si el reemplazo de la historia hubiera dejado perfil de produccion en records viejos, el minimo caeria antes de la
adopcion: lo veria. P2: se informa cuantos records entran al minimo; 0 seria SIN DATO."""
import collections, json, sys
from pathlib import Path
MAIN = Path(r"D:\vrp-trabajo\temporales\s213-audit\main"); sys.path.insert(0, str(MAIN)); sys.path.insert(0, str(MAIN/"scripts"))
import banco_paridad as bp
perf = collections.Counter(); mins = {}; n = collections.Counter(); minobs = {}
for vol in bp.VOLS:
    for r in json.load(open(rf"D:\vrp-trabajo\temporales\s213-audit\d\base\data\mirova_equivalent\{vol}.json", encoding="utf-8"))["records"]:
        b = bp.bucket(r.get("sensor")); p = (r.get("regimen") or {}).get("perfil")
        perf[(b, p, (r.get("regimen") or {}).get("origen"))] += 1
        if r.get("via_codigo_mirova") is True and p in (None, "mirova_equivalent") and r.get("processed_utc"):
            n[b] += 1
            if r["processed_utc"] < mins.get(b, ("9999", ""))[0]:
                mins[b] = (r["processed_utc"], f'{vol} {r.get("sensor")} {r.get("datetime_utc")}')
for k in sorted(perf, key=str): print("perfil", k, perf[k])
for b in mins: print("encendido deducido", b, mins[b], "n records que entran", n[b])
