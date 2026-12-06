# v508: cadencia del NRT por evento en insumos/runs_200.json (200 corridas mas nuevas de TODOS los workflows).
# Ventana = [createdAt mas viejo de las 200, mas nuevo] (declarada, 2026-12-03 13:42Z a 2026-12-06 09:14Z, ~67,5 h).
# P1: si el disparador externo estuviera muerto, ¿se vería? Sí: la serie dispatch cae a 0 y quedan solo los schedule.
# P2: control +: el conteo de NRT 'schedule' se puede cruzar con el 'schedule' esperado (12/dia): ahi se ve la perdida de GitHub.
import json,statistics
from datetime import datetime
P=lambda s:datetime.fromisoformat(s.replace("Z","+00:00"))
rs=json.load(open("D:/vrp-trabajo/temporales/s213-audit/insumos/runs_200.json"))
t0=min(P(r["createdAt"]) for r in rs); t1=max(P(r["createdAt"]) for r in rs); h=(t1-t0).total_seconds()/3600
print("ventana %s a %s = %.1f h (%d corridas de todos los workflows)"%(t0,t1,h,len(rs)))
nrt=[r for r in rs if r["workflowName"]=="NRT VRP Pipeline (both profiles)"]
for ev in ("schedule","workflow_dispatch"):
    x=sorted(P(r["createdAt"]) for r in nrt if r["event"]==ev)
    gaps=[(b-a).total_seconds()/3600 for a,b in zip(x,x[1:])]
    print(ev,"n=%d  por dia=%.1f  gap max=%.1f h  gap mediana=%.1f h"%(len(x),len(x)/(h/24),max(gaps) if gaps else float('nan'),statistics.median(gaps) if gaps else float('nan')))
x=sorted(P(r["createdAt"]) for r in nrt)
gaps=[(b-a).total_seconds()/3600 for a,b in zip(x,x[1:])]
print("todos: n=%d por dia=%.1f gap max=%.1f h"%(len(x),len(x)/(h/24),max(gaps)))
print("schedule NRT esperado a 12/dia: %.1f -> entrega %.0f%%"%(12*h/24,100*len([1 for r in nrt if r["event"]=="schedule"])/(12*h/24)))
print("conclusiones NRT:",{c:sum(1 for r in nrt if r["conclusion"]==c) for c in {r["conclusion"] for r in nrt}})
