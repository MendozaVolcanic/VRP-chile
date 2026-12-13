import numpy as np, math, warnings; warnings.filterwarnings("ignore")
from a4 import *
from datetime import datetime
d=np.load("D_indep.npz"); D=d["D"].astype(np.float64)
z=np.load(B+"ciega_celdas.npz"); nulo=z["nulo"]; ok=z["ok"]
ordn=np.array([datetime.fromisoformat(n).toordinal() for n in noche])
# grupo = plataforma, fase 16 dias, rango de cenit dentro de la noche y plataforma
key=[]
for i in range(P):
    mates=[j for j in range(P) if ordn[j]==ordn[i] and plat[j]==plat[i]]
    rk=sorted(mates,key=lambda j:cen[j]).index(i)
    key.append((plat[i],ordn[i]%16,rk))
ukey={k:n for n,k in enumerate(sorted(set(key)))}; g=np.array([ukey[k] for k in key]); G=len(ukey)
print("grupos",G,"pasadas por grupo mediana",np.median(np.bincount(g)))
# verificar que mismo grupo => mismo cenit
sd=[np.std(cen[g==k]) for k in range(G)]; print("std cenit dentro de grupo: media %.2f max %.2f"%(np.mean(sd),np.max(sd)))
S=np.flatnonzero(nulo)
def r2(labels):
    out=[]
    for i in S:
        x=D[i]; v=np.isfinite(x); 
        if v.sum()<100: continue
        x=x[v]; l=labels[v]; xm=x-x.mean()
        gm=np.bincount(l,weights=xm,minlength=G)/np.maximum(np.bincount(l,minlength=G),1)
        out.append((gm[l]**2).sum()/(xm**2).sum())
    return np.mean(out)
print("R2 por grupo de geometria (observado): %.4f"%r2(g))
rng=np.random.default_rng(5)
nul=[]
for r in range(20):
    # permutar etiquetas entre noches completas (mantener el mismo tamano de grupos)
    nul.append(r2(rng.permutation(g)))
print("R2 con etiquetas permutadas: media %.4f (max %.4f)"%(np.mean(nul),np.max(nul)))
# la mancha espacial: la media por grupo es similar entre celdas? correlacion del patron grupo-media entre celdas vecinas
