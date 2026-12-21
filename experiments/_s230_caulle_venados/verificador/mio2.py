import pandas as pd, numpy as np
B='D:/vrp-trabajo/temporales/s230/caulle/'
d=pd.read_csv(B+'medir_corr/pasadas.csv',low_memory=False); d['p']=d.t_utc+d.plat
meta=d.drop_duplicates('p').set_index('p')
def piv(df,med): return df.pivot_table(index='p',columns='id',values=med,aggfunc='first')
# 1) nulo calibrado exacto
for med in ['vrp_mw','vrp_corr_mw']:
    w=piv(d,med)
    for x in ['azufral','sopas']:
        cv=[c for c in w.columns if c.startswith('venados_c')]; cx=[c for c in w.columns if c.startswith(x+'_c')]
        com=w[['venados',x]].dropna().index
        real=w.loc[com,'venados'].mean()-w.loc[com,x].mean()
        nul=[]
        for i in cv:
            for j in cx:
                q=w.loc[com,[i,j]].dropna()
                if len(q)<0.5*len(com): continue
                nul.append(q[i].mean()-q[j].mean())
        nul=np.array(nul)
        print(med,x,'real %.4f'%real,'P5/P95 %.3f/%.3f'%tuple(np.percentile(nul,[5,95])),'frac nulo bajo real %.3f'%(nul<real).mean(),len(nul))
# 2) poder: sd de medias de controles venados
for med in ['vrp_mw','vrp_corr_mw']:
    w=piv(d,med); cv=[c for c in w.columns if c.startswith('venados_c')]
    m=w[cv].mean(); print(med,'ctrl venados medias: mean %.4f sd %.4f P95 %.4f; area %.4f; P95-area %.4f; margen para 50%% pot=%.4f, para 80%%=%.4f'%(m.mean(),m.std(),m.quantile(.95),w['venados'].mean(),m.quantile(.95)-w['venados'].mean(), m.quantile(.95)-w['venados'].mean(), m.quantile(.95)-w['venados'].mean()+0.84*m.std()))
# 3) solo pasadas despejadas segun imagen
for med in ['vrp_mw','vrp_corr_mw']:
    for nom,msk in [('despejada',meta.despejada_imagen==True),('no despejada',meta.despejada_imagen==False)]:
        ps=meta.index[msk]
        w=piv(d,med).loc[ps]
        out=[]
        for a in ['azufral','sopas','venados','trahuilco']:
            ctr=[c for c in w.columns if c.startswith(a+'_c')]
            mc=w[ctr].mean(); out.append('%s %.3f(%.0f%%)'%(a,w[a].mean(),100*(mc<w[a].mean()).mean()))
        print(med,nom,len(ps),' | '.join(out))
# 4) mitades
ps=sorted(meta.index); 
for med in ['vrp_mw']:
    w=piv(d,med)
    for nom,sl in [('1a mitad',ps[:138]),('2a mitad',ps[138:])]:
        ww=w.loc[sl]; ctr=[c for c in ww.columns if c.startswith('venados_c')]
        print(nom,'venados %.3f'%ww['venados'].mean(),'ctrl pct %.0f%%'%(100*(ww[ctr].mean()<ww['venados'].mean()).mean()))
# 5) trahuilco NaN desglose
t=d[(d.tipo=='area')&(d.clave=='trahuilco')]
print('trahuilco NaN',t.vrp_mw.isna().sum(),'cubierto bajo 12.66:',(t.cubierto_km<9.36+0.3+3.0).sum(),'n_pix NaN',t.n_pix.isna().sum())
v=d[(d.tipo=='area')&(d.clave=='venados')]; print('venados NaN',v.vrp_mw.isna().sum(),'cub bajo 7.47',(v.cubierto_km<7.47).sum())
print('cubierto P5',meta.cubierto_km.quantile(.05).round(2),'min',meta.cubierto_km.min())
# 6) noches con dato
n=pd.read_csv(B+'medir_corr/noches.csv'); print('noches',len(n),{a:int(n[a+'_vrp_mw'].notna().sum()) for a in ['crater','azufral','sopas','venados','trahuilco']})
# 7) sin geoloc
s=pd.read_csv(B+'medir_sin/pasadas.csv',low_memory=False)
for med in ['vrp_mw','vrp_corr_mw']:
    w=piv(s,med)
    print('sin',med,' | '.join('%s %.3f(%.0f%%)'%(a,w[a].mean(),100*(w[[c for c in w.columns if c.startswith(a+'_c')]].mean()<w[a].mean()).mean()) for a in ['crater','azufral','sopas','venados','trahuilco']))
# 8) temperatura BT apilado
for med in ['dbt4_area_k','dbt5_area_k']:
    a=d[d.tipo=='area'].groupby('clave')[med].mean().round(2); print(med,a.to_dict())
