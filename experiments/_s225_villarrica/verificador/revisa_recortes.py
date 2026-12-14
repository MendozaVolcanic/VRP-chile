import numpy as np, glob, math, os
REF=(-39.42020,-71.93970); K=111.2; CX=math.cos(math.radians(REF[0]))
fs=sorted(glob.glob(r'C:/vrp-trabajo/temporales/s225/villarrica/recortes_nodd/v375/*.npz'))
nsat=0; nbit=0; qfv={}; ngr=0; dups=0; bad=[]; fondo=[]
for f in fs:
    d=np.load(f); lat=d['lat'].astype(float); lon=d['lon'].astype(float)
    dy=(lat-REF[0])*K; dx=(lon-REF[1])*K*CX; r=np.hypot(dy,dx); i=np.unravel_index(r.argmin(),r.shape)
    q=d['I04_qf1_sdr']; sdrsat=((q>>2)&3)!=0
    nsat+=int(sdrsat.sum()); nbit+=int(((d['I04_qf']&4)!=0).sum())
    for v in np.unique(q): qfv[int(v)]=qfv.get(int(v),0)+int((q==v).sum())
    ngr+=len(d['gitco'])
    b=d['I04_bt']; med=np.nanmedian(b); fondo.append(med)
    # coherencia rad-bt (Planck 3.74um)
    L=d['I04_rad'].astype(float); T=d['I04_bt'].astype(float)
    c1=1.191042e8; c2=1.4387752e4; lam=3.74
    Tp=c2/lam/np.log(1+c1/(lam**5*L*1.0))   # L en W m-2 sr-1 um-1 -> usar 1e... ver abajo
    ok=np.isfinite(L)&np.isfinite(T)&(L>0)
    # Planck: B=c1/(lam^5*(exp(c2/(lam T))-1)) con c1=1.191042e8 W um4 m-2 sr-1 um-1... ; pruebas de cociente
    B=c1/(lam**5*(np.exp(c2/(lam*T[ok]))-1)); rat=np.median(L[ok]/B)
    e=(os.path.basename(f), 'min dist cráter km %.2f'%r[i], 'borde mín %.1f'%np.hypot(dy,dx)[[0,-1],:].min(), 'fil/col',lat.shape,'medBT %.1f'%med,'fracNaN %.2f'%np.isnan(L).mean(),'L/B %.3f'%rat,'BTcrater %.1f'%T[i], 'ndupfila',int((np.diff(lat,axis=0)==0).all(1).sum()), 'sdrsat',int(sdrsat.sum()))
    if len(fs) and (f in fs[:1]+fs[120:121]+fs[250:251]): print(*e)
    if r[i]>0.4: bad.append(e[0])
    # latitud monotona entre filas en el apilado
    if len(d['gitco'])>1: dups+=1
print('total pasadas',len(fs),'con >1 granulo',dups,'pix sat QF1',nsat,'pix bit2',nbit,'QF1 valores',sorted(qfv.items())[:12])
print('pasadas con cráter a >0.4 km del píxel más cercano (fuera):',len(bad),bad[:5])
fondo=np.array(fondo); print('mediana BT I04 por pasada: min %.1f  p50 %.1f  max %.1f'%(fondo.min(),np.median(fondo),fondo.max()), 'n>270:',int((fondo>270).sum()))
