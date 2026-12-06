"""VG G-910: potencia de cúmulo negativa en los records de e956bd923 y lo que devuelve el predicado del tablero (index.html de la base, ejecutado con node
con el MISMO _JS de scripts/banco_paridad.py::correr_node, regla A97) para esos records.
Pregunta 1: si el tablero recortara a 0, el control sintético (pc.vrp_mw=-0,5) daría disp=0; si no recorta, daría -0,5: la medición distingue las dos.
Pregunta 2: denominador = records con primary_cluster no nulo en data/mirova_equivalent (11 Tier A) y data/sombra_34 y data/historia_34; el conteo de negativos se imprime con el total."""
import json, subprocess, re, os, tempfile, collections
BASE="e956bd92364a2f460b7097304c1cad1003b9fc8d"; REPO=r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
SNAP=r"D:\vrp-trabajo\temporales\s213-audit\main"
src=open(SNAP+r"\scripts\banco_paridad.py",encoding="utf-8").read()
JS=re.search(r'_JS = r"""(.*?)"""',src,re.S).group(1)
tmp=r"D:\vrp-trabajo\temporales\s213-audit\vg\g910_tmp"; os.makedirs(tmp,exist_ok=True)
open(tmp+r"\r.js","w",encoding="utf-8").write(JS)
def correr(casos):
    open(tmp+r"\c.json","w",encoding="utf-8").write(json.dumps(casos))
    o=subprocess.run(["node","--max-old-space-size=1024",tmp+r"\r.js",SNAP+r"\frontend\index.html",tmp+r"\c.json"],capture_output=True,text=True,timeout=600)
    if o.returncode: raise SystemExit(o.stderr[-800:])
    return json.loads(o.stdout)
# control sintético
ctrl=[{"vrp_mw":0,"distance_class":"summit","t_max_k":300,"sensor":"MODIS_AQUA","via_codigo_mirova":True,"primary_cluster":{"vrp_mw":-0.5,"centroid_dist_km":1.0,"n_pixels":2}},
      {"vrp_mw":0,"distance_class":"summit","t_max_k":300,"sensor":"MODIS_AQUA","via_codigo_mirova":True,"primary_cluster":{"vrp_mw":0.5,"centroid_dist_km":1.0,"n_pixels":2}}]
print("control sintético [summit,valid,art,disp,pub]:",correr([[c,5.0] for c in ctrl]))
for d in ("data/mirova_equivalent","data/sombra_34","data/historia_34"):
    out=subprocess.run(["git","ls-tree","--name-only",BASE,d+"/"],cwd=REPO,capture_output=True,text=True).stdout.split("\n")
    tot=collections.Counter(); neg=[]
    for f in [x for x in out if x.endswith(".json")]:
        j=json.loads(subprocess.run(["git","show",f"{BASE}:{f}"],cwd=REPO,capture_output=True).stdout)
        for r in j["records"]:
            pc=r.get("primary_cluster")
            if pc is None: continue
            tot["con_pc"]+=1
            if (pc.get("vrp_mw") or 0)<0:
                tot["pc.vrp_mw<0"]+=1; neg.append((f.split("/")[-1],r["datetime_utc"],r["sensor"],pc.get("vrp_mw"),r.get("vrp_mw"),r.get("distance_class"),pc.get("centroid_dist_km"),pc.get("n_pixels"),r))
    print("##",d,dict(tot))
    if neg:
        res=correr([[{k:v for k,v in n[8].items() if k in ("primary_cluster","distance_class","vrp_mw","vrp_mir_mw","triggered_test1","vrp_vent_mw","t_max_k","sensor","f5_core_vrp_mw","anomaly_pixels","via_codigo_mirova","vrp_exceeds_sanity_cap","discarded_reason")},5.0] for n in neg])
        for n,p in zip(neg,res): print("  ",n[:8],"-> [summit,valid,art,disp,pub] =",p)
