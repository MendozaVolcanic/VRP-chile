import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v00_cargar import *
import numpy as np, pandas as pd
df=pd.read_pickle('v09.pkl')
s=df[df.cat=='SIN_UNIDAD'].copy(); s['t']=pd.to_datetime(s.t)
print(s.groupby(s.t.dt.to_period('M')).size().to_dict())
print('min',s.t.min(),'max',s.t.max())
u=cargar_unidades(); print('unidades rango',u['dt'].min(),u['dt'].max()); print(u.groupby('tramo').dt.agg(['min','max']))
def fam_ok(sens,sensor):
    if sens=='MODIS': return sensor.startswith('MODIS')
    if sens=='VIIRS375': return sensor.startswith('VIIRS') and not sensor.endswith('_750')
    return sensor.endswith('_750')
rows=[]
for _,x in s.iterrows():
    out=dict(t=str(x.t),vol=x.vol,sens=x.sens,mw=x.mw,dist=x.dist,rec=0)
    for r in records(x.vol):
        if not fam_ok(x.sens,r['sensor']): continue
        dtt=pd.Timestamp(r['datetime_utc'])
        if abs((dtt-x.t).total_seconds())<=420:
            dg=r['diag_codigo_mirova']; cd=dg.get('s1',{}).get('celda_decisiva') if isinstance(dg.get('s1'),dict) else None
            out.update(rec=1,sat=r['sensor'],vrp=r['vrp_mw'],npix=len(r['anomaly_pixels']),dayflag=dg.get('dayflag'),mot=dg.get('motivo_vacio'),marg=None if cd is None else round(cd['margen'],3),clase=r['distance_class'],perfil=r['regimen'].get('perfil'))
            break
    rows.append(out)
d=pd.DataFrame(rows); d.to_pickle('v10.pkl')
pd.set_option('display.width',250); pd.set_option('display.max_rows',300)
print(d.rec.value_counts().to_dict())
print(d.groupby(d.t.str[:7]).agg(n=('mw','size'),conrec=('rec','sum')))
d['dia']=d.dayflag
print(d[d.rec==1].groupby(['dia']).size())
d['mes']=d.t.str[:7]
print(d[d.rec==1].assign(pub=lambda z:(z.vrp>0)).groupby(['dia','pub']).size())
