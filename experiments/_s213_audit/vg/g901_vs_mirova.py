"""VG G-901: de los records de la vía con L_bk==0 (fondo perdido en todos los alertados) dentro de la ventana del consolidado de la base (CONS desde 2026-01),
¿qué publicó MIROVA en la misma pasada (±120 s)? Si MIROVA publica una cifra parecida con el mismo código, la vía reproduce a MIROVA (la misión). Pregunta 1: si la vía
difiriera de MIROVA en estos casos, la razón se alejaría de 1. Pregunta 2: n impreso (muy pocos: la ventana CONS no cubre 2025); SIN DATO para los de 2025."""
import json, subprocess, csv, io, re
from datetime import datetime
BASE="e956bd92364a2f460b7097304c1cad1003b9fc8d"; REPO=r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
norm=lambda s: re.sub(r"[^a-z]","",s.lower())
raw=subprocess.run(["git","show",f"{BASE}:latest_consolidado.csv"],cwd=REPO,capture_output=True).stdout.decode("utf-8","replace")
ref=[(norm(r["Volcan"]),datetime.strptime(r["Fecha_Satelite_UTC"][:19],"%Y-%m-%d %H:%M:%S"),r["Sensor"],r["VRP_MW"],r["Tipo_Registro"],r["Distancia_km"]) for r in csv.DictReader(io.StringIO(raw))]
print("ventana CONS:",min(x[1] for x in ref),max(x[1] for x in ref))
casos=[("data/mirova_equivalent",d) for d in ("Copahue","Isluga","Lascar","Lastarria","Llaima","Villarrica","Tupungatito")]
for d,v in casos:
    j=json.loads(subprocess.run(["git","show",f"{BASE}:{d}/{v}.json"],cwd=REPO,capture_output=True).stdout)
    for r in j["records"]:
        dg=r.get("diag_codigo_mirova") or {}
        if r.get("primary_cluster") is None or dg.get("L_bk")!=0: continue
        t=datetime.strptime(r["datetime_utc"][:16],"%Y-%m-%d %H:%M")
        sb="VIIRS" if r["sensor"].endswith("_750") else "VIIRS375"
        ps=[x for x in ref if x[0]==norm(v) and x[2]==sb and abs((x[1]-t).total_seconds())<=120]
        print(v,r["datetime_utc"],r["sensor"],"nuestra",r["vrp_mw"],"npix",r["n_anomalous_pixels"],"| MIROVA:",[(p[3],p[4],p[5]) for p in ps] if ps else ("SIN DATO (fuera de la ventana CONS)" if t<min(x[1] for x in ref) else "sin fila"))
