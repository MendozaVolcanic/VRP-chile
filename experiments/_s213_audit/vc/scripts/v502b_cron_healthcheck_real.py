# v502b: a que hora llegaron de verdad los crones de nrt-healthcheck (nominal 12:00 UTC) y nrt-monitor (nominal :30 cada 6 h) en runs_200.json.
# Ventana 2026-12-03T13:42Z a 2026-12-06T09:14Z (67,5 h). P1: si el cron llegara puntual, createdAt estaria cerca de la hora nominal. P2: control: sombra-34 (v503) muestra el mismo atraso.
import json
rs=json.load(open("D:/vrp-trabajo/temporales/s213-audit/insumos/runs_200.json"))
print("NRT Healthcheck schedule runs (createdAt, nominal 12:00 UTC):")
for r in sorted(rs,key=lambda r:r["createdAt"]):
    if r["workflowName"].startswith("NRT Healthcheck"): print(" ",r["createdAt"],r["event"],r["conclusion"])
print("NRT Monitor schedule runs (nominal :30 cada 6 h):")
for r in sorted(rs,key=lambda r:r["createdAt"]):
    if r["workflowName"].startswith("NRT Monitor"): print(" ",r["createdAt"],r["event"],r["conclusion"])
