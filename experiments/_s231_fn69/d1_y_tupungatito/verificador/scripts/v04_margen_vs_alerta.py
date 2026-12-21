import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v00_cargar import *
import numpy as np, pandas as pd
u=cargar_unidades()
vols=sorted(u[u.cat.isin(['D1a','D1b'])].vol.unique())
rows=[]
for vol in vols:
    for r in records(vol):
        dg=r['diag_codigo_mirova']; cd=dg.get('s1',{}).get('celda_decisiva') if isinstance(dg.get('s1'),dict) else None
        np_=len(r['anomaly_pixels'])
        rows.append(dict(vol=vol,sensor=r['sensor'],marg=None if cd is None else cd['margen'],npix=np_,mot=dg.get('motivo_vacio'),vrp=r['vrp_mw'],dayflag=dg.get('dayflag')))
df=pd.DataFrame(rows)
print(len(df))
v=df[df.mot.isna()&df.marg.notna()]
print('sin alerta, con margen: n',len(v[v.npix==0]),'margen>=1:',(v[v.npix==0].marg>=1).sum(), 'max',v[v.npix==0].marg.max())
a=v[v.npix>0]
print('con alerta: n',len(a),'margen>=1:',(a.marg>=1).sum(),'margen<1:',(a.marg<1).sum())
print(a.marg.describe())
print('noche sin alerta: margen cuantiles',v[(v.npix==0)&(v.dayflag==0)].marg.quantile([.5,.9,.99,.999]).to_dict())
