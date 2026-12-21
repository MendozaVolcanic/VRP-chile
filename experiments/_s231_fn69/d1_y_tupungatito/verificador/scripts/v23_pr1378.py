import sys,io,json
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
import pandas as pd, numpy as np
BASE=r'C:\vrp-trabajo\temporales\s230'
ref=pd.read_csv(BASE+r'\discrepancias\ref_remota\registro_vrp_consolidado.csv'); ref['t']=pd.to_datetime(ref.Fecha_Satelite_UTC)
ref['vol']=ref.Volcan.replace({'Nevados de Chillan':'NevadosDeChillan'})
a=ref[(ref.Tipo_Registro=='ALERTA_TERMICA')&(ref.VRP_MW>=1)&ref.vol.isin(['Lascar','NevadosDeChillan'])&(ref.t>='2026-09-01')&(ref.t<'2026-11-26')]
print('alertas >=1 MW MIROVA 1-sep a 25-nov (Lascar, Chillan):',len(a))
R={v:json.load(open(rf'C:\vrp-trabajo\temporales\s230\fn69\pr1378\{v}.json'))['records'] for v in ['Lascar','NevadosDeChillan']}
def fam(sensor): return 'MODIS' if sensor.startswith('MODIS') else ('VIIRS' if sensor.endswith('_750') else 'VIIRS375')
rows=[]
for _,x in a.iterrows():
    c=[r for r in R[x.vol] if fam(r['sensor'])==x.Sensor and abs((pd.Timestamp(r['datetime_utc'])-x.t).total_seconds())<=120]
    if not c: rows.append(dict(t=str(x.t),vol=x.vol,sens=x.Sensor,mw=x.VRP_MW,rec=0)); continue
    for r in c:
        cd=r['diag_codigo_mirova'].get('s1',{}).get('celda_decisiva')
        pc=r['primary_cluster']
        rows.append(dict(t=str(x.t),vol=x.vol,sens=x.Sensor,mw=x.VRP_MW,rec=1,sat=r['sensor'],vrp=r['vrp_mw'],clase=r['distance_class'],marg=None if cd is None else round(cd['margen'],3),perfil=r['regimen'].get('perfil'),dayflag=r['diag_codigo_mirova'].get('dayflag'),motivo=r['diag_codigo_mirova'].get('motivo_vacio')))
d=pd.DataFrame(rows); pd.set_option('display.width',200)
print(d.rec.value_counts().to_dict())
x=d[d.rec==1]
print('con record en el PR: n',len(x),' vrp>0 & summit:',((x.vrp>0)&(x.clase=='summit')).sum(),' vrp==0:',(x.vrp==0).sum(),' vrp>0 y no summit:',((x.vrp>0)&(x.clase!='summit')).sum())
print(x[~((x.vrp>0)&(x.clase=='summit'))].to_string())
print(d[d.rec==0].to_string())
