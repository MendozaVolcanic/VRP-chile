import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
import pandas as pd, numpy as np
m=pd.read_pickle('v02.pkl'); tn=pd.read_pickle('v03_tn.pkl').dropna(subset=['marg'])
# 1 pasada nocturna TN por unidad: p = P(margen_TN >= margen observado) en el mismo volcan y familia
def p_de(x):
    g=tn[(tn.vol==x.vol)&(tn.b==x['b'])].marg.values
    return (g>=x.margen).mean() if len(g) else np.nan
k=m[m.K.isin(['K5','K6','K7','K4'])&m.margen.notna()].copy()
k['p_tn']=k.apply(p_de,axis=1)
# NdC MODIS son de dia; el nulo TN es nocturno: marcar
k['dia']=k.sensor.str.startswith('MODIS')&k.vol.eq('NevadosDeChillan')
pd.set_option('display.width',200)
print(k.groupby('K').agg(n=('p_tn','size'),mediana_p=('p_tn','median'),suma_p=('p_tn','sum')))
kk=k[k.K.isin(['K5','K6'])]
print('K5+K6: n',len(kk),'esperado bajo nulo de margen>=umbral propio (suma p):',round(kk.p_tn.sum(),2))
print('K5 con p_tn>0.10:'); print(kk[kk.p_tn>0.10][['vol','b','dt','K','margen','p_tn']].to_string())
print('prob de >=40 K5+K6=43 con p medio %.3f (binomial aprox) -> '%kk.p_tn.mean())
from math import comb
pm=kk.p_tn.mean(); n=len(kk)
print('P(todas "<=" p)= ',pm**n)
# K5 con margen>=0.9: cuantos y p
print('margen>=0.9:',(kk.margen>=0.9).sum(),' p_tn mediana en esos:',kk[kk.margen>=0.9].p_tn.median())
k.to_pickle('v20.pkl')
