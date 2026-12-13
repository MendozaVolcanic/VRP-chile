import json,glob,os,pandas as pd,numpy as np,yaml
Y=yaml.safe_load(open('D:/vrp-trabajo/temporales/s222/preliminares/datos/volcanoes.yaml',encoding='utf-8'))['volcanoes']
co={v['name']:(v['lat'],v['lon']) for v in Y}
inn={v['name']:v.get('inner_radius_km') for v in Y}
def hav(a,b,c,d):
    r=np.pi/180;p=np.sin((c-a)*r/2)**2+np.cos(a*r)*np.cos(c*r)*np.sin((d-b)*r/2)**2
    return 2*6371*np.arcsin(np.sqrt(p))
rows=[]
for f in sorted(glob.glob('D:/vrp-trabajo/temporales/s222/preliminares/datos/control_tierA/*.json')):
    vol=os.path.basename(f)[:-5]
    for r in json.load(open(f,encoding='utf-8'))['records']:
        d=r.get('diag_codigo_mirova') or {};pc=r.get('primary_cluster') or {}
        px=r.get('anomaly_pixels') or []
        rows.append(dict(vol=vol,sensor=r['sensor'],dt=r['datetime_utc'],vrp=r.get('vrp_mw'),pcv=pc.get('vrp_mw'),pcd=pc.get('centroid_dist_km'),has_pc=bool(pc),
            pclat=pc.get('centroid_lat'),pclon=pc.get('centroid_lon'),
            vza=r.get('sensor_zenith_deg'),motivo=d.get('motivo_vacio'),dayflag=d.get('dayflag'),
            pix=json.dumps([(p['lat'],p['lon'],p.get('bt_k')) for p in px])))
c=pd.DataFrame(rows)
c['valida']=c.motivo.isna()&(c.dayflag==0)
c['t']=pd.to_datetime(c.dt);c['noche']=(c.t-pd.Timedelta(hours=13)).dt.date
c['pcd_re']=np.nan
m=c.has_pc
c.loc[m,'pcd_re']=hav(c.vol[m].map(lambda v:co[v][0]),c.vol[m].map(lambda v:co[v][1]),c.pclat[m],c.pclon[m])
print('inner yaml:',{v:inn[v] for v in c.vol.unique()})
for R in [3,5]:
    c['pub%d'%R]=c.has_pc&(c.pcv.fillna(0)>0)&(c.pcd<=R)
c['pubRE5']=c.has_pc&(c.pcv.fillna(0)>0)&(c.pcd_re<=5)
g=c.groupby('vol').agg(pasadas=('valida','sum'),con_pc=('has_pc','sum'),pub3=('pub3','sum'),pub5=('pub5','sum'),pubRE5=('pubRE5','sum'),noches5=('noche',lambda s:0))
for v,gg in c.groupby('vol'):
    g.loc[v,'noches5']=gg[gg.pub5].noche.nunique()
    g.loc[v,'noches_valid']=gg[gg.valida].noche.nunique()
g['tasa_pasada_%']=(100*g.pub5/g.pasadas).round(2); g['tasa_noche_%']=(100*g.noches5/g.noches_valid).round(2)
print(g.to_string()); g.to_csv('v06_controles_resumen.csv')
c.to_pickle('v06_controles.pkl')
# fuentes fijas de controles (mismo método que v03): hot pixel entre los <=5.5 km
res=[]
for vol,gg in c[c.pub5].groupby('vol'):
    pts=[]
    for _,r in gg.iterrows():
        px=json.loads(r.pix)
        cand=[p for p in px if hav(*co[vol],p[0],p[1])<=5.5] or px
        if not cand: continue
        p=max(cand,key=lambda q:q[2] if q[2] is not None else -1)
        pts.append((p[0],p[1],r.noche,r.vrp))
    pts=pd.DataFrame(pts,columns=['lat','lon','noche','vrp']);alive=np.ones(len(pts),bool);k=0
    while alive.sum():
        sub=pts[alive];best=None
        for i,r in sub.iterrows():
            m=sub[hav(r.lat,r.lon,sub.lat,sub.lon)<=1.0];nn=m.noche.nunique()
            if best is None or nn>best[0]: best=(nn,m.index)
        nn,idx=best
        if nn<3:break
        m=pts.loc[idx];cl,co2=m.lat.mean(),m.lon.mean();m=sub[hav(cl,co2,sub.lat,sub.lon)<=1.0]
        res.append((vol,k,m.noche.nunique(),len(m),round(cl,4),round(co2,4),round(float(hav(*co[vol],cl,co2)),2),round(m.vrp.median(),3)));alive[m.index]=False;k+=1
print(pd.DataFrame(res,columns=['vol','src','noches','recs','lat','lon','dist_vol','vrp_med']).to_string())
