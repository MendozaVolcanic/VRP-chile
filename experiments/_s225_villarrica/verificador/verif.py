import numpy as np, pandas as pd, json, glob, os, math, sys
from datetime import datetime, timedelta
from matplotlib.path import Path
from scipy.ndimage import binary_dilation
BASE=r'C:/vrp-trabajo/temporales/s225/villarrica/'
OUT=BASE+'verificador/'
REF=(-39.42020,-71.93970); R=0.41; K=111.2; CX=math.cos(math.radians(REF[0]))
SATREQ_ALL=len(sys.argv)>1 and sys.argv[1]=='todos'   # variante: exigir todos los pixeles del disco finitos
gj=json.load(open(BASE+'medir/insumos/Villarrica_v1.geojson'))
polys=[]
for f in gj['features']:
    g=f['geometry']; ps=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
    for p in ps: polys.append(Path(np.array(p[0])))
def en_agua(lon,lat):
    pts=np.column_stack([np.ravel(lon),np.ravel(lat)]); m=np.zeros(len(pts),bool)
    for p in polys: m|=p.contains_points(pts)
    return m.reshape(np.shape(lon))
# controles
ctrl=[]
tx=np.arange(-18,19)
# muestreo 0.1 km del disco
g=np.arange(-R,R+1e-9,0.1); gx,gy=np.meshgrid(g,g); mk=np.hypot(gx,gy)<=R; sx,sy=gx[mk],gy[mk]
for x in tx:
    for y in tx:
        if math.hypot(x,y)+R+3.0>18: continue
        if math.hypot(x,y)-R-R<1.5: continue
        lat=round(REF[0]+y/K,5); lon=round(REF[1]+x/(K*CX),5)
        pl=REF[0]+(y+sy)/K; po=REF[1]+(x+sx)/(K*CX)
        if en_agua(po,pl).any(): continue
        ctrl.append((lat,lon))
print('controles',len(ctrl))
centros=[('AREA',REF[0],REF[1])]+[('c%d'%i,a,b) for i,(a,b) in enumerate(ctrl)]
def a_km(lat,lon):  # (dy,dx) respecto de REF
    return (lat-REF[0])*K,(lon-REF[1])*K*CX
fs=sorted(glob.glob(BASE+'recortes_nodd/v375/*.npz'))
rows=[]; nsatarea=set(); npas=0
for f in fs:
    nm=os.path.basename(f)[:-4]; sat_,t=nm.split('_'); tt=datetime.strptime(t,'%Y-%m-%dT%H%M')
    noche=(tt-timedelta(hours=12)).date()
    if not (datetime(2026,9,14).date()<=noche<=datetime(2026,12,13).date()): continue
    d=np.load(f); lat=d['lat'].astype(float); lon=d['lon'].astype(float)
    L=d['I04_rad'].astype(float).copy(); qf=d['I04_qf']; sat=(qf&4)!=0
    L[sat]=4.65933
    dy,dx=a_km(lat,lon)
    bord=np.zeros(lat.shape,bool); bord[0,:]=bord[-1,:]=bord[:,0]=bord[:,-1]=True
    cubierto=np.hypot(dy[bord],dx[bord]).min()
    agua=binary_dilation(en_agua(lon,lat),structure=np.ones((3,3),bool))
    d_area=np.hypot(dy,dx)
    npas+=1
    for nom,cl,co in centros:
        cy,cx=a_km(cl,co)
        if math.hypot(cy,cx)+R+3.0>cubierto: continue
        r=np.hypot(dy-cy,dx-cx)
        disc=r<=R
        ring=(r>=R+0.75)&(r<=R+3.0)&np.isfinite(L)&~agua&(d_area>=R+0.75)
        if nom=='AREA': ring=(r>=R+0.75)&(r<=R+3.0)&np.isfinite(L)&~agua
        if ring.sum()<15: continue
        v=L[ring]; med=np.median(v); mad=np.median(np.abs(v-med))
        if mad>0: v=v[v<=med+3*mad*1.4826]
        if len(v)<15: continue
        bg=np.median(v)
        dl=L[disc]; fin=np.isfinite(dl)
        if SATREQ_ALL:
            if not fin.all() or len(dl)==0: continue
        elif fin.sum()==0: continue
        s=1.80e7*0.140625/1e6*np.sum(dl[fin]-bg)
        sd=bool(sat[disc].any())
        if nom=='AREA' and sd: nsatarea.add(noche)
        rows.append((nom,cl,co,noche,nm,s,sd,int(disc.sum()),int(fin.sum())))
df=pd.DataFrame(rows,columns='nom lat lon noche pasada suma sat npix nfin'.split())
df.to_csv(OUT+'pasadas%s.csv'%('_todos' if SATREQ_ALL else ''),index=False)
ok=df[~df.sat]
val=ok.groupby(['nom','noche']).suma.max().reset_index()
va=val[val.nom=='AREA'].set_index('noche').suma
vc=val[val.nom!='AREA']
piso=np.percentile(vc.suma,95)
print('pasadas',npas,'pares noche-control',len(vc),'piso P95',piso)
print('mediana area por noche',va.median(),'n noches area',len(va),'noches area con sat',len(nsatarea))
# MIROVA
m=pd.read_csv(BASE+'insumos/registro_vrp_consolidado.csv')
m=m[(m.Volcan=='Villarrica')&(m.Sensor=='VIIRS375')].copy()
m['t']=pd.to_datetime(m.Fecha_Satelite_UTC); m=m[m.t.dt.hour<=11]
m['noche']=(m.t-pd.Timedelta(hours=12)).dt.date
cl={}
for n,gp in m.groupby('noche'): cl[n]='alerta' if (gp.VRP_MW>0.05).any() else 'calla'
noches=[(datetime(2026,9,14)+timedelta(days=i)).date() for i in range(91)]
est={n:cl.get(n,'sin dato') for n in noches}
print(pd.Series(est).value_counts().to_dict())
# independientes
cs=sorted(set((r.lat,r.lon) for r in vc.merge(df[df.nom!='AREA'][['nom','lat','lon']].drop_duplicates(),on='nom').itertuples()))
ctr=df[df.nom!='AREA'][['nom','lat','lon']].drop_duplicates().sort_values(['lat','lon'])
ind=[]
for r in ctr.itertuples():
    y,x=a_km(r.lat,r.lon)
    if all(math.hypot(y-b[0],x-b[1])>=2*R for b in ind) : ind.append((y,x,r.nom))
indn=[b[2] for b in ind]
print('independientes',len(ind))
piv=vc.pivot(index='noche',columns='nom',values='suma')
def prueba(conj,etq):
    cj=[n for n in conj if n in va.index]
    k=int((va.loc[cj]>piso).sum())
    kc=[]
    for c in indn:
        if c in piv.columns:
            s=piv[c].reindex(cj); kc.append(int((s>piso).sum()))
        else: kc.append(0)
    kc=np.array(kc); ge=int((kc>=k).sum()); N=len(kc)
    print(etq,'n con dato',len(cj),'k',k,'N',N,'ctrl k>=',ge,'p',(1+ge)/(N+1))
prueba([n for n in noches if est[n]=='calla'],'calla')
prueba([n for n in noches if est[n]=='alerta'],'alerta')
prueba(noches,'todas')
