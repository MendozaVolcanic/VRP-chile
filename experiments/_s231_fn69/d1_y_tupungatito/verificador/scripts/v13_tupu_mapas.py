import sys,io,json
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
import numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from v12_tupu_carga import *
from v00_cargar import *
rec=[r for r in records('Tupungatito') if r['sensor']=='VIIRS_NOAA21_750' and r['datetime_utc']=='2026-07-31 06:24'][0]
P=np.array([[p['lat'],p['lon']] for p in rec['anomaly_pixels']])
VENT=(-33.389044,-69.826374)
def km(lat,lon,lat0,lon0): return np.hypot((lat-lat0)*111.19,(lon-lon0)*111.19*np.cos(np.radians(lat0)))
c0=P.mean(0); print('centro del parche',c0)
out={}
for sat,ts,nombre in (('j02',['0627078','0628337'],'NOAA21 06:27'),('j01',['0541374'],'NOAA20 05:41')):
    L=[cargar(sat,t) for t in ts]
    fig,ax=plt.subplots(2,3,figsize=(18,11))
    for a,(key,tit,cm,vm) in zip(ax.ravel(),[('I4','I4 3,74 um BT (K)','inferno',(225,250)),('I5','I5 11,45 um BT (K)','viridis',(220,260)),('d45','I4 - I5 (K)','coolwarm',(-8,8)),('height','Altura GITCO (m)','terrain',(1500,6000)),('dnb','DNB radiancia (log10 W/cm2/sr)','gray',None),('szen','cenit sensor','magma',None)]):
        for d in L:
            lat,lon=d['lat'],d['lon']
            if key=='dnb': lat,lon=d['dnb_lat'],d['dnb_lon']
            m=(km(lat,lon,c0[0],c0[1])<25)&(lat>-90)
            if m.sum()==0: continue
            if key=='d45': z=d['I4']-d['I5']
            elif key=='dnb': z=np.log10(np.clip(d['dnb'],1e-12,None))
            else: z=d[key]
            sc=a.scatter(lon[m],lat[m],c=z[m],s=6 if key!='dnb' else 14,cmap=cm,vmin=None if vm is None else vm[0],vmax=None if vm is None else vm[1],marker='s',linewidths=0)
        a.scatter(P[:,1],P[:,0],facecolors='none',edgecolors='cyan',s=120,linewidths=1.2); a.plot(VENT[1],VENT[0],'w*',mec='k',ms=14)
        a.set_title(f'{nombre} {tit}'); a.set_xlim(c0[1]-0.25,c0[1]+0.25); a.set_ylim(c0[0]-0.2,c0[0]+0.2); a.set_aspect(1/np.cos(np.radians(33.4)))
        if key!='szen' or True: plt.colorbar(sc,ax=a,shrink=.8)
    plt.tight_layout(); plt.savefig(f'..\\figs\\tupu_{sat}.png',dpi=70); plt.close()
print('ok')
