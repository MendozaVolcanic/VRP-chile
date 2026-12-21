import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v00_cargar import *
import numpy as np, pandas as pd
u=cargar_unidades()
vols=sorted(u[u.cat.isin(['D1a','D1b'])].vol.unique())
rows=[]
for vol in vols:
    for r in records(vol):
        dg=r['diag_codigo_mirova']
        has='crater_sin_posicion' in dg
        cnt=sum(1 for k in ('px_saturados_crater','px_mir_invalido_crater','px_mir_hueco_crater','px_tir_hueco_crater') if (dg.get(k) or 0)>0)
        rows.append(dict(vol=vol,sensor=r['sensor'],dt=r['datetime_utc'],perfil=r['regimen'].get('perfil'),has=has,k3=has and (cnt>0 or bool(dg.get('crater_sin_posicion'))),motivo=dg.get('motivo_vacio'),csd=dg.get('celdas_sin_dato') or 0,dayflag=dg.get('dayflag')))
df=pd.DataFrame(rows)
print(df.groupby('perfil').agg(n=('has','size'),con_contadores=('has','sum')))
c=df[df.has&(df.dayflag==0)]
print('con contadores noche',len(c),'k3 por contadores',c.k3.sum(),round(c.k3.mean(),4))
print('motivo_vacio no nulo (todas):',df.motivo.notna().mean().round(4), df.motivo.value_counts().to_dict())
print('csd>0:',(df.csd>0).mean().round(4),' csd>500',(df.csd>500).mean().round(4))
print(df[(df.perfil=='_s172_retro_paquete')].motivo.value_counts(dropna=False).to_dict())
# por sensor y volcan, en las 69, cuantos tienen contadores
d=u[u.cat.isin(['D1a','D1b'])]
n=0
for _,x in d.iterrows():
    r=record_de(x.vol,x.sensor,x['dt'])[0]; n+='crater_sin_posicion' in r['diag_codigo_mirova']
print('de las 69 con contadores presentes:',n)

print('---- tasa de perdida real (sin bowtie) entre records con contadores, noche')
rows=[]
for vol in vols:
    for r in records(vol):
        dg=r['diag_codigo_mirova']
        if 'crater_sin_posicion' not in dg or dg.get('dayflag')!=0: continue
        sat=(dg.get('px_saturados_crater') or 0)>0; mh=(dg.get('px_mir_hueco_crater') or 0)>0; th=(dg.get('px_tir_hueco_crater') or 0)>0
        inv=(dg.get('px_mir_invalido_crater') or 0)>0; bw=(dg.get('px_bowtie_crater') or 0)>0; sp=bool(dg.get('crater_sin_posicion'))
        rows.append(dict(sensor=r['sensor'],fam='V750' if r['sensor'].endswith('_750') else ('MODIS' if r['sensor'].startswith('MODIS') else 'V375'),sat=sat,mh=mh,th=th,inv=inv,bw=bw,sp=sp,real=sat or mh or th or sp,alert=len(r['anomaly_pixels'])>0))
d=pd.DataFrame(rows)
print(d.groupby('fam')[['sat','mh','th','inv','bw','sp','real']].mean().round(4)); print(d.groupby('fam').size())
