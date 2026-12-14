import numpy as np, glob, math
REF=(-39.42020,-71.93970); K=111.2; CX=math.cos(math.radians(REF[0]))
fs=sorted(glob.glob(r'C:/vrp-trabajo/temporales/s225/villarrica/recortes_nodd/v375/*.npz'))
tab={}; nanc=0; tot=0; zen=[]; frac=[]; cold=0
for f in fs:
    d=np.load(f); q=d['I04_qf1_sdr']; L=d['I04_rad']; n=np.isnan(L)
    for v in np.unique(q):
        a,b=tab.get(int(v),(0,0)); m=q==v; tab[int(v)]=(a+int(m.sum()),b+int(n[m].sum()))
    lat=d['lat'].astype(float); lon=d['lon'].astype(float)
    r=np.hypot((lat-REF[0])*K,(lon-REF[1])*K*CX); r2=r<=0.41
    frac.append(n[r2].mean() if r2.any() else np.nan); 
    i=np.unravel_index(r.argmin(),r.shape); zen.append(float(d['sensor_zenith'][i]))
    frac_cold=np.nanmedian(d['I04_bt'])
print('QF1 valor: (n pixeles, de ellos NaN en rad)',tab)
frac=np.array(frac); print('pasadas con >=1 pixel NaN dentro del disco R=0.41:',int((frac>0).sum()),'de',len(frac), 'con todos NaN',int((frac==1).sum()))
zen=np.array(zen); print('zenit sensor en cráter: min %.1f p50 %.1f max %.1f; >45:%d'%(zen.min(),np.median(zen),zen.max(),(zen>45).sum()))
