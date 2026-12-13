import numpy as np, json
B="C:/Users/nmend/AppData/Local/Temp/claude/s/882520156819/scratchpad/busqueda_ciega/"
z=np.load(B+"ciega_celdas.npz")
m,ok,nulo,cand,bh=z["m"],z["ok"],z["nulo"],z["cand"],z["bh"]
nm=m[nulo]; print("nulo max m",nm.max(), "n cells ok with m>nulo max:",(ok&(m>nm.max())).sum())
print("min p posible",1/(nulo.sum()+1),"umbral BH rango1",0.05/ok.sum(),"rango k para p min:",np.ceil(1/(nulo.sum()+1)/(0.05/ok.sum())))
srt=np.sort(m[ok])[::-1][:30]; print("top30 m (ok):",np.round(srt,2))
# cuantas celdas ok con m>=1 etc
for t in (0.3,0.4,0.5,0.6,0.7): print(t,(ok&(m>t)).sum(),"nulo:",(nulo&(m>t)).sum())
# gaussian approx p-values: with null mean/std
from scipy.stats import norm
mu,sd=nm.mean(),nm.std(); print(mu,sd)
p=norm.sf((m-mu)/sd); 
pk=np.sort(p[ok]); n=len(pk); k=np.arange(1,n+1)
print("BH normal-approx rejections", (pk<=0.05*k/n).nonzero()[0].max()+1 if (pk<=0.05*k/n).any() else 0)
# mismatch of cand vs top m
print("cand m sorted",np.round(np.sort(m[cand])[::-1],2))
res=json.load(open(B+"ciega_resumen.json"))
print([ (s["lat"],s["celdas"]) for s in res["sitios"]])
# water / forest geojson types
for nm_ in ("agua","vegetacion"):
    gj=json.load(open(f"D:/vrp-trabajo/temporales/s221/areas/{'datos/' if nm_=='agua' else ''}{nm_}/PuyehueCordonCaulle.geojson",encoding="utf-8"))
    from collections import Counter
    print(nm_,len(gj["features"]),Counter(f["geometry"]["type"] for f in gj["features"]))
