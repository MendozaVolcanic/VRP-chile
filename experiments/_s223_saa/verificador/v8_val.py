import sys,collections,json,pickle,math
sys.stdout.reconfigure(encoding='utf-8')
B=r'D:\vrp-trabajo\temporales\s223\ruido_saa'
exec(open(B+r'\verificador\v2_conteos.py',encoding='utf-8').read().split('# duplicados en el 11')[0])
def T(s): return datetime.strptime(s[:16],'%Y-%m-%d %H:%M')
def noche(r): return (r.get('solar_zenith_deg') or 0)>90 and r['datetime_utc'][:10]>='2025-02-15'
rows=pickle.load(open(B+r'\verificador\rows.pkl','rb'))
P=set(tuple(x['id'].split('_')[1:]) for x in json.load(open(B+r'\censo\muestra.json',encoding='utf-8')) if x['estrato']=='P')
Pk=set((a,b,c.replace('-','')[:0]+c) for a,b,c in P)
cache={n:[(T(r['datetime_utc']),r) for r in R if noche(r)] for n,(g,R) in vols.items()}
def nvec(x):
    vol,s,_=x['k']; sat='VIIRS_'+s; t=T(x['r']['datetime_utc'])
    return sum(1 for tt,y in cache[vol] if not y['sensor'].startswith(sat) and 20<=abs((tt-t).total_seconds())/60<=180 and (y.get('vrp_mw') or 0)>0)
val=[x for x in rows if x['npx']>=3 and x['k'][:2]+(x['k'][2],) not in P]
print('validación',len(val),'(P excluidas',len([x for x in rows if x['npx']>=3])-len(val),')')
for x in val: x['nv']=nvec(x)
med=[x for x in val if x['m'] and x['m'].get('r') is not None]; print('medibles',len(med))
d=[x for x in val if x['d']]
p1=[x for x in d if x['dist']>3 and x['nv']==0]
print('P1',len(p1),len(d),len(p1)/len(d))
d3=[x for x in d if x['dist']>3]; print('destellos a >3km',len(d3),'; <=3km',len(d)-len(d3),'; >3km pero con vecina alerta',sum(x['nv']>0 for x in d3))
pers=[x for x in val if x['dist']<=1 and x['nv']>=1 and x['m'] and x['m'].get('r') is not None]
print('P2',sum(x['d'] for x in pers),len(pers))
# P1 solo por distancia
print('P1 alternativo (dist>3 sólo):',len(d3),len(d),len(d3)/len(d))
# rule-destello near crater: dT5 & dT4
near=[x for x in d if x['dist']<=3]
print('destello <=3km: n',len(near),'dT5>=1',sum(x['m']['dT5']>=1 for x in near),'mediana dT4',sorted(x['m']['dT4'] for x in near)[len(near)//2])
far=d3
print('destello >3km: mediana dT4',sorted(x['m']['dT4'] for x in far)[len(far)//2],'dT5 mediana',sorted(x['m']['dT5'] for x in far)[len(far)//2])
# distribución de distancias de todos los destellos de la regla en validación y muestra de "calor persistente" 
