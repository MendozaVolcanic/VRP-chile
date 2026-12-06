# s302_primera_vista.py (VA). De las detecciones nuestras (vrp_mw>0, 11 Tier A) que MIROVA terminó confirmando, ¿en cuántas la
# fila de MIROVA se procesó DESPUES de que nuestra pasada se publicó por primera vez (first_processed_utc)? En esas, la primera vez
# que el operador vio la tarjeta decía "sin publicación de MIROVA en esta pasada" y después cambió.
# P1: si el hallazgo fuera falso, ninguna (o casi) confirmación llegaría después de nuestra publicación.
# P2: control: el campo first_processed_utc debe existir en la mayoría de los records (se declara el denominador); si falta, SIN DATO.
# Pareo: el de la regla del tablero simplificada (misma familia de sensor, |dt|<=120 s, MIROVA vrp>0 y clasificacion no NULO/RUTINA);
# D-9 (VIIRS375 <=0,05 MW) aplicada. Ventana: pasadas del 2026-11-06 al 2026-12-05. Base e956bd923.
import csv, json, subprocess, statistics
from datetime import datetime
REPO = r"C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
TIER_A = ["Chaiten","Copahue","Isluga","Lascar","Lastarria","Llaima","NevadosDeChillan","PlanchonPeteroa","PuyehueCordonCaulle","Tupungatito","Villarrica"]
NOMBRE_CSV = {"Chaiten":"Chaiten","Copahue":"Copahue","Isluga":"Isluga","Lascar":"Lascar","Lastarria":"Lastarria","Llaima":"Llaima","NevadosDeChillan":"Nevados de Chillan","PlanchonPeteroa":"Planchon-Peteroa","PuyehueCordonCaulle":"Puyehue-Cordon Caulle","Tupungatito":"Tupungatito","Villarrica":"Villarrica"}
def norm(s): return s.lower().replace(" ","").replace("-","").replace("_","")
csv_rows = list(csv.DictReader(open(r"D:/vrp-trabajo/temporales/s213-audit/main/latest_consolidado.csv",encoding="utf-8")))
vol_csv_set = {norm(n):v for v,n in NOMBRE_CSV.items()}
def bucket_m(s):
    s=s.upper()
    if "MOD" in s: return "MODIS"
    if "375" in s: return "V375"
    if "VIIRS" in s: return "V750"
def bucket_o(s):
    if s.startswith("MODIS"): return "MODIS"
    if s.startswith("VIIRS") and s.endswith("_750"): return "V750"
    if s.startswith("VIIRS"): return "V375"
ref = {v:[] for v in TIER_A}; sin_proc = 0
for r in csv_rows:
    v = vol_csv_set.get(norm(r["Volcan"]))
    if not v: continue
    if (r["Clasificacion Mirova"] or "").upper() in ("NULO","RUTINA"): continue
    try: vrp=float(r["VRP_MW"])
    except: continue
    if not vrp>0: continue
    b = bucket_m(r["Sensor"]); 
    if not b: continue
    if b=="V375" and vrp<=0.05+1e-9: continue
    try: tp = datetime.strptime(r["Fecha_Proceso_UTC"].replace("T"," ").replace("Z",""),"%Y-%m-%d %H:%M:%S")
    except Exception: sin_proc += 1; continue
    ref[v].append((datetime.strptime(r["Fecha_Satelite_UTC"][:19],"%Y-%m-%d %H:%M:%S"), b, tp))
print("filas de referencia vrp>0 sin Fecha_Proceso_UTC (descartadas):", sin_proc)
tot=0; conf=0; despues=[]; sinfp=0
for v in TIER_A:
    recs = json.loads(subprocess.run(["git","-C",REPO,"show",f"e956bd923:data/mirova_equivalent/{v}.json"],capture_output=True,check=True).stdout)["records"]
    for r in recs:
        if not ("2026-11-06" <= r["datetime_utc"][:10] <= "2026-12-05"): continue
        if not (r.get("vrp_mw") or 0) > 0: continue
        tot+=1
        t = datetime.strptime(r["datetime_utc"][:16],"%Y-%m-%d %H:%M"); b=bucket_o(r["sensor"])
        m = [x for x in ref[v] if x[1]==b and abs((x[0]-t).total_seconds())<=120+30]  # +30 s: la fecha de MIROVA trae segundos
        if not m: continue
        conf+=1
        fp = r.get("first_processed_utc")
        if not fp: sinfp+=1; continue
        t_nuestro = datetime.strptime(fp.replace("T"," ").replace("Z","")[:19],"%Y-%m-%d %H:%M:%S")
        dl = (min(x[2] for x in m)-t_nuestro).total_seconds()/3600
        despues.append(dl)
print("detecciones nuestras vrp>0 (11 Tier A, 11-06..12-05):", tot, " con fila de la referencia pareada:", conf, " sin first_processed_utc:", sinfp)
n=len(despues)
if n:
    pos=sum(1 for x in despues if x>0)
    print(f"de las {n} con ambos tiempos: la fila de MIROVA se proceso DESPUES de nuestra primera publicacion en {pos} ({pos/n:.0%}); mediana(ref_proc - nuestra_pub)={statistics.median(despues):.2f} h; p90={sorted(despues)[int(n*.9)]:.2f} h")
