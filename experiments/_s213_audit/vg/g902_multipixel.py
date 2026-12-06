"""VG G-902: de los records publicados con alertados SIN la clave alertados_sin_fondo, ¿en cuántos un fondo perdido en parte sería
inobservable? Con npix==1 «parcial» no existe (o hay fondo o no: L_bk>0 lo descarta); con npix>=2 y L_bk>0 queda SIN DATO.
Pregunta 1: si hubiera un parcial en esos records, ¿lo vería esta medición? NO (por eso se cuenta el conjunto inobservable, no se dice 0).
Control positivo: MODIS con clave y asf>0 (los 6 fondo_no_estimado, que existen)."""
import json, subprocess, collections
BASE="e956bd92364a2f460b7097304c1cad1003b9fc8d"; REPO=r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
out=subprocess.run(["git","ls-tree","--name-only",BASE,"data/mirova_equivalent/"],cwd=REPO,capture_output=True,text=True).stdout.split("\n")
fam=lambda s:"MODIS" if s.startswith("MODIS") else ("V750" if s.endswith("_750") else "V375")
C=collections.defaultdict(collections.Counter)
for f in [x for x in out if x.endswith(".json")]:
    j=json.loads(subprocess.run(["git","show",f"{BASE}:{f}"],cwd=REPO,capture_output=True).stdout)
    for r in j["records"]:
        if r.get("primary_cluster") is None: continue
        d=r["diag_codigo_mirova"]; k=fam(r["sensor"]); n=r.get("n_anomalous_pixels") or 0
        if d.get("alertados_sin_fondo") is None:
            C[k]["sin_clave"]+=1
            if n>=2: C[k]["sin_clave_npix>=2_inobservable"]+=1
            else: C[k]["sin_clave_npix==1_observable"]+=1
        else:
            C[k]["con_clave"]+=1
            if n>=2: C[k]["con_clave_npix>=2"]+=1
for k,v in C.items(): print(k,dict(v))
