import pandas as pd, numpy as np, sys
B='D:/vrp-trabajo/temporales/s230/caulle/'
d=pd.read_csv(B+'medir_corr/pasadas.csv',low_memory=False)
d['p']=d.t_utc+d.plat
areas=['crater','azufral','sopas','venados','trahuilco']
for med in ['vrp_mw','vrp_corr_mw']:
    print('==',med)
    w=d.pivot_table(index='p',columns='id',values=med,aggfunc='first')  # NaN preserved
    for a in areas:
        ctr=[c for c in w.columns if c.startswith(a+'_c')]
        ma=w[a].mean(); mc=w[ctr].mean()
        print(a,'n=',w[a].notna().sum(),'media=%.4f'%ma,'nctrl',len(ctr),'frac_ctrl_bajo=%.3f'%(mc<ma).mean(),'ctrl med/p95=%.4f/%.4f'%(mc.median(),mc.quantile(.95)))
    rng=np.random.default_rng(1)
    for x in ['azufral','sopas']:
        com=w[['venados',x]].dropna().index
        dif=(w.loc[com,'venados']-w.loc[com,x]).mean()
        cv=[c for c in w.columns if c.startswith('venados_c')]; cx=[c for c in w.columns if c.startswith(x+'_c')]
        ds=[]
        for _ in range(4000):
            i=rng.choice(cv); j=rng.choice(cx)
            q=w[[i,j]].dropna()
            ds.append((q[i]-q[j]).mean())
        ds=np.array(ds)
        print('V-%s'%x,'n_com',len(com),'dif=%.4f'%dif,'pct entre pares=%.3f'%(ds<dif).mean(),'pares p2.5/50/97.5',np.percentile(ds,[2.5,50,97.5]).round(4))
        # bootstrap noches
        nn=d.drop_duplicates('p').set_index('p').noche
        dd=(w.loc[com,'venados']-w.loc[com,x]); g=dd.groupby(nn.loc[com])
        s=g.sum().values;c=g.count().values
        idx=rng.integers(0,len(s),(2000,len(s)))
        bt=s[idx].sum(1)/c[idx].sum(1)
        print('   IC95 noches',np.percentile(bt,[2.5,97.5]).round(4))
# inyeccion
for med in ['vrp_mw','vrp_corr_mw']:
    i=pd.read_csv(B+'medir_inyeccion/pasadas.csv',low_memory=False); i['p']=i.t_utc+i.plat
    a=d[(d.tipo=='area')&(d.clave=='venados')].set_index('p')[med]; b=i[(i.tipo=='area')&(i.clave=='venados')].set_index('p')[med]
    print('inyeccion',med,'media corr %.4f inj %.4f dif %.4f'%(a.mean(),b.mean(),(b-a).mean()),'dif min/max',(b-a).min().round(3),(b-a).max().round(3),'n',a.notna().sum(),b.notna().sum())
    for k in ['crater','azufral','sopas','trahuilco']:
        a2=d[(d.tipo=='area')&(d.clave==k)].set_index('p')[med]; b2=i[(i.tipo=='area')&(i.clave==k)].set_index('p')[med]
        print('  otra',k,(b2-a2).abs().max())
