"""VG G-904 (otro camino que el del auditor: otros estratos). Mismo pareo que g904_magnitud.py (TOL 120 s, CONS, base e956bd923), ahora:
(a) estrato por potencia de MIROVA (>=1 MW 'protegida' vs <1 MW): el redondeo a 2 decimales y el piso inflan la dispersión en lo débil;
(b) MODIS noche por cenit del sensor (<30, 30-50, >50 grados): ¿la dispersión crece fuera del nadir (A_pix fijo)? ;
(c) bootstrap 2000 remuestreos del cociente mediano de MODIS de día (n pequeño) y sus pares crudos.
Pregunta 1: si el área de píxel fuera el defecto, (b) lo vería (cociente vs cenit). Pregunta 2: n por celda impreso; n<8 = SIN DATO."""
import json, subprocess, csv, io, collections, re, bisect, statistics as st, random
from datetime import datetime
BASE="e956bd92364a2f460b7097304c1cad1003b9fc8d"; REPO=r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
norm=lambda s: re.sub(r"[^a-z]","",s.lower())
raw=subprocess.run(["git","show",f"{BASE}:latest_consolidado.csv"],cwd=REPO,capture_output=True).stdout.decode("utf-8","replace")
SB={"MODIS":"MODIS","VIIRS375":"V375","VIIRS":"V750"}
ref=collections.defaultdict(list)
for r in csv.DictReader(io.StringIO(raw)):
    b=SB.get(r["Sensor"])
    if not b or r["Tipo_Registro"]!="ALERTA_TERMICA": continue
    try: v=float(r["VRP_MW"])
    except: continue
    if v<=0: continue
    ref[(norm(r["Volcan"]),b)].append((datetime.strptime(r["Fecha_Satelite_UTC"][:19],"%Y-%m-%d %H:%M:%S").timestamp(),v))
for k in ref: ref[k].sort()
fam=lambda s:"MODIS" if s.startswith("MODIS") else ("V750" if s.endswith("_750") else "V375")
out=subprocess.run(["git","ls-tree","--name-only",BASE,"data/mirova_equivalent/"],cwd=REPO,capture_output=True,text=True).stdout.split("\n")
P=[]
for f in [x for x in out if x.endswith(".json")]:
    j=json.loads(subprocess.run(["git","show",f"{BASE}:{f}"],cwd=REPO,capture_output=True).stdout); vol=norm(j["volcano"])
    for r in j["records"]:
        if r.get("primary_cluster") is None: continue
        v=r.get("vrp_mw") or 0
        if v<=0: continue
        b=fam(r["sensor"]); L=ref.get((vol,b),[])
        if not L: continue
        t=datetime.strptime(r["datetime_utc"][:16],"%Y-%m-%d %H:%M").timestamp()
        i=bisect.bisect_left(L,(t-120,-1)); best=None
        while i<len(L) and L[i][0]<=t+120:
            if best is None or abs(L[i][0]-t)<abs(best[0]-t): best=L[i]
            i+=1
        if best is None: continue
        d=(r.get("diag_codigo_mirova") or {}).get("dayflag")
        P.append(dict(b=b,dia=d==1,v=v,m=best[1],z=r.get("sensor_zenith_deg"),sensor=r["sensor"],dt=r["datetime_utc"],vol=vol,x=v/best[1]))
def resumen(nombre,a):
    if len(a)<8: print(nombre,"n",len(a),"SIN DATO (n<8)"); return
    a=sorted(a); q=lambda p:a[int(p*(len(a)-1))]
    print(nombre,"n",len(a),"mediana",round(st.median(a),3),"p10",round(q(.1),3),"p90",round(q(.9),3),"frac[0,8;1,2]",round(sum(0.8<=x<=1.2 for x in a)/len(a),3))
for b in ("MODIS","V750","V375"):
    for dia in (False,True):
        S=[p for p in P if p["b"]==b and p["dia"]==dia]
        if not S: continue
        tag=f"{b} {'dia' if dia else 'noche'}"
        resumen(tag+" todos",[p["x"] for p in S])
        resumen(tag+" MIROVA>=1 MW",[p["x"] for p in S if p["m"]>=1])
        resumen(tag+" MIROVA<1 MW",[p["x"] for p in S if p["m"]<1])
S=[p for p in P if p["b"]=="MODIS" and not p["dia"] and p["z"] is not None]
for lo,hi in ((0,30),(30,50),(50,90)):
    resumen(f"MODIS noche cenit {lo}-{hi}",[p["x"] for p in S if lo<=abs(p["z"])<hi])
for sen in ("MODIS_TERRA","MODIS_AQUA"):
    resumen(f"MODIS noche {sen}",[p["x"] for p in S if p["sensor"]==sen])
D=[p for p in P if p["b"]=="MODIS" and p["dia"]]
print("MODIS dia pares crudos:")
for p in sorted(D,key=lambda p:p["dt"]): print("  ",p["dt"],p["sensor"],p["vol"],"ours",p["v"],"mirova",p["m"],"x",round(p["x"],2),"z",p["z"])
random.seed(1); xs=[p["x"] for p in D]
if xs:
    bs=sorted(st.median(random.choices(xs,k=len(xs))) for _ in range(2000)); print("bootstrap mediana dia IC95%",round(bs[50],3),round(bs[1949],3),"n",len(xs))
