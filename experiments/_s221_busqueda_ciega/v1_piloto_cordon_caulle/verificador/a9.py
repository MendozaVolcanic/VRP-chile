import numpy as np, math, warnings; warnings.filterwarnings("ignore")
from a4 import *
d=np.load("D_indep.npz"); D=d["D"].astype(np.float64)
z=np.load(B+"ciega_celdas.npz"); nulo=z["nulo"]; cand=z["cand"]; m=np.nanmean(D,1)
def dvar(V,i):
    cc=controls(i); x5=I5[:,cc]; med5=np.nanmedian(x5,1); okc=np.isfinite(x5)&(x5>=med5[:,None]-8)
    med=np.nanmedian(np.where(okc,V[:,cc],np.nan),1); xc5=I5[:,flat[i]]; v=np.isfinite(xc5)&(xc5>=med5-8)&(okc.mean(1)>=0.5)
    return np.where(v,V[:,flat[i]]-med,np.nan)
def near(q): return int(np.argmin(dist(LATf[flat],LONf[flat],q)))
named={"Crater2011":VENT,"LasSopas":CEN,"ElAzufral":(-40.5456,-72.1710),"LosVenados":(-40.47244,-72.19473),"Trahuilco":(-40.45212,-72.2547)}
print("celda: m, d(BT4), d(BT5)")
for n,q in named.items():
    i=near(q); print(n,"%+.2f %+.2f %+.2f"%(m[i],np.nanmean(dvar(I4,i)),np.nanmean(dvar(I5,i))))
cn=[i for i in np.flatnonzero(nulo&cand)]
a4_=[];a5_=[]
for i in cn:
    x4,x5=np.nanmean(dvar(I4,i)),np.nanmean(dvar(I5,i)); a4_.append(x4);a5_.append(x5); print("nulo cand",i,"m %+.2f d4 %+.2f d5 %+.2f"%(m[i],x4,x5))
print("promedio 7 nulo cand: d4 %+.2f d5 %+.2f"%(np.mean(a4_),np.mean(a5_)))
# en todo el nulo: relacion m vs d(BT5)
rng=np.random.default_rng(3); ref=np.flatnonzero(nulo); smp=rng.choice(ref,400,replace=False)
d4s=np.array([np.nanmean(dvar(I4,i)) for i in smp]); d5s=np.array([np.nanmean(dvar(I5,i)) for i in smp])
print("nulo (400 celdas): corr(m,d5) %.2f corr(m,d4) %.2f; media d4 %+.2f d5 %+.2f; d5 p5 %+.2f"%(np.corrcoef(m[smp],d5s)[0,1],np.corrcoef(m[smp],d4s)[0,1],d4s.mean(),d5s.mean(),np.percentile(d5s,5)))
# noches de verano vs invierno para Sopas ya conocido; ahora la serie 'ventana principal' vs julio-ago no disponible en este cache? usar todo el cache
