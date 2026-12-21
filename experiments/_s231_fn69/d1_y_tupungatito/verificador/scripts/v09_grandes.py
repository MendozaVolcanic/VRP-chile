import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v00_cargar import *
import numpy as np, pandas as pd
ref=pd.read_csv(BASE+r'\discrepancias\ref_remota\registro_vrp_consolidado.csv')
ref['t']=pd.to_datetime(ref.Fecha_Satelite_UTC)
VN={'NevadosDeChillan':'NevadosDeChillan','Nevados de Chillan':'NevadosDeChillan','Puyehue-Cordon Caulle':'PuyehueCordonCaulle'}
ref['vol']=ref.Volcan.map(lambda v:VN.get(v,v))
u=cargar_unidades(); u['t']=pd.to_datetime(u['dt'])
vols=set(u.vol.unique())
a=ref[(ref.Tipo_Registro=='ALERTA_TERMICA')&(ref.VRP_MW>=1.0)&ref.vol.isin(vols)].copy()
print('alertas >=1 MW (Tier A) en consolidado:',len(a), a.t.min(), a.t.max())
def fam_ok(sens,b): return {'MODIS':b=='MODIS','VIIRS375':b=='VIIRS375','VIIRS':b=='VIIRS750'}[sens]
rows=[]
for _,x in a.iterrows():
    cand=u[(u.vol==x.vol)&((u.t-x.t).abs()<=pd.Timedelta(minutes=7))]
    cand=cand[[fam_ok(x.Sensor,b) for b in cand['b']]]
    if len(cand)==0:
        rows.append(dict(t=x.Fecha_Satelite_UTC,vol=x.vol,sens=x.Sensor,mw=x.VRP_MW,dist=x.Distancia_km,cat='SIN_UNIDAD',tramo=None,dia=None,pc_vrp=None,pub=None,marg=None,K=None)); continue
    for _,c in cand.iterrows():
        rec=record_de(c.vol,c.sensor,c['dt']); rec=rec[0] if rec else None
        cd=None if rec is None else rec['diag_codigo_mirova'].get('s1',{}).get('celda_decisiva')
        rows.append(dict(t=x.Fecha_Satelite_UTC,vol=x.vol,sens=x.Sensor,mw=x.VRP_MW,dist=x.Distancia_km,cat=c['cat'],tramo=c.tramo,dia=c.dia,pc_vrp=c.pc_vrp,pub=c.pub,sat=c.sensor,marg=None if cd is None else round(cd['margen'],3)))
df=pd.DataFrame(rows)
pd.set_option('display.width',250)
print(df.groupby(['cat']).size())
print(df[df.cat.isin(['D1a','D1b','SIN_UNIDAD','D2','D3','D4','N','S0b','invalida_sin_alerta'])].sort_values('t').to_string())
df.to_pickle('v09.pkl')
