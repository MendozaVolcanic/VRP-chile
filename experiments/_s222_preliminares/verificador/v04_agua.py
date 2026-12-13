import pandas as pd,numpy as np,json,math
from shapely.geometry import shape,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
A='D:/vrp-trabajo/temporales/s222/preliminares/datos/frontend/agua/'
P=pd.read_pickle('v03_P.pkl')
capas={}
def capa(v):
    if v in capas: return capas[v]
    j=json.load(open(A+v+'.geojson',encoding='utf-8'))
    geoms=[shape(f['geometry']) for f in j['features'] if f.get('geometry')]
    pr=j['properties']
    capas[v]=(geoms,STRtree(geoms) if geoms else None,pr)
    return capas[v]
KM=111.32
def lado(s):
    s=s.upper()
    if 'MODIS' in s: return 1.0
    if s.endswith('_750'): return 0.75
    if s.startswith('VIIRS'): return 0.375
    return 0.5
def fraccion(v,lat,lon,l):
    geoms,tree,pr=capa(v)
    c=math.cos(math.radians(lat)); hl=l/2/KM; hn=l/2/(KM*c)
    x0,x1,y0,y1=lon-hn,lon+hn,lat-hl,lat+hl
    vl=pr['media_ventana_km']/KM; vn=pr['media_ventana_km']/(KM*math.cos(math.radians(pr['lat'])))
    if y0<pr['lat']-vl or y1>pr['lat']+vl or x0<pr['lon']-vn or x1>pr['lon']+vn: return None
    b=box(x0,y0,x1,y1)
    if tree is None: return 0.0
    idx=tree.query(b)
    a=sum(geoms[i].intersection(b).area for i in idx)
    return min(1,max(0,a/b.area))
def maximo(px):
    best=None
    for p in px:
        if best is None: best=p
        elif p[2] is not None and (best[2] is None or p[2]>best[2]): best=p
    return best
res=[]
for i,r in P.iterrows():
    px=json.loads(r.pix)
    pk=maximo(px)
    f=fraccion(r.vol,pk[0],pk[1],lado(r.sensor)) if pk else None
    f2=fraccion(r.vol,r.hlat,r.hlon,lado(r.sensor)) if not np.isnan(r.hlat) else None
    # fracción del cúmulo (todos los pixeles): n sobre agua
    na=0;n=0
    for p in px:
        ff=fraccion(r.vol,p[0],p[1],lado(r.sensor)); n+=1
        if ff is not None and ff>=0.5: na+=1
    res.append((i,f,f2,na,n))
R=pd.DataFrame(res,columns=['i','f_pico','f_hot5','n_agua','n_pix']).set_index('i')
P=P.join(R)
P['sobre_agua']=P.f_pico>=0.5
P['sobre_agua_hot5']=P.f_hot5>=0.5
P.to_pickle('v04_P.pkl')
print('publicadas',len(P),'f_pico None',P.f_pico.isna().sum())
print('sobre agua (máximo de todo el record):',P.sobre_agua.sum(),' (hot dentro 5 km):',P.sobre_agua_hot5.sum())
print(P.groupby('vol').agg(pub=('vol','size'),agua=('sobre_agua','sum'),agua_h5=('sobre_agua_hot5','sum')).query('agua>0 or agua_h5>0').to_string())
print((P.f_pico>0).sum(), (P.f_pico>0.2).sum())
