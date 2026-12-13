# Verificador: reimplementacion independiente y vectorizada de D, mitades, nulo y diagnosticos.
import numpy as np, math, json, sys, os
from datetime import datetime
B="C:/Users/nmend/AppData/Local/Temp/claude/s/882520156819/scratchpad/busqueda_ciega/"
dem=np.load("D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/dem_grilla375.npz")
LAT,LON,ELEV=dem["lat"],dem["lon"],dem["elev"]
H,W=LAT.shape
c=np.load("campos_todos.npz")
noche=c["noche"]; plat=c["plat"]; cen=c["cenit"]
sel=(noche>="2025-12-15")&(noche<="2026-05-31")
print("pasadas ventana",sel.sum())
X=c["X"][sel].reshape(sel.sum(),-1).astype(np.float64); I5=c["I5"][sel].reshape(sel.sum(),-1).astype(np.float64); I4=c["I4"][sel].reshape(sel.sum(),-1).astype(np.float64)
noche=noche[sel]; plat=plat[sel]; cen=cen[sel]
par=np.array([datetime.fromisoformat(n).toordinal()%2==0 for n in noche])
P=len(noche)
print("pares",par.sum(),"impares",(~par).sum(),"noches",len(set(noche)),"pares noches",len(set(noche[par])),"impares",len(set(noche[~par])))
for nm,msk in (("pares",par),("impares",~par)):
    print(nm,"cenit mediana %.1f media %.1f; frac>40: %.2f; VJ1 %d VJ2 %d"%(np.median(cen[msk]),cen[msk].mean(),(cen[msk]>40).mean(),(plat[msk]=="VJ1").sum(),(plat[msk]=="VJ2").sum()))
# pasadas por noche
from collections import Counter
print("pasadas por noche",Counter(Counter(noche).values()))
# distribucion de cenit por (par) y por mes
def dist(la,lo,p): return np.hypot((la-p[0])*111.2,(lo-p[1])*111.2*math.cos(math.radians(p[0])))
CEN=(-40.495410,-72.160323)
DORSCH=[(-40.4954,-72.1608),(-40.4724,-72.1947),(-40.4521,-72.2547),(-40.5359,-72.1493),(-40.5456,-72.1710)]
FOCOS=[(-40.53,-72.145),(-40.55,-72.17)]; VENT=(-40.525499,-72.146137)
dlat=np.abs(LAT-CEN[0])*111.2; dlon=np.abs(LON-CEN[1])*111.2*math.cos(math.radians(CEN[0]))
interior=(dlat<=11)&(dlon<=11); cub=(dlat<=12)&(dlon<=12)
idx=np.argwhere(interior); flat=idx[:,0]*W+idx[:,1]; N=len(idx)
lc=np.ones((H,W),bool)
for q in DORSCH+FOCOS: lc&=dist(LAT,LON,q)>=1.5
lc&=dist(LAT,LON,VENT)>=4
LATf,LONf,ELf=LAT.ravel(),LON.ravel(),ELEV.ravel()
def controls(i,box=cub):
    f,k=idx[i]; d=dist(LAT,LON,(LAT[f,k],LON[f,k]))
    m=box&lc&(np.abs(ELEV-ELEV[f,k])<=100)&(d>=4)&(d<=12)
    return np.flatnonzero(m.ravel())
def Dcell(i,cc):
    if len(cc)<20: return np.full(P,np.nan)
    x5=I5[:,cc]; med5=np.nanmedian(x5,1)
    okc=np.isfinite(x5)&(x5>=med5[:,None]-8)
    cx=np.where(okc,X[:,cc],np.nan)
    medX=np.nanmedian(cx,1)
    xc5=I5[:,flat[i]]
    v=np.isfinite(xc5)&(xc5>=med5-8)&(okc.mean(1)>=0.5)
    return np.where(v,X[:,flat[i]]-medX,np.nan)
if __name__=="__main__":
    import warnings; warnings.filterwarnings("ignore")
    D=np.full((N,P),np.nan,np.float32)
    ctr=[]
    for i in range(N):
        cc=controls(i); ctr.append(cc); D[i]=Dcell(i,cc)
    np.savez_compressed("D_indep.npz",D=D,idx=idx,flat=flat,par=par,noche=noche,plat=plat,cen=cen)
    z=np.load(B+"ciega_celdas.npz")
    valid=np.isfinite(D); nA=(valid&par).sum(1); nB=(valid&~par).sum(1)
    mA=np.nanmean(np.where(par,D,np.nan),1); mB=np.nanmean(np.where(~par,D,np.nan),1); m=np.nanmean(D,1)
    ok=(nA>=40)&(nB>=40)
    print("ok iguales",(ok==z["ok"]).all(),"max|dm|",np.nanmax(np.abs(m-z["m"])[ok]),"max|dmA|",np.nanmax(np.abs(mA-z["mA"])[ok]),"max|dmB|",np.nanmax(np.abs(mB-z["mB"])[ok]))
    fpos=np.nansum(D>0,1)/valid.sum(1); print("max|df|",np.nanmax(np.abs(fpos-z["f"])[ok]))
