import numpy as np, math, warnings; warnings.filterwarnings("ignore")
from a4 import *
d=np.load("D_indep.npz"); D=d["D"].astype(np.float64)
z=np.load(B+"ciega_celdas.npz"); ok=z["ok"]; nulo=z["nulo"]; cand=z["cand"]
valid=np.isfinite(D)
def half_stats(mask):
    A=np.nanmean(np.where(mask,D,np.nan),1); Bm=np.nanmean(np.where(~mask,D,np.nan),1); return A,Bm
def both_exceed(A,Bm,sel=nulo):
    qa,qb=np.percentile(A[sel],99.5),np.percentile(Bm[sel],99.5)
    return int((sel&(A>qa)&(Bm>qb)).sum()),qa,qb,np.corrcoef(A[sel],Bm[sel])[0,1],A[sel].std(),Bm[sel].std()
print("paridad:",both_exceed(*half_stats(par)))
nights=np.array(sorted(set(noche))); rng=np.random.default_rng(7)
res=[]
for r in range(300):
    pick=set(rng.choice(nights,len(nights)//2,replace=False)); mk=np.array([n in pick for n in noche])
    res.append(both_exceed(*half_stats(mk)))
res=np.array(res)
print("split aleatorio por noche: both mean %.2f (min %d max %d); corr mean %.3f; QA mean %.3f QB mean %.3f; std ratio A/B mean %.2f range %.2f-%.2f"%(res[:,0].mean(),res[:,0].min(),res[:,0].max(),res[:,3].mean(),res[:,1].mean(),res[:,2].mean(),(res[:,4]/res[:,5]).mean(),(res[:,4]/res[:,5]).min(),(res[:,4]/res[:,5]).max()))
print("paridad std ratio",both_exceed(*half_stats(par))[4]/both_exceed(*half_stats(par))[5])
# otros splits: primera mitad vs segunda mitad (estacional), plataforma
mk=noche<"2026-03-08"; print("temporal 1a/2a mitad:",both_exceed(*half_stats(mk)))
mk=plat=="VJ1"; print("plataforma VJ1/VJ2:",both_exceed(*half_stats(mk)))
mk=cen<=np.median(cen); print("cenit bajo/alto:",both_exceed(*half_stats(mk)))
# pasadas pesadas: std espacial por pasada en nulo
sd=np.nanstd(D[nulo],0); print("std espacial por pasada: mediana %.2f; max %.2f; p95 %.2f"%(np.median(sd),sd.max(),np.percentile(sd,95)))
sdA,sdB=np.nanmean(sd[par]),np.nanmean(sd[~par]); print("std espacial medio pares %.3f impares %.3f"%(sdA,sdB))
# varianza de la media por mitad esperada por ruido: var persistente vs ruido
A,Bm=half_stats(par)
print("var A %.4f var B %.4f cov %.4f"%(A[nulo].var(),Bm[nulo].var(),np.cov(A[nulo],Bm[nulo])[0,1]))
print("regresion A sobre B pendiente",np.polyfit(Bm[nulo],A[nulo],1))
# pasadas con mayor contribucion
contrib=np.nanmean(np.abs(D[nulo]-np.nanmean(D[nulo],1,keepdims=True)),0)
o=np.argsort(sd)[::-1][:8]; print("pasadas std alto:",[(noche[i],plat[i],round(cen[i]),round(sd[i],2)) for i in o])
