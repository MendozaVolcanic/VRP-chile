"""Arma la lista de la prueba (parte A) con el archivo publico de MIROVA. No mira ninguna cifra nuestra.
Uso: python armar.py VRP_GLOBAL_ARCHIVE_2025.csv objetivos.json"""
import sys,json,collections as C
import numpy as np,pandas as pd
from pyproj import Transformer
AJENOS=('Ubinas','Misti, El','Sabancaya','Cotopaxi','Tungurahua','Sangay','Reventador')
d=pd.read_csv(sys.argv[1],encoding='latin-1');d=d[d.Volc_Name.isin(AJENOS)&(d.Dayflag==0)].copy()
d['t']=pd.to_datetime(d.timeUTC,format='%d/%m/%Y %H:%M');d['mw']=d.VRP/1e6   # la franja usa todo NOAA-20 (desde 2018): hay pocas
O=[];rng=np.random.default_rng(2511)
for v,a in d.groupby('Volc_Name'):
    la,lo=float(a.Volc_LAT.iloc[0]),float(a.Volc_LON.iloc[0]);ep=(32700 if la<0 else 32600)+int((lo+180)//6)+1
    t=Transformer.from_crs(4326,ep,always_xy=True);x0,y0=t.transform(lo,la);y0-=1.0      # el metro de nuestras grillas (osf_centros.py)
    a=a.copy();X,Y=t.transform(a.LON.to_numpy(),a.LAT.to_numpy());r=a.Resolution.to_numpy(float)
    a['c']=np.rint((X-x0+25000)/r).astype(int);n=(50000//r).astype(int)+1;a['f']=n-1-np.rint((Y-y0+25000)/r).astype(int)
    g=dict(epsg=ep,x0=round(x0,1),y0=round(y0,1),centro_lat=la,centro_lon=lo)
    i=a[(a.Resolution==375)&(a.Satellite==4)];franja=((i.c==60)&i.f.between(60,73))|((i.f==73)&i.c.between(60,73))
    m=a[(a.Resolution==1000)&(a.Satellite==1)]
    def toma(q,k,grupo,prod):
        q=q.sort_values('t');q=q.iloc[np.sort(rng.choice(len(q),min(k,len(q)),replace=False))]
        for z in q.itertuples():O.append(dict(grupo=grupo,volcan=v,prod=prod,hora_utc=z.t.strftime('%Y-%m-%d %H:%M'),npix=int(z.Npix),l_hot=float(z.Tot_Lmir_hot),l_bk=float(z.Tot_Lmir_bk),mw=round(z.mw,4),dist_m=float(z.Max_Dist),fila=int(z.f),col=int(z.c),satzen=round(float(z.SatZen),1),**g))
    toma(i[franja&(i.Npix<=3)],99,'franja','VJ102IMG')
    i=i[i.t>='2022-01-01'];m=m[m.t>='2022-01-01'];franja=franja.loc[i.index]
    toma(i[~franja&(i.Npix<=3)],3,'comun','VJ102IMG')
    toma(i[(i.Npix>=4)&(i.Npix<=30)],16,'foco_grande','VJ102IMG')
    toma(m[m.Npix<=2],10,'modis','MOD021KM')
vis=set();P=[]
for o in O:
    k=(o['volcan'],o['prod'],o['hora_utc'])
    if k not in vis:vis.add(k);P.append(dict(id=len(P),**o))
json.dump(P,open(sys.argv[2],'w',encoding='utf-8'),indent=0,ensure_ascii=False)
print(len(P),C.Counter((o['grupo']) for o in P));print(C.Counter((o['grupo'],o['volcan']) for o in P));print('imagenes',len({(o['prod'],o['hora_utc']) for o in P}),'archivos',2*len({(o['prod'],o['hora_utc']) for o in P}))
