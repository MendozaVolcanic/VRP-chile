import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v00_cargar import *
import numpy as np, pandas as pd
ref=pd.read_csv(BASE+r'\discrepancias\ref_remota\registro_vrp_consolidado.csv')
print(ref.shape); print(ref.Sensor.value_counts().to_dict()); print(ref.Tipo_Registro.value_counts().to_dict())
print(ref['Clasificacion Mirova'].value_counts().to_dict())
ref['t']=pd.to_datetime(ref.Fecha_Satelite_UTC)
u=cargar_unidades(); d=u[u.cat.isin(['D1a','D1b'])].reset_index(drop=True)
d['t']=pd.to_datetime(d['dt'])
rows=[]
for _,x in d.iterrows():
    fam={'MODIS':'MODIS','VIIRS375':'VIIRS375','VIIRS750':'VIIRS'}[x['b']]
    vname={'NevadosDeChillan':['NevadosDeChillan','Nevados de Chillan','NevadosdeChillan'],'PlanchonPeteroa':['PlanchonPeteroa'],'PuyehueCordonCaulle':['PuyehueCordonCaulle','Puyehue-Cordon Caulle']}.get(x.vol,[x.vol])
    sub=ref[ref.Volcan.isin(vname)&(ref.Sensor==fam)]
    dt=(sub.t-x.t).dt.total_seconds()
    near=sub[(dt.abs()<=600)]
    rows.append(dict(vol=x.vol,b=x['b'],dt=x['dt'],mw=x.mir_mw,dist=x.mir_dist,n_filas_10min=len(near),
       filas=' | '.join(f"{r.Fecha_Satelite_UTC[11:19]}:{r.Tipo_Registro}:{r.VRP_MW}:{r.Distancia_km}:{r['Clasificacion Mirova']}" for _,r in near.iterrows())))
df=pd.DataFrame(rows); pd.set_option('display.width',300); pd.set_option('display.max_colwidth',120)
print(df.n_filas_10min.value_counts())
print(df.to_string())
