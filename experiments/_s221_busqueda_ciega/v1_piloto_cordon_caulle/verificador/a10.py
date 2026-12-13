import numpy as np, math, warnings; warnings.filterwarnings("ignore")
from a4 import *
d=np.load("D_indep.npz"); D=d["D"].astype(np.float64)
z=np.load(B+"ciega_celdas.npz"); ok=z["ok"]; nulo=z["nulo"]; cand=z["cand"]; m=z["m"]; mA=z["mA"]; mB=z["mB"]; f=z["f"]
nm=np.sort(m[nulo]); L=len(nm)
p=np.zeros(N); p[ok]=(L-np.searchsorted(nm,m[ok],side="left"))/L   # literal del preregistro: fraccion de nulas con m >= m(c)
po=np.sort(p[ok]); n=len(po); k=np.arange(1,n+1); passk=po<=0.05*k/n
kmax=np.flatnonzero(passk).max()+1 if passk.any() else 0
print("BH literal (p puede ser 0): rechaza",kmax,"celdas; celdas con p=0:",(p[ok]==0).sum())
# cuales
thr=po[kmax-1] if kmax else None
bhl=ok&(p<=thr) if kmax else np.zeros(N,bool)
print("BH literal cae en:",[(round(LATf[flat[i]],4),round(LONf[flat[i]],4),round(m[i],2),bool(cand[i])) for i in np.flatnonzero(bhl)])
print("rango1 umbral",0.05/n,"p minimo floor",1/(L+1))
# sensibilidad de conjunto: 'todo el cand' en un cruce: cuantas de las 27 cand estan en 8 celdas
# robustez con splits aleatorios por noche
nights=np.array(sorted(set(noche))); rng=np.random.default_rng(11)
valid=np.isfinite(D); fpos=np.nansum(D>0,1)/valid.sum(1)
named={"Crater2011":VENT,"LasSopas":CEN,"ElAzufral":(-40.5456,-72.1710),"LosVenados":(-40.47244,-72.19473),"Trahuilco":(-40.45212,-72.2547)}
def near(q): return int(np.argmin(dist(LATf[flat],LONf[flat],q)))
nb={n_:set(np.flatnonzero((np.abs(idx[:,0]-idx[near(q),0])<=1)&(np.abs(idx[:,1]-idx[near(q),1])<=1))) for n_,q in named.items()}
agua=None
hits={n_:0 for n_ in named}; nul=[]; R=300
for r in range(R):
    pick=set(rng.choice(nights,84,replace=False)); mk=np.array([x in pick for x in noche])
    nA=(valid&mk).sum(1); nB=(valid&~mk).sum(1); okk=(nA>=40)&(nB>=40)
    A=np.nanmean(np.where(mk,D,np.nan),1); Bm=np.nanmean(np.where(~mk,D,np.nan),1)
    n2=nulo&okk; QA,QB=np.percentile(A[n2],99.5),np.percentile(Bm[n2],99.5)
    c=okk&(A>QA)&(Bm>QB)&(f>=0.6)
    for n_ in named: hits[n_]+=bool(set(np.flatnonzero(c))&nb[n_])
    nul.append((c&nulo).sum())
print("splits aleatorios: frecuencia de SALE:",{k_:v/R for k_,v in hits.items()},"| nulo cand celdas media %.1f rango %d-%d"%(np.mean(nul),min(nul),max(nul)))
print("Los Venados paridad: mA %.4f vs QA 0.4972"%mA[near(named['LosVenados'])])
