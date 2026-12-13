import numpy as np, math
B="C:/Users/nmend/AppData/Local/Temp/claude/s/882520156819/scratchpad/busqueda_ciega/"
z=np.load(B+"ciega_celdas.npz")
d=np.load("D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/dem_grilla375.npz")
print({k:d[k].shape for k in d.files})
LAT,LON,ELEV=d["lat"],d["lon"],d["elev"]
print("lat[0,0],lat[-1,0]",LAT[0,0],LAT[-1,0],"lon[0,0],lon[0,-1]",LON[0,0],LON[0,-1])
print("nan elev",np.isnan(ELEV).sum())
lat,lon,m,mA,mB,f,ok,nulo,cand,nA,nB=[z[k] for k in "lat lon m mA mB f ok nulo cand nA nB".split()]
print(len(lat), ok.sum(), nulo.sum(), cand.sum())
n=nulo
print("corr mA,mB nulo", np.corrcoef(mA[n],mB[n])[0,1])
from scipy.stats import spearmanr
print("spearman", spearmanr(mA[n],mB[n]))
QA,QB=np.percentile(mA[n],99.5),np.percentile(mB[n],99.5)
print(QA,QB)
print("nulo std mA, mB",mA[n].std(),mB[n].std(),"mean",mA[n].mean(),mB[n].mean(),"median",np.median(mA[n]),np.median(mB[n]))
print("percentiles A",np.percentile(mA[n],[50,90,99,99.5,100]))
print("percentiles B",np.percentile(mB[n],[50,90,99,99.5,100]))
both=n&(mA>QA)&(mB>QB)
print("nulo cells both exceed (sin f):",both.sum(), " con f>=.6:", (both&(f>=.6)).sum())
print("exceed A only",(n&(mA>QA)).sum(),"B only",(n&(mB>QB)).sum())
# expected under independence & under perfect corr
print("expected indep", n.sum()*0.005*0.005, "perfect", n.sum()*0.005)
# permutation within nulo: shuffle mB -> expected both
rng=np.random.default_rng(1)
cnt=[(( mA[n]>QA)&(rng.permutation(mB[n])>QB)).sum() for _ in range(5000)]
print("perm mean both",np.mean(cnt))
# gaussian copula expected with the rho
rho=np.corrcoef(mA[n],mB[n])[0,1]
from scipy.stats import norm, multivariate_normal
zz=norm.ppf(0.995)
p=multivariate_normal(mean=[0,0],cov=[[1,rho],[rho,1]]).cdf([-zz,-zz])
# P(both > z)= P(both < -z) by symmetry
print("gauss copula expected both", p*n.sum(), "rho",rho)
