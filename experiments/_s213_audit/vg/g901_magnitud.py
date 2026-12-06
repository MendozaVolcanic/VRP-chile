"""VG G-901: MAGNITUD de lo que suma un alertado sin fondo. Un píxel sin fondo aporta su radiancia entera L; uno con fondo aporta L - Lbk.
Para saber cuánto infla, se mide el 'fondo equivalente por píxel' = (L_bk / npix) * COEF del sensor, en los records publicados CON fondo
completo (L_bk>0). Control: si el fondo equivalente fuera ~0, el sesgo sería irrelevante; la medición lo vería.
Denominador: records con primary_cluster no nulo y L_bk>0 de data/mirova_equivalent en e956bd923 (ventana completa del JSON).
Compara además con el vrp_mw publicado de los 13 records con L_bk==0 (el pico del sesgo es ese fondo equivalente)."""
import json, subprocess, statistics as st
BASE="e956bd92364a2f460b7097304c1cad1003b9fc8d"; REPO=r"C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile"
COEF={"V750":1.97e7*0.5625/1e6,"MODIS":1.89e7/1e6,"V375":1.80e7*0.140625/1e6}
def fam(s):
    s=s or ""
    return "MODIS" if s.startswith("MODIS") else ("V750" if s.endswith("_750") else "V375")
out=subprocess.run(["git","ls-tree","--name-only",BASE,"data/mirova_equivalent/"],cwd=REPO,capture_output=True,text=True).stdout.split("\n")
vals={"V750":[], "MODIS":[], "V375":[]}; rel={"V750":[], "MODIS":[], "V375":[]}
for f in [x for x in out if x.endswith(".json")]:
    j=json.loads(subprocess.run(["git","show",f"{BASE}:{f}"],cwd=REPO,capture_output=True).stdout)
    for r in j["records"]:
        if r.get("primary_cluster") is None: continue
        d=r.get("diag_codigo_mirova") or {}; lbk=d.get("L_bk"); n=r.get("n_anomalous_pixels") or 0
        if not lbk or lbk<=0 or n<=0: continue
        k=fam(r["sensor"]); bgpp=lbk/n*COEF[k]; vals[k].append(bgpp)
        v=r.get("vrp_mw") or 0
        if v>0: rel[k].append(bgpp/(v))
for k in vals:
    a=sorted(vals[k]); 
    if not a: continue
    q=lambda p:a[int(p*(len(a)-1))]
    print(k,"n",len(a),"fondo_equivalente_por_pixel_MW p10/p50/p90 =",round(q(.1),3),round(q(.5),3),round(q(.9),3),"| cociente fondo_pp/vrp_publicado mediana",round(st.median(rel[k]),2))
