import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v02_clasificar import *
u=cargar_unidades()
tp=u[(u.cat=='OK')&(u.ref=='alerta')&(u.npix>=1)&(u.invalida==0)&(u.mir_mw>0.05)]
rows=[]
for vol in sorted(tp.vol.unique()):
    if vol not in VENT: continue
    idx={(r['sensor'],r['datetime_utc']):r for r in records(vol)}
    for _,x in tp[tp.vol==vol].iterrows():
        r=idx.get((x.sensor,x['dt']))
        if r is None or not r['anomaly_pixels']: continue
        G=geom(vol,FAM[x['b']])
        ds=np.array([np.hypot(p['fila']-G['p0'][0],p['col']-G['p0'][1])*G['paso'] for p in r['anomaly_pixels']])
        dm=float(x.mir_dist)
        rows.append(dict(vol=vol,b=x['b'],err=np.min(np.abs(ds-dm)),errmax=abs(ds.max()-dm)))
d=pd.DataFrame(rows)
for b,g in d.groupby('b'):
    print(b,len(g),'|d_max-dm|<=0.006:',round((g.errmax<=0.006).mean(),3),' <=0.011:',round((g.errmax<=0.011).mean(),3),' <=0.05:',round((g.errmax<=0.05).mean(),3),'  min-any<=0.011:',round((g.err<=0.011).mean(),3))
# para las 69: celdas a distancia exacta
res=pd.read_pickle('v02.pkl')
out=[]
for _,x in res.iterrows():
    G=geom(x.vol,FAM[x['b']]); ex=np.abs(G['d0']-x.mir_dist)<=0.0111
    cells=np.argwhere(ex)
    w=G['w7']
    out.append(dict(vol=x.vol,b=x['b'],dt=x['dt'],K=x.K,mir=x.mir_dist,n_exact=int(ex.sum()),n_exact_en7=int((ex&w).sum())))
o=pd.DataFrame(out); pd.set_option('display.width',200)
print(o.groupby(['b']).agg(n=('K','size'),sin_celda_exacta=('n_exact',lambda s:(s==0).sum()),med_cells=('n_exact','median')))
print(o[o.n_exact==0][['vol','b','dt','K','mir']].to_string())
print(o[(o.K.isin(['K5','K6','K7']))].groupby('K').agg(n=('K','size'),en7_0=('n_exact_en7',lambda s:(s==0).sum())))
print(o[(o.K.isin(['K5','K6','K7']))&(o.n_exact_en7==0)][['vol','b','dt','K','mir','n_exact']].to_string())
o.to_pickle('v18.pkl')
