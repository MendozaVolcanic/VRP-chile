import numpy as np, math, warnings; warnings.filterwarnings("ignore")
from a4 import *
nct=np.load("nct.npy"); z=np.load(B+"ciega_celdas.npz"); ok=z["ok"]
ex=nct<20; el=ELEV[idx[:,0],idx[:,1]]
imax=np.unravel_index(np.argmax(ELEV),ELEV.shape); dp=dist(LATf[flat],LONf[flat],(LAT[imax],LON[imax]))
print("celdas con <20 controles:",ex.sum(),"altura media %.0f min %.0f max %.0f"%(el[ex].mean(),el[ex].min(),el[ex].max()),"dist cima: mediana %.1f km; dentro de 3 km de la cima: %d"%(np.median(dp[ex]),(ex&(dp<3)).sum()))
print("celdas dentro de 3 km de la cima en total:",(dp<3).sum(),"excluidas de ok:",((dp<3)&~ok).sum())
print("excluidas por otra causa (ok False y nct>=20):",(~ok&~ex).sum())
print("altura >1800 m: n",(el>1800).sum(),"ok",(ok&(el>1800)).sum())
