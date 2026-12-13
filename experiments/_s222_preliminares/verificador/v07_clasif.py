import pandas as pd,numpy as np,json,math,importlib.util,sys
sys.argv=['x']
spec=importlib.util.spec_from_file_location('ag','v04_agua.py')
# reutilizar fraccion() sin reejecutar: copiar mínimo
from shapely.geometry import shape,box
from shapely.strtree import STRtree
A='D:/vrp-trabajo/temporales/s222/preliminares/datos/frontend/agua/'
KM=111.32
capas={}
def capa(v):
    if v not in capas:
        j=json.load(open(A+v+'.geojson',encoding='utf-8'));g=[shape(f['geometry']) for f in j['features'] if f.get('geometry')]
        capas[v]=(g,STRtree(g) if g else None,j['properties'])
    return capas[v]
def fr(v,lat,lon,l):
    g,t,pr=capa(v);c=math.cos(math.radians(lat));b=box(lon-l/2/KM/c,lat-l/2/KM,lon+l/2/KM/c,lat+l/2/KM)
    if t is None:return 0.0
    return min(1,sum(g[i].intersection(b).area for i in t.query(b))/b.area)
F=pd.read_csv('v03_fuentes.csv')
F['agua375']=[round(fr(r.vol,r.lat,r.lon,0.375),2) for r in F.itertuples()]
F['agua750']=[round(fr(r.vol,r.lat,r.lon,0.75),2) for r in F.itertuples()]
F['agua1km']=[round(fr(r.vol,r.lat,r.lon,1.0),2) for r in F.itertuples()]
print(F[['vol','fuente','noches','records','lat','lon','dist_volcan','agua375','agua750','agua1km','vrp_med']].sort_values('noches',ascending=False).head(25).to_string())
F.to_csv('v07_fuentes_agua.csv',index=False)
