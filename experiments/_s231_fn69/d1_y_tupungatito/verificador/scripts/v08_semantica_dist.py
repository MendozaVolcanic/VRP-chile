import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v02_clasificar import *
u=cargar_unidades()
tp=u[(u.cat=='OK')&(u.ref=='alerta')&(u.npix>=1)&(u.invalida==0)&(u.mir_mw>0.05)]
print('TP candidatas',len(tp))
rows=[]
for vol in sorted(tp.vol.unique()):
    if vol not in VENT: continue
    idx={(r['sensor'],r['datetime_utc']):r for r in records(vol)}
    for _,x in tp[tp.vol==vol].iterrows():
        r=idx.get((x.sensor,x['dt']))
        if r is None or not r['anomaly_pixels']: continue
        fam=FAM[x['b']]; G=geom(vol,fam)
        ds=np.array([np.hypot(p['fila']-G['p0'][0],p['col']-G['p0'][1])*G['paso'] for p in r['anomaly_pixels']])
        bt=np.array([p['bt_k'] for p in r['anomaly_pixels']])
        dm=float(x.mir_dist); st=G['paso']+1e-9
        pc=r['primary_cluster']
        f,k=M.posicion_de(G['g'],pc['centroid_lat'],pc['centroid_lon']); dcen=np.hypot(f-G['p0'][0],k-G['p0'][1])*G['paso']
        rows.append(dict(vol=vol,b=x['b'],n=len(ds),dmax_ok=abs(ds.max()-dm)<=st,dmin_ok=abs(ds.min()-dm)<=st,dhot_ok=abs(ds[bt.argmax()]-dm)<=st,dcen_ok=abs(dcen-dm)<=st,
                         dany_ok=bool((np.abs(ds-dm)<=st).any()),dmax=ds.max(),dm=dm,mw=x.mir_mw))
df=pd.DataFrame(rows)
print(len(df))
for k,g in [('todas',df),('n>=2',df[df.n>=2]),('n>=3',df[df.n>=3]),('V375',df[df.b=='VIIRS375']),('V750',df[df.b=='VIIRS750']),('MODIS',df[df.b=='MODIS'])]:
    print(k,len(g),{c:round(g[c].mean(),3) for c in ['dmax_ok','dmin_ok','dhot_ok','dcen_ok','dany_ok']})
# azar: para n>=2, fraccion esperada de 'any' si mir_dist fuera independiente? ver diferencia dmax - dm
d2=df[df.n>=2]
print((d2.dmax-d2.dm).describe())
df.to_pickle('v08.pkl')
