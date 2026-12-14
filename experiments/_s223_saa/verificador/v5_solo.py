import json,pickle,collections,sys
sys.stdout.reconfigure(encoding='utf-8')
B=r'D:\vrp-trabajo\temporales\s223\ruido_saa'
rows=pickle.load(open(B+r'\verificador\rows.pkl','rb'))
cv=json.load(open(B+r'\comparacion_via_k_main.json',encoding='utf-8'))
print(cv.keys(), cv['noches']['campos'])
fl=[dict(zip(cv['noches']['campos'],f)) for f in cv['noches']['filas']]
print(len(fl), collections.Counter(f['b'] for f in fl))
v=[f for f in fl if f['b']=='VIIRS375' and f['noche']>='2026-09-15' and f['via_pub']==1]
print('publicadas',len(v))
for lab in ('lab_tabla','lab_comb'):
    print(lab,collections.Counter(f[lab] for f in v))
# mapa noche-sat -> alertas
by=collections.defaultdict(list)
for x in rows:
    vol,s,t=x['k']; by[(vol,'VIIRS_'+s,t[:4]+'-'+t[5:7]+'-'+t[8:10] if False else x['r']['datetime_utc'][:10])].append(x)
for lab in('lab_tabla','lab_comb'):
    neg=[f for f in v if f[lab]=='neg']
    ok=[];nomatch=0
    for f in neg:
        xs=by.get((f['vol'],f['sat'],f['noche']))
        if not xs: nomatch+=1; continue
        # alertas publicadas de esa noche-satelite
        p=[x for x in xs if x['pub']]
        if p and all(x['d'] for x in p): ok.append((f['vol'],f['sat'],f['noche']))
    print(lab,'sólo nosotros',len(neg),'sin alerta mapeada',nomatch,'explicadas sólo por destellos',len(ok),ok)
# 'sat' formato
print(v[0])
