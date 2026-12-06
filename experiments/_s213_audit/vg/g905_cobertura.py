"""VG G-905: ¿hay records con el cráter sin posición (crater_sin_posicion True) cuando el centro de la grilla sí estaba a <5 km? (caso inverso del corte).
Pregunta 1: si el corte midiera mal, el caso de PCC sería desproporcionado frente a los demás volcanes. Pregunta 2: denominador por volcán y sensor impresos;
control positivo: debería haber algún crater_sin_posicion True en algún volcán (si todos dan 0, 'no hay' no distingue de 'no se guarda': se imprime también la presencia de la clave).
Ventana: toda la de data/mirova_equivalent en e956bd923."""
import json, subprocess, collections
BASE="e956bd92364a2f460b7097304c1cad1003b9fc8d"; REPO=r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
fam=lambda s:"MODIS" if s.startswith("MODIS") else ("V750" if s.endswith("_750") else "V375")
out=subprocess.run(["git","ls-tree","--name-only",BASE,"data/mirova_equivalent/"],cwd=REPO,capture_output=True,text=True).stdout.split("\n")
T=collections.defaultdict(collections.Counter)
for f in [x for x in out if x.endswith(".json")]:
    j=json.loads(subprocess.run(["git","show",f"{BASE}:{f}"],cwd=REPO,capture_output=True).stdout); vol=j["volcano"]
    for r in j["records"]:
        d=r.get("diag_codigo_mirova")
        if not d: continue
        k=(vol,fam(r["sensor"])); T[k]["con_diag"]+=1
        if "crater_sin_posicion" in d: T[k]["clave"]+=1
        if d.get("crater_sin_posicion") is True:
            T[k]["crater_sin_posicion"]+=1
            if r.get("primary_cluster") is not None: T[k]["...y_con_alertados_publicados"]+=1
for k in sorted(T):
    if T[k]["crater_sin_posicion"] or k[0].startswith("Puyehue"): print(k,dict(T[k]))
print("total crater_sin_posicion True:",sum(v["crater_sin_posicion"] for v in T.values()),"de",sum(v["con_diag"] for v in T.values()),"records con diag; con clave:",sum(v["clave"] for v in T.values()))
