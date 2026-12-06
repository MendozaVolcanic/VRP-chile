# -*- coding: utf-8 -*-
"""Frente B, S213: dos afirmaciones de la documentación contra los JSON publicados de los 11 Tier A en e956bd923.

(1) CLAUDE.md «Misión vinculante»: «Producción: vía «código MIROVA» en los tres sensores ... también en la historia de
    los 11 Tier A desde 2025-02-15». Efectivo: fracción de records con via_codigo_mirova True desde 2025-02-15, por
    sensor, y las fechas de los records que no la tienen.
(2) Ficha SDA (Artefactos solares, nota S201) y CLAUDE.md «MIR sólo nocturno»: VIIRS sólo de noche; MODIS también de
    día desde la v1.71 (2026-11-22). Efectivo: records con diag_codigo_mirova.dayflag == 1 por familia de sensor.
    Nota: dayflag es el del .m (cenit solar), leído del propio record.

Pregunta 1: si la historia no estuviera con la vía, ¿se vería? Sí: via_codigo_mirova False o ausente cuenta aparte.
Pregunta 2: si el lector estuviera muerto, ¿se vería distinto? Sí: imprime records leídos por volcán (0 = SIN DATO).
Denominador: todos los records de data/mirova_equivalent/<volcán>.json en e956bd923 con datetime_utc >= 2025-02-15.

USO: python 05_historia_via_y_dia.py
"""
import io
import json
import subprocess
import sys
from collections import Counter, defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
TIER_A = ["Lascar", "PuyehueCordonCaulle", "Lastarria", "Isluga", "Tupungatito", "PlanchonPeteroa", "Chaiten",
          "Villarrica", "NevadosDeChillan", "Llaima", "Copahue"]


def familia(s):
    s = s or ""
    if s.startswith("MODIS"):
        return "MODIS"
    if s.endswith("_750"):
        return "V750"
    if s.startswith("VIIRS"):
        return "V375"
    return "otro:" + s


tot = Counter()
via = Counter()
no_via_fechas = defaultdict(list)
dia = Counter()
dia_ej = defaultdict(list)
for v in TIER_A:
    raw = subprocess.run(["git", "-C", REPO, "show", f"e956bd923:data/mirova_equivalent/{v}.json"],
                         capture_output=True).stdout
    try:
        recs = json.loads(raw.decode("utf-8"))["records"]
    except Exception as e:
        print(v, "SIN DATO", e)
        continue
    n = 0
    for r in recs:
        dt = str(r.get("datetime_utc", ""))
        if dt < "2025-02-15":
            continue
        n += 1
        f = familia(r.get("sensor"))
        tot[f] += 1
        if r.get("via_codigo_mirova") is True:
            via[f] += 1
        else:
            no_via_fechas[f].append(dt[:10])
        dc = r.get("diag_codigo_mirova") or {}
        if dc.get("dayflag") == 1:
            dia[f] += 1
            if len(dia_ej[f]) < 3:
                dia_ej[f].append(f"{v} {dt}")
    print(f"{v}: {n} records desde 2025-02-15")
print()
for f in sorted(tot):
    fe = sorted(no_via_fechas[f])
    print(f"{f}: total={tot[f]} via={via[f]} sin_via={tot[f]-via[f]}"
          + (f" (sin vía de {fe[0]} a {fe[-1]}; días distintos={len(set(fe))})" if fe else "")
          + f" | dayflag=1: {dia[f]} ej={dia_ej[f]}")
