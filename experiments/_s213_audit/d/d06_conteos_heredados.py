# -*- coding: utf-8 -*-
"""Frente D, S213. Conteos sobre los JSON de la base (e956bd923, 11 volcanes del NRT, toda la historia) para los
pendientes heredados de la puerta de entrada.

(1) F8-107/F3-102: records sin angulo solar (solar_zenith_deg None). La vía los trata como dia con reflejo.
(2) R5FCD-101: pares de records del mismo volcan y sensor (bucket) a 120 s o menos (el pareo con MIROVA usa 120 s).
(3) R8FV-V202: records anulados por reflejo (diag_codigo_mirova.motivo_vacio) y motivos existentes.
(4) Composicion NRT/Standard por mes y sensor (para separar NRT de Standard en las comparaciones).

P1 de cada conteo: (1) se cuenta tambien solar_zenith_deg presente, el total debe dar el numero de records;
(2) control positivo: el mismo conteo a 600 s debe dar > 0 (granulos consecutivos de 6 min existen);
(3) se listan todos los motivos, no solo el de reflejo: un motivo nuevo no queda escondido.
P2: un volcan sin records da 0 en todo y se informa su total.
"""
import collections
import json
import sys
from datetime import datetime
from pathlib import Path

MAIN = Path(r"D:\vrp-trabajo\temporales\s213-audit\main")
DATA = Path(r"D:\vrp-trabajo\temporales\s213-audit\d\base\data\mirova_equivalent")
sys.path.insert(0, str(MAIN)); sys.path.insert(0, str(MAIN / "scripts"))
import banco_paridad as bp  # noqa: E402

tot = collections.Counter()
sin_sol = []
motivos = collections.Counter()
prod = collections.Counter()
pares = {120: 0, 600: 0}
ejemplos120 = []
for vol in bp.VOLS:
    d = json.load(open(DATA / f"{vol}.json", encoding="utf-8"))
    por_b = collections.defaultdict(list)
    for r in d["records"]:
        b = bp.bucket(r.get("sensor"))
        tot[vol] += 1
        if r.get("solar_zenith_deg") is None:
            sin_sol.append((vol, r.get("sensor"), r.get("datetime_utc"), r.get("product_version"),
                            (r.get("diag_codigo_mirova") or {}).get("motivo_vacio"), r.get("vrp_mw")))
        m = (r.get("diag_codigo_mirova") or {}).get("motivo_vacio")
        if r.get("via_codigo_mirova"):
            motivos[(b, m)] += 1
        prod[(r.get("datetime_utc", "")[:7], b, r.get("product_version"))] += 1
        try:
            por_b[b].append((datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M"), r.get("sensor")))
        except (KeyError, ValueError):
            pass
    for b, l in por_b.items():
        l.sort()
        for (t1, s1), (t2, s2) in zip(l, l[1:]):
            dt = (t2 - t1).total_seconds()
            for k in pares:
                if dt <= k:
                    pares[k] += 1
                    if k == 120 and len(ejemplos120) < 10:
                        ejemplos120.append((vol, b, str(t1), s1, str(t2), s2))
print("records por volcan:", dict(tot), "total", sum(tot.values()))
print("(1) sin angulo solar:", len(sin_sol))
for x in sin_sol[:20]:
    print("    ", x)
print("(2) pares consecutivos mismo volcan y bucket a <=120 s:", pares[120], "| a <=600 s (control):", pares[600])
for e in ejemplos120:
    print("    ", e)
print("(3) motivo_vacio en records de la via, por bucket:")
for k in sorted(motivos, key=str):
    print("    ", k, motivos[k])
print("(4) producto por mes y bucket (desde 2026-09):")
for k in sorted(prod):
    if k[0] >= "2026-09":
        print("    ", k, prod[k])
