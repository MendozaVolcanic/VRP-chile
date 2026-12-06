"""VF F-801: la vigilancia de frescura mide processed_utc (escritura) o la hora de la pasada (datetime_utc)?

Pregunta 1 (si estuviera roto, lo veria?): si processed_utc se reescribe en cada corrida para pasadas viejas, el conteo
  'records reescritos en la ultima corrida con pasada de mas de 48 h' sera > 0; si processed_utc fuera la hora de la pasada, seria 0.
Pregunta 2 (instrumento muerto): el script imprime n de volcanes y n de records leidos; si no leyera nada saldria 0 y se ve.
Control positivo: la cuenta de records reescritos con pasada vieja distingue los dos regimenes (hay volcanes con y sin).
Denominador: los 42 JSON de data/sombra_34 en e956bd923 (instantanea D:/vrp-trabajo/temporales/s213-audit/vf/sombra_e956).
Ventana: todos los records de cada JSON; 'ahora' = 2026-12-06T09:08:13Z (commit base).
"""
import json, sys, collections
from datetime import datetime, timezone, timedelta
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
D = Path("D:/vrp-trabajo/temporales/s213-audit/vf/sombra_e956")
AHORA = datetime(2026, 12, 6, 9, 8, 13, tzinfo=timezone.utc)
def u(t):
    t = datetime.fromisoformat(str(t).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
def fam(s):
    s = s or ""
    if s.startswith("MODIS") or s.startswith("MOD") or s.startswith("MYD"): return "MODIS"
    if s.endswith("_750"): return "V750"
    return "V375" if s.startswith("VIIRS") else s
tot = 0; rew_old = 0; recs_via = 0
print("volcan | n_via | max_pasada_via | max_processed | edad_pasada_h | edad_write_h | por sensor (edad de la ultima pasada en h)")
filas = []
for p in sorted(D.glob("*.json")):
    d = json.loads(p.read_text(encoding="utf-8"))
    regs = [r for r in d["records"] if r.get("via_codigo_mirova") is True and (r.get("regimen") or {}).get("perfil") == "sombra_34"]
    if not regs: filas.append((p.stem, 0)); continue
    mp = max(u(r["datetime_utc"]) for r in regs); mw = max(u(r["processed_utc"]) for r in regs)
    por = collections.defaultdict(lambda: None)
    for r in regs:
        f = fam(r["sensor"]); t = u(r["datetime_utc"])
        if por[f] is None or t > por[f]: por[f] = t
    # records escritos en las ultimas 48 h cuya pasada tiene mas de 48 h
    corte = AHORA - timedelta(hours=48)
    n_w48 = sum(1 for r in regs if u(r["processed_utc"]) >= corte)
    n_w48_viejo = sum(1 for r in regs if u(r["processed_utc"]) >= corte and u(r["datetime_utc"]) < corte)
    tot += n_w48; rew_old += n_w48_viejo; recs_via += len(regs)
    print(f"{p.stem} | {len(regs)} | {mp:%m-%d %H:%M} | {mw:%m-%d %H:%M} | {(AHORA-mp).total_seconds()/3600:.1f} | {(AHORA-mw).total_seconds()/3600:.1f} | "
          + " ".join(f"{k}={(AHORA-v).total_seconds()/3600:.0f}" for k, v in sorted(por.items())) + f" | w48={n_w48} de_pasada_vieja={n_w48_viejo}")
print("volcanes leidos:", len(list(D.glob('*.json'))), "records via sombra_34:", recs_via)
print("records con processed_utc en las 48 h previas a la base:", tot, "; de ellos con pasada de mas de 48 h:", rew_old)
