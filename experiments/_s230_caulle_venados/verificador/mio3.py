import pandas as pd, numpy as np
B='D:/vrp-trabajo/temporales/s230/caulle/'
def piv(df,med): return df.pivot_table(index='p',columns='id',values=med,aggfunc='first')
s=pd.read_csv(B+'medir_sin/pasadas.csv',low_memory=False); s['p']=s.t_utc+s.plat
for med in ['vrp_mw','vrp_corr_mw']:
    w=piv(s,med)
    print('sin',med,' | '.join('%s %.3f(%.0f%%)'%(a,w[a].mean(),100*(w[[c for c in w.columns if c.startswith(a+'_c')]].mean()<w[a].mean()).mean()) for a in ['crater','azufral','sopas','venados','trahuilco']))
d=pd.read_csv(B+'medir_corr/pasadas.csv',low_memory=False)
for med in ['dbt4_area_k','dbt5_area_k']:
    print(med,d[d.tipo=='area'].groupby('clave')[med].mean().round(2).to_dict())
t=d[(d.tipo=='area')&(d.clave=='trahuilco')]
print('trahuilco NaN con cubierto suficiente:',(t.vrp_mw.isna()&(t.cubierto_km>=12.66)).sum())
