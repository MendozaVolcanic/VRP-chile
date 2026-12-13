import numpy as np, math, warnings; warnings.filterwarnings("ignore")
from a4 import *
d=np.load("D_indep.npz"); D=d["D"].astype(np.float64)
z=np.load(B+"ciega_celdas.npz"); nulo=z["nulo"]; cand=z["cand"]; m=np.nanmean(D,1)
dN=(LATf[flat]-CEN[0])*111.2; dE=(LONf[flat]-CEN[1])*111.2*math.cos(math.radians(CEN[0]))
for nm,v in (("dN (sur negativo)",dN),("dE (oeste negativo)",dE)):
    print(nm)
    for lo in range(-11,11,2):
        s=nulo&(v>=lo)&(v<lo+2); print("  [%3d,%3d) n %3d m media %+.3f p95 %+.3f max %+.3f"%(lo,lo+2,s.sum(),m[s].mean(),np.percentile(m[s],95),m[s].max()))
r=np.hypot(dN,dE)
print("radial")
for lo in range(0,16,3):
    s=nulo&(r>=lo)&(r<lo+3); print("  r [%d,%d) n %d m media %+.3f p95 %+.3f"%(lo,lo+3,s.sum(),m[s].mean(),np.percentile(m[s],95)))
# distancia a cima DEM Puyehue
imax=np.unravel_index(np.argmax(ELEV),ELEV.shape); top=(LAT[imax],LON[imax])
dp=dist(LATf[flat],LONf[flat],top)
print("distancia a la cima del DEM (Puyehue)")
for lo in (0,1,2,3,4,6,10):
    hi={0:1,1:2,2:3,3:4,4:6,6:10,10:30}[lo]; s=nulo&(dp>=lo)&(dp<hi); 
    if s.sum(): print("  [%d,%d) km n %d m media %+.3f p95 %+.3f max %+.3f"%(lo,hi,s.sum(),m[s].mean(),np.percentile(m[s],95),m[s].max()))
# candidatas nulo: m por mes
meses=np.array([n[:7] for n in noche])
cells=[3414,3413,3374,3373,3411,3412,3366]
ref=[i for i in range(N) if nulo[i]]
print("m por mes: celdas candidatas nulo (promedio) | nulo general | Sopas | Crater")
iS=np.argmin(dist(LATf[flat],LONf[flat],CEN)); iC=np.argmin(dist(LATf[flat],LONf[flat],VENT))
for mm in sorted(set(meses)):
    s=meses==mm
    print(mm,"%+.2f | %+.2f | %+.2f | %+.2f"%(np.nanmean(D[cells][:,s]),np.nanmean(D[ref][:,s]),np.nanmean(D[iS][s]),np.nanmean(D[iC][s])))
# d separados I04 e I05 en esas celdas (d de BT4 y BT5 contra mediana de controles)
def dvar(V,i):
    cc=controls(i); x5=I5[:,cc]; med5=np.nanmedian(x5,1); okc=np.isfinite(x5)&(x5>=med5[:,None]-8)
    med=np.nanmedian(np.where(okc,V[:,cc],np.nan),1); xc5=I5[:,flat[i]]; v=np.isfinite(xc5)&(xc5>=med5-8)&(okc.mean(1)>=0.5)
    return np.where(v,V[:,flat[i]]-med,np.nan)
for i in (3414,3413,3374,iS,iC):
    d4=dvar(I4,i); d5=dvar(I5,i); print("celda",i,"d(BT4) %+.2f d(BT5) %+.2f d(X) %+.2f"%(np.nanmean(d4),np.nanmean(d5),np.nanmean(D[i])))
print("nulo medio: d(BT4) d(BT5):",np.nanmean([np.nanmean(dvar(I4,i)) for i in ref[::40]]),np.nanmean([np.nanmean(dvar(I5,i)) for i in ref[::40]]))
