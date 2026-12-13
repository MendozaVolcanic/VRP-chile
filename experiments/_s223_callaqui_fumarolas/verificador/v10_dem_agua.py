import os as _os; _B = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))).replace('\\', '/') + '/'  # al subir al repo: ruta relativa a esta carpeta
import sys,io,json,csv
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
import numpy as np, rasterio
from pyproj import Transformer
from shapely.geometry import shape,Point
from shapely.ops import unary_union, transform
B=_B+''
rows=[r for r in csv.DictReader(open(B+'salidas/pasadas_callaqui.csv',encoding='utf-8')) if r['publicada']=='1' and r['dayflag']=='0']
print(len(rows))
tu=Transformer.from_crs(4326,32719,always_xy=True)
with rasterio.open(B+'datos/dem/cop30.tif') as s:
    print(s.crs,s.res,s.bounds)
    for r in rows:
        la,lo=float(r['lat']),float(r['lon'])
        z=list(s.sample([(lo,la)]))[0][0]
        # media y max sobre la celda de 375 m (UTM)
        x,y=tu.transform(lo,la)
        ti=Transformer.from_crs(32719,4326,always_xy=True)
        xs=np.linspace(x-187.5,x+187.5,13);ys=np.linspace(y-187.5,y+187.5,13)
        pts=[ti.transform(a,b) for a in xs for b in ys]
        zz=np.array([v[0] for v in s.sample(pts)])
        print(r['datetime_utc'],r['sensor'],'dF',r['dF_km'],'cota_punto %.0f'%z,'media celda %.0f min %.0f max %.0f'%(zz.mean(),zz.min(),zz.max()),'csv',r['cota_m'])
# agua
g=json.load(open(B+'datos/agua_Callaqui.geojson',encoding='utf-8'))
print(g.get('type'),len(g['features']),g['features'][0]['properties'], g['features'][0]['geometry']['type'])
ag=unary_union([shape(f['geometry']) for f in g['features']])
print('bounds agua',ag.bounds, 'area deg2',ag.area)
agu=transform(lambda x,y,z=None: tu.transform(x,y),ag)
for r in rows:
    x,y=tu.transform(float(r['lon']),float(r['lat']))
    print(r['datetime_utc'][:10],'agua km %.2f'%(agu.distance(Point(x,y))/1000),end=' | ')
print()
x,y=tu.transform(-71.44814,-37.92974); print('F a agua km',agu.distance(Point(x,y))/1000)
