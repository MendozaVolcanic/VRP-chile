import json,glob,os,collections
from datetime import datetime
B=r'D:\vrp-trabajo\temporales\s223\ruido_saa'
def load(p):
    d=json.load(open(p,encoding='utf-8')); return d['records'] if isinstance(d,dict) else d
V375={'VIIRS_SNPP','VIIRS_NOAA20','VIIRS_NOAA21'}
H11=[os.path.basename(f)[:-5] for f in glob.glob(B+r'\datos_main\*.json') if any(r.get('via_codigo_mirova') for r in load(f)[:50])]
vols={}
for n in H11:
    vols[n]=('11',[r for r in load(B+rf'\datos_main\{n}.json') if r.get('via_codigo_mirova')])
for f in glob.glob(B+r'\datos_historia_34\*.json'):
    n=os.path.basename(f)[:-5]; R=load(f)
    p=B+rf'\datos_sombra_34\{n}.json'
    if os.path.exists(p): R=R+load(p)
    seen=set();o=[]
    for r in R:
        k=(r['sensor'],r['datetime_utc'][:16])
        if k in seen or not r.get('via_codigo_mirova'): continue
        seen.add(k);o.append(r)
    vols[n]=('32',o)
# duplicados en el 11
for n,(g,R) in vols.items():
    if g=='11':
        c=collections.Counter((r['sensor'],r['datetime_utc'][:16]) for r in R)
        d=sum(1 for v in c.values() if v>1)
        if d: print('dup 11',n,d)
def T(s): return datetime.strptime(s[:16],'%Y-%m-%d %H:%M')
def noche(r): return (r.get('solar_zenith_deg') or 0)>90 and r['datetime_utc'][:10]>='2025-02-15'
res=collections.Counter(); ais=[]; 
alt=collections.Counter()
for n,(g,R) in vols.items():
    Rn=[r for r in R if noche(r)]
    allp=[(T(r['datetime_utc']),r) for r in Rn]
    for r in Rn:
        if r['sensor'] not in V375: continue
        npx=r.get('n_anomalous_pixels') or 0
        al=(r.get('vrp_mw') or 0)>0
        if npx>0 and not al: alt[(g,'npx>0 sin vrp')]+=1
        if al and npx==0: alt[(g,'vrp>0 npx0')]+=1
        if not al: continue
        res[(g,'alertas')]+=1
        if npx!=1: continue
        res[(g,'un_px')]+=1
        t=T(r['datetime_utc']); sat=r['sensor']
        m=[x for tt,x in allp if x['sensor']==sat+'_750' and abs((tt-t).total_seconds())<=300]
        malert=any((x.get('vrp_mw') or 0)>0 for x in m)
        vec=[x for tt,x in allp if not x['sensor'].startswith(sat) and 20<=abs((tt-t).total_seconds())/60<=180 and (x.get('vrp_mw') or 0)>0]
        if (not malert) and not vec:
            res[(g,'aisl')]+=1; ais.append((n,g,r))
print(dict(res),dict(alt))
# lugar único: ninguna otra aislada a <=1 celda (3x3) -- por fila/col del pixel
cel=collections.defaultdict(list)
for n,g,r in ais:
    p=r['anomaly_pixels'][0]; cel[n].append((p['fila'],p['col']))
uni=rec=0;ug=collections.Counter()
for n,g,r in ais:
    p=r['anomaly_pixels'][0]
    otros=sum(1 for (f,c) in cel[n] if max(abs(f-p['fila']),abs(c-p['col']))<=1)-1
    if otros>0: rec+=1; ug[(g,'rec')]+=1
    else: uni+=1; ug[(g,'uni')]+=1
print('aisladas',len(ais),'unico',uni,'recurrente',rec,dict(ug))
# recurrencia definición c5: cualquier píxel alertado en otra pasada V375 nocturna del mismo volcán a <=1 celda
celdas=collections.defaultdict(lambda: collections.defaultdict(set))
for n,(g,R) in vols.items():
    for r in R:
        if r['sensor'] in V375 and noche(r) and (r.get('vrp_mw') or 0)>0:
            k=(r['sensor'],r['datetime_utc'][:16])
            for p in r.get('anomaly_pixels') or []:
                if p.get('fila') is not None: celdas[n][(p['fila'],p['col'])].add(k)
c=collections.Counter()
for n,g,r in ais:
    p=r['anomaly_pixels'][0]; k=(r['sensor'],r['datetime_utc'][:16]); o=set()
    for di in (-1,0,1):
        for dj in (-1,0,1): o|=celdas[n].get((p['fila']+di,p['col']+dj),set())
    o.discard(k); c[(g,len(o)>0)]+=1
print('recurrencia def c5:',dict(c))
