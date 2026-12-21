import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v00_cargar import *
import numpy as np, pandas as pd
u=cargar_unidades()
print(u.ref.value_counts().to_dict()); print(u.cat.value_counts().to_dict())
print(u.groupby(['cat','ref']).size())
# TN: MIROVA 'cero', ninguna alerta nuestra, noche, no invalida
tn=u[(u.ref=='cero')&(u.pc_vrp.fillna(0)==0)&(u.npix.fillna(0)==0)&(u.dia==0)&(u.invalida==0)&(u.cat.isin(['OK']))]
print('TN',len(tn))
vols=sorted(u[u.cat.isin(['D1a','D1b'])].vol.unique())
rows=[]
for vol in vols:
    idx={}
    for r in records(vol): idx[(r['sensor'],r['datetime_utc'])]=r
    t=tn[tn.vol==vol]
    for _,x in t.iterrows():
        r=idx.get((x.sensor,x['dt']))
        if r is None: continue
        dg=r['diag_codigo_mirova']; cd=dg.get('s1',{}).get('celda_decisiva')
        rows.append(dict(vol=vol,sensor=x.sensor,b=x['b'],dt=x['dt'],marg=None if cd is None else cd['margen'],motivo=dg.get('motivo_vacio'),perfil=r['regimen'].get('perfil'),csd=dg.get('celdas_sin_dato')))
df=pd.DataFrame(rows); df.to_pickle('v03_tn.pkl')
print(len(df), df.marg.isna().sum(),'sin margen')
d=df.dropna(subset=['marg'])
def frac(g):
    m=g.marg
    return pd.Series(dict(n=len(m),p_lt40=(m<0.4).mean(),p_40_75=((m>=0.4)&(m<0.75)).mean(),p_ge75=(m>=0.75).mean(),p_ge90=(m>=0.9).mean(),med=m.median(),q90=m.quantile(.9)))
pd.set_option('display.width',200)
print(d.groupby(['vol','b']).apply(frac).round(3).to_string())
print(frac(d))
