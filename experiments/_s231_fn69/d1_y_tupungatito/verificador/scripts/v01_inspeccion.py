import sys,io,json
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v00_cargar import *
u=cargar_unidades(); d=u[u.cat.isin(['D1a','D1b'])].reset_index(drop=True)
rows=[]
for _,x in d.iterrows():
    r=record_de(x.vol,x.sensor,x['dt'])[0]; dg=r['diag_codigo_mirova']
    cd=dg['s1'].get('celda_decisiva') if 's1' in dg else None
    rows.append(dict(vol=x.vol,sensor=x.sensor,dt=x['dt'],cat=x['cat'],mw=x.mir_mw,dist=x.mir_dist,perfil=r['regimen'].get('perfil'),sha=r['regimen'].get('codigo_sha','')[:7],
       origen=r['regimen'].get('origen'),pv=r['product_version'],motivo=dg['motivo_vacio'],csd=dg['celdas_sin_dato'],
       cp=dg.get('crater_sin_posicion'),inv=dg.get('px_mir_invalido_crater'),sat=dg.get('px_saturados_crater'),bw=dg.get('px_bowtie_crater'),
       mh=dg.get('px_mir_hueco_crater'),th=dg.get('px_tir_hueco_crater'),roi=dg['roi'],sz=r['sensor_zenith_deg'],
       marg=None if cd is None else cd['margen'],zona=None if cd is None else cd['zona'],pase=None if cd is None else cd['pase'],
       vrp=r['vrp_mw'],nan=len(r['anomaly_pixels']),dc=r['distance_class'],alsf=dg.get('alertados_sin_fondo')))
import pandas as pd
pd.set_option('display.width',250); pd.set_option('display.max_columns',40)
df=pd.DataFrame(rows)
print(df.drop(columns=['sha']).to_string())
print(df.perfil.value_counts()); print(df.sha.value_counts()); print(df.pv.value_counts())
df.to_pickle('v01.pkl')
