# v503: de las 18 alertas "sin corrida verde en 26 h" (issues_60.json, 2026-11-04..12-04), cuantas se cierran porque la
# corrida llego tarde (cron atrasado) y cuantas porque realmente faltaba una corrida del dia.
# P1: si el monitor estuviera roto (alertando siempre), esto veria alertas aun con corridas verdes recientes? -> mide edad de la ultima verde en T.
# P2: control +: la misma regla re-ejecutada con node (decidirSombra del repo) sobre las corridas reales en T debe dar 'alerta' en cada T.
import json,subprocess,re
from datetime import datetime,timedelta,timezone
P=lambda s:datetime.fromisoformat(s.replace("Z","+00:00"))
iss=[i for i in json.load(open("D:/vrp-trabajo/temporales/s213-audit/insumos/issues_60.json")) if "sin corrida verde en 26 h" in i["title"]]
wf={"Sombra codigo MIROVA":"sombra-codigo-mirova.yml","Sombra de los 34":"sombra-34.yml","Vigilancia de la sombra de los 34":"vigilancia-sombra-34.yml"}
runs={w:json.load(open(f"D:/vrp-trabajo/temporales/s213-audit/vc/runs_{w}.json")) for w in ("sombra-codigo-mirova.yml","sombra-34.yml")}
print("n alertas",len(iss))
rows=[]
for i in sorted(iss,key=lambda i:i["createdAt"]):
    w=[v for k,v in wf.items() if i["title"].startswith(k)][0]
    T=P(i["createdAt"])
    gv=sorted([P(r["created_at"]) for r in runs[w] if r["event"]=="schedule" and r["conclusion"]=="success"])
    prev=[g for g in gv if g<=T]; nxt=[g for g in gv if g>T]
    age=(T-prev[-1]).total_seconds()/3600 if prev else None
    wait=(nxt[0]-T).total_seconds()/3600 if nxt else None
    cerr=P(i["closedAt"]) if i["closedAt"] else None
    rows.append((i["number"],w,i["createdAt"],round(age,1) if age is not None else None,round(wait,1) if wait is not None else None,i["closedAt"]))
    print(i["number"],w,i["createdAt"][:16],"edad ultima verde",(round(age,1) if age is not None else "sin verde previa en la ventana"),"| siguiente verde programada en %s h"%(round(wait,1) if wait is not None else "n/a"),"| cierre",(i["closedAt"] or "")[:16])
# cuantas se resuelven con la siguiente corrida programada verde en <=24 h (atraso) vs >24 h
c1=sum(1 for r in rows if r[4] is not None and r[4]<=24); print("\nresueltas por una corrida programada verde dentro de 24 h tras la alerta:",c1,"de",len(rows))
# control positivo con el codigo del repo: node decidirSombra en T para cada alerta
js="""const M=require('D:/vrp-trabajo/temporales/s213-audit/main/scripts/nrt_monitor_decision.js');
const runs=JSON.parse(require('fs').readFileSync(process.argv[2],'utf8'));
const T=Date.parse(process.argv[3]);
const vis=runs.filter(r=>Date.parse(r.created_at)<=T);
console.log(JSON.stringify(M.decidirSombra(vis,T).accion));"""
open("D:/vrp-trabajo/temporales/s213-audit/vc/_dec.js","w").write(js)
ok=0
for n,w,t,age,wait,cl in rows:
    if w=="sombra-34.yml": continue
    out=subprocess.run(["node","D:/vrp-trabajo/temporales/s213-audit/vc/_dec.js",f"D:/vrp-trabajo/temporales/s213-audit/vc/runs_{w}.json",t],capture_output=True,text=True).stdout.strip()
    print("node decidirSombra en T de #%d ->"%n,out); ok+=(out=='"alerta"')
print("control: alertas reproducidas por node sobre runs reales (sombra-codigo-mirova):",ok)
