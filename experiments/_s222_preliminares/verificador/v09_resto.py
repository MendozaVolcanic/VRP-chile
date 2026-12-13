import pandas as pd,numpy as np,json
from scipy import stats
P=pd.read_pickle('v04_P.pkl');df=pd.read_pickle('v02_df.pkl')
F=pd.read_csv('v07_fuentes_agua.csv')
def hav(a,b,c,d):
    r=np.pi/180;p=np.sin((c-a)*r/2)**2+np.cos(a*r)*np.cos(c*r)*np.sin((d-b)*r/2)**2
    return 2*6371*np.arcsin(np.sqrt(p))
# membresía: dentro de 1 km del centro de una fuente (>=3 noches) del mismo volcán
P['src']=-1;P['src_noches']=0
for i,r in P.iterrows():
    f=F[F.vol==r.vol]
    if len(f)==0: continue
    d=hav(f.lat.values,f.lon.values,r.hlat,r.hlon);k=d.argmin()
    if d[k]<=1.0: P.loc[i,'src']=int(f.iloc[k].fuente);P.loc[i,'src_noches']=int(f.iloc[k].noches)
P['cat']='dispersa'
P.loc[P.sobre_agua,'cat']='agua'
P.loc[(~P.sobre_agua)&(P.src_noches>=3),'cat']='fuente_fija_tierra_3+'
P.loc[(~P.sobre_agua)&(P.src_noches>=10),'cat']='fuente_fija_tierra_10+'
print(P.cat.value_counts())
print(pd.crosstab(P.vol,P.cat).assign(total=lambda x:x.sum(1)).sort_values('total',ascending=False).to_string())
# tasa de ruido de fondo: dispersa / pasadas válidas; contra Llaima
c=pd.read_pickle('v06_controles.pkl')
ll=c[c.vol=='Llaima'];nl=int(ll.valida.sum());kl=int(ll.pub5.sum());print('Llaima',kl,nl,kl/nl)
val=df[df.valida].groupby('vol').size()
disp=P[P.cat=='dispersa'].groupby('vol').size().reindex(val.index).fillna(0)
t=pd.DataFrame({'pasadas':val,'dispersas':disp});t['tasa_%']=100*t.dispersas/t.pasadas
t['esperadas_llaima']=t.pasadas*kl/nl
t['p_poisson_exceso']=[stats.poisson.sf(k-1,m) for k,m in zip(t.dispersas,t.esperadas_llaima)]
print(t.sort_values('p_poisson_exceso').to_string())
print('total dispersas',t.dispersas.sum(),'esperadas con tasa Llaima',round(t.esperadas_llaima.sum(),1),'tasa global dispersa %',round(100*t.dispersas.sum()/t.pasadas.sum(),3))
P.to_pickle('v09_P.pkl'); t.to_csv('v09_resto.csv')
# sensor de Llaima 13
print(ll[ll.pub5].sensor.value_counts())
