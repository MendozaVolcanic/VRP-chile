import json,pickle,collections,sys
sys.stdout.reconfigure(encoding='utf-8')
B=r'D:\vrp-trabajo\temporales\s223\ruido_saa'
rows=pickle.load(open(B+r'\verificador\rows.pkl','rb'))
cand=json.load(open(B+r'\candidatas.json',encoding='utf-8'))['alertas']
ca={(a['vol'],a['sat'],a['t']):a for a in cand}
for x in rows:
    vol,s,t=x['k']; x['a']=ca[(vol,'VIIRS_'+s,x['r']['datetime_utc'][:16])]
P=[x for x in rows if x['g']=='11' and x['pub'] and x['d']]
print('11 publicadas destello',len(P),'dist<=3km',sum(x['dist']<=3 for x in P),'dT5>=1',sum(x['m']['dT5']>=1 for x in P),'con vecina alerta',sum(x['a']['n_vec_alerta']>0 for x in P),'c2',sum(x['a']['c2'] for x in P), 'npx',collections.Counter(x['npx'] for x in P))
# publicadas dest: dT5 plano (<0.5) 
print('dT5<0.5',sum(abs(x['m']['dT5'])<0.5 for x in P))
# explicadas
for k in [('Lastarria','SNPP','2026-10-09'),('Isluga','NOAA20','2026-11-15'),('PlanchonPeteroa','NOAA20','2026-09-15'),('Tupungatito','NOAA21','2026-09-17'),('Tupungatito','NOAA20','2026-11-01')]:
    for x in rows:
        if x['k'][0]==k[0] and x['k'][1]==k[1] and x['r']['datetime_utc'][:10]==k[2]:
            print(k,x['pub'],x['d'],x['npx'],x['vrp'],round(x['dist'],2),{a:round(b,2) for a,b in x['m'].items() if a in('dT4','dT5','r','dM13','dT4min')} if x['m'] else None,'vec',x['a']['n_vec_alerta'])
# validación P1 desglose: destello en alertas >=3px (no entraron a P)
val=[x for x in rows if x['npx']>=3]
print('alertas>=3px',len(val))
