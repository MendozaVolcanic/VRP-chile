import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
import numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from v12_tupu_carga import *
from v00_cargar import *
rec=[r for r in records('Tupungatito') if r['sensor']=='VIIRS_NOAA21_750' and r['datetime_utc']=='2026-07-31 06:24'][0]
P=np.array([[p['lat'],p['lon']] for p in rec['anomaly_pixels']]); c0=P.mean(0)
def km(lat,lon,lat0,lon0): return np.hypot((lat-lat0)*111.19,(lon-lon0)*111.19*np.cos(np.radians(lat0)))
for sat,t,fil in (('j02','0627078',(1423,1425,5646,5648)),('j01','0541374',(1157,1162,3030,3034))):
    d=cargar(sat,t)
    r0=(fil[0]+fil[1])//2; c=(fil[2]+fil[3])//2
    R=(max(r0-120,0),min(r0+120,d['I4'].shape[0])); C=(c-150,c+150)
    fig,ax=plt.subplots(2,3,figsize=(20,10))
    ims=[('I4',d['I4'],(225,245),'inferno'),('I5',d['I5'],(225,240),'viridis'),('I4-I5',d['I4']-d['I5'],(-6,6),'coolwarm'),('Altura',d['height'],(2500,6000),'terrain'),('lat-lon dist al parche km',km(d['lat'],d['lon'],c0[0],c0[1]),(0,25),'gray'),('QF1 I4',d['I4_qf'].astype(float),None,'tab10')]
    for a,(tt,z,vm,cm) in zip(ax.ravel(),ims):
        im=a.imshow(z[R[0]:R[1],C[0]:C[1]],aspect='auto',cmap=cm,vmin=None if vm is None else vm[0],vmax=None if vm is None else vm[1],extent=(C[0],C[1],R[1],R[0]),interpolation='nearest')
        mm=km(d['lat'],d['lon'],P[:,0].mean(),P[:,1].mean())<1.0
        ii=np.argwhere(mm); a.plot(ii[:,1],ii[:,0],'c+',ms=7)
        a.set_title(f'{sat} {t} {tt}'); plt.colorbar(im,ax=a)
    plt.tight_layout(); plt.savefig(f'..\\figs\\tupu_sensor_{sat}.png',dpi=65); plt.close()
    print(sat,'listo')
