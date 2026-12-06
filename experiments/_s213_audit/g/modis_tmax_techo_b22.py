"""¿Se amontona la temperatura máxima de los records MODIS de la vía bajo la saturación de la banda 22 (~331 K)?
Uso: python modis_tmax_techo_b22.py <repo> <commit>. Lee data/mirova_equivalent/*.json con git show (uno a la vez).
Control positivo: VIIRS 375 debe amontonarse bajo su propio techo (I4 satura cerca de 367 K, LUT 361,77 K), porque
ahí la saturación deja la radiancia en el techo sin bandera; VIIRS 750 (M13 hasta 634 K) no debe amontonarse."""
import io, json, subprocess, sys
import numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
repo, commit = sys.argv[1], sys.argv[2]
def git(*a): return subprocess.run(["git","-C",repo,*a],capture_output=True,check=True).stdout
arch=[l.split("\t")[1] for l in git("ls-tree",commit,"data/mirova_equivalent/").decode().splitlines() if l.endswith(".json")]
fam=lambda s:"MODIS" if s.startswith("MODIS") else ("VIIRS750" if s.endswith("_750") else "VIIRS375")
T={"MODIS":[],"VIIRS750":[],"VIIRS375":[]}; top=[]
for a in arch:
    for r in json.loads(git("show",f"{commit}:{a}"))["records"]:
        if r.get("via_codigo_mirova") is True and isinstance(r.get("t_max_k"),(int,float)):
            f=fam(str(r.get("sensor"))); T[f].append(r["t_max_k"])
            if f=="MODIS": top.append((r["t_max_k"],r.get("vrp_mw"),r.get("n_anomalous_pixels"),a.split("/")[-1][:-5],r.get("datetime_utc"),r.get("sensor")))
for f,v in T.items():
    v=np.array(v); print(f,"n",v.size,"max",v.max().round(2),"p99",np.percentile(v,99).round(2),
      "en_[max-3,max]",int((v>=v.max()-3).sum()),"en_[max-10,max-3)",int(((v>=v.max()-10)&(v<v.max()-3)).sum()))
    h,e=np.histogram(v,bins=np.arange(np.floor(v.max())-40,np.floor(v.max())+3,3)); print("  hist",list(zip(e[:-1].astype(int).tolist(),h.tolist())))
for t in sorted(top,reverse=True)[:15]: print("MODIS top",t)
