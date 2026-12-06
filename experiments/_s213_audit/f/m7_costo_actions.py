"""M7 (auditoría S213, frente F): costo en Actions de la sombra diaria, medido en dos corridas reales, y proyección.

Insumo: `gh run view <id> --json jobs` de la corrida programada 47569992850 (2026-12-05, 32 volcanes) y la despachada
47611113142 (2026-12-06, 42 volcanes), guardadas en D:/vrp-trabajo/temporales/s213-audit/f/run_<id>.json.
Pregunta 1: si el costo creciera de golpe, ¿se vería? Sí: minutos por trabajo y pared salen por corrida. Pregunta 2:
instrumento muerto = 0 trabajos leídos; se imprime la cuenta. Proyección: lineal en el número de volcanes (minutos por
trabajo de la mediana medida) y pared = ceil(N/8) tandas por la duración media; es ESTIMACION, no medida.
"""
import io, json, math, statistics, sys
from datetime import datetime
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
t = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
for rid in ("47569992850", "47611113142"):
    d = json.load(open(f"D:/vrp-trabajo/temporales/s213-audit/f/run_{rid}.json", encoding="utf-8"))
    js = [j for j in d["jobs"] if j.get("startedAt") and j.get("completedAt")]
    dur = [(t(j["completedAt"]) - t(j["startedAt"])).total_seconds() / 60 for j in js]
    fact = sum(math.ceil(x) for x in dur)
    pared = (max(t(j["completedAt"]) for j in js) - min(t(j["startedAt"]) for j in js)).total_seconds() / 60
    print(f"corrida {rid} ({d['event']}, {d['createdAt']}): {len(js)} trabajos; suma {sum(dur):.0f} min; "
          f"redondeado por trabajo {fact} min; mediana {statistics.median(dur):.1f}; máx {max(dur):.1f}; pared {pared:.1f} min")
    med = statistics.mean(dur)
for n in (42, 52, 77, 87):
    print(f"proyección {n} volcanes: ~{n * med:.0f} min de runner al día; pared ~{math.ceil(n / 8) * med:.0f} min "
          f"con max-parallel 8 (ESTIMACION)")
