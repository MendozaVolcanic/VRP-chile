# v504: tamano del sitio de Pages que arma pages-deploy.yml sobre el arbol de la base e956bd923 (blobs, sin comprimir).
# Replica: cp frontend/. ; cp data (menos 6 carpetas rm -rf) ; build_recent_json (agrega _recent, NO se replica: sin dato) ;
# latest_consolidado.csv, 01_05_2026_registro_vrp_consolidado.csv, imagenes.
# P1: si el sitio estuviera pasado del limite, ¿esto lo veria? Si, suma bytes de blobs de git de lo publicado.
# P2: control +: la suma de data/sombra_34 y data/historia_34 (excluidos) debe aparecer como bytes que NO entran; si da 0, el ls-tree no lee.
import subprocess,collections,sys
REPO="C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
out=subprocess.run(["git","-C",REPO,"ls-tree","-r","-l","e956bd92364a2f460b7097304c1cad1003b9fc8d"],capture_output=True,text=True,encoding="utf-8",errors="replace").stdout
tot=collections.Counter(); n=collections.Counter()
for ln in out.splitlines():
    meta,path=ln.split("\t",1); sz=meta.split()[-1]
    if sz=="-": continue
    sz=int(sz); p=path.split("/")
    if p[0]=="data": key="data/"+p[1]
    else: key=p[0]
    tot[key]+=sz; n[key]+=1
EXC={"data/sombra_34","data/sombra_codigo_mirova","data/guardia_k_modis","data/guardia_k_viirs","data/historia_34"}
pub=0
print("== data/* por carpeta (MB, archivos) y si entra al sitio ==")
for k,v in sorted(tot.items(),key=lambda kv:-kv[1]):
    if k.startswith("data/") :
        entra=k not in EXC
        if v>5e6: print("%-40s %8.1f MB %6d arch  %s"%(k,v/1e6,n[k],"PUBLICA" if entra else "excluida"))
data_pub=sum(v for k,v in tot.items() if k.startswith("data/") and k not in EXC)
data_exc=sum(v for k,v in tot.items() if k in EXC)
fe=tot["frontend"]; img=tot.get("imagenes",0); csv=sum(sz for ln in [0] for sz in [0])
print("\ndata publicada %.1f MB | data excluida %.1f MB | frontend %.1f MB | imagenes %.1f MB"%(data_pub/1e6,data_exc/1e6,fe/1e6,img/1e6))
print("TOTAL aprox del sitio sin _recent y sin los 2 CSV: %.1f MB (%.3f GB)"%((data_pub+fe+img)/1e6,(data_pub+fe+img)/1e9))
print("por nombre: carpetas de data/ que empiezan con _ (experimentos) publicadas: %.1f MB"%(sum(v for k,v in tot.items() if k.startswith("data/_") and k not in EXC)/1e6))
print("data/* NO excluidas y NO usadas por el tablero (tablero lee mirova_equivalent, mirova, experimental_v2, alerts):")
usadas={"data/mirova_equivalent","data/mirova","data/experimental_v2","data/alerts"}
print(" %.1f MB"%(sum(v for k,v in tot.items() if k.startswith("data/") and k not in EXC and k not in usadas)/1e6))
