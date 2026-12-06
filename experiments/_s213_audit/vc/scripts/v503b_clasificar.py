# v503b: clasifica las 18 alertas "sin corrida verde en 26 h" segun que paso en el workflow vigilado alrededor de T.
# A = falla real: la ultima corrida programada creada antes de T termino en failure (o hay una falla entre la ultima verde y T).
# B = atraso: ninguna corrida programada entre la ultima verde y T; la siguiente llego despues de T y en verde (cron tardio).
# P1: si el monitor alertara sin motivo, B contaria casos con corrida roja? No: A/B son excluyentes por construccion.
# P2: control +: A debe coincidir con runs con conclusion failure que existen en los datos de la API (no inventadas).
import json
from datetime import datetime
P=lambda s:datetime.fromisoformat(s.replace("Z","+00:00"))
D="D:/vrp-trabajo/temporales/s213-audit/vc/"
iss=[i for i in json.load(open("D:/vrp-trabajo/temporales/s213-audit/insumos/issues_60.json")) if "sin corrida verde en 26 h" in i["title"]]
wf={"Sombra codigo MIROVA":"sombra-codigo-mirova.yml","Sombra de los 34":"sombra-34.yml"}
runs={w:[r for r in json.load(open(D+f"runs_{w}.json")) if r["event"]=="schedule"] for w in wf.values()}
A=B=C=0
for i in sorted(iss,key=lambda i:i["createdAt"]):
    w=[v for k,v in wf.items() if i["title"].startswith(k)][0]; T=P(i["createdAt"])
    antes=sorted([r for r in runs[w] if P(r["created_at"])<=T],key=lambda r:r["created_at"])
    ult=antes[-1] if antes else None
    verdes=[r for r in antes if r["conclusion"]=="success"]
    lg=P(verdes[-1]["created_at"]) if verdes else None
    fallas=[r for r in antes if r["conclusion"]=="failure" and (lg is None or P(r["created_at"])>lg)]
    nxt=sorted([r for r in runs[w] if P(r["created_at"])>T],key=lambda r:r["created_at"])
    if fallas: cat="A falla real (rojo tras la ultima verde: %d corrida(s) failure)"%len(fallas); A+=1
    elif nxt and nxt[0]["conclusion"]=="success": cat="B atraso (sin corrida entre la ultima verde y la alerta; la siguiente llega en verde %.1f h despues)"%((P(nxt[0]["created_at"])-T).total_seconds()/3600); B+=1
    else: cat="C otro"; C+=1
    print(i["number"],w,i["createdAt"][:16],cat)
print("A",A,"B",B,"C",C)
