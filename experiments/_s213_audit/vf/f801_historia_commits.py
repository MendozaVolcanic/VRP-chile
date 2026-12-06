"""VF F-801 (otro camino, otro volcan): para cada commit de la sombra de Antuco y de Parinacota en main hasta e956bd923,
edad de la ultima pasada de la via (T_commit - max datetime_utc) y edad segun el criterio del vigilante
(T_commit - max processed_utc, que es ~0 al escribir).
P1: si el vigilante estuviera roto en el sentido de F-801, aparecerian commits con edad de pasada > 48 h y edad_vigilante ~ 0.
P2: si git show no devolviera nada, n=0 y se ve en la cabecera. Control positivo: la edad de pasada varia (min/max impresos).
Denominador: commits 'Sombra 34 <volcan>' en data/sombra_34/<volcan>.json hasta e956bd923. Ventana: 2026-11-03..2026-12-05."""
import json, subprocess, sys
from datetime import datetime, timezone
sys.stdout.reconfigure(encoding="utf-8")
REPO = r"C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
def u(t):
    t = datetime.fromisoformat(str(t).replace("Z", "+00:00")); return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
def git(*a): return subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True, encoding="utf-8").stdout
for v in sys.argv[1:]:
    log = [l.split(" ", 1) for l in git("log", "e956bd923", "--format=%h %cI", "--", f"data/sombra_34/{v}.json").splitlines()]
    print(f"== {v}: n commits = {len(log)}")
    print("commit  T_commit(UTC)         edad_pasada_via_h  edad_processed_max_h  n_records_via")
    mx = 0
    for h, c in reversed(log):
        try:
            d = json.loads(subprocess.run(["git", "-C", REPO, "show", f"{h}:data/sombra_34/{v}.json"], capture_output=True, encoding="utf-8").stdout)
        except ValueError: print(h, "ilegible"); continue
        rs = [r for r in d["records"] if r.get("via_codigo_mirova") is True and (r.get("regimen") or {}).get("perfil") == "sombra_34"]
        if not rs: print(h, c, "sin records via"); continue
        T = u(c)
        ep = (T - max(u(r["datetime_utc"]) for r in rs)).total_seconds() / 3600
        ew = (T - max(u(r["processed_utc"]) for r in rs)).total_seconds() / 3600
        mx = max(mx, ep)
        print(f"{h} {T:%Y-%m-%d %H:%M} {ep:8.1f} {ew:8.1f} {len(rs)}" + ("   <-- pasada > 48 h con vigilante en OK" if ep > 48 and ew < 48 else ""))
    print("max edad de pasada vista en un commit (h):", round(mx, 1))
