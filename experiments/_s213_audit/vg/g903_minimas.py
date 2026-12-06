"""VG G-903: D-9 (0,05 MW) en VIIRS 375: ¿qué pasa de NUESTRO lado con las alertas de potencia <= 0,05 MW?
Pregunta 1: si D-9 fuera asimétrica, ¿se vería? Sí: se cuentan nuestras alertas V375 publicadas (primary_cluster y vrp>0) con vrp<=0,05 y se las
parea (±120 s, mismo volcán, Sensor == 'VIIRS375' de latest_consolidado.csv de la base) con la referencia leída con D-9 SN (VRP<=0,05 = «MIROVA no vio nada»,
salvo una mayor a ±120 s de ella, como aplicar_regla_minimas).  Pregunta 2: denominador impreso; control positivo: nuestras V375 con vrp>0,05 sí parean con alertas >0,05.
Vara: pareo propio sobre el CSV de la base (NO es banco_paridad::etiquetar, que lee data/ del checkout); aproxima la etiqueta pos/neg_limpio.
Ventana: la de los JSON (2025-02-15 a 2026-12-06) y la del CSV (se imprime); A119: el canal OCR no se usa (sólo el consolidado CONS)."""
import json, subprocess, csv, io, collections, re
from datetime import datetime
BASE="e956bd92364a2f460b7097304c1cad1003b9fc8d"; REPO=r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
norm=lambda s: re.sub(r"[^a-z]","",s.lower())
raw=subprocess.run(["git","show",f"{BASE}:latest_consolidado.csv"],cwd=REPO,capture_output=True).stdout.decode("utf-8","replace")
ref=[]
for r in csv.DictReader(io.StringIO(raw)):
    if r["Sensor"]!="VIIRS375": continue
    try: v=float(r["VRP_MW"] or 0)
    except: v=0.0
    t=datetime.strptime(r["Fecha_Satelite_UTC"][:19],"%Y-%m-%d %H:%M:%S")
    ref.append((norm(r["Volcan"]),t,v,r["Tipo_Registro"],r["Clasificacion Mirova"]))
print("ref V375 filas",len(ref),"ventana",min(x[1] for x in ref),max(x[1] for x in ref))
alt=[x for x in ref if x[3]=="ALERTA_TERMICA"]
print("ref V375 ALERTA_TERMICA",len(alt),"VRP<=0,05:",sum(1 for x in alt if 0<=x[2]<=0.05),"VRP>0,05:",sum(1 for x in alt if x[2]>0.05))
def parea(vol,t,tol=120):
    return [x for x in ref if x[0]==vol and abs((x[1]-t).total_seconds())<=tol]
out=subprocess.run(["git","ls-tree","--name-only",BASE,"data/mirova_equivalent/"],cwd=REPO,capture_output=True,text=True).stdout.split("\n")
C=collections.Counter(); ej=[]
for f in [x for x in out if x.endswith(".json")]:
    j=json.loads(subprocess.run(["git","show",f"{BASE}:{f}"],cwd=REPO,capture_output=True).stdout)
    vol=norm(j["volcano"] if "volcano" in j else f)
    for r in j["records"]:
        if r["sensor"].endswith("_750") or r["sensor"].startswith("MODIS") or r.get("primary_cluster") is None: continue
        v=r.get("vrp_mw") or 0
        if v<=0: continue
        t=datetime.strptime(r["datetime_utc"][:16],"%Y-%m-%d %H:%M")
        if t<min(x[1] for x in ref): continue
        banda="min(<=0,05)" if v<=0.05 else "mayor(>0,05)"
        C["nuestras_"+banda]+=1
        ps=parea(vol,t)
        if not ps: C[f"{banda}: sin fila MIROVA a ±120 s"]+=1; continue
        hay_alta=any(x[3]=="ALERTA_TERMICA" and x[2]>0.05 for x in ps)
        hay_min=any(x[3]=="ALERTA_TERMICA" and 0<=x[2]<=0.05 for x in ps)
        hay_rut=any(x[3]=="RUTINA" for x in ps)
        if hay_alta: C[f"{banda}: MIROVA alerta >0,05 (TP)"]+=1
        elif hay_min: C[f"{banda}: MIROVA solo <=0,05 (D-9: no vio nada)"]+=1; ej.append((vol,str(t),v,[(x[2],x[3],x[4]) for x in ps]))
        elif hay_rut: C[f"{banda}: MIROVA RUTINA"]+=1
        else: C[f"{banda}: MIROVA otro tipo (FP etc)"]+=1
for k in sorted(C): print(k,C[k])
for e in ej[:5]: print("  ej:",e)
