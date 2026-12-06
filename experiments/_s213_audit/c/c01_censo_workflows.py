"""Frente C (vencimientos), medición C01: censo de los workflows de main en la base e956bd923.

Pregunta 1 (si lo medido estuviera roto, ¿se vería?): el censo lee los YAML con yaml.safe_load y cuenta
disparadores, crons, timeouts, concurrencia, runners y acciones con su versión. Si un YAML no parsea, sale
en la columna ERROR (no se calla). Pregunta 2 (instrumento muerto): el control positivo exige que nrt.yml
aparezca con cron y con EARTHDATA_TOKEN; si no aparece, el script termina con código 2.
Ventana: la instantánea de main en D:\\vrp-trabajo\\temporales\\s213-audit\\main (commit e956bd923).
"""
import io
import json
import os
import re
import sys

import yaml

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
RAIZ = sys.argv[1] if len(sys.argv) > 1 else r"D:\vrp-trabajo\temporales\s213-audit\main"
WF = os.path.join(RAIZ, ".github", "workflows")
filas = []
for nombre in sorted(os.listdir(WF)):
    if not nombre.endswith((".yml", ".yaml")):
        continue
    ruta = os.path.join(WF, nombre)
    texto = open(ruta, encoding="utf-8").read()
    f = {"archivo": nombre}
    try:
        d = yaml.safe_load(texto)
    except Exception as e:  # noqa: BLE001
        f["ERROR"] = repr(e)[:200]
        filas.append(f)
        continue
    on = d.get("on", d.get(True))  # Norway Problem: on sin comillas es True
    f["on_sin_comillas"] = ("on" not in d) and (True in d)
    if isinstance(on, str):
        on = {on: None}
    elif isinstance(on, list):
        on = {k: None for k in on}
    on = on or {}
    f["disparadores"] = sorted(str(k) for k in on)
    f["crons"] = [c.get("cron") for c in (on.get("schedule") or [])]
    f["concurrency_wf"] = d.get("concurrency")
    jobs = d.get("jobs") or {}
    f["jobs"] = {}
    for jn, j in jobs.items():
        if not isinstance(j, dict):
            continue
        pasos = j.get("steps") or []
        tmo_pasos = [p.get("timeout-minutes") for p in pasos if isinstance(p, dict) and p.get("timeout-minutes")]
        f["jobs"][jn] = {
            "runs_on": j.get("runs-on"),
            "timeout": j.get("timeout-minutes"),
            "timeout_pasos": tmo_pasos,
            "concurrency": j.get("concurrency"),
            "max_parallel": ((j.get("strategy") or {}).get("max-parallel")),
        }
    f["acciones"] = sorted(set(re.findall(r"uses:\s*([\w./-]+@[\w.-]+)", texto)))
    f["secrets"] = sorted(set(re.findall(r"secrets\.(\w+)", texto)))
    f["hace_push"] = bool(re.search(r"git push", texto))
    f["usa_par_vencido"] = "EARTHDATA_USERNAME" in texto
    filas.append(f)

json.dump(filas, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "c01_censo_workflows.json"), "w",
                      encoding="utf-8"), ensure_ascii=False, indent=1, default=str)

nrt = [f for f in filas if f["archivo"] == "nrt.yml"]
if not nrt or not nrt[0].get("crons") or "EARTHDATA_TOKEN" not in nrt[0].get("secrets", []):
    print("CONTROL POSITIVO FALLIDO: nrt.yml sin cron o sin EARTHDATA_TOKEN")
    sys.exit(2)
print(f"workflows: {len(filas)}  con error de YAML: {sum(1 for f in filas if 'ERROR' in f)}")
print(f"con schedule: {sum(1 for f in filas if f.get('crons'))}")
print(f"on sin comillas (Norway): {[f['archivo'] for f in filas if f.get('on_sin_comillas')]}")
print("\n== crons")
for f in filas:
    if f.get("crons"):
        tm = {k: (v['timeout'], v['timeout_pasos'], v['runs_on']) for k, v in f['jobs'].items()}
        print(f"{f['archivo']}: {f['crons']} conc={f['concurrency_wf']} push={f['hace_push']} jobs={tm}")
print("\n== acciones (versión) y cuántos workflows las usan")
from collections import Counter  # noqa: E402
c = Counter(a for f in filas for a in f.get("acciones", []))
for a, n in sorted(c.items()):
    print(f"{n:3d} {a}")
print("\n== runners")
c = Counter(str(v["runs_on"]) for f in filas for v in f.get("jobs", {}).values())
for a, n in sorted(c.items()):
    print(f"{n:3d} {a}")
print("\n== jobs sin timeout-minutes (default de GitHub: 360 min)")
for f in filas:
    for jn, v in f.get("jobs", {}).items():
        if v["timeout"] is None:
            print(f"  {f['archivo']}::{jn} crons={f.get('crons')}")
print("\n== workflows que pasan el par usuario/clave vencido")
print([f["archivo"] for f in filas if f.get("usa_par_vencido")])
