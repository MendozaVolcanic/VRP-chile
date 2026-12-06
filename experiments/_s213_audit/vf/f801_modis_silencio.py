"""VF F-801 (otro camino): cuantas pasadas por sensor-familia y por dia en los 42 JSON, ultimos 10 dias antes de la base.
P1: si MODIS estuviera muerto, esta tabla mostraria 0 por dia en MODIS; P2: si el script no leyera, la tabla vendria vacia (se imprime n).
Denominador: 42 JSON de e956bd923, records de la via del perfil sombra_34. Ventana: 2026-11-26..2026-12-06."""
import json, sys, collections
from datetime import datetime, timezone
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
D = Path("D:/vrp-trabajo/temporales/s213-audit/vf/sombra_e956")
def fam(s):
    if s.startswith("MODIS") or s.startswith("MOD") or s.startswith("MYD") or "MODIS" in s: return "MODIS"
    return "V750" if s.endswith("_750") else "V375"
cnt = collections.defaultdict(set)  # (dia, fam) -> {(volcan, datetime)}
sens = collections.Counter()
for p in D.glob("*.json"):
    for r in json.loads(p.read_text(encoding="utf-8"))["records"]:
        if r.get("via_codigo_mirova") is True and (r.get("regimen") or {}).get("perfil") == "sombra_34":
            t = r["datetime_utc"][:10]; cnt[(t, fam(r["sensor"]))].add((p.stem, r["datetime_utc"]))
            sens[(r["sensor"], t >= "2026-11-26")] += 1
dias = sorted({d for d, _ in cnt})
print("dia        MODIS  V375  V750  (pasadas-volcan por dia, suma de los 42)")
for d in dias[-11:]:
    print(d, *[f"{len(cnt.get((d, f), ())):5d}" for f in ("MODIS", "V375", "V750")])
print("sensores (desde 2026-11-26):", {k[0]: v for k, v in sens.items() if k[1]})
