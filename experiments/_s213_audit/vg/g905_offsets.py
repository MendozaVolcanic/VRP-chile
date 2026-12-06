"""VG G-905: distancia entre el centro de la grilla (g['centro_lat/lon'], con que el corte de 5 km mide, mirova_v750_codigo.py l. 1135-1142) y el cráter
(vent_lat/vent_lon de volcanoes.yaml, con que se posiciona la detección), para los 11 Tier A, en la base. Pregunta 1: si el corte midiera desde el cráter,
la distancia centro-cráter sería irrelevante: aquí se mide cuánto cambiaría la condición (franja de borde de gránulo afectada = max(0, d_cc - 5 km) a cada lado).
Pregunta 2: control positivo: Cordón Caulle debe dar ~7,58 km (cifra independiente de banco_paridad.centros_mirova, docstring) y Villarrica/Chaitén ~0."""
import yaml, math, subprocess
BASE="e956bd92364a2f460b7097304c1cad1003b9fc8d"; REPO=r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
sh=lambda p: subprocess.run(["git","show",f"{BASE}:{p}"],cwd=REPO,capture_output=True).stdout.decode("utf-8")
g=yaml.safe_load(sh("pipeline/grillas_mirova.yaml"))["volcanes"]; v=yaml.safe_load(sh("volcanoes.yaml"))["volcanoes"]
def hav(a,b,c,d):
    R=6371.0088; p1,p2=math.radians(a),math.radians(c); dp=p2-p1; dl=math.radians(d-b)
    h=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2; return 2*R*math.asin(math.sqrt(h))
print("volcan centro_grilla->vent_km | centro_grilla->mirova_center_km | vent_lat,lon | franja_borde_km (d_cc-5, >0 => hay casos)")
for x in v:
    n=x["name"]
    if n not in g: continue
    G=g[n]; vl,vo=x.get("vent_lat"),x.get("vent_lon")
    d1=hav(G["centro_lat"],G["centro_lon"],vl,vo) if vl is not None else None
    d2=hav(G["centro_lat"],G["centro_lon"],x["mirova_center_lat"],x["mirova_center_lon"]) if x.get("mirova_center_lat") else None
    print(f"{n:22s} {d1 if d1 is None else round(d1,2)} | {d2 if d2 is None else round(d2,2)} | {vl},{vo} | {None if d1 is None else round(max(0,d1-5),2)}")
