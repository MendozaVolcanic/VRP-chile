import pandas as pd, numpy as np
B='C:/vrp-trabajo/temporales/s225/villarrica/'
d=pd.read_csv(B+'verificador/pasadas.csv'); a=d[d.nom=='AREA']
print('pasadas area medidas',len(a),'npix disco distribucion',a.npix.value_counts().sort_index().to_dict(),'nfin',a.nfin.value_counts().sort_index().to_dict())
c=d[d.nom!='AREA']; print('controles npix',c.npix.value_counts().sort_index().to_dict())
ok=d[~d.sat]; vc=ok[ok.nom!='AREA'].groupby(['nom','noche']).suma.max(); piso=np.percentile(vc,95)
va=a.groupby('noche').suma.max()
print('area top noches'); print(va.sort_values(ascending=False).head(8))
print('piso',piso,'P99',np.percentile(vc,99),'max',vc.max(),'P50',vc.median())
print('area noches>piso',list(va[va>piso].index))
m=pd.read_csv(B+'insumos/registro_vrp_consolidado.csv'); m=m[(m.Volcan=='Villarrica')&(m.Sensor=='VIIRS375')]
m['t']=pd.to_datetime(m.Fecha_Satelite_UTC); m=m[m.t.dt.hour<=11]; m['noche']=(m.t-pd.Timedelta(hours=12)).dt.date.astype(str)
for n in va[va>piso].index: print(n,m[m.noche==n][['Fecha_Satelite_UTC','VRP_MW']].values.tolist(), a[a.noche==n][['pasada','suma','npix']].values.tolist())
print('alertas MIROVA'); print(m[m.VRP_MW>0.05][['Fecha_Satelite_UTC','VRP_MW']].to_string())
print('noches area>0.05 MW (lab) y n calla',(va>0.1).sum())
