import sys,io,json
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v00_cargar import *
import pandas as pd
u=cargar_unidades(); d=u[u.cat.isin(['D1a','D1b'])]
H={}
dif=[]; faltan=0
for _,x in d.iterrows():
    if x.vol not in H:
        H[x.vol]={(r['sensor'],r['datetime_utc']):r for r in json.load(open(rf'C:\vrp-trabajo\temporales\s230\fn69\hoy\{x.vol}.json'))['records']}
    h=H[x.vol].get((x.sensor,x['dt'])); r=record_de(x.vol,x.sensor,x['dt'])[0]
    if h is None: faltan+=1; continue
    cd1=r['diag_codigo_mirova'].get('s1',{}).get('celda_decisiva'); cd2=h['diag_codigo_mirova'].get('s1',{}).get('celda_decisiva')
    if (h['vrp_mw'],len(h['anomaly_pixels']),cd1==cd2,h['diag_codigo_mirova'].get('motivo_vacio'))!=(r['vrp_mw'],len(r['anomaly_pixels']),True,r['diag_codigo_mirova'].get('motivo_vacio')) or h['processed_utc']!=r['processed_utc'] or h['regimen']!=r['regimen']:
        dif.append((x.vol,x.sensor,x['dt'],r['processed_utc'],h['processed_utc'],r['regimen'].get('perfil'),h['regimen'].get('perfil'),h['vrp_mw'],r['vrp_mw']))
print('faltan en hoy:',faltan,' con diferencias:',len(dif))
for z in dif: print(z)
# cuantos records de las 11 cambiaron perfil entre main y hoy?  (muestra)
