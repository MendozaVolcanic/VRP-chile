"""VF F-803: hora de arranque real de las corridas 'schedule' de sombra-34.yml (cron nominal '7 13 * * *' = 13:07 UTC).
Fuente: 1 llamada a la API (actions/workflows/404660420/runs?event=schedule&per_page=50), cruda en
D:/vrp-trabajo/temporales/s213-audit/vf/sombra34_runs_schedule_raw.txt (cabecera Date: 2026-12-06 12:57:43 GMT).
P1: si el disparador estuviera muy atrasado, la mediana de run_started_at saldria lejos de 13:07; con control: created_at vs started.
P2: si la API no devolviera runs, n=0 (se imprime). Denominador: runs event=schedule devueltos (hasta 50); ventana: la del listado.
Compara la hora de arranque con 13:07 (nominal) y con la hora a la que terminaron (updated_at)."""
import json, sys, statistics as st
from datetime import datetime, timezone
sys.stdout.reconfigure(encoding="utf-8")
raw = open("D:/vrp-trabajo/temporales/s213-audit/vf/sombra34_runs_schedule_raw.txt", encoding="utf-8").read()
d = json.loads(raw[raw.index("\n{"):])
runs = d["workflow_runs"]
u = lambda t: datetime.fromisoformat(t.replace("Z", "+00:00"))
print("total_count (API):", d["total_count"], "devueltos:", len(runs))
print("dia  created  run_started  updated  conclusion  atraso_h_vs_13:07  dur_min")
at = []; hs = []
for r in sorted(runs, key=lambda r: r["created_at"]):
    c, s, e = u(r["created_at"]), u(r["run_started_at"]), u(r["updated_at"])
    nominal = c.replace(hour=13, minute=7, second=0)
    a = (s - nominal).total_seconds() / 3600
    at.append(a); hs.append(s.hour + s.minute / 60)
    print(f"{c:%m-%d} {c:%H:%M} {s:%H:%M} {e:%H:%M} {r['conclusion']:8s} {a:6.1f} {(e - s).total_seconds()/60:6.0f}")
print("n =", len(runs), "| mediana hora de arranque UTC:", round(st.median(hs), 2), "| mediana atraso h:", round(st.median(at), 2),
      "| min/max atraso h:", round(min(at), 1), round(max(at), 1))
