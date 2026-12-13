import numpy as np, math, warnings, json; warnings.filterwarnings("ignore")
from a4 import *
d=np.load("D_indep.npz"); D=d["D"].astype(np.float64)
z=np.load(B+"ciega_celdas.npz"); ok=z["ok"]; nulo=z["nulo"]; cand=z["cand"]; m=np.nanmean(D,1)
# covariables
gfila,gx=np.gradient(ELEV,375.0); gn=-gfila; slope=np.degrees(np.arctan(np.hypot(gx,gn)))
asp=(np.degrees(np.arctan2(-gx,-gn))+360)%360
northness=np.cos(np.radians(asp))*(slope>3)
ctr=[controls(i) for i in range(N)]
nct=np.array([len(c) for c in ctr])
f,k=idx[:,0],idx[:,1]
el=ELEV[f,k]; sl=slope[f,k]; nn=northness[f,k]
dedge=np.minimum(12-np.maximum(dlat[f,k],dlon[f,k]),99)
# asimetria de controles: distancia del centroide de controles al punto
asim=np.array([np.hypot((LATf[c]-LATf[flat[i]]).mean()*111.2,(LONf[c]-LONf[flat[i]]).mean()*111.2*0.76) if len(c)>0 else np.nan for i,c in enumerate(ctr)])
# dem local std (rugosidad)
from scipy.ndimage import generic_filter
rug=generic_filter(ELEV,np.std,size=3)[f,k]
sel=nulo
def corr(a,b): 
    mk=sel&np.isfinite(a)&np.isfinite(b); return np.corrcoef(a[mk],b[mk])[0,1]
print("corr con m en nulo: altura %.2f pendiente %.2f northness %.2f dist_borde %.2f asimetria_ctrl %.2f n_ctrl %.2f rugosidad %.2f"%(corr(el,m),corr(sl,m),corr(nn,m),corr(dedge,m),corr(asim,m),corr(nct,m),corr(rug,m)))
# regresion multiple
import numpy.linalg as la
Xr=np.column_stack([np.ones(N),(el-el[sel].mean())/el[sel].std(),(sl-sl[sel].mean())/sl[sel].std(),nn,(asim-np.nanmean(asim[sel]))/np.nanstd(asim[sel]),(rug-rug[sel].mean())/rug[sel].std()])
mk=sel&np.isfinite(Xr).all(1)
beta,*_=la.lstsq(Xr[mk],m[mk],rcond=None); r2=1-((m[mk]-Xr[mk]@beta)**2).sum()/((m[mk]-m[mk].mean())**2).sum()
print("regresion m ~ altura,pendiente,northness,asimetria,rugosidad: beta",np.round(beta,3),"R2 %.3f"%r2)
# cuantiles por altura
for lo,hi in ((1000,1300),(1300,1500),(1500,1600),(1600,1700),(1700,2200)):
    s=sel&(el>=lo)&(el<hi); print("altura",lo,hi,"n",s.sum(),"m media %.3f p95 %.3f max %.3f"%(m[s].mean(),np.percentile(m[s],95),m[s].max()) if s.sum() else "")
# celdas nulas con m alto: listar top 12 con covariables
o=np.argsort(np.where(nulo,m,-9))[::-1][:14]
print("TOP nulo: i lat lon m elev slope dN dE n_ctrl asim cand")
for i in o: print(i,round(LATf[flat[i]],4),round(LONf[flat[i]],4),round(m[i],2),round(el[i]),round(sl[i],1),round((LATf[flat[i]]-CEN[0])*111.2,1),round((LONf[flat[i]]-CEN[1])*84.5,1),nct[i],round(asim[i],1),bool(cand[i]))
# cobertura de distancias al DEM max (Puyehue)
imax=np.unravel_index(np.argmax(ELEV),ELEV.shape); print("dem max",ELEV[imax],LAT[imax],LON[imax])
for i in o[:8]: print(i,"dist a cima DEM %.2f km"%dist(LATf[flat[i]],LONf[flat[i]],(LAT[imax],LON[imax])))
np.save("nct.npy",nct); np.save("asim.npy",asim)
# n cells en nulo con n ctrl<50 y su m
for lo,hi in ((20,50),(50,100),(100,200),(200,400),(400,900)):
    s=sel&(nct>=lo)&(nct<hi); print("n_ctrl",lo,hi,"n",s.sum(),"std m %.3f"%m[s].std() if s.sum()>3 else "")
