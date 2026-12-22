import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
import numpy as np, json
from v12_tupu_carga import *
from v00_cargar import *
rec=[r for r in records('Tupungatito') if r['sensor']=='VIIRS_NOAA21_750' and r['datetime_utc']=='2026-07-31 06:24'][0]
P=np.array([[p['lat'],p['lon']] for p in rec['anomaly_pixels']]); BTM13=np.array([p['bt_k'] for p in rec['anomaly_pixels']])
VENT=(-33.389044,-69.826374)
def km(lat,lon,lat0,lon0): return np.hypot((lat-lat0)*111.19,(lon-lon0)*111.19*np.cos(np.radians(lat0)))
def st(x): 
    x=x[np.isfinite(x)]; return (len(x),round(float(np.mean(x)),2),round(float(np.median(x)),2),round(float(np.std(x)),2),round(float(np.percentile(x,5)),2),round(float(np.percentile(x,95)),2)) if len(x) else None
res={}
for sat,t,nom in (('j02','0627078','NOAA21 06:27'),('j01','0541374','NOAA20 05:41')):
    d=cargar(sat,t); lat,lon=d['lat'],d['lon']
    cen=P.mean(0)
    dmin=np.min([km(lat,lon,p[0],p[1]) for p in P],axis=0)
    dcen=km(lat,lon,cen[0],cen[1])
    valid=np.isfinite(d['I4'])&np.isfinite(d['I5'])&(lat>-90)
    for rad in (0.8,1.2):
        patch=(dmin<rad)&valid
        print(f'--- {nom} parche (union de discos {rad} km sobre los 8 centros V750): n pix I-band={patch.sum()}')
        hp=np.nanmean(d['height'][patch])
        ring=(dcen>5)&(dcen<15)&valid&(dmin>3)
        sim=ring&(np.abs(d['height']-hp)<250)
        print(' altura media parche %.0f m; entorno 5-15 km: %d pix, similar altura (+-250 m): %d pix (altura media %.0f)'%(hp,ring.sum(),sim.sum(),np.nanmean(d['height'][sim]) if sim.sum() else np.nan))
        for nm,z in (('I4',d['I4']),('I5',d['I5']),('I4-I5',d['I4']-d['I5'])):
            print('  %-6s parche n,mean,med,sd,p5,p95:'%nm,st(z[patch]),' | entorno:',st(z[ring]),' | entorno misma altura:',st(z[sim]))
        # regresion con altura en el entorno
        for nm,z in (('I4',d['I4']),('I5',d['I5'])):
            m=ring&np.isfinite(z)
            A=np.polyfit(d['height'][m],z[m],1); pred=np.polyval(A,d['height'][patch])
            print('  %s vs altura (entorno): pendiente %.2f K/km, residuo medio parche %.2f K (sd entorno resid %.2f)'%(nm,A[0]*1000,np.nanmean(z[patch]-pred),np.nanstd(z[m]-np.polyval(A,d['height'][m]))))
    # M13 del record vs I4 en los mismos sitios
    print(' BT M13 del record (8 px 750 m):',np.round(BTM13,1),' t_bg 231.04')
    # I4 por cada centro V750: I-pixeles a <0.8 km
    for i,p in enumerate(P):
        m=(km(lat,lon,p[0],p[1])<0.8)&valid
        print('   V750 px%d M13 %.1f K: I4 n=%d mean %.1f max %.1f ; I5 mean %.1f'%(i,BTM13[i],m.sum(),np.nanmean(d['I4'][m]) if m.sum() else np.nan,np.nanmax(d['I4'][m]) if m.sum() else np.nan,np.nanmean(d['I5'][m]) if m.sum() else np.nan))
    # DNB
    dl,dn=d['dnb_lat'],d['dnb_lon']; dd=np.min([km(dl,dn,p[0],p[1]) for p in P],axis=0); dc=km(dl,dn,cen[0],cen[1])
    ok=np.isfinite(d['dnb'])&(d['dnb']>-1e10)&(dl>-90)
    pp=ok&(dd<1.0); rr=ok&(dc>5)&(dc<15)&(dd>3)
    print(' DNB parche n,mean,med,sd:',st(d['dnb'][pp]*1e9),' entorno:',st(d['dnb'][rr]*1e9),'(nW/cm2/sr)  luna cenit %.1f ilum %.1f'%(float(np.nanmean(d['lunz'])),float(d['lunfrac'][0])))
    dh=np.interp(0,[0],[0])
