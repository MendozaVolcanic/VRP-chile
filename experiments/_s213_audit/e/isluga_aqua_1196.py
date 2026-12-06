# -*- coding: utf-8 -*-
"""Frente E S213: el cierre «#1196 FALSA ALARMA: Aqua no tomó a Isluga de noche desde el 2-dic» (bloque S213 l. 20).

Si fuera verdad, producción (la vía) tampoco tendría records MODIS nocturnos de Isluga después del 2026-12-02. Si
producción sí los tiene y la guardia K no, la guardia está ciega de verdad y el cierre es falso.
Cuenta, en main e956bd923, los records MODIS de Isluga por noche UTC (solar_zenith > 90 o dayflag 0) del 2026-11-26 al
2026-12-06 en data/mirova_equivalent/Isluga.json (producción) y data/guardia_k_modis/Isluga.json (guardia).
Pregunta 1: si la guardia estuviera ciega con producción viendo, ¿lo veríamos? Sí: días con producción y sin guardia.
Pregunta 2: control positivo: antes del 2-dic ambos tienen que tener noches (si la guardia no tiene ninguna noche en
todo el tramo, el archivo o la lectura están mal y el resultado no vale). Denominador: pasadas Aqua y Terra por día.
"""
import io, json, os, subprocess, sys
from collections import defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
MAIN = "e956bd92364a2f460b7097304c1cad1003b9fc8d"
ENV = {**os.environ, "MSYS_NO_PATHCONV": "1"}


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True, encoding="utf-8", env=ENV).stdout


def noche(r):
    s = r.get("solar_zenith_deg")
    if s is not None:
        return s > 90
    return ((r.get("diag_codigo_mirova") or {}).get("dayflag")) == 0


tabla = defaultdict(lambda: defaultdict(list))
for nombre, ruta in (("produccion", "data/mirova_equivalent/Isluga.json"), ("guardia_k", "data/guardia_k_modis/Isluga.json")):
    txt = git("show", f"{MAIN}:{ruta}")
    if not txt:
        print(f"{ruta}: NO EXISTE en la base"); continue
    for r in json.loads(txt).get("records", []):
        if not (r.get("sensor") or "").startswith("MODIS"):
            continue
        t = r.get("datetime_utc", "")
        if "2026-11-26" <= t[:10] <= "2026-12-06" and noche(r):
            tabla[t[:10]][nombre].append(f"{t[11:16]} {r.get('sensor')[6:]} {r.get('product_version')} vrp={r.get('vrp_mw')}")
for dia in sorted(tabla):
    print(dia)
    for nombre in ("produccion", "guardia_k"):
        print(f"   {nombre:10s}: {tabla[dia].get(nombre, [])}")
