"""VF F-801: que son los records con processed_utc reciente y pasada vieja (mecanismo: upgrade NRT->Standard?).
P1: si el mecanismo fuera otro, product_version de esos records no seria 'standard'. P2: n impreso (si 0 leidos, se ve).
Control positivo: records con pasada reciente (<48 h) deben ser 'nrt'. Denominador: 42 JSON e956bd923 via sombra_34; corte = base - 48 h."""
import json, sys, collections
from datetime import datetime, timezone, timedelta
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
D = Path("D:/vrp-trabajo/temporales/s213-audit/vf/sombra_e956")
AH = datetime(2026,12,6,9,8,13,tzinfo=timezone.utc); C = AH - timedelta(hours=48)
def u(t):
    t = datetime.fromisoformat(t.replace("Z","+00:00")); return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
c = collections.Counter(); edades = []
for p in D.glob("*.json"):
    for r in json.load(open(p, encoding="utf-8"))["records"]:
        if r.get("via_codigo_mirova") is True and u(r["processed_utc"]) >= C:
            reciente = u(r["datetime_utc"]) >= C
            c[("pasada_reciente" if reciente else "pasada_vieja", r.get("product_version"))] += 1
            if not reciente: edades.append((AH - u(r["datetime_utc"])).total_seconds()/86400)
print(dict(c)); 
edades.sort(); n=len(edades)
print("n pasada vieja:", n, "edad (dias) min/mediana/max:", round(edades[0],1), round(edades[n//2],1), round(edades[-1],1))
