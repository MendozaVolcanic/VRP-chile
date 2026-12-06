# Tasa de fallas de las corridas programadas de las dos sombras (API guardada en D:/.../vc/runs_*.json), 2026-11-04..2026-12-06.
import json
for w in ("sombra-codigo-mirova.yml","sombra-34.yml"):
    r=[x for x in json.load(open(f"D:/vrp-trabajo/temporales/s213-audit/vc/runs_{w}.json")) if x["event"]=="schedule" and x["created_at"]>="2026-11-04"]
    f=sum(1 for x in r if x["conclusion"]=="failure")
    print(w,"corridas programadas completadas:",len(r),"failure:",f,"(%.0f%%)"%(100*f/len(r)),"| ultimas 14:",[x["conclusion"][:1] for x in sorted(r,key=lambda x:x["created_at"])][-14:])
