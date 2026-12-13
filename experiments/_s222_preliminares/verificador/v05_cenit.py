import pandas as pd,numpy as np
df=pd.read_pickle('v02_df.pkl')
v=df[df.valida & df.sensor.isin(['VIIRS_SNPP','VIIRS_NOAA20','VIIRS_NOAA21'])].copy()
bins=[0,10,20,30,40,50,60,90]
v['bin']=pd.cut(v.vza,bins,right=False)
print('NaN vza:',v.vza.isna().sum())
def tab(g,name):
    t=g.groupby('bin',observed=False).agg(n=('pub','size'),pub=('pub','sum'))
    t['tasa_%']=(100*t.pub/t.n).round(2)
    print(name);print(t.to_string())
    return t
out={}
for name,mask in [('Irruputuncu',v.vol=='Irruputuncu'),('Guallatiri',v.vol=='Guallatiri'),('Carran',v.vol=='CarranLosVenados'),('Maule',v.vol=='LagunaDelMaule'),
   ('resto (sin Irr, Gua, Carran, Maule)',~v.vol.isin(['Irruputuncu','Guallatiri','CarranLosVenados','LagunaDelMaule']))]:
    out[name]=tab(v[mask],name)
# fuentes fijas: sólo publicadas dentro de 1 km de la fuente principal
F=pd.read_csv('v03_fuentes.csv')
P=pd.read_pickle('v04_P.pkl')
import math
def hav(a,b,c,d):
    r=np.pi/180;p=np.sin((c-a)*r/2)**2+np.cos(a*r)*np.cos(c*r)*np.sin((d-b)*r/2)**2
    return 2*6371*np.arcsin(np.sqrt(p))
for vol in ['Irruputuncu','Guallatiri']:
    f=F[(F.vol==vol)&(F.fuente==0)].iloc[0]
    vv=v[v.vol==vol]
    pp=P[(P.vol==vol)&P.sensor.isin(['VIIRS_SNPP','VIIRS_NOAA20','VIIRS_NOAA21'])]
    m=hav(f.lat,f.lon,pp.hlat,pp.hlon)<=1.0
    pp=pp[m]
    t=vv.groupby('bin',observed=False).size().to_frame('n_pasadas')
    t['det_fuente']=pp.assign(bin=pd.cut(pp.vza,bins,right=False)).groupby('bin',observed=False).size()
    t['tasa_%']=(100*t.det_fuente/t.n_pasadas).round(2)
    t['vrp_med']=pp.assign(bin=pd.cut(pp.vza,bins,right=False)).groupby('bin',observed=False).vrp.median()
    print('FUENTE',vol,f.lat,f.lon);print(t.to_string())
    # tasa por noche: mejor pasada
