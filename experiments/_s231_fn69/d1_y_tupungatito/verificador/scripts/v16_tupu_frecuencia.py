import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v00_cargar import *
import numpy as np, pandas as pd
rows=[]
for r in records('Tupungatito'):
    if not r['sensor'].endswith('_750'): continue
    dg=r['diag_codigo_mirova']
    if dg.get('dayflag')!=0 or dg.get('motivo_vacio'): continue
    pc=r['primary_cluster']
    rows.append(dict(sat=r['sensor'][:-4],zen=r['sensor_zenith_deg'],alert=len(r['anomaly_pixels'])>0,vrp=r['vrp_mw'],n=len(r['anomaly_pixels']),clase=r['distance_class'],cl=None if pc is None else pc['centroid_dist_km'],
                     lat=None if pc is None else pc['centroid_lat'],lon=None if pc is None else pc['centroid_lon'],dt=r['datetime_utc'],bt=r['t_max_k']))
d=pd.DataFrame(rows); d['zbin']=pd.cut(d.zen,[0,20,40,50,60,70])
pd.set_option('display.width',200)
print(d.groupby('sat').agg(n=('alert','size'),alert=('alert','sum'),tasa=('alert','mean')).round(4))
print(d.groupby(['sat','zbin'],observed=True).agg(n=('alert','size'),alert=('alert','sum')).T.to_string())
a=d[d.alert]
print('alertas por mes y sat'); print(a.groupby([a.dt.str[:7],'sat']).size().unstack(fill_value=0))
print(a[a.zen>=55][['dt','sat','zen','vrp','n','clase','cl','lat','lon','bt']].to_string())
