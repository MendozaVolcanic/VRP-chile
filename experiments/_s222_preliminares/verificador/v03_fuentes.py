import pandas as pd,numpy as np,json,yaml
df=pd.read_pickle('v02_df.pkl')
df['t']=pd.to_datetime(df.dt)
df['noche']=(df.t-pd.Timedelta(hours=13)).dt.date
Y=yaml.safe_load(open('D:/vrp-trabajo/temporales/s222/preliminares/datos/volcanoes.yaml',encoding='utf-8'))['volcanoes']
co={v['name']:(v['lat'],v['lon']) for v in Y}
def hav(a,b,c,d):
    r=np.pi/180;p=np.sin((c-a)*r/2)**2+np.cos(a*r)*np.cos(c*r)*np.sin((d-b)*r/2)**2
    return 2*6371*np.arcsin(np.sqrt(p))
def hot(row):
    px=json.loads(row.pix)
    if not px: return (row.pclat,row.pclon,np.nan)
    # píxel más caliente (bt_k máximo) entre los que están a <=5 km del volcán (el cúmulo publicado)
    vl,vo=co[row.vol]
    c=[p for p in px if hav(vl,vo,p[0],p[1])<=5.5]
    if not c: c=px
    p=max(c,key=lambda q:q[2] if q[2] is not None else -1)
    return (p[0],p[1],p[2])
P=df[df.pub].copy()
h=P.apply(hot,axis=1,result_type='expand'); P['hlat']=h[0];P['hlon']=h[1];P['hbt']=h[2]
P['dpix']=hav(P.vol.map(lambda v:co[v][0]),P.vol.map(lambda v:co[v][1]),P.hlat,P.hlon)
print('hot pixel vs centroide dist (km) median',hav(P.hlat,P.hlon,P.pclat,P.pclon).median())
P.to_pickle('v03_P.pkl')
def fuentes(P,rad=1.0,minnoches=3):
    out=[]
    for vol,g in P.groupby('vol'):
        g=g.reset_index(drop=True); alive=np.ones(len(g),bool); k=0
        while alive.sum()>0:
            sub=g[alive]
            best=None
            for i,r in sub.iterrows():
                d=hav(r.hlat,r.hlon,sub.hlat,sub.hlon)
                m=sub[d<=rad]
                nn=m.noche.nunique()
                if best is None or nn>best[0] or (nn==best[0] and len(m)>best[1]): best=(nn,len(m),m.index)
            nn,nr,idx=best
            m=g.loc[idx]
            if nn<minnoches: break
            clat,clon=m.hlat.mean(),m.hlon.mean()
            # refinar miembros a 1 km del centro medio
            d=hav(clat,clon,sub.hlat,sub.hlon); m=sub[d<=rad]
            out.append(dict(vol=vol,fuente=k,noches=m.noche.nunique(),records=len(m),lat=round(clat,4),lon=round(clon,4),
                 dist_volcan=round(float(hav(*co[vol],clat,clon)),2),vrp_med=round(m.vrp.median(),3),vrp_max=round(m.vrp.max(),3),
                 primera=str(m.dt.min()),ultima=str(m.dt.max()),sensores=','.join(sorted(m.sensor.unique())),
                 vza_med=round(m.vza.median(),1)))
            alive[m.index]=False; k+=1
    return pd.DataFrame(out)
F=fuentes(P)
F.to_csv('v03_fuentes.csv',index=False)
print(F.sort_values('noches',ascending=False).to_string())
print('publicadas asignadas a fuentes (>=3 noches):',F.records.sum(),'de',len(P))
