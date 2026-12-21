import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
import pandas as pd, numpy as np
a=pd.read_csv(r'C:\vrp-trabajo\temporales\s230\fn69\salidas\d1_clasificadas.csv').rename(columns={'cat':'Ke'})
m=pd.read_pickle('v02.pkl')
print(a.Ke.value_counts().sort_index().to_dict()); print(m.K.value_counts().sort_index().to_dict())
j=m.merge(a,left_on=['vol','sensor','dt'],right_on=['vol','sensor','dt'],how='outer',indicator=True,suffixes=('_v','_e'))
print(j._merge.value_counts().to_dict())
d=j[j.K!=j.Ke]
pd.set_option('display.width',250); pd.set_option('display.max_columns',50)
print('DIFERENCIAS',len(d))
print(d[['vol','sensor','dt','mw','mir_dist_v','K','Ke','margen_v','margen_e','rango7x7','d_celda','d_dec_X0','dec_compat','d7_min','d7_max']].to_string())
print('margen distinto >0.001:',(abs(j.margen_v-j.margen_e)>1e-3).sum())
print('dist rango:'); print(a.rango7x7.head(3).tolist(), m[['d7_min','d7_max']].head(3).values.tolist())
j['rng_ok']=j.apply(lambda r: f"{r.d7_min:.2f}-{r.d7_max:.2f}"==r.rango7x7,axis=1)
print('rango 7x7 igual:',j.rng_ok.sum(),'/',len(j))
print(j[~j.rng_ok][['vol','sensor','rango7x7','d7_min','d7_max']].to_string())
print(a.columns.tolist())
