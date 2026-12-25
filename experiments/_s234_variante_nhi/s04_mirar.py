"""S237. Descriptivo POSTERIOR a la corrida: no decide nada. Píxel de cada toma marcada y máximo de 1,6 um por área."""
import json,sys,numpy as np,csv,collections
from pathlib import Path
sys.path[:0]=['.','experiments/_s234_variante_nhi']
import s03_evaluar as e; from swir import nhi,laboratorio_nhi as lab
A={a['id']:a for a in lab.cargar_areas()}; mx=collections.defaultdict(list)
for f in csv.DictReader(open('experiments/_s234_variante_nhi/resultado_tomas.csv',encoding='utf-8')):
    z=np.load(f"C:/vrp-trabajo/temporales/s237/radiancias/{f['area']}/{f['id']}.npz"); m=json.loads(str(z['meta'])); a=A[f['area']]
    M=nhi.mascara_circulo(z['b2200'].shape,m['transform'],m['crs'],a['lat'],a['lon'],a['radio_m'])
    mx[f['papel'],f['area'],f['sol_alto']].append((float(z['b1600'][M].max()),f['id']))
    if f['marcada']=='True':
        rad={k:z[k] for k in('b703','b800','b1600','b2200')}; _,_,v,_=e.contar(rad,M)
        for i,j in np.argwhere(v):
            x=m['transform'][0]+(j+.5)*20; y=m['transform'][3]-(i+.5)*20; from pyproj import Transformer as T
            cx,cy=T.from_crs(4326,m['crs'],always_xy=True).transform(a['lon'],a['lat'])
            print(f['id'],f['vrp_max_1d_mw'],{k:round(float(rad[k][i,j]),1) for k in rad},'dist',round(float(np.hypot(x-cx,y-cy))),'m; vecinos b1600',rad['b1600'][i-1:i+2,j-1:j+2].round(0).tolist())
for k,v in sorted(mx.items()): print(k,len(v),'max 1,6 um',max(v))
