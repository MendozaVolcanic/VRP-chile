# -*- coding: utf-8 -*-
"""S220 día en los 42: costo real de las corridas (minutos de runner y de pared) y carga extrapolada de alertas.

POR QUÉ: el preregistro (sección 8) estimó unos 1.170 minutos de runner y 3,3 horas de pared con la tasa de S219;
este script mide lo real con la API de Actions, y da cuántas alertas diurnas por volcán y semana traería el día
(conjunto que decide, por estrato), que es lo que vería el tablero si se encendiera en los 42.
Uso: python -I t4_costo.py <run_reproc> <run_swir>   (cwd con juicio.json; necesita gh con acceso al repo)
"""
import io
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
t = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))  # noqa: E731
total = 0.0
for run in sys.argv[1:]:
    jobs = []
    pagina = 1
    while True:
        d = json.loads(subprocess.run(["gh", "api", f"repos/MendozaVolcanic/VRP-chile/actions/runs/{run}/jobs?per_page=100&page={pagina}"],
                                      capture_output=True, text=True, check=True).stdout)
        jobs += d["jobs"]
        if len(jobs) >= d["total_count"] or not d["jobs"]:
            break
        pagina += 1
    hechos = [j for j in jobs if j.get("completed_at") and j.get("started_at")]
    mins = [(t(j["completed_at"]) - t(j["started_at"])).total_seconds() / 60 for j in hechos]
    ini = min(t(j["started_at"]) for j in hechos)
    fin = max(t(j["completed_at"]) for j in hechos)
    print(f"run {run}: {len(jobs)} jobs, {sum(mins):.1f} minutos de runner, pared {(fin - ini).total_seconds() / 60:.1f} min, "
          f"conclusiones {dict(Counter(j['conclusion'] for j in jobs))}")
    reproc = [(j["name"], m) for j, m in zip(hechos, mins) if j["name"].startswith("reproc")]
    if reproc:
        print(f"   jobs de reproceso: {len(reproc)}, de {min(m for _, m in reproc):.1f} a {max(m for _, m in reproc):.1f} min")
    total += sum(mins)
print(f"TOTAL minutos de runner: {total:.1f}")

J = json.loads(Path("juicio.json").read_text(encoding="utf-8"))
dec = [a for a in J["alertas"] if not a["terra"]]
vs = 12 * 3 + 30   # volcán-semana del conjunto que decide (preregistro 2 y 3)
print(f"\n== Carga: alertas diurnas sin Terra por volcán-semana ({vs} volcán-semana)")
for e in ("CERCANA", "LEJANA"):
    n = sum(1 for a in dec if a["estrato"] == e)
    f = sum(1 for a in dec if a["estrato"] == e and a["etiqueta"] in ("FALSA", "CONF_OTRA"))
    print(f"   {e}: {n} alertas, {n / vs:.3f} por volcán-semana (en los 42: {42 * n / vs:.1f} por semana); "
          f"FALSA o CONF_OTRA {f} ({42 * f / vs:.1f} por semana en los 42)")
