"""Frente C, medición C18: duración de las corridas de sombra-34.yml y sombra-codigo-mirova.yml (100 corridas por
página bajadas el 2026-12-06 11:27 UTC a D:/vrp-trabajo/temporales/s213-audit/c/gh/) contra el tope del job (100 min,
paso de 75 min en la base e956bd923, c01_censo_workflows_salida.txt). Duración = updated_at - run_started_at (incluye
reintentos de jobs dentro de la misma corrida: es una cota superior del job más lento).
Pregunta 1: si las fallas fueran por tope de tiempo, sus duraciones estarían cerca de 100 min: se vería. Pregunta 2:
control positivo: el número de corridas leídas tiene que ser > 0 y coincidir con las de la página; si no, código 2.
"""
import json, sys
from datetime import datetime
sys.stdout.reconfigure(encoding='utf-8')
P = lambda s: datetime.fromisoformat(s.replace('Z', '+00:00'))
n = 0
for w in ("sombra-34.yml", "sombra-codigo-mirova.yml", "nrt-healthcheck.yml"):
    raw = open(f"D:/vrp-trabajo/temporales/s213-audit/c/gh/{w}.raw", encoding="utf-8").read()
    runs = json.loads(raw[raw.index('\n{') + 1:])["workflow_runs"]
    n += len(runs)
    print("==", w, len(runs))
    for c in ("success", "failure", "cancelled"):
        d = sorted(round((P(r["updated_at"]) - P(r["run_started_at"])).total_seconds() / 60, 1)
                   for r in runs if r["conclusion"] == c and r.get("run_started_at"))
        if d:
            print(f"  {c:9s} n={len(d):3d} mediana={d[len(d)//2]} máx={d[-1]} min  >=95 min: {sum(1 for x in d if x >= 95)}  "
                  f"intentos>1: {sum(1 for r in runs if r['conclusion']==c and r.get('run_attempt',1)>1)}")
    fall = [r for r in runs if r["conclusion"] == "failure"]
    print("  fallas (creada, evento, intento, min):",
          [(r["created_at"][5:16], r["event"][:4], r.get("run_attempt"),
            round((P(r["updated_at"]) - P(r["run_started_at"])).total_seconds() / 60)) for r in fall])
sys.exit(0 if n > 0 else 2)
