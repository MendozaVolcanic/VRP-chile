"""VG G-904: razón nuestra/MIROVA de la potencia por pasada, por sensor y día/noche, sobre pares ±120 s (TOL_S) de la base e956bd923.
Pregunta 1: si MODIS estuviera mal calibrado en magnitud (p. ej. un factor 1,3), ¿se vería? Sí: el cociente mediano se movería (control: V750 debe dar ~1 si el port es exacto, S159 N-2 0,999).
Pregunta 2: instrumento muerto: se imprime n por celda; con n<5 se declara SIN DATO.
Pares: nuestro record con primary_cluster y vrp_mw>0 y fila MIROVA ALERTA_TERMICA con VRP>0, mismo volcán, Sensor igual (MODIS / VIIRS375 / VIIRS=750), |dt|<=120 s.
Referencia: latest_consolidado.csv del commit base (canal CONS, sin OCR; A119: ventana por sensor impresa). Denominador: pares. Ventana: la del par.
El «sesgo» es la mediana del cociente; «dentro de ±20 %» es la fracción de pares con razón en [0,8; 1,2]."""
import json, subprocess, csv, io, collections, re, bisect, statistics as st
from datetime import datetime
BASE="e956bd92364a2f460b7097304c1cad1003b9fc8d"; REPO=r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
norm=lambda s: re.sub(r"[^a-z]","",s.lower())
raw=subprocess.run(["git","show",f"{BASE}:latest_consolidado.csv"],cwd=REPO,capture_output=True).stdout.decode("utf-8","replace")
SB={"MODIS":"MODIS","VIIRS375":"V375","VIIRS":"V750"}
ref=collections.defaultdict(list)
for r in csv.DictReader(io.StringIO(raw)):
    b=SB.get(r["Sensor"]); 
    if not b or r["Tipo_Registro"]!="ALERTA_TERMICA": continue
    try: v=float(r["VRP_MW"])
    except: continue
    if v<=0: continue
    t=datetime.strptime(r["Fecha_Satelite_UTC"][:19],"%Y-%m-%d %H:%M:%S").timestamp()
    ref[(norm(r["Volcan"]),b)].append((t,v))
for k in ref: ref[k].sort()
fam=lambda s:"MODIS" if s.startswith("MODIS") else ("V750" if s.endswith("_750") else "V375")
out=subprocess.run(["git","ls-tree","--name-only",BASE,"data/mirova_equivalent/"],cwd=REPO,capture_output=True,text=True).stdout.split("\n")
R=collections.defaultdict(list); fechas=collections.defaultdict(list); sin_par=collections.Counter(); nuestras=collections.Counter()
for f in [x for x in out if x.endswith(".json")]:
    j=json.loads(subprocess.run(["git","show",f"{BASE}:{f}"],cwd=REPO,capture_output=True).stdout)
    vol=norm(j["volcano"])
    for r in j["records"]:
        if r.get("primary_cluster") is None: continue
        v=r.get("vrp_mw") or 0
        if v<=0: continue
        b=fam(r["sensor"]); d=(r.get("diag_codigo_mirova") or {}).get("dayflag")
        est="dia" if d==1 else ("noche" if d==0 else "s/d")
        t=datetime.strptime(r["datetime_utc"][:16],"%Y-%m-%d %H:%M").timestamp()
        L=ref.get((vol,b),[]); 
        if not L: continue
        nuestras[(b,est)]+=1
        i=bisect.bisect_left(L,(t-120,-1)); best=None
        while i<len(L) and L[i][0]<=t+120:
            if best is None or abs(L[i][0]-t)<abs(best[0]-t): best=L[i]
            i+=1
        if best is None: sin_par[(b,est)]+=1; continue
        R[(b,est)].append(v/best[1]); fechas[(b,est)].append(r["datetime_utc"])
def q(a,p): a=sorted(a); return a[int(p*(len(a)-1))]
for k in sorted(R):
    a=R[k]; n=len(a)
    dentro=sum(1 for x in a if 0.8<=x<=1.2)/n
    print(k,"pares",n,"de",nuestras[k],"| mediana",round(st.median(a),3),"p10",round(q(a,.1),3),"p90",round(q(a,.9),3),"| frac [0,8;1,2]",round(dentro,3),"| ventana",min(fechas[k]),max(fechas[k]))
for k in sorted(nuestras):
    if k not in R: print(k,"sin pares; nuestras con ref del canal:",nuestras[k])
