import numpy as np, math, warnings; warnings.filterwarnings("ignore")
from a4 import *
from datetime import datetime
d=np.load("D_indep.npz"); D=d["D"].astype(np.float64)
z=np.load(B+"ciega_celdas.npz"); nulo=z["nulo"]
ordn=np.array([datetime.fromisoformat(n).toordinal() for n in noche])
# zenit de cada pasada por plataforma y ordinal
for pl in ("VJ1","VJ2"):
    s=np.flatnonzero(plat==pl); 
    # por noche: lista de zeniths
    byn={}
    for i in s: byn.setdefault(ordn[i],[]).append(round(cen[i],1))
    ks=sorted(byn)[:20]; print(pl,[ (k-ks[0],byn[k]) for k in ks[:18]])
