# -*- coding: utf-8 -*-
"""Frente E S213: ¿«toda la historia publicada de los 11 Tier A es de la vía» (docs/MISSION.md l. 12-13 y ficha v1.25)?

Cuenta, por volcán y familia de sensor, los records de data/mirova_equivalent en main e956bd923 cuyo
`via_codigo_mirova` no es True, con su rango de fechas y cuántos traen vrp_mw > 0. Separa los 11 Tier A (radius_km 25
en volcanoes.yaml de la base) del resto.
Pregunta 1: si hubiera records K en la historia de los 11, ¿los veríamos? Sí, salvo que un record K traiga
via_codigo_mirova True (no se prueba aquí). Pregunta 2: control positivo: conteo_dia_y_via.py ya dio 518 + 1163 + 1162
records con la marca ausente en la carpeta entera; este script tiene que dar la misma suma.
"""
import io, json, os, subprocess, sys
from collections import defaultdict
import yaml
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
MAIN = "e956bd92364a2f460b7097304c1cad1003b9fc8d"
ENV = {**os.environ, "MSYS_NO_PATHCONV": "1"}


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True, encoding="utf-8", env=ENV).stdout


def familia(s):
    s = s or ""
    return "MODIS" if s.startswith("MODIS") else ("VIIRS750" if s.endswith("_750") else "VIIRS375")


vy = yaml.safe_load(git("show", f"{MAIN}:volcanoes.yaml"))
lista = vy["volcanoes"] if isinstance(vy, dict) and "volcanoes" in vy else vy
tier_a = set()
for v in lista:
    if v.get("radius_km") == 25:
        tier_a.add(v.get("name") or v.get("id"))
print("Tier A por radius_km 25:", sorted(tier_a))
agg = defaultdict(lambda: [0, "9999", "0000", 0])
suma = 0
for p in [p for p in git("ls-tree", "-r", "--name-only", MAIN, "data/mirova_equivalent").split("\n") if p.endswith(".json")]:
    d = json.loads(git("show", f"{MAIN}:{p}"))
    v = os.path.basename(p)[:-5]
    for r in d.get("records", []):
        if r.get("via_codigo_mirova") is True:
            continue
        suma += 1
        k = (v, familia(r.get("sensor")))
        a = agg[k]
        a[0] += 1
        t = r.get("datetime_utc", "")
        a[1] = min(a[1], t); a[2] = max(a[2], t)
        a[3] += 1 if (r.get("vrp_mw") or 0) > 0 else 0
print(f"records sin via_codigo_mirova True: {suma}")
for (v, f), (n, t0, t1, nal) in sorted(agg.items()):
    print(f"  {'TIER_A ' if v in tier_a else 'otro   '}{v:22s} {f:9s} n={n:5d} desde {t0} hasta {t1} con vrp_mw>0: {nal}")
