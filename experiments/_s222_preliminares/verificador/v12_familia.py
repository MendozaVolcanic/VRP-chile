import pandas as pd,numpy as np
from scipy import stats
P=pd.read_pickle('v09_P.pkl');df=pd.read_pickle('v02_df.pkl');c=pd.read_pickle('v06_controles.pkl')
def fam(s): return 'MODIS' if s.startswith('MODIS') else ('V750' if s.endswith('_750') else 'V375')
df['fam']=df.sensor.map(fam);P['fam']=P.sensor.map(fam);c['fam']=c.sensor.map(fam)
v=df[df.valida]
print('pasadas validas por familia (prelim):',v.groupby('fam').size().to_dict())
ll=c[(c.vol=='Llaima')&c.valida]
print('Llaima validas por familia:',ll.groupby('fam').size().to_dict(),' pub:',ll[ll.pub5].groupby('fam').size().to_dict())
# preliminares dispersas (cat) y todas las no fuente-fuerte
disp=P[P.cat=='dispersa']
out=[]
for f in ['V375','V750','MODIS']:
    n=(v.fam==f).sum(); k=(disp.fam==f).sum(); kall=((P.fam==f)&(~P.cat.isin(['fuente_fija_tierra_10+']))&(P.cat!='agua')).sum()
    nl=(ll.fam==f).sum(); kl=((ll.fam==f)&ll.pub5).sum()
    out.append((f,n,k,round(1000*k/n,2),kall,round(1000*kall/n,2),nl,kl,round(1000*kl/nl,2)))
print(pd.DataFrame(out,columns=['fam','pasadas','dispersas','x1000','no_fuerte_ni_agua','x1000','Llaima_pasadas','Llaima_pub','Llaima_x1000']).to_string())
# Fisher: dispersas V375 vs Llaima V375
for f in ['V375']:
    a=(disp.fam==f).sum();n=(v.fam==f).sum();b=((ll.fam==f)&ll.pub5).sum();m=(ll.fam==f).sum()
    print(f,'Fisher dispersas vs Llaima',stats.fisher_exact([[a,n-a],[b,m-b]]))
# Lugar: Llaima posiciones/ vza
print(ll[ll.pub5][['dt','sensor','pcv','pcd','vza']].to_string())
