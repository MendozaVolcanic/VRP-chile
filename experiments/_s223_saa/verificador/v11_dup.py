import json,glob,os,sys,collections,numpy as np
sys.stdout.reconfigure(encoding='utf-8')
B=r'D:\vrp-trabajo\temporales\s223\ruido_saa'
X=json.load(open(B+r'\censo_clasificado.json',encoding='utf-8'))
fs={}
for sub in('censo','validacion'):
    for f in glob.glob(B+rf'\{sub}\crudo\*.npz'): fs[os.path.basename(f)[:-4]]=f
g=collections.defaultdict(list)
for x in X:
    if x.get('i') is None: continue
    z=np.load(fs[x['id']]); key=(x['sat'],x['t'],str(z['gmtco']),int(z['f0'])+x['i'],int(z['c0'])+x['j'])
    g[key].append(x)
dups={k:v for k,v in g.items() if len(v)>1}
print('claves',len(g),'con >1 alerta',len(dups),'alertas implicadas',sum(len(v) for v in dups.values()))
nd=collections.Counter()
for k,v in dups.items():
    if any(x['destello'] for x in v): nd['grupos con destello']+=1; nd['alertas destello en esos grupos']+=sum(x['destello'] for x in v)
    nd['sobrecuenta total (n-1)']+=len(v)-1
    nd['sobrecuenta destellos (n_dest-1)']+=max(sum(x['destello'] for x in v)-1,0)
print(dict(nd))
# conteo destello único por pixel físico por grupo
for gr in('11','32'):
    S=[x for x in X if x['grupo']==gr]; 
    ds=[x for x in S if x['destello']]
    keys=set()
    for x in ds:
        z=np.load(fs[x['id']]); keys.add((x['sat'],x['t'],int(z['f0'])+x['i'],int(z['c0'])+x['j']))
    print(gr,'destellos (alertas)',len(ds),'píxeles físicos distintos',len(keys))
    D2=[x for x in ds if x['publicada']]; k2=set()
    for x in D2:
        z=np.load(fs[x['id']]); k2.add((x['sat'],x['t'],int(z['f0'])+x['i'],int(z['c0'])+x['j']))
    print(gr,'publicadas destello',len(D2),'distintos',len(k2))
    D3=[x for x in ds if (x['vrp_mw'] or 0)>=1]; k3=set()
    for x in D3:
        z=np.load(fs[x['id']]); k3.add((x['sat'],x['t'],int(z['f0'])+x['i'],int(z['c0'])+x['j']))
    print(gr,'>=1MW destello',len(D3),'distintos',len(k3))
# dentro del mismo volcán duplicados cruzados 11-32?
print('dups que mezclan grupos',sum(1 for v in dups.values() if len(set(x['grupo'] for x in v))>1))
