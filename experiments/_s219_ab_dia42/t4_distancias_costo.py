# -*- coding: utf-8 -*-
"""S219 A/B del día en los 42: distancia de cada alerta diurna al centro del volcán, y costo de las dos corridas.

POR QUÉ: t3 deja 15 de 17 alertas en SIN DATO; este script dice por qué (escena ausente o alerta fuera de la caja SWIR
de 10 km de semilado) midiendo la distancia de cada alerta al centro de volcanoes.yaml, y mide el costo real del
brazo B (minutos de runner y de pared de los jobs de reproceso) para compararlo con la estimación de S218.
Uso: python -I t4_distancias_costo.py <raiz_worktree>   (necesita gh con acceso al repo)
"""
import io
import json
import math
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import yaml

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
RAIZ = Path(sys.argv[1])
cat = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
J = json.loads(Path("juicio.json").read_text(encoding="utf-8"))


def km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(a))


print("== Distancia de cada alerta diurna de los 12 al centro del volcán (volcanoes.yaml)")
bandas = {"<=5 km": [], "5 a 7 km": [], ">7 km (disco de 3 km fuera de la caja de 10 km)": []}
for a in J["alertas"]:
    c = cat[a["volcan"]]
    d = km(float(c["lat"]), float(c["lon"]), a["lat"], a["lon"])
    hay_escena = bool(a["escenas"])
    print(f"{a['volcan']:17s} {a['sensor']:17s} {a['datetime_utc'][:16]} vrp={a['vrp_mw']:7.3f} dist={d:6.2f} km "
          f"escena_S2_en_fecha={'si' if hay_escena else 'no'} -> {a['etiqueta']}")
    k = "<=5 km" if d <= 5 else ("5 a 7 km" if d <= 7 else ">7 km (disco de 3 km fuera de la caja de 10 km)")
    bandas[k].append((a["etiqueta"], hay_escena))
for k, v in bandas.items():
    print(f"  {k}: {len(v)} alertas; etiquetas {sorted(set(e for e, _ in v))}; con escena S2 en fecha {sum(h for _, h in v)}")
sd = [a for a in J["alertas"] if a["etiqueta"] == "SIN DATO"]
sin_escena = sum(1 for a in sd if not a["escenas"])
print(f"SIN DATO: {len(sd)}; sin escena S2 en la fecha o la siguiente: {sin_escena}; con escena pero sin disco "
      f"limpio: {len(sd) - sin_escena}")

print("\n== Costo de las corridas (jobs de reproceso)")
total_min = 0.0
for run in ("48721652728", "48721672937"):
    jobs = json.loads(subprocess.run(["gh", "api", f"repos/MendozaVolcanic/VRP-chile/actions/runs/{run}/jobs?per_page=100"],
                                     capture_output=True, text=True, check=True).stdout)["jobs"]
    t = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))  # noqa: E731
    mins = [(t(j["completed_at"]) - t(j["started_at"])).total_seconds() / 60 for j in jobs if j["completed_at"]]
    rep = [(j["name"], (t(j["completed_at"]) - t(j["started_at"])).total_seconds() / 60, j["conclusion"]) for j in jobs]
    ini = min(t(j["started_at"]) for j in jobs)
    fin = max(t(j["completed_at"]) for j in jobs)
    print(f"run {run}: {len(jobs)} jobs, {sum(mins):.1f} minutos de runner, pared {(fin - ini).total_seconds() / 60:.1f} min, "
          f"conclusiones {sorted(set(c for _, _, c in rep))}")
    for n, m, c in rep:
        print(f"   {n[:60]:60s} {m:6.1f} min {c}")
    total_min += sum(mins)
print(f"TOTAL minutos de runner de las dos corridas: {total_min:.1f}")
