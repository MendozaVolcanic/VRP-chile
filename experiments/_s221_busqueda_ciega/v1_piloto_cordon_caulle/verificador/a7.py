import numpy as np, math, warnings, json; warnings.filterwarnings("ignore")
from a4 import *
d=np.load("D_indep.npz"); D=d["D"].astype(np.float64)
z=np.load(B+"ciega_celdas.npz"); ok=z["ok"]; nulo=z["nulo"]; cand=z["cand"]; m0=np.nanmean(D,1)
ext=(dist(LAT,LON,CEN)<=16)&np.isfinite(I5[0].reshape(H,W))  # circulo de 16 km con dato
print("celdas con dato en el circulo 16 km:",ext.sum(),"vs caja:",cub.sum())
# cobertura real de datos por celda (fraccion de pasadas con I5 finito)
cov=np.isfinite(I5).mean(0).reshape(H,W)
ext=(dist(LAT,LON,CEN)<=16)&(cov>0.95)
print("celdas con >95% datos en 16 km:",ext.sum())
m1=np.full(N,np.nan); D1=np.full((N,P),np.nan)
for i in range(N):
    cc=controls(i,box=ext); 
    D1[i]=Dcell(i,cc)
m1=np.nanmean(D1,1)
valid=np.isfinite(D1); nA=(valid&par).sum(1); nB=(valid&~par).sum(1)
mA1=np.nanmean(np.where(par,D1,np.nan),1); mB1=np.nanmean(np.where(~par,D1,np.nan),1)
np.savez_compressed("D_ext.npz",D1=D1)
okk=(nA>=40)&(nB>=40)
print("celdas ok con controles extendidos",okk.sum())
f,k=idx[:,0],idx[:,1]; dN=(LATf[flat]-CEN[0])*111.2
# nulo y umbrales con controles extendidos (mismo nulo)
n2=nulo&okk
QA,QB=np.percentile(mA1[n2],99.5),np.percentile(mB1[n2],99.5)
fpos=np.nansum(D1>0,1)/np.maximum(valid.sum(1),1)
c2=n2&(mA1>QA)&(mB1>QB)&(fpos>=0.6)
print("controles extendidos: QA %.3f QB %.3f; nulo celdas que cumplen primario: %d (con caja: %d)"%(QA,QB,c2.sum(),(nulo&cand).sum()))
print("corr A,B nulo ext %.3f"%np.corrcoef(mA1[n2],mB1[n2])[0,1])
# franja sur
for nm,s in (("franja sur dN<-10",nulo&(dN<-10)),("resto nulo",nulo&(dN>=-10))):
    print(nm,"n",s.sum(),"m caja media %.3f p95 %.3f | m extendido media %.3f p95 %.3f"%(m0[s].mean(),np.percentile(m0[s],95),np.nanmean(m1[s]),np.nanpercentile(m1[s],95)))
for i in np.flatnonzero(nulo&cand): print(i,round(LATf[flat[i]],4),round(LONf[flat[i]],4),"m caja %.2f -> ext %.2f ; nctrl caja %d ext %d"%(m0[i],m1[i],len(controls(i)),len(controls(i,box=ext))))
# todo: las 7 celdas nulo cand: sigue sobre umbral?
print("de las 7 celdas nulas del primario, cuantas siguen cumpliendo con controles extendidos:",(c2&cand).sum())
# conocidos
for nm,q in {"Crater":VENT,"Sopas":CEN,"Azufral":(-40.5456,-72.1710)}.items():
    dd=dist(LATf[flat],LONf[flat],q); i=np.argmin(dd); print(nm,"m caja %.2f ext %.2f"%(m0[i],m1[i]))
