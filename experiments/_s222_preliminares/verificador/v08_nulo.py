import pandas as pd,numpy as np
rng=np.random.default_rng(12345)
P=pd.read_pickle('v04_P.pkl')
F=pd.read_csv('v07_fuentes_agua.csv')
# nulo: n posiciones uniformes en disco de 5 km (1 por noche distinta); máximo de noches distintas en un círculo de 1 km centrado en alguno de los puntos
def maxcount(xy,rad=1.0):
    d=np.hypot(xy[:,None,0]-xy[None,:,0],xy[:,None,1]-xy[None,:,1])
    return (d<=rad).sum(1).max()
res=[]
for vol,g in P.groupby('vol'):
    n=g.noche.nunique()  # una posición por noche (nulo conservador)
    obs=F[F.vol==vol].noches.max() if (F.vol==vol).any() else 0
    mc=[]
    for _ in range(2000):
        r=5*np.sqrt(rng.random(n));a=2*np.pi*rng.random(n)
        mc.append(maxcount(np.c_[r*np.cos(a),r*np.sin(a)]))
    mc=np.array(mc)
    res.append((vol,len(g),n,obs,float(np.mean(mc)),int(np.percentile(mc,95)),int(mc.max()),float((mc>=obs).mean()) if obs>0 else np.nan))
R=pd.DataFrame(res,columns=['vol','pub','noches','obs_max_noches_1km','nulo_media','nulo_p95','nulo_max','p_nulo_>=obs'])
print(R.sort_values('pub',ascending=False).to_string()); R.to_csv('v08_nulo.csv',index=False)
