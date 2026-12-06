"""VG G-906: ¿qué dice la medición sobre MODIS de DÍA (dayflag=1) con las constantes diurnas del .m de VIIRS 750 (l. 564)? Confusión por pasada contra el
consolidado de la base (CONS; A119 vigente). Pasada = record MODIS de data/mirova_equivalent con diag.dayflag==1; pareo ±120 s mismo volcán.
TP: nuestro vrp>0 y MIROVA ALERTA VRP>0. FN: MIROVA ALERTA VRP>0 (>=1 MW 'protegida' aparte) y nuestro 0 (o sin record). FP: nuestro vrp>0 y MIROVA sin alerta (RUTINA/FP/sin fila).
Pregunta 1: si las constantes diurnas estuvieran mal, ¿se vería? Sí en los FN con record (la vía ve 0 donde MIROVA ve calor); no si la pasada no tiene record (no se cuenta como FN medido: va aparte).
Pregunta 2: n impreso; control: el mismo conteo para MODIS de noche (donde las constantes son otras) y para V750 de noche. Ventana: desde el primer record MODIS diurno (frontera) hasta el último."""
import json, subprocess, csv, io, collections, re, bisect
from datetime import datetime
BASE="e956bd92364a2f460b7097304c1cad1003b9fc8d"; REPO=r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
norm=lambda s: re.sub(r"[^a-z]","",s.lower())
raw=subprocess.run(["git","show",f"{BASE}:latest_consolidado.csv"],cwd=REPO,capture_output=True).stdout.decode("utf-8","replace")
ref=collections.defaultdict(list)
for r in csv.DictReader(io.StringIO(raw)):
    if r["Sensor"]!="MODIS": continue
    try: v=float(r["VRP_MW"])
    except: v=0.0
    ref[norm(r["Volcan"])].append((datetime.strptime(r["Fecha_Satelite_UTC"][:19],"%Y-%m-%d %H:%M:%S").timestamp(),v,r["Tipo_Registro"]))
for k in ref: ref[k].sort()
out=subprocess.run(["git","ls-tree","--name-only",BASE,"data/mirova_equivalent/"],cwd=REPO,capture_output=True,text=True).stdout.split("\n")
recs=[]
for f in [x for x in out if x.endswith(".json")]:
    j=json.loads(subprocess.run(["git","show",f"{BASE}:{f}"],cwd=REPO,capture_output=True).stdout); vol=norm(j["volcano"])
    for r in j["records"]:
        if not r["sensor"].startswith("MODIS"): continue
        d=r.get("diag_codigo_mirova") or {}
        if "dayflag" not in d: continue
        recs.append((vol,datetime.strptime(r["datetime_utc"][:16],"%Y-%m-%d %H:%M").timestamp(),d["dayflag"],r.get("vrp_mw") or 0,r.get("primary_cluster") is not None,d.get("motivo_vacio"),r["datetime_utc"],r["sensor"],d.get("sunglint")))
dia=[x for x in recs if x[2]==1]
print("MODIS records con dayflag:",len(recs),"dia:",len(dia),"noche:",len(recs)-len(dia),"| ventana dia:",min(x[6] for x in dia),max(x[6] for x in dia))
print("motivos vacio en dia:",collections.Counter(x[5] for x in dia))
def conf(S,nombre):
    C=collections.Counter(); fn=[]
    for vol,t,_,v,pc,mot,dt,sen,sg in S:
        L=ref.get(vol,[]); i=bisect.bisect_left(L,(t-120,-1)); ps=[]
        while i<len(L) and L[i][0]<=t+120: ps.append(L[i]); i+=1
        mir=max([p[1] for p in ps if p[2]=="ALERTA_TERMICA"],default=0)
        nuestro=v>0 and pc
        if nuestro and mir>0: C["TP"]+=1
        elif nuestro: C["FP"]+=1
        elif mir>0:
            C["FN"]+=1; fn.append((dt,sen,vol,mir,mot,sg))
            if mir>=1: C["FN_protegida>=1MW"]+=1
        else: C["negativo(ambos 0)"]+=1
    print(nombre,dict(C)); 
    for e in fn[:12]: print("   FN:",e)
conf(dia,"MODIS DIA"); conf([x for x in recs if x[2]==0 and x[6]>=min(y[6] for y in dia)],"MODIS NOCHE misma ventana")
