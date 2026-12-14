import pickle,collections,sys
sys.stdout.reconfigure(encoding='utf-8')
U,res=pickle.load(open(r'D:\vrp-trabajo\temporales\s223\ruido_saa\verificador\med.pkl','rb'))
def dist(r):
    d=r.get('final_hotspot_dist_km')
    return d if d is not None else r['anomaly_pixels'][0]['dist_km']
def dest(m): return bool(m and m['dT4']>=5 and m['dT4min']>0 and m.get('r') is not None and m['r']<0.3)
rows=[]
for k,(g,r) in U.items():
    m=res[k]; pub=(r.get('distance_class')=='summit') if g=='11' else dist(r)<=5
    rows.append(dict(k=k,g=g,pub=pub,vrp=r['vrp_mw'],npx=r['n_anomalous_pixels'],m=m,d=dest(m),dist=dist(r),r=r))
for g in('11','32'):
    X=[x for x in rows if x['g']==g]
    def line(nom,S):
        one=[x for x in S if x['npx']==1]
        nasa=[x for x in one if x['m'] and x['m'].get('dM13') is not None and x['m']['dM13']<1]
        print(g,f"{nom:28s} n={len(S):4d} destello={sum(x['d'] for x in S):4d} NASA quita={len(nasa)} (destello {sum(x['d'] for x in nasa)})  1px={len(one)}")
    line('todas',X);line('publicadas',[x for x in X if x['pub']]);line('1MW o mas',[x for x in X if x['vrp']>=1]);line('1MW publicadas',[x for x in X if x['vrp']>=1 and x['pub']])
# NASA alternativo: filtro con 2K
for g in('11','32'):
    X=[x for x in rows if x['g']==g and x['npx']==1 and x['m'] and x['m'].get('dM13') is not None]
    print(g,'1px medibles',len(X),'dM13<1',sum(x['m']['dM13']<1 for x in X),'dM13<2',sum(x['m']['dM13']<2 for x in X))
pickle.dump(rows,open(r'D:\vrp-trabajo\temporales\s223\ruido_saa\verificador\rows.pkl','wb'))
