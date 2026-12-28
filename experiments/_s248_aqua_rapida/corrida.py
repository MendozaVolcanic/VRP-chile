"""¿El GeoTIFF de MIROVA (Aqua) es nuestra imagen corrida unos metros? Gauss-Newton robusto de un corrimiento (este, norte) por pasada, noche, z<30."""
import sys,warnings,json;warnings.filterwarnings('ignore')
sys.path.insert(0,'C:/vrp-trabajo/temporales/s247/f2_imagen')
import os;os.chdir('C:/vrp-trabajo/temporales/s247/f2_imagen')
from lib import *
from variantes import reglas,MM
from concurrent.futures import ProcessPoolExecutor
def una(r):
    e=MM[r['id']];c=carga(e);a,_,_=tif(r['tif']);X,Y=centros(c['g']);z=c['z'];inv=Transformer.from_crs(c['g']['epsg'],4326,always_xy=True)
    q=reglas(z)['lat_max_anterior'];ok=cerca(c)&np.isfinite(c['mir'])&~q
    I=LinearNDInterpolator(np.c_[z['lon_mxd03'][ok],z['lat_mxd03'][ok]],c['mir'][ok])
    def P(dx,dy):   # la imagen corrida dx al este equivale a leer la nuestra en -dx
        LO,LA=inv.transform(X-dx+c['g']['X0'],Y-dy+c['g']['Y0']);return I(LO,LA)
    m=lambda p:abs(p/a-1);s=np.zeros(2);p0=P(0,0);k=np.isfinite(p0)&np.isfinite(a)
    for it in range(12):
        p=P(*s);h=8. if it>3 else 40.;gx=(P(s[0]+h,s[1])-P(s[0]-h,s[1]))/(2*h);gy=(P(s[0],s[1]+h)-P(s[0],s[1]-h))/(2*h);ok2=np.isfinite(p)&np.isfinite(a)&np.isfinite(gx)&np.isfinite(gy)
        R=(a-p)[ok2];J=np.c_[gx[ok2],gy[ok2]]
        w=1/np.maximum(abs(R),np.median(abs(R))*.3+1e-9);d=np.linalg.lstsq(J*np.sqrt(w)[:,None],R*np.sqrt(w),rcond=None)[0];s=s+np.clip(d,-400,400)
        if abs(d).max()<.05:break
    p1=P(*s);f=lambda p:(float(np.nanmean((m(p)<2e-4)[k])),float(np.nanmedian(m(p)[k])))
    # rumbo de la traza: descomponer en a lo largo y a traves
    y=c['y'][:,c['y'].shape[1]//2];x=c['x'][:,c['x'].shape[1]//2];t=np.array([np.nanmean(np.diff(x)),np.nanmean(np.diff(y))]);t/=np.hypot(*t)
    return dict(id=r['id'],sensor=r['sensor'][6:],hora=r['hora'],z=r['z'],s=[round(float(v),1) for v in s],largo=round(float(s@t),1),traves=round(float(s@np.array([t[1],-t[0]])),1),antes=f(p0),despues=f(p1))
if __name__=='__main__':
    V=[r for r in json.load(open('exacto.json')) if r['r']>.9 and r['z']<30 and int(r['hora'][11:13])<12]
    A=[r for r in V if r['sensor']=='MODIS_AQUA'];T=[r for r in V if r['sensor']=='MODIS_TERRA'][:12]
    with ProcessPoolExecutor(3) as ex:R=list(ex.map(una,A+T))
    json.dump(R,open('C:/vrp-trabajo/temporales/s248/aqua/corrida.json','w'))
    for s in('AQUA','TERRA'):
        S=[r for r in R if r['sensor']==s];print(s,'n',len(S),'celdas identicas antes',np.round(np.median([r['antes'][0] for r in S]),3),'despues',np.round(np.median([r['despues'][0] for r in S]),3),'| residuo mediano antes',f"{np.median([r['antes'][1] for r in S]):.1e}",'despues',f"{np.median([r['despues'][1] for r in S]):.1e}",'| corrimiento m, mediana',np.median([np.hypot(*r['s']) for r in S]).round(1))
        for r in sorted(S,key=lambda r:r['hora']):print('  ',r['hora'],r['z'],'corre (E,N)',r['s'],'a lo largo',r['largo'],'a traves',r['traves'],'identicas',round(r['antes'][0],2),'->',round(r['despues'][0],2),'res',f"{r['antes'][1]:.1e} -> {r['despues'][1]:.1e}")
